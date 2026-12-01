"""Turn screener answers into engine input, and engine results into what screens show.

Screens never compute anything; they show what's built here.
"""
from __future__ import annotations

import datetime as dt
from dataclasses import asdict, dataclass, field
from typing import Any

from engine import Activity, Answers, Filing, MoneyRange, Status, evaluate
from engine.models import ProgramResult, Screening

from . import copy_en as C
from .content import ORDER, PROGRAMS, TRACK_WORDS

PAY_TYPES = [
    ("one_job", "A paycheck from one job"),
    ("more_jobs", "More than one job"),
    ("cash_tips", "Cash or tips"),
    ("not_sure", "I'm not sure / it varies"),
]
ACTIVITIES = [("working", "Working"), ("school", "In school"), ("training", "In job training"),
              ("looking", "Looking for work"), ("none", "None of these right now")]
CURRENT = [("snap", "SNAP"), ("masshealth", "MassHealth"), ("wic", "WIC"), ("tafdc", "Cash assistance (TAFDC)"),
           ("childcare", "Child care help"), ("heating", "Heating help"), ("none", "None of these")]
# Second line under an option, as in Figma ("Health insurance through the state").
OPTION_SUB = {"snap": "Money for groceries on an EBT card", "masshealth": "Health insurance through the state",
              "wic": "Food for moms and kids under 5", "tafdc": "Monthly cash help from DTA",
              "childcare": "Help paying for daycare or after-school", "heating": "Help with winter heating bills",
              "dependent_care_fsa": "Pay for child care with money before taxes"}
JOB = [("dependent_care_fsa", "Dependent care account (FSA)"), ("health_insurance", "Health insurance"),
       ("none", "None / not sure")]


def blank_answers() -> dict[str, Any]:
    return {"household_size": 0, "kids_ages": [], "pregnant": False,
            "pay_type": "", "income_mode": "amount", "income": None, "income_low": None, "income_high": None,
            "activities": [], "married": "", "current_benefits": [], "job_benefits": [],
            "rent": None, "child_care_cost": None, "immigration": None}


def _int(v: Any) -> int | None:
    if v is None or v == "":
        return None
    try:
        n = int(round(float(str(v).replace("$", "").replace(",", "").strip())))
    except ValueError:
        return None
    return n if n >= 0 else None


def income_range(d: dict[str, Any]) -> MoneyRange | None:
    mode = d.get("income_mode", "amount")
    if mode == "skip":
        return None
    if mode == "range":
        lo, hi = _int(d.get("income_low")), _int(d.get("income_high"))
        if lo is None and hi is None:
            return None
        lo, hi = lo if lo is not None else hi, hi if hi is not None else lo
        return MoneyRange(min(lo, hi), max(lo, hi))  # type: ignore[arg-type]
    n = _int(d.get("income"))
    return None if n is None else MoneyRange.exact(n)


def to_answers(d: dict[str, Any]) -> Answers:
    kids = [int(a) for a in d.get("kids_ages", []) if str(a).strip() != ""]
    size = max(int(d.get("household_size") or 0), 1 + len(kids))
    married = d.get("married")
    return Answers(
        household_size=size,
        kids_ages=kids,
        pregnant=bool(d.get("pregnant")),
        monthly_income=income_range(d),
        activities={Activity(a) for a in d.get("activities", [])},
        filing=Filing.MARRIED if married == "yes" else Filing.SINGLE if married == "no" else Filing.NOT_SURE,
        current_benefits=set(d.get("current_benefits", [])) - {"none"},
        job_benefits=set(d.get("job_benefits", [])) - {"none"},
        monthly_child_care_cost=_int(d.get("child_care_cost")),
        monthly_shelter_cost=_int(d.get("rent")),
        immigration_question=d.get("immigration"),
    )


def screen(d: dict[str, Any], today: dt.date | None = None) -> Screening:
    return evaluate(to_answers(d), today=today)


# ---------- what the Programs screen shows ----------

STATUS_KIND = {  # used only for the pill's look; the words carry the meaning
    "likely": "good", "maybe": "warn", "needs_info": "info", "unlikely": "muted", "already_have": "muted",
}


@dataclass
class Card:
    id: str = ""
    name: str = ""
    blurb: str = ""
    status: str = ""
    status_text: str = ""
    status_kind: str = ""
    you_get: str = ""
    you_get_sub: str = ""
    your_time: str = ""
    apply_by: str = ""
    still_do: str = ""
    start_here: bool = False
    href: str = ""


@dataclass
class Line:
    text: str = ""
    pill: str = ""
    kind: str = ""


@dataclass
class Detail:
    id: str = ""
    name: str = ""
    agency: str = ""
    blurb: str = ""
    status_text: str = ""
    status_kind: str = ""
    you_get: str = ""
    your_time: str = ""
    wait: str = ""
    why_title: str = ""
    reasons: list[Line] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    sources: list[str] = field(default_factory=list)
    site_name: str = ""
    site_url: str = ""
    phone: str = ""
    can_apply: bool = True
    out_of_date: bool = False


