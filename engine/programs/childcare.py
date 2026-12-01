"""Child Care Financial Assistance (EEC). Child under 13, parent working / in school /
in training, income at or under 85% SMI. Priority at or under 50% SMI. Waitlist."""
from __future__ import annotations

import datetime as dt
from typing import Any

from ..models import Activity, Answers, ProgramResult, Reason, Status
from .common import already_have, base_result, immigration_note, income_reason, status_vs_limit

PID = "childcare"


def limit_for(size: int, r: dict[str, Any], pct: int) -> int:
    table = r["limit_85_monthly"]
    key = min(max(size, min(table)), max(table))
    base85 = table[key]
    if pct == r["eligible_pct_smi"]:
        return base85
    return -(-base85 * pct // r["eligible_pct_smi"])  # scale from the 85% line, round up


def evaluate(a: Answers, rules: dict[str, Any], today: dt.date) -> ProgramResult:
    r = rules["programs"][PID]
    res = base_result(PID, rules, today)
    immigration_note(a, res, "immigration_childcare_childs_status")
    if already_have(a, PID, res):
        return res

    kids = [age for age in a.kids_ages if age < r["child_under_age"]]
    if not kids:
        res.status = Status.UNLIKELY
        res.reasons.append(Reason("cc_needs_child_under_13", False))
        return res

    res.reasons.append(Reason("cc_child_under_13", True, {"children": len(kids)}))

    qualifying = {Activity(x) for x in r["qualifying_activities"]}
    if not (a.activities & qualifying):
        res.status = Status.UNLIKELY
        res.reasons.append(Reason("cc_needs_work_school_or_training", False))
        res.notes.append(Reason("cc_dta_or_dcf_referral_path", None))
        return res
    res.reasons.append(Reason("cc_activity_met", True,
                              {"activities": sorted(x.value for x in a.activities & qualifying)}))

    if a.monthly_income is None:
        res.status = Status.NEEDS_INFO
        res.reasons.append(Reason("income_not_sure", None))
        return res

    size = a.household_size
    limit = limit_for(size, r, r["eligible_pct_smi"])
    res.status = status_vs_limit(a.monthly_income, limit)
    res.reasons.append(income_reason("income_test", a.monthly_income, limit, res.status,
                                     pct_smi=r["eligible_pct_smi"]))
    if res.status != Status.UNLIKELY:
        prio = limit_for(size, r, r["priority_pct_smi"])
        if a.monthly_income.high <= prio:
            res.notes.append(Reason("cc_priority_group", None, {"limit": prio}))
        res.notes.append(Reason("cc_waitlist", None))
        if "dependent_care_fsa" in a.job_benefits:
            res.notes.append(Reason("cc_also_use_dcfsa", None))
    return res
