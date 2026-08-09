from __future__ import annotations

import contextlib
import io
import time
from pathlib import Path
from typing import Dict, List, Optional

import pandas as pd
import yfinance as yf


def _is_cache_fresh(path: Path, cache_days: int) -> bool:
    if not path.exists():
        return False
    age_seconds = time.time() - path.stat().st_mtime
    return age_seconds < cache_days * 24 * 60 * 60


def _download_one(
    ticker: str,
    start_date: str,
    max_retries: int = 3,
    base_sleep: float = 0.75,
) -> pd.DataFrame:
    last_err: Optional[Exception] = None

    for attempt in range(1, max_retries + 1):
        try:
            # Silence yfinance's internal stderr/stdout spam
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                df = yf.download(
                    ticker,
                    start=start_date,
                    auto_adjust=True,
                    progress=False,
                )

            if df is None or df.empty:
                raise ValueError(f"No data returned for {ticker}")

            # Flatten MultiIndex columns if needed
            if hasattr(df.columns, "nlevels") and df.columns.nlevels > 1:
                df.columns = df.columns.get_level_values(0)

            df.index.name = "Date"
            return df

        except Exception as e:
            last_err = e
            time.sleep(base_sleep * attempt)

    raise RuntimeError(f"Failed downloading {ticker} after {max_retries} retries: {last_err}")


def load_or_download_prices(
    ticker: str,
    start_date: str,
    data_dir: str = "data",
    cache_days: int = 7,
    max_retries: int = 3,
) -> pd.DataFrame:
    """
    Load prices for a single ticker (cached per-ticker CSV).
    """
    Path(data_dir).mkdir(parents=True, exist_ok=True)
    cache_file = Path(data_dir) / f"{ticker}_prices.csv"

    if _is_cache_fresh(cache_file, cache_days):
        df = pd.read_csv(cache_file, parse_dates=["Date"])
        df.set_index("Date", inplace=True)
        return df

    df = _download_one(
        ticker=ticker,
        start_date=start_date,
        max_retries=max_retries,
    )

    df.to_csv(cache_file)
    return df


def load_prices_for_universe(
    tickers: List[str],
    start_date: str,
    data_dir: str = "data",
    cache_days: int = 7,
    max_retries: int = 3,
    sleep_between: float = 0.1,
) -> Dict[str, pd.DataFrame]:
    """
    Load prices for an entire universe of tickers (cached + rate-limit safe).

    Elite behavior:
      - Fail-soft: skips tickers that cannot be downloaded and continues
      - Logs failures to outputs/price_download_failures.csv
    """
    prices: Dict[str, pd.DataFrame] = {}
    failed: Dict[str, str] = {}

    for ticker in tickers:
        try:
            prices[ticker] = load_or_download_prices(
                ticker=ticker,
                start_date=start_date,
                data_dir=data_dir,
                cache_days=cache_days,
                max_retries=max_retries,
            )
        except Exception as e:
            failed[ticker] = str(e)

        time.sleep(sleep_between)

    if failed:
        print(f"\nPrice download failures: {len(failed)}")
        for t, msg in list(failed.items())[:15]:
            print(f" - {t}: {msg}")
        if len(failed) > 15:
            print(f" ... and {len(failed) - 15} more")

        # Save failures list
        import os

        os.makedirs("outputs", exist_ok=True)
        pd.DataFrame([{"ticker": k, "error": v} for k, v in failed.items()]).to_csv(
            "outputs/price_download_failures.csv",
            index=False,
        )
        print("Saved: outputs/price_download_failures.csv")

    return prices
