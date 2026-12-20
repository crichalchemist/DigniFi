"""
What Form 103A prints from the stored payment schedule (forms step 4h, R-13, R2-8).

Business intent: Form 103A is the filer's sworn proposal to pay the filing fee in installments.
Each box prints only what the filer gave and the form can print: an amount to the cent, a date
as MM/DD/YYYY in ASCII digits, payment 1's box only for the choice the filer made, and a total
of the amounts that print. A stored value the form can't print leaves its own box blank and no
other, and none raises, since a form can be resolved without its preconditions. Every session
here is synthetic, its schedule stored through answer_installments with no check.

Form 103A is in the packet exactly when the filer chose installments on Form 101 line 8, and every
prepare checks the stored schedule again against today and the fee in force (H2): a schedule saved
valid can go stale, and an unfiled 103A is then held back with the reason and the page that fixes
it, while a filed one keeps what it was filed with.
"""

import json
from datetime import date
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status

from apps.districts.fee_schedule import NO_FILING_FEE
from apps.districts.models import District, FilingFeeSchedule
from apps.forms.models import GeneratedForm
from apps.forms.registry import PreconditionMissing, build_parts, packet
from apps.forms.services.derivations import DERIVATIONS, RULE_FIXES
from apps.intake.installments import (
    FEE_ROW_AMOUNT_SHAPE,
    FEE_ROW_AMOUNT_ZERO,
    FEE_ROW_DATE_LATE,
    FEE_ROW_DATE_SHAPE,
    FEE_ROW_WITH_PETITION_NOT_FIRST,
    FEE_TOO_MANY,
    FORM_103A_NO_SCHEDULE,
)
from apps.intake.models import FilingFee, IntakeSession
from apps.intake.tests.builders import answer_installments, default_installments
from apps.intake.tests.test_installments import h5_rows

User = get_user_model()

AMOUNTS = [f"installment_amount_{n}" for n in range(1, 5)]
DATES = [f"installment_date_{n}" for n in range(1, 5)]
RULES = [*AMOUNTS, *DATES, "installment_with_petition", "installment_on_date", "installment_total"]


@pytest.fixture
def andres():
    """H5's schedule for Andrés at the pinned fill date, Friday 2026-10-16, from the case file
    the page and the server share (PF-85)."""
    return h5_rows("Andrés")


@pytest.fixture
def deshawn():
    """H5's schedule for DeShawn at the pinned fill date, from the same case file."""
    return h5_rows("DeShawn")


# 10/23/2026 in Arabic-Indic digits: a real date the form's ASCII boxes can't print (DIG-561).
ARABIC_INDIC_DATE = "١٠/٢٣/٢٠٢٦"


@pytest.fixture
def session(db):
    user = User.objects.create_user(username="form103a", password="pass")
    district = District.objects.create(
        code="ilnd",
        name="Northern District of Illinois",
        state="IL",
        court_name="U.S. Bankruptcy Court",
    )
    return IntakeSession.objects.create(user=user, district=district)


def printed(session) -> dict[str, str]:
    return {name: DERIVATIONS[name](session) for name in RULES}


def test_a_refused_box_sends_the_filer_to_the_filing_fee_page():
    # The schedule is typed on /filing-fee, so a refusal of any of its boxes links there.
    assert {name: RULE_FIXES[name] for name in RULES} == dict.fromkeys(
        RULES, {"step": "filing_fee"}
    )


def test_each_payment_prints_to_the_cent_and_the_total_adds_them(session, deshawn):
    answer_installments(session, deshawn)

    shown = printed(session)

    assert [shown[name] for name in AMOUNTS] == ["84.50"] * 4
    assert [shown[name] for name in DATES] == [row["on"] for row in deshawn]
    assert shown["installment_total"] == "338.00"
    assert shown["installment_on_date"] == "true"
    assert shown["installment_with_petition"] == ""


def test_row_1s_date_is_blank_when_paid_with_the_petition(session, andres):
    answer_installments(session, andres)

    shown = printed(session)

    assert shown["installment_date_1"] == ""
    assert shown["installment_with_petition"] == "true"
    assert shown["installment_on_date"] == ""
    assert [shown[name] for name in DATES[1:]] == [row["on"] for row in andres[1:]]


