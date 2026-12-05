"""Form 101 line 17 prints the filer's own estimate, asked on the exemptions page (4i-i T3a)."""

from datetime import date
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model

from apps.districts.models import District
from apps.forms.schema import load_schema
from apps.forms.services.fill_resolver import resolve
from apps.intake.models import DebtorInfo, ExemptionAnswers, IntakeSession
from apps.intake.tests.builders import answer_exemptions

User = get_user_model()

BOX = (
    "administrative expenses are paid that funds will be available to distribute to unsecured "
    "creditors"
)


@pytest.fixture
def session(db):
    user = User.objects.create_user(username="estimate101", password="pass")
    district = District.objects.create(
        code="ilnd",
        name="Northern District of Illinois",
        state="IL",
        court_name="U.S. Bankruptcy Court",
        filing_fee_chapter_7=Decimal("338.00"),
    )
    session = IntakeSession.objects.create(user=user, district=district)
    DebtorInfo.objects.create(
        session=session,
        first_name="Demo",
        last_name="Filer",
        ssn="900-12-3456",
        date_of_birth=date(1990, 1, 15),
        street_address="1 Demo St",
        city="Chicago",
        state="IL",
        zip_code="60601",
    )
    return session


def _printed(session):
    # The cached reverse one-to-one would return the old estimate (PF-J10b): reload first.
    fresh = IntakeSession.objects.get(pk=session.pk)
    return resolve(load_schema("form_101"), fresh).get(BOX)


def test_form_101_line_17_prints_the_filers_own_estimate(session):
    # Line 17 is the filer's own estimate to the court: it prints only what they chose.
    answer_exemptions(session, funds_available="yes")
    assert _printed(session) == "/Yes_5"
    answer_exemptions(session, funds_available="no")
    assert _printed(session) == "/No_7"
    answer_exemptions(session, funds_available=None)
    assert _printed(session) is None
    ExemptionAnswers.objects.filter(session=session).delete()
    assert _printed(session) is None
