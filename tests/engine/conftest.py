import datetime as dt

import pytest

from engine import Activity, Answers, MoneyRange, load_rules

TODAY = dt.date(2026, 12, 1)


@pytest.fixture
def rules():
    return load_rules()


@pytest.fixture
def today():
    return TODAY


@pytest.fixture
def awa():
    """Figma persona: Awa Reyes, Lowell. Leo (7), Mia (3). $2,140/mo cash and tips."""
    return Answers(
        household_size=3,
        kids_ages=[7, 3],
        monthly_income=MoneyRange.exact(2140),
        activities={Activity.WORKING},
    )
