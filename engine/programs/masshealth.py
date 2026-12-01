"""MassHealth, checked per person: parent, pregnant parent, and each child.

MassHealth subtracts 5% of FPL from income before comparing to the limit.
"""
from __future__ import annotations

import datetime as dt
from typing import Any

from ..fpl import pct_fpl_monthly
from ..models import STATUS_RANK, Answers, MoneyRange, ProgramResult, Reason, Status
from .common import already_have, base_result, immigration_note, needs_income, status_vs_limit

PID = "masshealth"


def _check(income: MoneyRange, size: int, pct: int, disregard: int, rules) -> tuple[Status, int]:
    # Comparing (income - disregard) <= limit is the same as income <= limit + disregard.
    limit = pct_fpl_monthly(size, pct + disregard, rules)
    return status_vs_limit(income, limit), limit


def evaluate(a: Answers, rules: dict[str, Any], today: dt.date) -> ProgramResult:
    r = rules["programs"][PID]
    res = base_result(PID, rules, today)
    immigration_note(a, res, "immigration_masshealth_kids_and_pregnancy_covered")
    if already_have(a, PID, res) or needs_income(a, res):
        return res
    income = a.monthly_income
    assert income is not None
    size = a.household_size + (1 if a.pregnant and r["count_unborn"] else 0)
    d = r["disregard_pct_fpl"]
    statuses: list[Status] = []

    # Parent
    pct = r["pregnant_limit_pct_fpl"] if a.pregnant else r["parent_limit_pct_fpl"]
    st, limit = _check(income, size, pct, d, rules)
    statuses.append(st)
    res.reasons.append(Reason("mh_parent_pregnant" if a.pregnant else "mh_parent",
                              {Status.LIKELY: True, Status.UNLIKELY: False}.get(st),
                              {"limit": limit, "pct_fpl": pct, "status": st.value}))
    if st != Status.LIKELY and not a.pregnant:
        cc_limit = pct_fpl_monthly(size, r["connectorcare_limit_pct_fpl"], rules)
        if income.low <= cc_limit:
            res.notes.append(Reason("connectorcare_may_help_parent", None, {"limit": cc_limit}))

    # Children
    for age in a.kids_ages:
        if age >= 19:
            continue
        if age < 1:
            st, limit = _check(income, size, r["infant_limit_pct_fpl"], d, rules)
            plan = "standard"
        else:
            st, limit = _check(income, size, r["child_standard_limit_pct_fpl"], d, rules)
            plan = "standard"
            if st != Status.LIKELY:
                st2, limit2 = _check(income, size, r["child_family_assistance_limit_pct_fpl"], d, rules)
                if STATUS_RANK[st2] > STATUS_RANK[st]:
                    st, limit, plan = st2, limit2, "family_assistance"
        statuses.append(st)
        res.reasons.append(Reason("mh_child", {Status.LIKELY: True, Status.UNLIKELY: False}.get(st),
                                  {"age": age, "plan": plan, "limit": limit, "status": st.value}))

    res.status = max(statuses, key=lambda s: STATUS_RANK[s])
    return res
