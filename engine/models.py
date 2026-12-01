"""Data types for the eligibility engine.

The engine returns codes, not English sentences, so each language can be
written on its own (see the UI's copy files). Nothing here imports Reflex.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class Status(str, Enum):
    LIKELY = "likely"            # "You likely qualify"
    MAYBE = "maybe"              # "You might qualify"
    UNLIKELY = "unlikely"        # "You likely don't qualify right now"
    ALREADY_HAVE = "already_have"
    NEEDS_INFO = "needs_info"    # "We need a bit more to tell"


# Order used to pick the "best" status for one program with several members.
STATUS_RANK = {
    Status.ALREADY_HAVE: 5,
    Status.LIKELY: 4,
    Status.MAYBE: 3,
    Status.NEEDS_INFO: 2,
    Status.UNLIKELY: 1,
}


class Activity(str, Enum):
    WORKING = "working"
    SCHOOL = "school"
    TRAINING = "training"
    LOOKING = "looking"          # looking for work
    NONE = "none"


class Filing(str, Enum):
    SINGLE = "single"            # single or head of household
    MARRIED = "married"          # married filing jointly
    NOT_SURE = "not_sure"


@dataclass(frozen=True)
class MoneyRange:
    low: int
    high: int

    def __post_init__(self) -> None:
        if self.low < 0 or self.high < 0:
            raise ValueError("money cannot be negative")
        if self.low > self.high:
            raise ValueError("low must be <= high")

    @classmethod
    def exact(cls, amount: int) -> "MoneyRange":
        return cls(amount, amount)

    def scale(self, factor: float) -> "MoneyRange":
        return MoneyRange(round(self.low * factor), round(self.high * factor))


@dataclass
class Answers:
    """What the screener collects. All income is monthly gross, before taxes."""

    household_size: int
    kids_ages: list[int] = field(default_factory=list)
    pregnant: bool = False
    # None means "I'm not sure / it varies" with no estimate given.
    monthly_income: MoneyRange | None = None
    activities: set[Activity] = field(default_factory=set)
    filing: Filing = Filing.NOT_SURE
    current_benefits: set[str] = field(default_factory=set)   # program ids + "tafdc"
    job_benefits: set[str] = field(default_factory=set)       # e.g. "dependent_care_fsa"
    monthly_child_care_cost: int | None = None
    monthly_shelter_cost: int | None = None                  # rent/mortgage + utilities
    # Optional question. Only adds cautions; never changes a status.
    immigration_question: bool | None = None

    def __post_init__(self) -> None:
        if self.household_size < 1:
            raise ValueError("household_size must be at least 1")
        if any(a < 0 or a > 25 for a in self.kids_ages):
            raise ValueError("kids_ages must be between 0 and 25")
        if self.household_size < 1 + len(self.kids_ages):
            raise ValueError("household_size must include the parent and every child listed")


@dataclass(frozen=True)
class Reason:
    code: str
    ok: bool | None = None          # True = a rule she meets, False = a rule she misses
    params: dict[str, Any] = field(default_factory=dict)


@dataclass
class ProgramResult:
    program_id: str
    status: Status
    estimate: MoneyRange | None = None
    estimate_unit: str | None = None   # "month" | "year" | None
    reasons: list[Reason] = field(default_factory=list)
    notes: list[Reason] = field(default_factory=list)
    sources: list[str] = field(default_factory=list)
    apply_url: str | None = None
    verification: str = "needs_verify"
    rules_out_of_date: bool = False

    @property
    def rules_verified(self) -> bool:
        """True when the numbers came from a source and are in date.

        "_partial" means the core numbers are sourced but a listed piece still needs checking.
        """
        return (not self.verification.startswith("needs_verify")) and not self.rules_out_of_date


@dataclass
class JobBenefitHint:
    code: str
    params: dict[str, Any] = field(default_factory=dict)


@dataclass
class Screening:
    results: list[ProgramResult]
    job_hints: list[JobBenefitHint]
    rules_version: str

    def get(self, program_id: str) -> ProgramResult:
        for r in self.results:
            if r.program_id == program_id:
                return r
        raise KeyError(program_id)