def estimate_text(r: ProgramResult) -> str:
    if r.estimate is None or r.status in (Status.UNLIKELY, Status.NEEDS_INFO):
        return ""
    unit = {"month": " / month", "year": " / year"}.get(r.estimate_unit or "", "")
    prefix = "Up to " if r.status == Status.MAYBE and r.estimate.low == 0 else ""
    if prefix:
        return prefix + C.money(r.estimate.high) + unit
    return C.money_range(r.estimate.low, r.estimate.high) + unit


def card_for(r: ProgramResult, start_here: bool = False) -> Card:
    p = PROGRAMS[r.program_id]
    est = estimate_text(r)
    return Card(
        id=p.id, name=p.name, blurb=p.blurb, status=r.status.value,
        status_text=C.STATUS[r.status.value], status_kind=STATUS_KIND[r.status.value],
        you_get=est or p.you_get, you_get_sub=p.estimate_note if est else p.you_get_sub,
        your_time=p.your_time, apply_by=p.apply_by, still_do=p.still_do,
        start_here=start_here, href=f"/program/{p.id}",
    )


@dataclass
class Results:
    headline: str = ""
    summary: str = ""
    monthly: list[Card] = field(default_factory=list)
    tax: list[Card] = field(default_factory=list)
    need_info: list[Card] = field(default_factory=list)
    not_now: list[Card] = field(default_factory=list)
    already: list[Card] = field(default_factory=list)
    job_hints: list[Line] = field(default_factory=list)


def results(s: Screening) -> Results:
    by_id = {r.program_id: r for r in s.results}
    out = Results()
    hopeful = (Status.LIKELY, Status.MAYBE)
    start = next((pid for pid in ORDER if by_id[pid].status == Status.LIKELY
                  and PROGRAMS[pid].group == "monthly"), None)
    for pid in ORDER:
        r = by_id[pid]
        card = card_for(r, start_here=(pid == start))
        if r.status in hopeful:
            (out.tax if PROGRAMS[pid].group == "tax" else out.monthly).append(card)
        elif r.status == Status.NEEDS_INFO:
            out.need_info.append(card)
        elif r.status == Status.ALREADY_HAVE:
            out.already.append(card)
        else:
            out.not_now.append(card)
    # Likely before maybe, keeping the program order otherwise.
    rank = {"likely": 0, "maybe": 1}
    out.monthly.sort(key=lambda c: rank[c.status])
    out.tax.sort(key=lambda c: rank[c.status])

    n = len(out.monthly) + len(out.tax)
    out.headline = (f"Based on your answers, you may qualify for {n} program{'s' if n != 1 else ''}."
                    if n else "We didn't find a program that fits yet.")
    bits = []
    snap = by_id["snap"]
    if snap.status in hopeful and snap.estimate:
        bits.append(f"Food money: about {estimate_text(snap).replace(' / month', ' a month')}")
    tax_total = [by_id[p].estimate for p in ("eitc_federal", "ma_eitc", "ma_cftc")
                 if by_id[p].status in hopeful and by_id[p].estimate]
    if tax_total:
        lo, hi = sum(e.low for e in tax_total), sum(e.high for e in tax_total)
        bits.append(f"at tax time: about {C.money_range(lo, hi)}")
    extras = [HELP_WITH[c.id] for c in out.monthly if c.id in HELP_WITH]
    if extras:
        bits.append("plus help with " + _join(extras))
    out.summary = (_cap("; ".join(bits)) + ".") if bits else ""
    if not n and out.need_info:
        out.summary = "Add a rough monthly income to see more."
    out.job_hints = [Line(C.JOB_HINTS[h.code][0], C.JOB_HINTS[h.code][1], "") for h in s.job_hints]
    return out


HELP_WITH = {"childcare": "child care", "wic": "food (WIC)", "masshealth": "health coverage", "heating": "heating"}


def apply_name(name: str) -> str:
    """"Child care help" -> "child care help"; "SNAP" and "MassHealth" stay as they are."""
    if name.startswith("Massachusetts") or not (len(name) > 1 and name[1].islower() and " " in name):
        return name
    return name[0].lower() + name[1:]


def _join(xs: list[str]) -> str:
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]


def _cap(s: str) -> str:
    return s[:1].upper() + s[1:]


