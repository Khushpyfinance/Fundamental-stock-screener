import pandas as pd


def apply_fundamental_filters(f: pd.DataFrame, filters: dict) -> pd.DataFrame:
    out = f.copy()

    min_mc = filters.get("min_market_cap")
    if min_mc is not None:
        out = out[out["market_cap"].fillna(0) >= float(min_mc)]

    max_pe = filters.get("max_pe")
    if max_pe is not None:
        out = out[out["pe"].notna() & (out["pe"] <= float(max_pe))]

    max_off_high = filters.get("max_off_high_52w")
    if max_off_high is not None:
        price = out["current_price"]
        high = out["fifty_two_week_high"]
        off_high = (price / high) - 1
        out = out[off_high.notna() & (off_high >= float(max_off_high))]

    if filters.get("require_positive_fcf") is True:
        out = out[out["free_cash_flow"].notna() & (out["free_cash_flow"] > 0)]

    return out
