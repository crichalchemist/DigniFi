"""Form 107 lines 13 to 28 are the filer's own answers, in their own record (4g-i, D§3).

Business intent: lines 13-28 are stored as the filer typed them, in their own record, never as a
boolean or a value they didn't send; a bad body names its key, never what was typed; a change
reopens a completed intake; each record dates only its own answers.
"""

import datetime
import json

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext

from apps.intake.models import (
    AFFAIRS_AMOUNT_CELLS,
    AFFAIRS_DATE_CELLS,
    AFFAIRS_SHAPED_CELLS,
    DebtorInfo,
    FinancialAffairsAnswers,
    IntakeSession,
    PropertyAffairsAnswers,
)
from apps.intake.tests.builders import answer_property_affairs


def _stored(session):
    return PropertyAffairsAnswers.objects.get(session=session).get_answers()


def _on(monkeypatch, day):
    monkeypatch.setattr("apps.districts.dated_tables._today", lambda: day)


def test_a_key_the_record_doesnt_ask_changes_nothing(filer):
    _, session = filer
    record = PropertyAffairsAnswers(session=session)
    with pytest.raises(KeyError, match="l2_answer"):
        record.merge({"l13_answer": "no", "l2_answer": "yes"})
    assert record.get_answers() == {}
    assert record.answered_on is None
    with pytest.raises(KeyError, match="l4_year"):
        record.merge({"l4_year": "2026"})


def test_a_null_removes_an_answer(filer):
    _, session = filer
    answer_property_affairs(session, l13_answer="yes", l13_rows=[{"name": "Jordan Lee"}])
    answer_property_affairs(session, l13_rows=[{"name": "Demo"}])
    assert _stored(session) == {"l13_answer": "yes", "l13_rows": [{"name": "Demo"}]}
    answer_property_affairs(session, l13_answer=None)
    assert _stored(session) == {"l13_rows": [{"name": "Demo"}]}


def test_answered_on_moves_only_when_answers_change(filer, monkeypatch):
    _, session = filer
    answer_property_affairs(session, l13_answer="no")
    _on(monkeypatch, datetime.date(2026, 10, 20))
    answer_property_affairs(session, l13_answer="no")
    record = PropertyAffairsAnswers.objects.get(session=session)
    assert record.answered_on == "2026-10-16"
    answer_property_affairs(session, l13_answer="yes")
    record = PropertyAffairsAnswers.objects.get(session=session)
    assert record.answered_on == "2026-10-20"


def test_the_two_records_share_their_ceilings():
    for name in ("TEXT_CEILING", "SHAPED_CEILING", "ROW_CEILING"):
        assert getattr(PropertyAffairsAnswers, name) == getattr(FinancialAffairsAnswers, name)


def _url(session):
    return f"/api/intake/sessions/{session.pk}/"


def _status(session):
    return IntakeSession.objects.get(pk=session.pk).status


def _complete(session):
    session.status = "completed"
    session.save()


def _patch(client, session, body):
    return client.patch(_url(session), {"property_affairs": body}, format="json")


def test_a_part_2_answer_saves_and_reads_back(filer):
    client, session = filer
    row = {
        "_key": "new-1",
        "description": "Watch",
        "name": "Jordan Lee",
        "date_1": "03/04/2026",
        "value_1": "700",
    }
    response = _patch(client, session, {"l13_answer": "yes", "l13_rows": [row]})
    assert response.status_code == 200
    reply = response.json()["property_affairs"]
    assert reply["l13_answer"] == "yes"
    assert reply["l13_rows"] == [
        {"description": "Watch", "name": "Jordan Lee", "date_1": "03/04/2026", "value_1": "700"}
    ]
    assert reply["answered_on"] == "2026-10-16"


@pytest.mark.parametrize("body", [{"l2_answer": "yes"}, {"l4_year": 2026}, {"fill_year": 2026}])
def test_a_part_1_key_sent_with_part_2_is_refused(filer, body):
    client, session = filer
    refused = _patch(client, session, body)
    assert refused.status_code == 400
    key = next(iter(body))
    assert refused.json()["property_affairs"][0] == f"Not a Form 107 line 13-28 answer: {key}."
    assert not PropertyAffairsAnswers.objects.filter(session=session).exists()


def test_an_echoed_answered_on_alone_saves_nothing_and_reopens_nothing(filer):
    client, session = filer
    _complete(session)
    response = _patch(client, session, {"answered_on": "2026-01-01"})
    assert response.status_code == 200
    assert response.json()["property_affairs"] == {"answered_on": None}
    assert _status(session) == "completed"
    assert not PropertyAffairsAnswers.objects.filter(session=session).exists()


