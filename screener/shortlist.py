import pandas as pd


def make_shortlist(
    ranked: pd.DataFrame,
    top_n: int = 25,
    max_vol_1y: float | None = 0.45,
    max_drawdown_1y: float | None = -0.35,
    min_return_12m: float | None = None,
    min_avg_dollar_vol_3m: float | None = 20_000_000,
) -> pd.DataFrame:
    out = ranked.copy()

    if max_vol_1y is not None and "vol_1y" in out.columns:
        out = out[out["vol_1y"].notna() & (out["vol_1y"] <= float(max_vol_1y))]

    if max_drawdown_1y is not None and "max_dd_1y" in out.columns:
        out = out[out["max_dd_1y"].notna() & (out["max_dd_1y"] >= float(max_drawdown_1y))]

    if min_return_12m is not None and "return_12m" in out.columns:
        out = out[out["return_12m"].notna() & (out["return_12m"] >= float(min_return_12m))]

    if min_avg_dollar_vol_3m is not None and "avg_dollar_vol_3m" in out.columns:
        out = out[out["avg_dollar_vol_3m"].notna() & (out["avg_dollar_vol_3m"] >= float(min_avg_dollar_vol_3m))]

    return out.head(int(top_n))
