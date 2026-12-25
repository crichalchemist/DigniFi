"""What Form 101's questions still lack is listed in the filer's words (4b spec §7.1).

Business intent: an unanswered question blocks Complete (a gate), while an answer the form
would print blank is only a detail, and no question is ever answered for the filer.
"""

import itertools
import json

import pytest

from apps.eligibility.means_lines import military_question_open
from apps.forms.services import petition_fit
from apps.intake.models import FilingFee, PetitionAnswers
from apps.intake.petition import (
    CELL_LABELS,
    DETAIL_BUSINESS,
    DETAIL_CALLED_TO_DUTY,
    DETAIL_DEBT_NATURE_TEXT,
    DETAIL_DEBTS_ON_DUTY,
    DETAIL_DUTY_CATEGORY,
    DETAIL_DUTY_ENDED,
    DETAIL_DUTY_RELEASED,
    DETAIL_EIN,
    DETAIL_HAZARD,
    DETAIL_ITIN,
    DETAIL_ITIN_NINE,
    DETAIL_LANDLORD,
    DETAIL_MAILING,
    DETAIL_OTHER_NAMES,
    DETAIL_OTHER_SSN,
    DETAIL_PENDING_CASE,
    DETAIL_PENDING_DATE,
    DETAIL_PRIOR_CASE,
    DETAIL_PRIOR_DATE,
    DETAIL_TOO_LONG,
    DETAIL_TOO_LONG_101A,
    DETAIL_TOO_LONG_ROW,
    DETAIL_VENUE,
    DETAIL_VENUE_REASON,
    FORMS_OF_KEY,
    GATE_DEBT_NATURE,
    GATE_DISABLED_VETERAN,
    GATE_EVICTION,
    GATE_HAZARD,
    GATE_ITIN,
    GATE_MAILING,
    GATE_OTHER_NAMES,
    GATE_OTHER_SSN,
    GATE_PENDING_CASE,
    GATE_PRIOR_BANKRUPTCY,
    GATE_RENTS,
    GATE_RESERVIST,
    GATE_SOLE_PROPRIETOR,
    STEP_1_GATES,
    SUPP_DETAILS,
    debt_nature_gaps,
    petition_step_gaps,
)

# Amounts Owed's Form 101 line 16 and Form 122A-1Supp's two military questions, each answered
# (consumer, No, No), so a list that should hold nothing of step 6 holds nothing (4d).
DEBTS_ANSWERED = {"debt_nature": "consumer", "disabled_veteran": "no", "reservist": "no"}
NO = {
    **{key: "no" for key in (*STEP_1_GATES, "hazard_answer", "rents_residence")},
    **DEBTS_ANSWERED,
}


def _gaps(session, answers):
    PetitionAnswers.objects.update_or_create(
        session=session, defaults={"answers": json.dumps(answers)}
    )
    session.refresh_from_db()
    return [(g.step, g.kind, str(g)) for g in petition_step_gaps(session)]


# Each step-1 question with the sentence that asks it, written out so a sentence moved to
# another question (say the ITIN's to the other number's) is caught.
STEP_1_GATE_SENTENCES = [
    ("other_names_answer", GATE_OTHER_NAMES),
    ("itin_answer", GATE_ITIN),
    ("other_ssn_answer", GATE_OTHER_SSN),
    ("mailing_answer", GATE_MAILING),
    ("prior_bankruptcy_answer", GATE_PRIOR_BANKRUPTCY),
    ("pending_case_answer", GATE_PENDING_CASE),
    ("sole_proprietor_answer", GATE_SOLE_PROPRIETOR),
]


def test_a_session_with_no_record_lists_the_step_1_hazard_line_16_and_rent_gates_in_step_order(
    filer,
):
    _, session = filer
    gaps = petition_step_gaps(session)
    assert [(g.step, g.kind, str(g)) for g in gaps[:7]] == [
        ("debtor_info", "gate", sentence) for _, sentence in STEP_1_GATE_SENTENCES
    ]
    # Steps 5, 6 and 7: the hazard, line 16 (Amounts Owed), then the rent (4d, Ruling C).
    assert [(g.step, g.kind, str(g)) for g in gaps[7:]] == [
        ("debtor_info", "detail", DETAIL_VENUE),
        ("assets", "gate", GATE_HAZARD),
        ("debts", "gate", GATE_DEBT_NATURE),
        ("contracts", "gate", GATE_RENTS),
    ]
    assert len(gaps) == 7 + 1 + 1 + 1 + 1


def test_each_step_1_question_left_open_is_asked_in_its_own_words(filer):
    _, session = filer
    for key, sentence in STEP_1_GATE_SENTENCES:
        answers = {**NO, "venue_choice": "lived_here"}
        del answers[key]
        assert _gaps(session, answers) == [("debtor_info", "gate", sentence)], key


def test_the_other_reason_gap_asks_only_for_the_reason(filer):
    # FR-venue: it names no other answer to pick, since line 6's first answer is a sworn
    # statement about where the filer lived (UPL §II.4).
    _, session = filer
    assert _gaps(session, {**NO, "venue_choice": "other"}) == [
        ("debtor_info", "detail", "Explain your other reason for filing here.")
    ]


