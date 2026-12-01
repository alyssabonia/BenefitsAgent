"""Federal EITC, Massachusetts EITC (40% of federal), and MA Child and Family Tax Credit.

All screener income is treated as earned income. These are yearly amounts paid at tax time.
"""
from __future__ import annotations

import datetime as dt
from typing import Any

from ..models import Activity, Answers, Filing, MoneyRange, ProgramResult, Reason, Status
from .common import base_result, immigration_note


def qualifying_children(a: Answers, r: dict[str, Any]) -> int:
    n = sum(1 for age in a.kids_ages if age <= r["qualifying_child_max_age"])
    return min(n, r["max_children_counted"])


def _thresholds(kids: int, married: bool, r: dict[str, Any]) -> tuple[float, int, int, int]:
    rate = r["phase_in_pct"][kids] / 100
    mx = r["max_credit"][kids]
    start = r["phaseout_start"]["married" if married else "single"]
    end = r["phaseout_end_single"][kids] + (r["married_end_addition"] if married else 0)
    return rate, mx, start, end


def eitc_amount(annual_earned: int, kids: int, married: bool, r: dict[str, Any]) -> int:
    if kids == 0:
        raise ValueError("childless EITC thresholds are not in the rules config")
    rate, mx, start, end = _thresholds(kids, married, r)
    credit = min(rate * annual_earned, mx)
    if annual_earned > start:
        credit = min(credit, mx * (end - annual_earned) / (end - start))
    return max(0, round(credit))


def eitc_range(annual: MoneyRange, kids: int, married: bool, r: dict[str, Any]) -> MoneyRange:
    """The credit goes up, flattens, then goes down, so test the ends and the corners."""
    rate, mx, start, end = _thresholds(kids, married, r)
    points = {annual.low, annual.high}
    for corner in (round(mx / rate), start):
        if annual.low <= corner <= annual.high:
            points.add(corner)
    values = [eitc_amount(p, kids, married, r) for p in points]
    return MoneyRange(min(values), max(values))


def evaluate_federal(a: Answers, rules: dict[str, Any], today: dt.date) -> ProgramResult:
    pid = "eitc_federal"
    r = rules["programs"][pid]
    res = base_result(pid, rules, today)
    immigration_note(a, res, "immigration_eitc_needs_ssn")
    res.notes.append(Reason("paid_when_you_file_taxes", None, {"tax_year": r["tax_year"]}))
    if a.monthly_income is None:
        res.status = Status.NEEDS_INFO
        res.reasons.append(Reason("income_not_sure", None))
        return res
    if Activity.WORKING not in a.activities and Activity.NONE in a.activities:
        res.status = Status.UNLIKELY
        res.reasons.append(Reason("eitc_needs_work_income", False))
        return res
    kids = qualifying_children(a, r)
    if kids == 0:
        res.status = Status.MAYBE
        res.reasons.append(Reason("eitc_no_qualifying_child_not_estimated", None))
        return res

    married = a.filing == Filing.MARRIED
    if a.filing == Filing.NOT_SURE:
        res.notes.append(Reason("eitc_assumed_single_or_hoh", None))
    annual = a.monthly_income.scale(12)
    est = eitc_range(annual, kids, married, r)
    _, mx, _, end = _thresholds(kids, married, r)
    res.reasons.append(Reason("eitc_income_test", est.high > 0,
                              {"annual_low": annual.low, "annual_high": annual.high,
                               "phaseout_end": end, "kids": kids, "max_credit": mx}))
    if est.high == 0:
        res.status = Status.UNLIKELY
        return res
    res.status = Status.LIKELY if est.low > 0 else Status.MAYBE
    res.estimate, res.estimate_unit = est, "year"
    res.notes.append(Reason("eitc_investment_income_limit", None,
                            {"limit": r["investment_income_limit"]}))
    return res


def evaluate_ma_eitc(a: Answers, rules: dict[str, Any], today: dt.date,
                     federal: ProgramResult) -> ProgramResult:
    pid = "ma_eitc"
    r = rules["programs"][pid]
    res = base_result(pid, rules, today)
    res.notes.append(Reason("paid_when_you_file_taxes", None, {"tax_year": r["tax_year"]}))
    res.status = federal.status
    res.reasons.append(Reason("ma_eitc_follows_federal", None, {"pct": r["pct_of_federal"]}))
    if federal.estimate is not None:
        res.estimate = federal.estimate.scale(r["pct_of_federal"] / 100)
        res.estimate_unit = "year"
    return res


def evaluate_ma_cftc(a: Answers, rules: dict[str, Any], today: dt.date) -> ProgramResult:
    pid = "ma_cftc"
    r = rules["programs"][pid]
    res = base_result(pid, rules, today)
    res.notes.append(Reason("paid_when_you_file_taxes", None, {"tax_year": r["tax_year"]}))
    n = sum(1 for age in a.kids_ages if age < r["child_under_age"])
    if n == 0:
        res.status = Status.UNLIKELY
        res.reasons.append(Reason("cftc_needs_child_under_13", False))
        return res
    res.status = Status.LIKELY
    res.estimate = MoneyRange.exact(n * r["per_child"])
    res.estimate_unit = "year"
    res.reasons.append(Reason("cftc_children", True, {"children": n, "per_child": r["per_child"]}))
    res.notes.append(Reason("cftc_no_income_needed_file_ma_return", None))
    return res
