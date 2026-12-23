"""
What Form 103B lines 17-19 print from the filing-fee page, and how they hold 103B back (4h, H4).

Business intent: lines 17-19 are the filer's sworn answers about who was paid, or will be paid,
for help with the case. Each box prints only what the filer gave: a line's Yes or No, and under
its Yes the boxes ticked, the "Someone else" name beside its own ticked box, and the amount to
the cent (a typed 0 prints 0.00). What stays stored under a No prints nothing. Until a line is
answered, and under its Yes until whom, the name and the amount are given, Form 103B is held back
in the form's order with the reason and the page that asks it, as lines 4, 7 and 9 are.
Every session here is synthetic: a completed intake on the waiver, lines 4, 5, 7 and 9 answered.
"""

import json

import pytest
from django.conf import settings
from rest_framework import status

from apps.forms.field_index import load_index
from apps.forms.models import GeneratedForm
from apps.forms.registry import PreconditionMissing, build_field_values, build_parts
from apps.forms.schema import load_schema
from apps.forms.services.derivations import DERIVATIONS
from apps.forms.services.fill_resolver import resolve
from apps.forms.services.pdf_filler import ValueTooLong
from apps.forms.tests.test_filing_fee_forms import WAIVER
from apps.intake import fee_gaps
from apps.intake.models import FilingFee, IntakeSession
from apps.intake.tests.builders import default_installments

STEP = "filing_fee"
FRONTEND = settings.BASE_DIR.parent / "frontend" / "src"
LINE_4_UNANSWERED = (
    "Answer whether you expect your family's income to go up or down by more than 10% in the "
    "next 6 months."
)