def test_a_shorter_schedule_leaves_its_later_rows_blank(session):
    answer_installments(
        session,
        [{"amount": "169.00", "on": "with_petition"}, {"amount": "169.00", "on": "10/23/2026"}],
    )

    shown = printed(session)

    assert [shown[name] for name in AMOUNTS] == ["169.00", "169.00", "", ""]
    assert [shown[name] for name in DATES] == ["", "10/23/2026", "", ""]
    assert shown["installment_total"] == "338.00"


def test_an_amount_typed_short_prints_to_the_cent(session):
    # One decimal place and a leading zero are plain amounts (R2-4), so each prints to the cent.
    answer_installments(
        session,
        [{"amount": "84.5", "on": "with_petition"}, {"amount": "084.50", "on": "10/23/2026"}],
    )
    shown = printed(session)
    assert (shown["installment_amount_1"], shown["installment_amount_2"]) == ("84.50", "84.50")

    # The whole fee in one payment, typed with no cents (R1-28).
    answer_installments(session, [{"amount": "338", "on": "with_petition"}])
    shown = printed(session)
    assert shown["installment_amount_1"] == "338.00"
    assert shown["installment_total"] == "338.00"


def test_a_stored_date_the_form_cant_print_is_blank(session):
    answer_installments(
        session,
        [
            {"amount": "84.50", "on": "with_petition"},
            {"amount": "84.50", "on": "13/40/2026"},
            {"amount": "84.50", "on": ARABIC_INDIC_DATE},
            {"amount": "84.50"},
        ],
    )

    shown = printed(session)

    # Each rule judges its own cell: a bad date blanks only its date, and its amount still counts.
    assert [shown[name] for name in DATES] == ["", "", "", ""]
    assert [shown[name] for name in AMOUNTS] == ["84.50"] * 4
    assert shown["installment_total"] == "338.00"


@pytest.mark.parametrize(
    "first",
    [
        {"amount": "84.50", "on": ""},
        {"amount": "84.50", "on": "13/40/2026"},
        {"amount": "84.50"},
    ],
    ids=["on_blank", "on_not_a_date", "on_left_out"],
)
def test_row_1_ticks_no_first_payment_box_without_a_date_the_form_can_print(
    session, deshawn, first
):
    answer_installments(session, [first, *deshawn[1:]])

    shown = printed(session)

    assert shown["installment_with_petition"] == ""
    assert shown["installment_on_date"] == ""
    assert shown["installment_date_1"] == ""
    # Row 1's date blanks itself alone: its amount and rows 2-4 still print, and all four count.
    assert [shown[name] for name in DATES[1:]] == [row["on"] for row in deshawn[1:]]
    assert [shown[name] for name in AMOUNTS] == ["84.50"] * 4
    assert shown["installment_total"] == "338.00"


def test_a_stored_amount_the_form_cant_print_is_blank_and_left_out_of_the_total(session):
    answer_installments(
        session,
        [{"amount": "84.555", "on": "with_petition"}, {"amount": "84.50", "on": "10/23/2026"}],
    )

    shown = printed(session)

    assert shown["installment_amount_1"] == ""
    assert shown["installment_amount_2"] == "84.50"
    assert shown["installment_total"] == "84.50"


def test_the_total_is_blank_when_no_amount_can_print(session):
    # PF-44: a total of no printed amount would be a 0.00 the filer never gave.
    answer_installments(
        session,
        [{"amount": "84.555", "on": "with_petition"}, {"amount": "$84.50", "on": "10/23/2026"}],
    )

    shown = printed(session)

    assert (shown["installment_amount_1"], shown["installment_amount_2"]) == ("", "")
    assert shown["installment_total"] == ""


def test_a_stored_row_that_is_not_an_object_prints_nothing_and_raises_nothing(session):
    # Only a stored value can hold one (the PUT refuses it); the row keeps its place.
    answer_installments(session, ["84.50", {"amount": "84.50", "on": "10/23/2026"}])

    shown = printed(session)

    assert (shown["installment_amount_1"], shown["installment_date_1"]) == ("", "")
    assert (shown["installment_with_petition"], shown["installment_on_date"]) == ("", "")
    assert (shown["installment_amount_2"], shown["installment_date_2"]) == ("84.50", "10/23/2026")
    assert shown["installment_total"] == "84.50"


