"""The layer between the engine and the screens: words, cards, prefill, tracker."""
import datetime as dt
import itertools

import pytest

from benefits import copy_en as C
from benefits import present as P
from benefits.content import ORDER, PROGRAMS
from engine.rules import PROGRAM_IDS

TODAY = dt.date(2026, 12, 1)

AWA = dict(P.blank_answers(), household_size=3, kids_ages=[7, 3], pay_type="cash_tips",
           income_mode="amount", income=2140, activities=["working"])


def test_every_program_has_content():
    assert set(PROGRAMS) == set(PROGRAM_IDS) == set(ORDER)
    for p in PROGRAMS.values():
        assert p.documents and p.site_steps and p.site_url.startswith("https://"), p.id


def _all_screenings():
    """A spread of households that reaches every code the engine can return."""
    for size_kids, income, pregnant, acts, current, married, imm, out_of_date, rent in itertools.product(
            [(1, []), (2, [0]), (3, [7, 3]), (2, [15]), (2, [19]), (9, [1] * 8)],
            [None, ("amount", 0), ("amount", 2140), ("amount", 4500), ("amount", 4550), ("amount", 20000), ("range", (500, 6000))],
            [False, True], [["working"], ["none"], ["school"]],
            [[], ["snap"], ["masshealth", "childcare", "heating", "wic"]],
            ["", "yes"], [None, True], [False, True], [None, 0]):
        size, kids = size_kids
        d = dict(P.blank_answers(), household_size=size, kids_ages=kids, pregnant=pregnant, activities=acts,
                 current_benefits=current, married=married, immigration=imm, rent=rent,
                 job_benefits=["dependent_care_fsa"] if imm else [])
        if income is None:
            d["income_mode"] = "skip"
        elif income[0] == "range":
            d.update(income_mode="range", income_low=income[1][0], income_high=income[1][1])
        else:
            d.update(income_mode="amount", income=income[1])
        yield d, P.screen(d, today=dt.date(2028, 1, 1) if out_of_date else TODAY)


def test_every_engine_code_has_words():
    seen_r, seen_n = set(), set()
    for d, s in _all_screenings():
        for r in s.results:
            for x in r.reasons:
                seen_r.add(x.code)
                assert C.reason_text(x.code, x.params), x.code
            for n in r.notes:
                seen_n.add(n.code)
                assert C.reason_text(n.code, n.params, note=True), n.code
        # And every screen builds without error.
        P.results(s)
        for pid in ORDER:
            P.detail(s, pid)
            P.prefill(d, pid)
    # The spread really did reach (nearly) everything we wrote words for.
    assert set(C.REASONS) - seen_r == set()
    assert set(C.NOTES) - seen_n == set()


def test_awa_programs_screen():
    r = P.results(P.screen(AWA, today=TODAY))
    ids = [c.id for c in r.monthly]
    assert ids[0] == "childcare" and r.monthly[0].start_here
    assert sum(c.start_here for c in r.monthly + r.tax) == 1
    assert ids == ["childcare", "snap", "wic", "masshealth", "heating"]
    assert [c.id for c in r.tax] == ["eitc_federal", "ma_eitc", "ma_cftc"]
    snap = next(c for c in r.monthly if c.id == "snap")
    assert snap.you_get == "$359–$590 / month"
    assert snap.status_text == "You likely qualify"
    assert r.headline == "Based on your answers, you may qualify for 8 programs."
    assert "Food money: about $359–$590 a month" in r.summary
    assert "at tax time: about $10,595" in r.summary   # 6,939 + 2,776 + 880


def test_not_sure_income_screen():
    d = dict(AWA, income_mode="skip")
    r = P.results(P.screen(d, today=TODAY))
    assert {c.id for c in r.need_info} >= {"snap", "childcare", "masshealth"}
    assert [c.id for c in r.tax] == ["ma_cftc"]


