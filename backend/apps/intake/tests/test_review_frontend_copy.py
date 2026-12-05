"""
Review (step 12) judges its questions in the browser and the server judges them again, so a few
things are typed on both sides: the seven gap sentences (copy.ts, mirrored from review.py), the
keys step 12 names, the preparer's name label and the three forms' words (4i-i, T5a1). A
sentence worded differently on one side tells the filer one thing on Review and another when
Complete refuses.
"""

import re

import pytest

from apps.forms.services.answer_records import PETITION_STEP_OF_KEY
from apps.intake import petition, review
from apps.intake.models import PetitionAnswers
from apps.intake.schedule_i import DETAIL_TOO_LONG
from apps.intake.tests.test_petition_frontend_copy import (
    FRONTEND,
    PETITION_DIR,
    _copy_sentences,
)

GAPS_TS = PETITION_DIR / "petitionGaps.ts"
LIMITS_TS = FRONTEND / "constants" / "petitionLimits.ts"
COPY_TS = FRONTEND / "constants" / "copy.ts"
THREE_FORMS = ("form_101", "form_106dec", "form_107")
SIX_FILLS = {
    ("form_106dec",): "Form 106Dec",
    ("form_107",): "Form 107",
    ("form_101", "form_106dec"): "Forms 101 and 106Dec",
    ("form_101", "form_107"): "Forms 101 and 107",
    ("form_106dec", "form_107"): "Forms 106Dec and 107",
    THREE_FORMS: "Forms 101, 106Dec and 107",
}
ANSWERED = {
    "credit_counseling": "certificate",
    "aware_consequences": "yes",
    "aware_fraud": "yes",
    "paid_preparer": "yes",
    "preparer_name": "Demo Typing Service",
}


@pytest.fixture(autouse=True)
def _frontend_is_here():
    if not FRONTEND.is_dir():
        pytest.skip("the frontend's source isn't here (compose's backend mounts backend/ only)")


def _string_const(path, name: str) -> str:
    match = re.search(rf"^export const {name} =\s*(['\"])(.*?)\1;", path.read_text(), re.M | re.S)
    assert match, f"{path.name} has no {name}"
    return match.group(2)


def _server_sentences() -> dict[str, str]:
    return {
        f"REVIEW_{name}": value
        for name, value in vars(review).items()
        if name.startswith(("GATE_", "DETAIL_")) and isinstance(value, str)
    }


def test_every_review_sentence_the_browser_shows_is_the_servers():
    server = _server_sentences()
    assert len(server) == 7
    browser = {**_copy_sentences("REVIEW_GATE_"), **_copy_sentences("REVIEW_DETAIL_")}
    assert browser == server
    # The too-long sentence is the Schedule I template, filled: its template is the same one the
    # browser fills, and each fill equals what the server says for the same forms (PF-J13d)
    template = _string_const(COPY_TS, "SCHEDULE_I_DETAIL_TOO_LONG")
    assert template == DETAIL_TOO_LONG
    label = _string_const(LIMITS_TS, "PREPARER_NAME_LABEL")
    for forms, words in SIX_FILLS.items():
        filled = template.replace("{label}", label).replace("{form}", words)
        too_wide = {("preparer_name", None, None): frozenset(forms)}
        (gap,) = review.review_answer_gaps(ANSWERED, too_wide)
        assert filled == str(gap), forms
        assert gap.forms == forms


def test_the_review_body_names_exactly_the_keys_step_12_asks():
    source = GAPS_TS.read_text()
    match = re.search(
        r"^export const REVIEW_ANSWER_KEYS = \[(.*?)\] as const;", source, re.M | re.S
    )
    assert match, "petitionGaps.ts has no REVIEW_ANSWER_KEYS"
    assert tuple(re.findall(r"'(\w+)'", match.group(1))) == tuple(
        k for k, s in PETITION_STEP_OF_KEY.items() if s == "review" and k != "exigent_text"
    )


def test_the_browser_never_names_exigent_text():
    # I6: the exigent choice is asked, its explanation is not
    for path in (
        GAPS_TS,
        PETITION_DIR / "ReviewQuestions.tsx",
        FRONTEND / "pages" / "IntakeWizard.tsx",
    ):
        if path.exists():
            assert "exigent_text" not in path.read_text(), path.name


def test_the_preparer_label_and_forms_are_the_servers():
    assert _string_const(LIMITS_TS, "PREPARER_NAME_LABEL") == (
        PetitionAnswers.TEXT_LABELS["preparer_name"]
    )
    assert _string_const(COPY_TS, "REVIEW_PREPARER_NAME_FORMS") == petition.FORMS_WORDS[THREE_FORMS]


def test_the_six_preparer_fills_are_the_owners():
    for forms, words in SIX_FILLS.items():
        assert petition.FORMS_WORDS[forms] == words