def test_any_answer_reopens_a_completed_intake(filer):
    client, session = filer
    _complete(session)
    assert _patch(client, session, {"l13_answer": "no"}).status_code == 200
    assert _status(session) == "in_progress"


def test_still_have_takes_only_yes_or_no(filer):
    client, session = filer
    refused = _patch(client, session, {"l21_rows": [{"name": "Demo Bank", "still_have": "maybe"}]})
    assert refused.status_code == 400
    assert "l21_rows" in refused.json()["property_affairs"][0]
    assert "maybe" not in refused.content.decode()
    blank = _patch(client, session, {"l21_rows": [{"name": "Demo Bank", "still_have": ""}]})
    assert blank.status_code == 200
    assert _stored(session)["l21_rows"] == [{"name": "Demo Bank"}]
    no = _patch(client, session, {"l21_rows": [{"name": "Demo Bank", "still_have": "no"}]})
    assert no.status_code == 200
    assert _stored(session)["l21_rows"] == [{"name": "Demo Bank", "still_have": "no"}]


def test_a_connection_box_takes_only_yes(filer):
    client, session = filer
    refused = _patch(client, session, {"l27_llc": "no"})
    assert refused.status_code == 400
    assert refused.json()["property_affairs"][0] == "Check the answer for l27_llc."
    assert _patch(client, session, {"l27_llc": True}).status_code == 400
    assert _patch(client, session, {"l27_llc": "yes"}).status_code == 200
    assert _stored(session)["l27_llc"] == "yes"
    assert _patch(client, session, {"l27_llc": None}).status_code == 200
    assert "l27_llc" not in _stored(session)


def test_an_ein_equal_to_your_ssn_is_stored_as_typed(filer):
    client, session = filer
    DebtorInfo.objects.create(
        session=session,
        first_name="Demo",
        last_name="Filer",
        ssn="900-12-3456",  # IRS-reserved range: synthetic
        date_of_birth=datetime.date(1990, 1, 15),
        phone="312-555-0100",
        email="demo@example.com",
        street_address="123 Main St",
        city="Chicago",
        state="IL",
        zip_code="60601",
    )
    row = {"name": "Demo Rides", "ein": "90-0123456"}
    assert _patch(client, session, {"l27_rows": [row]}).status_code == 200
    assert _stored(session)["l27_rows"] == [row]


SHAPED_LIST_CELLS = [
    (key, cell)
    for key, cells in PropertyAffairsAnswers.LIST_CELLS.items()
    for cell in cells
    if cell in AFFAIRS_DATE_CELLS | AFFAIRS_AMOUNT_CELLS | AFFAIRS_SHAPED_CELLS
]


def test_shaped_cells_are_stored_as_typed(filer):
    client, session = filer
    ein = _patch(client, session, {"l27_rows": [{"name": "Demo", "ein": "12-345678"}]})
    assert ein.status_code == 200
    rows = [{"description": "Demo", "date_1": "13/40/2026", "value_1": "12.345"}]
    assert _patch(client, session, {"l13_rows": rows}).status_code == 200
    assert _stored(session)["l13_rows"] == rows


@pytest.mark.parametrize("key,cell", SHAPED_LIST_CELLS)
def test_a_shaped_cell_stops_at_32_characters(filer, key, cell):
    client, session = filer
    assert _patch(client, session, {key: [{cell: "1" * 32}]}).status_code == 200
    refused = _patch(client, session, {key: [{cell: "1" * 33}]})
    assert refused.status_code == 400
    assert key in refused.json()["property_affairs"][0]


def test_a_session_with_no_part_2_record_reads_unanswered(filer):
    client, session = filer
    response = client.get(_url(session))
    assert response.json()["property_affairs"] == {"answered_on": None}
    assert not PropertyAffairsAnswers.objects.filter(session=session).exists()


def test_the_record_rides_on_the_session_read(filer):
    client, session = filer
    _patch(client, session, {"l13_answer": "no"})
    with CaptureQueriesContext(connection) as queries:
        response = client.get(_url(session))
    assert response.json()["property_affairs"]["l13_answer"] == "no"
    # select_related joins it: no query of its own reads the record's table.
    assert [q for q in queries if 'FROM "property_affairs_answers"' in q["sql"]] == []


