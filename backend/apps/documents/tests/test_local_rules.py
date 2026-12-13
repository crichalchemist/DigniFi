"""The no-AI reader's rules, on a synthetic corpus written apart from the spike's."""

import json
from pathlib import Path

import pytest

from apps.documents.services.local_reader.bill import read_bill
from apps.documents.services.local_reader.credit_report import read_credit_report
from apps.documents.services.local_reader.labels import plain_text
from apps.documents.services.local_reader.money import parse_money
from apps.documents.services.local_reader.paystub import read_paystub

CASES = Path(__file__).parent / "local_cases"


def _cases(name):
    return json.loads((CASES / name).read_text())


BILLS = _cases("bills.json")
STUBS = _cases("paystubs.json")
REPORTS = _cases("credit_reports.json")


def test_every_case_is_marked_synthetic():
    for case in BILLS + STUBS + REPORTS:
        assert "SYNTHETIC TEST DOCUMENT" in case["text"], case["name"]


@pytest.mark.parametrize("case", BILLS, ids=lambda c: c["name"])
def test_bill_cases(case):
    # As LocalReader.read gives it: opendataloader's markdown made plain first.
    assert read_bill(plain_text(case["text"])) == case["expect"]


@pytest.mark.parametrize("case", STUBS, ids=lambda c: c["name"])
def test_paystub_cases(case):
    assert read_paystub(case["text"]) == case["expect"]


@pytest.mark.parametrize("case", REPORTS, ids=lambda c: c["name"])
def test_credit_report_cases(case):
    fields, incomplete = read_credit_report(plain_text(case["text"]))
    assert fields == {"tradelines": case["expect"]["tradelines"]}
    assert incomplete is case["expect"]["incomplete"]


def test_a_dropped_leading_digit_leaves_the_amount_blank():
    for amount in ("$,034.81", "034.81"):
        fields = read_bill(f"Granite Peak Bank\nAmount due {amount}")
        assert "amount_owed" not in fields


def test_money_is_strict():
    from decimal import Decimal

    assert parse_money("$1,034.81") == Decimal("1034.81")
    assert parse_money("0.50") == Decimal("0.50")
    for bad in ("1,03.81", "1034.8", "1.034,81", "12", "$ 5.00", "1,0345.00", "-5.00"):
        assert parse_money(bad) is None, bad


def test_previous_balance_beside_amount_due_takes_amount_due():
    fields = read_bill("Lakeview Electric\nPrevious balance  $60.00\nAmount due  $142.37")
    assert fields["amount_owed"] == "142.37"


def test_minimum_payment_and_credit_limit_are_never_the_amount():
    text = (
        "Maple Ridge Bank\nMinimum payment due  $35.00\nCredit limit  $5,000.00\nPast due  $10.00"
    )
    assert "amount_owed" not in read_bill(text)


def test_two_disagreeing_amount_labels_leave_it_blank():
    assert "amount_owed" not in read_bill(
        "Maple Ridge Bank\nNew balance $400.00\nAmount due $25.00"
    )


def test_a_logo_only_header_invents_no_creditor():
    assert read_bill("[LOGO]\nStatement date 12/01/2026\nAmount due $5.00")["creditor_name"] == ""


def test_car_loan_wording_never_gives_auto_loan():
    kinds = {read_bill(c["text"])["creditor_type"] for c in BILLS}
    assert not kinds & {"auto_loan", "mortgage"}
    for case in REPORTS:
        for line in read_credit_report(case["text"])[0]["tradelines"]:
            assert line.get("account_type") not in ("auto_loan", "mortgage")


def test_a_half_parsed_report_block_is_dropped_and_marks_incomplete():
    text = "Creditor: Harborview Recovery Group\nAccount number: 90017733\n\nCreditor: Prairie State Water\nBalance: $48.60"
    fields, incomplete = read_credit_report(text)
    assert [t["creditor_name"] for t in fields["tradelines"]] == ["Prairie State Water"]
    assert incomplete is True


def test_a_paystub_reads_only_the_employer():
    for case in STUBS:
        assert set(read_paystub(case["text"])) == {"employer_name"}


def test_opendataloader_markdown_is_made_plain_before_the_rules_run():
    text = (
        "# Lakeshore Electric Cooperative\n## SYNTHETIC TEST DOCUMENT\n"
        "| Label | Value |\n|---|:---:|\n| **Amount due** | __$84.12__ |"
    )

    assert plain_text(text) == (
        "Lakeshore Electric Cooperative\nSYNTHETIC TEST DOCUMENT\n"
        "| Label | Value |\n| Amount due | $84.12 |"
    )


def test_a_heading_letterhead_is_the_creditor_without_its_hash():
    text = "# Lakeshore Electric Cooperative\n\nSYNTHETIC TEST DOCUMENT\nAmount due  $84.12"

    assert read_bill(plain_text(text))["creditor_name"] == "Lakeshore Electric Cooperative"
