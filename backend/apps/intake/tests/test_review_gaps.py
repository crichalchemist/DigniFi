"""
Review asks Form 101 line 15, page 8's two awareness questions and the paid preparer,
and `review_answer_gaps` says what is still open, in the words the browser's `openReviewGaps`
uses. One case file (`reviewGapCases.json`) holds both sides to the same lists, so a filer is
told the same thing on Review as Complete tells them (4i-i, T5a1).
"""

import json
from datetime import date
from decimal import Decimal

import pytest
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import call_command
from rest_framework.test import APIClient

from apps.districts.models import District
from apps.forms.models import GeneratedForm
from apps.forms.registry import FORM_101_NO_ESTIMATE, build_field_values
from apps.forms.schema import load_schema
from apps.forms.services import petition_fit
from apps.forms.tests.pdf_readback import read_drawn
from apps.intake import petition
from apps.intake.affairs import AFFAIRS_GATE_L13
from apps.intake.claims import CLAIM_GAP_LEGACY_VEHICLE
from apps.intake.completion import completion_gaps
from apps.intake.models import (
    DebtorInfo,
    ExemptionAnswers,
    ExpenseInfo,
    IncomeInfo,
    IntakeSession,
    PetitionAnswers,
    PropertyAffairsAnswers,
)
from apps.intake.petition import FORMS_OF_KEY
from apps.intake.review import (
    DETAIL_COUNSELING_NOT_YET,
    DETAIL_NOT_REQUIRED,
    DETAIL_PREPARER_NAME,
    GATE_AWARE_CONSEQUENCES,
    GATE_AWARE_FRAUD,
    GATE_UPL_ACKNOWLEDGED,
    review_answer_gaps,
    review_step_gaps,
)
from apps.intake.tests.builders import answer_household, answer_petition, finish_intake

User = get_user_model()

FRONTEND = settings.BASE_DIR.parent / "frontend" / "src"
CASES = FRONTEND / "components" / "wizard" / "steps" / "petition" / "reviewGapCases.json"
THREE_FORMS = ("form_101", "form_106dec", "form_107")
# The owner's words for each set of forms a too-long preparer name can name (4i-i)
SIX_FILLS = {
    ("form_106dec",): "Form 106Dec",
    ("form_107",): "Form 107",
    ("form_101", "form_106dec"): "Forms 101 and 106Dec",
    ("form_101", "form_107"): "Forms 101 and 107",
    ("form_106dec", "form_107"): "Forms 106Dec and 107",
    THREE_FORMS: "Forms 101, 106Dec and 107",
}
ANSWERED = {"credit_counseling": "certificate", "aware_consequences": "yes", "aware_fraud": "yes"}


def _cases():
    if not FRONTEND.is_dir():
        pytest.skip("the frontend's source isn't here (compose's backend mounts backend/ only)")
    assert CASES.exists(), "reviewGapCases.json is missing"
    return json.loads(CASES.read_text())


def _case(name):
    return next(c for c in _cases() if c["name"] == name)


def test_each_case_lists_the_gaps_the_browser_lists():
    cases = _cases()
    assert len(cases) >= 25
    for case in cases:
        found = [{"kind": g.kind, "message": str(g)} for g in review_answer_gaps(case["answers"])]
        assert found == case["gaps"], case["name"]


def test_the_case_file_is_sized_from_the_servers_cap():
    exact = _case("a name of exactly the cap under Yes")
    assert len(exact["answers"]["preparer_name"]) == PetitionAnswers.TEXT_LIMITS["preparer_name"]


def test_each_gap_carries_its_step_and_forms():
    gaps = review_answer_gaps(_case("untouched")["answers"])
    assert {g.step for g in gaps} == {"review"}
    assert [g.forms for g in gaps if g.kind == "gate"] == [(), (), (), ()]
    counseling = next(g for g in gaps if g.kind == "detail")
    assert counseling.forms == FORMS_OF_KEY["credit_counseling"] == ("form_101",)
    for name in ("preparer Yes, no name", "name over the cap under Yes"):
        (gap,) = review_answer_gaps(_case(name)["answers"])
        assert gap.forms == THREE_FORMS, name
    (gap,) = review_answer_gaps(_case("not_required with no reason")["answers"])
    assert gap.forms == FORMS_OF_KEY["not_required_reason"]


