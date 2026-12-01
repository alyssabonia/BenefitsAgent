"""WIC. Pregnant or a child under 5, and income at or under 185% FPL
(or already on SNAP, MassHealth, or TAFDC)."""
from __future__ import annotations

import datetime as dt
from typing import Any

from ..fpl import pct_fpl_monthly
from ..models import Answers, ProgramResult, Reason, Status
from .common import already_have, base_result, immigration_note, income_reason, status_vs_limit

PID = "wic"


def evaluate(a: Answers, rules: dict[str, Any], today: dt.date) -> ProgramResult:
    r = rules["programs"][PID]
    res = base_result(PID, rules, today)
    immigration_note(a, res, "immigration_wic_no_status_check")
    if already_have(a, PID, res):
        return res

    young = [age for age in a.kids_ages if age < r["child_under_age"]]
    if not (a.pregnant or young):
        res.status = Status.UNLIKELY
        res.reasons.append(Reason("wic_needs_pregnancy_or_child_under_5", False))
        return res
    res.reasons.append(Reason("wic_category_met", True,
                              {"pregnant": a.pregnant, "children_under_5": len(young)}))

    adjunct = sorted(set(r["adjunctive_programs"]) & a.current_benefits)
    if adjunct:
        res.status = Status.LIKELY
        res.reasons.append(Reason("wic_automatic_from_program", True, {"programs": adjunct}))
        return res

    if a.monthly_income is None:
        res.status = Status.NEEDS_INFO
        res.reasons.append(Reason("income_not_sure", None))
        return res

    size = a.household_size + (1 if a.pregnant and r["count_unborn"] else 0)
    limit = pct_fpl_monthly(size, r["income_limit_pct_fpl"], rules)
    res.status = status_vs_limit(a.monthly_income, limit)
    res.reasons.append(income_reason("income_test", a.monthly_income, limit, res.status,
                                     pct_fpl=r["income_limit_pct_fpl"], counted_size=size))
    return res
