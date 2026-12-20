"""
Tests for the form generation API endpoints.

Covers:
  - GET  /api/forms/packet/?session=<id>
  - POST /api/forms/generate/       (single form)
  - POST /api/forms/generate_all/   (every form in the packet)
  - POST /api/forms/{id}/regenerate/
  - POST /api/forms/{id}/mark_downloaded/
  - POST /api/forms/{id}/mark_filed/
  - Permission enforcement (users see only their own sessions)
  - The error contract: 422 with a reason, 500 logged by type only
  - The encrypted snapshot never leaves the server
  - The means test is worked out again on every call that decides the packet
  - A filed form stays, and downloads, after it leaves the packet
"""

import json
import logging
import unicodedata
from datetime import date
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import connection
from rest_framework import status
from rest_framework.test import APIClient

from apps.districts.models import District, MedianIncome
from apps.eligibility.cmi import HOUSEHOLD_UNANSWERED, NOW_DIFFERENT_UNANSWERED
from apps.eligibility.models import MeansTest
from apps.forms.models import GeneratedForm
from apps.forms.registry import build_parts, packet
from apps.forms.schema import load_schema
from apps.forms.services.fill_resolver import UnmappedChoice
from apps.forms.services.pdf_filler import (
    InvalidFieldValue,
    PDFFormFiller,
    UnknownField,
    UnprintableLetter,
    ValueTooLong,
)
from apps.forms.tests.pdf_readback import read_drawn, read_sheet_part
from apps.intake.affairs import AFFAIRS_DETAIL_L27_EIN_SAME, AFFAIRS_GATE_L2, AFFAIRS_GATE_L13
from apps.intake.completion import EXPENSES_STEP_NEVER_SAVED, Gap
from apps.intake.filing_guide import guide_facts
from apps.intake.installments import FORM_103A_NO_SCHEDULE
from apps.intake.models import (
    AssetInfo,
    DebtorInfo,
    ExpenseInfo,
    FilingFee,
    FinancialAffairsAnswers,
    Household,
    IncomeInfo,
    IntakeSession,
    PropertyAffairsAnswers,
)
from apps.intake.tests.builders import (
    answer_asset_lines,
    answer_household,
    answer_means_test,
    answer_petition,
    answer_property_affairs,
    complete_debt,
    default_installments,
    finish_intake,
)

User = get_user_model()

FILED = "This form is marked as filed, so it keeps the answers it was filed with."

# Above the median these two refuse together until 122A-2 can print every line (3h1).
HELD = ("form_122a1", "form_122a2")

WAIVER = {
    "payment_choice": "waiver",
    "income_change_answer": "no",
    "installments_explanation": "I have no savings.",
    "others_covered_answer": "no",
    "expense_change_answer": "no",
    # Lines 17-19 hold 103B back until answered (H4)
    "paid_anyone_answer": "no",
    "promised_to_pay_answer": "no",
    "someone_paid_answer": "no",
}


def _filing_fee(api_client, session, body):
    """Save on the Filing fee step, then press Complete again: the save reopens a completed
    intake (DIG-623), and these tests prepare forms from a completed one."""
    resp = api_client.put(f"/api/intake/sessions/{session.id}/filing-fee/", body, format="json")
    assert resp.status_code == status.HTTP_200_OK, resp.data
    IntakeSession.objects.filter(pk=session.pk).update(status="completed")


# ── Fixtures ──────────────────────────────────────────────────────────


@pytest.fixture
def template_version_form(generated_form_factory):
    return generated_form_factory(status="generated")


@pytest.fixture
def user(db):
    return User.objects.create_user(
        username="testfiler",
        email="filer@example.com",
        password="testpass123",
    )


@pytest.fixture
def other_user(db):
    return User.objects.create_user(
        username="otherfiler",
        email="other@example.com",
        password="testpass456",
    )


@pytest.fixture
def api_client(user):
    client = APIClient()
    client.force_authenticate(user=user)
    return client


@pytest.fixture
def unauth_client():
    return APIClient()


@pytest.fixture
def district(db):
    # The real ILND data: preparing forms works the means test out against its median income.
    call_command("loaddata", "ilnd_2025_data", verbosity=0)
    return District.objects.get(code="ilnd")


@pytest.fixture
def session(user, district):
    # Forms are prepared only from an intake the filer completed (spec §5.3), and Complete
    # requires income, which the means test reads on every call (spec §5.6).
    session = IntakeSession.objects.create(user=user, district=district, status="completed")
    IncomeInfo.objects.create(
        session=session,
        marital_status="not_married",
        monthly_gross_wages=Decimal("3000.00"),
    )
    answer_household(session)
    finish_intake(session)
    return session


@pytest.fixture
def session_with_debtor(session):
    """Session with debtor info — minimum data most generators need."""
    DebtorInfo.objects.create(
        session=session,
        first_name="Jane",
        last_name="Doe",
        middle_name="",
        ssn="900-12-3456",  # IRS-reserved range: synthetic
        date_of_birth=date(1990, 1, 15),
        phone="312-555-0100",
        email="jane.doe@example.com",
        street_address="123 Main St",
        city="Chicago",
        state="IL",
        zip_code="60601",
    )
    return session


@pytest.fixture
def other_session(other_user, district):
    return IntakeSession.objects.create(user=other_user, district=district)


def _filed_form(session, user, form_type, values):
    return GeneratedForm.objects.create(
        session=session,
        form_type=form_type,
        status="filed",
        generated_by=user,
        field_values=json.dumps(values),
    )


def _rename_filer(session, first_name):
    debtor = session.debtor_info
    debtor.first_name = first_name
    debtor.save()


# ── Generate Endpoint ─────────────────────────────────────────────────


@pytest.mark.django_db
class TestGenerateEndpoint:
    """POST /api/forms/generate/"""

    URL = "/api/forms/generate/"

    def test_a_petition_without_the_line_8_answer_links_to_the_filing_fee_page(
        self, api_client, session_with_debtor
    ):
        FilingFee.objects.filter(session=session_with_debtor).delete()
        resp = api_client.post(
            self.URL, {"session_id": session_with_debtor.id, "form_type": "form_101"}, format="json"
        )
        assert resp.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        assert resp.data == {
            "form_type": "form_101",
            "error": "Choose how you will pay the filing fee.",
            "step": "filing_fee",
        }

    def test_line_4_moved_back_to_no_keeps_its_explanation_off_103b(
        self, api_client, session_with_debtor
    ):
        session = session_with_debtor
        why = "My hours are being cut in March."
        _filing_fee(
            api_client,
            session,
            {**WAIVER, "income_change_answer": "yes", "income_change_explanation": why},
        )
        _filing_fee(api_client, session, {"income_change_answer": "no"})  # the page sends only No
        resp = api_client.post(
            self.URL, {"session_id": session.id, "form_type": "form_103b"}, format="json"
        )
        assert resp.status_code == status.HTTP_200_OK, resp.data
        (part,) = json.loads(
            GeneratedForm.objects.get(session=session, form_type="form_103b").field_values
        )["parts"]
        assert (part["values"]["Check 4"], "4 type" in part["values"]) == ("/no", False)
        assert FilingFee.objects.get(session=session).income_change_explanation == why

    def test_generate_form_101(self, api_client, session_with_debtor):
        resp = api_client.post(
            self.URL,
            {"session_id": session_with_debtor.id, "form_type": "form_101"},
            format="json",
        )
        assert resp.status_code == status.HTTP_200_OK
        assert "form" in resp.data
        assert resp.data["form"]["form_type"] == "form_101"
        assert resp.data["form"]["status"] == "generated"

        # Verify DB record created
        assert GeneratedForm.objects.filter(
            session=session_with_debtor, form_type="form_101"
        ).exists()

    def test_a_preparer_name_only_106decs_box_refuses_is_refused_at_generate_with_the_review_step(
        self, api_client, session_with_debtor
    ):
        # 36 W's fit Form 101's and Form 107's boxes and not 106Dec's (test_petition_fit pins the
        # count): only 106Dec refuses, and the fix is Review, where the name is asked (4i-i).
        session = session_with_debtor
        answer_petition(session, paid_preparer="yes", preparer_name="W" * 36)
        resp = api_client.post(
            self.URL, {"session_id": session.id, "form_type": "form_106dec"}, format="json"
        )
        assert resp.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY, resp.data
        assert resp.data["form_type"] == "form_106dec"
        assert resp.data["step"] == "review"
        assert "page" not in resp.data
        for form_type in ("form_101", "form_107"):
            resp = api_client.post(
                self.URL, {"session_id": session.id, "form_type": form_type}, format="json"
            )
            assert resp.status_code == status.HTTP_200_OK, (form_type, resp.data)
        resp = api_client.post(
            "/api/forms/generate_all/", {"session_id": session.id}, format="json"
        )
        assert resp.status_code == status.HTTP_200_OK, resp.data
        errors = {e["form_type"]: e for e in resp.data["errors"]}
        assert errors["form_106dec"]["step"] == "review"
        assert "form_101" not in errors
        assert "form_107" not in errors

    def test_form_101_without_a_county_names_the_your_information_step(
        self, api_client, session_with_debtor
    ):
        # A session saved before 3e1 has no county (3e1 spec §9.2).
        household = session_with_debtor.household
        household.county = None
        household.save()
        resp = api_client.post(
            self.URL,
            {"session_id": session_with_debtor.id, "form_type": "form_101"},
            format="json",
        )
        assert resp.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        assert resp.data == {
            "form_type": "form_101",
            "step": "debtor_info",
            "error": "Choose your county on the Your Information step.",
        }
        assert not GeneratedForm.objects.filter(session=session_with_debtor).exists()

    def test_schedule_j_with_an_unanswered_household_list_names_the_income_step(
        self, api_client, session_with_debtor
    ):
        # A list never answered is refused, not printed as "no dependents" (3e1 spec §9.2).
        answer_household(session_with_debtor, members=None)
        resp = api_client.post(
            self.URL,
            {"session_id": session_with_debtor.id, "form_type": "schedule_j"},
            format="json",
        )
        assert resp.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        assert resp.data["step"] == "income_info"
        assert resp.data["error"] == HOUSEHOLD_UNANSWERED
        assert not GeneratedForm.objects.filter(session=session_with_debtor).exists()

    def test_idempotent_regeneration(self, api_client, session_with_debtor):
        """Calling generate twice for same form_type updates existing record."""
        for _ in range(2):
            resp = api_client.post(
                self.URL,
                {"session_id": session_with_debtor.id, "form_type": "form_106dec"},
                format="json",
            )
            assert resp.status_code == status.HTTP_200_OK

        assert (
            GeneratedForm.objects.filter(
                session=session_with_debtor, form_type="form_106dec"
            ).count()
            == 1
        )

    def test_missing_form_type(self, api_client, session_with_debtor):
        resp = api_client.post(
            self.URL,
            {"session_id": session_with_debtor.id},
            format="json",
        )
        assert resp.status_code == status.HTTP_400_BAD_REQUEST
        assert "form_type" in resp.data["error"]

    def test_invalid_form_type(self, api_client, session_with_debtor):
        resp = api_client.post(
            self.URL,
            {"session_id": session_with_debtor.id, "form_type": "form_999"},
            format="json",
        )
        assert resp.status_code == status.HTTP_400_BAD_REQUEST
        assert "valid_types" in resp.data

    def test_unauthenticated(self, unauth_client, session_with_debtor):
        resp = unauth_client.post(
            self.URL,
            {"session_id": session_with_debtor.id, "form_type": "form_101"},
            format="json",
        )
        assert resp.status_code == status.HTTP_401_UNAUTHORIZED

    # The dashboard shows the form's label beside the error, so the sentence
    # names no form, and no internal key or PDF widget the filer can't act on.
    @pytest.mark.parametrize(
        "target,exc,error",
        [
            (
                "apps.forms.views.build_parts",
                UnmappedChoice(
                    "I need to pay the fee in installments If you choose this option sign and attach the"
                ),
                "One of your answers doesn't match a choice printed on this form, "
                "so it can't be filled in yet.",
            ),
        ],
        ids=["unmapped_choice"],
    )
    def test_expected_failure_is_explained_in_plain_words(
        self, api_client, session_with_debtor, target, exc, error
    ):
        with patch(target, side_effect=exc):
            resp = api_client.post(
                self.URL,
                {"session_id": session_with_debtor.id, "form_type": "form_101"},
                format="json",
            )
        assert resp.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        assert resp.data == {"form_type": "form_101", "error": error}

    @pytest.mark.parametrize(
        "exc",
        [
            UnknownField("form_101", ["Last 4 of the SSN"]),
            InvalidFieldValue("form_101", "Last 4 of the SSN"),
        ],
        ids=lambda exc: type(exc).__name__,
    )
    def test_filler_fault_is_a_500_logged_by_type_only(
        self, api_client, session_with_debtor, caplog, exc
    ):
        with patch.object(PDFFormFiller, "check", side_effect=exc):
            resp = api_client.post(
                self.URL,
                {"session_id": session_with_debtor.id, "form_type": "form_101"},
                format="json",
            )
        assert resp.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
        assert resp.data == {
            "form_type": "form_101",
            "error": "This form couldn't be prepared. Please try again later.",
        }
        assert type(exc).__name__ in caplog.text
        assert "Last 4 of the SSN" not in caplog.text

    # A letter the form can't print, or a value too long for its box, is the filer's to
    # change: a 422 naming the box and where to change it. It is no fault, so nothing is
    # logged, and the filer's letter never reaches the logs (DIG-105).
    @pytest.mark.parametrize(
        "exc,refusal",
        [
            (
                UnprintableLetter("form_101", "ą", "Last name", {"step": "debtor_info"}),
                {
                    "error": "The court form can't print the letter “ą” in “Last name”. "
                    "Change it to a letter without the mark.",
                    "step": "debtor_info",
                },
            ),
            (
                ValueTooLong("form_101", "Type of assistance", {"step": "filing_fee"}),
                {
                    "error": "“Type of assistance” is too long to fit on the court form, "
                    "even in small print. Shorten it.",
                    "step": "filing_fee",
                },
            ),
        ],
        ids=["unprintable_letter", "value_too_long"],
    )
    def test_a_refused_letter_or_length_names_where_to_fix_it(
        self, api_client, session_with_debtor, caplog, exc, refusal
    ):
        caplog.set_level(logging.DEBUG)
        with patch.object(PDFFormFiller, "check", side_effect=exc):
            resp = api_client.post(
                self.URL,
                {"session_id": session_with_debtor.id, "form_type": "form_101"},
                format="json",
            )
        assert resp.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        assert resp.data == {"form_type": "form_101", **refusal}
        assert not [r for r in caplog.records if r.name.startswith("apps.")]
        assert exc.label not in caplog.text
        assert "ą" not in caplog.text

    def test_unexpected_failure_points_the_filer_to_no_step_or_page(
        self, api_client, session_with_debtor
    ):
        # Only a refusal names where the filer fixes it; nothing they enter fixes a fault.
        fault = RuntimeError("page 3 could not be written")
        fault.step, fault.page = "debtor_info", 3
        with patch.object(PDFFormFiller, "check", side_effect=fault):
            resp = api_client.post(
                self.URL,
                {"session_id": session_with_debtor.id, "form_type": "form_101"},
                format="json",
            )
        assert resp.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
        assert resp.data == {
            "form_type": "form_101",
            "error": "This form couldn't be prepared. Please try again later.",
        }

    def test_filed_form_keeps_what_was_filed(self, api_client, session_with_debtor, user):
        form = _filed_form(session_with_debtor, user, "form_101", {"First name": "Jane"})
        _rename_filer(session_with_debtor, "Janet")

        resp = api_client.post(
            self.URL,
            {"session_id": session_with_debtor.id, "form_type": "form_101"},
            format="json",
        )

        assert resp.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        assert resp.data == {"form_type": "form_101", "error": FILED}
        form.refresh_from_db()
        assert form.status == "filed"
        assert json.loads(form.field_values) == {"First name": "Jane"}


