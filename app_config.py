# =========================
# Project-wide configuration
# =========================

# -------- Universe --------
# Fallback tickers (used only if universe file is missing/empty)
TICKERS = [
    "AAPL",
    "MSFT",
    "GOOGL",
]

# Primary universe file (recommended)
UNIVERSE_PATH = "data/universe.txt"


# -------- Price Data --------
START_DATE = "2018-01-01"     # earlier start helps drawdown & coverage checks
CACHE_DAYS = 7               # reuse cached prices & fundamentals for N days


# -------- Download Controls --------
DOWNLOAD = {
    "max_retries": 3,         # retries per ticker
    "sleep_between": 0.10,    # seconds between ticker downloads (Yahoo-friendly)
}


# -------- Fundamental Filters --------
FILTERS = {
    # Market cap floor (USD)
    "min_market_cap": 1_000_000_000,   # $1B (keeps liquid small-caps)

    # Valuation guardrail
    "max_pe": 35,

    # Momentum sanity check:
    # within X% of 52-week high (negative = below high)
    "max_off_high_52w": -0.30,          # within 30% of 52w high

    # Quality
    "require_positive_fcf": True,
}


# -------- Ranking Weights --------
# These are normalized automatically if they don't sum to 1
WEIGHTS = {
    "momentum": 0.60,    # multi-horizon returns (12m + 3m)
    "valuation": 0.30,   # PE percentile (lower is better)
    "risk": 0.10,        # volatility + drawdown
}


# -------- Shortlist Rules (Final Guardrails) --------
SHORTLIST = {
    # How many names you want to look at / hold
    "top_n": 25,

    # Risk controls
    "max_vol_1y": 0.45,              # annualized volatility cap (45%)
    "max_drawdown_1y": -0.35,        # no worse than -35% drawdown

    # Momentum sanity (optional)
    "min_return_12m": None,           # e.g. 0.10 for +10% minimum

    # Liquidity (CRITICAL for small-caps)
    "min_avg_dollar_vol_3m": 20_000_000,  # $20M/day avg over last 3 months

    # Data quality / completeness
    "min_history_days": 504,          # ~2 years of trading days
    "min_coverage_1y": 0.90,          # 90% of last 1y trading days present
    "min_coverage_3m": 0.90,          # 90% of last 3m trading days present
}
