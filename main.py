import os
from datetime import datetime

from app_config import (
    TICKERS,
    START_DATE,
    CACHE_DAYS,
    FILTERS,
    WEIGHTS,
    UNIVERSE_PATH,
    DOWNLOAD,
    SHORTLIST,
)
from screener.universe import load_universe
from screener.data_loader import load_prices_for_universe
from screener.fundamentals import get_fundamentals
from screener.filters import apply_fundamental_filters
from screener.metrics import build_metrics_table
from screener.ranker import rank_stocks
from screener.shortlist import make_shortlist
from screener.backtest import run_backtest_lite, save_backtest_outputs


def _ensure_outputs():
    os.makedirs("outputs", exist_ok=True)


def _order_columns(df, preferred_order):
    cols = []
    for c in preferred_order:
        if c in df.columns:
            cols.append(c)
    for c in df.columns:
        if c not in cols:
            cols.append(c)
    return df[cols]


def main():
    print("Stock Screener v2 starting...")
    _ensure_outputs()

    run_ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # --- Universe ---
    requested_universe = load_universe(UNIVERSE_PATH, fallback=TICKERS)
    print(f"Universe size: {len(requested_universe)}")

    # --- Prices (cached + retries + fail-soft) ---
    prices_by_ticker = load_prices_for_universe(
        requested_universe,
        start_date=START_DATE,
        data_dir="data",
        cache_days=CACHE_DAYS,
        max_retries=int(DOWNLOAD.get("max_retries", 3)),
        sleep_between=float(DOWNLOAD.get("sleep_between", 0.1)),
    )

    # --- Clean universe ---
    cleaned_universe = sorted(list(prices_by_ticker.keys()))
    removed = sorted(list(set(requested_universe) - set(cleaned_universe)))

    print(f"\nTickers with price data: {len(cleaned_universe)} / {len(requested_universe)}")
    if removed:
        print(f"Removed (no price data): {len(removed)} (showing up to 15)")
        print(removed[:15])

    with open("outputs/universe_cleaned.txt", "w", encoding="utf-8") as f:
        for t in cleaned_universe:
            f.write(t + "\n")

    with open("outputs/universe_removed.txt", "w", encoding="utf-8") as f:
        for t in removed:
            f.write(t + "\n")

    print("Saved: outputs/universe_cleaned.txt")
    print("Saved: outputs/universe_removed.txt")

    universe = cleaned_universe
    if not universe:
        raise RuntimeError("No tickers had valid price data. Check outputs/price_download_failures.csv")

    # Quick sanity: show first few
    sample = universe[: min(5, len(universe))]
    for t in sample:
        df = prices_by_ticker[t]
        print(t, "rows:", len(df), "| last close:", df["Close"].iloc[-1])

    # --- Fundamentals ---
    f = get_fundamentals(universe, data_dir="data", cache_days=CACHE_DAYS)

    # --- Fundamental filters ---
    passed = apply_fundamental_filters(f, FILTERS)
    print(f"\nPassed fundamental filters: {len(passed)} / {len(f)}")

    # --- Price metrics ---
    metrics = build_metrics_table(
        prices_by_ticker,
        min_history_days=int(SHORTLIST.get("min_history_days", 504)),
        min_coverage_1y=float(SHORTLIST.get("min_coverage_1y", 0.90)),
        min_coverage_3m=float(SHORTLIST.get("min_coverage_3m", 0.90)),
    )

    # Merge metrics into filtered set
    passed_with_metrics = passed.join(metrics, how="left")

    # Drop invalid tickers
    valid = passed_with_metrics[passed_with_metrics["is_valid"] == True].copy()
    dropped = passed_with_metrics[passed_with_metrics["is_valid"] != True].copy()

    print(f"\nValid after completeness checks: {len(valid)} / {len(passed_with_metrics)}")

    if len(dropped) > 0:
        print("\nDropped tickers (showing up to 15):")
        drop_cols = ["invalid_reason", "history_days", "coverage_1y", "coverage_3m", "avg_dollar_vol_3m"]
        drop_cols = [c for c in drop_cols if c in dropped.columns]
        print(dropped[drop_cols].head(15))

    # --- Ranking ---
    ranked = rank_stocks(valid, WEIGHTS)

    # --- Shortlist ---
    shortlist = make_shortlist(
        ranked,
        top_n=int(SHORTLIST.get("top_n", 25)),
        max_vol_1y=SHORTLIST.get("max_vol_1y"),
        max_drawdown_1y=SHORTLIST.get("max_drawdown_1y"),
        min_return_12m=SHORTLIST.get("min_return_12m"),
        min_avg_dollar_vol_3m=SHORTLIST.get("min_avg_dollar_vol_3m"),
    )

    # --- Print Top 10 ---
    display_cols = [
        "total_score",
        "momentum_score",
        "valuation_score",
        "risk_score",
        "return_12m",
        "return_6m",
        "return_3m",
        "return_1m",
        "vol_1y",
        "max_dd_1y",
        "avg_dollar_vol_3m",
        "pe",
        "market_cap",
    ]
    display_cols = [c for c in display_cols if c in ranked.columns]

    print("\n--- Top 10 ranked ---")
    print(ranked[display_cols].head(10))

    print("\n--- Shortlist ---")
    print(shortlist[display_cols])

    # --- Output polish ---
    final = ranked.copy()
    final = _order_columns(
        final,
        preferred_order=[
            "total_score",
            "momentum_score",
            "valuation_score",
            "risk_score",
            "return_12m",
            "return_6m",
            "return_3m",
            "return_1m",
            "vol_1y",
            "max_dd_1y",
            "avg_dollar_vol_3m",
            "market_cap",
            "pe",
            "free_cash_flow",
            "current_price",
            "fifty_two_week_high",
            "off_high_52w",
            "history_days",
            "coverage_1y",
            "coverage_3m",
            "is_valid",
            "invalid_reason",
        ],
    )

    # Save debug CSVs
    f.to_csv("outputs/fundamentals.csv")
    metrics.to_csv("outputs/metrics.csv")
    ranked.to_csv("outputs/ranked.csv")
    shortlist.to_csv("outputs/shortlist.csv")

    # Save polished CSVs
    final.to_csv("outputs/final.csv")
    shortlist.to_csv("outputs/final_shortlist.csv")

    # Save summary.txt
    summary_lines = []
    summary_lines.append("Stock Screener v2 - Run Summary")
    summary_lines.append(f"Run time: {run_ts}")
    summary_lines.append("")
    summary_lines.append(f"Universe requested: {len(requested_universe)}")
    summary_lines.append(f"Universe with price data: {len(universe)}")
    summary_lines.append(f"Removed (no price data): {len(removed)}")
    if removed:
        summary_lines.append("Removed tickers:")
        summary_lines.extend([f"  - {t}" for t in removed])
    summary_lines.append("")
    summary_lines.append(f"Fundamentals rows: {len(f)}")
    summary_lines.append(f"Passed fundamental filters: {len(passed)}")
    summary_lines.append(f"Valid after completeness checks: {len(valid)}")
    summary_lines.append(f"Shortlist size: {len(shortlist)}")
    summary_lines.append("")
    summary_lines.append("Outputs:")
    summary_lines.append("  - outputs/final.csv")
    summary_lines.append("  - outputs/final_shortlist.csv")
    summary_lines.append("  - outputs/summary.txt")
    summary_lines.append("  - outputs/universe_cleaned.txt")
    summary_lines.append("  - outputs/universe_removed.txt")
    summary_lines.append("  - outputs/price_download_failures.csv (if any)")
    summary_lines.append("  - outputs/ranked.csv, outputs/metrics.csv, outputs/fundamentals.csv (debug)")
    summary_lines.append("")

    with open("outputs/summary.txt", "w", encoding="utf-8") as fsum:
        fsum.write("\n".join(summary_lines))

    print("\nSaved outputs to:")
    print(" - outputs/final.csv")
    print(" - outputs/final_shortlist.csv")
    print(" - outputs/summary.txt")
    print(" - outputs/universe_cleaned.txt")
    print(" - outputs/universe_removed.txt")
    print(" - outputs/price_download_failures.csv (if any)")
    print(" - outputs/ranked.csv / outputs/metrics.csv / outputs/fundamentals.csv (debug)")

    # --- Backtest-Lite ---
    # IMPORTANT: Ensure "SPY" exists in data/universe.txt so it downloads.
    try:
        if "SPY" not in prices_by_ticker:
            # If SPY wasn't downloaded, backtest can't run. We fail softly.
            raise RuntimeError("SPY not found in downloaded price data. Add SPY to data/universe.txt and rerun.")

        bt_universe = universe if "SPY" in universe else (universe + ["SPY"])

        bt = run_backtest_lite(
            prices_by_ticker=prices_by_ticker,
            universe=bt_universe,
            start_date=START_DATE,
            top_n=20,
            benchmark="SPY",
            initial_value=100.0,
        )
        save_backtest_outputs(bt, out_dir="outputs")

        print("\nBacktest-lite saved:")
        print(" - outputs/backtest_equity.csv")
        print(" - outputs/backtest_trades.csv")
        print(" - outputs/backtest_summary.txt")
    except Exception as e:
        print(f"\nBacktest-lite skipped: {e}")


if __name__ == "__main__":
    main()