# ── A gate gap is refused first, in Complete's words (step 4a, 4a-R1) ──


@pytest.mark.django_db
def test_generate_all_refuses_a_gate_gap_naming_its_step(api_client, session_with_debtor):
    ExpenseInfo.objects.filter(session=session_with_debtor).delete()

    resp = api_client.post(
        "/api/forms/generate_all/", {"session_id": session_with_debtor.id}, format="json"
    )

    assert resp.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    assert resp.data == {"error": EXPENSES_STEP_NEVER_SAVED, "step": "expense_info"}


@pytest.mark.django_db
def test_generate_refuses_the_same_gate_gap_with_its_form_type(api_client, session_with_debtor):
    ExpenseInfo.objects.filter(session=session_with_debtor).delete()

    resp = api_client.post(
        "/api/forms/generate/",
        {"session_id": session_with_debtor.id, "form_type": "form_121"},
        format="json",
    )

    assert resp.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    assert resp.data == {
        "form_type": "form_121",
        "error": EXPENSES_STEP_NEVER_SAVED,
        "step": "expense_info",
    }


@pytest.mark.django_db
def test_a_refused_generate_all_deletes_no_stored_form(api_client, session_with_debtor, user):
    # Form 103B is outside the packet (line 8 pays in full, no waiver): a Generate All that
    # went through would delete it, so its survival shows the refusal came first.
    stale = GeneratedForm.objects.create(
        session=session_with_debtor, form_type="form_103b", generated_by=user
    )
    ExpenseInfo.objects.filter(session=session_with_debtor).delete()

    resp = api_client.post(
        "/api/forms/generate_all/", {"session_id": session_with_debtor.id}, format="json"
    )

    assert resp.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    assert GeneratedForm.objects.filter(pk=stale.pk).exists()


@pytest.mark.django_db
def test_the_packet_list_never_refuses_a_gate_gap(api_client, session_with_debtor):
    ExpenseInfo.objects.filter(session=session_with_debtor).delete()

    listed = api_client.get("/api/forms/packet/", {"session": session_with_debtor.id})

    assert listed.status_code == status.HTTP_200_OK
    assert listed.data["form_types"] == packet(session_with_debtor)


@pytest.mark.django_db
def test_regenerate_refuses_a_gate_gap_and_keeps_the_stored_form(
    api_client, session_with_debtor, user
):
    # Regenerate meets the gate before it resolves anything, so a form generated before the
    # Expenses row was lost keeps what it printed, and the filer is sent to the step.
    form = GeneratedForm.objects.create(
        session=session_with_debtor,
        form_type="form_121",
        status="generated",
        generated_by=user,
        field_values=json.dumps({"stored": "before"}),
    )
    ExpenseInfo.objects.filter(session=session_with_debtor).delete()

    resp = api_client.post(f"/api/forms/{form.id}/regenerate/")

    assert resp.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    assert resp.data == {
        "form_type": "form_121",
        "error": EXPENSES_STEP_NEVER_SAVED,
        "step": "expense_info",
    }
    form.refresh_from_db()
    assert json.loads(form.field_values) == {"stored": "before"}


@pytest.mark.django_db
def test_regenerate_of_a_filed_form_meets_the_gate_before_its_filed_refusal(
    api_client, session_with_debtor, user
):
    # The completion check and the gate come first (CLAUDE.md "GenerateAll vs single"); once the
    # gate is closed, the filed row is refused for being filed, with no step.
    form = _filed_form(session_with_debtor, user, "form_121", {"Debtor1.First name": "Jane"})
    ExpenseInfo.objects.filter(session=session_with_debtor).delete()

    gated = api_client.post(f"/api/forms/{form.id}/regenerate/")
    finish_intake(session_with_debtor)
    closed = api_client.post(f"/api/forms/{form.id}/regenerate/")

    assert (gated.status_code, gated.data["step"]) == (422, "expense_info")
    assert closed.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    assert closed.data == {"form_type": "form_121", "error": FILED}


@pytest.mark.django_db
def test_an_unfiled_download_refuses_a_gate_gap_and_a_filed_one_still_draws(
    api_client, session_with_debtor, user
):
    # An unfiled form draws the filer's current answers, so an open gate refuses the draw; a
    # filed form draws what was filed, gate or not (DIG-155).
    unfiled = GeneratedForm.objects.create(
        session=session_with_debtor, form_type="form_121", status="generated", generated_by=user
    )
    filed = _filed_form(
        session_with_debtor, user, "form_101", build_parts("form_101", session_with_debtor)
    )
    # Stamped with the live edition's hash, as _store would stamp it; a row with none is an
    # earlier edition's and is refused before drawing (R8, 4i-0).
    filed.template_version = load_schema("form_101").template_version
    filed.save()
    ExpenseInfo.objects.filter(session=session_with_debtor).delete()

    refused = api_client.get(f"/api/forms/{unfiled.id}/download/")
    drawn = api_client.get(f"/api/forms/{filed.id}/download/")

    assert refused.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    assert refused.data == {
        "form_type": "form_121",
        "error": EXPENSES_STEP_NEVER_SAVED,
        "step": "expense_info",
    }
    assert (drawn.status_code, drawn["Content-Type"]) == (200, "application/pdf")
    assert drawn.content.startswith(b"%PDF")


