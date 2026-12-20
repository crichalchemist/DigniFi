"""Sessions shaped for each way the means test routes, shared by the route and gate tests."""

from datetime import date
from decimal import Decimal

from django.core.management import call_command

from apps.districts.models import District, Section104Amounts
from apps.intake.models import DebtorInfo, IncomeInfo, IntakeSession
from apps.intake.tests.builders import (
    answer_household,
    answer_means_test,
    answer_petition,
    finish_intake,
)

CASES = (
    "below_median",
    "not_consumer",
    "veteran_exemption",
    "military_exclusion",
    "open_on_debts",
    "no_122a2_table",
    "above_median",
    "worked_out",
)


def build_session(user, name: str) -> IntakeSession:
    """A completed-intake session shaped as `name` (one of CASES). Needs the root conftest's
    means_standards_2026 and section_104_2025 fixtures, except for no_122a2_table."""
    call_command("loaddata", "ilnd_2025_data", verbosity=0)
    district = District.objects.get(code="ilnd")
    session = IntakeSession.objects.create(user=user, district=district, status="completed")
    wages = "3000.00" if name == "below_median" else "9000.00"
    IncomeInfo.objects.create(
        session=session, marital_status="not_married", monthly_gross_wages=Decimal(wages)
    )
    answer_household(session)
    finish_intake(session)
    DebtorInfo.objects.create(
        session=session,
        first_name="Jane",
        last_name="Doe",
        middle_name="",
        ssn="900-12-3456",  # IRS-reserved range: synthetic
        date_of_birth=date(1990, 1, 15),
        phone="312-555-0100",
        email="jane.doe@example.com",
        street_address="123 Main St",
        city="Chicago",
        state="IL",
        zip_code="60601",
    )
    if name == "not_consumer":
        answer_petition(session, debt_nature="business")
    elif name == "veteran_exemption":
        answer_petition(session, disabled_veteran="yes", debts_on_duty="yes")
    elif name == "military_exclusion":
        answer_petition(
            session,
            disabled_veteran="no",
            reservist="yes",
            called_to_duty="yes",
            duty_category="1",
        )
    elif name == "open_on_debts":
        answer_petition(session, debt_nature=None)
    elif name == "worked_out":
        answer_means_test(session)
    elif name == "no_122a2_table":
        Section104Amounts.objects.all().delete()
    return session