# Each line's answer → its yes/no box and the rule that prints it.
ANSWER_BOX = {
    "paid_anyone_answer": "check_17",
    "promised_to_pay_answer": "check_18",
    "someone_paid_answer": "check_19",
}
ANSWER_RULES = ("fee_waiver_paid_anyone", "fee_waiver_promised_to_pay", "fee_waiver_someone_paid")
# Each tick (its list, its key) → its box and that box's tag on page 3 of the index, read from
# the box's rectangle beside the tick's words (the crops, R-20).
TICKS = {
    ("paid_whom", "attorney"): ("An attorney", "T15"),
    ("paid_whom", "preparer"): (
        "A bankruptcy petition preparer paralegal or typing service",
        "T17",
    ),
    ("paid_whom", "someone_else"): ("Someone else", "T19"),
    ("promised_whom", "attorney"): ("An attorney_2", "T22"),
    ("promised_whom", "preparer"): (
        "A bankruptcy petition preparer paralegal or typing service_2",
        "T23",
    ),
    ("promised_whom", "someone_else"): ("Someone else_2", "T25"),
    ("someone_paid_whom", "attorney"): ("An attorney_3", "T29"),
    ("someone_paid_whom", "preparer"): ("A bankruptcy petition preparer", "T33"),
    ("someone_paid_whom", "someone_else"): ("Someone else_3", "T37"),
    ("someone_paid_by", "parent"): ("Parent", "T30"),
    ("someone_paid_by", "sibling"): ("Brother or sister", "T32"),
    ("someone_paid_by", "friend"): ("Friend", "T34"),
    ("someone_paid_by", "clergy"): ("Pastor or clergy", "T36"),
    ("someone_paid_by", "someone_else"): ("Someone else_4", "T39"),
}
# Each "Someone else" name → its box and the list whose Someone else it names.
NAMES = {
    "paid_other_name": ("undefined_32", "paid_whom"),
    "promised_other_name": ("undefined_34", "promised_whom"),
    "someone_paid_other_name": ("paralegal or typing service", "someone_paid_whom"),
    "someone_paid_by_other_name": ("undefined_36", "someone_paid_by"),
}
# Each "How much" → its box.
AMOUNTS = {
    "paid_amount": "undefined_31",
    "promised_amount": "undefined_33",
    "someone_paid_amount": "undefined_35",
}
DETAIL_BOXES = [
    *(box for box, _ in TICKS.values()),
    *(box for box, _ in NAMES.values()),
    *AMOUNTS.values(),
]
# Each list, name and amount → the line answer it sits under.
LINE_OF = {
    "paid_whom": "paid_anyone_answer",
    "promised_whom": "promised_to_pay_answer",
    "someone_paid_whom": "someone_paid_answer",
    "someone_paid_by": "someone_paid_answer",
}
AMOUNT_OF = {
    "paid_anyone_answer": "paid_amount",
    "promised_to_pay_answer": "promised_amount",
    "someone_paid_answer": "someone_paid_amount",
}
NAME_OF = {column: name for name, (_, column) in NAMES.items()}
# Each line answered Yes with every detail the form asks under it.
YES = {
    "paid_anyone_answer": {
        "paid_anyone_answer": "yes",
        "paid_whom": ["attorney"],
        "paid_amount": "150.00",
    },
    "promised_to_pay_answer": {
        "promised_to_pay_answer": "yes",
        "promised_whom": ["preparer"],
        "promised_amount": "100.00",
    },
    "someone_paid_answer": {
        "someone_paid_answer": "yes",
        "someone_paid_whom": ["attorney"],
        "someone_paid_by": ["parent"],
        "someone_paid_amount": "75.00",
    },
}
# Every tick, name and amount the page can store.
EVERY_DETAIL = {
    "paid_whom": list(FilingFee.SERVICE_CHOICES),
    "paid_other_name": "Demo Typing Service",
    "paid_amount": "150.00",
    "promised_whom": list(FilingFee.SERVICE_CHOICES),
    "promised_other_name": "Demo Helper",
    "promised_amount": "100.00",
    "someone_paid_whom": list(FilingFee.SERVICE_CHOICES),
    "someone_paid_other_name": "Demo Helper",
    "someone_paid_by": list(FilingFee.PAYER_CHOICES),
    "someone_paid_by_other_name": "Demo Friend",
    "someone_paid_amount": "75.00",
}
# Each refusal → answers leaving it as 103B's only gap. A Yes with nothing ticked is a stored []
# on some lines and an unanswered null on others: both tick nothing.
GAPS = {
    "WAIVER_GAP_L17": {"paid_anyone_answer": None},
    "WAIVER_GAP_L17_WHOM": {**YES["paid_anyone_answer"], "paid_whom": []},
    "WAIVER_GAP_L17_OTHER": {
        **YES["paid_anyone_answer"],
        "paid_whom": ["attorney", "someone_else"],
        "paid_other_name": "  ",
    },
    "WAIVER_GAP_L17_AMOUNT": {**YES["paid_anyone_answer"], "paid_amount": ""},
    "WAIVER_GAP_L18": {"promised_to_pay_answer": None},
    "WAIVER_GAP_L18_WHOM": {**YES["promised_to_pay_answer"], "promised_whom": None},
    "WAIVER_GAP_L18_OTHER": {
        **YES["promised_to_pay_answer"],
        "promised_whom": ["someone_else"],
        "promised_other_name": "",
    },
    "WAIVER_GAP_L18_AMOUNT": {**YES["promised_to_pay_answer"], "promised_amount": " "},
    "WAIVER_GAP_L19": {"someone_paid_answer": None},
    "WAIVER_GAP_L19_WHO_WAS_PAID": {**YES["someone_paid_answer"], "someone_paid_whom": []},
    "WAIVER_GAP_L19_WAS_PAID_OTHER": {
        **YES["someone_paid_answer"],
        "someone_paid_whom": ["someone_else"],
        "someone_paid_other_name": "",
    },
    "WAIVER_GAP_L19_WHO_PAID": {**YES["someone_paid_answer"], "someone_paid_by": None},
    "WAIVER_GAP_L19_PAID_BY_OTHER": {
        **YES["someone_paid_answer"],
        "someone_paid_by": ["friend", "someone_else"],
        "someone_paid_by_other_name": "\t",
    },
    "WAIVER_GAP_L19_AMOUNT": {**YES["someone_paid_answer"], "someone_paid_amount": ""},
}