@pytest.mark.django_db
def test_a_detail_gap_never_refuses_generate_but_a_gate_after_it_does(
    api_client, session_with_debtor
):
    # A detail prints blank, so the form goes through (spec §5.7); a gate anywhere in the list
    # refuses on the gate's own step, never the detail's.
    detail = Gap("A detail.", "contracts", Gap.DETAIL)
    gate = Gap("A gate.", "assets", Gap.GATE)
    payload = {"session_id": session_with_debtor.id, "form_type": "form_121"}

    with patch("apps.forms.views.completion_gaps", return_value=[detail]):
        passed = api_client.post("/api/forms/generate/", payload, format="json")
    with patch("apps.forms.views.completion_gaps", return_value=[detail, gate]):
        refused = api_client.post("/api/forms/generate/", payload, format="json")

    assert passed.status_code == status.HTTP_200_OK, passed.data
    assert passed.data["form"]["form_type"] == "form_121"
    assert refused.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    assert refused.data == {"form_type": "form_121", "error": "A gate.", "step": "assets"}


# ── Generate All Endpoint ─────────────────────────────────────────────


@pytest.mark.django_db
class TestGenerateAllEndpoint:
    """POST /api/forms/generate_all/"""

    URL = "/api/forms/generate_all/"

    def test_a_petition_without_the_line_8_answer_is_named_with_its_page(
        self, api_client, session_with_debtor
    ):
        FilingFee.objects.filter(session=session_with_debtor).delete()
        resp = api_client.post(self.URL, {"session_id": session_with_debtor.id}, format="json")
        assert resp.status_code == status.HTTP_200_OK
        assert resp.data["errors"] == [
            {
                "form_type": "form_101",
                "error": "Choose how you will pay the filing fee.",
                "step": "filing_fee",
            }
        ]
        assert resp.data["total_generated"] == 14

    def test_moving_off_the_waiver_withdraws_an_unfiled_103b_and_moving_back_brings_its_answers_back(
        self, api_client, session_with_debtor
    ):
        session = session_with_debtor
        _filing_fee(api_client, session, WAIVER)
        first = api_client.post(self.URL, {"session_id": session.id}, format="json")
        assert first.data["errors"] == []
        assert "form_103b" in [f["form_type"] for f in first.data["generated"]]

        _filing_fee(api_client, session, {"payment_choice": "installments"})
        moved = api_client.post(self.URL, {"session_id": session.id}, format="json")
        assert not GeneratedForm.objects.filter(session=session, form_type="form_103b").exists()
        # Installments with no schedule typed yet: 103A asks for the payments on the fee page
        assert moved.data["errors"] == [
            {"form_type": "form_103a", "error": FORM_103A_NO_SCHEDULE, "step": "filing_fee"}
        ]

        _filing_fee(api_client, session, {"payment_choice": "waiver"})  # only line 8 sent
        again = api_client.post(self.URL, {"session_id": session.id}, format="json")
        assert again.data["errors"] == []
        application = GeneratedForm.objects.get(session=session, form_type="form_103b")
        (part,) = json.loads(application.field_values)["parts"]
        assert (part["values"]["Check 4"], part["values"]["5 Type"]) == (
            "/no",
            "I have no savings.",
        )

    def test_a_filed_103b_stays_when_the_filer_moves_off_the_waiver(
        self, api_client, session_with_debtor, user
    ):
        session = session_with_debtor
        _filing_fee(api_client, session, WAIVER)
        listed = api_client.get("/api/forms/packet/", {"session": session.id})
        assert "form_103b" in listed.data["form_types"]  # the waiver put it in the packet
        filed = _filed_form(session, user, "form_103b", {"5 Type": "I have no savings."})
        _filing_fee(api_client, session, {"payment_choice": "pay_in_full"})
        resp = api_client.post(self.URL, {"session_id": session.id}, format="json")
        returned = [f for f in resp.data["generated"] if f["form_type"] == "form_103b"]
        assert [(f["id"], f["status"]) for f in returned] == [(filed.id, "filed")]

    def test_moving_off_installments_withdraws_an_unfiled_103a_and_moving_back_prepares_it_from_the_kept_schedule(
        self, api_client, session_with_debtor
    ):
        session = session_with_debtor
        installments = {"payment_choice": "installments", "installments": default_installments()}
        _filing_fee(api_client, session, installments)
        first = api_client.post(self.URL, {"session_id": session.id}, format="json")
        assert first.data["errors"] == []
        assert "form_103a" in [f["form_type"] for f in first.data["generated"]]

        _filing_fee(api_client, session, WAIVER)
        api_client.post(self.URL, {"session_id": session.id}, format="json")
        assert not GeneratedForm.objects.filter(session=session, form_type="form_103a").exists()
        assert GeneratedForm.objects.filter(session=session, form_type="form_103b").exists()

        _filing_fee(api_client, session, {"payment_choice": "installments"})  # only line 8 sent
        again = api_client.post(self.URL, {"session_id": session.id}, format="json")
        assert again.data["errors"] == []
        application = GeneratedForm.objects.get(session=session, form_type="form_103a")
        (part,) = json.loads(application.field_values)["parts"]
        values = part["values"]  # a box left blank is left out
        assert (
            values.get("Application.Fee.Amt.1st.Date.0", ""),
            values["Application.Fee.Amt.2nd.Date.0"],
        ) == ("", "10/23/2026")

    def test_a_filed_103a_stays_when_the_filer_moves_off_installments(
        self, api_client, session_with_debtor, user
    ):
        session = session_with_debtor
        _filing_fee(
            api_client,
            session,
            {"payment_choice": "installments", "installments": default_installments()},
        )
        listed = api_client.get("/api/forms/packet/", {"session": session.id})
        assert "form_103a" in listed.data["form_types"]  # installments put it in the packet
        filed = _filed_form(
            session, user, "form_103a", {"Application.Fee.Amt.2nd.Date.0": "10/23/2026"}
        )
        _filing_fee(api_client, session, {"payment_choice": "pay_in_full"})
        resp = api_client.post(self.URL, {"session_id": session.id}, format="json")
        returned = [f for f in resp.data["generated"] if f["form_type"] == "form_103a"]
        assert [(f["id"], f["status"]) for f in returned] == [(filed.id, "filed")]

    def test_a_filed_103a_keeps_what_it_was_filed_with_after_its_dates_pass(
        self, api_client, session_with_debtor, user, monkeypatch
    ):
        # H2 holds an unfiled 103A back once a date passes; a filed one is what the court has.
        session = session_with_debtor
        _filing_fee(
            api_client,
            session,
            {"payment_choice": "installments", "installments": default_installments()},
        )
        stored = {"Application.Fee.Amt.2nd.Date.0": "10/23/2026"}
        filed = _filed_form(session, user, "form_103a", stored)
        monkeypatch.setattr("apps.districts.dated_tables._today", lambda: date(2026, 10, 24))

        resp = api_client.post(self.URL, {"session_id": session.id}, format="json")
        download = api_client.get(f"/api/forms/{filed.id}/download/")

        assert resp.status_code == status.HTTP_200_OK
        returned = [f for f in resp.data["generated"] if f["form_type"] == "form_103a"]
        assert [(f["id"], f["status"]) for f in returned] == [(filed.id, "filed")]
        assert [e for e in resp.data["errors"] if e["form_type"] == "form_103a"] == []
        filed.refresh_from_db()
        assert (filed.status, json.loads(filed.field_values)) == ("filed", stored)
        assert download.status_code == status.HTTP_200_OK
        printed = {
            w.value
            for w in read_drawn("form_103a", download.content)
            if w.full_name == "Application.Fee.Amt.2nd.Date.0"
        }
        assert printed == {"10/23/2026"}

    def test_generates_every_form_in_the_packet(self, api_client, session_with_debtor):
        """One form's missing data is reported and doesn't undo the others."""
        filing_fee = session_with_debtor.filing_fee
        filing_fee.payment_choice = None
        filing_fee.save()
        resp = api_client.post(
            self.URL,
            {"session_id": session_with_debtor.id},
            format="json",
        )
        assert resp.status_code == status.HTTP_200_OK
        # Line 8 is unanswered: Form 101 alone can't print it, and it is no gap (a form's own
        # precondition). Income below the median: no 122A-2.
        assert resp.data["errors"] == [
            {
                "form_type": "form_101",
                "error": "Choose how you will pay the filing fee.",
                "step": "filing_fee",
            }
        ]
        assert resp.data["total_generated"] == 14
        assert GeneratedForm.objects.filter(session=session_with_debtor).count() == 14

    def test_a_missing_ssn_refuses_the_whole_call_not_one_form(
        self, api_client, session_with_debtor
    ):
        # Complete refuses a missing SSN, so Generate All does too: before 4a it printed 13
        # forms and left Form 121 with an error.
        debtor = session_with_debtor.debtor_info
        debtor.ssn = ""
        debtor.save()

        resp = api_client.post(self.URL, {"session_id": session_with_debtor.id}, format="json")

        assert resp.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        assert resp.data == {
            "error": "Enter your 9-digit Social Security number on the Your Information step.",
            "step": "debtor_info",
        }
        assert not GeneratedForm.objects.filter(session=session_with_debtor).exists()

    def test_drops_forms_that_no_longer_apply(self, api_client, session_with_debtor, user):
        GeneratedForm.objects.create(
            session=session_with_debtor, form_type="form_103b", generated_by=user
        )
        api_client.post(self.URL, {"session_id": session_with_debtor.id}, format="json")
        assert not GeneratedForm.objects.filter(
            session=session_with_debtor, form_type="form_103b"
        ).exists()

    def test_filed_form_is_returned_as_filed(self, api_client, session_with_debtor, user):
        # The dashboard replaces its list with `generated`, so a filed form must be in it.
        form = _filed_form(session_with_debtor, user, "form_106dec", {"Debtor 1": "Jane Doe"})
        _rename_filer(session_with_debtor, "Janet")

        resp = api_client.post(self.URL, {"session_id": session_with_debtor.id}, format="json")

        assert resp.status_code == status.HTTP_200_OK
        returned = [f for f in resp.data["generated"] if f["form_type"] == "form_106dec"]
        assert [(f["id"], f["status"]) for f in returned] == [(form.id, "filed")]
        form.refresh_from_db()
        assert form.status == "filed"
        assert json.loads(form.field_values) == {"Debtor 1": "Jane Doe"}
        # The forms not yet filed are resolved from the current answers.
        petition = GeneratedForm.objects.get(session=session_with_debtor, form_type="form_101")
        (part,) = json.loads(petition.field_values)["parts"]
        assert part["values"]["First name"] == "Janet"


