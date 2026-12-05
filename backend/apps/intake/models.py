"""Intake models for collecting bankruptcy petition data."""

import json
from collections.abc import Mapping
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any, ClassVar

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.db import models
from encrypted_model_fields.fields import (
    EncryptedBooleanField,
    EncryptedCharField,
    EncryptedTextField,
)

from apps.districts.dated_tables import fill_date

from .asset_lines import WHO
from .claims import PRIORITY_ANSWERS
from .fields import EncryptedDecimalField
from .household import ANSWER_KEYS, SPOUSE_KEY
from .income import ENTRY_AMOUNT_KEYS, ENTRY_KEYS, floored_net, has_entry_figures
from .means_test import ANSWER_KEYS as MEANS_ANSWER_KEYS
from .means_test import PER_DEBT_KEYS

YES_NO = ("yes", "no")
HOME_PAYMENT_LINES = ("first", "additional")
LEASE_KINDS = ("residential", "vehicle", "other_personal_property", "other")


class IntakeSession(models.Model):
    """Multi-step intake session tracking."""

    STATUS_CHOICES: ClassVar[list[tuple[str, str]]] = [
        ("started", "Started"),
        ("in_progress", "In Progress"),
        ("completed", "Completed"),
        ("abandoned", "Abandoned"),
    ]
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="intake_sessions",
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="started")
    current_step = models.IntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    district = models.ForeignKey("districts.District", on_delete=models.PROTECT)

    class Meta:
        db_table = "intake_sessions"
        ordering: ClassVar[list[str]] = ["-created_at"]

    def __str__(self) -> str:
        return f"Intake {self.id} - {self.user} ({self.status})"

    def reopen(self) -> None:
        """Set a completed intake back to in progress, because its intake data changed.

        The filer then presses Complete again, which re-runs the completion checks (spec
        §5.3). Form answers and the filing fee, exemptions and means-test pages are not
        intake data and never call this.

        The database decides, not this copy: an upload loads the session seconds before it
        reopens it, and the filer may have pressed Complete meanwhile. The copy is updated too,
        so a full save of it afterwards never writes a stale "completed" back.
        """
        reopened = IntakeSession.objects.filter(pk=self.pk, status="completed").update(
            status="in_progress"
        )
        if reopened or self.status == "completed":
            self.status = "in_progress"


class DebtorInfo(models.Model):
    """Personal information for debtor (PII encrypted)."""

    session = models.OneToOneField(
        IntakeSession, on_delete=models.CASCADE, related_name="debtor_info"
    )
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    middle_name = models.CharField(max_length=100, blank=True)
    ssn = EncryptedCharField(max_length=11)  # Encrypted!
    date_of_birth = models.DateField()
    phone = models.CharField(max_length=15)
    email = models.EmailField()
    # Address
    street_address = models.CharField(max_length=255)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=2)
    zip_code = models.CharField(max_length=10)
    # Not asked since forms step 3e1, and read by nothing. Kept until step 5 migrates DebtorInfo.
    household_size = models.PositiveIntegerField(default=1)
    filing_type = models.CharField(
        max_length=20,
        choices=[("individual", "Individual"), ("joint", "Joint")],
        default="individual",
    )

    class Meta:
        db_table = "debtor_info"

    def __str__(self):
        return f"Debtor: {self.first_name} {self.last_name} (Session: {self.session_id})"


class IncomeDetail(models.Model):
    """What the filer and the spouse each answer on the Income step beyond the ten (3e2 spec §4).

    Every column is encrypted and starts unanswered (null), so nothing counts as $0 or "no"
    until the filer says so. business_and_rental is JSON in the filer's order: null means
    unanswered and [] means none.
    """

    # The Income step's ten monthly amounts, by source (forms step 2 spec §5.5; 3e2 spec §4.1:
    # interest and dividends take the place of rental)
    SOURCE_FIELDS: ClassVar[tuple[str, ...]] = (
        "monthly_gross_wages",
        "monthly_overtime",
        "monthly_tips",
        "monthly_interest_and_dividends",
        "monthly_pension",
        "monthly_social_security",
        "monthly_unemployment",
        "monthly_child_support",
        "monthly_alimony",
        "monthly_other_income",
    )
    CURRENT_FIELDS: ClassVar[tuple[str, ...]] = (
        "current_monthly_gross_wages",
        "current_monthly_overtime",
        "current_monthly_tips",
        "current_monthly_interest_and_dividends",
        "current_monthly_pension",
        "current_monthly_social_security",
        "current_monthly_unemployment",
        "current_monthly_child_support",
        "current_monthly_alimony",
        "current_monthly_other_income",
    )
    DEDUCTION_FIELDS: ClassVar[tuple[str, ...]] = (
        "payroll_tax",
        "payroll_mandatory_retirement",
        "payroll_voluntary_retirement",
        "payroll_retirement_loan",
        "payroll_insurance",
        "payroll_support",
        "payroll_union_dues",
        "payroll_other",
    )

    monthly_interest_and_dividends = EncryptedDecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True
    )
    current_monthly_gross_wages = EncryptedDecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True
    )
    current_monthly_overtime = EncryptedDecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True
    )
    current_monthly_tips = EncryptedDecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True
    )
    current_monthly_interest_and_dividends = EncryptedDecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True
    )
    current_monthly_pension = EncryptedDecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True
    )
    current_monthly_social_security = EncryptedDecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True
    )
    current_monthly_unemployment = EncryptedDecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True
    )
    current_monthly_child_support = EncryptedDecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True
    )
    current_monthly_alimony = EncryptedDecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True
    )
    current_monthly_other_income = EncryptedDecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True
    )
    business_and_rental = EncryptedTextField(null=True, blank=True)
    # The id the next new entry gets. Ids are never reused.
    next_entry_id = models.PositiveIntegerField(default=1)
    income_now_different = EncryptedCharField(max_length=3, null=True, blank=True)
    assistance_answer = EncryptedCharField(max_length=3, null=True, blank=True)
    cash_assistance_kind = EncryptedCharField(max_length=100, blank=True, default="")
    noncash_assistance_kind = EncryptedCharField(max_length=100, blank=True, default="")
    cash_assistance_amount = EncryptedDecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True
    )
    noncash_assistance_value = EncryptedDecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True
    )
    payroll_tax = EncryptedDecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    payroll_mandatory_retirement = EncryptedDecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True
    )
    payroll_voluntary_retirement = EncryptedDecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True
    )
    payroll_retirement_loan = EncryptedDecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True
    )
    payroll_insurance = EncryptedDecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True
    )
    payroll_support = EncryptedDecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    payroll_union_dues = EncryptedDecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True
    )
    payroll_other = EncryptedDecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    payroll_other_specify = EncryptedCharField(max_length=100, blank=True, default="")

    class Meta:
        abstract = True

    def get_entries(self) -> list[dict] | None:
        """The stored list, or None while the filer hasn't answered."""
        if self.business_and_rental is None:
            return None
        return json.loads(self.business_and_rental)

    def store_entries(self, rows: list[dict] | None) -> list[dict] | None:
        """Store the list in the order sent and return it as stored. Doesn't save.

        An entry keeps its id when the stored list holds it and no earlier entry in this list
        kept it; every other entry gets next_entry_id, which then goes up by one. Each entry
        holds its id and the six answers, None for one it didn't send, the amounts as
        two-place strings. Storing None resets nothing.
        """
        if rows is None:
            self.business_and_rental = None
            return None
        stored_ids = {row["id"] for row in self.get_entries() or []}
        kept = set()
        saved = []
        for row in rows:
            entry_id = row.get("id")
            if entry_id in stored_ids and entry_id not in kept:
                kept.add(entry_id)
            else:
                entry_id = self.next_entry_id
                self.next_entry_id += 1
            entry = {"id": entry_id}
            for key in ENTRY_KEYS:
                value = row.get(key)
                if key in ENTRY_AMOUNT_KEYS and value is not None:
                    value = str(Decimal(value).quantize(Decimal("0.01")))
                entry[key] = value
            saved.append(entry)
        self.business_and_rental = json.dumps(saved)
        return saved


class IncomeInfo(IncomeDetail):
    """Income data for means test."""

    # Form 122A-1 line 1's four answers (3e1 spec §3.2). Null means unanswered; there is no fifth.
    MARITAL_ANSWERS: ClassVar[tuple[str, ...]] = (
        "not_married",
        "married_spouse_filing",
        "married_together",
        "married_separately",
    )

    session = models.OneToOneField(
        IntakeSession, on_delete=models.CASCADE, related_name="income_info"
    )
    # Line 1's answer, encrypted. The serializer takes only MARITAL_ANSWERS.
    marital_status = EncryptedCharField(max_length=30, null=True, blank=True)
    # The total the Income step saved before step 2. It is no longer written, and stays for
    # one release as the only record of what an earlier filer entered.
    monthly_income = EncryptedTextField(null=True, blank=True, help_text="6-month income array")
    # JSON text of the array, encrypted; get_monthly_income() parses it.
    # No default: an amount the filer never gave stays empty. A default of 0 would give
    # every earlier filer $0 income, and so a passed means test.
    monthly_gross_wages = EncryptedDecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
    )
    monthly_overtime = EncryptedDecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
    )
    monthly_tips = EncryptedDecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
    )
    monthly_rental_income = EncryptedDecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="After the property's costs",
    )
    monthly_pension = EncryptedDecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
    )
    monthly_social_security = EncryptedDecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
    )
    monthly_unemployment = EncryptedDecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
    )
    monthly_child_support = EncryptedDecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Child support received",
    )
    monthly_alimony = EncryptedDecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Alimony received",
    )
    monthly_other_income = EncryptedDecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
    )
    # The last day of the six-month window the figures cover (3e2 spec §4.4)
    income_period_end = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "income_info"

    def __str__(self) -> str:
        return f"IncomeInfo (Session: {self.session_id})"

    def get_monthly_income(self) -> list | None:
        """The old six-month total as the array it was saved as, or None."""
        if self.monthly_income is None:
            return None
        return json.loads(self.monthly_income)

    def calculate_total_monthly_income(self) -> float | None:
        """The ten monthly amounts added up, Social Security included, plus the floored
        business and rental nets of the averages.

        An amount left empty counts as zero once another one was given. None when the filer
        gave none of them and no entry has a figure, so a total saved before step 2 never
        reads as $0.
        """
        given = [
            getattr(self, field) for field in self.SOURCE_FIELDS if getattr(self, field) is not None
        ]
        entries = self.get_entries()
        if not given and not has_entry_figures(entries):
            return None
        total = sum(given, Decimal("0"))
        total += floored_net(entries, "business") + floored_net(entries, "rental")
        return float(total)


