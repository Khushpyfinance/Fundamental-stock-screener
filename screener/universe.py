from __future__ import annotations

from pathlib import Path
from typing import List


def load_universe(path: str, fallback: List[str]) -> List[str]:
    """
    Supports:
      - .txt (one ticker per line)
      - .csv (first column tickers; header allowed)
    """
    p = Path(path)
    if not p.exists():
        return fallback

    text = p.read_text(encoding="utf-8", errors="replace").strip()
    if not text:
        return fallback

    if p.suffix.lower() == ".txt":
        tickers = [line.strip() for line in text.splitlines() if line.strip() and not line.strip().startswith("#")]
        return sorted(list(dict.fromkeys(tickers)))

    # CSV: take first column of each row; allow header
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    rows = [ln.split(",") for ln in lines]
    first_col = [r[0].strip() for r in rows if r and r[0].strip()]

    # If header looks like "ticker", drop it
    if first_col and first_col[0].lower() in {"ticker", "symbol"}:
        first_col = first_col[1:]

    return sorted(list(dict.fromkeys(first_col)))
