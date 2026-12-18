"""
GET and PUT /api/intake/sessions/{id}/exemptions/ (3g1 spec §5, P12-P15, P21, P22).

Business intent: the filer's Schedule C answers (line 1, the property they claim, the law and
amount for each, lines 3 and 3-1) are their own. A save changes only what it sends, a refused
answer changes nothing, the list of laws and the property list are read for the page, and
a save sends a completed intake back to be completed again, since Complete waits for these answers.
"""

from dataclasses import asdict
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from apps.districts.models import District, ExemptionCatalog
from apps.forms.services.exemption_items import exemption_items
from apps.intake.models import AssetInfo, ExemptionAnswers, ExemptionClaim, IntakeSession
from apps.intake.tests.builders import complete_debt

User = get_user_model()

LAW = "il_735_5_12_1001_c"


def _district():
    return District.objects.create(
        code="ilnd",
        name="Northern District of Illinois",
        state="IL",
        court_name="U.S. Bankruptcy Court",
    )


def _row(session, line, description="", value="100", **details):
    row = AssetInfo.objects.create(
        session=session, ab_line=line, description=description, current_value=Decimal(value)
    )
    row.set_details(details)
    row.save()
    return row


@pytest.fixture
def filer(db):
    user = User.objects.create_user(username="exemptionapi", password="pw")
    client = APIClient()
    client.force_authenticate(user=user)
    session = IntakeSession.objects.create(user=user, district=_district())
    car = _row(session, "3", make="Honda", model="Civic", year="2015")
    checking = _row(session, "17", description="Demo Bank", kind="checking")
    return client, session, car, checking


def _url(session):
    return f"/api/intake/sessions/{session.pk}/exemptions/"


def _put(client, session, body):
    return client.put(_url(session), body, format="json")


def _claim(asset, **fields):
    return {
        "asset": asset.pk,
        "law": LAW,
        "amount_kind": "dollars",
        "amount": "100.00",
        **fields,
    }


def _stored(session):
    """Everything the endpoint stores, read fresh, for a 'nothing changed' check."""
    answers = ExemptionAnswers.objects.filter(session=session).first()
    return (
        (
            None
            if answers is None
            else (answers.line_1, answers.line_3, answers.line_3_1, answers.no_claims)
        ),
        sorted(
            (c.pk, c.asset_id, c.law, c.other_law, c.amount_kind, c.amount, c.short_description)
            for c in ExemptionClaim.objects.filter(session=session)
        ),
    )


def test_a_new_session_reads_nothing_answered_and_lists_its_property(filer):
    client, session, _car, _checking = filer
    body = client.get(_url(session)).json()
    assert body["line_1"] is None
    assert body["line_3"] is None
    assert body["line_3_1"] is None
    assert body["no_claims"] is False
    assert body["claims"] == []
    assert body["items"] == [asdict(i) for i in exemption_items(session)]
    assert len(body["items"]) == 2
    for item in body["items"]:
        assert set(item) == {"id", "name", "line_label", "value", "description_fits"}


def test_the_reply_carries_the_list_of_laws_in_force(filer):
    client, session, *_ = filer
    body = client.get(_url(session)).json()
    catalog = body["catalog"]
    assert catalog["effective_date"] == "2026-01-01"
    assert body["catalog_gap"] is None
    assert len(catalog["laws"]) == 25
    assert set(catalog["laws"][0]) == {"key", "citation", "jurisdiction", "limit_text"}
    by_key = {law["key"]: law for law in catalog["laws"]}
    assert by_key[LAW]["limit_text"] == "Up to $3,600 in one motor vehicle."
    assert [law["key"] for law in catalog["laws"]] == [
        law.key for law in ExemptionCatalog.objects.get().laws.order_by("position")
    ]


def test_a_day_with_no_list_of_laws_reads_a_no_table_gap(filer):
    client, session, car, _checking = filer
    ExemptionCatalog.objects.all().delete()
    body = client.get(_url(session)).json()
    assert body["catalog"] is None
    assert body["catalog_gap"] == "no_table"
    response = _put(client, session, {"claims": [_claim(car)]})
    assert response.status_code == 400
    assert "law" in response.json()["claims"]["0"]