class Household(models.Model):
    """The filer's county and the people in their home or whom they support (3e1 spec §4.1).

    Both are encrypted. members is JSON in the filer's order, so no encrypted column is ever
    sorted. Null means unanswered; [] means the filer said no one.
    """

    session = models.OneToOneField(
        IntakeSession, on_delete=models.CASCADE, related_name="household"
    )
    county = EncryptedCharField(max_length=20, null=True, blank=True)
    members = EncryptedTextField(null=True, blank=True)
    # The id the next new row gets. Ids are never reused.
    next_member_id = models.PositiveIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "household"

    def __str__(self) -> str:
        return f"Household (Session: {self.session_id})"

    def get_members(self) -> list[dict] | None:
        """The stored list, or None while the filer hasn't answered."""
        if self.members is None:
            return None
        return json.loads(self.members)

    def store_members(self, rows: list[dict] | None) -> list[dict] | None:
        """Store the list in the order sent and return it as stored. Doesn't save.

        A row keeps its id when the stored list holds it and no earlier row in this list
        kept it; every other row gets next_member_id, which then goes up by one. Each row
        holds its id, the four answers, and spouse_is_dependent on the spouse's row only,
        with None for an answer the row didn't send. Storing None resets nothing.
        """
        if rows is None:
            self.members = None
            return None
        stored_ids = {row["id"] for row in self.get_members() or []}
        kept = set()
        saved = []
        for row in rows:
            member_id = row.get("id")
            if member_id in stored_ids and member_id not in kept:
                kept.add(member_id)
            else:
                member_id = self.next_member_id
                self.next_member_id += 1
            member = {"id": member_id, **{key: row.get(key) for key in ANSWER_KEYS}}
            if member["relationship"] == "spouse":
                member[SPOUSE_KEY] = row.get(SPOUSE_KEY)
            saved.append(member)
        self.members = json.dumps(saved)
        return saved


class SpouseIncome(IncomeDetail):
    """The spouse's monthly income by the filer's ten sources (3e1 spec §5.2).

    Asked of a filer who lives with their spouse. Encrypted from the start, and kept when the
    marriage answer changes.
    """

    session = models.OneToOneField(
        IntakeSession, on_delete=models.CASCADE, related_name="spouse_income"
    )
    # No default: an amount the filer never gave stays empty.
    monthly_gross_wages = EncryptedDecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True
    )
    monthly_overtime = EncryptedDecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    monthly_tips = EncryptedDecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    monthly_rental_income = EncryptedDecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="After the property's costs",
    )
    monthly_pension = EncryptedDecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    monthly_social_security = EncryptedDecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True
    )
    monthly_unemployment = EncryptedDecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True
    )
    monthly_child_support = EncryptedDecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Child support received",
    )
    monthly_alimony = EncryptedDecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Alimony received",
    )
    monthly_other_income = EncryptedDecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "spouse_income"

    def __str__(self) -> str:
        return f"SpouseIncome (Session: {self.session_id})"