def test_income_range_input():
    d = dict(AWA, income_mode="range", income_low="1,800", income_high="$2,600")
    assert P.income_range(d).low == 1800 and P.income_range(d).high == 2600
    d = dict(AWA, income_mode="range", income_low="3000", income_high="1000")
    assert (P.income_range(d).low, P.income_range(d).high) == (1000, 3000)
    assert P.income_range(dict(AWA, income="abc")) is None


def test_household_size_never_smaller_than_kids():
    a = P.to_answers(dict(AWA, household_size=1))
    assert a.household_size == 3


def test_detail_words():
    d = P.detail(P.screen(AWA, today=TODAY), "childcare")
    assert d.status_text == "You likely qualify"
    texts = [x.text for x in d.reasons]
    assert "You're working." in texts
    assert all(x.pill in ("Qualified", "Not a fit", "Not sure yet") for x in d.reasons)
    assert d.why_title == "Why you qualify"
    assert any("waitlist" in n for n in d.notes)


def test_prefill_for_snap():
    rows = P.prefill(dict(AWA, rent="1,200"), "snap")
    got = {r.text: r.pill for r in rows}
    assert got["People in your household"] == "3"
    assert got["Monthly income before taxes"] == "$2,140"
    assert got["How you're paid"] == "Cash or tips"
    assert got["Rent and utilities a month"] == "$1,200"


def test_tracker_words():
    rows = [{"program_id": "snap", "status": "need_more_info", "next_date": "2026-12-12", "note": "Rent proof"},
            {"program_id": "gone", "status": "approved"}]
    t = P.tracked(rows)
    assert len(t) == 1 and t[0].status_text == "Need more info"


@pytest.mark.parametrize("code", list(C.STATUS))
def test_status_words_are_words(code):
    assert C.STATUS[code][0].isupper()


def test_preview_matches_python_engine():
    """The in-chat preview runs a JavaScript copy of the engine; it must agree exactly."""
    import shutil
    import subprocess
    import sys
    from pathlib import Path
    if not shutil.which("node"):
        pytest.skip("node isn't installed")
    root = Path(__file__).resolve().parents[2]
    subprocess.run([sys.executable, str(root / "tools" / "build_preview.py")], check=True, capture_output=True)
    out = subprocess.run([sys.executable, str(root / "tools" / "check_preview.py")], capture_output=True, text=True)
    assert out.returncode == 0, out.stdout[-2000:]


def test_answer_rows_grouped_like_figma():
    rows = P.answer_rows(dict(AWA, rent="1,250"), "snap")
    heads = [r.text for r in rows if r.kind == "head"]
    assert heads == ["Household", "Income", "Costs"]
    income = next(r for r in rows if r.text == "Monthly income before taxes")
    assert income.value == "$2,140" and income.highlight and income.step == 3
    assert not next(r for r in P.answer_rows(AWA, "snap", income_ok=True) if r.text.startswith("Monthly")).highlight


def test_next_up_skips_what_she_already_started():
    s = P.screen(AWA, today=TODAY)
    assert P.next_up(s, {"childcare"}).id == "snap"
    assert P.next_up(s, {"childcare", "snap", "wic", "masshealth", "heating"}).id == "eitc_federal"
    assert P.next_up(s, set(ORDER)) is None


def test_documents_have_a_title_and_a_note():
    for p in PROGRAMS.values():
        for doc in p.documents:
            assert len(doc) == 2 and all(doc), (p.id, doc)
        assert p.while_you_wait and p.estimate_note, p.id


def test_none_of_these_is_ignored_by_the_engine():
    a = P.to_answers(dict(AWA, current_benefits=["none"], job_benefits=["none"]))
    assert a.current_benefits == set() and a.job_benefits == set()


def test_preview_page_is_fully_built():
    import subprocess
    import sys
    from pathlib import Path
    root = Path(__file__).resolve().parents[2]
    subprocess.run([sys.executable, str(root / "tools" / "build_preview.py")], check=True, capture_output=True)
    page = (root / "preview" / "index.html").read_text()
    assert "/*__" not in page                     # every placeholder was filled
    assert "Little Oaks Learning Center" in page  # the start-screen animation is in
    assert (root / "assets" / "styles.css").read_text()[:200] in page   # same stylesheet as the app