def test_each_record_stamps_only_its_own_answered_on(filer, monkeypatch):
    client, session = filer

    def read():
        body = client.get(_url(session)).json()
        return body["financial_affairs"], body["property_affairs"]

    _on(monkeypatch, datetime.date(2026, 10, 16))
    client.patch(_url(session), {"financial_affairs": {"l2_answer": "no"}}, format="json")
    _on(monkeypatch, datetime.date(2026, 10, 20))
    _patch(client, session, {"l13_answer": "no"})
    part_1, part_2 = read()
    assert part_1["answered_on"] == "2026-10-16"
    assert part_2["answered_on"] == "2026-10-20"

    _on(monkeypatch, datetime.date(2026, 10, 22))
    client.patch(_url(session), {"financial_affairs": {"l2_answer": "yes"}}, format="json")
    part_1, part_2 = read()
    assert part_1["answered_on"] == "2026-10-22"
    assert part_2["answered_on"] == "2026-10-20"

    client.patch(
        _url(session),
        {"financial_affairs": {"l4_answer": "yes", "l4_current_wages": "1200"}},
        format="json",
    )
    part_1, _ = read()
    year, stamped = part_1["l4_year"], part_1["answered_on"]
    _on(monkeypatch, datetime.date(2027, 1, 5))
    _patch(client, session, {"l13_answer": "yes"})
    part_1, part_2 = read()
    assert (part_1["l4_year"], part_1["answered_on"]) == (year, stamped)
    assert part_2["answered_on"] == "2027-01-05"

    _on(monkeypatch, datetime.date(2027, 1, 6))
    client.patch(_url(session), {"financial_affairs": {"l4_current_wages": None}}, format="json")
    part_1, part_2 = read()
    assert "l4_year" not in part_1
    assert part_2["l13_answer"] == "yes"
    assert part_2["answered_on"] == "2027-01-05"


def test_a_text_cell_stops_at_500(filer):
    client, session = filer
    assert _patch(client, session, {"l13_rows": [{"description": "D" * 500}]}).status_code == 200
    assert _patch(client, session, {"l13_rows": [{"description": "D" * 501}]}).status_code == 400


def test_a_list_stops_at_100_rows(filer):
    client, session = filer
    assert _patch(client, session, {"l28_rows": [{"name": "Demo"}] * 100}).status_code == 200
    assert _patch(client, session, {"l28_rows": [{"name": "Demo"}] * 101}).status_code == 400


def test_line_17_has_no_email_or_payer(filer):
    client, session = filer
    assert _patch(client, session, {"l17_rows": [{"email": "a@example.org"}]}).status_code == 400
    assert _patch(client, session, {"l17_rows": [{"payer": "Demo"}]}).status_code == 400
    both = {"email": "a@example.org", "payer": "Demo"}
    assert _patch(client, session, {"l16_rows": [both]}).status_code == 200


def test_only_the_browser_key_is_dropped(filer):
    client, session = filer
    kept = _patch(client, session, {"l28_rows": [{"_key": "new-1", "name": "Demo"}]})
    assert kept.status_code == 200
    assert _stored(session)["l28_rows"] == [{"name": "Demo"}]
    assert (
        _patch(client, session, {"l28_rows": [{"_picked": "x", "name": "Demo"}]}).status_code == 400
    )


@pytest.mark.parametrize(
    "body,typed",
    [
        ({"l13_answer": "maybe"}, "maybe"),
        ({"l13_answer": True}, None),
        ({"l13_rows": {}}, None),
        ({"l13_rows": ["x"]}, None),
        ({"l13_rows": [{"nmae": "Demo"}]}, "nmae"),
        ({"l13_rows": [{"paid": "5"}]}, None),
        ({"l20_rows": [{"savings": "no"}]}, None),
        ({"l26_rows": [{"status": "open"}]}, "open"),
        ({"l28_rows": [{"name": "\ud800"}]}, None),
    ],
    ids=[
        "yes_no_outside_its_set",
        "yes_no_boolean",
        "list_not_a_list",
        "row_not_an_object",
        "unknown_cell",
        "a_part_1_cell",
        "tick_not_yes",
        "status_outside_its_set",
        "lone_surrogate",
    ],
)
def test_a_bad_part_2_body_is_a_400_naming_the_key_not_the_value(filer, body, typed):
    client, session = filer
    # JSON text, which can carry the lone surrogate the test renderer can't encode.
    text = json.dumps({"property_affairs": body})
    refused = client.patch(_url(session), data=text, content_type="application/json")
    assert refused.status_code == 400
    assert next(iter(body)) in refused.json()["property_affairs"][0]
    if typed is not None:
        assert typed not in refused.content.decode()
    assert not PropertyAffairsAnswers.objects.filter(session=session).exists()


def test_a_save_replies_with_the_part_2_answers_it_just_stored(filer):
    # The wizard reads Review's "answered on" date from this reply, and an API client reads
    # the answers from it, so a reply read from before the save would report the earlier ones.
    # A first save replies correctly even without the cached record, so this saves twice.
    client, session = filer
    first = _patch(client, session, {"l13_answer": "no"})
    assert first.status_code == 200
    assert first.json()["property_affairs"]["l13_answer"] == "no"

    second = _patch(client, session, {"l13_answer": "yes"})

    assert second.status_code == 200
    assert second.json()["property_affairs"]["l13_answer"] == "yes"