@pytest.mark.parametrize(
    "stored",
    [{"amount": "84.50", "on": "with_petition"}, 84.5, "84.50"],
    ids=["an_object", "a_number", "a_string"],
)
def test_a_stored_schedule_that_is_not_a_list_prints_nothing_and_raises_nothing(session, stored):
    # Only a stored value can hold one (the PUT refuses it): it reads as no schedule at all.
    fee = answer_installments(session, [])
    fee.set_json("installments", stored)
    fee.save()

    assert printed(session) == dict.fromkeys(RULES, "")


def test_no_schedule_prints_nothing_and_raises_nothing(session):
    assert printed(session) == dict.fromkeys(RULES, "")

    answer_installments(session, [])  # stored as null, as the PUT stores []
    assert session.filing_fee.get_json("installments") is None
    assert printed(session) == dict.fromkeys(RULES, "")


def test_a_schedule_stored_after_another_choice_prints_through_the_same_session(session, andres):
    # PF-47: a test reads Form 101 under another choice first, then stores the schedule on the
    # same session object and builds Form 103A from it.
    FilingFee.objects.create(
        session=session, payment_choice="pay_in_full", installments_explanation="Demo words"
    )
    assert DERIVATIONS["fee_choice_pay_in_full"](session) == "true"

    answer_installments(session)

    assert DERIVATIONS["fee_choice_installments"](session) == "true"
    shown = printed(session)
    assert shown["installment_with_petition"] == "true"  # the default is Andrés's schedule
    assert [shown[name] for name in DATES[1:]] == [row["on"] for row in andres[1:]]
    assert shown["installment_total"] == "338.00"
    stored = FilingFee.objects.get(session=session)
    assert stored.payment_choice == "installments"
    assert stored.get_json("installments") == andres
    assert stored.installments_explanation == "Demo words"


# ── In the packet, and held back until its schedule stands (H2) ──────

STEP = "filing_fee"
# Payment 2 of Andrés's schedule is 10/23/2026, so on Saturday 10/24 it has passed.
STALE_DAY = date(2026, 10, 24)


def _refused(session) -> tuple[str, str | None, str | None]:
    """(sentence, step, page) of build_parts' refusal of Form 103A."""
    with pytest.raises(PreconditionMissing) as refused:
        build_parts("form_103a", session)
    return str(refused.value), refused.value.step, refused.value.page


def _schedule_with(index: int, **cells) -> list[dict[str, str]]:
    """Andrés's schedule on the pinned day with row `index` changed, or added at its end."""
    rows = default_installments()
    if index == len(rows):
        rows.append({})
    rows[index] = {**rows[index], **cells}
    return rows


def _finished_session(generated_form_factory):
    """A completed intake ready for its forms, with no filing-fee answer beyond pay in full."""
    return generated_form_factory(status="generated").session


def _save_fee(client, session, body):
    """Save on the Filing fee step, which checks the schedule against today and the fee, then
    press Complete again: the save reopens a completed intake (DIG-623)."""
    resp = client.put(f"/api/intake/sessions/{session.id}/filing-fee/", body, format="json")
    assert resp.status_code == status.HTTP_200_OK, resp.data
    IntakeSession.objects.filter(pk=session.pk).update(status="completed")


@pytest.mark.parametrize("choice", [None, "pay_in_full", "waiver", "installments"])
def test_103a_is_in_the_packet_exactly_when_the_filer_pays_in_installments(session, choice):
    FilingFee.objects.create(session=session, payment_choice=choice)
    forms = packet(IntakeSession.objects.get(pk=session.pk))
    assert ("form_103a" in forms) is (choice == "installments")


@pytest.mark.parametrize("stored", ["no_record", "null", "empty_list"])
def test_installments_with_no_schedule_asks_for_the_payments(session, stored):
    # PF-21: no record, a stored null (the PUT stores [] as null) and an empty list alike.
    if stored != "no_record":
        fee = answer_installments(session, [])
        if stored == "empty_list":
            fee.set_json("installments", [])
            fee.save()
    session = IntakeSession.objects.get(pk=session.pk)

    assert _refused(session) == (FORM_103A_NO_SCHEDULE, STEP, None)