@pytest.fixture
def session(generated_form_factory):
    """A completed intake ready for its forms."""
    return generated_form_factory().session


def _store(session, **answers):
    """
    The filing-fee answers as the page stores them: the waiver, lines 4, 5, 7 and 9 answered and
    lines 17-19 No (WAIVER), then the given columns, a tick list through set_json. Returns the
    session read afresh.
    """
    given = {**WAIVER, **answers}
    lists = {name: given.pop(name) for name in FilingFee.JSON_FIELDS if name in given}
    fee, _ = FilingFee.objects.update_or_create(
        session=session, defaults={"payment_choice": "waiver", **given}
    )
    for name, value in lists.items():
        fee.set_json(name, value)
    fee.save()
    return IntakeSession.objects.get(pk=session.pk)


def _put(client, session, body):
    """Save on the Filing fee step, then press Complete again: the save reopens a completed
    intake (DIG-623)."""
    resp = client.put(f"/api/intake/sessions/{session.id}/filing-fee/", body, format="json")
    assert resp.status_code == status.HTTP_200_OK, resp.data
    IntakeSession.objects.filter(pk=session.pk).update(status="completed")


def _refused(form_type, session) -> tuple[str, str | None, str | None]:
    """(sentence, step, page) of build_parts' refusal."""
    with pytest.raises(PreconditionMissing) as refused:
        build_parts(form_type, session)
    return str(refused.value), refused.value.step, refused.value.page


# ── What prints ───────────────────────────────────────────────────────


@pytest.mark.parametrize("yes_line", YES)
def test_each_line_prints_its_own_yes_or_no(session, yes_line):
    # Lines 17-19 ask three different things, so a Yes to one ticks Yes on that line only.
    values = build_field_values("form_103b", _store(session, **YES[yes_line]))

    assert {box: values.get(box) for box in ANSWER_BOX.values()} == {
        box: "/yes" if answer == yes_line else "/no" for answer, box in ANSWER_BOX.items()
    }


def test_an_unanswered_line_ticks_neither_box(session):
    # Read through the rules: 103B's requires refuses the session, and no No is guessed.
    session = _store(session, **dict.fromkeys(ANSWER_BOX))

    assert [DERIVATIONS[rule](session) for rule in ANSWER_RULES] == ["", "", ""]


@pytest.mark.parametrize("tick", TICKS, ids=lambda tick: "-".join(tick))
def test_each_tick_prints_in_its_own_box_by_rectangle(session, tick):
    # One tick alone, with its line's Yes, a name beside "Someone else" and an amount. Read
    # without 103B's requires, since a line 19 tick alone leaves line 19's other list open.
    column, key = tick
    answer = LINE_OF[column]
    answers = {answer: "yes", column: [key], AMOUNT_OF[answer]: "10.00"}
    if key == "someone_else":
        answers[NAME_OF[column]] = "Demo Helper"
    values = resolve(load_schema("form_103b"), _store(session, **answers))

    box, tag = TICKS[tick]
    boxes = [b for b, _ in TICKS.values()]
    assert {b: values.get(b, "") for b in boxes} == {b: "/On" if b == box else "" for b in boxes}
    (widget,) = load_index("form_b103b.pdf")[box]
    assert (widget.page, widget.tag) == (3, tag)


# Each "Someone else" name stored with words of its own, so a box reading another line's name
# prints the wrong words.
EVERY_NAME = {
    "paid_other_name": "Demo Typist",
    "promised_other_name": "Demo Helper",
    "someone_paid_other_name": "Demo Paralegal",
    "someone_paid_by_other_name": "Demo Friend",
}