def test_a_put_sets_only_the_answers_it_sends(filer):
    client, session, *_ = filer
    assert _put(client, session, {"line_1": "federal"}).status_code == 200
    body = _put(client, session, {"line_3": "no"}).json()
    assert body["line_1"] == "federal"
    assert body["line_3"] == "no"
    assert client.get(_url(session)).json()["line_1"] == "federal"


def test_the_estimate_saves_and_reopens_a_completed_intake(filer):
    client, session, *_ = filer
    IntakeSession.objects.filter(pk=session.pk).update(status="completed")
    response = _put(client, session, {"funds_available": "yes"})
    assert response.status_code == 200
    assert response.json()["funds_available"] == "yes"
    assert client.get(_url(session)).json()["funds_available"] == "yes"
    assert IntakeSession.objects.get(pk=session.pk).status == "in_progress"


def test_an_estimate_outside_yes_and_no_is_refused(filer):
    client, session, *_ = filer
    response = _put(client, session, {"funds_available": "maybe"})
    assert response.status_code == 400
    assert "funds_available" in response.json()


def test_a_null_estimate_clears_it(filer):
    client, session, *_ = filer
    _put(client, session, {"funds_available": "no"})
    body = _put(client, session, {"funds_available": None}).json()
    assert body["funds_available"] is None
    assert ExemptionAnswers.objects.get(session=session).funds_available is None


def test_a_put_without_the_estimate_keeps_it(filer):
    client, session, *_ = filer
    _put(client, session, {"funds_available": "yes"})
    body = _put(client, session, {"line_1": "federal"}).json()
    assert body["funds_available"] == "yes"
    assert ExemptionAnswers.objects.get(session=session).funds_available == "yes"


def test_a_session_with_no_exemption_record_reads_the_estimate_as_null(filer):
    client, session, *_ = filer
    body = client.get(_url(session)).json()
    assert "funds_available" in body
    assert body["funds_available"] is None


def test_a_first_save_of_line_1_leaves_every_other_answer_unanswered(filer):
    # The server never fills in an answer the filer didn't give.
    client, session, *_ = filer
    assert _put(client, session, {"line_1": "federal"}).status_code == 200
    body = client.get(_url(session)).json()
    assert (body["line_3"], body["line_3_1"], body["no_claims"]) == (None, None, False)
    stored = ExemptionAnswers.objects.get(session=session)
    assert (stored.line_3, stored.line_3_1, stored.no_claims) == (None, None, False)


def test_line_3_no_never_keeps_an_answer_to_line_3_1(filer):
    # Line 3-1 is asked only under line 3's Yes, so a No leaves it unanswered.
    client, session, *_ = filer
    assert _put(client, session, {"line_3": "yes", "line_3_1": "yes"}).json()["line_3_1"] == "yes"
    assert _put(client, session, {"line_3": "no"}).json()["line_3_1"] is None
    assert ExemptionAnswers.objects.get(session=session).line_3_1 is None
    assert _put(client, session, {"line_3": "no", "line_3_1": "yes"}).json()["line_3_1"] is None
    assert ExemptionAnswers.objects.get(session=session).line_3_1 is None


def test_a_typed_minus_zero_is_stored_and_read_as_zero(filer):
    # "-0" passes min_value=0; a sworn schedule must never print -0.00.
    client, session, car, _checking = filer
    body = _put(client, session, {"claims": [_claim(car, amount="-0")]}).json()
    assert body["claims"][0]["amount"] == "0.00"
    assert str(ExemptionClaim.objects.get(session=session).amount) == "0.00"
    assert client.get(_url(session)).json()["claims"][0]["amount"] == "0.00"