def test_every_no_lists_nothing(filer):
    _, session = filer
    assert _gaps(session, {**NO, "venue_choice": "lived_here"}) == []


def test_a_yes_with_nothing_under_it_is_a_detail_not_a_gate(filer):
    _, session = filer
    base = {**NO, "venue_choice": "lived_here"}
    cases = {
        "other_names_answer": DETAIL_OTHER_NAMES,
        "itin_answer": DETAIL_ITIN,
        "other_ssn_answer": DETAIL_OTHER_SSN,
        "mailing_answer": DETAIL_MAILING,
        "sole_proprietor_answer": DETAIL_BUSINESS,
        "hazard_answer": DETAIL_HAZARD,
    }
    for key, sentence in cases.items():
        gaps = _gaps(session, {**base, key: "yes"})
        assert [(kind, text) for _, kind, text in gaps] == [("detail", sentence)], key
    other = _gaps(session, {**base, "venue_choice": "other"})
    assert [text for _, _, text in other] == [DETAIL_VENUE_REASON]


def test_the_eviction_gate_asks_only_under_a_rent_yes(filer):
    _, session = filer
    base = {**NO, "venue_choice": "lived_here"}
    assert _gaps(session, base) == []
    assert _gaps(session, {**base, "rents_residence": "yes"}) == [
        ("contracts", "gate", GATE_EVICTION)
    ]


def test_a_prior_case_row_needs_its_district_and_date(filer):
    _, session = filer
    base = {**NO, "venue_choice": "lived_here", "prior_bankruptcy_answer": "yes"}
    rows = [{"district": "Demo", "filed_on": None}]
    assert [t for _, _, t in _gaps(session, {**base, "prior_cases": rows})] == [DETAIL_PRIOR_CASE]
    ok = [{"district": "Demo", "filed_on": "03/04/2019"}]
    assert _gaps(session, {**base, "prior_cases": ok}) == []
    pending = {**NO, "venue_choice": "lived_here", "pending_case_answer": "yes"}
    assert [t for _, _, t in _gaps(session, {**pending, "pending_cases": [{"debtor": ""}]})] == [
        DETAIL_PENDING_CASE
    ]


def test_a_yes_to_an_earlier_or_pending_case_with_no_row_is_a_detail(filer):
    _, session = filer
    prior = {**NO, "venue_choice": "lived_here", "prior_bankruptcy_answer": "yes"}
    pending = {**NO, "venue_choice": "lived_here", "pending_case_answer": "yes"}
    for rows in ({"prior_cases": []}, {"prior_cases": [{}]}, {}):
        assert [t for _, _, t in _gaps(session, {**prior, **rows})] == [DETAIL_PRIOR_CASE]
    for rows in ({"pending_cases": []}, {"pending_cases": [{}]}, {}):
        assert [t for _, _, t in _gaps(session, {**pending, **rows})] == [DETAIL_PENDING_CASE]


def test_a_malformed_date_is_a_detail(filer):
    _, session = filer
    base = {**NO, "venue_choice": "lived_here", "prior_bankruptcy_answer": "yes"}
    rows = [{"district": "Demo", "filed_on": "13/45/2020"}]
    assert [t for _, _, t in _gaps(session, {**base, "prior_cases": rows})] == [DETAIL_PRIOR_DATE]


def test_nothing_of_4i_is_listed(filer):
    # 4d's line 16 is asked now (NO answers it); 4i's credit counseling is another step's.
    _, session = filer
    answers = {**NO, "venue_choice": "lived_here"}
    assert "credit_counseling" not in answers
    assert _gaps(session, answers) == []


def test_every_detail_names_the_forms_that_print_it_blank(filer, monkeypatch):
    _, session = filer
    monkeypatch.setattr(PetitionAnswers, "TEXT_LIMITS", {"business_name": 3})
    monkeypatch.setattr(PetitionAnswers, "TEXT_LABELS", {"business_name": "Name of business"})
    every_yes = {key: "yes" for key in (*STEP_1_GATES, "hazard_answer", "rents_residence")}
    answers = {
        **every_yes,
        **DEBTS_ANSWERED,
        "venue_choice": "other",
        "ein": "12",
        "business_name": "Demo Business",
        "prior_cases": [{"district": "Demo", "filed_on": "13/45/2020"}, {"filed_on": None}],
        "pending_cases": [{"debtor": ""}],
    }
    PetitionAnswers.objects.create(session=session, answers=json.dumps(answers))
    session.refresh_from_db()
    gaps = petition_step_gaps(session)
    texts = [str(g) for g in gaps]
    for sentence in (DETAIL_VENUE_REASON, DETAIL_OTHER_NAMES, DETAIL_ITIN, DETAIL_OTHER_SSN):
        assert sentence in texts
    assert DETAIL_EIN in texts and DETAIL_MAILING in texts and DETAIL_HAZARD in texts
    by_text = {str(g): g for g in gaps}
    # Only Form 101 prints these; the ITIN, the other number and the earlier cases are pinned below.
    elsewhere = (DETAIL_ITIN, DETAIL_OTHER_SSN, DETAIL_PRIOR_CASE, DETAIL_PRIOR_DATE)
    for gap in gaps:
        if gap.kind == "gate":
            assert gap.forms == ()
        elif str(gap) not in elsewhere:
            assert gap.forms == ("form_101",), str(gap)
    assert by_text[DETAIL_ITIN].forms == ("form_101", "form_121")
    # Form 101 has no box for the other number, so only Form 121 prints it blank.
    assert by_text[DETAIL_OTHER_SSN].forms == ("form_121",)
    # 103B line 20 prints the earlier cases too (Task 10)
    assert by_text[DETAIL_PRIOR_CASE].forms == ("form_101", "form_103b")
    assert by_text[DETAIL_PRIOR_DATE].forms == ("form_101", "form_103b")
    assert [str(g) for g in gaps if g.kind == "gate"] == [GATE_EVICTION]