def _session(filer, **answers):
    _, first = filer
    session = IntakeSession.objects.create(user=first.user, district=first.district)
    answer_petition(session, **answers)
    return session


def test_a_name_only_106decs_box_refuses_is_named_for_form_106dec(filer, monkeypatch):
    # R2-11: Form 106Dec's box is narrower than Form 101's; a name within the cap can still be
    # refused there, and the filer is told which form
    session = _session(filer, **ANSWERED, paid_preparer="yes", preparer_name="Demo Typing Service")
    monkeypatch.setattr(
        petition_fit,
        "too_long",
        lambda s, keys: {("preparer_name", None, None): frozenset({"form_106dec"})},
    )
    (gap,) = review_step_gaps(session)
    assert str(gap) == (
        "Your answer for the paid preparer's name is too long for its box on Form 106Dec."
    )
    assert gap.forms == ("form_106dec",)
    assert (gap.kind, gap.step) == ("detail", "review")


def test_a_long_name_kept_under_no_is_never_measured(filer, monkeypatch):
    session = _session(
        filer,
        **ANSWERED,
        paid_preparer="no",
        preparer_name="0" * (PetitionAnswers.TEXT_LIMITS["preparer_name"] + 1),
    )

    def refuse(*args, **kwargs):
        raise AssertionError("a name kept under No must not be measured")

    monkeypatch.setattr(petition_fit, "too_long", refuse)
    assert review_step_gaps(session) == []


def test_the_six_preparer_fills_are_the_owners():
    for forms, words in SIX_FILLS.items():
        assert petition.FORMS_WORDS[forms] == words


# --- Review holds Complete (4i-i, T5c) -------------------------------------------------------


@pytest.fixture
def finished(db):
    """A session whose every step is answered, Review's included (the builders' defaults), with
    a median table in force so the forms can be prepared."""
    call_command("loaddata", "ilnd_2025_data", verbosity=0)
    user = User.objects.create_user(username="reviewfiler", password="pw")
    session = IntakeSession.objects.create(
        user=user, district=District.objects.get(code="ilnd"), current_step=12
    )
    DebtorInfo.objects.create(
        session=session,
        first_name="Jane",
        last_name="Doe",
        ssn="900-12-3456",  # IRS-reserved range: synthetic
        date_of_birth=date(1990, 1, 15),
        street_address="123 Main St",
        city="Chicago",
        state="IL",
        zip_code="60601",
    )
    IncomeInfo.objects.create(
        session=session, marital_status="not_married", monthly_gross_wages=Decimal("2000.00")
    )
    answer_household(session, payroll_tax=Decimal("250.00"))
    finish_intake(session)
    return session


@pytest.fixture
def api(finished):
    client = APIClient()
    client.force_authenticate(finished.user)
    return client


def _url(session, action=""):
    return f"/api/intake/sessions/{session.pk}/{action}"


def _fresh(session):
    return IntakeSession.objects.get(pk=session.pk)


def _line_15_boxes():
    return {
        f.pdf_field: f
        for f in load_schema("form_101").fields
        if f.label.startswith("Debtor 1, line 15")
    }


def _ticked_on_line_15(pdf_bytes):
    boxes = _line_15_boxes()
    return {
        w.full_name
        for w in read_drawn("form_101", pdf_bytes)
        if w.full_name in boxes and w.state not in ("", "/Off")
    }


def _generate(client, session, form_type="form_101"):
    return client.post(
        "/api/forms/generate/", {"session_id": session.pk, "form_type": form_type}, format="json"
    )


def test_complete_refuses_while_a_review_gate_is_open_with_step_review(finished, api):
    answer_petition(finished, aware_fraud=None)

    response = api.post(_url(finished, "complete/"))

    assert response.status_code == 400
    assert response.data["errors"] == [{"step": "review", "message": GATE_AWARE_FRAUD}]