def test_a_put_saves_the_whole_claim_list_and_replies_in_the_order_sent(filer):
    client, session, car, checking = filer
    body = _put(client, session, {"claims": [_claim(checking), _claim(car)]}).json()
    assert [c["asset"] for c in body["claims"]] == [checking.pk, car.pk]
    assert all(isinstance(c["id"], int) for c in body["claims"])
    assert body["claims"][0]["amount"] == "100.00"
    listed = client.get(_url(session)).json()["claims"]
    assert [c["asset"] for c in listed] == [car.pk, checking.pk]  # A/B order
    car_claim = next(c for c in listed if c["asset"] == car.pk)
    kept = _claim(car, id=car_claim["id"], amount="250.00")
    new = _claim(checking, id=999999)
    body = _put(client, session, {"claims": [kept, new]}).json()
    assert len(body["claims"]) == 2
    assert body["claims"][0]["id"] == car_claim["id"]
    assert body["claims"][0]["amount"] == "250.00"
    assert body["claims"][1]["id"] not in (999999, car_claim["id"])
    assert ExemptionClaim.objects.filter(session=session).count() == 2


def test_a_claim_left_out_of_the_list_is_deleted(filer):
    client, session, car, checking = filer
    _put(client, session, {"claims": [_claim(car), _claim(checking)]})
    body = _put(client, session, {"claims": [_claim(car)]}).json()
    assert len(body["claims"]) == 1
    assert ExemptionClaim.objects.filter(session=session).count() == 1


REFUSED = {
    "unknown_key": lambda a: {"line_2": "x"},
    "line_1_single": lambda a: {"line_1": "single"},
    "line_3_maybe": lambda a: {"line_3": "maybe"},
    "law_and_other_law": lambda a: {"claims": [_claim(a, other_law="Demo Act")]},
    "unknown_law": lambda a: {"claims": [_claim(a, law="il_735_5_12_1001_j")]},
    "amount_kind_half": lambda a: {"claims": [_claim(a, amount_kind="half")]},
    "negative_amount": lambda a: {"claims": [_claim(a, amount="-1")]},
    "too_wide_amount": lambda a: {"claims": [_claim(a, amount="10000000000.00")]},
    "amount_under_fair_market": lambda a: {
        "claims": [_claim(a, amount_kind="fair_market_value", amount="5.00")]
    },
    "other_law_too_long_for_its_box": lambda a: {
        "claims": [_claim(a, law=None, other_law="word " * 60)]
    },
    "other_law_unprintable": lambda a: {"claims": [_claim(a, law=None, other_law="Demo ☃")]},
    "short_description_too_long": lambda a: {
        "claims": [_claim(a, short_description="Bed, couch, table, kitchenware (secondhand)")]
    },
    "short_description_unprintable": lambda a: {"claims": [_claim(a, short_description="Demo ☃")]},
    "not_claiming_with_claims": lambda a: {"no_claims": True, "claims": [_claim(a)]},
    "law_blank": lambda a: {"claims": [_claim(a, law="")]},
    "law_spaces": lambda a: {"claims": [_claim(a, law="  ")]},
    "line_1_blank": lambda a: {"line_1": ""},
    "unknown_claim_key": lambda a: {"claims": [_claim(a, colour="red")]},
    "a_101st_claim": lambda a: {"claims": [_claim(a) for _ in range(101)]},
}


@pytest.mark.parametrize("make", REFUSED.values(), ids=REFUSED.keys())
def test_each_refused_answer_is_a_400(filer, make):
    client, session, car, checking = filer
    _put(client, session, {"line_1": "federal", "claims": [_claim(checking)]})
    before = _stored(session)
    response = _put(client, session, make(car))
    assert response.status_code == 400, response.content
    assert _stored(session) == before


@pytest.mark.parametrize(
    "case, box",
    [
        ("other_law_too_long_for_its_box", "other_law"),
        ("other_law_unprintable", "other_law"),
        ("short_description_too_long", "short_description"),
        ("short_description_unprintable", "short_description"),
    ],
)
def test_a_text_schedule_c_cannot_hold_is_refused_under_its_own_box(filer, case, box):
    # The page puts its sentence beside the box only when the 400 names that box; any other
    # shape leaves the filer retrying the same words.
    client, session, car, _checking = filer
    body = _put(client, session, REFUSED[case](car)).json()
    assert set(body) == {"claims"}
    assert set(body["claims"]) == {"0"}
    assert set(body["claims"]["0"]) == {box}