def test_a_too_long_text_names_its_box_in_plain_words(filer, monkeypatch):
    _, session = filer
    monkeypatch.setattr(PetitionAnswers, "TEXT_LIMITS", {"business_name": 10})
    monkeypatch.setattr(PetitionAnswers, "TEXT_LABELS", {"business_name": "Name of business"})
    answers = {
        **NO,
        "venue_choice": "lived_here",
        "sole_proprietor_answer": "yes",
        "business_name": "A" * 11,
    }
    gaps = _gaps(session, answers)
    expected = DETAIL_TOO_LONG.format(label="Name of business")
    assert gaps == [("debtor_info", "detail", expected)]
    assert "{" not in expected


def test_a_yes_to_other_names_is_answered_by_a_business_name_alone(filer):
    _, session = filer
    base = {**NO, "venue_choice": "lived_here", "other_names_answer": "yes"}
    named = {**base, "other_business_names": [{"name": "Demo Trading Co"}]}
    assert _gaps(session, named) == []
    assert [t for _, _, t in _gaps(session, base)] == [DETAIL_OTHER_NAMES]


def test_the_details_come_in_one_fixed_order(filer, monkeypatch):
    _, session = filer
    monkeypatch.setattr(PetitionAnswers, "TEXT_LIMITS", {"business_city": 3})
    monkeypatch.setattr(PetitionAnswers, "TEXT_LABELS", {"business_city": "City of business"})
    every_yes = {key: "yes" for key in (*STEP_1_GATES, "hazard_answer", "rents_residence")}
    answers = {
        **every_yes,
        **DEBTS_ANSWERED,
        "venue_choice": "other",
        "ein": "12",
        "business_city": "Springfield",
        "prior_cases": [{"district": "Demo", "filed_on": "13/45/2020"}, {"filed_on": None}],
        "pending_cases": [{"debtor": ""}],
    }
    PetitionAnswers.objects.create(session=session, answers=json.dumps(answers))
    session.refresh_from_db()
    assert [str(g) for g in petition_step_gaps(session)] == [
        DETAIL_VENUE_REASON,
        DETAIL_OTHER_NAMES,
        DETAIL_ITIN,
        DETAIL_OTHER_SSN,
        DETAIL_MAILING,
        DETAIL_BUSINESS,
        DETAIL_EIN,
        DETAIL_PRIOR_CASE,
        DETAIL_PRIOR_DATE,
        DETAIL_PENDING_CASE,
        DETAIL_TOO_LONG.format(label="City of business"),
        DETAIL_HAZARD,
        GATE_EVICTION,
    ]


def test_a_too_long_answer_to_another_steps_question_is_not_listed_here(filer, monkeypatch):
    _, session = filer
    # 4i's preparer; line 16c's text is this module's own since 4d (its own test is below).
    monkeypatch.setattr(PetitionAnswers, "TEXT_LIMITS", {"preparer_name": 3})
    answers = {**NO, "venue_choice": "lived_here", "preparer_name": "A" * 10}
    assert _gaps(session, answers) == []


LANDLORD = {
    "landlord_name": "Demo Property Holdings LLC",
    "landlord_street": "100 Demo St Apt 2",
    "landlord_city": "Springfield",
    "landlord_state": "IL",
    "landlord_zip": "62701",
}
PAIR = {**NO, "venue_choice": "lived_here", "rents_residence": "yes", "eviction_judgment": "yes"}


def test_a_renter_with_an_eviction_judgment_and_no_landlord_has_one_detail_for_form_101a(filer):
    _, session = filer
    answers = {**PAIR, "landlord_name": "Demo Property Holdings LLC", "landlord_street": "1 A St"}
    gaps = petition_step_gaps_of(session, answers)
    assert [(g.step, g.kind, str(g)) for g in gaps][-1] == ("contracts", "detail", DETAIL_LANDLORD)
    assert gaps[-1].forms == ("form_101a",)
    assert [str(g) for g in gaps].count(DETAIL_LANDLORD) == 1


def petition_step_gaps_of(session, answers):
    _gaps(session, answers)
    return petition_step_gaps(session)


def test_a_whole_landlord_block_clears_the_detail(filer):
    _, session = filer
    assert _gaps(session, {**PAIR, **LANDLORD}) == []


