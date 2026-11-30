"""Form 107 lines 13 to 28 are the filer's own answers, in their own record (4g-i, D§3).

Business intent: lines 13-28 are stored as the filer typed them, in their own record, never as a
boolean or a value they didn't send; a bad body names its key, never what was typed; a change
reopens a completed intake; each record dates only its own answers.
"""

import datetime

import pytest

from apps.intake.models import FinancialAffairsAnswers, PropertyAffairsAnswers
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