DOESNT_FIT = {"claims": {"0": {"other_law": ["This law doesn't fit in its box on Schedule C."]}}}


def test_a_typed_law_four_lines_hold_saves_and_one_word_more_is_refused(filer):
    # R4: Schedule C's four law lines hold 32 "word"s (159 characters); a 33rd is refused in
    # today's words, and 300 characters stays the cap.
    client, session, car, _checking = filer

    def law(text):
        return _put(client, session, {"claims": [_claim(car, law=None, other_law=text)]})

    assert law(" ".join(["word"] * 32)).status_code == 200
    refused = law(" ".join(["word"] * 33))
    assert refused.status_code == 400
    assert refused.json() == DOESNT_FIT
    too_long = law("x" * 301)
    assert too_long.status_code == 400
    assert too_long.json() == {
        "claims": {"0": {"other_law": ["Ensure this field has no more than 300 characters."]}}
    }


@pytest.mark.parametrize(
    "text,saves",
    [
        (" a b ", True),
        ("a  b", True),
        ("a\nb", True),
        ("a\tb", True),
        ("\n".join(["word"] * 33), False),
        ("\n".join(["word"] * 32), True),
    ],
    ids=["ends", "double_space", "line_break", "tab", "33_words_on_lines", "32_words_on_lines"],
)
def test_the_exemptions_page_and_generate_agree_on_a_typed_law(filer, text, saves):
    # The page saves a typed law exactly when Generate prints it in a row's four law lines, so a
    # saved law is never refused at Generate (R4, R-28).
    from apps.forms.services.exemption_items import law_lines
    from apps.forms.services.pdf_filler import PDFFormFiller, ValueTooLong

    client, session, car, _checking = filer
    boxes = ("1", "2", "3", "any applicable statutory limit")  # row 1's four law lines
    try:
        PDFFormFiller().check("schedule_c", dict(zip(boxes, law_lines(text), strict=True)))
        prints = True
    except ValueTooLong:
        prints = False

    response = _put(client, session, {"claims": [_claim(car, law=None, other_law=text)]})

    assert (response.status_code == 200, prints) == (saves, saves)
    if not saves:
        assert response.json() == DOESNT_FIT


def _stored_claim(session, **fields):
    return ExemptionClaim.objects.create(session=session, **fields)


PARTIAL_ROWS = {
    "amount_added_to_full_value_claim": (
        {"law": LAW, "amount_kind": "fair_market_value", "amount": None},
        {"amount": "5.00"},
    ),
    "full_value_set_over_a_dollar_amount": (
        {"law": LAW, "amount_kind": "dollars", "amount": Decimal("100.00")},
        {"amount_kind": "fair_market_value"},
    ),
    "typed_law_added_beside_a_chosen_law": (
        {"law": LAW, "amount_kind": "dollars", "amount": Decimal("100.00")},
        {"other_law": "Demo Act"},
    ),
}


@pytest.mark.parametrize("stored,sent", PARTIAL_ROWS.values(), ids=PARTIAL_ROWS.keys())
def test_a_partial_row_cannot_make_a_claim_the_page_could_never_save(filer, stored, sent):
    client, session, car, _checking = filer
    claim = _stored_claim(session, asset_id=car.pk, **stored)
    before = _stored(session)
    response = _put(client, session, {"claims": [{"id": claim.pk, **sent}]})
    assert response.status_code == 400, response.content
    assert _stored(session) == before


def test_a_put_without_claims_keeps_the_stored_claims(filer):
    client, session, car, checking = filer
    _put(client, session, {"claims": [_claim(car, short_description="Demo car"), _claim(checking)]})
    before = _stored(session)
    assert len(before[1]) == 2
    response = _put(client, session, {"line_3": "no"})
    assert response.status_code == 200
    assert response.json()["line_3"] == "no"
    assert _stored(session)[1] == before[1]
    assert sorted(c["asset"] for c in response.json()["claims"]) == [car.pk, checking.pk]