@pytest.mark.django_db
class TestRegenerateEndpoint:
    """POST /api/forms/{id}/regenerate/"""

    def test_regenerate_existing_form(self, api_client, session_with_debtor, user):
        form = GeneratedForm.objects.create(
            session=session_with_debtor,
            form_type="form_106dec",
            status="generated",
            generated_by=user,
        )

        resp = api_client.post(f"/api/forms/{form.id}/regenerate/")
        assert resp.status_code == status.HTTP_200_OK
        assert resp.data["message"] == "Form regenerated successfully"

        form.refresh_from_db()
        (part,) = json.loads(form.field_values)["parts"]
        assert part["values"]["Debtor 1"] == "Jane Doe"

    def test_filed_form_keeps_what_was_filed(self, api_client, session_with_debtor, user):
        form = _filed_form(session_with_debtor, user, "form_106dec", {"Debtor 1": "Jane Doe"})
        _rename_filer(session_with_debtor, "Janet")

        resp = api_client.post(f"/api/forms/{form.id}/regenerate/")

        assert resp.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        assert resp.data == {"form_type": "form_106dec", "error": FILED}
        form.refresh_from_db()
        assert form.status == "filed"
        assert json.loads(form.field_values) == {"Debtor 1": "Jane Doe"}

    def test_regenerate_other_users_form(self, api_client, other_session, other_user):
        form = GeneratedForm.objects.create(
            session=other_session,
            form_type="form_101",
            status="generated",
            generated_by=other_user,
        )
        resp = api_client.post(f"/api/forms/{form.id}/regenerate/")
        assert resp.status_code == status.HTTP_404_NOT_FOUND


# ── Generate, Generate All and Regenerate check; only Download draws (spec §7) ──


@pytest.mark.django_db
def test_generate_all_checks_without_drawing(api_client, session_with_debtor):
    # Drawing takes most of a form's time, so a packet's Generate All only checks what each
    # form prints, and stays inside its budget (DIG-137). Download draws.
    session = session_with_debtor
    with patch.object(PDFFormFiller, "fill") as fill:
        generate = api_client.post(
            "/api/forms/generate/",
            {"session_id": session.id, "form_type": "form_101"},
            format="json",
        )
        generate_all = api_client.post(
            "/api/forms/generate_all/", {"session_id": session.id}, format="json"
        )
        regenerate = api_client.post(f"/api/forms/{generate.data['form']['id']}/regenerate/")

    assert fill.call_count == 0
    assert [r.status_code for r in (generate, generate_all, regenerate)] == [200, 200, 200]
    assert generate_all.data["errors"] == []
    # Each form keeps the parts it was checked with, which its download draws.
    stored = GeneratedForm.objects.filter(session=session)
    assert stored.count() == generate_all.data["total_generated"]
    for form in stored:
        assert json.loads(form.field_values) == build_parts(form.form_type, session)


@pytest.mark.django_db
def test_each_generate_names_the_step_that_fixes_a_letter_the_form_cannot_print(
    api_client, session_with_debtor, user, caplog
):
    # An invented surname: ą is outside the court form's font, which would print "?".
    session = session_with_debtor
    debtor = session.debtor_info
    debtor.last_name = "Wąsowicz"
    debtor.save()
    caplog.set_level(logging.DEBUG)

    generate = api_client.post(
        "/api/forms/generate/", {"session_id": session.id, "form_type": "form_101"}, format="json"
    )
    generate_all = api_client.post(
        "/api/forms/generate_all/", {"session_id": session.id}, format="json"
    )

    refusal = {
        "form_type": "form_101",
        "error": "The court form can't print the letter “ą” in “Debtor 1, line 1: last name”. "
        "Change it to a letter without the mark.",
        "step": "debtor_info",
    }
    assert generate.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    assert generate.data == refusal
    # Every form of the packet prints the surname, so Generate All refuses each the same way.
    errors = generate_all.data["errors"]
    assert refusal in errors
    assert {error["step"] for error in errors} == {"debtor_info"}
    assert all(
        error["error"].startswith("The court form can't print the letter “ą” in “")
        for error in errors
    )
    assert sorted(error["form_type"] for error in errors) == sorted(packet(session))
    assert generate_all.data["generated"] == []
    assert not GeneratedForm.objects.filter(session=session).exists()

    # Regenerate refuses a form generated before the change the same way, and keeps it.
    form = GeneratedForm.objects.create(
        session=session, form_type="form_101", status="generated", generated_by=user
    )
    regenerate = api_client.post(f"/api/forms/{form.id}/regenerate/")

    assert regenerate.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    assert regenerate.data == refusal
    form.refresh_from_db()
    assert (form.status, form.field_values) == ("generated", "")
    assert "ą" not in caplog.text


@pytest.mark.django_db
def test_a_name_saved_with_its_marks_apart_generates_form_101(api_client, session_with_debtor):
    # The intake keeps a name as typed, so é can arrive as e and U+0301: the form prints é,
    # never a refusal that quotes a lone accent.
    debtor = session_with_debtor.debtor_info
    debtor.first_name = unicodedata.normalize("NFD", "José")
    debtor.save()

    response = api_client.post(
        "/api/forms/generate/",
        {"session_id": session_with_debtor.id, "form_type": "form_101"},
        format="json",
    )

    assert response.status_code == status.HTTP_200_OK, response.data


# ── Status Transition Endpoints ───────────────────────────────────────


@pytest.mark.django_db
class TestStatusTransitions:
    def test_mark_downloaded(self, api_client, session_with_debtor, user):
        form = GeneratedForm.objects.create(
            session=session_with_debtor,
            form_type="form_101",
            status="generated",
            generated_by=user,
        )
        resp = api_client.post(f"/api/forms/{form.id}/mark_downloaded/")
        assert resp.status_code == status.HTTP_200_OK
        assert resp.data["status"] == "downloaded"

    def test_mark_downloaded_idempotent_on_non_generated(
        self, api_client, session_with_debtor, user
    ):
        """Only transitions from 'generated' — already-downloaded stays put."""
        form = GeneratedForm.objects.create(
            session=session_with_debtor,
            form_type="form_101",
            status="downloaded",
            generated_by=user,
        )
        resp = api_client.post(f"/api/forms/{form.id}/mark_downloaded/")
        assert resp.status_code == status.HTTP_200_OK
        assert resp.data["status"] == "downloaded"

    def test_mark_filed(self, api_client, session_with_debtor, user):
        form = GeneratedForm.objects.create(
            session=session_with_debtor,
            form_type="form_101",
            status="downloaded",
            generated_by=user,
        )
        resp = api_client.post(f"/api/forms/{form.id}/mark_filed/")
        assert resp.status_code == status.HTTP_200_OK
        assert resp.data["status"] == "filed"


# ── List / Retrieve ───────────────────────────────────────────────────


@pytest.mark.django_db
class TestListRetrieve:
    def test_list_only_own_forms(
        self, api_client, session_with_debtor, user, other_session, other_user
    ):
        GeneratedForm.objects.create(
            session=session_with_debtor,
            form_type="form_101",
            generated_by=user,
        )
        GeneratedForm.objects.create(
            session=other_session,
            form_type="form_101",
            generated_by=other_user,
        )

        resp = api_client.get("/api/forms/")
        assert resp.status_code == status.HTTP_200_OK
        # Response is paginated
        results = resp.data.get("results", resp.data)
        if isinstance(results, list):
            assert len(results) == 1
            assert results[0]["session"] == session_with_debtor.id
        else:
            assert resp.data["count"] == 1

    def test_list_shows_only_the_asked_sessions_forms(
        self, api_client, session_with_debtor, user, district
    ):
        # The dashboard asks for one session; a filer's other sessions must not mix in.
        second = IntakeSession.objects.create(user=user, district=district)
        for session in [session_with_debtor, second]:
            GeneratedForm.objects.create(session=session, form_type="form_101", generated_by=user)

        resp = api_client.get("/api/forms/", {"session": second.id})
        assert [f["session"] for f in resp.data["results"]] == [second.id]

    def test_list_never_says_whether_another_users_session_exists(
        self, api_client, other_session, other_user
    ):
        GeneratedForm.objects.create(
            session=other_session, form_type="form_101", generated_by=other_user
        )
        foreign = api_client.get("/api/forms/", {"session": other_session.id})
        missing = api_client.get("/api/forms/", {"session": other_session.id + 1000})
        assert foreign.status_code == missing.status_code == status.HTTP_400_BAD_REQUEST
        assert foreign.data == missing.data

    def test_retrieve_own_form(self, api_client, session_with_debtor, user):
        form = GeneratedForm.objects.create(
            session=session_with_debtor,
            form_type="form_101",
            generated_by=user,
        )
        resp = api_client.get(f"/api/forms/{form.id}/")
        assert resp.status_code == status.HTTP_200_OK
        assert resp.data["form_type"] == "form_101"

    def test_retrieve_other_users_form_404(self, api_client, other_session, other_user):
        form = GeneratedForm.objects.create(
            session=other_session,
            form_type="form_101",
            generated_by=other_user,
        )
        resp = api_client.get(f"/api/forms/{form.id}/")
        assert resp.status_code == status.HTTP_404_NOT_FOUND


def test_generated_form_template_version_round_trip(db, template_version_form):
    template_version_form.template_version = "abc123"
    template_version_form.save()
    template_version_form.refresh_from_db()
    assert template_version_form.template_version == "abc123"


# ── Packet ────────────────────────────────────────────────────────────


# The root conftest pins today to 2026-10-16, so the six months in force are April to September
INCOME_NOW = {"start": "2026-04-01", "end": "2026-09-30"}
LINE_16 = "Enter the amount for line 16. Enter 0 if you have none."


