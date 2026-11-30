"""The filer's Form 107 line 13-28 answers name the people they paid, their accounts and their
businesses: they are stored as ciphertext from the first write (4g-i)."""

from django.db import connection

from apps.intake.tests.builders import answer_property_affairs

CIPHERTEXT = "gAAAAA"  # every Fernet token starts so


def test_part_2_answers_are_ciphertext_at_rest(filer):
    _, session = filer
    answer_property_affairs(
        session,
        l13_answer="yes",
        l13_rows=[{"name": "Jordan Lee", "date_1": "03/04/2026"}],
    )
    with connection.cursor() as cursor:
        cursor.execute("SELECT answers, answered_on FROM property_affairs_answers")
        answers, answered_on = cursor.fetchone()
    assert answers.startswith(CIPHERTEXT)
    assert answered_on.startswith(CIPHERTEXT)
    for column in (answers, answered_on):
        assert "Jordan Lee" not in column
        assert "2026-" not in column
