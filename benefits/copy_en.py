"""English words for every code the engine returns.

Each language gets its own file written for that language (not a translation of this one).
A test checks that every code the engine can return has words here.
"""
from __future__ import annotations

from typing import Any, Callable


def money(n: int | float) -> str:
    return f"${round(n):,}"


def money_range(low: int, high: int) -> str:
    return money(low) if low == high else f"{money(low)}–{money(high)}"


def _income(p: dict[str, Any], per: str = "a month") -> str:
    return money_range(p["income_low"], p["income_high"]) + " " + per


STATUS = {
    "likely": "You likely qualify",
    "maybe": "You might qualify",
    "needs_info": "We need a bit more to tell",
    "unlikely": "You likely don't qualify right now",
    "already_have": "You already get this",
}

# A short word for the pill next to each reason (Figma: "Qualified").
REASON_PILL = {True: "Qualified", False: "Not a fit", None: "Not sure yet"}
# Reasons that only explain something; they get no pill.
INFO_ONLY = {"already_getting", "ma_eitc_follows_federal", "household_too_large_for_estimate",
             "eitc_no_qualifying_child_not_estimated"}

WHY_TITLE = {"likely": "Why you qualify", "maybe": "Why you might qualify", "needs_info": "What we checked",
             "unlikely": "What we checked", "already_have": "What we checked"}

T = Callable[[dict[str, Any]], str]

REASONS: dict[str, T] = {
    "already_getting": lambda p: "You told us you already get this.",
    "income_not_sure": lambda p: "You weren't sure about your income. Add a rough amount to see if you qualify.",
    "household_too_large_for_estimate": lambda p: (
        f"For a household of {p['size']}, the office works out the amount. You can still apply."),
    "gross_income_test": lambda p: (
        f"Your income ({_income(p)}) is compared with the limit of {money(p['limit'])} a month."),
    "benefit_would_be_zero": lambda p: "With your income, the monthly amount would work out to $0.",
    "wic_needs_pregnancy_or_child_under_5": lambda p: "WIC is for pregnant moms, new moms and kids under 5.",
    "wic_category_met": lambda p: (
        "You're pregnant." if p.get("pregnant") and not p.get("children_under_5") else
        "You have a child under 5." if not p.get("pregnant") else
        "You're pregnant and you have a child under 5."),
    "wic_automatic_from_program": lambda p: (
        "You get " + ", ".join(PROGRAM_SHORT.get(x, x) for x in p["programs"])
        + ", so you qualify on income automatically."),
    "income_test": lambda p: (
        f"Your income ({_income(p)}) is compared with the limit of {money(p['limit'])} a month."),
    "income_test_annual": lambda p: (
        f"Your income (about {_income(p, 'a year')}) is compared with the limit of {money(p['limit'])} a year."),
    "mh_parent": lambda p: (
        "You: " + {"likely": "your income fits the limit for parents.",
                   "maybe": "your income is close to the limit for parents.",
                   "unlikely": "your income is over the limit for parents."}[p["status"]]),
    "mh_parent_pregnant": lambda p: (
        "You: " + {"likely": "your income fits the higher limit for pregnancy.",
                   "maybe": "your income is close to the limit for pregnancy.",
                   "unlikely": "your income is over the limit for pregnancy."}[p["status"]]),
    "mh_child": lambda p: (
        f"Your child age {p['age']}: " + {
            "likely": "fits the limit" + (" (Family Assistance)." if p["plan"] == "family_assistance" else "."),
            "maybe": "may fit the limit.",
            "unlikely": "over the limit."}[p["status"]]),
    "cc_needs_child_under_13": lambda p: "Child care help is for kids under 13.",
    "cc_child_under_13": lambda p: "Your child is under 13." if p["children"] == 1 else "Your children are under 13.",
    "cc_needs_work_school_or_training": lambda p: "You need to be working, in school or in job training.",
    "cc_activity_met": lambda p: "You're " + " and ".join(
        {"working": "working", "school": "in school", "training": "in job training"}[a] for a in p["activities"]) + ".",
    "eitc_needs_work_income": lambda p: "This credit is for money you earn from work.",
    "eitc_no_qualifying_child_not_estimated": lambda p: (
        "Your kids are 19 or older, so the amount is smaller. A free tax helper can work it out."),
    "eitc_income_test": lambda p: (
        f"Your yearly pay (about {money_range(p['annual_low'], p['annual_high'])}) with "
        f"{p['kids']} {'child' if p['kids'] == 1 else 'children'} counts. The credit stops at {money(p['phaseout_end'])}."),
    "ma_eitc_follows_federal": lambda p: f"Massachusetts adds {p['pct']}% of your federal credit.",
    "cftc_needs_child_under_13": lambda p: "This credit is for kids under 13.",
    "cftc_children": lambda p: (
        f"{money(p['per_child'])} for each child under 13 ({p['children']})."),
}

