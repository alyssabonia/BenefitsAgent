import datetime as dt

import pytest

from engine import Activity, Answers, Filing, MoneyRange, Status, evaluate
from engine.programs import snap as snap_mod
from engine.programs.tax_credits import eitc_amount


def run(a, rules, today):
    return evaluate(a, rules, today)


# ---------- Figma persona ----------

def test_awa_snap_range(awa, rules, today):
    r = run(awa, rules, today).get("snap")
    assert r.status == Status.LIKELY
    # 2140 - 20% (428) - 217 std = 1495. No shelter: 808 - ceil(448.5) = 359.
    # Full shelter cap: 1495 - 769 = 726 -> 808 - ceil(217.8) = 590.
    assert (r.estimate.low, r.estimate.high) == (359, 590)
    assert r.estimate_unit == "month"


def test_awa_overall(awa, rules, today):
    s = run(awa, rules, today)
    assert s.get("childcare").status == Status.LIKELY
    assert s.get("wic").status == Status.LIKELY          # Mia is 3
    assert s.get("masshealth").status == Status.LIKELY
    assert s.get("heating").status == Status.LIKELY
    assert s.get("eitc_federal").status == Status.LIKELY
    assert s.get("ma_cftc").estimate == MoneyRange.exact(880)
    # Results start with "likely" programs, child care first among them.
    assert s.results[0].program_id == "childcare"


def test_awa_eitc(awa, rules, today):
    s = run(awa, rules, today)
    fed = s.get("eitc_federal")
    # $25,680/yr, 2 kids, single: past $23,890 phaseout start.
    expected = round(7316 * (58629 - 25680) / (58629 - 23890))
    assert fed.estimate == MoneyRange.exact(expected)
    ma = s.get("ma_eitc")
    assert ma.estimate == MoneyRange.exact(round(expected * 0.4))


# ---------- "Not sure" income ----------

def test_not_sure_income(rules, today):
    a = Answers(household_size=2, kids_ages=[2], monthly_income=None,
                activities={Activity.WORKING})
    s = run(a, rules, today)
    for pid in ("snap", "masshealth", "childcare", "heating", "eitc_federal", "ma_eitc", "wic"):
        assert s.get(pid).status == Status.NEEDS_INFO, pid
    # The child credit needs no income.
    assert s.get("ma_cftc").status == Status.LIKELY


def test_wic_automatic_even_without_income(rules, today):
    a = Answers(household_size=2, kids_ages=[1], monthly_income=None,
                current_benefits={"masshealth"})
    assert run(a, rules, today).get("wic").status == Status.LIKELY


# ---------- SNAP boundaries ----------

@pytest.mark.parametrize("income,expected", [
    (5500, Status.LIKELY),     # exactly at 200% FPL for 4
    (5501, Status.UNLIKELY),
])
def test_snap_gross_limit_boundary(income, expected, rules, today):
    a = Answers(household_size=4, kids_ages=[1, 4, 9], monthly_income=MoneyRange.exact(income))
    r = run(a, rules, today).get("snap")
    # At the limit the benefit may compute to zero, which is also "unlikely".
    if expected == Status.LIKELY:
        assert r.status in (Status.LIKELY, Status.MAYBE, Status.UNLIKELY)
        assert not any(x.code == "gross_income_test" and x.ok is False for x in r.reasons)
    else:
        assert r.status == Status.UNLIKELY


def test_snap_range_straddling_limit_is_maybe(rules, today):
    a = Answers(household_size=1, monthly_income=MoneyRange(1000, 3000))
    r = run(a, rules, today).get("snap")
    assert r.status == Status.MAYBE


def test_snap_minimum_benefit_small_household(rules):
    r = rules["programs"]["snap"]
    assert snap_mod.benefit(2000, 1, r) == 25
    assert snap_mod.benefit(3000, 3, r) == 0          # 808 - 900 -> no minimum for size 3
    assert snap_mod.benefit(2000, 3, r) == 208


def test_snap_zero_income_gets_max(rules, today):
    a = Answers(household_size=4, kids_ages=[1, 2, 3], monthly_income=MoneyRange.exact(0))
    r = run(a, rules, today).get("snap")
    assert r.estimate == MoneyRange.exact(1023)


def test_snap_known_shelter_and_child_care(rules):
    r = rules["programs"]["snap"]
    # 2140 -> 1712 -> -217 -> -300 child care = 1195; shelter 1200 - ceil(597.5)=602 excess.
    net = snap_mod.net_income(2140, 3, r, child_care=300, shelter=1200, use_full_cap=False)
    assert net == 1195 - 602


def test_snap_large_household_needs_info(rules, today):
    a = Answers(household_size=9, kids_ages=[1] * 8, monthly_income=MoneyRange.exact(1000))
    assert run(a, rules, today).get("snap").status == Status.NEEDS_INFO