def detail(s: Screening, pid: str) -> Detail:
    r = s.get(pid)
    p = PROGRAMS[pid]
    reasons = [Line(C.reason_text(x.code, x.params), "" if x.code in C.INFO_ONLY else C.REASON_PILL[x.ok],
                    "" if x.code in C.INFO_ONLY else {True: "good", False: "muted", None: "info"}[x.ok])
               for x in r.reasons]
    return Detail(
        id=pid, name=p.name, agency=p.agency, blurb=p.blurb,
        status_text=C.STATUS[r.status.value], status_kind=STATUS_KIND[r.status.value],
        you_get=estimate_text(r) or p.you_get, your_time=p.your_time, wait=p.wait,
        why_title=C.WHY_TITLE[r.status.value], reasons=[x for x in reasons if x.text],
        notes=[t for t in (C.reason_text(n.code, n.params, note=True) for n in r.notes) if t],
        sources=list(r.sources), site_name=p.site_name, site_url=p.site_url, phone=p.phone,
        can_apply=r.status != Status.ALREADY_HAVE, out_of_date=r.rules_out_of_date,
    )


# ---------- "Your answers, ready to copy" on the application helper ----------

def prefill(d: dict[str, Any], pid: str) -> list[Line]:
    a = to_answers(d)
    wants = PROGRAMS[pid].prefill
    rows: list[Line] = []
    if "household" in wants:
        rows.append(Line("People in your household", str(a.household_size)))
    if "kids" in wants and a.kids_ages:
        rows.append(Line("Children's ages", ", ".join(str(k) for k in a.kids_ages)))
    if "pregnant" in wants and a.pregnant:
        rows.append(Line("Pregnant", "Yes"))
    if "income" in wants:
        inc = a.monthly_income
        rows.append(Line("Monthly income before taxes",
                         "Not sure yet" if inc is None else C.money_range(inc.low, inc.high)))
    if "pay_type" in wants and d.get("pay_type"):
        rows.append(Line("How you're paid", dict(PAY_TYPES)[d["pay_type"]]))
    if "activity" in wants and a.activities:
        rows.append(Line("Work or school", ", ".join(dict(ACTIVITIES)[x.value] for x in sorted(a.activities))))
    if "rent" in wants and a.monthly_shelter_cost is not None:
        rows.append(Line("Rent and utilities a month", C.money(a.monthly_shelter_cost)))
    if "child_care_cost" in wants and a.monthly_child_care_cost is not None:
        rows.append(Line("Child care cost a month", C.money(a.monthly_child_care_cost)))
    if "current_benefits" in wants and a.current_benefits:
        rows.append(Line("Benefits you get now", ", ".join(dict(CURRENT).get(x, x) for x in sorted(a.current_benefits))))
    return rows


# ---------- My applications ----------

@dataclass
class Tracked:
    id: str = ""
    name: str = ""
    status: str = ""
    status_text: str = ""
    status_kind: str = ""
    next_date: str = ""
    note: str = ""
    href: str = ""


TRACK_KIND = {"approved": "good", "need_more_info": "warn", "on_waitlist": "info", "not_approved": "bad",
              "submitted": "info", "in_person": "warn", "started": "muted", "not_started": "muted"}


def tracked(rows: list[dict]) -> list[Tracked]:
    out = []
    for r in rows:
        if r["program_id"] not in PROGRAMS:
            continue
        out.append(Tracked(id=r["program_id"], name=PROGRAMS[r["program_id"]].name, status=r["status"],
                           status_text=TRACK_WORDS.get(r["status"], r["status"]),
                           status_kind=TRACK_KIND.get(r["status"], "muted"),
                           next_date=r.get("next_date") or "", note=r.get("note") or "",
                           href=f"/program/{r['program_id']}"))
    return out


def as_dicts(items: list[Any]) -> list[dict]:
    return [asdict(x) for x in items]


# ---------- "Your answers, ready to copy" grouped as in Figma 09 ----------

# (section title, the quick-question step that edits it, the rows it holds)
ANSWER_GROUPS = [
    ("Household", 1, ["People in your household", "Children's ages", "Pregnant"]),
    ("Income", 3, ["Monthly income before taxes", "How you're paid"]),
    ("Work or school", 6, ["Work or school"]),
    ("Costs", 7, ["Rent and utilities a month", "Child care cost a month"]),
    ("Benefits", 4, ["Benefits you get now"]),
]


@dataclass
class AnswerRow:
    kind: str = ""        # "head" or "row"
    text: str = ""
    value: str = ""
    step: int = 0
    highlight: bool = False


def answer_rows(d: dict[str, Any], pid: str, income_ok: bool = False) -> list[AnswerRow]:
    rows = {r.text: r.pill for r in prefill(d, pid)}
    out: list[AnswerRow] = []
    for title, step, keys in ANSWER_GROUPS:
        present_keys = [k for k in keys if k in rows]
        if not present_keys:
            continue
        out.append(AnswerRow("head", title, "", step))
        out += [AnswerRow("row", k, rows[k], step, k.startswith("Monthly income") and not income_ok)
                for k in present_keys]
    return out


def next_up(s: Screening, exclude: set[str]) -> Card | None:
    """The next program worth applying for: likely first, monthly help before tax time."""
    r = results(s)
    return next((c for c in r.monthly + r.tax if c.id not in exclude), None)