NOTES: dict[str, T] = {
    "rules_may_be_out_of_date": lambda p: (
        f"These rules were set through {p['valid_until']}. Numbers may have changed. Check the source link."),
    "immigration_snap_kids_may_qualify": lambda p: (
        "If some people in your home aren't citizens, your kids may still qualify. You don't have to "
        "give your own status to apply for them."),
    "immigration_wic_no_status_check": lambda p: "WIC doesn't ask about immigration status.",
    "immigration_masshealth_kids_and_pregnancy_covered": lambda p: (
        "Kids and pregnant people can often get some coverage whatever their status. MassHealth can tell you more."),
    "immigration_childcare_childs_status": lambda p: "For child care help, your child's status is what counts.",
    "immigration_eitc_needs_ssn": lambda p: (
        "The federal credit needs a Social Security number that's valid for work. "
        "A free tax helper can tell you what applies to you."),
    "immigration_heating_ask_agency": lambda p: "Ask your local agency what papers they need.",
    "shelter_cost_unknown_range_wider": lambda p: (
        "Add your rent and utilities to narrow this down. Higher housing costs mean more food money."),
    "child_care_cost_can_raise_benefit": lambda p: "What you pay for child care can raise this amount.",
    "snap_also_qualifies_wic": lambda p: "Once you get SNAP, you qualify for WIC on income automatically.",
    "connectorcare_may_help_parent": lambda p: (
        "If you're over the MassHealth limit, the Health Connector may have low-cost plans for you."),
    "cc_dta_or_dcf_referral_path": lambda p: (
        "If you get TAFDC (cash help) or work with DCF, you may get child care another way. Ask your caseworker."),
    "cc_priority_group": lambda p: "Your income puts you in a priority group, which can mean a shorter wait.",
    "cc_waitlist": lambda p: "There's a waitlist. You sign up now and they contact you when a spot opens.",
    "cc_also_use_dcfsa": lambda p: "Your job's dependent care account can cover costs while you wait.",
    "paid_when_you_file_taxes": lambda p: f"Paid when you file your {p['tax_year']} taxes.",
    "eitc_assumed_single_or_hoh": lambda p: "We assumed you file as single or head of household.",
    "eitc_investment_income_limit": lambda p: (
        f"Doesn't apply if you have more than {money(p['limit'])} a year from investments."),
    "heating_season": lambda p: "Heating season is November 1 to April 30. Apply every year.",
    "heating_renters_qualify": lambda p: "Renters can apply too, even if heat is included in your rent.",
    "cftc_no_income_needed_file_ma_return": lambda p: (
        "You don't need income to get it. You do need to file a Massachusetts tax return."),
}

PROGRAM_SHORT = {"snap": "SNAP", "masshealth": "MassHealth", "tafdc": "TAFDC", "wic": "WIC"}

JOB_HINTS = {
    "dcfsa_pay_child_care_pretax": (
        "Dependent care account",
        "Set aside money from your paycheck before taxes to pay for child care. Ask your employer to sign you up."),
}


def reason_text(code: str, params: dict[str, Any], *, note: bool = False) -> str:
    table = NOTES if note else REASONS
    fn = table.get(code)
    return fn(params) if fn else ""
