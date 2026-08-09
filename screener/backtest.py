import os
from dataclasses import dataclass
from typing import Dict, List, Optional

import numpy as np
import pandas as pd


@dataclass
class BacktestResult:
    equity: pd.DataFrame     # columns: strategy, benchmark
    holdings: pd.DataFrame   # monthly holdings (tickers)
    stats: dict              # summary stats


def _to_close_series(price_df: pd.DataFrame) -> pd.Series:
    s = pd.to_numeric(price_df["Close"], errors="coerce").dropna()
    s.name = "Close"
    return s


def _month_ends(index: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """
    Returns the last available trading day in each calendar month.
    Implemented in a pandas-version-safe way (avoids PrettyDict groupby edge cases).
    """
    idx = pd.DatetimeIndex(index).sort_values()
    month = idx.to_period("M")

    s = pd.Series(idx, index=idx)
    month_end = s.groupby(month).max()

    return pd.DatetimeIndex(month_end.values)


def _lookback_return(close: pd.Series, asof: pd.Timestamp, days: int) -> float:
    close = close.loc[:asof].dropna()
    if len(close) <= days:
        return np.nan
    return float(close.iloc[-1] / close.iloc[-days - 1] - 1)


def _momentum_score(close: pd.Series, asof: pd.Timestamp) -> float:
    """
    Skip-month momentum:
      - 12m (252d) ending at t-1m
      - 6m (126d) ending at t-1m
      - 3m (63d)  ending at t-1m
    """
    close = close.loc[:asof].dropna()

    # Need enough data to skip last month + longest lookback
    if len(close) < (252 + 21):
        return np.nan

    # Exclude most recent month
    cutoff = close.index[-21]
    truncated = close.loc[:cutoff]

    r12 = _lookback_return(truncated, cutoff, 252)
    r6  = _lookback_return(truncated, cutoff, 126)
    r3  = _lookback_return(truncated, cutoff, 63)

    if np.isnan(r12) or np.isnan(r6) or np.isnan(r3):
        return np.nan

    return 0.50 * r12 + 0.30 * r6 + 0.20 * r3
    """
    Momentum blend: 12m (50%), 6m (30%), 3m (20%).
    Price-only to avoid lookahead bias.
    """
    r12 = _lookback_return(close, asof, 252)
    r6 = _lookback_return(close, asof, 126)
    r3 = _lookback_return(close, asof, 63)

    if np.isnan(r12) or np.isnan(r6) or np.isnan(r3):
        return np.nan

    return 0.50 * r12 + 0.30 * r6 + 0.20 * r3


def _calc_cagr(equity: pd.Series) -> float:
    if equity.empty:
        return np.nan
    start = float(equity.iloc[0])
    end = float(equity.iloc[-1])
    if start <= 0:
        return np.nan
    days = (equity.index[-1] - equity.index[0]).days
    if days <= 0:
        return np.nan
    years = days / 365.25
    return (end / start) ** (1 / years) - 1


def _calc_max_drawdown(equity: pd.Series) -> float:
    if equity.empty:
        return np.nan
    peak = equity.cummax()
    dd = equity / peak - 1.0
    return float(dd.min())


def _calc_volatility(daily_returns: pd.Series) -> float:
    daily_returns = daily_returns.dropna()
    if daily_returns.empty:
        return np.nan
    return float(daily_returns.std() * np.sqrt(252))


def run_backtest_lite(
    prices_by_ticker: Dict[str, pd.DataFrame],
    universe: List[str],
    start_date: str,
    top_n: int = 20,
    benchmark: str = "SPY",
    initial_value: float = 100.0,
) -> BacktestResult:
    if benchmark not in prices_by_ticker:
        raise ValueError(f"Benchmark {benchmark} not found in prices_by_ticker. Add it to data/universe.txt.")

    closes: Dict[str, pd.Series] = {}
    for t in universe:
        df = prices_by_ticker.get(t)
        if df is None or df.empty or "Close" not in df.columns:
            continue
        closes[t] = _to_close_series(df)

    all_idx = pd.DatetimeIndex(sorted(set().union(*[s.index for s in closes.values()])))
    all_idx = all_idx[all_idx >= pd.Timestamp(start_date)]
    if len(all_idx) < 300:
        raise RuntimeError("Not enough history for backtest-lite. Use an earlier START_DATE or larger history.")

    month_ends = _month_ends(all_idx)

    # Start after first full year of data (momentum needs ~252 trading days)
    month_ends = month_ends[month_ends >= (month_ends.min() + pd.Timedelta(days=370))]
    if len(month_ends) < 12:
        raise RuntimeError("Not enough month-ends for a meaningful backtest-lite window.")

    holdings_rows = []

    strategy_equity = pd.Series(index=all_idx, dtype=float)
    bench_equity = pd.Series(index=all_idx, dtype=float)

    bench_close = closes[benchmark].reindex(all_idx).ffill()
    bench_ret = bench_close.pct_change().fillna(0.0)

    equity_val = float(initial_value)
    current_holdings: List[str] = []
    current_weights: Dict[str, float] = {}

    rebalance_dates = list(month_ends)

    # Build price panel and daily returns
    price_panel = {}
    for t, s in closes.items():
        price_panel[t] = s.reindex(all_idx).ffill()
    price_panel = pd.DataFrame(price_panel)
    daily_rets = price_panel.pct_change()

    segment_starts = [rebalance_dates[0]] + rebalance_dates[:-1]
    segment_ends = rebalance_dates

    for seg_start, seg_end in zip(segment_starts, segment_ends):
        asof = seg_start

        scores = {}
        for t, s in closes.items():
            if t == benchmark:
                continue
            sc = _momentum_score(s, asof)
            if not np.isnan(sc):
                scores[t] = sc

        ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        selected = [t for t, _ in ranked[:top_n]]

        if len(selected) == 0:
            current_holdings = []
            current_weights = {}
        else:
            w = 1.0 / len(selected)
            current_holdings = selected
            current_weights = {t: w for t in selected}

        holdings_rows.append(
            {
                "rebalance_date": asof.date().isoformat(),
                "n_selected": len(selected),
                "tickers": ",".join(selected),
            }
        )

        seg_mask = (all_idx > asof) & (all_idx <= seg_end)
        seg_days = all_idx[seg_mask]

        for day in seg_days:
            if not current_holdings:
                equity_val = equity_val
            else:
                r = 0.0
                for t in current_holdings:
                    rt = daily_rets.at[day, t]
                    if pd.isna(rt):
                        rt = 0.0
                    r += current_weights[t] * float(rt)
                equity_val *= (1.0 + r)

            strategy_equity.at[day] = equity_val

    strategy_equity.iloc[0] = initial_value
    strategy_equity = strategy_equity.ffill().fillna(initial_value)

    bench_equity = (1.0 + bench_ret).cumprod() * initial_value

    equity = pd.DataFrame({"strategy": strategy_equity, "benchmark": bench_equity})

    strat_ret = equity["strategy"].pct_change()
    bench_ret2 = equity["benchmark"].pct_change()

    stats = {
        "start": str(equity.index[0].date()),
        "end": str(equity.index[-1].date()),
        "top_n": top_n,
        "benchmark": benchmark,
        "strategy_cagr": _calc_cagr(equity["strategy"]),
        "benchmark_cagr": _calc_cagr(equity["benchmark"]),
        "strategy_vol": _calc_volatility(strat_ret),
        "benchmark_vol": _calc_volatility(bench_ret2),
        "strategy_max_dd": _calc_max_drawdown(equity["strategy"]),
        "benchmark_max_dd": _calc_max_drawdown(equity["benchmark"]),
    }

    holdings_df = pd.DataFrame(holdings_rows)

    return BacktestResult(equity=equity, holdings=holdings_df, stats=stats)


def save_backtest_outputs(result: BacktestResult, out_dir: str = "outputs") -> None:
    os.makedirs(out_dir, exist_ok=True)

    result.equity.to_csv(os.path.join(out_dir, "backtest_equity.csv"))
    result.holdings.to_csv(os.path.join(out_dir, "backtest_trades.csv"), index=False)

    lines = ["Backtest-Lite Summary"]
    for k, v in result.stats.items():
        if isinstance(v, float):
            lines.append(f"{k}: {v:.4f}")
        else:
            lines.append(f"{k}: {v}")

    with open(os.path.join(out_dir, "backtest_summary.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

