"""Form 101 line 17 prints the filer's own estimate, asked on the exemptions page (4i-i T3a)."""

import json
from datetime import date

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from apps.districts.models import District
from apps.forms.models import GeneratedForm
from apps.forms.registry import FORM_101_NO_ESTIMATE, PreconditionMissing, build_parts
from apps.forms.schema import load_schema
from apps.forms.services.fill_resolver import resolve
from apps.forms.tests.pdf_readback import read_drawn
from apps.intake.models import (
    DebtorInfo,
    ExemptionAnswers,
    FilingFee,
    Household,
    IntakeSession,
)
from apps.intake.tests.builders import answer_exemptions, answer_household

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


# ── The refusal (4i-i T3b): Form 101 asks line 17's estimate, Schedule C never does ──

NO_ESTIMATE = {"error": FORM_101_NO_ESTIMATE, "step": "exemptions"}


@pytest.fixture
def completed(generated_form_factory):
    """A completed, otherwise finished session whose line 17 is the last thing left blank."""
    session = generated_form_factory().session
    answer_household(session, exemptions={"funds_available": None})
    return IntakeSession.objects.get(pk=session.pk)


def _generate(client, session, form_type):
    return client.post(
        "/api/forms/generate/", {"session_id": session.pk, "form_type": form_type}, format="json"
    )


def _download(client, form):
    return client.get(reverse("generated-forms-download", kwargs={"pk": form.pk}))


def test_an_unanswered_estimate_refuses_form_101_and_never_schedule_c(api_client_authed, completed):
    refused = _generate(api_client_authed, completed, "form_101")
    assert refused.status_code == 422
    assert refused.data == {"form_type": "form_101", **NO_ESTIMATE}
    assert _generate(api_client_authed, completed, "schedule_c").status_code == 200

    response = api_client_authed.post(
        "/api/forms/generate_all/", {"session_id": completed.pk}, format="json"
    )
    assert response.status_code == 200
    assert response.data["errors"] == [{"form_type": "form_101", **NO_ESTIMATE}]
    assert "schedule_c" in [form["form_type"] for form in response.data["generated"]]


def test_a_completed_intake_is_reopened_when_the_estimate_is_answered(api_client_authed, completed):
    assert _generate(api_client_authed, completed, "form_101").status_code == 422
    put = api_client_authed.put(
        f"/api/intake/sessions/{completed.pk}/exemptions/",
        {"funds_available": "no"},
        format="json",
    )
    assert put.status_code == 200
    # Complete waits for the Exempt property step, so the save sends the intake back (DIG-623);
    # the filer presses Complete again
    assert IntakeSession.objects.get(pk=completed.pk).status == "in_progress"
    IntakeSession.objects.filter(pk=completed.pk).update(status="completed")
    assert _generate(api_client_authed, completed, "form_101").status_code == 200


def test_form_101_refuses_in_order_county_then_fee_choice_then_estimate(session):
    # Through the views a missing county is a completion gate that _prepare raises first, so the
    # order is judged at the registry (R2-4).
    def refusal():
        with pytest.raises(PreconditionMissing) as caught:
            build_parts("form_101", IntakeSession.objects.get(pk=session.pk))
        return caught.value

    error = refusal()
    assert (str(error), error.step, error.page) == (
        "Choose your county on the Your Information step.",
        "debtor_info",
        None,
    )
    Household.objects.create(session=session, county="Cook")
    error = refusal()
    assert (str(error), error.step, error.page) == (
        "Choose how you will pay the filing fee.",
        "filing_fee",
        None,
    )
    FilingFee.objects.create(session=session, payment_choice="pay_in_full")
    error = refusal()
    assert (str(error), error.step, error.page) == (FORM_101_NO_ESTIMATE, "exemptions", None)


def test_a_filed_form_101_with_no_stored_values_is_refused_for_the_estimate_at_download(
    api_client_authed, completed
):
    form = GeneratedForm.objects.create(
        session=completed,
        form_type="form_101",
        status="filed",
        field_values="",
        template_version=load_schema("form_101").template_version,
    )
    response = _download(api_client_authed, form)
    assert response.status_code == 422
    assert response.data == {"form_type": "form_101", **NO_ESTIMATE}


def test_a_filed_form_101_with_stored_values_downloads_with_no_estimate(
    api_client_authed, generated_form_factory
):
    # DIG-155: a filed form draws what it was filed with, so it never meets the new requires: the
    # stored Yes is drawn though the current estimate is unanswered
    session = IntakeSession.objects.get(pk=generated_form_factory().session.pk)
    parts = build_parts("form_101", session)
    parts["parts"][0]["values"][BOX] = "/Yes_5"
    form = GeneratedForm.objects.create(
        session=session,
        form_type="form_101",
        status="filed",
        field_values=json.dumps(parts),
        template_version=load_schema("form_101").template_version,
    )
    answer_exemptions(session, funds_available=None)
    assert _printed(session) is None  # a fresh resolve would meet the refusal

    response = _download(api_client_authed, form)

    assert response.status_code == 200
    drawn = [w for w in read_drawn("form_101", response.content) if w.full_name == BOX]
    assert {w.state for w in drawn if w.state not in ("", "/Off")} == {"/Yes_5"}