def test_a_typed_law_saves_and_reads_back_with_or_without_a_list_in_force(filer):
    client, session, car, _checking = filer
    typed = _claim(car, law=None, other_law="Demo Statute 1")
    body = _put(client, session, {"claims": [typed]}).json()
    assert body["claims"][0]["law"] is None
    assert body["claims"][0]["other_law"] == "Demo Statute 1"
    assert body["claims"][0]["amount"] == "100.00"
    assert body["catalog"] is not None
    ExemptionCatalog.objects.all().delete()
    again = _put(client, session, {"claims": [{**typed, "id": body["claims"][0]["id"]}]})
    assert again.status_code == 200, again.content
    reply = again.json()
    assert reply["catalog"] is None
    assert reply["catalog_gap"] == "no_table"
    assert reply["claims"][0]["law"] is None
    assert reply["claims"][0]["other_law"] == "Demo Statute 1"
    stored = ExemptionClaim.objects.get(session=session)
    assert (stored.law, stored.other_law) == (None, "Demo Statute 1")


@pytest.mark.parametrize("blank", ["", "   "])
def test_a_blank_short_description_is_stored_as_null(filer, blank):
    client, session, car, _checking = filer
    body = _put(client, session, {"claims": [_claim(car, short_description=blank)]}).json()
    assert body["claims"][0]["short_description"] is None
    assert ExemptionClaim.objects.get(session=session).short_description is None
    listed = client.get(_url(session)).json()["claims"]
    assert listed[0]["short_description"] is None


@pytest.mark.parametrize(
    ("stored", "sent"),
    [
        (
            {"law": LAW, "amount_kind": "fair_market_value", "amount": None},
            [
                {"amount_kind": "dollars", "amount": "5.00"},
                {"amount_kind": "fair_market_value"},
            ],
        ),
        (
            {"law": None, "other_law": "", "amount_kind": "dollars", "amount": Decimal("100.00")},
            [{"law": LAW}, {"other_law": "Demo Act"}],
        ),
    ],
)
def test_a_claim_sent_twice_by_id_cannot_combine_into_a_claim_the_page_could_never_save(
    filer, stored, sent
):
    client, session, car, _checking = filer
    claim = _stored_claim(session, asset_id=car.pk, **stored)
    before = _stored(session)
    rows = [{"id": claim.pk, **row} for row in sent]
    response = _put(client, session, {"claims": rows})
    assert response.status_code == 400, response.content
    assert _stored(session) == before


def test_a_partial_row_that_keeps_the_claim_whole_still_saves(filer):
    client, session, car, _checking = filer
    claim = _stored_claim(
        session, asset_id=car.pk, law=LAW, amount_kind="dollars", amount=Decimal("100.00")
    )
    response = _put(client, session, {"claims": [{"id": claim.pk, "amount": "7.00"}]})
    assert response.status_code == 200, response.content
    assert response.json()["claims"][0]["amount"] == "7.00"


def test_not_claiming_beside_stored_claims_is_refused(filer):
    client, session, car, _checking = filer
    _put(client, session, {"claims": [_claim(car)]})
    response = _put(client, session, {"no_claims": True})
    assert response.status_code == 400
    assert "no_claims" in response.json()
    assert ExemptionClaim.objects.filter(session=session).count() == 1


def test_saving_claims_clears_not_claiming(filer):
    client, session, car, _checking = filer
    assert _put(client, session, {"no_claims": True}).json()["no_claims"] is True
    body = _put(client, session, {"claims": [_claim(car)]}).json()
    assert body["no_claims"] is False


def test_a_property_of_another_intake_saves_as_no_link(filer):
    client, session, _car, _checking = filer
    other_user = User.objects.create_user(username="someoneelse", password="pw")
    other = IntakeSession.objects.create(user=other_user, district=session.district)
    foreign = _row(other, "3", make="Ford", model="Focus", year="2012")
    response = _put(client, session, {"claims": [_claim(foreign)]})
    assert response.status_code == 200
    assert response.json()["claims"][0]["asset"] is None
    assert ExemptionClaim.objects.get(session=session).asset_id is None


