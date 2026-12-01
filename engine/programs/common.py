from __future__ import annotations

import datetime as dt
from typing import Any

from ..models import Answers, MoneyRange, ProgramResult, Reason, Status
from ..rules import is_out_of_date


def base_result(pid: str, rules: dict[str, Any], today: dt.date) -> ProgramResult:
    block = rules["programs"][pid]
    stale = is_out_of_date(block, today)
    verification = block["verification"]
    if verification != "needs_verify" and block.get("needs_verify"):
        # Core numbers came from a source, but some pieces still need checking.
        verification = f"{verification}_partial"
    res = ProgramResult(
        program_id=pid,
        status=Status.NEEDS_INFO,
        sources=list(block["sources"]),
        apply_url=block.get("apply_url"),
        verification=verification,
        rules_out_of_date=stale,
    )
    if stale:
        res.notes.append(Reason("rules_may_be_out_of_date", None,
                                {"valid_until": str(block["valid_until"])}))
    return res


def status_vs_limit(income: MoneyRange, limit: int) -> Status:
    """At or under the limit for the whole range -> likely; part of it -> maybe."""
    if income.high <= limit:
        return Status.LIKELY
    if income.low <= limit:
        return Status.MAYBE
    return Status.UNLIKELY


def income_reason(code: str, income: MoneyRange, limit: int, status: Status, **extra: Any) -> Reason:
    ok = {Status.LIKELY: True, Status.UNLIKELY: False}.get(status)
    return Reason(code, ok, {"income_low": income.low, "income_high": income.high,
                             "limit": limit, **extra})


def already_have(answers: Answers, pid: str, res: ProgramResult) -> bool:
    if pid in answers.current_benefits:
        res.status = Status.ALREADY_HAVE
        res.reasons.append(Reason("already_getting", True))
        return True
    return False


def needs_income(answers: Answers, res: ProgramResult) -> bool:
    if answers.monthly_income is None:
        res.status = Status.NEEDS_INFO
        res.reasons.append(Reason("income_not_sure", None))
        return True
    return False


def immigration_note(answers: Answers, res: ProgramResult, code: str) -> None:
    if answers.immigration_question:
        res.notes.append(Reason(code, None))