@pytest.mark.parametrize("ticked", [True, False], ids=["ticked", "unticked"])
@pytest.mark.parametrize("name", NAMES)
def test_a_name_prints_only_beside_its_own_ticked_someone_else(session, name, ticked):
    # Every name stored and one line's Yes: ticked, that list's Someone else prints its own name
    # in its own box and no other; unticked (another box ticked), the name stays stored and every
    # name box is blank. Read without 103B's requires, as the ticks are.
    box, column = NAMES[name]
    tick = "someone_else" if ticked else ("parent" if column == "someone_paid_by" else "attorney")
    answers = {**EVERY_NAME, **YES[LINE_OF[column]], column: [tick]}
    values = resolve(load_schema("form_103b"), _store(session, **answers))

    boxes = [b for b, _ in NAMES.values()]
    assert {b: values.get(b, "") for b in boxes} == {
        b: EVERY_NAME[name] if ticked and b == box else "" for b in boxes
    }


def test_details_under_a_no_print_nothing(session):
    # The page keeps what was typed when an answer moves to No; none of it prints.
    values = build_field_values("form_103b", _store(session, **EVERY_DETAIL))

    assert {box: values.get(box, "") for box in DETAIL_BOXES} == dict.fromkeys(DETAIL_BOXES, "")
    assert [values.get(box) for box in ANSWER_BOX.values()] == ["/no"] * 3


def test_an_amount_typed_short_prints_to_the_cent(session):
    answers = {**YES["someone_paid_answer"], "someone_paid_amount": "12.5"}

    values = build_field_values("form_103b", _store(session, **answers))

    assert values["undefined_35"] == "12.50"


def _payment_line_cases() -> list:
    """The page's lines 17-19 case file, read by path. Only compose's backend mount, which has no
    frontend, skips it; anywhere else a missing file fails, never an empty list (Ruling 4h-3)."""
    if not FRONTEND.is_dir():
        pytest.skip("the frontend's source isn't here (compose's backend mounts backend/ only)")
    case_file = FRONTEND / "pages" / "filingFee" / "paymentLinesCases.json"
    assert case_file.is_file(), case_file
    return json.loads(case_file.read_text())["cases"]


def test_every_payment_lines_case_prints_on_103b(api_client_authed, generated_form_factory):
    # No journey answers Yes on lines 17-19 (H11), so the page's bodies meet the printed boxes
    # here (R-8's pattern): each case's body, PUT as the page sends it, prints what it says.
    cases = _payment_line_cases()
    assert cases
    for case in cases:
        assert set(case["prints"]) == {*ANSWER_BOX.values(), *DETAIL_BOXES}, case["name"]
        session = generated_form_factory().session
        _put(api_client_authed, session, {"payment_choice": "waiver", **WAIVER, **case["body"]})

        values = build_field_values("form_103b", IntakeSession.objects.get(pk=session.pk))

        assert {box: values.get(box, "") for box in case["prints"]} == case["prints"], case["name"]


# ── What holds 103B back ──────────────────────────────────────────────


def test_a_typed_zero_prints_0_00_and_a_blank_amount_holds_103b_back(session):
    # A typed $0 is an answer (H4); a blank box is not.
    zero = build_field_values(
        "form_103b", _store(session, **{**YES["paid_anyone_answer"], "paid_amount": "0"})
    )
    assert zero["undefined_31"] == "0.00"

    blank = _store(session, **{**YES["paid_anyone_answer"], "paid_amount": ""})
    assert _refused("form_103b", blank) == (fee_gaps.WAIVER_GAP_L17_AMOUNT, STEP, None)


@pytest.mark.parametrize("name", GAPS)
def test_each_gap_refuses_103b_in_its_own_words(session, name):
    session = _store(session, **GAPS[name])

    assert _refused("form_103b", session) == (getattr(fee_gaps, name), STEP, None)


