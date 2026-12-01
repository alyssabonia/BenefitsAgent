"""Federal poverty level helpers. Whole dollars, rounded up (agencies round limits up)."""
from __future__ import annotations

from typing import Any


def _ceil_div(a: int, b: int) -> int:
    return -(-a // b)


def fpl_annual(size: int, rules: dict[str, Any]) -> int:
    f = rules["fpl"]
    if size < 1:
        raise ValueError("size must be at least 1")
    return f["base_annual"] + f["per_extra_person_annual"] * (size - 1)


def pct_fpl_monthly(size: int, pct: float, rules: dict[str, Any]) -> int:
    """Monthly limit at pct% of FPL, rounded up to the next dollar.

    pct may be fractional (e.g. 7.65); we scale to hundredths to keep integer math.
    """
    hundredths = round(pct * 100)
    return _ceil_div(fpl_annual(size, rules) * hundredths, 12 * 100 * 100)


def pct_fpl_annual(size: int, pct: float, rules: dict[str, Any]) -> int:
    hundredths = round(pct * 100)
    return _ceil_div(fpl_annual(size, rules) * hundredths, 100 * 100)