class ExpenseInfo(models.Model):
    """Monthly expense data for means test calculation."""

    DATA_SOURCE_CHOICES: ClassVar[list[tuple[str, str]]] = [
        ("manual", "Manually Entered"),
        ("plaid", "Plaid API"),
        ("uploaded_document", "Uploaded Document"),
    ]

    AMOUNT_FIELDS: ClassVar[tuple[str, ...]] = (
        "rent_or_mortgage",
        "real_estate_taxes",
        "home_insurance",
        "home_maintenance",
        "hoa_dues",
        "electricity_heat_gas",
        "water_sewer_garbage",
        "phone_internet_cable",
        "utilities",
        "food_and_groceries",
        "childcare",
        "clothing",
        "personal_care",
        "medical_expenses",
        "vehicle_maintenance",
        "entertainment",
        "charitable_contributions",
        "life_insurance",
        "health_insurance",
        "vehicle_insurance",
        "insurance_not_deducted",
        "taxes_not_deducted",
        "child_support_paid",
        "support_others",
        "other_property_taxes",
        "other_property_insurance",
        "other_property_upkeep",
        "other_property_hoa_dues",
        "other_expenses",
    )
    # Retired columns: the payments come from the debts and leases that pay them (3c4). They
    # stay in the table, encrypted, and no total reads them.
    LEGACY_FIELDS: ClassVar[tuple[str, ...]] = ("vehicle_payment", "other_property_mortgages")
    SPECIFY_FIELDS: ClassVar[tuple[str, ...]] = (
        "utilities_specify",
        "insurance_specify",
        "taxes_specify",
        "support_others_specify",
        "other_expenses_specify",
    )

    session = models.OneToOneField(
        IntakeSession, on_delete=models.CASCADE, related_name="expense_info"
    )
    data_source = models.CharField(
        max_length=30,
        choices=DATA_SOURCE_CHOICES,
        default="manual",
        help_text="Source of expense data for audit trail",
    )

    # Housing expenses
    rent_or_mortgage = EncryptedDecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        help_text="Monthly housing payment",
    )
    utilities = EncryptedDecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        help_text="Schedule J line 6d, Utilities: Other",
    )
    home_maintenance = EncryptedDecimalField(
        max_digits=10, decimal_places=2, default=0, help_text="Repairs and upkeep"
    )

    # Transportation
    vehicle_payment = EncryptedDecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        help_text="Car loan or lease payment",
    )
    vehicle_insurance = EncryptedDecimalField(max_digits=10, decimal_places=2, default=0)
    vehicle_maintenance = EncryptedDecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        help_text="Gas, repairs, registration",
    )

    # Living expenses
    food_and_groceries = EncryptedDecimalField(max_digits=10, decimal_places=2, default=0)
    clothing = EncryptedDecimalField(max_digits=10, decimal_places=2, default=0)
    medical_expenses = EncryptedDecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        help_text="Out-of-pocket healthcare costs",
    )

    # Other recurring expenses
    childcare = EncryptedDecimalField(max_digits=10, decimal_places=2, default=0)
    child_support_paid = EncryptedDecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        help_text="Court-ordered support payments",
    )
    insurance_not_deducted = EncryptedDecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        help_text="Schedule J line 15d, Other insurance",
    )
    other_expenses = EncryptedDecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        help_text="Other necessary monthly expenses",
    )

    # Schedule J lines DigniFi never asked before 3e2: $0 when left empty
    real_estate_taxes = EncryptedDecimalField(max_digits=10, decimal_places=2, default=0)
    home_insurance = EncryptedDecimalField(max_digits=10, decimal_places=2, default=0)
    hoa_dues = EncryptedDecimalField(max_digits=10, decimal_places=2, default=0)
    personal_care = EncryptedDecimalField(max_digits=10, decimal_places=2, default=0)
    entertainment = EncryptedDecimalField(max_digits=10, decimal_places=2, default=0)
    charitable_contributions = EncryptedDecimalField(max_digits=10, decimal_places=2, default=0)
    taxes_not_deducted = EncryptedDecimalField(max_digits=10, decimal_places=2, default=0)
    support_others = EncryptedDecimalField(max_digits=10, decimal_places=2, default=0)
    other_property_mortgages = EncryptedDecimalField(max_digits=10, decimal_places=2, default=0)
    other_property_taxes = EncryptedDecimalField(max_digits=10, decimal_places=2, default=0)
    other_property_insurance = EncryptedDecimalField(max_digits=10, decimal_places=2, default=0)
    other_property_upkeep = EncryptedDecimalField(max_digits=10, decimal_places=2, default=0)
    other_property_hoa_dues = EncryptedDecimalField(max_digits=10, decimal_places=2, default=0)
    # Schedule J lines 6a-6c, 15a and 15b, split out of utilities (6d) and insurance_not_deducted
    # (15d) in 4c2, and the Specify texts of 6d and 15d
    electricity_heat_gas = EncryptedDecimalField(max_digits=10, decimal_places=2, default=0)
    water_sewer_garbage = EncryptedDecimalField(max_digits=10, decimal_places=2, default=0)
    phone_internet_cable = EncryptedDecimalField(max_digits=10, decimal_places=2, default=0)
    life_insurance = EncryptedDecimalField(max_digits=10, decimal_places=2, default=0)
    health_insurance = EncryptedDecimalField(max_digits=10, decimal_places=2, default=0)
    utilities_specify = EncryptedCharField(max_length=100, blank=True, default="")
    insurance_specify = EncryptedCharField(max_length=100, blank=True, default="")
    taxes_specify = EncryptedCharField(max_length=100, blank=True, default="")
    support_others_specify = EncryptedCharField(max_length=100, blank=True, default="")
    other_expenses_specify = EncryptedCharField(max_length=100, blank=True, default="")
    # Line 3: null until the filer answers
    expenses_include_others = EncryptedCharField(max_length=3, null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "expense_info"

    def __str__(self) -> str:
        total = self.calculate_total_monthly_expenses()
        return f"ExpenseInfo: ${total}/month (Session: {self.session_id})"

    def calculate_total_monthly_expenses(self) -> float:
        """Calculate total monthly expenses for means test."""
        # Decimal(...) because an unsaved default is the int 0.
        return float(sum(Decimal(getattr(self, f)) for f in self.AMOUNT_FIELDS))


class AssetInfo(models.Model):
    """Asset and property information (encrypted PII for account numbers)."""

    ASSET_TYPE_CHOICES: ClassVar[list[tuple[str, str]]] = [
        ("real_property", "Real Estate/Home"),
        ("vehicle", "Vehicle"),
        ("bank_account", "Bank Account"),
        ("retirement_account", "Retirement Account (401k, IRA)"),
        ("personal_property", "Personal Property (furniture, jewelry, collectibles)"),
        ("other", "Other Asset"),
    ]

    DATA_SOURCE_CHOICES: ClassVar[list[tuple[str, str]]] = [
        ("manual", "Manually Entered"),
        ("plaid", "Plaid API"),
        ("uploaded_document", "Uploaded Document"),
    ]

    session = models.ForeignKey(IntakeSession, on_delete=models.CASCADE, related_name="assets")
    asset_type = models.CharField(max_length=30, choices=ASSET_TYPE_CHOICES, null=True, blank=True)
    # The Schedule A/B line this row is on (3b spec §3.1). An old row has none.
    ab_line = EncryptedCharField(max_length=10, null=True, blank=True)
    # JSON: what the line asks beyond a description and a value (kind, who, percent, ...).
    details = EncryptedTextField(blank=True, default="{}")
    data_source = models.CharField(
        max_length=30,
        choices=DATA_SOURCE_CHOICES,
        default="manual",
        help_text="Source of asset data for audit trail",
    )

    # Asset description
    description = EncryptedCharField(
        max_length=255,
        blank=True,
        default="",
        help_text="Brief description (e.g., '2015 Honda Civic', '123 Main St')",
    )
    current_value = EncryptedDecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Current fair market value",
    )
    entire_value = EncryptedDecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Value of the entire property, when the filer owns a share",
    )
    amount_owed = EncryptedDecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        help_text="Outstanding loan or lien amount",
    )

    # For bank/financial accounts
    account_number = EncryptedCharField(
        max_length=50,
        blank=True,
        help_text="Last 4 digits or full account number (encrypted)",
    )
    financial_institution = EncryptedCharField(
        max_length=100, blank=True, default="", help_text="Bank or institution name"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "asset_info"

    def __str__(self) -> str:
        return f"Asset on line {self.ab_line} (Session: {self.session_id})"

    def get_details(self) -> dict:
        return json.loads(self.details)

    def set_details(self, value: dict) -> None:
        self.details = json.dumps(value)


class AssetLineAnswers(models.Model):
    """The filer's answers to Schedule A/B's Yes and No lines (3b spec §3.2).

    A JSON object of line key to "yes" or "no", encrypted. A key that is absent is unanswered.
    """

    session = models.OneToOneField(
        IntakeSession, on_delete=models.CASCADE, related_name="asset_lines"
    )
    answers = EncryptedTextField(default="{}")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "asset_line_answers"

    def __str__(self) -> str:
        return f"AssetLineAnswers (Session: {self.session_id})"

    def get_answers(self) -> dict:
        return json.loads(self.answers)

    def merge(self, sent: dict) -> None:
        """Set each sent answer; a null removes the key. Doesn't save."""
        answers = self.get_answers()
        for key, value in sent.items():
            if value is None:
                answers.pop(key, None)
            else:
                answers[key] = value
        self.answers = json.dumps(answers)


class ClaimAnswers(models.Model):
    """The filer's own answers to Schedules D, E/F, G and H beyond any one row (3c3 spec §7.1).

    A JSON object of key to answer, encrypted. A key that is absent is unanswered.
    """

    KEYS: ClassVar[tuple[str, ...]] = (
        "no_debts",
        "contracts_answer",
        "codebtors_answer",
        "community_lived",
        "community_spouse_lived_with",
        "community_state",
        "community_spouse_name",
        "community_spouse_street_address",
        "community_spouse_street_2",
        "community_spouse_city",
        "community_spouse_state",
        "community_spouse_zip_code",
        "community_spouse_outside_us",
        "line_4_both_confirmed",
    )
    TEXT_LIMITS: ClassVar[dict[str, int]] = {
        "community_state": 100,
        "community_spouse_name": 255,
        "community_spouse_street_address": 255,
        "community_spouse_street_2": 255,
        "community_spouse_city": 100,
        "community_spouse_state": 2,
        "community_spouse_zip_code": 10,
    }

    session = models.OneToOneField(
        IntakeSession, on_delete=models.CASCADE, related_name="claim_answers"
    )
    answers = EncryptedTextField(default="{}")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "claim_answers"

    def __str__(self) -> str:
        return f"ClaimAnswers (Session: {self.session_id})"

    def get_answers(self) -> dict:
        return json.loads(self.answers)

    def merge(self, sent: dict) -> None:
        """Set each sent answer; a null removes the key. Doesn't save."""
        answers = self.get_answers()
        for key, value in sent.items():
            if value is None:
                answers.pop(key, None)
            else:
                answers[key] = value
        self.answers = json.dumps(answers)


class PetitionAnswers(models.Model):
    """The filer's own answers to Form 101's and Form 121's questions (step 4 spec §7.1).

    A JSON object of key to answer, encrypted. A key that is absent is unanswered. Form 101's
    and Form 121's asked answers wherever they are asked, and Form 101A's landlord (`landlord_*`).
    """

    YES_NO_KEYS: ClassVar[tuple[str, ...]] = (
        "other_names_answer",
        "itin_answer",
        "other_ssn_answer",
        "mailing_answer",
        "prior_bankruptcy_answer",
        "pending_case_answer",
        "sole_proprietor_answer",
        "hazard_answer",
        "disabled_veteran",
        "debts_on_duty",
        "reservist",
        "called_to_duty",
        "rents_residence",
        "eviction_judgment",
        "aware_consequences",
        "aware_fraud",
        "paid_preparer",
    )
    CHOICE_KEYS: ClassVar[dict[str, tuple[str, ...]]] = {
        "venue_choice": ("lived_here", "other"),
        "business_kind": (
            "health_care",
            "single_asset",
            "stockbroker",
            "commodity_broker",
            "none",
        ),
        "debt_nature": ("consumer", "business", "neither"),
        "credit_counseling": (
            "certificate",
            "no_certificate",
            "exigent",
            "not_required",
            "not_yet",
        ),
        "not_required_reason": ("incapacity", "disability", "active_duty"),
        # "none": "None of these categories applies to me" (D9), which claims no exclusion
        "duty_category": ("1", "2", "3", "4", "none"),
    }
    LIST_KEYS: ClassVar[dict[str, tuple[str, ...]]] = {
        "other_names": ("first", "middle", "last"),
        "other_business_names": ("name",),
        "prior_cases": ("district", "filed_on", "case_number"),
        "pending_cases": ("debtor", "relationship", "district", "filed_on", "case_number"),
    }
    TEXT_KEYS: ClassVar[tuple[str, ...]] = (
        "name_suffix",
        "itin",
        "other_ssn",
        "ein",
        "mailing_street",
        "mailing_po_box",
        "mailing_city",
        "mailing_state",
        "mailing_zip",
        "venue_reason",
        "business_name",
        "business_street",
        "business_city",
        "business_state",
        "business_zip",
        "hazard_what",
        "hazard_why",
        "hazard_street",
        "hazard_city",
        "hazard_state",
        "hazard_zip",
        "debt_nature_text",
        "duty_released_on",
        "duty_ended_on",
        "landlord_name",
        "landlord_street",
        "landlord_city",
        "landlord_state",
        "landlord_zip",
        "exigent_text",
        "preparer_name",
    )
    KEYS: ClassVar[tuple[str, ...]] = (
        *TEXT_KEYS,
        *YES_NO_KEYS,
        *CHOICE_KEYS,
        *LIST_KEYS,
    )
    # Never read back: the serializer drops them and says only whether one is stored.
    SECRET_KEYS: ClassVar[tuple[str, ...]] = ("itin", "other_ssn")
    # The keys a {no, yes} radio prints: a stored stranger would make `_emit` raise
    # UnmappedChoice (a 422). Each is in YES_NO_KEYS, so the save's own guard
    # (`_petition_value_ok`) refuses any other value. prior_bankruptcy_answer also feeds 103B's
    # check_20. The four military questions print on Form 122A-1Supp's Part 2 (4d-R26).
    # paid_preparer prints on 106Dec's check1 and Form 107's check30 as a {no, yes} pair (4i-i).
    RADIO_KEYS: ClassVar[tuple[str, ...]] = (
        "prior_bankruptcy_answer",
        "pending_case_answer",
        "rents_residence",
        "hazard_answer",
        "aware_consequences",
        "aware_fraud",
        "paid_preparer",
        "disabled_veteran",
        "debts_on_duty",
        "reservist",
        "called_to_duty",
    )
    TEXT_CEILING: ClassVar[int] = 500
    ROW_CEILING: ClassVar[int] = 20
    LIST_CAPS: ClassVar[dict[str, int]] = {"other_names": 2, "other_business_names": 2}
    # Measured from Form 101's boxes at 6 pt by build_form_101.py, read from form_101.limits.json.
    TEXT_LIMITS: ClassVar[dict[str, int]]
    TEXT_LABELS: ClassVar[dict[str, str]]
    # Each row list's cells in plain words, from the same file, for the too-long lines.
    CELL_LABELS: ClassVar[dict[str, dict[str, str]]]

    session = models.OneToOneField(
        IntakeSession, on_delete=models.CASCADE, related_name="petition_answers"
    )
    answers = EncryptedTextField(default="{}")
    answered_on = EncryptedCharField(max_length=10, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "petition_answers"

    def __str__(self) -> str:
        return f"PetitionAnswers (Session: {self.session_id})"

    def get_answers(self) -> dict:
        return json.loads(self.answers)

    def merge(self, sent: Mapping[str, Any]) -> None:
        """Set each sent answer; a null removes the key, and the fill date is stamped when an
        answer changed (spec §7.1: the fill date of the last change).

        Every key is checked before any is set: an unknown key raises KeyError naming it.
        Doesn't save.
        """
        for key in sent:
            if key not in self.KEYS:
                raise KeyError(key)
        stored = self.get_answers()
        answers = dict(stored)
        for key, value in sent.items():
            if value is None:
                answers.pop(key, None)
            else:
                answers[key] = value
        if answers != stored:
            self.answers = json.dumps(answers)
            self.answered_on = fill_date().isoformat()


def _read_text_limits() -> dict:
    # Read unconditionally: a missing file fails at import, never as text with no caps. Form
    # 101's keys are capped by its own file and Form 101A's landlord keys by theirs (4b2-R1).
    directory = Path(settings.FORM_SCHEMAS_DIRECTORY)
    first = json.loads((directory / "form_101.limits.json").read_text())
    second = json.loads((directory / "form_101a.limits.json").read_text())
    if not second.get("limits") or not second.get("labels"):
        raise ImproperlyConfigured("form_101a.limits.json holds no landlord caps or labels")
    for part in ("limits", "labels"):
        for key in first.get(part, {}):
            if key in second[part]:
                raise ImproperlyConfigured(f"{key} has a {part[:-1]} in both limits files")
    return {
        "limits": {**first.get("limits", {}), **second.get("limits", {})},
        "labels": {**first.get("labels", {}), **second.get("labels", {})},
        "cell_labels": first["cell_labels"],
    }


_LIMITS = _read_text_limits()
PetitionAnswers.TEXT_LIMITS = _LIMITS.get("limits", {})
PetitionAnswers.TEXT_LABELS = _LIMITS.get("labels", {})
PetitionAnswers.CELL_LABELS = _LIMITS["cell_labels"]


class ScheduleIAnswers(models.Model):
    """The filer's own answers to Schedule I lines 1, 11 and 13 and Schedule J line 24 (4c).

    A JSON object of key to answer, encrypted. A key that is absent is unanswered. The spouse's
    line 1 answers carry the `spouse_` prefix and are asked under `married_together` only.
    None of them reaches CMI or the means test.
    """

    CHOICE_KEYS: ClassVar[dict[str, tuple[str, ...]]] = {
        "employment_status": ("employed", "not_employed"),
        "spouse_employment_status": ("employed", "not_employed"),
    }
    YES_NO_KEYS: ClassVar[tuple[str, ...]] = (
        "line_11_answer",
        "line_13_answer",
        "schedule_j_line_24_answer",
    )
    TEXT_KEYS: ClassVar[tuple[str, ...]] = (
        "occupation",
        "employer_name",
        "employer_street",
        "employer_street_2",
        "employer_city",
        "employer_state",
        "employer_zip",
        "time_employed",
        "spouse_occupation",
        "spouse_employer_name",
        "spouse_employer_street",
        "spouse_employer_street_2",
        "spouse_employer_city",
        "spouse_employer_state",
        "spouse_employer_zip",
        "spouse_time_employed",
        "line_11_text",
        "line_13_text",
        "schedule_j_line_24_text",
    )
    # A decimal string at or above 0 with at most two places, bounded for DecimalField(12, 2).
    AMOUNT_KEYS: ClassVar[tuple[str, ...]] = ("line_11_amount",)
    # Step 4 spec §7.2's order.
    KEYS: ClassVar[tuple[str, ...]] = (
        "employment_status",
        "occupation",
        "employer_name",
        "employer_street",
        "employer_street_2",
        "employer_city",
        "employer_state",
        "employer_zip",
        "time_employed",
        "spouse_employment_status",
        "spouse_occupation",
        "spouse_employer_name",
        "spouse_employer_street",
        "spouse_employer_street_2",
        "spouse_employer_city",
        "spouse_employer_state",
        "spouse_employer_zip",
        "spouse_time_employed",
        "line_11_answer",
        "line_11_text",
        "line_11_amount",
        "line_13_answer",
        "line_13_text",
        "schedule_j_line_24_answer",
        "schedule_j_line_24_text",
    )
    TEXT_CEILING: ClassVar[int] = 500
    # Measured from Schedule I's and J's boxes at 6 pt by build_schedule_i_limits.py, read from
    # schedule_i.limits.json.
    TEXT_LIMITS: ClassVar[dict[str, int]]
    TEXT_LABELS: ClassVar[dict[str, str]]

    session = models.OneToOneField(
        IntakeSession, on_delete=models.CASCADE, related_name="schedule_i_answers"
    )
    answers = EncryptedTextField(default="{}")
    answered_on = EncryptedCharField(max_length=10, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "schedule_i_answers"

    def __str__(self) -> str:
        return f"ScheduleIAnswers (Session: {self.session_id})"

    def get_answers(self) -> dict:
        return json.loads(self.answers)

    def merge(self, sent: Mapping[str, Any]) -> None:
        """Set each sent answer; a null removes the key, and the fill date is stamped when an
        answer changed.

        Every key is checked before any is set: an unknown key raises KeyError naming it.
        Doesn't save.
        """
        for key in sent:
            if key not in self.KEYS:
                raise KeyError(key)
        stored = self.get_answers()
        answers = dict(stored)
        for key, value in sent.items():
            if value is None:
                answers.pop(key, None)
            else:
                answers[key] = value
        if answers != stored:
            self.answers = json.dumps(answers)
            self.answered_on = fill_date().isoformat()


def _read_schedule_i_limits() -> dict:
    # Read unconditionally: a missing file fails at import, never as text with no caps.
    path = Path(settings.FORM_SCHEMAS_DIRECTORY) / "schedule_i.limits.json"
    read = json.loads(path.read_text())
    if not read.get("limits") or not read.get("labels"):
        raise ImproperlyConfigured("schedule_i.limits.json holds no caps or labels")
    for part in ("limits", "labels"):
        for key in read[part]:
            if key not in ScheduleIAnswers.TEXT_KEYS:
                raise ImproperlyConfigured(f"{key} in schedule_i.limits.json is no Schedule I text")
        for key in ScheduleIAnswers.TEXT_KEYS:
            if key not in read[part]:
                raise ImproperlyConfigured(f"{key} has no {part[:-1]} in schedule_i.limits.json")
    return read


_SCHEDULE_I_LIMITS = _read_schedule_i_limits()
ScheduleIAnswers.TEXT_LIMITS = _SCHEDULE_I_LIMITS["limits"]
ScheduleIAnswers.TEXT_LABELS = _SCHEDULE_I_LIMITS["labels"]


class IntentionAnswers(models.Model):
    """The filer's own answers to Form 108, Statement of Intention (4e, R-SHAPE).

    One encrypted JSON object: `secured` maps a confirmed secured debt's id (a string) to
    `{"intention", "explain"}`, and `leases` maps a lease's id to `{"assumed"}`. A key or an
    entry that is absent is unanswered. A save keeps only the ids still in scope (R-PRUNE), and
    readers ignore an id the session no longer has.
    """

    KEYS: ClassVar[tuple[str, ...]] = ("secured", "leases")
    # Form 108 Part 1's four choices in the form's order, then the app's own "I haven't decided
    # yet.", which prints blank.
    INTENTIONS: ClassVar[tuple[str, ...]] = (
        "surrender",
        "retain_redeem",
        "retain_reaffirm",
        "retain_explain",
        "undecided",
    )
    FORM_INTENTIONS: ClassVar[tuple[str, ...]] = INTENTIONS[:4]
    ASSUMED: ClassVar[tuple[str, ...]] = ("yes", "no", "undecided")
    TEXT_CEILING: ClassVar[int] = 500
    ROW_CEILING: ClassVar[int] = 100

    session = models.OneToOneField(
        IntakeSession, on_delete=models.CASCADE, related_name="intention_answers"
    )
    answers = EncryptedTextField(default="{}")
    answered_on = EncryptedCharField(max_length=10, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "intention_answers"

    def __str__(self) -> str:
        return f"IntentionAnswers (Session: {self.session_id})"

    def get_answers(self) -> dict:
        return json.loads(self.answers)

    def merge(self, sent: Mapping[str, Any], secured_ids: set[int], lease_ids: set[int]) -> None:
        """Replace each sent key's object whole (a null removes it), then drop every stored id
        outside the two sets; the fill date is stamped when the stored object changed.

        Every key is checked before any is set: an unknown key raises KeyError naming it.
        Doesn't save.
        """
        for key in sent:
            if key not in self.KEYS:
                raise KeyError(key)
        stored = self.get_answers()
        answers = dict(stored)
        for key, value in sent.items():
            if value is None:
                answers.pop(key, None)
            else:
                answers[key] = value
        # Ids are digit strings with no leading zero, so the string form of each pk matches.
        for key, ids in (("secured", secured_ids), ("leases", lease_ids)):
            if key in answers:
                in_scope = {str(pk) for pk in ids}
                answers[key] = {k: v for k, v in answers[key].items() if k in in_scope}
        if answers != stored:
            self.answers = json.dumps(answers)
            self.answered_on = fill_date().isoformat()


# Form 107's cell classes: one cell name, one class, on both of its records
# (FinancialAffairsAnswers for lines 1-12, PropertyAffairsAnswers for lines 13-28). Every other
# cell is text.
AFFAIRS_TICK_CELLS: frozenset[str] = frozenset(
    {
        "mortgage",
        "car",
        "credit_card",
        "loan",
        "vendors",
        "other",
        "repossessed",
        "foreclosed",
        "garnished",
        "attached",
        "checking",
        "savings",
        "money_market",
        "brokerage",
    }
)  # each "yes" or absent
AFFAIRS_YES_NO_CELLS: frozenset[str] = frozenset({"still_have"})  # "yes"/"no" or absent
AFFAIRS_STATUSES: tuple[str, ...] = ("pending", "on_appeal", "concluded")
AFFAIRS_AMOUNT_CELLS: frozenset[str] = frozenset(
    {"paid", "owed", "amount", "value", "value_1", "value_2", "amount_1", "amount_2", "balance"}
)
AFFAIRS_DATE_CELLS: frozenset[str] = frozenset({"from", "to", "date_1", "date_2", "date_3", "date"})
AFFAIRS_SHAPED_CELLS: frozenset[str] = frozenset({"state", "zip", "last_4", "ein"})


class FinancialAffairsAnswers(models.Model):
    """The filer's own answers to Form 107 lines 1 to 12, Statement of Financial Affairs (4f-i).

    One encrypted JSON object keyed by line (`KEYS`); a key that is absent is unanswered. Every
    value is a string the filer sent or a list of rows of strings, except `l4_year`, which the
    server stamps (R-4). Shapes (dates, amounts, last 4) are stored as typed and flagged by the
    gaps (B47). A save drops a picked debt's id once it names no confirmed debt of the session,
    keeping the row (R-9).
    """

    KEYS: ClassVar[tuple[str, ...]] = (
        "l2_answer",
        "l2_rows",
        "l4_answer",
        "l4_year",
        "l4_current_wages",
        "l4_current_business",
        "l4_last_wages",
        "l4_last_business",
        "l4_prior_wages",
        "l4_prior_business",
        "l5_answer",
        "l5_current_rows",
        "l5_last_rows",
        "l5_prior_rows",
        "l6_answer",
        "l6_branch",
        "l6_rows",
        "l7_answer",
        "l7_rows",
        "l8_answer",
        "l8_rows",
        "l9_answer",
        "l9_rows",
        "l10_answer",
        "l10_rows",
        "l11_answer",
        "l11_rows",
        "l12_answer",
        "l12_statement",
    )
    YES_NO_KEYS: ClassVar[tuple[str, ...]] = tuple(k for k in KEYS if k.endswith("_answer"))
    # Line 6 asks a different question for consumer debts than for business debts or neither.
    BRANCHES: ClassVar[tuple[str, ...]] = ("consumer", "other")
    L4_AMOUNT_KEYS: ClassVar[tuple[str, ...]] = tuple(
        k for k in KEYS if k.startswith(("l4_current_", "l4_last_", "l4_prior_"))
    )
    L5_LIST_KEYS: ClassVar[tuple[str, ...]] = ("l5_current_rows", "l5_last_rows", "l5_prior_rows")
    # The lists whose rows may name a debt the filer picked from Amounts Owed.
    PICKED_LIST_KEYS: ClassVar[tuple[str, ...]] = ("l6_rows", "l7_rows", "l8_rows")
    _PAYMENT_CELLS = (
        "debt_id",
        "name",
        "street",
        "street_2",
        "city",
        "state",
        "zip",
        "date_1",
        "date_2",
        "date_3",
        "paid",
        "owed",
    )
    _L5_CELLS = ("source", "amount")
    LIST_CELLS: ClassVar[dict[str, tuple[str, ...]]] = {
        "l2_rows": ("street", "street_2", "city", "state", "zip", "from", "to"),
        "l5_current_rows": _L5_CELLS,
        "l5_last_rows": _L5_CELLS,
        "l5_prior_rows": _L5_CELLS,
        "l6_rows": (
            *_PAYMENT_CELLS,
            "mortgage",
            "car",
            "credit_card",
            "loan",
            "vendors",
            "other",
            "other_text",
        ),
        "l7_rows": (*_PAYMENT_CELLS, "reason"),
        "l8_rows": (*_PAYMENT_CELLS, "reason"),
        "l9_rows": (
            "case_title",
            "case_number",
            "nature",
            "court_name",
            "court_street",
            "court_city",
            "court_state",
            "court_zip",
            "status",
        ),
        "l10_rows": (
            "name",
            "street",
            "street_2",
            "city",
            "state",
            "zip",
            "property",
            "date",
            "value",
            "repossessed",
            "foreclosed",
            "garnished",
            "attached",
        ),
        "l11_rows": (
            "name",
            "street",
            "street_2",
            "city",
            "state",
            "zip",
            "action",
            "date",
            "amount",
            "last_4",
        ),
        "l12_statement": ("text",),
    }
    # The cell classes are shared with lines 13-28's record (PropertyAffairsAnswers).
    TICK_CELLS: ClassVar[frozenset[str]] = AFFAIRS_TICK_CELLS
    STATUSES: ClassVar[tuple[str, ...]] = AFFAIRS_STATUSES
    AMOUNT_CELLS: ClassVar[frozenset[str]] = AFFAIRS_AMOUNT_CELLS
    DATE_CELLS: ClassVar[frozenset[str]] = AFFAIRS_DATE_CELLS
    SHAPED_CELLS: ClassVar[frozenset[str]] = AFFAIRS_SHAPED_CELLS
    TEXT_CEILING: ClassVar[int] = 500
    STATEMENT_CEILING: ClassVar[int] = 2000
    SHAPED_CEILING: ClassVar[int] = 32
    ROW_CEILING: ClassVar[int] = 100

    session = models.OneToOneField(
        IntakeSession, on_delete=models.CASCADE, related_name="financial_affairs"
    )
    answers = EncryptedTextField(default="{}")
    answered_on = EncryptedCharField(max_length=10, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "financial_affairs_answers"

    def __str__(self) -> str:
        return f"FinancialAffairsAnswers (Session: {self.session_id})"

    def get_answers(self) -> dict:
        return json.loads(self.answers)

    def merge(self, sent: Mapping[str, Any], confirmed_debt_ids: set[int], fill_year: int) -> None:
        """Replace each sent key whole (a null removes it), drop every picked debt id that names
        no confirmed debt of the session (R-9), then keep, stamp or remove the line 4 year label
        (R-4); the fill date is stamped when the stored object changed.

        Every key is checked before any is set: an unknown key raises KeyError naming it.
        Doesn't save.
        """
        for key in sent:
            if key not in self.KEYS:
                raise KeyError(key)
        stored = self.get_answers()
        answers = dict(stored)
        for key, value in sent.items():
            if value is None:
                answers.pop(key, None)
            else:
                answers[key] = value
        # Ids are digit strings with no leading zero, so the string form of each pk matches. Each
        # row is rebuilt, never changed in place, so `stored` still holds what was read.
        confirmed = {str(pk) for pk in confirmed_debt_ids}
        for key in self.PICKED_LIST_KEYS:
            if key in answers:
                answers[key] = [
                    {
                        cell: value
                        for cell, value in row.items()
                        if cell != "debt_id" or value in confirmed
                    }
                    for row in answers[key]
                ]
        # The year label stays with the amounts it labels, even ones kept under a No.
        if self._holds_an_amount(answers):
            answers.setdefault("l4_year", fill_year)
        else:
            answers.pop("l4_year", None)
        if answers != stored:
            self.answers = json.dumps(answers)
            self.answered_on = fill_date().isoformat()

    @classmethod
    def _holds_an_amount(cls, answers: Mapping[str, Any]) -> bool:
        def counts(value) -> bool:
            return isinstance(value, str) and bool(value.strip())

        if any(counts(answers.get(key)) for key in cls.L4_AMOUNT_KEYS):
            return True
        return any(
            counts(row.get("amount")) for key in cls.L5_LIST_KEYS for row in answers.get(key, [])
        )


class PropertyAffairsAnswers(models.Model):
    """The filer's own answers to Form 107 lines 13 to 28, Statement of Financial Affairs (4g-i).

    A sibling of FinancialAffairsAnswers: one encrypted JSON object keyed by line (`KEYS`); a key
    that is absent is unanswered. Every value is a string the filer sent or a list of rows of
    strings. Shapes (dates, amounts, last 4) are stored as typed and flagged by the gaps (B47).
    The class sets (ticks, statuses, amounts, dates, shaped cells) are shared with lines 1-12's
    record. It has no debt prune and no year label, and dates only its own answers.
    """

    KEYS: ClassVar[tuple[str, ...]] = (
        "l13_answer",
        "l13_rows",
        "l14_answer",
        "l14_rows",
        "l15_answer",
        "l15_rows",
        "l16_answer",
        "l16_rows",
        "l17_answer",
        "l17_rows",
        "l18_answer",
        "l18_rows",
        "l19_answer",
        "l19_rows",
        "l20_answer",
        "l20_rows",
        "l21_answer",
        "l21_rows",
        "l22_answer",
        "l22_rows",
        "l23_answer",
        "l23_rows",
        "l24_answer",
        "l24_rows",
        "l25_answer",
        "l25_rows",
        "l26_answer",
        "l26_rows",
        "l27_answer",
        "l27_sole_proprietor",
        "l27_llc",
        "l27_partner",
        "l27_officer",
        "l27_owner",
        "l27_rows",
        "l28_answer",
        "l28_rows",
    )
    YES_NO_KEYS: ClassVar[tuple[str, ...]] = tuple(k for k in KEYS if k.endswith("_answer"))
    # Line 27's form-wide connection boxes, each "yes" or absent (R-19).
    TICK_KEYS: ClassVar[tuple[str, ...]] = (
        "l27_sole_proprietor",
        "l27_llc",
        "l27_partner",
        "l27_officer",
        "l27_owner",
    )
    _ADDRESS_CELLS = ("street", "street_2", "city", "state", "zip")
    _ACCESS_CELLS = (
        "access_name",
        "access_street",
        "access_city",
        "access_state",
        "access_zip",
        "contents",
        "still_have",
    )
    _STORAGE_CELLS = (
        "site_name",
        "site_street",
        "site_street_2",
        "site_city",
        "site_state",
        "site_zip",
        "unit_name",
        "unit_street",
        "unit_city",
        "unit_state",
        "unit_zip",
        "law",
        "date",
    )
    LIST_CELLS: ClassVar[dict[str, tuple[str, ...]]] = {
        "l13_rows": (
            "description",
            "name",
            *_ADDRESS_CELLS,
            "relationship",
            "date_1",
            "value_1",
            "date_2",
            "value_2",
        ),
        "l14_rows": (
            "description",
            "name",
            *_ADDRESS_CELLS,
            "date_1",
            "value_1",
            "date_2",
            "value_2",
        ),
        "l15_rows": ("description", "insurance", "date", "value"),
        "l16_rows": (
            "name",
            *_ADDRESS_CELLS,
            "email",
            "description",
            "date_1",
            "amount_1",
            "date_2",
            "amount_2",
            "payer",
        ),
        "l17_rows": (
            "name",
            *_ADDRESS_CELLS,
            "description",
            "date_1",
            "amount_1",
            "date_2",
            "amount_2",
        ),
        "l18_rows": (
            "name",
            *_ADDRESS_CELLS,
            "relationship",
            "description",
            "exchange",
            "date",
        ),
        "l19_rows": ("trust", "description", "date"),
        "l20_rows": (
            "name",
            *_ADDRESS_CELLS,
            "last_4",
            "checking",
            "savings",
            "money_market",
            "brokerage",
            "other",
            "other_text",
            "date",
            "balance",
        ),
        "l21_rows": ("name", *_ADDRESS_CELLS, *_ACCESS_CELLS),
        "l22_rows": ("name", *_ADDRESS_CELLS, *_ACCESS_CELLS),
        "l23_rows": (
            "name",
            *_ADDRESS_CELLS,
            "where_street",
            "where_street_2",
            "where_city",
            "where_state",
            "where_zip",
            "description",
            "value",
        ),
        "l24_rows": _STORAGE_CELLS,
        "l25_rows": _STORAGE_CELLS,
        "l26_rows": (
            "case_title",
            "case_number",
            "nature",
            "court_name",
            "court_street",
            "court_city",
            "court_state",
            "court_zip",
            "status",
        ),
        "l27_rows": (
            "name",
            *_ADDRESS_CELLS,
            "nature",
            "ein",
            "accountant",
            "from",
            "to",
        ),
        "l28_rows": ("name", *_ADDRESS_CELLS, "date"),
    }
    TICK_CELLS: ClassVar[frozenset[str]] = AFFAIRS_TICK_CELLS
    YES_NO_CELLS: ClassVar[frozenset[str]] = AFFAIRS_YES_NO_CELLS
    STATUSES: ClassVar[tuple[str, ...]] = AFFAIRS_STATUSES
    AMOUNT_CELLS: ClassVar[frozenset[str]] = AFFAIRS_AMOUNT_CELLS
    DATE_CELLS: ClassVar[frozenset[str]] = AFFAIRS_DATE_CELLS
    SHAPED_CELLS: ClassVar[frozenset[str]] = AFFAIRS_SHAPED_CELLS
    TEXT_CEILING: ClassVar[int] = 500
    SHAPED_CEILING: ClassVar[int] = 32
    ROW_CEILING: ClassVar[int] = 100

    session = models.OneToOneField(
        IntakeSession, on_delete=models.CASCADE, related_name="property_affairs"
    )
    answers = EncryptedTextField(default="{}")
    answered_on = EncryptedCharField(max_length=10, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "property_affairs_answers"

    def __str__(self) -> str:
        return f"PropertyAffairsAnswers (Session: {self.session_id})"

    def get_answers(self) -> dict:
        return json.loads(self.answers)

    def merge(self, sent: Mapping[str, Any]) -> None:
        """Replace each sent key whole (a null removes it); the fill date is stamped when the
        stored object changed.

        Every key is checked before any is set: an unknown key raises KeyError naming it.
        Doesn't save.
        """
        for key in sent:
            if key not in self.KEYS:
                raise KeyError(key)
        stored = self.get_answers()
        answers = dict(stored)
        for key, value in sent.items():
            if value is None:
                answers.pop(key, None)
            else:
                answers[key] = value
        if answers != stored:
            self.answers = json.dumps(answers)
            self.answered_on = fill_date().isoformat()


class DebtInfoQuerySet(models.QuerySet):
    def confirmed(self):
        """The debts the filer has confirmed, without the drafts read from scanned documents.

        A scanned debt stays a draft until the filer presses Continue on the Amounts Owed step
        (`update_step` 7) (DIG-163).
        Every reader that feeds a form or the means test reads through this.
        """
        return self.filter(is_draft=False)


class DebtInfo(models.Model):
    """Creditor and amounts owed information (trauma-informed language)."""

    DEBT_TYPE_CHOICES: ClassVar[list[tuple[str, str]]] = [
        ("credit_card", "Credit Card"),
        ("medical", "Medical Bill"),
        ("personal_loan", "Personal Loan"),
        ("student_loan", "Student Loan"),
        ("auto_loan", "Auto Loan"),
        ("mortgage", "Mortgage/Home Loan"),
        ("utility", "Utility Bill"),
        ("other", "Other Amount Owed"),
    ]

    PRIORITY_CHOICES: ClassVar[list[tuple[str, str]]] = [
        ("unsecured", "Unsecured (Credit Card, Medical)"),
        ("secured", "Secured (Car Loan, Mortgage)"),
        ("priority", "Priority (Taxes, Child Support)"),
    ]

    DATA_SOURCE_CHOICES: ClassVar[list[tuple[str, str]]] = [
        ("manual", "Manually Entered"),
        ("credit_report", "Credit Report"),
        ("uploaded_document", "Uploaded Document"),
    ]

    session = models.ForeignKey(IntakeSession, on_delete=models.CASCADE, related_name="debts")
    data_source = models.CharField(
        max_length=30,
        choices=DATA_SOURCE_CHOICES,
        default="manual",
        help_text="Source of creditor data for audit trail",
    )

    # Creditor information
    # Draft until counsel rules on C-17 (DIG-280).
    creditor_name = EncryptedCharField(max_length=255, help_text="Name of creditor")
    debt_type = models.CharField(max_length=30, choices=DEBT_TYPE_CHOICES)
    priority_classification = models.CharField(
        max_length=30,
        choices=PRIORITY_CHOICES,
        default="unsecured",
        help_text="Legal classification for bankruptcy filing",
    )

    # Amount information (encrypted)
    account_number = EncryptedCharField(
        max_length=50,
        blank=True,
        help_text="Last 4 digits or full account number (encrypted)",
    )
    amount_owed = EncryptedDecimalField(
        max_digits=12,
        decimal_places=2,
        help_text="Current balance (trauma-informed: 'amount owed' vs 'debt')",
    )

    # Additional details
    monthly_payment = EncryptedDecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Minimum monthly payment if still paying",
    )
    is_in_collections = models.BooleanField(
        default=False, help_text="Has this account been sent to collections?"
    )
    notes = EncryptedTextField(blank=True, help_text="Additional context about this amount owed")

    # Chapter 7 classification fields
    consumer_business_classification = models.CharField(
        max_length=20,
        choices=[
            ("consumer", "Consumer Debt"),
            ("business", "Business Debt"),
        ],
        default="consumer",
        help_text="Consumer vs business classification for means test applicability (11 U.S.C. § 707(b))",
    )

    is_secured = models.BooleanField(
        default=False,
        help_text="Secured debts go on Schedule D; unsecured on Schedule E/F",
    )

    collateral_description = EncryptedTextField(
        blank=True,
        help_text="Description of collateral if secured debt (e.g., '2020 Honda Civic VIN: 12345')",
    )

    is_priority = models.BooleanField(
        default=False,
        help_text="Priority unsecured debts (e.g., taxes, child support) on Schedule E/F Part 1",
    )

    date_incurred = EncryptedTextField(
        null=True,
        blank=True,
        help_text="When debt was incurred",
    )

    is_draft = models.BooleanField(
        default=False,
        help_text="True for entries auto-created from scanned documents, pending user confirmation",
    )
    source_document = models.ForeignKey(
        "documents.UploadedDocument",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="draft_debts",
        help_text="Document scan that generated this entry",
    )

    is_dischargeable = models.BooleanField(default=True)
    adversary_proceeding_needed = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # The creditor's address (Schedules D and E/F), 3c3.
    street_address = EncryptedCharField(max_length=255, blank=True, default="")
    street_2 = EncryptedCharField(max_length=255, blank=True, default="")
    city = EncryptedCharField(max_length=100, blank=True, default="")
    state = EncryptedCharField(max_length=2, blank=True, default="")
    zip_code = EncryptedCharField(max_length=10, blank=True, default="")
    outside_us = EncryptedBooleanField(default=False)

    secured_by = models.ForeignKey(
        AssetInfo,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="secured_debts",
    )
    home_payment_line = EncryptedCharField(
        max_length=10,
        choices=[(v, v) for v in HOME_PAYMENT_LINES],
        null=True,
        blank=True,
    )
    collateral_who = EncryptedCharField(
        max_length=20, choices=[(v, v) for v in WHO], null=True, blank=True
    )
    offset_answer = EncryptedCharField(
        max_length=3, choices=[(v, v) for v in YES_NO], null=True, blank=True
    )
    community_debt = EncryptedCharField(
        max_length=3, choices=[("yes", "yes")], blank=True, default=""
    )
    priority_answer = EncryptedCharField(
        max_length=20, choices=[(v, v) for v in PRIORITY_ANSWERS], null=True, blank=True
    )
    priority_other = EncryptedTextField(null=True, blank=True)
    priority_amount = EncryptedDecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    nonpriority_amount = EncryptedDecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True
    )
    past_due_amount = EncryptedDecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    lien = EncryptedTextField(null=True, blank=True)
    claim_status = EncryptedTextField(null=True, blank=True)
    notice_parties = EncryptedTextField(null=True, blank=True)
    next_notice_party_id = models.PositiveIntegerField(default=1)

    objects = DebtInfoQuerySet.as_manager()

    LIEN_KINDS: ClassVar[tuple[str, ...]] = ("agreement", "statutory", "judgment", "other")
    CLAIM_STATUSES: ClassVar[tuple[str, ...]] = ("contingent", "unliquidated", "disputed")
    MAX_NOTICE_PARTIES = 10
    NOTICE_PARTY_KEYS: ClassVar[tuple[str, ...]] = (
        "name",
        "street_address",
        "street_2",
        "city",
        "state",
        "zip_code",
        "outside_us",
        "last_4",
    )
    # The JSON columns _save_rows_by_id stores with json.dumps.
    JSON_ANSWERS: ClassVar[tuple[str, ...]] = ("lien", "claim_status")
    # The longest range of dates the narrowest date box, Schedule D's, prints whole at 6 pt,
    # typed with a hyphen (3c3 R21).
    DATE_INCURRED_MAX_LENGTH = 15
    # The "Other. Specify" words of E/F Part 1's question (3d1 R2).
    PRIORITY_OTHER_MAX_LENGTH = 100

    class Meta:
        db_table = "debt_info"

    def __str__(self) -> str:
        return f"DebtInfo {self.pk} ({self.get_debt_type_display()}, {self.get_consumer_business_classification_display()})"

    def get_lien(self) -> dict | None:
        return None if self.lien is None else json.loads(self.lien)

    def get_claim_status(self) -> list[str] | None:
        return None if self.claim_status is None else json.loads(self.claim_status)

    def get_notice_parties(self) -> list[dict] | None:
        return None if self.notice_parties is None else json.loads(self.notice_parties)

    def store_notice_parties(self, rows: list[dict] | None) -> list[dict] | None:
        """Store the list in the order sent and return it as stored. Doesn't save.

        A row keeps its id when the stored list holds it and no earlier row in this list
        kept it; every other row gets next_notice_party_id, which then goes up by one.
        Storing None resets nothing.
        """
        if rows is None:
            self.notice_parties = None
            return None
        stored_ids = {row["id"] for row in self.get_notice_parties() or []}
        kept = set()
        saved = []
        for row in rows:
            party_id = row.get("id")
            if party_id in stored_ids and party_id not in kept:
                kept.add(party_id)
            else:
                party_id = self.next_notice_party_id
                self.next_notice_party_id += 1
            party = {"id": party_id}
            for key in self.NOTICE_PARTY_KEYS:
                missing = False if key == "outside_us" else ""
                value = row.get(key)
                party[key] = missing if value is None else value
            saved.append(party)
        self.notice_parties = json.dumps(saved)
        return saved


class FilingFee(models.Model):
    """
    How the filer will pay the filing fee (Form 101 line 8), Form 103A's payment schedule
    for a filer who pays in installments, and Form 103B's own questions 4, 5, 7, 9 and 17-19
    for a filer who asks for a waiver (3f spec §4, 4h). Every answer is encrypted; null means
    unanswered. The schedule and the tick lists are JSON text, read and written through
    get_json and set_json. It is not intake data: saving it never reopens a completed intake.
    """

    session = models.OneToOneField(
        IntakeSession, on_delete=models.CASCADE, related_name="filing_fee"
    )
    payment_choice = EncryptedCharField(max_length=20, null=True, blank=True)
    income_change_answer = EncryptedCharField(max_length=3, null=True, blank=True)
    income_change_explanation = EncryptedTextField(blank=True, default="")
    installments_explanation = EncryptedTextField(blank=True, default="")
    others_covered_answer = EncryptedCharField(max_length=3, null=True, blank=True)
    others_covered_who = EncryptedTextField(blank=True, default="")
    expense_change_answer = EncryptedCharField(max_length=3, null=True, blank=True)
    expense_change_explanation = EncryptedTextField(blank=True, default="")
    # Form 103A: one to four {amount, on} rows, null while unanswered.
    installments = EncryptedTextField(null=True, blank=True)
    # Form 103B lines 17, 18 and 19: the answer, who (ticks in the form's order), the
    # "Someone else" name and "How much" as typed ("" unanswered); line 19 also asks who paid.
    paid_anyone_answer = EncryptedCharField(max_length=3, null=True, blank=True)
    paid_whom = EncryptedTextField(null=True, blank=True)
    paid_other_name = EncryptedTextField(blank=True, default="")
    paid_amount = EncryptedCharField(max_length=16, blank=True, default="")
    promised_to_pay_answer = EncryptedCharField(max_length=3, null=True, blank=True)
    promised_whom = EncryptedTextField(null=True, blank=True)
    promised_other_name = EncryptedTextField(blank=True, default="")
    promised_amount = EncryptedCharField(max_length=16, blank=True, default="")
    someone_paid_answer = EncryptedCharField(max_length=3, null=True, blank=True)
    someone_paid_whom = EncryptedTextField(null=True, blank=True)
    someone_paid_other_name = EncryptedTextField(blank=True, default="")
    someone_paid_by = EncryptedTextField(null=True, blank=True)
    someone_paid_by_other_name = EncryptedTextField(blank=True, default="")
    someone_paid_amount = EncryptedCharField(max_length=16, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    PAYMENT_CHOICES: ClassVar[tuple[str, ...]] = ("pay_in_full", "installments", "waiver")
    # Form 103B lines 17-19's ticks, in the form's order.
    SERVICE_CHOICES: ClassVar[tuple[str, ...]] = ("attorney", "preparer", "someone_else")
    PAYER_CHOICES: ClassVar[tuple[str, ...]] = (
        "parent",
        "sibling",
        "friend",
        "clergy",
        "someone_else",
    )
    YES_NO_FIELDS: ClassVar[tuple[str, ...]] = (
        "income_change_answer",
        "others_covered_answer",
        "expense_change_answer",
    )
    JSON_FIELDS: ClassVar[tuple[str, ...]] = (
        "installments",
        "paid_whom",
        "promised_whom",
        "someone_paid_whom",
        "someone_paid_by",
    )
    # Measured against 103B's `4 type`, `5 Type`, `undefined_8`, `undefined_10`, `undefined_32`,
    # `undefined_34`, `paralegal or typing service` and `undefined_36` (PDFFormFiller.check of
    # digits at the smallest font, rounded down to a multiple of 10).
    TEXT_LIMITS: ClassVar[dict[str, int]] = {
        "income_change_explanation": 520,
        "installments_explanation": 520,
        "others_covered_who": 420,
        "expense_change_explanation": 420,
        "paid_other_name": 40,
        "promised_other_name": 40,
        "someone_paid_other_name": 20,
        "someone_paid_by_other_name": 20,
    }

    class Meta:
        db_table = "filing_fees"

    def __str__(self) -> str:
        return f"Filing fee (Session: {self.session_id})"

    def get_json(self, name: str) -> list | None:
        """The stored list of a JSON_FIELDS column, or None while unanswered."""
        value = getattr(self, name)
        if value is None:
            return None
        return json.loads(value)

    def set_json(self, name: str, value: list | None) -> None:
        """Store a JSON_FIELDS column's list, or None. Doesn't save."""
        setattr(self, name, None if value is None else json.dumps(value))


class ExemptionAnswers(models.Model):
    """
    The filer's own answers to Schedule C's line 1 (which exemptions they choose), line 3
    and line 3-1, and whether they claim none. Asked after Complete; not intake data, so a
    save never reopens a completed intake (3g spec §5.2). Every answer is encrypted; null
    means unanswered.
    """

    session = models.OneToOneField(
        IntakeSession, on_delete=models.CASCADE, related_name="exemption_answers"
    )
    line_1 = EncryptedCharField(max_length=20, null=True, blank=True)
    line_3 = EncryptedCharField(max_length=3, null=True, blank=True)
    line_3_1 = EncryptedCharField(max_length=3, null=True, blank=True)
    funds_available = EncryptedCharField(max_length=3, null=True, blank=True)
    no_claims = EncryptedBooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    LINE_1_ANSWERS: ClassVar[tuple[str, ...]] = ("state_and_federal", "federal")

    class Meta:
        db_table = "exemption_answers"

    def __str__(self) -> str:
        return f"Exemption answers (Session: {self.session_id})"


class ExemptionClaim(models.Model):
    """
    One exemption the filer claims on Schedule C: an item from their Schedule A/B, a law,
    and an amount. Asked after Complete; not intake data, so a save never reopens a
    completed intake (3g spec §5.2). Every answer is encrypted; null means unanswered.
    A claim stays when its property is removed. Rows are ordered in Python.
    """

    session = models.ForeignKey(
        IntakeSession, on_delete=models.CASCADE, related_name="exemption_claims"
    )
    asset = models.ForeignKey(
        AssetInfo,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="exemption_claims",
    )
    law = EncryptedCharField(max_length=40, null=True, blank=True)
    other_law = EncryptedTextField(blank=True, default="")
    amount_kind = EncryptedCharField(max_length=20, null=True, blank=True)
    amount = EncryptedDecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    short_description = EncryptedTextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    AMOUNT_KINDS: ClassVar[tuple[str, ...]] = ("dollars", "fair_market_value")

    class Meta:
        db_table = "exemption_claims"

    def __str__(self) -> str:
        return f"Exemption claim {self.pk} (Session: {self.session_id})"


class MeansTestAnswers(models.Model):
    """
    The filer's answers to the Form 122A-2 page, kept as one encrypted JSON document a
    session (a key from `means_test.ANSWER_KEYS` to its answer). Not intake data: a save
    never reopens a completed intake. A key absent or null reads as unanswered. The two
    counters give each spouse row an id that is never reused.
    """

    session = models.OneToOneField(
        IntakeSession, on_delete=models.CASCADE, related_name="means_test_answers"
    )
    answers = EncryptedTextField(default="{}")
    debts_answered_on = EncryptedCharField(max_length=10, null=True, blank=True)
    next_spouse_vehicle_id = models.PositiveIntegerField(default=1)
    next_spouse_loan_id = models.PositiveIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "means_test_answers"

    def __str__(self) -> str:
        return f"Means test answers (Session: {self.session_id})"

    def get_answers(self) -> dict:
        return json.loads(self.answers)

    def merge(self, sent: Mapping[str, Any]) -> None:
        """Each key sent replaces its stored value whole. Doesn't save.

        Every key is checked before any is changed; a key the page doesn't ask raises
        KeyError without naming it.
        """
        if any(key not in MEANS_ANSWER_KEYS for key in sent):
            raise KeyError("The Form 122A-2 page doesn't ask that.")
        stored = self.get_answers()
        stored.update(sent)
        self.answers = json.dumps(stored)

    def new_spouse_ref(self, list_key: str) -> str:
        """Return the next spouse row id for a list and advance its counter. Doesn't save."""
        if list_key == "spouse_vehicles":
            number = self.next_spouse_vehicle_id
            self.next_spouse_vehicle_id += 1
        elif list_key == "spouse_loans":
            number = self.next_spouse_loan_id
            self.next_spouse_loan_id += 1
        else:
            raise KeyError("The Form 122A-2 page doesn't ask that.")
        return f"spouse-{number}"

    def answered_on(self) -> date | None:
        if not self.debts_answered_on:
            return None
        return date.fromisoformat(self.debts_answered_on)


class SecuredDebtAnswers(models.Model):
    """
    One secured debt's Form 122A-2 answers (lines 33 and 34). Every answer is encrypted;
    null means unanswered. The answers go with the debt.
    """

    debt = models.OneToOneField(DebtInfo, on_delete=models.CASCADE, related_name="means_answers")
    payments_left = EncryptedCharField(max_length=10, null=True, blank=True)
    payment_changes = EncryptedCharField(max_length=3, null=True, blank=True)
    total_60_months = EncryptedDecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    taxes_or_insurance = EncryptedCharField(max_length=3, null=True, blank=True)
    necessary_for_support = EncryptedCharField(max_length=3, null=True, blank=True)
    cure = EncryptedDecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    ANSWER_FIELDS: ClassVar[tuple[str, ...]] = PER_DEBT_KEYS

    class Meta:
        db_table = "secured_debt_answers"

    def __str__(self) -> str:
        return f"Secured debt answers (Debt: {self.debt_id})"


class SOFAReport(models.Model):
    """Statement of Financial Affairs (Form 107) structured data, per session.

    Boolean flags gate conditional sections (drive PREDICATES in the fill engine).
    """

    session = models.OneToOneField(
        IntakeSession, on_delete=models.CASCADE, related_name="sofa_report"
    )
    has_prior_income = models.BooleanField(default=False)
    has_creditor_payments = models.BooleanField(default=False)
    has_business = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "sofa_reports"


class SOFAPriorIncome(models.Model):
    """A prior-year income row (Form 107 Q1/Q2)."""

    report = models.ForeignKey(SOFAReport, on_delete=models.CASCADE, related_name="prior_income")
    year = models.PositiveIntegerField()
    source = models.CharField(max_length=255, help_text="e.g. Wages, Operating a business")
    gross_amount = EncryptedDecimalField(max_digits=12, decimal_places=2)

    class Meta:
        db_table = "sofa_prior_income"
        ordering = ["-year"]


class SOFACreditorPayment(models.Model):
    """A payment-to-creditor row (Form 107 Q6/Q7)."""

    report = models.ForeignKey(
        SOFAReport, on_delete=models.CASCADE, related_name="creditor_payments"
    )
    creditor_name = models.CharField(max_length=255)
    total_paid = EncryptedDecimalField(max_digits=12, decimal_places=2)
    dates_of_payments = models.CharField(max_length=255, blank=True)

    class Meta:
        db_table = "sofa_creditor_payments"


class FormAnswer(models.Model):
    """Generic key/value answer store for the sparse long tail of form fields."""

    session = models.ForeignKey(
        IntakeSession, on_delete=models.CASCADE, related_name="form_answers"
    )
    form_type = models.CharField(max_length=20)
    field_key = models.CharField(max_length=100)
    value = models.TextField(blank=True)

    class Meta:
        db_table = "form_answers"
        unique_together = [["session", "form_type", "field_key"]]


class ExecutoryContract(models.Model):
    """Executory contract or unexpired lease (Schedule G)."""

    CONTRACT_TYPE_CHOICES = [
        ("lease", "Lease"),
        ("contract", "Executory Contract"),
        ("other", "Other"),
    ]

    session = models.ForeignKey(
        IntakeSession, on_delete=models.CASCADE, related_name="executory_contracts"
    )
    counterparty_name = EncryptedCharField(
        max_length=255, help_text="Name of other party to the contract or lease"
    )
    contract_type = models.CharField(max_length=20, choices=CONTRACT_TYPE_CHOICES, blank=True)
    description = EncryptedTextField(
        blank=True, help_text="Brief description of the contract or lease"
    )
    street_address = EncryptedCharField(max_length=255, blank=True, default="")
    street_2 = EncryptedCharField(max_length=255, blank=True, default="")
    city = EncryptedCharField(max_length=100, blank=True, default="")
    state = EncryptedCharField(max_length=2, blank=True, default="")
    zip_code = EncryptedCharField(max_length=10, blank=True, default="")
    outside_us = EncryptedBooleanField(default=False)
    lease_kind = EncryptedCharField(
        max_length=25, choices=[(v, v) for v in LEASE_KINDS], null=True, blank=True
    )
    monthly_payment = EncryptedDecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    vehicle_asset = models.ForeignKey(
        AssetInfo,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="vehicle_leases",
    )
    owed_debt = models.ForeignKey(
        DebtInfo,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="owing_contracts",
    )
    owes_now = EncryptedCharField(
        max_length=3, choices=[(v, v) for v in YES_NO], null=True, blank=True
    )

    LEASE_KINDS: ClassVar[tuple[str, ...]] = LEASE_KINDS

    class Meta:
        db_table = "executory_contracts"


class Codebtor(models.Model):
    """Codebtor information (Schedule H)."""

    RELATIONSHIP_CHOICES = [
        ("spouse", "Spouse"),
        ("former_spouse", "Former Spouse"),
        ("relative", "Relative"),
        ("friend", "Friend"),
        ("business_partner", "Business Partner"),
        ("other", "Other"),
    ]

    session = models.ForeignKey(IntakeSession, on_delete=models.CASCADE, related_name="codebtors")
    name = EncryptedCharField(max_length=255, help_text="Full name of codebtor")
    street_address = EncryptedCharField(max_length=255, blank=True)
    street_2 = EncryptedCharField(max_length=255, blank=True, default="")
    city = EncryptedCharField(max_length=100, blank=True)
    state = EncryptedCharField(max_length=2, blank=True)
    zip_code = EncryptedCharField(max_length=10, blank=True)
    outside_us = EncryptedBooleanField(default=False)
    relationship = EncryptedCharField(max_length=20, choices=RELATIONSHIP_CHOICES, blank=True)
    links = EncryptedTextField(default="[]")

    LINK_KINDS: ClassVar[tuple[str, ...]] = ("debt", "contract")
    JSON_ANSWERS: ClassVar[tuple[str, ...]] = ("links",)

    class Meta:
        db_table = "codebtors"

    def get_links(self) -> list[dict]:
        return json.loads(self.links)


class AdversaryProceeding(models.Model):
    PROCEEDING_TYPES = [
        ("student_loan", "Student Loan Discharge (§ 523(a)(8))"),
        ("other", "Other Non-Dischargeable Debt"),
    ]
    STATUS_CHOICES = [
        ("identified", "Identified"),
        ("filed", "Filed"),
        ("pending", "Pending"),
        ("granted", "Granted"),
        ("denied", "Denied"),
        ("settled", "Settled"),
    ]
    session = models.ForeignKey(
        "intake.IntakeSession", on_delete=models.CASCADE, related_name="adversary_proceedings"
    )
    debt = models.ForeignKey("intake.DebtInfo", on_delete=models.CASCADE, null=True, blank=True)
    proceeding_type = models.CharField(max_length=20, choices=PROCEEDING_TYPES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="identified")
    lender_name = models.CharField(max_length=255, blank=True)
    loan_amount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    loan_type = models.CharField(max_length=50, blank=True)
    hardship_narrative = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "adversary_proceedings"