def test_a_stale_eviction_yes_under_a_rent_no_gets_no_landlord_gap_and_no_measure(
    filer, monkeypatch
):
    _, session = filer
    monkeypatch.setattr(PetitionAnswers, "TEXT_LIMITS", {"landlord_name": 3})
    measured = []

    def spy(session, keys):
        measured.append(list(keys))
        return {}

    monkeypatch.setattr(petition_fit, "too_long", spy)
    stale = {**PAIR, "rents_residence": "no", "landlord_name": "N" * 10}
    assert _gaps(session, stale) == []
    assert all("landlord_name" not in keys for keys in measured)
    assert measured


def test_a_landlord_name_over_its_cap_is_listed_for_form_101a_under_the_pair(filer):
    _, session = filer
    cap = PetitionAnswers.TEXT_LIMITS["landlord_name"]
    answers = {**PAIR, **LANDLORD, "landlord_name": "N" * (cap + 1)}
    gaps = petition_step_gaps_of(session, answers)
    assert [(g.step, g.kind, str(g)) for g in gaps] == [
        (
            "contracts",
            "detail",
            DETAIL_TOO_LONG_101A.format(label=PetitionAnswers.TEXT_LABELS["landlord_name"]),
        )
    ]
    assert PetitionAnswers.TEXT_LABELS["landlord_name"] == "the landlord's name"
    assert gaps[0].forms == ("form_101a",)


def test_the_landlord_detail_is_form_101as_refusal_word_for_word():
    # Written out, not compared with the registry's own name (PF-4b2-6).
    assert (
        DETAIL_LANDLORD
        == "Form 101A asks for your landlord's name and address, on Contracts & Leases."
    )
    assert DETAIL_TOO_LONG_101A == "Your answer for {label} is too long for its box on Form 101A."


def test_the_owner_approved_gate_and_pending_date_sentences_are_exact():
    assert GATE_HAZARD == (
        "Say whether any property you own poses a hazard or needs attention right away."
    )
    assert GATE_OTHER_SSN == (
        "Say whether you have used any other Social Security number. Answer Yes or No."
    )
    assert DETAIL_PENDING_DATE == (
        "A date is written as MM/DD/YYYY. Check the date of the pending case."
    )


def test_a_malformed_pending_date_is_a_detail_under_yes_and_nothing_under_no(filer):
    _, session = filer
    base = {**NO, "venue_choice": "lived_here"}
    rows = [{"debtor": "Demo Partner", "filed_on": "2025-01-15"}]
    yes = {**base, "pending_case_answer": "yes", "pending_cases": rows}
    assert [t for _, _, t in _gaps(session, yes)] == [DETAIL_PENDING_DATE]
    assert _gaps(session, {**base, "pending_cases": rows}) == []
    blank = [{"debtor": "Demo Partner", "filed_on": ""}]
    assert _gaps(session, {**yes, "pending_cases": blank}) == []


def test_a_too_long_text_under_a_no_is_not_listed(filer, monkeypatch):
    # A box hidden under a No prints nothing, so a line about its length would be false.
    _, session = filer
    monkeypatch.setattr(PetitionAnswers, "TEXT_LIMITS", {"business_name": 3, "hazard_what": 3})
    monkeypatch.setattr(PetitionAnswers, "TEXT_LABELS", {})
    long = {"business_name": "Demo Business", "hazard_what": "Leaking tank"}
    base = {"venue_choice": "lived_here", **long}
    gated = ("sole_proprietor_answer", "hazard_answer")
    unanswered = {k: v for k, v in NO.items() if k not in gated}
    for state in (NO, unanswered):
        gaps = [t for _, k, t in _gaps(session, {**base, **state}) if "too long" in t]
        assert gaps == []
    yes = {**NO, "sole_proprietor_answer": "yes", "hazard_answer": "yes"}
    texts = [t for _, _, t in _gaps(session, {**base, **yes})]
    assert DETAIL_TOO_LONG.format(label="business name") in texts
    assert DETAIL_TOO_LONG.format(label="hazard what") in texts


@pytest.mark.parametrize(
    "itin,sentence",
    [
        # Nine digits not starting with 9 get the reason they aren't an ITIN (owner ruling Q7).
        ("666701234", DETAIL_ITIN_NINE),
        ("666-70-1234", DETAIL_ITIN_NINE),
        ("912345678", None),
        ("9-12-34-5678", None),
        ("91234567", DETAIL_ITIN),
        ("6667012345", DETAIL_ITIN),
        ("", DETAIL_ITIN),
    ],
)
def test_an_itin_is_nine_digits_starting_with_9(filer, itin, sentence):
    _, session = filer
    answers = {**NO, "venue_choice": "lived_here", "itin_answer": "yes", "itin": itin}
    texts = [t for _, _, t in _gaps(session, answers)]
    itin_details = [t for t in texts if t in (DETAIL_ITIN, DETAIL_ITIN_NINE)]
    assert itin_details == ([sentence] if sentence else [])


def _too_long(label):
    return DETAIL_TOO_LONG.format(label=label)


def _row_too_long(label, noun, n, forms="Form 101"):
    return DETAIL_TOO_LONG_ROW.format(label=label, noun=noun, n=n, forms=forms)


