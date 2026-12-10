"""Tests for intake models."""

import pytest
from django.contrib.auth import get_user_model

from apps.districts.models import District
from apps.intake.models import DebtInfo, IntakeSession

User = get_user_model()


@pytest.mark.django_db
class TestDebtInfoClassification:
    """Tests for Chapter 7 debt classification fields."""

    @pytest.fixture
    def user(self):
        """Create test user."""
        return User.objects.create_user(username="testuser", password="testpass123")

    @pytest.fixture
    def district(self):
        """Create test district."""
        return District.objects.create(
            code="ILND",
            name="Illinois Northern",
            state="IL",
            court_name="U.S. Bankruptcy Court ILND",
        )

    @pytest.fixture
    def session(self, user, district):
        """Create test intake session."""
        return IntakeSession.objects.create(user=user, district=district)

    def test_a_debt_incurred_over_time_keeps_its_range_of_dates(self, session):
        """The national instructions ask for the range of dates (3c2 R4)."""
        debt = DebtInfo.objects.create(
            session=session,
            creditor_name="Old Creditor",
            amount_owed=3000.00,
            debt_type="credit_card",
            date_incurred="2019–2025",
        )
        debt.refresh_from_db()

        assert debt.date_incurred == "2019–2025"

    def test_a_debt_shows_its_id_and_kind_but_never_the_creditor(self, session):
        """__str__ names the debt by id and kind, and never the creditor."""
        debt = DebtInfo.objects.create(
            session=session,
            creditor_name="Business Supplier",
            amount_owed=10000.00,
            debt_type="other",
        )

        assert str(debt) == f"DebtInfo {debt.pk} (Other Amount Owed)"
        assert "Business Supplier" not in str(debt)