def test_step_12s_gaps_come_after_step_11s_and_before_the_legacy_gaps(finished):
    # A line 13 gate (step 11), a review gate and a typed vehicle payment no link covers (the
    # claims tail) come in wizard order, the tail last
    record = PropertyAffairsAnswers.objects.get(session=finished)
    record.merge({"l13_answer": None})
    record.save()
    answer_petition(finished, aware_consequences=None)
    ExpenseInfo.objects.filter(session=finished).update(vehicle_payment=Decimal("500.00"))

    listed = [(g.step, str(g)) for g in completion_gaps(_fresh(finished))]

    assert listed == [
        ("last_few_years_2", AFFAIRS_GATE_L13),
        ("review", GATE_AWARE_CONSEQUENCES),
        ("debts", CLAIM_GAP_LEGACY_VEHICLE.format(typed="500.00", linked="0.00")),
    ]


def test_not_yet_lets_complete_through_and_form_101_prints_line_15_blank(finished, api):
    answer_petition(finished, credit_counseling="not_yet")

    assert api.post(_url(finished, "complete/")).status_code == 200
    gaps = api.get(_url(finished, "gaps/")).data["gaps"]
    assert gaps == [
        {
            "message": DETAIL_COUNSELING_NOT_YET,
            "step": "review",
            "kind": "detail",
            "forms": ["form_101"],
        }
    ]
    values = build_field_values("form_101", _fresh(finished))
    assert not {k for k in _line_15_boxes() if values.get(k) == "/On"}
    generated = _generate(api, finished)
    assert generated.status_code == 200, generated.data
    download = api.get(f"/api/forms/{generated.data['form']['id']}/download/")
    assert _ticked_on_line_15(download.content) == set()


def test_not_required_with_no_reason_generates_with_the_parent_box_alone(finished, api):
    answer_petition(finished, credit_counseling="not_required")

    assert api.post(_url(finished, "complete/")).status_code == 200
    gaps = api.get(_url(finished, "gaps/")).data["gaps"]
    assert gaps == [
        {
            "message": DETAIL_NOT_REQUIRED,
            "step": "review",
            "kind": "detail",
            "forms": ["form_101"],
        }
    ]
    generated = _generate(api, finished)
    assert generated.status_code == 200, generated.data
    download = api.get(f"/api/forms/{generated.data['form']['id']}/download/")
    parent = next(
        k for k, f in _line_15_boxes().items() if f.rule == "credit_counseling_not_required"
    )
    assert _ticked_on_line_15(download.content) == {parent}


def test_an_exigent_explanation_stored_prints_nowhere_on_form_101(finished):
    # R-6: Review doesn't ask the explanation, so a stored one is never printed
    answer_petition(finished, credit_counseling="exigent", exigent_text="Demo exigent explanation")

    values = build_field_values("form_101", _fresh(finished))

    exigent = next(k for k, f in _line_15_boxes().items() if f.rule == "credit_counseling_exigent")
    assert values[exigent] == "/On"
    assert not [v for v in values.values() if "Demo exigent explanation" in str(v)]


