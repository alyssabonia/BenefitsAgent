"""Heating help (HEAP / LIHEAP). Annual gross income at or under 60% SMI.
Renters qualify too, including when heat is included in rent. Apply every year."""
from __future__ import annotations

import datetime as dt
from typing import Any

from ..models import Answers, ProgramResult, Reason, Status
from .common import already_have, base_result, immigration_note, income_reason, needs_income, status_vs_limit

PID = "heating"


def evaluate(a: Answers, rules: dict[str, Any], today: dt.date) -> ProgramResult:
    r = rules["programs"][PID]
    res = base_result(PID, rules, today)
    immigration_note(a, res, "immigration_heating_ask_agency")
    res.notes.append(Reason("heating_season", None, dict(r["season"])))
    res.notes.append(Reason("heating_renters_qualify", None))
    if already_have(a, PID, res) or needs_income(a, res):
        return res
    table = r["limit_annual"]
    size = a.household_size
    if size > max(table):
        res.status = Status.NEEDS_INFO
        res.reasons.append(Reason("household_too_large_for_estimate", None, {"size": size}))
        return res
    annual = a.monthly_income.scale(12)  # type: ignore[union-attr]
    limit = table[size]
    res.status = status_vs_limit(annual, limit)
    res.reasons.append(income_reason("income_test_annual", annual, limit, res.status,
                                     pct_smi=r["pct_smi"]))
    return res