def test_capitals_under_a_cap_that_dont_fit_the_box_are_named_too_long(filer):
    # PF2-1: the cap counts digit-wide letters, so wide capitals under it can still be refused
    # at Generate; Review names them first, in the same sentence as an answer over its cap.
    _, session = filer
    cap = PetitionAnswers.TEXT_LIMITS["business_name"]
    base = {**NO, "venue_choice": "lived_here", "sole_proprietor_answer": "yes"}
    label = _too_long(PetitionAnswers.TEXT_LABELS["business_name"])
    assert _gaps(session, {**base, "business_name": "W" * cap}) == [
        ("debtor_info", "detail", label)
    ]
    assert _gaps(session, {**base, "business_name": "Demo Cleaning Services"}) == []


def test_an_answer_over_its_cap_and_too_wide_is_listed_once(filer):
    _, session = filer
    cap = PetitionAnswers.TEXT_LIMITS["business_name"]
    answers = {
        **NO,
        "venue_choice": "lived_here",
        "sole_proprietor_answer": "yes",
        "business_name": "W" * (cap + 1),
    }
    label = _too_long(PetitionAnswers.TEXT_LABELS["business_name"])
    assert _gaps(session, answers) == [("debtor_info", "detail", label)]


def test_a_too_wide_answer_under_a_no_is_not_listed(filer):
    # The measured line is gated by the same predicate as the character one (PF2-3).
    _, session = filer
    cap = PetitionAnswers.TEXT_LIMITS["hazard_what"]
    answers = {**NO, "venue_choice": "lived_here", "hazard_what": "W" * cap}
    assert _gaps(session, answers) == []


def test_too_wide_texts_and_cells_come_after_the_step_1_details_in_one_order(filer):
    # The step's texts in their order, then its row cells by line (2, 9, 10), then step 5's.
    _, session = filer
    answers = {
        **NO,
        "venue_choice": "lived_here",
        "mailing_answer": "yes",
        "mailing_city": "W" * PetitionAnswers.TEXT_LIMITS["mailing_city"],
        "prior_bankruptcy_answer": "yes",
        "prior_cases": [{"district": "W" * 40, "filed_on": "01/02/2020"}],
        "other_names_answer": "yes",
        "other_names": [{"first": "W" * 60}],
        "hazard_answer": "yes",
        "hazard_what": "W" * PetitionAnswers.TEXT_LIMITS["hazard_what"],
    }
    assert _gaps(session, answers) == [
        ("debtor_info", "detail", _too_long(PetitionAnswers.TEXT_LABELS["mailing_city"])),
        ("debtor_info", "detail", _row_too_long(CELL_LABELS["other_names"]["first"], "name", 1)),
        ("debtor_info", "detail", _row_too_long(CELL_LABELS["prior_cases"]["district"], "case", 1)),
        ("assets", "detail", _too_long(PetitionAnswers.TEXT_LABELS["hazard_what"])),
    ]


def test_a_too_wide_row_cell_names_the_forms_of_its_list(filer):
    _, session = filer
    answers = {
        **NO,
        "venue_choice": "lived_here",
        "pending_case_answer": "yes",
        "pending_cases": [{"debtor": "W" * 60}],
    }
    PetitionAnswers.objects.create(session=session, answers=json.dumps(answers))
    session.refresh_from_db()
    (gap,) = petition_step_gaps(session)
    assert (str(gap), gap.forms) == (
        _row_too_long(CELL_LABELS["pending_cases"]["debtor"], "case", 1),
        ("form_101",),
    )


def test_an_earlier_cases_details_name_form_101_and_form_103b(filer):
    # Form 103B line 20 prints the same rows as Form 101 line 9 (PF2-T10-3), so a row with no
    # district or a date the forms can't read is blank on both cards.
    _, session = filer
    answers = {
        **NO,
        "venue_choice": "lived_here",
        "prior_bankruptcy_answer": "yes",
        "prior_cases": [{"district": "", "filed_on": "2019-01-15"}],
    }
    PetitionAnswers.objects.create(session=session, answers=json.dumps(answers))
    session.refresh_from_db()
    by_text = {str(g): g.forms for g in petition_step_gaps(session)}
    assert by_text == {
        DETAIL_PRIOR_CASE: ("form_101", "form_103b"),
        DETAIL_PRIOR_DATE: ("form_101", "form_103b"),
    }
    assert FORMS_OF_KEY["prior_cases"] == ("form_101", "form_103b")


# 17 W's fit Form 101 line 9's case number box at 6 pt and not Form 103B line 20's, which is
# 94.9 pt wide to Form 101's 105.1; 18 fit neither (measured by check() itself).
_FITS_101_NOT_103B = "W" * 17
_FITS_NEITHER = "W" * 18


def _prior_case_number(session, case_number, payment_choice, position=1):
    case = {"district": "Demo", "filed_on": "01/15/2019", "case_number": case_number}
    answers = {
        **NO,
        "venue_choice": "lived_here",
        "prior_bankruptcy_answer": "yes",
        "prior_cases": [{"district": "Demo", "filed_on": "01/15/2019"}] * (position - 1) + [case],
    }
    PetitionAnswers.objects.create(session=session, answers=json.dumps(answers))
    if payment_choice is not None:
        FilingFee.objects.create(session=session, payment_choice=payment_choice)
    session.refresh_from_db()
    return [(g.step, g.kind, g.forms, str(g)) for g in petition_step_gaps(session)]


