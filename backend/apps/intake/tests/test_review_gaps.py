"""
Step 12 (Review) asks Form 101 line 15, page 8's two awareness questions and the paid preparer,
and `review_answer_gaps` says what is still open, in the words the browser's `openReviewGaps`
uses. One case file (`reviewGapCases.json`) holds both sides to the same lists, so a filer is
told the same thing on Review as Complete tells them (4i-i, T5a1).
"""

import json
from types import MappingProxyType

import pytest
from django.conf import settings

from apps.forms.services import petition_fit
from apps.intake.models import IntakeSession, PetitionAnswers
from apps.intake.petition import FORMS_OF_KEY
from apps.intake.review import review_answer_gaps, review_step_gaps
from apps.intake.tests.builders import answer_petition

FRONTEND = settings.BASE_DIR.parent / "frontend" / "src"
CASES = (
    FRONTEND / "components" / "wizard" / "steps" / "petition" / "reviewGapCases.json"
)  # noqa: E501
THREE_FORMS = ("form_101", "form_106dec", "form_107")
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
    assert [g.forms for g in gaps if g.kind == "gate"] == [(), (), ()]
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
    session = _session(filer, **ANSWERED, paid_preparer="no", preparer_name="0" * 57)

    def refuse(*args, **kwargs):
        raise AssertionError("a name kept under No must not be measured")

    monkeypatch.setattr(petition_fit, "too_long", refuse)
    assert review_step_gaps(session) == []


def test_the_default_too_wide_is_empty_and_shared_safely():
    # The argument's default is one immutable empty mapping, never a mutable dict
    assert isinstance(review_answer_gaps.__defaults__[0], MappingProxyType)