# ---------- WIC ----------

def test_wic_needs_category(rules, today):
    a = Answers(household_size=2, kids_ages=[8], monthly_income=MoneyRange.exact(1000))
    assert run(a, rules, today).get("wic").status == Status.UNLIKELY


def test_wic_pregnant_counts_unborn(rules, today):
    # 185% FPL for 2 (counting the baby) = ceil(21640 * 1.85 / 12) = 3337.
    a = Answers(household_size=1, pregnant=True, monthly_income=MoneyRange.exact(3337))
    assert run(a, rules, today).get("wic").status == Status.LIKELY
    a = Answers(household_size=1, pregnant=True, monthly_income=MoneyRange.exact(3338))
    assert run(a, rules, today).get("wic").status == Status.UNLIKELY


# ---------- MassHealth ----------

def test_masshealth_parent_includes_disregard(rules, today):
    # Parent of 1 child, size 2: 138% of 21,640 / 12 = 2489 (rounded up).
    a = Answers(household_size=2, kids_ages=[15], monthly_income=MoneyRange.exact(2489))
    r = run(a, rules, today).get("masshealth")
    parent = next(x for x in r.reasons if x.code == "mh_parent")
    assert parent.ok is True
    a = Answers(household_size=2, kids_ages=[15], monthly_income=MoneyRange.exact(2490))
    r = run(a, rules, today).get("masshealth")
    parent = next(x for x in r.reasons if x.code == "mh_parent")
    assert parent.ok is False
    # The child still qualifies (Standard up to 150% + 5).
    child = next(x for x in r.reasons if x.code == "mh_child")
    assert child.ok is True and child.params["plan"] == "standard"
    assert r.status == Status.LIKELY
    assert any(n.code == "connectorcare_may_help_parent" for n in r.notes)


def test_masshealth_child_family_assistance(rules, today):
    # Size 2 at 250% FPL: parent over, child in Family Assistance.
    a = Answers(household_size=2, kids_ages=[6], monthly_income=MoneyRange.exact(4500))
    r = run(a, rules, today).get("masshealth")
    child = next(x for x in r.reasons if x.code == "mh_child")
    assert child.params["plan"] == "family_assistance"
    assert child.ok is True


def test_masshealth_pregnant_200(rules, today):
    # Pregnant, alone: size 2 counting the baby. 205% of 21,640 / 12 = 3697.
    a = Answers(household_size=1, pregnant=True, monthly_income=MoneyRange.exact(3697))
    assert run(a, rules, today).get("masshealth").status == Status.LIKELY
    a = Answers(household_size=1, pregnant=True, monthly_income=MoneyRange.exact(3698))
    assert run(a, rules, today).get("masshealth").status == Status.UNLIKELY


# ---------- Child care ----------

def test_childcare_needs_activity(rules, today):
    a = Answers(household_size=2, kids_ages=[4], monthly_income=MoneyRange.exact(1500),
                activities={Activity.NONE})
    r = run(a, rules, today).get("childcare")
    assert r.status == Status.UNLIKELY
    assert any(n.code == "cc_dta_or_dcf_referral_path" for n in r.notes)


def test_childcare_school_counts(rules, today):
    a = Answers(household_size=2, kids_ages=[4], monthly_income=MoneyRange.exact(1500),
                activities={Activity.SCHOOL})
    r = run(a, rules, today).get("childcare")
    assert r.status == Status.LIKELY
    assert any(n.code == "cc_waitlist" for n in r.notes)
    assert any(n.code == "cc_priority_group" for n in r.notes)


@pytest.mark.parametrize("income,expected", [(12166, Status.LIKELY), (12167, Status.UNLIKELY)])
def test_childcare_85_boundary(income, expected, rules, today):
    a = Answers(household_size=4, kids_ages=[2, 5], monthly_income=MoneyRange.exact(income),
                activities={Activity.WORKING})
    assert run(a, rules, today).get("childcare").status == expected


def test_childcare_no_young_child(rules, today):
    a = Answers(household_size=2, kids_ages=[14], monthly_income=MoneyRange.exact(1000),
                activities={Activity.WORKING})
    assert run(a, rules, today).get("childcare").status == Status.UNLIKELY


def test_childcare_priority_line_matches_chart(rules):
    from engine.programs.childcare import limit_for
    r = rules["programs"]["childcare"]
    # FY27 chart 50% lines for sizes 2-6.
    assert [limit_for(n, r, 50) for n in range(2, 7)] == pytest.approx(
        [4866, 6011, 7156, 8301, 9446], abs=1)


# ---------- Tax credits ----------