def test_a_waiver_filers_case_number_is_measured_in_form_103b_s_narrower_box(filer):
    # PF2-T10-6: line 20 prints for a waiver filer, so a case number Form 101 takes but 103B
    # refuses at Generate is named on Review, on 103B's card alone, and the sentence names the
    # form whose box refuses it (owner ruling Q10), never Form 101, which prints it.
    _, session = filer
    assert _prior_case_number(session, _FITS_101_NOT_103B, "waiver") == [
        (
            "debtor_info",
            "detail",
            ("form_103b",),
            "Your answer for line 9's case number, in case 1, is too long to fit on Form 103B.",
        )
    ]


def test_a_case_number_too_wide_for_both_forms_names_both(filer):
    _, session = filer
    assert _prior_case_number(session, _FITS_NEITHER, "waiver") == [
        (
            "debtor_info",
            "detail",
            ("form_101", "form_103b"),
            "Your answer for line 9's case number, in case 1, is too long to fit on "
            "Forms 101 and 103B.",
        )
    ]


def test_a_case_number_too_wide_for_form_101_names_form_101_alone_without_a_waiver(filer):
    # No waiver, no 103B in the packet: the sentence names Form 101 and nothing else.
    _, session = filer
    assert _prior_case_number(session, _FITS_NEITHER, "pay_in_full") == [
        (
            "debtor_info",
            "detail",
            ("form_101",),
            "Your answer for line 9's case number, in case 1, is too long to fit on Form 101.",
        )
    ]


def test_a_waiver_filers_fourth_case_is_measured_on_form_103b_s_sheet_too(filer):
    # Rows past line 20's three print on 103B's attached sheet (20.4 on), as rows past line 9's
    # print on Form 101's (9.4 on). The two sheets have the same columns, so a cell one refuses
    # the other refuses too, and the detail names both; were 103B's sheet not measured, a filer
    # told only of Form 101 would meet 103B's refusal at Generate.
    _, session = filer
    assert _prior_case_number(session, "W" * 40, "waiver", position=4) == [
        (
            "debtor_info",
            "detail",
            ("form_101", "form_103b"),
            "Your answer for line 9's case number, in case 4, is too long to fit on "
            "Forms 101 and 103B.",
        )
    ]


@pytest.mark.parametrize("payment_choice", [None, "pay_in_full", "installments"])
def test_form_103b_s_box_is_not_measured_for_a_filer_whose_packet_lacks_it(filer, payment_choice):
    # Only a waiver puts 103B in the packet: no one else is told an answer is too long for it.
    _, session = filer
    assert _prior_case_number(session, _FITS_101_NOT_103B, payment_choice) == []


# ── Amounts Owed: Form 101 line 16 and Form 122A-1Supp's military questions (4d) ──

# Line 3's whole chain to its categories: consumer debts, line 2 settled No, Reservist Yes and
# called to duty Yes (R-D2, Ruling J).
CALLED = {**DEBTS_ANSWERED, "reservist": "yes", "called_to_duty": "yes"}


def _debts(session, **changes):
    """Step 6's gaps for NO's answers with `changes`, a None removing a key, as (kind, text)."""
    answers = {**NO, "venue_choice": "lived_here", **changes}
    answers = {key: value for key, value in answers.items() if value is not None}
    return [(kind, text) for step, kind, text in _gaps(session, answers) if step == "debts"]


def test_an_unanswered_line_16_is_the_only_debts_gate(filer):
    # With line 16 open no military question is asked yet: the Supp asks them under consumer.
    _, session = filer
    answers = {**NO, "venue_choice": "lived_here"}
    for key in DEBTS_ANSWERED:
        del answers[key]
    assert _gaps(session, answers) == [("debts", "gate", GATE_DEBT_NATURE)]


def test_the_military_gates_ask_only_under_consumer(filer):
    _, session = filer
    open_ = {"disabled_veteran": None, "reservist": None}
    assert _debts(session, **open_) == [
        ("gate", GATE_DISABLED_VETERAN),
        ("gate", GATE_RESERVIST),
    ]
    assert _debts(session, debt_nature="business", **open_) == []
    assert _debts(session, debt_nature="neither", debt_nature_text="Demo fines", **open_) == []


def test_line_2_yes_yes_asks_no_line_3_gate(filer):
    # R-D2: Yes to both of line 2's questions ends the Supp at line 2, so line 3 is never asked.
    _, session = filer
    assert _debts(session, disabled_veteran="yes", debts_on_duty="yes", reservist=None) == []


def test_line_2_yes_with_its_follow_up_open_still_asks_line_3(filer):
    # The boundary (OD): while line 2's follow-up is open the form may still reach line 3.
    _, session = filer
    assert _debts(session, disabled_veteran="yes", reservist=None) == [
        ("gate", GATE_RESERVIST),
        ("detail", DETAIL_DEBTS_ON_DUTY),
    ]


