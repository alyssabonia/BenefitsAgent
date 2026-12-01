"""Entry point: answers in, program results out. Pure code, no AI."""
from __future__ import annotations

import datetime as dt
from typing import Any

from .models import STATUS_RANK, Answers, JobBenefitHint, Screening
from .programs import childcare, heating, masshealth, snap, tax_credits, wic
from .rules import load_rules


def evaluate(answers: Answers, rules: dict[str, Any] | None = None,
             today: dt.date | None = None) -> Screening:
    rules = rules or load_rules()
    today = today or dt.date.today()

    fed = tax_credits.evaluate_federal(answers, rules, today)
    results = [
        childcare.evaluate(answers, rules, today),
        snap.evaluate(answers, rules, today),
        wic.evaluate(answers, rules, today),
        masshealth.evaluate(answers, rules, today),
        heating.evaluate(answers, rules, today),
        fed,
        tax_credits.evaluate_ma_eitc(answers, rules, today, fed),
        tax_credits.evaluate_ma_cftc(answers, rules, today),
    ]
    # Stable sort: most likely first, original order (child care first) within a status.
    results.sort(key=lambda r: -STATUS_RANK[r.status] if r.status.value != "already_have" else 0)

    hints = []
    if "dependent_care_fsa" in answers.job_benefits:
        hints.append(JobBenefitHint("dcfsa_pay_child_care_pretax"))
    return Screening(results=results, job_hints=hints,
                     rules_version=str(rules["meta"]["rules_version"]))
