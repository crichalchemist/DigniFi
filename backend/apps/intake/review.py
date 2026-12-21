"""What Review still lacks from the filer (forms step 4i-i).

Review asks Form 101 line 15 (credit counseling), page 8's two awareness questions and the
paid preparer with a name, and the filer's acknowledgment of the statement beside them (step
5-0b). These save into `PetitionAnswers`. The three yes/no questions and the acknowledgment are
gates (Complete refuses while one is open) and every other gap is a detail. The browser's copy
is `openReviewGaps` in `frontend/src/components/wizard/steps/petition/petitionGaps.ts`;
`reviewGapCases.json` holds both to the same lists and `test_review_frontend_copy.py` pins the
sentences.

An `exigent` answer, its `exigent_text` and a No to either awareness question are never gaps.
"""

from collections.abc import Mapping
from types import MappingProxyType

from apps.intake import petition, schedule_i
from apps.intake.models import PetitionAnswers

STEP = "review"
PREPARER_FORMS = petition.FORMS_OF_KEY["preparer_name"]

# DRAFT: counsel C-40
GATE_AWARE_CONSEQUENCES = (
    "Say whether you are aware of what Form 101 says about the consequences of filing."
)
# DRAFT: counsel C-40
GATE_AWARE_FRAUD = "Say whether you are aware of what Form 101 says about bankruptcy fraud."
# DRAFT: counsel C-43 (DIG-590)
GATE_PAID_PREPARER = (
    "Say whether you paid or agreed to pay someone who is not an attorney to help you fill out "
    "your forms."
)
# DRAFT: counsel C-49
GATE_UPL_ACKNOWLEDGED = "Read the statement on the Review & Results step and check its box."
# DRAFT: counsel C-40
DETAIL_COUNSELING = (
    "Answer Form 101 line 15, about credit counseling. Until you do, it prints blank."
)
# DRAFT: counsel C-40
DETAIL_COUNSELING_NOT_YET = (
    "Form 101 line 15 prints blank while your answer is not one of the form's four choices."
)
# DRAFT: counsel C-40
DETAIL_NOT_REQUIRED = "Choose which of Form 101 line 15's reasons applies."
# DRAFT: counsel C-43 (DIG-590)
DETAIL_PREPARER_NAME = "Type the name of the person you paid or agreed to pay."


def review_answer_gaps(answers: Mapping, too_wide: Mapping = MappingProxyType({})) -> list:
    """Review's gaps from its answers, in order: the four gates (the awareness questions, the
    paid preparer, then the acknowledgment), line 15's detail, then the preparer's name. Pure:
    `too_wide` is what `petition_fit.too_long` found for `preparer_name`, passed in; it reads
    only the class constants. A name is measured only under Yes, and only when not blank once
    trimmed."""
    from apps.intake.completion import Gap

    gaps = []
    for key, sentence in (
        ("aware_consequences", GATE_AWARE_CONSEQUENCES),
        ("aware_fraud", GATE_AWARE_FRAUD),
        ("paid_preparer", GATE_PAID_PREPARER),
        ("upl_acknowledged", GATE_UPL_ACKNOWLEDGED),
    ):
        if answers.get(key) is None:
            gaps.append(Gap(sentence, STEP, Gap.GATE))

    counseling = answers.get("credit_counseling")
    if counseling is None:
        detail, key = DETAIL_COUNSELING, "credit_counseling"
    elif counseling == "not_yet":
        detail, key = DETAIL_COUNSELING_NOT_YET, "credit_counseling"
    elif counseling == "not_required" and petition._blank(answers.get("not_required_reason")):
        detail, key = DETAIL_NOT_REQUIRED, "not_required_reason"
    else:
        detail = key = None
    if detail:
        gaps.append(Gap(detail, STEP, Gap.DETAIL, forms=petition.FORMS_OF_KEY[key]))

    if petition.text_shows(answers, "preparer_name"):
        name = answers.get("preparer_name")
        if petition._blank(name):
            gaps.append(
                Gap(
                    DETAIL_PREPARER_NAME,
                    STEP,
                    Gap.DETAIL,
                    forms=petition.FORMS_OF_KEY["preparer_name"],
                )
            )
        else:
            # The stored length, untrimmed (R-46)
            over = len(name) > PetitionAnswers.TEXT_LIMITS["preparer_name"]
            refusing = set(too_wide.get(("preparer_name", None, None), ()))
            if over:
                refusing |= set(PREPARER_FORMS)
            forms = tuple(f for f in PREPARER_FORMS if f in refusing)
            if forms:
                sentence = schedule_i.DETAIL_TOO_LONG.format(
                    label=PetitionAnswers.TEXT_LABELS["preparer_name"],
                    form=petition.FORMS_WORDS[forms],
                )
                gaps.append(Gap(sentence, STEP, Gap.DETAIL, forms=forms))
    return gaps


def review_step_gaps(session) -> list:
    """Review's gaps for a session: its `PetitionAnswers` (`{}` with no record), the preparer's
    name measured where it prints only while it shows (R-14), then `review_answer_gaps`."""
    from apps.forms.services import petition_fit

    record = getattr(session, "petition_answers", None)
    answers = record.get_answers() if record else {}
    too_wide = {}
    if petition.text_shows(answers, "preparer_name"):
        too_wide = petition_fit.too_long(session, ["preparer_name"])
    return review_answer_gaps(answers, too_wide)