@pytest.mark.parametrize(
    "stored",
    [
        {"amount": "84.50", "on": "with_petition"},
        84.5,
        "84.5",
        ["84.50", {"amount": "84.50", "on": "10/23/2026"}],
        [{"amount": "84.50", "on": "with_petition"}, None],
    ],
    ids=["an_object", "a_number", "a_string", "a_row_that_is_a_string", "a_row_that_is_null"],
)
def test_a_stored_schedule_of_the_wrong_shape_asks_for_the_payments(session, stored):
    # Only a stored value can take a shape the PUT refuses (T9(c)): it is no schedule, refused in
    # the step's words with the step that asks it, never a server error.
    fee = answer_installments(session, [])
    fee.set_json("installments", stored)
    fee.save()
    session = IntakeSession.objects.get(pk=session.pk)

    assert _refused(session) == (FORM_103A_NO_SCHEDULE, STEP, None)


@pytest.mark.parametrize(
    "index,cells,sentence",
    [
        (1, {"on": "10/17/2026"}, "Form 103A asks for business days. 10/17/2026 is a Saturday."),
        (
            1,
            {"on": "11/26/2026"},
            "Form 103A asks for business days. 11/26/2026 is a federal holiday. "
            "It is Thanksgiving Day.",
        ),
        (1, {"amount": "84.555"}, FEE_ROW_AMOUNT_SHAPE.format(n=2)),
        (1, {"on": "13/40/2026"}, FEE_ROW_DATE_SHAPE.format(n=2)),
        (1, {"amount": "0"}, FEE_ROW_AMOUNT_ZERO.format(n=2)),
        (3, {"on": "02/16/2027"}, FEE_ROW_DATE_LATE.format(n=4)),
        (4, {"amount": "84.50", "on": "11/13/2026"}, FEE_TOO_MANY),
        (1, {"on": "with_petition"}, FEE_ROW_WITH_PETITION_NOT_FIRST),
        (0, {"on": ""}, "Type the date for payment 1."),
    ],
    ids=[
        "weekend",
        "holiday",
        "amount_shape",
        "date_shape",
        "amount_zero",
        "past_day_120",
        "five_rows",
        "petition_on_row_2",
        "row_1_date_blank",
    ],
)
def test_a_stored_schedule_breaking_any_rule_holds_103a_back_with_its_reason(
    session, index, cells, sentence
):
    # R1-5: a schedule stored past the PUT's check (an API client's, or one saved before a rule
    # changed) meets the same rules at every prepare, in the same words.
    answer_installments(session, rows=_schedule_with(index, **cells))

    assert _refused(session) == (sentence, STEP, None)


def test_a_broken_row_is_named_before_a_missing_fee(session):
    # The rows come first, as on the page, so the filer can fix them while the fee is missing.
    FilingFeeSchedule.objects.all().delete()
    answer_installments(session, rows=_schedule_with(1, on="10/17/2026"))

    assert _refused(session) == (
        "Form 103A asks for business days. 10/17/2026 is a Saturday.",
        STEP,
        None,
    )


def test_a_fee_changed_since_the_save_names_both_figures(session):
    answer_installments(session)  # $338.00 in four payments, valid on the day it was saved
    FilingFeeSchedule.objects.create(
        effective_date=date(2026, 10, 16),
        amount=Decimal("350.00"),
        source_url="https://www.ilnb.uscourts.gov/fee-schedule",
    )

    assert _refused(session) == (
        "Your payments add up to $338.00. Form 103A asks for a total equal to the entire fee, "
        "$350.00.",
        STEP,
        None,
    )


def test_no_fee_in_force_refuses_103a_with_no_page(api_client_authed, generated_form_factory):
    # R1-3: the Filing fee step can't fix a missing fee, so the refusal links nowhere, in its own words.
    session = _finished_session(generated_form_factory)
    _save_fee(
        api_client_authed,
        session,
        {"payment_choice": "installments", "installments": default_installments()},
    )
    FilingFeeSchedule.objects.all().delete()

    resp = api_client_authed.post(
        "/api/forms/generate/", {"session_id": session.id, "form_type": "form_103a"}, format="json"
    )

    assert resp.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    assert resp.data == {"form_type": "form_103a", "error": NO_FILING_FEE}