@pytest.mark.django_db
class TestPacketEndpoint:
    """GET /api/forms/packet/?session=<id>"""

    URL = "/api/forms/packet/"

    def test_lists_the_filers_forms_in_filing_order(
        self, api_client, session_with_debtor, filing_fee_2023, amendment_fees
    ):
        Household.objects.update_or_create(session=session_with_debtor, defaults={"county": "Cook"})
        resp = api_client.get(self.URL, {"session": session_with_debtor.id})
        assert resp.status_code == status.HTTP_200_OK
        assert set(resp.data) == {
            "session",
            "form_types",
            "tables",
            "income_period",
            "payment_choice",
            "outcome",
            "family_size",
            "tables_gap",
            "open_on",
            "means_debts_answered",
            "guide",
        }
        assert resp.data["guide"] == guide_facts(session_with_debtor)
        assert resp.data["guide"]["division"] == "Eastern"
        assert resp.data["guide"]["fee"] is not None
        assert resp.data["guide"]["amendment_fee"] is not None
        assert resp.data["form_types"][:3] == ["form_101", "form_106dec", "form_106sum"]
        assert "form_103b" not in resp.data["form_types"]
        assert len(resp.data["form_types"]) == 15

    def test_the_replies_say_when_the_result_waits_on_amounts_owed(
        self, api_client, session_with_debtor
    ):
        # 4d-R27: while line 16 is open above the median, the result waits on Amounts Owed and the
        # packet reply names that step; a result worked out names none, nor a row saved before 4d.
        session = session_with_debtor
        _set_wages(session, "9000.00")
        answered = api_client.get(self.URL, {"session": session.id}).data
        assert (answered["outcome"], answered["open_on"]) == ("cannot_work_out", None)

        answer_petition(session, debt_nature=None, disabled_veteran=None, reservist=None)
        assert "debt_nature" not in session.petition_answers.get_answers()
        waiting = api_client.get(self.URL, {"session": session.id}).data
        assert (waiting["outcome"], waiting["open_on"]) == ("cannot_work_out", "debts")

        # an unfinished intake's packet reads the stored row, here one saved before 4d
        IntakeSession.objects.filter(pk=session.pk).update(status="in_progress")
        row = MeansTest.objects.get(session=session)
        details = row.get_calculation_details()
        del details["open_on"]
        row.set_calculation_details(details)
        row.save()
        before_4d = api_client.get(self.URL, {"session": session.id}).data
        assert (before_4d["outcome"], before_4d["open_on"]) == ("cannot_work_out", None)

    def test_answers_saved_in_an_earlier_month_show_a_notice(self, api_client, session_with_debtor):
        session = session_with_debtor
        _set_wages(session, "9000.00")
        record = answer_means_test(session)
        record.debts_answered_on = "2026-09-30"
        record.save()

        above = api_client.get(self.URL, {"session": session.id}).data
        assert above["means_debts_answered"] == {"answered_on": "2026-09-30", "now": "2026-10-16"}

        record.debts_answered_on = None
        record.save()
        unstamped = api_client.get(self.URL, {"session": session.id}).data
        assert unstamped["means_debts_answered"] is None

        record.debts_answered_on = "2026-09-30"
        record.save()
        _set_wages(session, "3000.00")
        below = api_client.get(self.URL, {"session": session.id}).data
        assert below["means_debts_answered"] is None

    @pytest.mark.parametrize("answer", ["pay_in_full", "installments", "waiver", None])
    def test_the_packet_carries_the_filers_line_8_answer(
        self, api_client, session_with_debtor, answer
    ):
        fee = FilingFee.objects.get(
            session=session_with_debtor
        )  # answer_household's pay-in-full row
        fee.payment_choice = answer
        fee.save()
        resp = api_client.get(self.URL, {"session": session_with_debtor.id})
        assert resp.status_code == status.HTTP_200_OK
        assert resp.data["payment_choice"] == answer
        assert ("form_103b" in resp.data["form_types"]) is (answer == "waiver")
        assert ("form_103a" in resp.data["form_types"]) is (answer == "installments")

    def test_a_filer_with_no_filing_fee_record_is_shown_no_answer(
        self, api_client, session_with_debtor
    ):
        FilingFee.objects.filter(session=session_with_debtor).delete()
        resp = api_client.get(self.URL, {"session": session_with_debtor.id})
        assert resp.data["payment_choice"] is None

    def test_a_completed_intake_names_the_median_table_its_forms_use(
        self, api_client, session_with_debtor
    ):
        resp = api_client.get(self.URL, {"session": session_with_debtor.id})
        assert resp.status_code == status.HTTP_200_OK
        assert resp.data["tables"] == [
            {
                "name": "Census median income",
                "effective_date": "2026-04-01",
                "valid_through": "2027-03-31",
                "source_url": (
                    "https://www.justice.gov/ust/eo/bapcpa/20260401/bci_data/"
                    "median_income_table.htm"
                ),
            }
        ]

    def test_a_filer_with_no_means_test_is_shown_no_table(self, api_client, session_with_debtor):
        session = session_with_debtor
        session.status = "in_progress"
        session.save()
        MeansTest.objects.filter(session=session).delete()
        resp = api_client.get(self.URL, {"session": session.id})
        assert resp.status_code == status.HTTP_200_OK
        assert resp.data["tables"] == []

    def test_a_means_test_stored_before_the_record_names_no_table(
        self, api_client, session_with_debtor
    ):
        session = session_with_debtor
        session.status = "in_progress"
        session.save()
        _stale_means_test(session, "3000.00")
        resp = api_client.get(self.URL, {"session": session.id})
        assert resp.status_code == status.HTTP_200_OK
        assert resp.data["tables"] == []

    def test_the_packet_says_which_six_months_the_income_was_answered_for(
        self, api_client, session_with_debtor
    ):
        IncomeInfo.objects.filter(session=session_with_debtor).update(
            income_period_end=date(2026, 8, 31)
        )
        resp = api_client.get(self.URL, {"session": session_with_debtor.id})
        assert resp.data["income_period"] == {
            "answered_for": {"start": "2026-03-01", "end": "2026-08-31"},
            "now": INCOME_NOW,
        }

    def test_a_window_never_confirmed_is_answered_for_nothing(
        self, api_client, session_with_debtor
    ):
        resp = api_client.get(self.URL, {"session": session_with_debtor.id})
        assert resp.data["income_period"] == {"answered_for": None, "now": INCOME_NOW}

    def test_continue_on_the_income_step_brings_the_answer_up_to_date(
        self, api_client, session_with_debtor
    ):
        IncomeInfo.objects.filter(session=session_with_debtor).update(
            income_period_end=date(2026, 8, 31)
        )
        # Continue on the Income step (step 2) sends update_step for the next step, 3
        stepped = api_client.post(
            f"/api/intake/sessions/{session_with_debtor.id}/update_step/",
            {"current_step": 3},
            format="json",
        )
        assert stepped.status_code == status.HTTP_200_OK
        # update_step reopens the intake; an unfinished intake's packet list reads stored data
        resp = api_client.get(self.URL, {"session": session_with_debtor.id})
        assert resp.data["income_period"]["answered_for"] == INCOME_NOW

    def test_a_completed_intake_with_an_open_gap_gets_the_refusal_not_the_notice(
        self, api_client, session_with_debtor
    ):
        IncomeInfo.objects.filter(session=session_with_debtor).update(income_now_different=None)
        resp = api_client.get(self.URL, {"session": session_with_debtor.id})
        assert resp.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        assert resp.data == {"error": NOW_DIFFERENT_UNANSWERED, "step": "income_info"}
        assert "income_period" not in resp.data


# ── A session id that is missing, or another user's, is refused everywhere ──

_SESSION_ENDPOINTS = [
    pytest.param(
        "post",
        "/api/forms/generate/",
        "session_id",
        {"form_type": "form_101"},
        lambda data: "session_id" in data["error"],
        id="generate",
    ),
    pytest.param(
        "post", "/api/forms/generate_all/", "session_id", {}, lambda data: True, id="generate_all"
    ),
    pytest.param(
        "get",
        "/api/forms/packet/",
        "session",
        {},
        lambda data: data == {"error": "session is required"},
        id="packet",
    ),
]


def _call(api_client, method, url, payload):
    if method == "post":
        return api_client.post(url, payload, format="json")
    return api_client.get(url, payload)


@pytest.mark.django_db
@pytest.mark.parametrize("method,url,key,extra,says", _SESSION_ENDPOINTS)
def test_missing_session_id_is_a_400(api_client, method, url, key, extra, says):
    resp = _call(api_client, method, url, extra)
    assert resp.status_code == status.HTTP_400_BAD_REQUEST
    assert says(resp.data)


@pytest.mark.django_db
@pytest.mark.parametrize("method,url,key,extra,says", _SESSION_ENDPOINTS)
def test_other_users_session_is_a_404(api_client, other_session, method, url, key, extra, says):
    resp = _call(api_client, method, url, {key: other_session.id, **extra})
    assert resp.status_code == status.HTTP_404_NOT_FOUND


# ── Only a completed intake prepares forms (spec §5.3) ────────────────

FINISH = "Finish your intake before preparing your forms."


@pytest.mark.django_db
class TestCompletionCheck:
    """Until the filer presses Complete, an empty list can't mean "none"."""

    def test_unfinished_intake_cannot_prepare_forms(self, api_client, session_with_debtor, user):
        session = session_with_debtor
        session.status = "in_progress"
        session.save()
        # Line 8 is pay in full, so 103B has left the packet; 101 is in it, unfiled.
        GeneratedForm.objects.create(session=session, form_type="form_103b", generated_by=user)
        unfiled = GeneratedForm.objects.create(
            session=session, form_type="form_101", status="generated", generated_by=user
        )

        generate_all = api_client.post(
            "/api/forms/generate_all/", {"session_id": session.id}, format="json"
        )
        generate = api_client.post(
            "/api/forms/generate/",
            {"session_id": session.id, "form_type": "form_106dec"},
            format="json",
        )
        regenerate = api_client.post(f"/api/forms/{unfiled.id}/regenerate/")
        download = api_client.get(f"/api/forms/{unfiled.id}/download/")

        # One refusal for the whole packet, not one per form, with the page that fixes it.
        assert generate_all.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        assert generate_all.data == {"error": FINISH, "page": "/intake"}
        for resp, form_type in [
            (generate, "form_106dec"),
            (regenerate, "form_101"),
            (download, "form_101"),
        ]:
            assert resp.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
            assert resp.data == {"form_type": form_type, "error": FINISH, "page": "/intake"}
        # Generate All refused before it dropped the form that left the packet.
        assert set(
            GeneratedForm.objects.filter(session=session).values_list("form_type", flat=True)
        ) == {"form_101", "form_103b"}
        unfiled.refresh_from_db()
        assert (unfiled.status, unfiled.field_values) == ("generated", "")

    def test_unfinished_intake_can_still_read_its_packet(self, api_client, session_with_debtor):
        session_with_debtor.status = "in_progress"
        session_with_debtor.save()

        resp = api_client.get("/api/forms/packet/", {"session": session_with_debtor.id})

        assert resp.status_code == status.HTTP_200_OK
        assert len(resp.data["form_types"]) == 15

    def test_an_intake_completed_before_step_10_existed_is_sent_to_step_10(
        self, api_client, session_with_debtor
    ):
        # An intake completed before 4f-ii has no step 10 record. Generate refuses it in step 10's
        # first gate, with the step the dashboard links to, until the filer answers that step.
        FinancialAffairsAnswers.objects.filter(session=session_with_debtor).delete()

        resp = api_client.post(
            "/api/forms/generate/",
            {"session_id": session_with_debtor.id, "form_type": "form_101"},
            format="json",
        )

        assert resp.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        assert resp.data == {
            "form_type": "form_101",
            "error": AFFAIRS_GATE_L2,
            "step": "last_few_years_1",
        }
        assert not GeneratedForm.objects.filter(session=session_with_debtor).exists()

    def test_a_completed_intake_with_no_step_11_answers_is_refused_at_generate(
        self, api_client, session_with_debtor
    ):
        # An intake completed before 4g-ii has no step 11 record. Generate refuses it in step 11's
        # first gate, with the step the dashboard links to, until the filer answers that step.
        PropertyAffairsAnswers.objects.filter(session=session_with_debtor).delete()

        resp = api_client.post(
            "/api/forms/generate/",
            {"session_id": session_with_debtor.id, "form_type": "form_101"},
            format="json",
        )

        assert resp.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        assert resp.data == {
            "form_type": "form_101",
            "error": AFFAIRS_GATE_L13,
            "step": "last_few_years_2",
        }
        assert not GeneratedForm.objects.filter(session=session_with_debtor).exists()

    def test_filed_form_still_downloads_while_the_intake_is_reopened(
        self, api_client, session_with_debtor, user
    ):
        # The filer needs the copy they filed even after an edit sent them back to Review.
        form = _filed_form(session_with_debtor, user, "form_121", {"Debtor1.First name": "Jane"})
        session_with_debtor.status = "in_progress"
        session_with_debtor.save()

        resp = api_client.get(f"/api/forms/{form.id}/download/")

        assert resp.status_code == status.HTTP_200_OK
        assert resp["Content-Type"] == "application/pdf"


