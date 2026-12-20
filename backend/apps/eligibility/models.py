"""Means test and eligibility models."""

import json

from django.db import models
from encrypted_model_fields.fields import (
    EncryptedCharField,
    EncryptedTextField,
)

from apps.intake.fields import EncryptedDecimalField

from .means_route import MEDIAN_TABLE, means_route  # noqa: F401 (MEDIAN_TABLE: seed_demo_data)


class MeansTest(models.Model):
    """Chapter 7 means test calculation (11 U.S.C. § 707(b))."""

    session = models.OneToOneField(
        "intake.IntakeSession", on_delete=models.CASCADE, related_name="means_test"
    )
    district = models.ForeignKey("districts.District", on_delete=models.PROTECT)

    # Inputs
    median_income_threshold = EncryptedDecimalField(
        max_digits=12, decimal_places=2, help_text="Median income for family size"
    )
    calculated_cmi = EncryptedDecimalField(
        max_digits=12, decimal_places=2, help_text="Current Monthly Income"
    )

    # Results
    outcome = EncryptedCharField(
        max_length=20,
        null=True,
        blank=True,
        help_text=(
            "at_or_below_median, cannot_work_out, no_presumption, presumption, not_consumer, "
            "veteran_exemption or military_exclusion; empty until worked out after 3h1."
        ),
    )

    # Encrypted calculation details to protect potential PII
    # Using EncryptedTextField as JSON storage since EncryptedJSONField is not available
    calculation_details = EncryptedTextField(
        default="{}", help_text="Full calculation breakdown (JSON)"
    )

    def get_calculation_details(self) -> dict:
        """
        Deserialize calculation_details from JSON string to dict.
        Returns empty dict if value is empty/blank.
        """
        if not self.calculation_details:
            return {}
        return json.loads(self.calculation_details)

    def set_calculation_details(self, data: dict) -> None:
        """
        Serialize dict to JSON string for calculation_details.
        Raises TypeError if data is not a dict.
        """
        if not isinstance(data, dict):
            raise TypeError("calculation_details must be a dictionary")
        self.calculation_details = json.dumps(data)

    calculated_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "means_tests"

    def __str__(self) -> str:
        return f"Means Test {self.id} - {self.outcome or 'not worked out yet'}"

    def calculate(self) -> str:
        """
        Calculate means test using 11 U.S.C. § 707(b) methodology.

        Returns:
            str: the outcome, one of at_or_below_median, cannot_work_out, no_presumption,
            presumption, not_consumer, veteran_exemption or military_exclusion. It is Form
            122A-1Supp's route in the form's order, then Form 122A-2's arithmetic, never a
            verdict.

        Raises:
            IncomeStepGap: The first gap the Income step leaves (3e1 spec §9.1), before any
                count is read, so no household is sized until the filer has answered it
            ValueError: If required intake data is missing
            NoTableInForce: If no median income table is in force on the fill date
            MeansTableKeyMissing: If a means-test table lacks a key the form's lines need
        """
        route = means_route(self.session, self.district)
        self.calculated_cmi = route.cmi
        self.median_income_threshold = route.median_income_threshold
        self.outcome = route.outcome
        self.set_calculation_details(route.details)

        return route.outcome