def test_the_first_open_gap_refuses_103b_in_the_forms_order(session):
    # The filer fixes one gap at a time, so each refusal names the next one on the form (R2-7).
    walked = {"income_change_answer": None, **dict.fromkeys(ANSWER_BOX)}
    assert _refused("form_103b", _store(session, **walked))[0] == LINE_4_UNANSWERED

    steps = [
        ({"income_change_answer": "no"}, "WAIVER_GAP_L17"),
        ({"paid_anyone_answer": "yes"}, "WAIVER_GAP_L17_WHOM"),
        ({"paid_whom": ["someone_else"]}, "WAIVER_GAP_L17_OTHER"),
        ({"paid_other_name": "Demo Typing Service"}, "WAIVER_GAP_L17_AMOUNT"),
        ({"paid_amount": "150.00"}, "WAIVER_GAP_L18"),
        ({"promised_to_pay_answer": "yes"}, "WAIVER_GAP_L18_WHOM"),
        ({"promised_whom": ["someone_else"]}, "WAIVER_GAP_L18_OTHER"),
        ({"promised_other_name": "Demo Helper"}, "WAIVER_GAP_L18_AMOUNT"),
        ({"promised_amount": "100.00"}, "WAIVER_GAP_L19"),
        ({"someone_paid_answer": "yes"}, "WAIVER_GAP_L19_WHO_WAS_PAID"),
        ({"someone_paid_whom": ["someone_else"]}, "WAIVER_GAP_L19_WAS_PAID_OTHER"),
        ({"someone_paid_other_name": "Demo Helper"}, "WAIVER_GAP_L19_WHO_PAID"),
        ({"someone_paid_by": ["someone_else"]}, "WAIVER_GAP_L19_PAID_BY_OTHER"),
        ({"someone_paid_by_other_name": "Demo Friend"}, "WAIVER_GAP_L19_AMOUNT"),
    ]
    for answers, name in steps:
        walked.update(answers)
        assert _refused("form_103b", _store(session, **walked)) == (
            getattr(fee_gaps, name),
            STEP,
            None,
        ), name

    walked["someone_paid_amount"] = "75.00"
    build_parts("form_103b", _store(session, **walked))  # every gap answered: 103B prepares


def test_no_no_no_prepares_103b(session):
    parts = build_parts("form_103b", _store(session))["parts"]

    (form,) = [part for part in parts if part["kind"] == "form"]
    assert [form["values"].get(box) for box in ANSWER_BOX.values()] == ["/no"] * 3


def test_a_name_too_wide_for_its_box_is_refused_at_generate_with_the_fee_page(
    api_client_authed, generated_form_factory
):
    # R1-11: a name within the page's cap can still be too wide for its box in wide letters;
    # Generate refuses it in plain words and sends the filer back to the filing-fee page.
    client = api_client_authed
    session = generated_form_factory().session
    wide = "W" * FilingFee.TEXT_LIMITS["someone_paid_other_name"]
    _put(
        client,
        session,
        {
            "payment_choice": "waiver",
            **WAIVER,
            **YES["someone_paid_answer"],
            "someone_paid_whom": ["someone_else"],
            "someone_paid_other_name": wide,
        },
    )

    resp = client.post(
        "/api/forms/generate/", {"session_id": session.id, "form_type": "form_103b"}, format="json"
    )

    assert resp.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY, resp.data
    label = next(
        f.label
        for f in load_schema("form_103b").fields
        if f.pdf_field == NAMES["someone_paid_other_name"][0]
    )
    assert resp.data == {
        "form_type": "form_103b",
        "error": str(ValueTooLong("form_103b", label, {})),  # the box's own words, quoted
        "step": STEP,
    }


def test_lines_17_to_19_kept_from_the_waiver_hold_nothing_back_after_a_move_to_installments(
    api_client_authed, generated_form_factory
):
    # R1-9: a Yes with nothing ticked, kept from the waiver, can't hold back a packet without 103B.
    client = api_client_authed
    session = generated_form_factory().session
    _put(
        client,
        session,
        {"payment_choice": "waiver", **WAIVER, "paid_anyone_answer": "yes", "paid_whom": []},
    )
    _put(
        client, session, {"payment_choice": "installments", "installments": default_installments()}
    )

    resp = client.post("/api/forms/generate_all/", {"session_id": session.id}, format="json")

    assert resp.status_code == status.HTTP_200_OK
    assert resp.data["errors"] == []
    assert "form_103b" not in [f["form_type"] for f in resp.data["generated"]]
    assert not GeneratedForm.objects.filter(session=session, form_type="form_103b").exists()
