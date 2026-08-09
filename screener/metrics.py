import numpy as np
import pandas as pd


TRADING_DAYS_1M = 21
TRADING_DAYS_3M = 63
TRADING_DAYS_6M = 126
TRADING_DAYS_1Y = 252


def _lookback_return(close: pd.Series, days: int) -> float:
    close = close.dropna()
    if len(close) <= days:
        return np.nan
    return float(close.iloc[-1] / close.iloc[-days - 1] - 1)


def _coverage_ratio(close: pd.Series, window: int) -> float:
    """
    Completeness of the most recent window:
      (# non-null closes in last window) / (window)
    """
    close = close.dropna()
    if close.empty:
        return 0.0
    tail = close.iloc[-window:] if len(close) >= window else close
    denom = float(min(window, len(close)))
    return float(len(tail) / denom) if denom > 0 else 0.0


def compute_price_metrics(
    price_df: pd.DataFrame,
    min_history_days: int = 504,          # ~2 years
    min_coverage_1y: float = 0.90,
    min_coverage_3m: float = 0.90,
) -> dict:
    """
    price_df: Date-indexed DataFrame with at least Close, ideally Volume.
    Returns:
      - returns: 1m, 3m, 6m, 12m
      - risk: vol_1y, max_dd_1y
      - liquidity: avg_dollar_vol_3m
      - completeness: history_days, coverage_3m, coverage_1y, is_valid, invalid_reason
    """
    out = {
        "return_1m": np.nan,
        "return_3m": np.nan,
        "return_6m": np.nan,
        "return_12m": np.nan,
        "vol_1y": np.nan,
        "max_dd_1y": np.nan,
        "avg_dollar_vol_3m": np.nan,
        "coverage_3m": 0.0,
        "coverage_1y": 0.0,
        "history_days": 0,
        "is_valid": False,
        "invalid_reason": "",
    }

    if price_df is None or price_df.empty:
        out["invalid_reason"] = "empty_price_df"
        return out

    if "Close" not in price_df.columns:
        out["invalid_reason"] = "missing_close"
        return out

    close = pd.to_numeric(price_df["Close"], errors="coerce").dropna()
    out["history_days"] = int(len(close))

    if len(close) < 60:
        out["invalid_reason"] = "insufficient_history_lt_60"
        return out

    # Coverage checks
    out["coverage_3m"] = _coverage_ratio(close, TRADING_DAYS_3M)
    out["coverage_1y"] = _coverage_ratio(close, TRADING_DAYS_1Y)

    if len(close) < min_history_days:
        out["invalid_reason"] = f"insufficient_history_lt_{min_history_days}"
        return out

    if out["coverage_1y"] < min_coverage_1y:
        out["invalid_reason"] = f"low_coverage_1y_lt_{min_coverage_1y}"
        return out

    if out["coverage_3m"] < min_coverage_3m:
        out["invalid_reason"] = f"low_coverage_3m_lt_{min_coverage_3m}"
        return out

    # Returns
    out["return_1m"] = _lookback_return(close, TRADING_DAYS_1M)
    out["return_3m"] = _lookback_return(close, TRADING_DAYS_3M)
    out["return_6m"] = _lookback_return(close, TRADING_DAYS_6M)
    out["return_12m"] = _lookback_return(close, TRADING_DAYS_1Y)

    # Risk (1y)
    close_1y = close.iloc[-TRADING_DAYS_1Y:] if len(close) >= TRADING_DAYS_1Y else close
    rets_1y = close_1y.pct_change().dropna()

    out["vol_1y"] = float(rets_1y.std() * np.sqrt(252)) if not rets_1y.empty else np.nan

    running_max = close_1y.cummax()
    drawdown = (close_1y / running_max) - 1
    out["max_dd_1y"] = float(drawdown.min()) if not drawdown.empty else np.nan

    # Liquidity: avg $ volume over last 3m
    if "Volume" in price_df.columns:
        vol = pd.to_numeric(price_df["Volume"], errors="coerce")
        dollar_vol = (pd.to_numeric(price_df["Close"], errors="coerce") * vol).dropna()
        if not dollar_vol.empty:
            tail = dollar_vol.iloc[-TRADING_DAYS_3M:] if len(dollar_vol) >= TRADING_DAYS_3M else dollar_vol
            out["avg_dollar_vol_3m"] = float(tail.mean())

    out["is_valid"] = True
    out["invalid_reason"] = ""
    return out


def build_metrics_table(
    prices_by_ticker: dict,
    min_history_days: int = 504,
    min_coverage_1y: float = 0.90,
    min_coverage_3m: float = 0.90,
) -> pd.DataFrame:
    rows = []
    for ticker, df in prices_by_ticker.items():
        m = compute_price_metrics(
            df,
            min_history_days=min_history_days,
            min_coverage_1y=min_coverage_1y,
            min_coverage_3m=min_coverage_3m,
        )
        m["ticker"] = ticker
        rows.append(m)

    return pd.DataFrame(rows).set_index("ticker")