# Every gate and detail of the block, in the one order Complete lists them (gates first).
DEBTS_ORDER = [
    GATE_DEBT_NATURE,
    GATE_DISABLED_VETERAN,
    GATE_RESERVIST,
    DETAIL_DEBT_NATURE_TEXT,
    DETAIL_DEBTS_ON_DUTY,
    DETAIL_CALLED_TO_DUTY,
    DETAIL_DUTY_CATEGORY,
    DETAIL_DUTY_RELEASED,
    DETAIL_DUTY_ENDED,
]
# Each key's states: unanswered (None), then every answer, and for a text or a date a blank, a
# malformed and a good one.
DEBTS_STATES = {
    "debt_nature": (None, "consumer", "business", "neither"),
    "debt_nature_text": (None, "  ", "Demo fines"),
    "disabled_veteran": (None, "yes", "no"),
    "debts_on_duty": (None, "yes", "no"),
    "reservist": (None, "yes", "no"),
    "called_to_duty": (None, "yes", "no"),
    "duty_category": (None, "1", "2", "3", "4", "none"),
    "duty_released_on": (None, "2021-03-04", "03/04/2021"),
    "duty_ended_on": (None, "13/45/2021", "03/04/2021"),
}
MILITARY_OPEN = {
    GATE_DISABLED_VETERAN,
    GATE_RESERVIST,
    DETAIL_DEBTS_ON_DUTY,
    DETAIL_CALLED_TO_DUTY,
    DETAIL_DUTY_CATEGORY,
}


def _every_debts_state():
    for values in itertools.product(*DEBTS_STATES.values()):
        yield {k: v for k, v in zip(DEBTS_STATES, values, strict=True) if v is not None}


def test_the_debts_gaps_come_in_one_fixed_order():
    # No one set of answers raises all nine (line 16 open asks nothing else, and the categories
    # exclude each other), so every reachable set is walked: each list keeps the one order, and
    # together they raise every gate and detail. An open military question (D3, 4d-R3) is
    # exactly a military gate or an open follow-up, so "open" has one definition.
    seen = set()
    for answers in _every_debts_state():
        texts = [str(g) for g in debt_nature_gaps(answers)]
        assert texts == [s for s in DEBTS_ORDER if s in texts], answers
        assert len(texts) == len(set(texts)), answers
        assert military_question_open(answers) == bool(MILITARY_OPEN & set(texts)), answers
        seen.update(texts)
    assert seen == set(DEBTS_ORDER)


def test_the_debts_block_sits_between_the_hazard_and_the_rent_in_its_own_order(filer):
    _, session = filer
    answers = {
        **NO,
        **CALLED,
        "venue_choice": "lived_here",
        "duty_category": "2",
        "duty_released_on": "2021-03-04",
    }
    for key in ("hazard_answer", "rents_residence", "disabled_veteran"):
        del answers[key]
    assert _gaps(session, answers) == [
        ("assets", "gate", GATE_HAZARD),
        ("debts", "gate", GATE_DISABLED_VETERAN),
        ("debts", "detail", DETAIL_DUTY_RELEASED),
        ("contracts", "gate", GATE_RENTS),
    ]


def test_an_open_military_question_is_never_one_line_2_yes_yes_or_business_skips():
    # T1-H1: the two guards route_outcome can't show. Line 2 Yes/Yes leaves line 3 unreached, so
    # an unanswered Reservist question is not open; business debts reach no military question.
    assert not military_question_open(
        {"debt_nature": "consumer", "disabled_veteran": "yes", "debts_on_duty": "yes"}
    )
    assert not military_question_open({"debt_nature": "business"})


def test_each_military_follow_up_is_a_detail_naming_the_supp():
    # Each prints only on Form 122A-1Supp, so each is a detail Complete lets through (4d-R10).
    cases = {
        DETAIL_DEBTS_ON_DUTY: {**DEBTS_ANSWERED, "disabled_veteran": "yes"},
        DETAIL_CALLED_TO_DUTY: {**DEBTS_ANSWERED, "reservist": "yes"},
        DETAIL_DUTY_CATEGORY: CALLED,
        DETAIL_DUTY_RELEASED: {**CALLED, "duty_category": "2"},
        DETAIL_DUTY_ENDED: {**CALLED, "duty_category": "4"},
    }
    for sentence, answers in cases.items():
        (gap,) = debt_nature_gaps(answers)
        assert (str(gap), gap.step, gap.kind, gap.forms) == (
            sentence,
            "debts",
            "detail",
            ("form_122a1_supp",),
        )
    assert set(cases) == SUPP_DETAILS


def test_a_neither_with_no_words_is_a_form_101_detail(filer):
    _, session = filer
    for text in (None, "", "   "):
        assert _debts(session, debt_nature="neither", debt_nature_text=text) == [
            ("detail", DETAIL_DEBT_NATURE_TEXT)
        ]
    (gap,) = debt_nature_gaps({"debt_nature": "neither"})
    assert gap.forms == ("form_101",)
    assert _debts(session, debt_nature="neither", debt_nature_text="Demo fines") == []