@pytest.mark.parametrize("kids,end", [(1, 51593), (2, 58629), (3, 62974)])
def test_eitc_max_and_end(kids, end, rules):
    r = rules["programs"]["eitc_federal"]
    mx = r["max_credit"][kids]
    assert eitc_amount(20000, kids, False, r) == mx
    assert eitc_amount(end, kids, False, r) == 0
    assert eitc_amount(end + 7270, kids, True, r) == 0
    assert eitc_amount(end, kids, True, r) > 0


def test_eitc_phase_in(rules):
    r = rules["programs"]["eitc_federal"]
    assert eitc_amount(10000, 1, False, r) == 3400   # 34%


def test_eitc_range_catches_peak(rules, today):
    # $500-$2,500/mo -> $6,000-$30,000/yr spans phase-in, plateau and phaseout.
    a = Answers(household_size=3, kids_ages=[2, 5], monthly_income=MoneyRange(500, 2500),
                activities={Activity.WORKING})
    r = run(a, rules, today).get("eitc_federal")
    assert r.estimate.high == 7316
    assert r.estimate.low == 2400                     # 40% of 6,000


def test_eitc_over_limit(rules, today):
    a = Answers(household_size=2, kids_ages=[5], monthly_income=MoneyRange.exact(5000),
                activities={Activity.WORKING})
    s = run(a, rules, today)
    assert s.get("eitc_federal").status == Status.UNLIKELY
    assert s.get("ma_eitc").status == Status.UNLIKELY


def test_eitc_kid_age_cutoff(rules, today):
    a = Answers(household_size=2, kids_ages=[19], monthly_income=MoneyRange.exact(1500),
                activities={Activity.WORKING})
    r = run(a, rules, today).get("eitc_federal")
    assert r.status == Status.MAYBE and r.estimate is None


def test_cftc_counts_under_13_only(rules, today):
    a = Answers(household_size=4, kids_ages=[12, 13, 2], monthly_income=MoneyRange.exact(9000))
    assert run(a, rules, today).get("ma_cftc").estimate == MoneyRange.exact(880)


# ---------- Heating ----------

@pytest.mark.parametrize("monthly,expected", [(7213, Status.LIKELY), (7214, Status.UNLIKELY)])
def test_heating_boundary(monthly, expected, rules, today):
    # Size 3 limit $86,561/yr: 7213 x 12 = 86,556 (under), 7214 x 12 = 86,568 (over).
    a = Answers(household_size=3, kids_ages=[1, 2], monthly_income=MoneyRange.exact(monthly))
    assert run(a, rules, today).get("heating").status == expected


# ---------- Cross-cutting ----------

def test_already_have(awa, rules, today):
    awa.current_benefits = {"snap", "masshealth"}
    s = run(awa, rules, today)
    assert s.get("snap").status == Status.ALREADY_HAVE
    assert s.get("masshealth").status == Status.ALREADY_HAVE
    assert s.get("wic").status == Status.LIKELY      # automatic via SNAP
    assert s.results[-1].status == Status.ALREADY_HAVE


def test_immigration_question_never_changes_status(awa, rules, today):
    before = {r.program_id: r.status for r in run(awa, rules, today).results}
    awa.immigration_question = True
    after_s = run(awa, rules, today)
    assert {r.program_id: r.status for r in after_s.results} == before
    assert any(n.code.startswith("immigration_") for n in after_s.get("snap").notes)


def test_stale_rules_flagged(awa, rules):
    s = evaluate(awa, rules, dt.date(2027, 12, 1))
    snap = s.get("snap")
    assert snap.rules_out_of_date
    assert not snap.rules_verified
    assert any(n.code == "rules_may_be_out_of_date" for n in snap.notes)


def test_every_result_has_sources(awa, rules, today):
    for r in run(awa, rules, today).results:
        assert r.sources, r.program_id


def test_dependent_care_hint(awa, rules, today):
    awa.job_benefits = {"dependent_care_fsa"}
    s = run(awa, rules, today)
    assert [h.code for h in s.job_hints] == ["dcfsa_pay_child_care_pretax"]


def test_bad_answers_rejected():
    with pytest.raises(ValueError):
        Answers(household_size=1, kids_ages=[3])
    with pytest.raises(ValueError):
        MoneyRange(10, 5)


def test_married_filing_widens_eitc(rules, today):
    single = Answers(household_size=3, kids_ages=[3, 6], monthly_income=MoneyRange.exact(4500),
                     activities={Activity.WORKING})
    married = Answers(household_size=4, kids_ages=[3, 6], monthly_income=MoneyRange.exact(4500),
                      activities={Activity.WORKING}, filing=Filing.MARRIED)
    a = run(single, rules, today).get("eitc_federal").estimate.high
    b = run(married, rules, today).get("eitc_federal").estimate.high
    assert b > a
