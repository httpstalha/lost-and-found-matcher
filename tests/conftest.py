from datetime import date, timedelta

import pytest

from lostfound.models import Report
from lostfound.sample import sample_reports
from lostfound.store import ReportStore

BASE = date(2026, 1, 15)


@pytest.fixture
def base_date():
    return BASE


@pytest.fixture
def reports():
    return sample_reports(base=BASE)


@pytest.fixture
def store(reports):
    return ReportStore(reports)


def make_report(kind="lost", days_ago=1, **kwargs):
    defaults = dict(
        title="Black wallet",
        description="Kala batwa, andar CNIC hai",
        category="wallet",
        colour="black",
        brand="",
        location="cafeteria",
        reported_on=BASE - timedelta(days=days_ago),
        contact_name="Ahmed Raza",
        contact_phone="03001234567",
    )
    defaults.update(kwargs)
    return Report(kind=kind, **defaults)
