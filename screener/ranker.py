import pandas as pd


def _percentile(series: pd.Series, higher_is_better: bool = True) -> pd.Series:
    s = pd.to_numeric(series, errors="coerce")
    if higher_is_better:
        pct = s.rank(pct=True, method="average")
    else:
        pct = (-s).rank(pct=True, method="average")
    return pct * 100.0


def _normalize_weights(weights: dict) -> dict:
    w = {k: float(v) for k, v in weights.items()}
    total = sum(w.values())
    if total <= 0:
        n = len(w) if len(w) > 0 else 1
        return {k: 1.0 / n for k in w}
    return {k: v / total for k, v in w.items()}


def rank_stocks(df: pd.DataFrame, weights: dict) -> pd.DataFrame:
    """
    Required columns:
      returns: return_12m, return_6m, return_3m
      valuation: pe
      risk: vol_1y, max_dd_1y
    Output scores are 0-100.
    """
    out = df.copy()

    required = ["return_12m", "return_6m", "return_3m", "pe", "vol_1y", "max_dd_1y"]
    missing = [c for c in required if c not in out.columns]
    if missing:
        raise ValueError(f"rank_stocks missing columns: {missing}")

    # ----- Momentum (multi-horizon) -----
    mom12 = _percentile(out["return_12m"], higher_is_better=True)
    mom6 = _percentile(out["return_6m"], higher_is_better=True)
    mom3 = _percentile(out["return_3m"], higher_is_better=True)

    # Professional-style blend
    out["momentum_score"] = 0.50 * mom12 + 0.30 * mom6 + 0.20 * mom3

    # ----- Valuation (PE lower is better) -----
    out["valuation_score"] = _percentile(out["pe"], higher_is_better=False)

    # ----- Risk (lower vol better, less-negative drawdown better) -----
    vol_score = _percentile(out["vol_1y"], higher_is_better=False)
    dd_score = _percentile(out["max_dd_1y"], higher_is_better=True)
    out["risk_score"] = 0.50 * vol_score + 0.50 * dd_score

    # ----- Total -----
    w = _normalize_weights(weights)
    out["total_score"] = (
        w.get("momentum", 0.0) * out["momentum_score"]
        + w.get("valuation", 0.0) * out["valuation_score"]
        + w.get("risk", 0.0) * out["risk_score"]
    )

    return out.sort_values("total_score", ascending=False)