# ── The means test is worked out again before the packet is decided (spec §5.6) ──

SPLIT_BY_SOURCE = "Enter your income by source on the Income step."
MARRIAGE = "Answer the question about marriage on the Income step."
NO_MEDIAN_TABLE = (
    "DigniFi doesn't have the income figures for today's date yet, so it can't prepare your "
    "forms. Please try again later."
)
NO_MEDIAN_TABLE_LOGGED = "No Census median income table in force on 2026-10-16 for district ilnd"


def _set_wages(session, wages):
    income = session.income_info
    income.monthly_gross_wages = None if wages is None else Decimal(wages)
    income.save()


def _stale_means_test(session, cmi):
    """A stored result, worked out from income the filer has since changed."""
    MeansTest.objects.update_or_create(
        session=session,
        defaults={
            "district": session.district,
            "median_income_threshold": Decimal("71304.00"),
            "calculated_cmi": Decimal(cmi),
        },
    )


@pytest.mark.django_db
class TestMeansTestWorkedOutAgain:
    """122A-2 and 122A-1 follow the filer's current income, never an old result (DIG-160)."""

    @pytest.mark.parametrize(
        "wages,stale_cmi,above_median",
        [("3000.00", "9000.00", False), ("9000.00", "3000.00", True)],
        ids=["income_fell_below_the_median", "income_rose_above_the_median"],
    )
    def test_stale_means_test_no_longer_decides_the_packet(
        self, api_client, session_with_debtor, wages, stale_cmi, above_median
    ):
        session = session_with_debtor
        _set_wages(session, wages)

        _stale_means_test(session, stale_cmi)
        listed = api_client.get("/api/forms/packet/", {"session": session.id})
        _stale_means_test(session, stale_cmi)
        generated = api_client.post(
            "/api/forms/generate_all/", {"session_id": session.id}, format="json"
        )
        _stale_means_test(session, stale_cmi)
        single = api_client.post(
            "/api/forms/generate/",
            {"session_id": session.id, "form_type": "form_122a2"},
            format="json",
        )

        assert ("form_122a2" in listed.data["form_types"]) is above_median
        # Above the median the pair is held (3h1): both forms refuse together.
        assert generated.data["errors"] == (
            [{"form_type": t, "error": LINE_16, "page": "/means-test"} for t in HELD]
            if above_median
            else []
        )
        assert single.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        if above_median:
            assert not {f["form_type"] for f in generated.data["generated"]} & set(HELD)
            assert single.data == {
                "form_type": "form_122a2",
                "error": LINE_16,
                "page": "/means-test",
            }
        # The stored result is the one worked out from the filer's current income.
        assert MeansTest.objects.get(session=session).calculated_cmi == Decimal(wages)

    def test_unfinished_intake_reads_the_packet_its_stored_data_gives(
        self, api_client, session_with_debtor
    ):
        # Never refused, even with income not yet split by source, and nothing is redone.
        session = session_with_debtor
        session.status = "in_progress"
        session.save()
        session.income_info.monthly_income = json.dumps([3000] * 6)
        _set_wages(session, None)
        _stale_means_test(session, "9000.00")

        resp = api_client.get("/api/forms/packet/", {"session": session.id})

        assert resp.status_code == status.HTTP_200_OK
        assert "form_122a2" in resp.data["form_types"]
        assert MeansTest.objects.get(session=session).calculated_cmi == Decimal("9000.00")

    @pytest.mark.parametrize("gap,sentence", [("not_split", SPLIT_BY_SOURCE), ("no_row", MARRIAGE)])
    def test_income_not_split_refuses_every_call_that_prepares_forms(
        self, api_client, session_with_debtor, user, gap, sentence
    ):
        session = session_with_debtor
        if gap == "not_split":
            # A total saved before income was stored by source.
            session.income_info.monthly_income = json.dumps([3000] * 6)
            _set_wages(session, None)
        else:
            # No income row is first a marriage question never answered (3e1 spec §9.1): the
            # filer can fix it, so it is still the plain-words 422, not a 500.
            session.income_info.delete()
        # Line 8 is pay in full, so 103B has left the packet. 106B-Dec reads no income.
        GeneratedForm.objects.create(session=session, form_type="form_103b", generated_by=user)
        unfiled = GeneratedForm.objects.create(
            session=session, form_type="form_106dec", status="generated", generated_by=user
        )
        filed = _filed_form(session, user, "form_121", {"Debtor1.First name": "Jane"})

        generate_all = api_client.post(
            "/api/forms/generate_all/", {"session_id": session.id}, format="json"
        )
        listed = api_client.get("/api/forms/packet/", {"session": session.id})
        generate = api_client.post(
            "/api/forms/generate/",
            {"session_id": session.id, "form_type": "form_106dec"},
            format="json",
        )
        regenerate = api_client.post(f"/api/forms/{unfiled.id}/regenerate/")
        download = api_client.get(f"/api/forms/{unfiled.id}/download/")
        filed_download = api_client.get(f"/api/forms/{filed.id}/download/")

        # One refusal covers the whole call, the packet list included, with the step that
        # fixes it.
        for resp in (generate_all, listed):
            assert resp.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
            assert resp.data == {"error": sentence, "step": "income_info"}
        for resp in (generate, regenerate, download):
            assert resp.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
            assert resp.data == {
                "form_type": "form_106dec",
                "error": sentence,
                "step": "income_info",
            }
        # Generate All refused before it dropped the form that left the packet.
        assert set(
            GeneratedForm.objects.filter(session=session).values_list("form_type", flat=True)
        ) == {"form_103b", "form_106dec", "form_121"}
        # The filed copy prints what was filed, which needs no means test.
        assert filed_download.status_code == status.HTTP_200_OK

    def test_no_median_table_in_force_is_refused_in_plain_words_and_logged_without_filer_data(
        self, api_client, session_with_debtor, user, caplog
    ):
        session = session_with_debtor
        MedianIncome.objects.filter(district=session.district).delete()
        GeneratedForm.objects.create(session=session, form_type="form_103b", generated_by=user)
        unfiled = GeneratedForm.objects.create(
            session=session, form_type="form_106dec", status="generated", generated_by=user
        )

        def logged_errors():
            return [r.getMessage() for r in caplog.records if r.levelno >= logging.ERROR]

        generate_all = api_client.post(
            "/api/forms/generate_all/", {"session_id": session.id}, format="json"
        )
        # Operations fix this, so the refusal is logged once: the table, the date and the
        # district, and nothing about the filer (logs reach Sentry, DIG-105).
        assert logged_errors() == [NO_MEDIAN_TABLE_LOGGED]
        listed = api_client.get("/api/forms/packet/", {"session": session.id})
        generate = api_client.post(
            "/api/forms/generate/",
            {"session_id": session.id, "form_type": "form_106dec"},
            format="json",
        )
        regenerate = api_client.post(f"/api/forms/{unfiled.id}/regenerate/")
        download = api_client.get(f"/api/forms/{unfiled.id}/download/")

        for resp in (generate_all, listed):
            assert resp.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
            assert resp.data == {"error": NO_MEDIAN_TABLE}
        for resp in (generate, regenerate, download):
            assert resp.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
            assert resp.data == {"form_type": "form_106dec", "error": NO_MEDIAN_TABLE}
        assert set(
            GeneratedForm.objects.filter(session=session).values_list("form_type", flat=True)
        ) == {"form_103b", "form_106dec"}
        assert logged_errors() == [NO_MEDIAN_TABLE_LOGGED] * 5


# ── A filed form is kept after it leaves the packet (DIG-155) ─────────


@pytest.mark.slow
@pytest.mark.django_db
def test_filed_form_survives_leaving_the_packet(api_client, session_with_debtor):
    session = session_with_debtor
    # 103B is in the packet while line 8 says waiver, and leaves it when the answer changes.
    _filing_fee(api_client, session, WAIVER)
    api_client.post("/api/forms/generate_all/", {"session_id": session.id}, format="json")
    form = GeneratedForm.objects.get(session=session, form_type="form_103b")
    assert api_client.post(f"/api/forms/{form.id}/mark_filed/").status_code == 200
    form.refresh_from_db()
    filed_values = json.loads(form.field_values)

    # The filer corrects their first name and completes the intake again, then chooses to pay
    # in full (the filing-fee save reopens the intake; `_filing_fee` completes it again).
    session_url = f"/api/intake/sessions/{session.id}/"
    renamed = api_client.patch(session_url, {"debtor_info": {"first_name": "Janet"}}, format="json")
    assert renamed.status_code == 200
    assert api_client.post(f"{session_url}complete/").status_code == 200
    _filing_fee(api_client, session, {"payment_choice": "pay_in_full"})
    regenerated = api_client.post(
        "/api/forms/generate_all/", {"session_id": session.id}, format="json"
    )
    listed = api_client.get("/api/forms/packet/", {"session": session.id})
    download = api_client.get(f"/api/forms/{form.id}/download/")

    assert "form_103b" not in listed.data["form_types"]
    # Generate All keeps it as filed, and returns it after the packet's forms, so the
    # dashboard still shows it.
    generated = regenerated.data["generated"]
    assert regenerated.data["errors"] == []
    assert (generated[-1]["form_type"], generated[-1]["id"], generated[-1]["status"]) == (
        "form_103b",
        form.id,
        "filed",
    )
    assert [f["form_type"] for f in generated[:-1]] == packet(session)
    form.refresh_from_db()
    assert json.loads(form.field_values) == filed_values
    # It downloads, and prints what was filed, the old name included, in every widget of
    # each name.
    assert download.status_code == status.HTTP_200_OK
    printed = {}
    for w in read_drawn("form_103b", download.content):
        printed.setdefault(w.full_name, set()).add(w.value)
    (part,) = filed_values["parts"]
    typed = {
        name: value for name, value in part["values"].items() if value and not value.startswith("/")
    }
    assert "Jane Doe" in typed.values()
    assert {name: printed.get(name) for name in typed} == {
        name: {value} for name, value in typed.items()
    }


# ── The snapshot stays on the server (DIG-124) ────────────────────────


