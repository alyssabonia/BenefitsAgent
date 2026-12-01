import datetime as dt

import pytest

from engine.fpl import fpl_annual, pct_fpl_monthly
from engine.rules import PROGRAM_IDS, is_out_of_date


def test_fpl_matches_team_numbers(rules):
    assert fpl_annual(1, rules) == 15960
    assert fpl_annual(4, rules) == 33000


def test_pct_fpl_monthly(rules):
    assert pct_fpl_monthly(1, 133, rules) == 1769           # MassHealth adult, before disregard
    assert pct_fpl_monthly(1, 200, rules) == 2660           # SNAP gross, 1 person
    assert pct_fpl_monthly(4, 200, rules) == 5500           # SNAP gross, 4 people
    assert pct_fpl_monthly(3, 200, rules) == 4554           # 54,640 / 12 rounded up
    assert pct_fpl_monthly(4, 185, rules) * 12 >= 61050     # WIC 4 people $61,050/yr


def test_every_program_has_sources_and_dates(rules):
    for pid in PROGRAM_IDS:
        block = rules["programs"][pid]
        assert block["sources"], pid
        assert all(s.startswith("https://") for s in block["sources"]), pid
        assert block["valid_from"] < block["valid_until"], pid


def test_rules_are_current_today(rules, today):
    for pid in PROGRAM_IDS:
        assert not is_out_of_date(rules["programs"][pid], today), pid


def test_snap_tables_cover_sizes_1_to_8(rules):
    snap = rules["programs"]["snap"]
    assert sorted(snap["max_benefit"]) == list(range(1, 9))
    assert snap["max_benefit"][4] == 1023


def test_childcare_table_sane(rules):
    t = rules["programs"]["childcare"]["limit_85_monthly"]
    sizes = sorted(t)
    assert sizes == list(range(2, 13))
    # Limits rise with household size.
    assert all(t[a] < t[b] for a, b in zip(sizes, sizes[1:]))
    # FY27 4-person line: $145,987/yr -> $12,166/mo (within $1 of annual / 12).
    assert abs(t[4] - 145987 / 12) <= 1
    # FY27 is about 3.5% higher than the FY26 line still on the apply page ($11,755 for 4).
    assert t[4] / 11755 == pytest.approx(1.035, abs=0.005)


def test_heating_table_sane(rules):
    t = rules["programs"]["heating"]["limit_annual"]
    sizes = sorted(t)
    assert all(t[a] < t[b] for a, b in zip(sizes, sizes[1:]))
    assert t[4] == 103049


def test_out_of_date_detection(rules):
    snap = rules["programs"]["snap"]
    assert is_out_of_date(snap, dt.date(2027, 10, 1))
    assert is_out_of_date(snap, dt.date(2026, 9, 30))
