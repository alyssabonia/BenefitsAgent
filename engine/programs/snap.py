"""SNAP (food money). Gross income test at 200% FPL, then benefit = max - 30% of net income."""
from __future__ import annotations

import datetime as dt
from typing import Any

from ..fpl import pct_fpl_monthly
from ..models import Answers, MoneyRange, ProgramResult, Reason, Status
from .common import (already_have, base_result, immigration_note, income_reason,
                     needs_income, status_vs_limit)

PID = "snap"


def _ceil(x: float) -> int:
    return -int(-x // 1)


def net_income(gross: int, size: int, r: dict[str, Any], *,
               child_care: int, shelter: int | None, use_full_cap: bool) -> int:
    """Monthly net income after SNAP deductions.

    All screener income is treated as earned (from work), so the 20% earned
    income deduction applies. If shelter cost is unknown, the caller chooses
    no shelter deduction (low estimate) or the full cap (high estimate).
    """
    std = r["standard_deduction"][min(size, max(r["standard_deduction"]))]
    after = gross - _ceil(gross * r["earned_income_deduction_pct"] / 100)
    after = max(0, after - std - child_care)
    if shelter is None:
        excess = r["shelter_cap"] if use_full_cap else 0
    else:
        excess = max(0, shelter - _ceil(after * r["shelter_excess_pct"] / 100))
        excess = min(excess, r["shelter_cap"])
    return max(0, after - excess)


def benefit(net: int, size: int, r: dict[str, Any]) -> int:
    amount = r["max_benefit"][size] - _ceil(net * r["benefit_reduction_pct"] / 100)
    if size <= r["min_benefit_max_size"]:
        amount = max(amount, r["min_benefit_small_household"])
    return max(0, amount)


def evaluate(a: Answers, rules: dict[str, Any], today: dt.date) -> ProgramResult:
    r = rules["programs"][PID]
    res = base_result(PID, rules, today)
    immigration_note(a, res, "immigration_snap_kids_may_qualify")
    if already_have(a, PID, res) or needs_income(a, res):
        return res
    size = a.household_size
    if size > max(r["max_benefit"]):
        res.status = Status.NEEDS_INFO
        res.reasons.append(Reason("household_too_large_for_estimate", None, {"size": size}))
        return res

    income = a.monthly_income
    assert income is not None
    limit = pct_fpl_monthly(size, r["gross_limit_pct_fpl"], rules)
    res.status = status_vs_limit(income, limit)
    res.reasons.append(income_reason("gross_income_test", income, limit, res.status,
                                     pct_fpl=r["gross_limit_pct_fpl"]))
    if res.status == Status.UNLIKELY:
        return res

    cc = a.monthly_child_care_cost or 0
    # Low estimate: highest income in her range, no shelter deduction unless given.
    eligible_high = min(income.high, limit)
    net_hi = net_income(eligible_high, size, r, child_care=cc,
                        shelter=a.monthly_shelter_cost, use_full_cap=False)
    # High estimate: lowest income, full shelter cap if shelter cost unknown.
    net_lo = net_income(income.low, size, r, child_care=cc,
                        shelter=a.monthly_shelter_cost, use_full_cap=True)
    low, high = benefit(net_hi, size, r), benefit(net_lo, size, r)

    if high <= 0:
        res.status = Status.UNLIKELY
        res.reasons.append(Reason("benefit_would_be_zero", False))
        return res
    if low <= 0 and res.status == Status.LIKELY:
        res.status = Status.MAYBE
    res.estimate = MoneyRange(low, high)
    res.estimate_unit = "month"
    if a.monthly_shelter_cost is None:
        res.notes.append(Reason("shelter_cost_unknown_range_wider", None))
    if a.monthly_child_care_cost is None and any(age < 13 for age in a.kids_ages):
        res.notes.append(Reason("child_care_cost_can_raise_benefit", None))
    res.notes.append(Reason("snap_also_qualifies_wic", None))
    return res