@pytest.mark.django_db
class TestFieldValuesStayPrivate:
    def _generate_121(self, api_client, session):
        return api_client.post(
            "/api/forms/generate/",
            {"session_id": session.id, "form_type": "form_121"},
            format="json",
        )

    def test_api_never_returns_form_values(self, api_client, session_with_debtor):
        resp = self._generate_121(api_client, session_with_debtor)
        assert resp.status_code == status.HTTP_200_OK
        listed = api_client.get("/api/forms/").data["results"][0]
        for body in (resp.data["form"], listed):
            assert "form_data" not in body
            assert "field_values" not in body
            assert "900-12-3456" not in json.dumps(body)

    def test_full_ssn_is_encrypted_at_rest(self, api_client, session_with_debtor):
        self._generate_121(api_client, session_with_debtor)
        form = GeneratedForm.objects.get(session=session_with_debtor, form_type="form_121")
        assert "900-12-3456" in form.field_values  # Form 121 prints the full SSN
        with connection.cursor() as cursor:
            cursor.execute("SELECT field_values FROM generated_forms WHERE id = %s", [form.id])
            (raw_values,) = cursor.fetchone()
            columns = {
                c.name
                for c in connection.introspection.get_table_description(cursor, "generated_forms")
            }
        assert "900-12-3456" not in raw_values
        assert "900123456" not in raw_values
        assert "form_data" not in columns


# ── An unfinished Assets step refuses the whole call (3b spec §7) ──

OLD_ROW = 'Pick a line on the Assets step for "Old couch".'


@pytest.mark.django_db
class TestAssetStepCheck:
    """A session completed before 3b can't print A/B totals from rows no line owns."""

    def test_an_old_row_refuses_generate_generate_all_regenerate_and_download(
        self, api_client, session_with_debtor, user
    ):
        session = session_with_debtor
        AssetInfo.objects.create(session=session, description="Old couch")
        GeneratedForm.objects.create(session=session, form_type="form_103b", generated_by=user)
        unfiled = GeneratedForm.objects.create(
            session=session, form_type="form_106dec", status="generated", generated_by=user
        )

        generate_all = api_client.post(
            "/api/forms/generate_all/", {"session_id": session.id}, format="json"
        )
        generate = api_client.post(
            "/api/forms/generate/",
            {"session_id": session.id, "form_type": "form_106dec"},
            format="json",
        )
        regenerate = api_client.post(f"/api/forms/{unfiled.id}/regenerate/")
        download = api_client.get(f"/api/forms/{unfiled.id}/download/")

        assert generate_all.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        assert generate_all.data == {"error": OLD_ROW, "step": "assets"}
        for resp in (generate, regenerate, download):
            assert resp.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
            assert resp.data == {"form_type": "form_106dec", "error": OLD_ROW, "step": "assets"}
        # Generate All refused before it dropped the form that left the packet.
        assert GeneratedForm.objects.filter(session=session, form_type="form_103b").exists()

    def test_the_assets_sentence_comes_before_the_means_test(self, api_client, session_with_debtor):
        # With no median table the means test would refuse; the Assets gap is Complete's, so it
        # is named first.
        session = session_with_debtor
        AssetInfo.objects.create(session=session, description="Old couch")
        MedianIncome.objects.all().delete()

        response = api_client.post(
            "/api/forms/generate_all/", {"session_id": session.id}, format="json"
        )

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        assert response.data == {"error": OLD_ROW, "step": "assets"}

    def test_an_income_gap_comes_before_the_assets_sentence(self, api_client, session_with_debtor):
        # Complete's order: the Income step comes before Assets (4a-R1), so a persona seeded
        # before 3b with both gaps is sent to the Income step first.
        session = session_with_debtor
        AssetInfo.objects.create(session=session, description="Old couch")
        session.income_info.delete()

        response = api_client.post(
            "/api/forms/generate_all/", {"session_id": session.id}, format="json"
        )

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        assert response.data["step"] == "income_info"
        assert response.data["error"] != OLD_ROW

    def test_the_packet_list_and_a_filed_download_are_not_refused(
        self, api_client, session_with_debtor, user
    ):
        session = session_with_debtor
        AssetInfo.objects.create(session=session, description="Old couch")
        filed = _filed_form(session, user, "form_121", {"Debtor1.First name": "Jane"})

        listed = api_client.get("/api/forms/packet/", {"session": session.id})
        filed_download = api_client.get(f"/api/forms/{filed.id}/download/")

        assert listed.status_code == status.HTTP_200_OK
        assert filed_download.status_code == status.HTTP_200_OK

    @pytest.mark.parametrize(
        ("rows_before", "box"),
        [
            (0, "Line 18.1: Institution or issuer name"),  # in a box on the form
            (3, "Institution or issuer name"),  # in a column of its attached sheet
        ],
        ids=["on_a_slot", "on_a_sheet"],
    )
    def test_a_letter_the_form_can_t_print_is_a_422_linking_to_assets(
        self, api_client, session_with_debtor, rows_before, box
    ):
        # The Assets step is finished here, so the refusal is the letter's and not a gap's.
        session = session_with_debtor
        answer_asset_lines(session, yes=["18"])
        for n in range(rows_before):
            AssetInfo.objects.create(
                session=session, ab_line="18", description=f"Row {n}", current_value=Decimal(1)
            )
        AssetInfo.objects.create(
            session=session, ab_line="18", description="Bad □ name", current_value=Decimal(1)
        )

        resp = api_client.post(
            "/api/forms/generate/",
            {"session_id": session.id, "form_type": "schedule_a_b"},
            format="json",
        )

        assert resp.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        assert resp.data["step"] == "assets"
        assert box in resp.data["error"]
        assert "□" in resp.data["error"]


CLAIM_GAP = "Enter the street, city, two-letter state and ZIP for Demo Card Services."


def _debt_without_an_address(session):
    # complete_debt clears the "no amounts owed" answer answer_household set, so the address
    # gap is the first.
    return complete_debt(session, creditor_name="Demo Card Services", street_address="")


@pytest.mark.django_db
class TestClaimStepCheck:
    """A filer who left a claims answer out can't have forms printed from the gap."""

    def test_a_claim_gap_refuses_generate_generate_all_regenerate_and_download(
        self, api_client, session_with_debtor, user
    ):
        session = session_with_debtor
        _debt_without_an_address(session)
        GeneratedForm.objects.create(session=session, form_type="form_103b", generated_by=user)
        unfiled = GeneratedForm.objects.create(
            session=session, form_type="form_106dec", status="generated", generated_by=user
        )

        generate_all = api_client.post(
            "/api/forms/generate_all/", {"session_id": session.id}, format="json"
        )
        generate = api_client.post(
            "/api/forms/generate/",
            {"session_id": session.id, "form_type": "form_106dec"},
            format="json",
        )
        regenerate = api_client.post(f"/api/forms/{unfiled.id}/regenerate/")
        download = api_client.get(f"/api/forms/{unfiled.id}/download/")

        assert generate_all.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        assert generate_all.data == {"error": CLAIM_GAP, "step": "debts"}
        for resp in (generate, regenerate, download):
            assert resp.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
            assert resp.data == {
                "form_type": "form_106dec",
                "error": CLAIM_GAP,
                "step": "debts",
            }
        # Generate All refused before it dropped the form that left the packet.
        assert GeneratedForm.objects.filter(session=session, form_type="form_103b").exists()

    def test_the_assets_sentence_comes_before_a_claim_gap(self, api_client, session_with_debtor):
        session = session_with_debtor
        AssetInfo.objects.create(session=session, description="Old couch")
        _debt_without_an_address(session)

        response = api_client.post(
            "/api/forms/generate_all/", {"session_id": session.id}, format="json"
        )

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        assert response.data == {"error": OLD_ROW, "step": "assets"}

    def test_a_claim_gap_is_refused_before_the_means_test_is_worked_out(
        self, api_client, session_with_debtor
    ):
        session = session_with_debtor
        _debt_without_an_address(session)
        MedianIncome.objects.all().delete()

        response = api_client.post(
            "/api/forms/generate_all/", {"session_id": session.id}, format="json"
        )

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        assert response.data == {"error": CLAIM_GAP, "step": "debts"}

    def test_the_packet_list_never_refuses_a_claim_gap(self, api_client, session_with_debtor):
        session = session_with_debtor
        _debt_without_an_address(session)

        listed = api_client.get("/api/forms/packet/", {"session": session.id})

        assert listed.status_code == status.HTTP_200_OK

    def test_a_filed_download_is_not_refused_for_a_claim_gap(
        self, api_client, session_with_debtor, user
    ):
        session = session_with_debtor
        _debt_without_an_address(session)
        filed = _filed_form(session, user, "form_121", {"Debtor1.First name": "Jane"})

        download = api_client.get(f"/api/forms/{filed.id}/download/")

        assert download.status_code == status.HTTP_200_OK

    def test_a_linked_row_with_no_lives_here_answer_names_the_assets_step(
        self, api_client, session_with_debtor
    ):
        # The Assets step is finished (line 1 answered Yes, its row whole), so the gap that
        # speaks is the one about the row a debt links to.
        session = session_with_debtor
        answer_asset_lines(session, ["1"])
        home = AssetInfo(
            session=session,
            ab_line="1",
            current_value=Decimal("100000.00"),
            entire_value=Decimal("100000.00"),
        )
        home.set_details(
            {"street": "7823 S Sangamon St", "property_kinds": ["single_family"], "who": "only_you"}
        )
        home.save()
        complete_debt(
            session,
            creditor_name="Demo Mortgage Services",
            debt_type="mortgage",
            is_secured=True,
            secured_by=home,
        )

        response = api_client.post(
            "/api/forms/generate_all/", {"session_id": session.id}, format="json"
        )

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        assert response.data == {
            "error": (
                "Answer “Do you live here?” for 7823 S Sangamon St on line 1 of the Assets step."
            ),
            "step": "assets",
        }


FILED_BEFORE_4G = Path(__file__).with_name("form_107_filed_before_4g.json")


@pytest.mark.slow
def test_a_form_107_filed_before_step_11_keeps_what_it_was_filed_with(
    api_client, session_with_debtor, user
):
    # R2-5: a filed form prints what was filed, whatever the schema says later (DIG-155)
    session = session_with_debtor
    stored = json.loads(FILED_BEFORE_4G.read_text())
    filed = _filed_form(session, user, "form_107", stored)
    download = api_client.get(f"/api/forms/{filed.id}/download/")
    everything = api_client.post(
        "/api/forms/generate_all/", {"session_id": session.id}, format="json"
    )
    marked = api_client.post(f"/api/forms/{filed.id}/mark_filed/")

    assert download.status_code == 200
    drawn = read_drawn("form_107", download.content, stored["parts"])
    street = [w.value for w in drawn if w.full_name == "Street address 1b Debtor 1"]
    assert street == ["10 Demo Ct"]  # line 2's first street slot
    ticked = [w.state for w in drawn if w.full_name == "check29" and w.state not in ("", "/Off")]
    assert ticked == ["/no"]
    # Lines 13-28 as a pre-4g Form 107 stored them, under the carried schema's untagged names
    # (FR-MINORS M15): this branch re-bound every one, and what was filed still prints
    printed = {(w.full_name, w.value or w.state) for w in drawn}
    assert {
        ("Describe1 15", "Demo laptop stolen from car"),
        ("Date1 18a", "04/05/2025"),
        ("check Checking 20a", "/yes"),
        ("Name of site 24a", "Demo Lot"),
        ("Date to 27a", "05/06/2025"),
    } <= printed
    returned = [f for f in everything.data["generated"] if f["form_type"] == "form_107"]
    assert [(f["id"], f["status"]) for f in returned] == [(filed.id, "filed")]
    assert (marked.status_code, marked.data["status"]) == (200, "filed")
    filed.refresh_from_db()
    assert (filed.status, json.loads(filed.field_values)) == ("filed", stored)


