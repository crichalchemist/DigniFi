"""The guide's facts ride on the session read: the fill date's fees and the filer's division (4i-iii T3)."""

import datetime
import logging
from unittest import mock

from apps.districts.models import AmendmentFeeSchedule, FilingFeeSchedule
from apps.intake.models import Household

FEE_URL = "https://www.ilnb.uscourts.gov/fee-schedule"


def _url(session):
    return f"/api/intake/sessions/{session.pk}/"


def _county(session, county):
    Household.objects.update_or_create(session=session, defaults={"county": county})


def _guide(client, session):
    response = client.get(_url(session))
    assert response.status_code == 200
    return response.json()["guide"]


def test_the_guide_reads_the_fee_the_amendment_fee_and_the_division(
    filer, filing_fee_2023, amendment_fees
):
    client, session = filer
    _county(session, "Cook")
    assert _guide(client, session) == {
        "fee": {"amount": "338.00", "source_url": FEE_URL, "effective_date": "2023-12-01"},
        "amendment_fee": {"amount": "34.00", "source_url": FEE_URL, "effective_date": "2023-12-01"},
        "division": "Eastern",
    }


def test_a_winnebago_filer_reads_the_western_division(filer, filing_fee_2023, amendment_fees):
    client, session = filer
    _county(session, "Winnebago")
    assert _guide(client, session)["division"] == "Western"


def test_a_filer_with_no_household_reads_no_division(filer, filing_fee_2023, amendment_fees):
    client, session = filer
    assert _guide(client, session)["division"] is None


def test_the_session_reads_amendment_fee_changes_on_december_1(
    filer, filing_fee_2023, amendment_fees, monkeypatch
):
    client, session = filer
    monkeypatch.setattr("apps.districts.dated_tables._today", lambda: datetime.date(2026, 11, 30))
    assert _guide(client, session)["amendment_fee"] == {
        "amount": "34.00",
        "source_url": FEE_URL,
        "effective_date": "2023-12-01",
    }
    monkeypatch.setattr("apps.districts.dated_tables._today", lambda: datetime.date(2026, 12, 1))
    assert _guide(client, session)["amendment_fee"] == {
        "amount": "38.00",
        "source_url": FEE_URL,
        "effective_date": "2026-12-01",
    }


def test_a_session_read_with_no_fee_row_in_force_still_answers(
    filer, filing_fee_2023, amendment_fees, caplog
):
    client, session = filer
    _county(session, "Cook")
    FilingFeeSchedule.objects.all().delete()
    AmendmentFeeSchedule.objects.all().delete()
    with caplog.at_level(logging.ERROR):
        response = client.get(_url(session))
    assert response.status_code == 200
    assert response.json()["guide"] == {"fee": None, "amendment_fee": None, "division": "Eastern"}
    errors = [r.getMessage() for r in caplog.records if r.levelno >= logging.ERROR]
    assert len([m for m in errors if "Chapter 7 filing fee" in m]) == 1
    assert len([m for m in errors if "Amendment fee" in m]) == 1


def test_a_missing_amendment_fee_row_leaves_the_filing_fee(filer, filing_fee_2023, amendment_fees):
    client, session = filer
    AmendmentFeeSchedule.objects.all().delete()
    guide = _guide(client, session)
    assert guide["fee"]["amount"] == "338.00"
    assert guide["amendment_fee"] is None


def test_a_missing_filing_fee_row_leaves_the_amendment_fee(filer, filing_fee_2023, amendment_fees):
    client, session = filer
    FilingFeeSchedule.objects.all().delete()
    guide = _guide(client, session)
    assert guide["fee"] is None
    assert guide["amendment_fee"]["amount"] == "34.00"


def test_the_session_read_never_builds_the_packet(filer, filing_fee_2023, amendment_fees):
    """The packet is the dashboard's read, not Review's (I9). The patch holds only a caller that
    reaches `registry.packet` by attribute: one holding `from apps.forms.registry import packet`
    by name would escape it."""
    client, session = filer
    with mock.patch("apps.forms.registry.packet", mock.Mock()) as spy:
        response = client.get(_url(session))
    assert response.status_code == 200
    spy.assert_not_called()
    assert set(response.json()["guide"]) == {"fee", "amendment_fee", "division"}