def test_generate_all_keeps_a_refused_103a_row_that_mark_as_filed_still_files(
    api_client_authed, generated_form_factory, monkeypatch
):
    # FR-1 (a), H14: the dashboard keeps a refused form's saved row on its card, so the server
    # must keep it through Generate All and let Mark as Filed file it.
    client = api_client_authed
    session = _finished_session(generated_form_factory)
    _save_fee(
        client, session, {"payment_choice": "installments", "installments": default_installments()}
    )
    made = client.post(
        "/api/forms/generate/", {"session_id": session.id, "form_type": "form_103a"}, format="json"
    )
    assert made.status_code == status.HTTP_200_OK, made.data
    before = GeneratedForm.objects.get(session=session, form_type="form_103a")
    stored = before.field_values
    assert stored
    monkeypatch.setattr("apps.districts.dated_tables._today", lambda: STALE_DAY)

    resp = client.post("/api/forms/generate_all/", {"session_id": session.id}, format="json")
    assert resp.status_code == status.HTTP_200_OK
    assert [e["form_type"] for e in resp.data["errors"]] == ["form_103a"]

    kept = GeneratedForm.objects.get(session=session, form_type="form_103a")
    assert kept.pk == before.pk
    assert kept.status == "generated"
    assert kept.field_values == stored

    filed = client.post(f"/api/forms/{kept.pk}/mark_filed/")
    assert filed.status_code == status.HTTP_200_OK, filed.data
    kept.refresh_from_db()
    assert kept.status == "filed"
    assert kept.field_values == stored


@pytest.mark.parametrize("caller", ["generate_all", "generate", "regenerate", "download"])
def test_a_schedule_saved_valid_is_refused_once_one_of_its_dates_has_passed(
    api_client_authed, generated_form_factory, monkeypatch, caller
):
    # H2, R2-2: every caller of _prepare checks the schedule again on the day it runs.
    client = api_client_authed
    session = _finished_session(generated_form_factory)
    _save_fee(
        client, session, {"payment_choice": "installments", "installments": default_installments()}
    )
    made = client.post(
        "/api/forms/generate/", {"session_id": session.id, "form_type": "form_103a"}, format="json"
    )
    assert made.status_code == status.HTTP_200_OK, made.data  # prepared on 2026-10-16
    form = GeneratedForm.objects.get(session=session, form_type="form_103a")
    monkeypatch.setattr("apps.districts.dated_tables._today", lambda: STALE_DAY)
    refusal = {
        "form_type": "form_103a",
        "error": "The date for payment 2 is before today.",
        "step": STEP,
    }

    if caller == "generate_all":
        resp = client.post("/api/forms/generate_all/", {"session_id": session.id}, format="json")
        assert resp.status_code == status.HTTP_200_OK
        assert resp.data["errors"] == [refusal]
        others = set(packet(IntakeSession.objects.get(pk=session.pk))) - {"form_103a"}
        assert {f["form_type"] for f in resp.data["generated"]} == others
        return
    if caller == "generate":
        resp = client.post(
            "/api/forms/generate/",
            {"session_id": session.id, "form_type": "form_103a"},
            format="json",
        )
    elif caller == "regenerate":
        resp = client.post(reverse("generated-forms-regenerate", kwargs={"pk": form.pk}))
    else:
        resp = client.get(reverse("generated-forms-download", kwargs={"pk": form.pk}))
    assert resp.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    assert resp.data == refusal


def test_a_long_filer_name_prints_whole_on_form_103a(api_client_authed, generated_form_factory):
    # R2-19: each Debtor 1 box is 256.9 pt wide at /Helv 12, so a 60-letter name fits at 6 pt.
    session = _finished_session(generated_form_factory)
    debtor = session.debtor_info
    debtor.first_name, debtor.middle_name = "Maximiliana Josefina", "Evangeline"
    debtor.last_name = "Delacroix-Montgomery Whitley"
    debtor.save()
    name = "Maximiliana Josefina Evangeline Delacroix-Montgomery Whitley"
    assert len(name) == 60
    _save_fee(
        api_client_authed,
        session,
        {"payment_choice": "installments", "installments": default_installments()},
    )

    resp = api_client_authed.post(
        "/api/forms/generate/", {"session_id": session.id, "form_type": "form_103a"}, format="json"
    )

    assert resp.status_code == status.HTTP_200_OK, resp.data
    stored = GeneratedForm.objects.get(session=session, form_type="form_103a")
    (part,) = json.loads(stored.field_values)["parts"]
    assert part["values"]["Debtor 1"] == name
