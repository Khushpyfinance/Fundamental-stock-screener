import time
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd
import yfinance as yf


def _safe_get(info: Dict[str, Any], key: str):
    val = info.get(key)
    return None if val is None else val


def _is_cache_fresh(path: Path, cache_days: int) -> bool:
    if not path.exists():
        return False
    age_seconds = time.time() - path.stat().st_mtime
    return age_seconds < cache_days * 24 * 60 * 60


def _load_cached_if_valid(cache_file: Path, tickers: List[str], cache_days: int) -> pd.DataFrame | None:
    """
    Cache is valid only if:
      - it is fresh, AND
      - it contains (at least) all requested tickers
    """
    if not _is_cache_fresh(cache_file, cache_days):
        return None

    try:
        df = pd.read_csv(cache_file)
        if "ticker" not in df.columns:
            return None
        df.set_index("ticker", inplace=True)

        cached = set(df.index.astype(str).tolist())
        requested = set([str(t) for t in tickers])

        if not requested.issubset(cached):
            return None

        # Return only requested tickers (keeps things tidy)
        return df.loc[list(tickers)]
    except Exception:
        return None


def get_fundamentals(
    tickers: List[str],
    data_dir: str = "data",
    cache_days: int = 7,
    sleep_seconds: float = 0.15,
) -> pd.DataFrame:
    Path(data_dir).mkdir(parents=True, exist_ok=True)
    cache_file = Path(data_dir) / "fundamentals.csv"

    cached = _load_cached_if_valid(cache_file, tickers, cache_days)
    if cached is not None:
        return cached

    records = []
    for ticker in tickers:
        t = yf.Ticker(ticker)

        # yfinance sometimes throws; fail-soft per ticker
        try:
            info = t.info or {}
        except Exception:
            info = {}

        records.append(
            {
                "ticker": ticker,
                "market_cap": _safe_get(info, "marketCap"),
                "pe": _safe_get(info, "trailingPE"),
                "pb": _safe_get(info, "priceToBook"),
                "roe": _safe_get(info, "returnOnEquity"),
                "debt_to_equity": _safe_get(info, "debtToEquity"),
                "revenue_growth": _safe_get(info, "revenueGrowth"),
                "free_cash_flow": _safe_get(info, "freeCashflow"),
                "fifty_two_week_high": _safe_get(info, "fiftyTwoWeekHigh"),
                "current_price": _safe_get(info, "currentPrice"),
            }
        )

        time.sleep(sleep_seconds)

    df = pd.DataFrame(records).set_index("ticker")
    df.to_csv(cache_file)
    return df