# G14's three sources of the filer's own number, as Task 5 builds them: (where it is stored, as the
# filer typed it, the same nine digits spelled as an EIN)
FILERS_NUMBERS = [
    ("ssn", "123-45-6789", "12-3456789"),
    ("itin", "912-70-1234", "91-2701234"),
    ("other_ssn", "234-56-7890", "23-4567890"),
]


@pytest.mark.slow
@pytest.mark.parametrize("source,typed,ein", FILERS_NUMBERS)
def test_no_reply_log_or_message_carries_the_filers_number(
    api_client, session, caplog, source, typed, ein
):
    # G14, Ruling 4gii-3: a line 27 EIN typed with the filer's own SSN or ITIN digits is named on
    # Review without them and prints blank, on its slot and on the sheet. No gap, reply, stored
    # value of Form 107, drawn page or log line carries the number in any spelling. Forms 101 and
    # 121 print the filer's own numbers by design and are not read here. The session read, a
    # session PATCH's reply and the successful Complete's reply still echo the EIN as typed (B47,
    # R-37, Ruling 4gii-3): asserted last, so the scope shows.
    DebtorInfo.objects.create(
        session=session,
        first_name="Jane",
        last_name="Doe",
        ssn=typed if source == "ssn" else "900-12-3456",  # IRS-reserved range: synthetic
        date_of_birth=date(1990, 1, 15),
        phone="312-555-0100",
        email="jane.doe@example.com",
        street_address="123 Main St",
        city="Chicago",
        state="IL",
        zip_code="60601",
    )
    if source != "ssn":
        answer_petition(session, **{source: typed})
    row = {
        "street": "1 Demo St",
        "street_2": "Suite 2",
        "city": "Chicago",
        "state": "IL",
        "zip": "60601",
        "nature": "Demo repairs",
        "accountant": "Demo Books",
        "from": "01/02/2020",
        "to": "03/04/2024",
    }
    # Rows 1 and 4 hold the filer's number: row 1 prints in the form's first slot, row 4 on the
    # attached sheet, since the form has three
    eins = [ein, "98-7654321", "98-7654322", ein]
    rows = [{**row, "name": f"Demo Shop {n}", "ein": e} for n, e in enumerate(eins, start=1)]
    answer_property_affairs(
        session, l13_answer=None, l27_answer="yes", l27_sole_proprietor="yes", l27_rows=rows
    )
    session.status = "in_progress"
    session.save()
    url = f"/api/intake/sessions/{session.id}/"

    with caplog.at_level(logging.DEBUG):
        unanswered = api_client.get(f"{url}gaps/")
        refused = api_client.post(f"{url}complete/")
        patched = api_client.patch(url, {"property_affairs": {"l13_answer": "no"}}, format="json")
        completed = api_client.post(f"{url}complete/")
        gaps = api_client.get(f"{url}gaps/")
        generate = api_client.post(
            "/api/forms/generate/",
            {"session_id": session.id, "form_type": "form_107"},
            format="json",
        )
        everything = api_client.post(
            "/api/forms/generate_all/", {"session_id": session.id}, format="json"
        )
        form = GeneratedForm.objects.get(session=session, form_type="form_107")
        download = api_client.get(f"/api/forms/{form.id}/download/")
    read = api_client.get(url)

    # Review names the EIN on line 27, without its digits, before and after line 13 is answered
    for listed in (unanswered, gaps):
        assert listed.status_code == 200
        assert AFFAIRS_DETAIL_L27_EIN_SAME in [g["message"] for g in listed.data["gaps"]]
    assert refused.status_code == 400
    assert refused.data["errors"][0] == {"step": "last_few_years_2", "message": AFFAIRS_GATE_L13}
    assert patched.status_code == 200
    assert completed.status_code == 200
    assert generate.status_code == 200
    assert (everything.status_code, everything.data["errors"]) == (200, [])
    assert download.status_code == 200
    form.refresh_from_db()
    document = json.loads(form.field_values)
    (values,) = [part["values"] for part in document["parts"] if part["kind"] == "form"]
    (sheet,) = [part for part in document["parts"] if part["kind"] == "sheet"]
    # The other businesses' EINs print, so a blank EIN box is the filer's number held back
    assert values.get("Debtor1.Employer Identification Number27a", "") == ""
    assert values["Debtor1.Employer Identification Number27b"] == "987654321"
    drawn = read_drawn("form_107", download.content, document["parts"])
    sheet_rows = [cells for page in read_sheet_part(download.content, sheet) for cells in page.rows]
    # Row 4 was read off the attached sheet
    assert any("Demo Shop 4" in cell for cells in sheet_rows for cell in cells)

    collected = {
        "gaps with line 13 unanswered": json.dumps(unanswered.data, default=str),
        "the refused Complete": json.dumps(refused.data, default=str),
        "gaps": json.dumps(gaps.data, default=str),
        "Generate": json.dumps(generate.data, default=str),
        "Generate All": json.dumps(everything.data, default=str),
        "the stored Form 107": json.dumps(document),
        "the drawn Form 107": "\n".join(w.value for w in drawn),
        "the drawn sheet": "\n".join(cell for cells in sheet_rows for cell in cells),
        "the log": "\n".join([r.getMessage() for r in caplog.records] + [caplog.text]),
    }
    for spelling in (typed.replace("-", ""), typed, ein):
        assert [where for where, text in collected.items() if spelling in text] == [], spelling
    # The replies that read the session back echo what the filer typed (B47, R-37, Ruling
    # 4gii-3): the scope this test leaves open, each named (FR-MINORS M19)
    echoes = {
        "the session read": read.data,
        "the PATCH reply": patched.data,
        "the successful Complete": completed.data["session"],
    }
    for where, body in echoes.items():
        assert body["property_affairs"]["l27_rows"][0]["ein"] == ein, where


def test_the_ui_spec_endpoint_is_gone(api_client, unauth_client):
    # The view had permission_classes = [], so the anonymous client is checked too.
    assert api_client.get("/api/forms/schema/form_101/ui-spec/").status_code == 404
    assert unauth_client.get("/api/forms/schema/form_101/ui-spec/").status_code == 404


class TestStepsAnsweredAfterComplete:
    """Complete waits for the Filing fee and Exempt property steps, but a completed intake's
    gates are not re-listed: each form's own `requires` still refuses its card (DIG-623)."""

    URL = "/api/forms/generate_all/"

    def test_a_date_that_passes_after_complete_holds_back_form_103a_alone(
        self, api_client, session_with_debtor, monkeypatch
    ):
        session = session_with_debtor
        _filing_fee(
            api_client,
            session,
            {"payment_choice": "installments", "installments": default_installments()},
        )
        monkeypatch.setattr("apps.districts.dated_tables._today", lambda: date(2026, 10, 24))

        gaps = api_client.get(f"/api/intake/sessions/{session.id}/gaps/").json()["gaps"]
        resp = api_client.post(self.URL, {"session_id": session.id}, format="json")

        assert "filing_fee" not in [g["step"] for g in gaps]
        assert resp.status_code == status.HTTP_200_OK
        assert [e["form_type"] for e in resp.data["errors"]] == ["form_103a"]
        assert resp.data["errors"][0]["step"] == "filing_fee"
        assert resp.data["generated"]

    def test_a_law_list_replaced_after_complete_holds_back_schedule_c_alone(
        self, api_client, session_with_debtor
    ):
        from apps.districts.models import ExemptionCatalog, ExemptionLaw
        from apps.intake.completion import completion_gaps
        from apps.intake.exemptions import EXEMPTION_GAP_LAW_CHANGED
        from apps.intake.fee_gaps import exemption_step_gaps
        from apps.intake.models import ExemptionClaim

        session = session_with_debtor
        asset = AssetInfo.objects.create(
            session=session, ab_line="17", description="Demo Bank", current_value=Decimal("100")
        )
        asset.set_details({"kind": "checking"})
        asset.save()
        ExemptionClaim.objects.create(
            session=session,
            asset=asset,
            law="il_735_5_12_1001_c",
            amount_kind="dollars",
            amount=Decimal("100.00"),
            had_property=True,
        )
        answer_asset_lines(session, yes=["17"])
        session.exemption_answers.no_claims = False
        session.exemption_answers.save()
        # A Public Act replaced the list: a newer list is in force whose laws leave out the
        # claim's key
        newer = ExemptionCatalog.objects.create(
            effective_date=date(2026, 10, 1), source_url="https://example.test/act"
        )
        ExemptionLaw.objects.create(
            catalog=newer,
            key="demo_other_law",
            position=1,
            jurisdiction="illinois",
            citation="Demo law",
            source_url="https://example.test/act",
        )

        gaps = api_client.get(f"/api/intake/sessions/{session.id}/gaps/").json()["gaps"]
        resp = api_client.post(self.URL, {"session_id": session.id}, format="json")

        # The status is what keeps /gaps/ clear: the step's own gaps are not empty
        assert exemption_step_gaps(session)
        assert "exemptions" not in [g["step"] for g in gaps]
        assert resp.status_code == status.HTTP_200_OK, resp.data
        assert [(e["form_type"], e.get("step")) for e in resp.data["errors"]] == [
            ("schedule_c", "exemptions")
        ]
        assert len(resp.data["generated"]) > 5
        session.status = "in_progress"
        assert EXEMPTION_GAP_LAW_CHANGED.format(name="Demo Bank") in [
            g.message for g in completion_gaps(session) if g.step == "exemptions"
        ]

    def test_an_intake_completed_before_these_steps_still_generates_its_other_forms(
        self, api_client, session_with_debtor
    ):
        session = session_with_debtor
        FilingFee.objects.filter(session=session).delete()
        session.exemption_answers.delete()

        resp = api_client.post(self.URL, {"session_id": session.id}, format="json")

        assert resp.status_code == status.HTTP_200_OK, resp.data
        refused = {e["form_type"]: e.get("step") for e in resp.data["errors"]}
        assert refused == {"form_101": "filing_fee", "schedule_c": "exemptions"}
        assert len(resp.data["generated"]) > 5