def test_an_intake_completed_without_step_12s_answers_is_refused_at_generate_with_the_review_step(
    finished, api
):
    assert api.post(_url(finished, "complete/")).status_code == 200
    record = PetitionAnswers.objects.get(session=finished)
    record.merge({"aware_consequences": None, "aware_fraud": None, "paid_preparer": None})
    record.save()  # saved without reopening: the intake is still completed
    # Line 17 is open too, so Review's refusal is shown to come first (Review Focus 5)
    ExemptionAnswers.objects.filter(session=finished).update(funds_available=None)
    finished = _fresh(finished)  # the cached reverse one-to-one holds the old estimate (PF-J10b)
    rows = {
        t: GeneratedForm.objects.create(session=finished, form_type=t, status="generated")
        for t in ("form_101", "form_122a1")
    }
    refusal = {"error": GATE_AWARE_CONSEQUENCES, "step": "review"}

    single = _generate(api, finished)
    everything = api.post("/api/forms/generate_all/", {"session_id": finished.pk}, format="json")
    filed = api.post(f"/api/forms/{rows['form_122a1'].pk}/mark_filed/")

    assert (single.status_code, single.data) == (422, {"form_type": "form_101", **refusal})
    assert (everything.status_code, everything.data) == (422, refusal)
    assert "form_type" not in everything.data
    assert GeneratedForm.objects.filter(pk__in=[r.pk for r in rows.values()]).count() == 2
    assert (filed.status_code, filed.data) == (422, {"form_type": "form_122a1", **refusal})
    assert GeneratedForm.objects.get(pk=rows["form_122a1"].pk).status == "generated"

    # Once Review is answered, Complete passes and Form 101 is refused for line 17 alone, on the
    # Exempt property step, with no page
    answer_petition(finished, aware_consequences="yes", aware_fraud="yes", paid_preparer="no")
    assert api.post(_url(finished, "complete/")).status_code == 200
    refused = _generate(api, finished)
    assert (refused.status_code, refused.data) == (
        422,
        {"form_type": "form_101", "error": FORM_101_NO_ESTIMATE, "step": "exemptions"},
    )
    assert "page" not in refused.data


def test_an_intake_completed_before_the_acknowledgment_is_refused_until_it_is_ticked(finished, api):
    assert api.post(_url(finished, "complete/")).status_code == 200
    record = PetitionAnswers.objects.get(session=finished)
    record.merge({"upl_acknowledged": None})
    record.save()  # saved without reopening: the intake is still completed
    finished = _fresh(finished)
    rows = {
        t: GeneratedForm.objects.create(session=finished, form_type=t, status="generated")
        for t in ("form_101", "form_122a1")
    }
    refusal = {"error": GATE_UPL_ACKNOWLEDGED, "step": "review"}

    single = _generate(api, finished)
    everything = api.post("/api/forms/generate_all/", {"session_id": finished.pk}, format="json")
    download = api.get(f"/api/forms/{rows['form_101'].pk}/download/")
    pair = api.post("/api/forms/mark_pair_filed/", {"session_id": finished.pk}, format="json")
    packet = api.get(f"/api/forms/packet/?session={finished.pk}")

    assert (single.status_code, single.data) == (422, {"form_type": "form_101", **refusal})
    assert (everything.status_code, everything.data) == (422, refusal)
    assert GeneratedForm.objects.filter(pk__in=[r.pk for r in rows.values()]).count() == 2
    assert download.status_code == 422
    assert download.data["step"] == "review"
    assert download.data["error"] == GATE_UPL_ACKNOWLEDGED
    assert pair.status_code == 422
    assert pair.data["step"] == "review"
    assert pair.data["error"] == GATE_UPL_ACKNOWLEDGED
    assert packet.status_code == 200

    patched = api.patch(
        _url(finished), {"petition_answers": {"upl_acknowledged": "yes"}}, format="json"
    )
    assert patched.status_code == 200, patched.data
    assert _fresh(finished).status == "in_progress"
    assert api.post(_url(finished, "complete/")).status_code == 200
    assert _generate(api, finished).status_code == 200


def test_the_gaps_endpoint_puts_the_blank_preparer_name_on_three_cards(finished, api):
    answer_petition(finished, paid_preparer="yes")

    (gap,) = api.get(_url(finished, "gaps/")).data["gaps"]

    assert gap == {
        "message": DETAIL_PREPARER_NAME,
        "step": "review",
        "kind": "detail",
        "forms": ["form_101", "form_106dec", "form_107"],
    }


def test_a_review_answer_changed_after_complete_reopens_the_intake_and_complete_finishes_it_again(
    finished, api
):
    assert api.post(_url(finished, "complete/")).status_code == 200
    assert _fresh(finished).status == "completed"

    patched = api.patch(_url(finished), {"petition_answers": {"aware_fraud": "no"}}, format="json")

    assert patched.status_code == 200, patched.data
    assert _fresh(finished).status == "in_progress"
    assert api.post(_url(finished, "complete/")).status_code == 200
    assert _fresh(finished).status == "completed"