@pytest.mark.parametrize("typed,shown", [("01/02/٢٠٢٦", True), ("01/02/2026", False)])
def test_a_case_or_service_date_in_another_scripts_digits_is_a_detail(filer, typed, shown):
    # DIG-561 (R2-6): a date the forms now print blank is named, never a 422 or a 500.
    _, session = filer
    base = {**NO, "venue_choice": "lived_here"}
    prior = {
        **base,
        "prior_bankruptcy_answer": "yes",
        "prior_cases": [{"district": "Demo", "filed_on": typed}],
    }
    pending = {
        **base,
        "pending_case_answer": "yes",
        "pending_cases": [{"debtor": "Demo Partner", "filed_on": typed}],
    }
    assert [(k, t) for _, k, t in _gaps(session, prior)] == (
        [("detail", DETAIL_PRIOR_DATE)] if shown else []
    )
    assert [(k, t) for _, k, t in _gaps(session, pending)] == (
        [("detail", DETAIL_PENDING_DATE)] if shown else []
    )
    assert _debts(session, **CALLED, duty_category="2", duty_released_on=typed) == (
        [("detail", DETAIL_DUTY_RELEASED)] if shown else []
    )
    assert _debts(session, **CALLED, duty_category="4", duty_ended_on=typed) == (
        [("detail", DETAIL_DUTY_ENDED)] if shown else []
    )


def test_a_date_that_isnt_mm_dd_yyyy_is_a_detail_under_its_category_only(filer):
    _, session = filer
    bad, good = "2021-03-04", "03/04/2021"
    assert _debts(session, **CALLED, duty_category="2", duty_released_on=bad) == [
        ("detail", DETAIL_DUTY_RELEASED)
    ]
    assert _debts(session, **CALLED, duty_category="2", duty_released_on=good) == []
    assert _debts(session, **CALLED, duty_category="4", duty_ended_on=bad) == [
        ("detail", DETAIL_DUTY_ENDED)
    ]
    assert _debts(session, **CALLED, duty_category="4", duty_ended_on=good) == []
    # The other category's date is not asked, and categories 1 and 3 ask none.
    released_only = {**CALLED, "duty_category": "2", "duty_released_on": good}
    assert _debts(session, **released_only, duty_ended_on=bad) == []
    ended_only = {**CALLED, "duty_category": "4", "duty_ended_on": good}
    assert _debts(session, **ended_only, duty_released_on=bad) == []
    for category in ("1", "3"):
        assert _debts(session, **CALLED, duty_category=category, duty_released_on=bad) == []
    # Ruling J: a stale category the step hides asks no date.
    for hidden in (
        {"called_to_duty": "no"},
        {"reservist": "no"},
        {"disabled_veteran": "yes", "debts_on_duty": "yes"},
    ):
        for category in ("2", "4"):
            stale = {**CALLED, **hidden, "duty_category": category}
            assert _debts(session, **stale) == [], (hidden, category)


def test_military_answers_kept_under_business_raise_no_gap(filer):
    _, session = filer
    stale = {
        "disabled_veteran": "yes",
        "reservist": "yes",
        "called_to_duty": "yes",
        "duty_category": "2",
        "duty_released_on": "2021-03-04",
    }
    assert _debts(session, debt_nature="business", **stale) == []
    assert _debts(session, debt_nature="neither", debt_nature_text="Demo fines", **stale) == []


def test_none_applies_answers_the_category_question(filer):
    # D9: "None of these categories applies to me" is an answer, and it claims no category, so
    # neither date is asked.
    _, session = filer
    assert (
        _debts(
            session,
            **CALLED,
            duty_category="none",
            duty_released_on="2021-03-04",
            duty_ended_on="13/45/2021",
        )
        == []
    )


def test_a_too_long_16c_text_is_a_too_long_detail(filer):
    _, session = filer
    assert PetitionAnswers.TEXT_LIMITS["debt_nature_text"] == 82
    label = PetitionAnswers.TEXT_LABELS["debt_nature_text"]
    neither = {**NO, "venue_choice": "lived_here", "debt_nature": "neither"}
    gaps = petition_step_gaps_of(session, {**neither, "debt_nature_text": "a" * 83})
    assert [(g.step, g.kind, str(g), g.forms) for g in gaps] == [
        ("debts", "detail", DETAIL_TOO_LONG.format(label=label), ("form_101",))
    ]
    # The box is hidden under consumer, so its length is no gap.
    assert _debts(session, debt_nature_text="a" * 83) == []


def test_a_pending_case_missing_who_filed_it_is_listed_before_a_bad_date(filer):
    # The filer is asked who filed before being asked to fix a date.
    _, session = filer
    rows = [{"debtor": "Demo Partner", "filed_on": "13/45/2020"}, {"debtor": ""}]
    answers = {**NO, "venue_choice": "lived_here", "pending_case_answer": "yes"}
    gaps = petition_step_gaps_of(session, {**answers, "pending_cases": rows})
    assert [(g.step, g.kind, str(g), g.forms) for g in gaps] == [
        ("debtor_info", "detail", DETAIL_PENDING_CASE, ("form_101",)),
        ("debtor_info", "detail", DETAIL_PENDING_DATE, ("form_101",)),
    ]
