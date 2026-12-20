"""
The Filing fee and Exempt property steps are part of Complete, so a save to either sends a
completed intake back to be completed again (DIG-623). A refused save and an empty body change
nothing, so they leave it complete.
"""

import pytest
from rest_framework.test import APIClient

from apps.districts.models import District
from apps.intake.models import IntakeSession
from apps.users.models import User

ENDPOINTS = ["filing-fee", "exemptions"]
VALID = {"filing-fee": {"payment_choice": "pay_in_full"}, "exemptions": {"line_1": "federal"}}
REFUSED = {"filing-fee": {"payment_choice": "bogus"}, "exemptions": {"line_1": "bogus"}}


@pytest.fixture
def filer(db):
    user = User.objects.create_user(username="reopener", password="pw")
    client = APIClient()
    client.force_authenticate(user=user)
    district = District.objects.create(
        code="ilnd", name="Northern District of Illinois", state="IL", court_name="Court"
    )
    session = IntakeSession.objects.create(user=user, district=district, status="completed")
    return client, session


def _put(client, session, endpoint, body):
    return client.put(f"/api/intake/sessions/{session.pk}/{endpoint}/", body, format="json")


def _status(session):
    return IntakeSession.objects.get(pk=session.pk).status


@pytest.mark.parametrize("endpoint", ENDPOINTS)
def test_a_save_reopens_a_completed_intake(filer, endpoint):
    client, session = filer
    assert _put(client, session, endpoint, VALID[endpoint]).status_code == 200
    assert _status(session) == "in_progress"


@pytest.mark.parametrize("endpoint", ENDPOINTS)
def test_a_refused_save_leaves_a_completed_intake_complete(filer, endpoint):
    client, session = filer
    assert _put(client, session, endpoint, REFUSED[endpoint]).status_code == 400
    assert _status(session) == "completed"


@pytest.mark.parametrize("endpoint", ENDPOINTS)
def test_an_empty_body_leaves_a_completed_intake_complete(filer, endpoint):
    client, session = filer
    assert _put(client, session, endpoint, {}).status_code == 200
    assert _status(session) == "completed"


def test_a_refusal_made_under_the_lock_leaves_a_completed_intake_complete(filer):
    # no_claims beside a stored claim is checked after the lock is taken
    from apps.intake.models import ExemptionClaim

    client, session = filer
    ExemptionClaim.objects.create(session=session, law="il_735_5_12_1001_c", had_property=True)
    assert _put(client, session, "exemptions", {"no_claims": True}).status_code == 400
    assert _status(session) == "completed"