def test_another_users_session_is_a_404(filer):
    _client, session, *_ = filer
    stranger = APIClient()
    stranger.force_authenticate(User.objects.create_user(username="stranger", password="pw"))
    assert stranger.get(_url(session)).status_code == 404
    assert _put(stranger, session, {"line_1": "federal"}).status_code == 404


def test_an_exemptions_save_reopens_a_completed_intake(filer):
    client, session, car, _checking = filer
    IntakeSession.objects.filter(pk=session.pk).update(status="completed")
    assert _put(client, session, {"line_1": "federal", "claims": [_claim(car)]}).status_code == 200
    assert IntakeSession.objects.get(pk=session.pk).status == "in_progress"


def test_a_claim_for_a_removed_property_reads_with_no_property(filer):
    client, session, car, _checking = filer
    _put(client, session, {"claims": [_claim(car)]})
    car.delete()
    claim = client.get(_url(session)).json()["claims"][0]
    assert claim["asset"] is None
    assert claim["law"] == LAW
    assert claim["amount"] == "100.00"


def test_a_claim_on_a_row_with_no_line_or_on_another_intake_reads_with_no_property(filer):
    # P15: only a row of this session with a line is the filer's property here, so the page
    # shows the removed-property note instead of an id it can't list.
    client, session, _car, _checking = filer
    old = AssetInfo.objects.create(
        session=session, ab_line=None, description="Old row", current_value=Decimal("5")
    )
    moved = _row(session, "3", make="Ford", model="Focus", year="2012")
    for asset in (old, moved):
        _stored_claim(session, asset=asset, law=LAW, amount_kind="dollars", amount=Decimal("1.00"))
    other = IntakeSession.objects.create(user=session.user, district=session.district)
    AssetInfo.objects.filter(pk=moved.pk).update(session=other)
    claims = client.get(_url(session)).json()["claims"]
    assert [claim["asset"] for claim in claims] == [None, None]


def test_two_claims_on_one_item_read_in_the_order_they_were_first_saved(filer):
    # P14: claim id breaks the tie on one item, so the GET doesn't follow the last list sent.
    client, session, car, _checking = filer
    first, second = _put(
        client, session, {"claims": [_claim(car, amount="1.00"), _claim(car, amount="2.00")]}
    ).json()["claims"]
    reversed_reply = _put(
        client,
        session,
        {"claims": [_claim(car, id=second["id"]), _claim(car, id=first["id"])]},
    ).json()["claims"]
    assert [c["id"] for c in reversed_reply] == [second["id"], first["id"]]
    listed = client.get(_url(session)).json()["claims"]
    assert [c["id"] for c in listed] == [first["id"], second["id"]]


def test_a_claim_follows_its_property_to_another_line(filer):
    client, session, car, _checking = filer
    _put(client, session, {"claims": [_claim(car)]})
    car.ab_line = "4"
    car.save()
    body = client.get(_url(session)).json()
    claim = body["claims"][0]
    assert claim["asset"] == car.pk
    assert claim["law"] == LAW
    assert claim["amount"] == "100.00"
    item = next(i for i in body["items"] if i["id"] == car.pk)
    assert item["line_label"] == "4.1"


def test_the_reply_carries_each_secured_debts_exempt_state(filer):
    """Your Plans shows whether a secured debt's property is claimed on Schedule C, so the
    exemptions step hands the browser the new states with each save, as a session read does."""
    client, session, car, _checking = filer
    debt = complete_debt(session, is_secured=True, creditor_name="Demo Lender", secured_by=car)
    put = _put(client, session, {"claims": [_claim(car)]})
    assert put.status_code == 200
    assert put.json()["intention_exempt"] == {str(debt.pk): "listed"}
    assert client.get(_url(session)).json()["intention_exempt"] == {str(debt.pk): "listed"}


def _sendable(claim, **changes):
    """A reply's claim as a request takes it: item_gone is the server's, never sent."""
    return {**{k: v for k, v in claim.items() if k != "item_gone"}, **changes}


