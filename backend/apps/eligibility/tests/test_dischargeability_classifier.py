"""Tests for classify_debt."""

import pytest

from apps.eligibility.services.dischargeability_classifier import classify_debt


@pytest.mark.django_db
class TestClassifyDebt:
    def test_student_loan_non_dischargeable(self):
        debt = type("D", (), {"debt_type": "student_loan"})()
        result = classify_debt(debt)
        assert result["dischargeable"] is False
        assert "523" in result["reason"]

    def test_credit_card_dischargeable(self):
        debt = type("D", (), {"debt_type": "credit_card"})()
        result = classify_debt(debt)
        assert result["dischargeable"] is True

    def test_child_support_non_dischargeable(self):
        debt = type("D", (), {"debt_type": "child_support"})()
        result = classify_debt(debt)
        assert result["dischargeable"] is False

    def test_unknown_type_dischargeable(self):
        debt = type("D", (), {"debt_type": "medical"})()
        result = classify_debt(debt)
        assert result["dischargeable"] is True