def _item_gone(client, session):
    return [claim["item_gone"] for claim in client.get(_url(session)).json()["claims"]]


def test_a_claim_never_given_a_property_is_not_called_gone(filer):
    client, session, car, _checking = filer
    body = {"claims": [{"law": LAW}, _claim(car), {"asset": None, "law": LAW}]}
    replies = _put(client, session, body).json()["claims"]
    assert [claim["item_gone"] for claim in replies] == [False, False, False]
    assert _item_gone(client, session) == [False, False, False]


def test_a_property_the_filer_cleared_is_not_called_gone(filer):
    client, session, car, _checking = filer
    claim = _put(client, session, {"claims": [_claim(car)]}).json()["claims"][0]
    cleared = _sendable(claim, asset=None)
    reply = _put(client, session, {"claims": [cleared]}).json()["claims"][0]
    assert reply["item_gone"] is False
    assert _item_gone(client, session) == [False]


def test_an_id_naming_no_row_of_the_session_counts_as_no_property(filer):
    client, session, _car, _checking = filer
    reply = _put(client, session, {"claims": [{"asset": 999999, "law": LAW}]}).json()
    assert reply["claims"][0]["asset"] is None
    assert reply["claims"][0]["item_gone"] is False


def test_a_removed_property_reads_gone_and_stays_gone_when_the_claim_is_saved_again(filer):
    client, session, car, checking = filer
    claim = _put(client, session, {"claims": [_claim(car)]}).json()["claims"][0]
    assert claim["item_gone"] is False
    saved = client.patch(
        f"/api/intake/sessions/{session.pk}/",
        {"assets": [{"id": checking.pk, "ab_line": "17", "description": "Demo Bank"}]},
        format="json",
    )
    assert saved.status_code == 200, saved.content
    assert _item_gone(client, session) == [True]
    again = _put(client, session, {"claims": [_sendable(claim, asset=None)]}).json()["claims"][0]
    assert again["item_gone"] is True
    assert _item_gone(client, session) == [True]


def test_a_gone_claim_says_gone_and_a_never_chosen_one_says_choose(filer):
    from apps.intake.exemptions import (
        EXEMPTION_GAP_CHOOSE_ITEM,
        EXEMPTION_GAP_ITEM_GONE,
        exemption_gaps,
    )

    client, session, car, _checking = filer
    _put(client, session, {"line_1": "state_and_federal", "claims": [{"law": LAW}]})
    gaps = exemption_gaps(session, exemption_items(session), {LAW})
    assert EXEMPTION_GAP_CHOOSE_ITEM in gaps
    assert EXEMPTION_GAP_ITEM_GONE not in gaps
    ExemptionClaim.objects.filter(session=session).update(had_property=True)
    gaps = exemption_gaps(session, exemption_items(session), {LAW})
    assert EXEMPTION_GAP_ITEM_GONE in gaps


def test_a_property_moved_to_another_session_stays_gone_when_the_claim_is_saved_again(filer):
    client, session, car, _checking = filer
    other = IntakeSession.objects.create(user=session.user, district=session.district)
    claim = _put(client, session, {"claims": [_claim(car)]}).json()["claims"][0]
    moved = client.patch(f"/api/intake/assets/{car.pk}/", {"session": other.pk}, format="json")
    assert moved.status_code == 200, moved.content
    got = client.get(_url(session)).json()["claims"][0]
    assert got["item_gone"] is True
    again = _put(client, session, {"claims": [_sendable(got)]}).json()["claims"][0]
    assert again["item_gone"] is True
    assert _item_gone(client, session) == [True]
    assert claim["id"] == again["id"]


def test_a_deleted_property_stays_gone_when_its_old_id_is_sent_again(filer):
    client, session, car, _checking = filer
    claim = _put(client, session, {"claims": [_claim(car)]}).json()["claims"][0]
    old_id = car.pk
    AssetInfo.objects.filter(pk=old_id).delete()
    again = _put(client, session, {"claims": [_sendable(claim, asset=old_id)]}).json()["claims"][0]
    assert again["item_gone"] is True
    assert _item_gone(client, session) == [True]
