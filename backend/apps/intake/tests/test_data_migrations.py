"""The intake app's data migrations, run by Django's migration executor on prepared rows.

Business intent: a data migration rewrites what filers already saved. It must change exactly
the rows it names and nothing else, and undoing it must leave saved data as it is (spec §7.8).
"""

import datetime
import json
from decimal import Decimal

import pytest
from cryptography.fernet import Fernet
from django.apps import apps as django_apps
from django.core.exceptions import FieldDoesNotExist
from django.db import connection
from django.db.migrations.executor import MigrationExecutor

from apps.districts.models import District
from apps.forms.registry import packet
from apps.intake import models as intake_models
from apps.intake.models import IntakeSession as LiveIntakeSession
from apps.users.models import User

BEFORE_STEP_2 = [("intake", "0010_add_adversary_proceedings")]
BEFORE_BACKFILL = [("intake", "0011_assetinfo_personal_property")]
BACKFILL = [("intake", "0012_backfill_secured_debts")]
INCOME_COLUMNS = [("intake", "0013_incomeinfo_income_by_source")]
INCOME_SPLIT = [("intake", "0014_split_income_saved_as_zero")]
FEE_WAIVER_QUESTIONS = [("intake", "0015_feewaiverapplication_take_home_and_noncash")]
HOUSEHOLD = [("intake", "0016_household")]
MARRIAGE_ENCRYPTED = [("intake", "0017_incomeinfo_marital_status_encrypted")]
BEFORE_ENCRYPTION = [("intake", "0019_remove_incomeinfo_number_of_dependents")]
INCOME_ENCRYPTED = [("intake", "0022_incomeinfo_encrypt_swap")]
EXPENSES_ENCRYPTED = [("intake", "0025_expenseinfo_encrypt_swap")]
BEFORE = [("intake", "0027_expenseinfo_schedule_j_lines")]
SHIFT = [("intake", "0028_shift_current_step")]
INTENTION_ANSWERS = [("intake", "0048_intention_answers")]
PLANS_SHIFT = [("intake", "0049_shift_current_step_for_plans")]
LAST_FEW_YEARS_SHIFT = [("intake", "0051_shift_current_step_for_last_few_years")]
FINANCIAL_AFFAIRS_ANSWERS = [("intake", "0050_financial_affairs_answers")]
PROPERTY_AFFAIRS_ANSWERS = [("intake", "0052_property_affairs_answers")]
LAST_FEW_YEARS_2_SHIFT = [("intake", "0053_shift_current_step_for_last_few_years_2")]
FILING_FEE = [("intake", "0029_filingfee")]
WAIVER_CARRIED = [("intake", "0030_fee_waiver_applications_to_filing_fee")]
APPLICATION_DROPPED = [("intake", "0031_delete_feewaiverapplication")]
BEFORE_DROP = [
    ("intake", "0055_exemptionanswers_funds_available"),
    ("audit", "0003_fix_user_agent_default"),
]
TABLES_DROPPED = [
    ("intake", "0056_drop_form_answers_and_sofa_tables"),
    ("audit", "0003_fix_user_agent_default"),
]
INCOME_SOURCES = [
    "monthly_gross_wages",
    "monthly_overtime",
    "monthly_tips",
    "monthly_rental_income",
    "monthly_pension",
    "monthly_social_security",
    "monthly_unemployment",
    "monthly_child_support",
    "monthly_alimony",
    "monthly_other_income",
]


@pytest.fixture
def migrate(transactional_db):
    """Migrate the intake app to a migration and return the models as they were there.

    SQLite can't change a schema inside the test's transaction, hence transactional_db.
    Afterwards the database returns to the latest migrations for the tests that follow.
    """
    executor = MigrationExecutor(connection)

    def to(targets):
        executor.loader.build_graph()
        executor.migrate(targets)
        return executor.loader.project_state(targets).apps

    yield to
    executor.loader.build_graph()
    executor.migrate(executor.loader.graph.leaf_nodes())


def _session(apps):
    # The user and district tables are the same at every intake migration.
    user = User.objects.create_user(username="filer", password="pw")
    district = District.objects.create(
        code="ILND",
        name="Illinois Northern",
        state="IL",
        court_name="U.S. Bankruptcy Court ILND",
    )
    IntakeSession = apps.get_model("intake", "IntakeSession")
    return IntakeSession.objects.create(user_id=user.pk, district_id=district.pk)


def _debt(apps, session, creditor_name, debt_type, **fields):
    DebtInfo = apps.get_model("intake", "DebtInfo")
    return DebtInfo.objects.create(
        session_id=session.pk,
        creditor_name=creditor_name,
        debt_type=debt_type,
        amount_owed=Decimal("1000.00"),
        **fields,
    )


@pytest.mark.slow
def test_stored_car_loans_and_mortgages_become_secured_and_no_other_debt_changes(migrate):
    apps = migrate(BEFORE_BACKFILL)
    session = _session(apps)
    _debt(apps, session, "Ally Auto", "auto_loan", collateral_description="2019 Toyota Camry")
    _debt(apps, session, "Chase Home Lending", "mortgage")
    _debt(apps, session, "Visa", "credit_card")
    _debt(
        apps,
        session,
        "Couch Store",
        "personal_loan",
        is_secured=True,
        collateral_description="Living room set",
    )

    apps = migrate(BACKFILL)

    DebtInfo = apps.get_model("intake", "DebtInfo")
    stored = {
        d.creditor_name: (d.is_secured, d.collateral_description) for d in DebtInfo.objects.all()
    }
    assert stored == {
        "Ally Auto": (True, "2019 Toyota Camry"),
        "Chase Home Lending": (True, ""),
        "Visa": (False, ""),
        "Couch Store": (True, "Living room set"),
    }

    apps = migrate(BEFORE_BACKFILL)

    DebtInfo = apps.get_model("intake", "DebtInfo")
    assert DebtInfo.objects.get(creditor_name="Ally Auto").is_secured is True


@pytest.mark.slow
def test_stored_other_assets_stay_other_once_personal_property_exists(migrate):
    apps = migrate(BEFORE_STEP_2)
    AssetInfo = apps.get_model("intake", "AssetInfo")
    AssetInfo.objects.create(
        session_id=_session(apps).pk,
        asset_type="other",
        description="Living room furniture",
        current_value=Decimal("900.00"),
    )

    apps = migrate(BACKFILL)

    AssetInfo = apps.get_model("intake", "AssetInfo")
    assert AssetInfo.objects.get(description="Living room furniture").asset_type == "other"


def _income_rows(apps, saved_totals):
    """One session per saved six-month total, each holding only that total."""
    user = User.objects.create_user(username="filer", password="pw")
    district = District.objects.create(
        code="ILND",
        name="Illinois Northern",
        state="IL",
        court_name="U.S. Bankruptcy Court ILND",
    )
    IntakeSession = apps.get_model("intake", "IntakeSession")
    IncomeInfo = apps.get_model("intake", "IncomeInfo")
    for name, months in saved_totals.items():
        session = IntakeSession.objects.create(user_id=user.pk, district_id=district.pk)
        IncomeInfo.objects.create(session_id=session.pk, marital_status=name, monthly_income=months)


def _stored_income(apps):
    """Each row's saved total and the set of its ten amounts, keyed by the row's label."""
    IncomeInfo = apps.get_model("intake", "IncomeInfo")
    return {
        row.marital_status: (
            row.monthly_income,
            {getattr(row, field) for field in INCOME_SOURCES},
        )
        for row in IncomeInfo.objects.all()
    }


# Labelled through marital_status, which the migration doesn't read.
SAVED_TOTALS = {
    "above_zero": [3100, 3300, 3200, 3200, 3150, 3250],
    "zero": [0, 0, 0, 0, 0, 0],
    "no_months": [],
}
AFTER_THE_SPLIT = {
    "above_zero": (SAVED_TOTALS["above_zero"], {None}),
    "zero": (SAVED_TOTALS["zero"], {Decimal("0.00")}),
    "no_months": ([], {None}),
}


@pytest.mark.slow
def test_a_saved_total_above_zero_waits_for_the_filer_and_zero_becomes_ten_zeros(migrate):
    # Nothing recorded the amount from each source, so only a $0 total can be split without
    # the filer: every source was $0. Any other total is kept for the Income step to show.
    apps = migrate(BACKFILL)
    _income_rows(apps, SAVED_TOTALS)

    apps = migrate(INCOME_SPLIT)

    assert _stored_income(apps) == AFTER_THE_SPLIT

    apps = migrate(INCOME_COLUMNS)

    assert _stored_income(apps) == AFTER_THE_SPLIT


@pytest.mark.slow
def test_saved_fee_waiver_applications_leave_the_new_questions_unanswered(migrate):
    # A stored False would print a sworn "No" on Form 103B line 3, and a stored amount a
    # take-home figure nobody gave, so rows saved before the questions existed stay empty.
    apps = migrate(INCOME_SPLIT)
    FeeWaiverApplication = apps.get_model("intake", "FeeWaiverApplication")
    FeeWaiverApplication.objects.create(
        session_id=_session(apps).pk,
        household_size=3,
        monthly_income=Decimal("3200.00"),
        monthly_expenses=Decimal("2560.00"),
        receives_public_benefits=True,
    )

    apps = migrate(FEE_WAIVER_QUESTIONS)

    FeeWaiverApplication = apps.get_model("intake", "FeeWaiverApplication")
    fw = FeeWaiverApplication.objects.get()
    assert fw.monthly_take_home_pay is None
    assert fw.receives_noncash_assistance is None
    assert fw.benefit_types == []
    assert (fw.household_size, fw.monthly_income, fw.monthly_expenses) == (
        3,
        Decimal("3200.00"),
        Decimal("2560.00"),
    )
    assert fw.receives_public_benefits is True


def _stored_marriage(apps):
    """The one income row's raw marital_status column, and its wages as the model reads them."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT marital_status FROM income_info")
        [(raw,)] = cursor.fetchall()
    return raw, apps.get_model("intake", "IncomeInfo").objects.get().monthly_gross_wages


def _run_and_undo_the_marriage_migration(migrate):
    """An old tax status saved before 0017: the row after 0017, then after undoing it."""
    apps = migrate(HOUSEHOLD)
    apps.get_model("intake", "IncomeInfo").objects.create(
        session_id=_session(apps).pk,
        marital_status="married_joint",
        monthly_gross_wages=Decimal("3000.00"),
    )
    return _stored_marriage(migrate(MARRIAGE_ENCRYPTED)), _stored_marriage(migrate(HOUSEHOLD))


@pytest.mark.slow
def test_undoing_the_marriage_migration_restores_an_empty_column(migrate):
    # No tax status is a line 1 answer, so none carries over. Undone, the old column comes
    # back on a table with rows, empty in each, and the amounts are untouched both ways.
    after, undone = _run_and_undo_the_marriage_migration(migrate)
    assert after == (None, Decimal("3000.00"))
    assert undone == ("", Decimal("3000.00"))


@pytest.mark.postgres
@pytest.mark.skipif(
    connection.vendor != "postgresql",
    reason="needs Postgres: the undo on a real column type; CI runs it with config.settings.test_postgres",
)
def test_undoing_the_marriage_migration_restores_an_empty_column_on_postgres(migrate):
    after, undone = _run_and_undo_the_marriage_migration(migrate)
    assert (after, undone) == ((None, Decimal("3000.00")), ("", Decimal("3000.00")))
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT data_type, character_maximum_length FROM information_schema.columns"
            " WHERE table_name = 'income_info' AND column_name = 'marital_status'"
        )
        assert cursor.fetchone() == ("character varying", 30)


EXPENSE_AMOUNTS = [
    "rent_or_mortgage",
    "utilities",
    "home_maintenance",
    "vehicle_payment",
    "vehicle_insurance",
    "vehicle_maintenance",
    "food_and_groceries",
    "clothing",
    "medical_expenses",
    "childcare",
    "child_support_paid",
    "insurance_not_deducted",
    "other_expenses",
]


def _plaintext_rows(apps):
    """Four income rows, labelled through marital_status, and one expense row."""
    user = User.objects.create_user(username="filer", password="pw")
    district = District.objects.create(
        code="ILND",
        name="Illinois Northern",
        state="IL",
        court_name="U.S. Bankruptcy Court ILND",
    )
    IntakeSession = apps.get_model("intake", "IntakeSession")
    IncomeInfo = apps.get_model("intake", "IncomeInfo")
    ExpenseInfo = apps.get_model("intake", "ExpenseInfo")
    rows = {
        "months": {
            "monthly_gross_wages": Decimal("3000.00"),
            "monthly_overtime": None,
            "monthly_income": [3100, 3300, 3200, 3200, 3150, 3250],
        },
        "no_months": {"monthly_income": []},
        "none": {"monthly_income": None},
        "zero": dict.fromkeys(INCOME_SOURCES, Decimal("0.00")),
    }
    sessions = []
    for label, fields in rows.items():
        session = IntakeSession.objects.create(user_id=user.pk, district_id=district.pk)
        sessions.append(session)
        IncomeInfo.objects.create(session_id=session.pk, marital_status=label, **fields)
    ExpenseInfo.objects.create(
        session_id=sessions[0].pk,
        rent_or_mortgage=Decimal("1100.00"),
        utilities=Decimal("180.00"),
    )


def _values(apps):
    """Per label the ten amounts and the old total, plus the expense row's 13 amounts."""
    income = {}
    for row in apps.get_model("intake", "IncomeInfo").objects.all():
        months = row.monthly_income
        if isinstance(months, str):
            months = json.loads(months)
        income[row.marital_status] = (
            {field: getattr(row, field) for field in INCOME_SOURCES},
            months,
        )
    expense = apps.get_model("intake", "ExpenseInfo").objects.get()
    return income, {field: getattr(expense, field) for field in EXPENSE_AMOUNTS}


def _check_round_trip(before, after, undone):
    assert after == before and undone == before
    income, expenses = before
    assert income["months"][0]["monthly_overtime"] is None  # an empty amount stays empty, not 0
    assert income["no_months"][1] == []  # [] stays [], not NULL
    assert expenses["rent_or_mortgage"] == Decimal("1100.00")
    with connection.cursor() as cursor:  # NULL stays NULL, never the text 'null'
        cursor.execute("SELECT COUNT(*) FROM income_info WHERE monthly_income IS NULL")
        assert cursor.fetchone()[0] == 2  # "none" and "zero"


def _assert_ciphertext():
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT monthly_gross_wages, monthly_income FROM income_info"
            " WHERE monthly_gross_wages IS NOT NULL AND monthly_overtime IS NULL"
        )
        wages, months = cursor.fetchone()
        cursor.execute("SELECT rent_or_mortgage FROM expense_info")
        (rent,) = cursor.fetchone()
    assert all(v.startswith("gAAAAA") for v in (wages, months, rent))
    assert "3000.00" not in wages and "[3100, 3300" not in months and "1100.00" not in rent


def _check_ciphertext(migrate):
    apps = migrate(BEFORE_ENCRYPTION)
    _plaintext_rows(apps)
    migrate(EXPENSES_ENCRYPTED)
    _assert_ciphertext()


@pytest.mark.slow
def test_encrypting_income_and_expenses_keeps_every_saved_value_both_ways(migrate):
    # The stored columns are also Fernet ciphertext once encrypted, never the plaintext.
    apps = migrate(BEFORE_ENCRYPTION)
    _plaintext_rows(apps)
    before = _values(apps)
    after = _values(migrate(EXPENSES_ENCRYPTED))
    _assert_ciphertext()
    undone = _values(migrate(BEFORE_ENCRYPTION))
    _check_round_trip(before, after, undone)


def _undo_refuses_a_foreign_value(migrate, table, column, target):
    apps = migrate(BEFORE_ENCRYPTION)
    _plaintext_rows(apps)
    migrate(EXPENSES_ENCRYPTED)
    foreign = Fernet(Fernet.generate_key()).encrypt(b"3000.00").decode()  # another key
    with connection.cursor() as cursor:
        cursor.execute(f"SELECT id FROM {table} ORDER BY id LIMIT 1")
        (row_id,) = cursor.fetchone()
        cursor.execute(f"UPDATE {table} SET {column} = %s WHERE id = %s", [foreign, row_id])
    with pytest.raises(RuntimeError, match=rf"^{table} row {row_id} can't be read") as refused:
        migrate(target)
    assert "3000" not in str(refused.value) and foreign not in str(refused.value)


@pytest.mark.slow
@pytest.mark.parametrize(
    "table,column,target",
    [
        ("income_info", "monthly_gross_wages", BEFORE_ENCRYPTION),
        ("income_info", "monthly_income", BEFORE_ENCRYPTION),
        ("expense_info", "rent_or_mortgage", INCOME_ENCRYPTED),
    ],
)
def test_undoing_the_encryption_refuses_a_value_it_cannot_read_rather_than_lose_it(
    migrate, table, column, target
):
    _undo_refuses_a_foreign_value(migrate, table, column, target)


ON_POSTGRES = pytest.mark.skipif(
    connection.vendor != "postgresql",
    reason="needs Postgres: real column types; CI runs it with config.settings.test_postgres",
)


@pytest.mark.postgres
@ON_POSTGRES
def test_encrypting_income_and_expenses_keeps_every_saved_value_both_ways_on_postgres(migrate):
    def wages_type():
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT data_type FROM information_schema.columns"
                " WHERE table_name = 'income_info' AND column_name = 'monthly_gross_wages'"
            )
            return cursor.fetchone()[0]

    apps = migrate(BEFORE_ENCRYPTION)
    _plaintext_rows(apps)
    before = _values(apps)
    after = _values(migrate(EXPENSES_ENCRYPTED))
    assert wages_type() == "text"
    undone = _values(migrate(BEFORE_ENCRYPTION))
    assert wages_type() == "numeric"
    _check_round_trip(before, after, undone)


@pytest.mark.postgres
@ON_POSTGRES
def test_encrypted_income_and_expenses_are_ciphertext_in_the_table_on_postgres(migrate):
    _check_ciphertext(migrate)


@pytest.mark.postgres
@ON_POSTGRES
def test_undoing_the_encryption_refuses_a_value_it_cannot_read_on_postgres(migrate):
    _undo_refuses_a_foreign_value(migrate, "income_info", "monthly_gross_wages", BEFORE_ENCRYPTION)


INCOME_DETAIL = [("intake", "0026_income_detail")]


def _income_detail_round_trip(migrate):
    apps = migrate(EXPENSES_ENCRYPTED)
    session = _session(apps)
    apps.get_model("intake", "IncomeInfo").objects.create(
        session_id=session.pk,
        monthly_gross_wages=Decimal("3000.00"),
        monthly_rental_income=Decimal("900.00"),
    )
    apps.get_model("intake", "SpouseIncome").objects.create(
        session_id=session.pk, monthly_gross_wages=Decimal("1800.00")
    )

    def amounts(apps):
        income = apps.get_model("intake", "IncomeInfo").objects.get()
        spouse = apps.get_model("intake", "SpouseIncome").objects.get()
        return income, spouse

    apps = migrate(INCOME_DETAIL)
    income, spouse = amounts(apps)
    kept = (
        (income.monthly_gross_wages, income.monthly_rental_income, spouse.monthly_gross_wages),
        [
            (row.business_and_rental, row.income_now_different, row.next_entry_id)
            for row in (income, spouse)
        ],
        income.income_period_end,
    )
    income, spouse = amounts(migrate(EXPENSES_ENCRYPTED))
    undone = (
        income.monthly_gross_wages,
        income.monthly_rental_income,
        spouse.monthly_gross_wages,
    )
    return kept, undone


@pytest.mark.slow
def test_adding_the_income_detail_columns_keeps_saved_income_and_leaves_them_unanswered(migrate):
    kept, undone = _income_detail_round_trip(migrate)
    amounts = (Decimal("3000.00"), Decimal("900.00"), Decimal("1800.00"))
    assert kept == (amounts, [(None, None, 1), (None, None, 1)], None)
    assert undone == amounts


@pytest.mark.postgres
@ON_POSTGRES
def test_adding_the_income_detail_columns_keeps_saved_income_and_leaves_them_unanswered_on_postgres(
    migrate,
):
    kept, undone = _income_detail_round_trip(migrate)
    amounts = (Decimal("3000.00"), Decimal("900.00"), Decimal("1800.00"))
    assert kept == (amounts, [(None, None, 1), (None, None, 1)], None)
    assert undone == amounts


EXPENSE_LINES = [("intake", "0027_expenseinfo_schedule_j_lines")]
NEW_EXPENSE_AMOUNTS = [
    "real_estate_taxes",
    "home_insurance",
    "hoa_dues",
    "personal_care",
    "entertainment",
    "charitable_contributions",
    "taxes_not_deducted",
    "support_others",
    "other_property_mortgages",
    "other_property_taxes",
    "other_property_insurance",
    "other_property_upkeep",
    "other_property_hoa_dues",
]


def _schedule_j_lines_round_trip(migrate):
    apps = migrate(INCOME_DETAIL)
    session = _session(apps)
    apps.get_model("intake", "ExpenseInfo").objects.create(
        session_id=session.pk, rent_or_mortgage=Decimal("1100.00")
    )
    apps = migrate(EXPENSE_LINES)
    row = apps.get_model("intake", "ExpenseInfo").objects.get()
    kept = (
        row.rent_or_mortgage,
        [getattr(row, name) for name in NEW_EXPENSE_AMOUNTS],
        row.expenses_include_others,
        [row.taxes_specify, row.support_others_specify, row.other_expenses_specify],
    )
    undone = migrate(INCOME_DETAIL).get_model("intake", "ExpenseInfo").objects.get()
    return kept, undone.rent_or_mortgage


@pytest.mark.slow
def test_adding_the_schedule_j_lines_keeps_saved_expenses_and_leaves_line_3_unanswered(migrate):
    kept, undone = _schedule_j_lines_round_trip(migrate)
    assert kept == (Decimal("1100.00"), [0] * 13, None, ["", "", ""])
    assert undone == Decimal("1100.00")


@pytest.mark.postgres
@ON_POSTGRES
def test_adding_the_schedule_j_lines_keeps_saved_expenses_and_leaves_line_3_unanswered_on_postgres(
    migrate,
):
    kept, undone = _schedule_j_lines_round_trip(migrate)
    assert kept == (Decimal("1100.00"), [0] * 13, None, ["", "", ""])
    assert undone == Decimal("1100.00")


def _run_the_shift(migrate):
    apps = migrate(BEFORE)
    IntakeSession = apps.get_model("intake", "IntakeSession")
    first = _session(apps)
    rows = {
        step: IntakeSession.objects.create(
            user_id=first.user_id, district_id=first.district_id, current_step=step
        )
        for step in (1, 2, 3, 8, 0, 12)
    }
    apps = migrate(SHIFT)
    after = {
        step: apps.get_model("intake", "IntakeSession").objects.get(pk=row.pk).current_step
        for step, row in rows.items()
    }
    take_home = apps.get_model("intake", "IntakeSession").objects.create(
        user_id=first.user_id, district_id=first.district_id, current_step=3
    )
    apps = migrate(BEFORE)
    undone = {
        step: apps.get_model("intake", "IntakeSession").objects.get(pk=row.pk).current_step
        for step, row in rows.items()
    }
    return (
        after,
        undone,
        apps.get_model("intake", "IntakeSession").objects.get(pk=take_home.pk).current_step,
    )


def test_a_session_saved_before_take_home_pay_reopens_on_the_same_step(migrate):
    after, undone, take_home = _run_the_shift(migrate)
    assert after == {1: 1, 2: 2, 3: 4, 8: 9, 0: 0, 12: 12}
    assert undone == {1: 1, 2: 2, 3: 3, 8: 8, 0: 0, 12: 12}
    assert take_home == 3  # Take-home pay undone reads as the old Expenses


@pytest.mark.postgres
@ON_POSTGRES
def test_a_session_saved_before_take_home_pay_reopens_on_the_same_step_on_postgres(migrate):
    after, undone, take_home = _run_the_shift(migrate)
    assert after == {1: 1, 2: 2, 3: 4, 8: 9, 0: 0, 12: 12}
    assert undone == {1: 1, 2: 2, 3: 3, 8: 8, 0: 0, 12: 12}
    assert take_home == 3


def _run_the_plans_shift(migrate):
    """Sessions saved before Your Plans, read after 0049 and again after undoing it, and a
    session saved on Your Plans (step 9) after 0049, read after undoing it."""
    apps = migrate(INTENTION_ANSWERS)
    IntakeSession = apps.get_model("intake", "IntakeSession")
    first = _session(apps)
    rows = {
        step: IntakeSession.objects.create(
            user_id=first.user_id, district_id=first.district_id, current_step=step
        )
        for step in (1, 7, 8, 9, 0, 12)
    }
    apps = migrate(PLANS_SHIFT)
    after = {
        step: apps.get_model("intake", "IntakeSession").objects.get(pk=row.pk).current_step
        for step, row in rows.items()
    }
    on_plans = apps.get_model("intake", "IntakeSession").objects.create(
        user_id=first.user_id, district_id=first.district_id, current_step=9
    )
    apps = migrate(INTENTION_ANSWERS)
    undone = {
        step: apps.get_model("intake", "IntakeSession").objects.get(pk=row.pk).current_step
        for step, row in rows.items()
    }
    return (
        after,
        undone,
        apps.get_model("intake", "IntakeSession").objects.get(pk=on_plans.pk).current_step,
    )


def test_a_session_on_review_before_4e_opens_on_review_after(migrate):
    after, undone, on_plans = _run_the_plans_shift(migrate)
    assert after == {1: 1, 7: 7, 8: 8, 9: 10, 0: 0, 12: 12}
    assert undone == {1: 1, 7: 7, 8: 8, 9: 9, 0: 0, 12: 12}
    assert on_plans == 9  # Your Plans undone reads as the old Review, the step after it


@pytest.mark.postgres
@ON_POSTGRES
def test_a_session_on_review_before_4e_opens_on_review_after_on_postgres(migrate):
    after, undone, on_plans = _run_the_plans_shift(migrate)
    assert after == {1: 1, 7: 7, 8: 8, 9: 10, 0: 0, 12: 12}
    assert undone == {1: 1, 7: 7, 8: 8, 9: 9, 0: 0, 12: 12}
    assert on_plans == 9


def _run_the_last_few_years_shift(migrate):
    """Sessions saved before step 10, read after 0051 and again after undoing it, and a session
    saved on step 10 (The last few years, part 1) after 0051, read after undoing it."""
    apps = migrate(FINANCIAL_AFFAIRS_ANSWERS)
    IntakeSession = apps.get_model("intake", "IntakeSession")
    first = _session(apps)
    rows = {
        step: IntakeSession.objects.create(
            user_id=first.user_id, district_id=first.district_id, current_step=step
        )
        for step in (1, 9, 10, 12)
    }
    apps = migrate(LAST_FEW_YEARS_SHIFT)
    after = {
        step: apps.get_model("intake", "IntakeSession").objects.get(pk=row.pk).current_step
        for step, row in rows.items()
    }
    on_step_10 = apps.get_model("intake", "IntakeSession").objects.create(
        user_id=first.user_id, district_id=first.district_id, current_step=10
    )
    apps = migrate(FINANCIAL_AFFAIRS_ANSWERS)
    undone = {
        step: apps.get_model("intake", "IntakeSession").objects.get(pk=row.pk).current_step
        for step, row in rows.items()
    }
    return (
        after,
        undone,
        apps.get_model("intake", "IntakeSession").objects.get(pk=on_step_10.pk).current_step,
    )


def test_a_session_resting_on_review_opens_on_review_after_the_shift(migrate):
    after, undone, on_step_10 = _run_the_last_few_years_shift(migrate)
    assert after == {1: 1, 9: 9, 10: 11, 12: 12}
    assert undone == {1: 1, 9: 9, 10: 10, 12: 12}
    assert on_step_10 == 10  # step 10 undone reads as the old Review, the step after Your Plans


@pytest.mark.postgres
@ON_POSTGRES
def test_a_session_resting_on_review_opens_on_review_after_the_shift_on_postgres(migrate):
    after, undone, on_step_10 = _run_the_last_few_years_shift(migrate)
    assert after == {1: 1, 9: 9, 10: 11, 12: 12}
    assert undone == {1: 1, 9: 9, 10: 10, 12: 12}
    assert on_step_10 == 10


def _run_the_last_few_years_2_shift(migrate):
    """Sessions saved before step 11, read after 0053 and again after undoing it, and two sessions
    saved on the new Review after 0053: one read after undoing 0053, the other after
    undoing 0053 and then 0051."""
    apps = migrate(PROPERTY_AFFAIRS_ANSWERS)
    IntakeSession = apps.get_model("intake", "IntakeSession")
    first = _session(apps)
    rows = {
        step: IntakeSession.objects.create(
            user_id=first.user_id, district_id=first.district_id, current_step=step
        )
        for step in (3, 10, 11, 12)
    }
    apps = migrate(LAST_FEW_YEARS_2_SHIFT)
    IntakeSession = apps.get_model("intake", "IntakeSession")
    after = {step: IntakeSession.objects.get(pk=row.pk).current_step for step, row in rows.items()}
    on_review = [
        IntakeSession.objects.create(
            user_id=first.user_id, district_id=first.district_id, current_step=12
        )
        for _ in range(2)
    ]
    apps = migrate(PROPERTY_AFFAIRS_ANSWERS)
    IntakeSession = apps.get_model("intake", "IntakeSession")
    undone = {step: IntakeSession.objects.get(pk=row.pk).current_step for step, row in rows.items()}
    review_undone = IntakeSession.objects.get(pk=on_review[0].pk).current_step
    apps = migrate(FINANCIAL_AFFAIRS_ANSWERS)
    review_undone_twice = (
        apps.get_model("intake", "IntakeSession").objects.get(pk=on_review[1].pk).current_step
    )
    return after, undone, review_undone, review_undone_twice


def test_a_session_on_review_moves_to_the_new_review_step(migrate):
    after, undone, review_undone, review_undone_twice = _run_the_last_few_years_2_shift(migrate)
    # A 12 stored before 0053 (outside 1-11, none should exist) is left as is, and reads as Review;
    # undoing 0053 moves every 12 to 11
    assert after == {3: 3, 10: 10, 11: 12, 12: 12}
    assert undone == {3: 3, 10: 10, 11: 11, 12: 11}
    assert review_undone == 11  # Review undone reads as the old Review, the step after step 10
    # Undoing 0053 and then 0051 lands it on 10, the Review before step 10 joined (R-40)
    assert review_undone_twice == 10


@pytest.mark.postgres
@ON_POSTGRES
def test_a_session_on_review_moves_to_the_new_review_step_on_postgres(migrate):
    after, undone, review_undone, review_undone_twice = _run_the_last_few_years_2_shift(migrate)
    assert after == {3: 3, 10: 10, 11: 12, 12: 12}
    assert undone == {3: 3, 10: 10, 11: 11, 12: 11}
    assert review_undone == 11
    assert review_undone_twice == 10


def _filing_fee_round_trip(migrate):
    apps = migrate(SHIFT)
    session = _session(apps)
    apps = migrate(FILING_FEE)
    FilingFee = apps.get_model("intake", "FilingFee")
    FilingFee.objects.create(session_id=session.pk)
    row = FilingFee.objects.get()
    kept = (row.payment_choice, row.income_change_answer, row.installments_explanation)
    migrate(SHIFT)
    return kept, "filing_fees" in connection.introspection.table_names()


def test_the_filing_fee_record_starts_unanswered_and_undoing_it_drops_its_table(migrate):
    kept, table_left = _filing_fee_round_trip(migrate)
    assert kept == (None, None, "")
    assert table_left is False


@pytest.mark.postgres
@ON_POSTGRES
def test_the_filing_fee_record_starts_unanswered_and_undoing_it_drops_its_table_on_postgres(
    migrate,
):
    kept, table_left = _filing_fee_round_trip(migrate)
    assert kept == (None, None, "")
    assert table_left is False


def _applicants_before_the_drop(migrate):
    """Three sessions at 0029: one applied for the waiver, one applied and then chose
    installments on the filing-fee page, and one never applied."""
    apps = migrate(FILING_FEE)
    IntakeSession = apps.get_model("intake", "IntakeSession")
    applied = _session(apps)
    chose = IntakeSession.objects.create(user_id=applied.user_id, district_id=applied.district_id)
    never = IntakeSession.objects.create(user_id=applied.user_id, district_id=applied.district_id)
    FeeWaiverApplication = apps.get_model("intake", "FeeWaiverApplication")
    for session in (applied, chose):
        FeeWaiverApplication.objects.create(
            session_id=session.pk,
            household_size=3,
            monthly_take_home_pay=Decimal("2800.00"),
            receives_noncash_assistance=True,
            benefit_types=["SNAP (food stamps)"],
        )
    apps.get_model("intake", "FilingFee").objects.create(
        session_id=chose.pk, payment_choice="installments"
    )
    return applied.pk, chose.pk, never.pk


def _choices(apps):
    """Each stored line 8 answer by session, decrypted: payment_choice can't be filtered on."""
    return {
        f.session_id: f.payment_choice for f in apps.get_model("intake", "FilingFee").objects.all()
    }


def test_every_fee_waiver_applicant_keeps_the_waiver_and_103b_when_the_application_table_goes(
    migrate,
):
    # An applicant asked the court to waive the fee. Dropping the plaintext table must not
    # take that request out of the packet, and must not overwrite an answer the filer
    # already gave on the filing-fee page, or invent one for a filer who never applied.
    applied, chose, never = _applicants_before_the_drop(migrate)

    apps = migrate(APPLICATION_DROPPED)

    assert _choices(apps) == {applied: "waiver", chose: "installments"}
    assert "fee_waiver_applications" not in connection.introspection.table_names()
    with pytest.raises(LookupError):
        apps.get_model("intake", "FeeWaiverApplication")
    # The live packet reads tables later migrations add (Form 101A's applies() reads
    # petition_answers, 0044), so read it at the leaf, as the live models expect.
    migrate(MigrationExecutor(connection).loader.graph.leaf_nodes())
    packets = {pk: packet(LiveIntakeSession.objects.get(pk=pk)) for pk in (applied, chose, never)}
    assert ["form_103b" in packets[pk] for pk in (applied, chose, never)] == [True, False, False]


def test_the_carried_waiver_choice_is_ciphertext_in_the_table(migrate):
    # The migration writes through the encrypted field, so the answer is never plaintext
    # at rest (DIG-279), not even for one release.
    applied, _, _ = _applicants_before_the_drop(migrate)

    migrate(WAIVER_CARRIED)

    with connection.cursor() as cursor:
        cursor.execute("SELECT payment_choice FROM filing_fees WHERE session_id = %s", [applied])
        (raw,) = cursor.fetchone()
    assert raw.startswith("gAAAAA") and "waiver" not in raw


def _undo_the_drop(migrate):
    applied, chose, _ = _applicants_before_the_drop(migrate)
    migrate(APPLICATION_DROPPED)
    apps = migrate(FILING_FEE)
    applications = {
        fw.session_id: (
            fw.household_size,
            fw.monthly_take_home_pay,
            fw.receives_noncash_assistance,
            fw.benefit_types,
        )
        for fw in apps.get_model("intake", "FeeWaiverApplication").objects.all()
    }
    return (applied, chose), applications, _choices(apps)


def test_undoing_the_drop_gives_each_waiver_choice_a_bare_application(migrate):
    # Undone, a waiver filer's packet again holds 103B through an application, but the
    # typed answers are gone with the table: one person and nothing else, never a guess.
    # A filer who chose installments gets none, even though they once applied.
    (applied, chose), applications, choices = _undo_the_drop(migrate)
    assert applications == {applied: (1, None, None, [])}
    assert choices == {applied: "waiver", chose: "installments"}


@pytest.mark.postgres
@ON_POSTGRES
def test_dropping_and_restoring_the_application_table_keeps_each_waiver_choice_on_postgres(
    migrate,
):
    (applied, chose), applications, choices = _undo_the_drop(migrate)
    assert applications == {applied: (1, None, None, [])}
    assert choices == {applied: "waiver", chose: "installments"}
    assert "fee_waiver_applications" in connection.introspection.table_names()


ASSETS_ENCRYPTED = [("intake", "0034_assetinfo_encrypt_swap")]


def _stored_assets(apps):
    """The raw description and institution of the one asset row, and the row as the model reads it."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT description, financial_institution FROM asset_info")
        [raw] = cursor.fetchall()
    row = apps.get_model("intake", "AssetInfo").objects.get()
    return raw, row


def _run_and_undo_the_asset_encryption(migrate):
    apps = migrate(APPLICATION_DROPPED)
    apps.get_model("intake", "AssetInfo").objects.create(
        session_id=_session(apps).pk,
        asset_type="bank_account",
        description="Harborline checking",
        financial_institution="Harborline Bank",
        current_value=Decimal("412.00"),
    )
    return _stored_assets(migrate(ASSETS_ENCRYPTED)), _stored_assets(migrate(APPLICATION_DROPPED))


def _check_asset_round_trip(after, undone):
    raw_after, row = after
    assert row.description == "Harborline checking"
    assert row.financial_institution == "Harborline Bank"
    assert row.ab_line is None  # an old row is on no line, and nothing suggests one
    assert row.asset_type == "bank_account"
    assert row.current_value == Decimal("412.00")
    assert all(value.startswith("gAAAAA") for value in raw_after)
    assert not any("Harborline" in value for value in raw_after)
    raw_undone, old = undone
    assert raw_undone == ("Harborline checking", "Harborline Bank")
    assert (old.description, old.financial_institution) == raw_undone
    assert old.current_value == Decimal("412.00")


@pytest.mark.slow
def test_encrypting_asset_descriptions_keeps_every_saved_asset_both_ways(migrate):
    after, undone = _run_and_undo_the_asset_encryption(migrate)
    _check_asset_round_trip(after, undone)


@pytest.mark.slow
def test_undoing_the_asset_encryption_refuses_a_value_it_cannot_read_rather_than_lose_it(migrate):
    apps = migrate(APPLICATION_DROPPED)
    apps.get_model("intake", "AssetInfo").objects.create(
        session_id=_session(apps).pk,
        asset_type="bank_account",
        description="Harborline checking",
        current_value=Decimal("412.00"),
    )
    migrate(ASSETS_ENCRYPTED)
    foreign = Fernet(Fernet.generate_key()).encrypt(b"Harborline checking").decode()
    with connection.cursor() as cursor:
        cursor.execute("SELECT id FROM asset_info")
        (row_id,) = cursor.fetchone()
        cursor.execute("UPDATE asset_info SET description = %s WHERE id = %s", [foreign, row_id])
    with pytest.raises(RuntimeError, match=rf"^asset_info row {row_id} can't be read") as refused:
        migrate(APPLICATION_DROPPED)
    assert "Harborline" not in str(refused.value) and foreign not in str(refused.value)


@pytest.mark.postgres
@ON_POSTGRES
def test_encrypting_asset_descriptions_keeps_every_saved_asset_both_ways_on_postgres(migrate):
    def description_type():
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT data_type FROM information_schema.columns"
                " WHERE table_name = 'asset_info' AND column_name = 'description'"
            )
            return cursor.fetchone()[0]

    after, undone = _run_and_undo_the_asset_encryption(migrate)
    _check_asset_round_trip(after, undone)
    assert description_type() == "character varying"


def _undo_with_a_row_saved_after_3b(migrate):
    apps = migrate(ASSETS_ENCRYPTED)
    apps.get_model("intake", "AssetInfo").objects.create(
        session_id=_session(apps).pk,
        description="Harborline checking",
        ab_line="17",
        asset_type=None,
        current_value=None,
    )
    old = migrate(APPLICATION_DROPPED)
    return old.get_model("intake", "AssetInfo").objects.get()


@pytest.mark.slow
def test_undoing_the_asset_encryption_keeps_a_row_saved_after_3b_with_no_type_or_value(migrate):
    row = _undo_with_a_row_saved_after_3b(migrate)
    assert row.description == "Harborline checking"
    assert row.asset_type == ""
    assert row.current_value == Decimal("0")


@pytest.mark.postgres
@ON_POSTGRES
def test_undoing_the_asset_encryption_keeps_a_row_saved_after_3b_on_postgres(migrate):
    row = _undo_with_a_row_saved_after_3b(migrate)
    assert (row.asset_type, row.current_value) == ("", Decimal("0"))


BEFORE_CLAIMS = [("intake", "0035_assetlineanswers")]
CLAIMS_ENCRYPTED = [("intake", "0038_claims_encrypt_swap")]
CLAIMS_COLUMNS = {
    "debt_info": [
        "creditor_name",
        "monthly_payment",
        "notes",
        "collateral_description",
        "date_incurred",
    ],
    "executory_contracts": ["counterparty_name", "description"],
    "codebtors": ["name", "street_address", "city", "state", "zip_code", "relationship"],
}
CLAIMS_PLAINTEXTS = [
    "Prairie Card Services",
    "Opened in 2019",
    "2015 Honda Civic",
    "Lakeshore Medical",
    "Oak Street Apartments",
    "Apartment lease",
    "Sam Doe",
    "12 Elm St",
    "Chicago",
]


def _one_row_in_each_claims_table(apps):
    session_id = _session(apps).pk
    DebtInfo = apps.get_model("intake", "DebtInfo")
    first = DebtInfo.objects.create(
        session_id=session_id,
        creditor_name="Prairie Card Services",
        debt_type="credit_card",
        amount_owed=Decimal("1200.00"),
        monthly_payment=Decimal("75.00"),
        notes="Opened in 2019",
        collateral_description="2015 Honda Civic",
        date_incurred=datetime.date(2019, 5, 1),
    )
    second = DebtInfo.objects.create(
        session_id=session_id,
        creditor_name="Lakeshore Medical",
        debt_type="medical",
        amount_owed=Decimal("300.00"),
    )
    apps.get_model("intake", "ExecutoryContract").objects.create(
        session_id=session_id,
        counterparty_name="Oak Street Apartments",
        contract_type="lease",
        description="Apartment lease",
    )
    apps.get_model("intake", "Codebtor").objects.create(
        session_id=session_id,
        name="Sam Doe",
        street_address="12 Elm St",
        city="Chicago",
        state="IL",
        zip_code="60601",
        relationship="relative",
    )
    return first.pk, second.pk


def _raw_claims():
    raw = {}
    with connection.cursor() as cursor:
        for table, columns in CLAIMS_COLUMNS.items():
            cursor.execute(f"SELECT {', '.join(columns)} FROM {table} ORDER BY id")
            raw[table] = cursor.fetchall()
    return raw


def _check_claims_ciphertext(raw):
    for rows in raw.values():
        for row in rows:
            for value in row:
                if value is None:
                    continue
                assert str(value).startswith("gAAAAA")
                assert not any(text in str(value) for text in CLAIMS_PLAINTEXTS)


def _check_claims_undone(apps, first_pk, second_pk):
    raw = _raw_claims()
    first, second = raw["debt_info"]
    assert first[0] == "Prairie Card Services"
    assert tuple(first[2:4]) == ("Opened in 2019", "2015 Honda Civic")
    assert second[0] == "Lakeshore Medical"
    assert tuple(second[2:4]) == ("", "")
    assert [tuple(r) for r in raw["executory_contracts"]] == [
        ("Oak Street Apartments", "Apartment lease")
    ]
    assert [tuple(r) for r in raw["codebtors"]] == [
        ("Sam Doe", "12 Elm St", "Chicago", "IL", "60601", "relative")
    ]
    DebtInfo = apps.get_model("intake", "DebtInfo")
    one, two = DebtInfo.objects.get(pk=first_pk), DebtInfo.objects.get(pk=second_pk)
    assert (one.date_incurred, two.date_incurred) == (datetime.date(2019, 5, 1), None)
    assert (one.monthly_payment, two.monthly_payment) == (Decimal("75.00"), None)


def _run_the_claims_round_trip(migrate):
    apps = migrate(BEFORE_CLAIMS)
    first_pk, second_pk = _one_row_in_each_claims_table(apps)
    after = migrate(CLAIMS_ENCRYPTED)
    raw_after = _raw_claims()
    live = after.get_model("intake", "DebtInfo")
    assert live.objects.get(pk=first_pk).date_incurred == "2019-05-01"
    assert live.objects.get(pk=second_pk).date_incurred is None
    undone = migrate(BEFORE_CLAIMS)
    return raw_after, undone, first_pk, second_pk


@pytest.mark.slow
def test_encrypting_the_claims_columns_keeps_every_row_both_ways(migrate):
    raw_after, undone, first_pk, second_pk = _run_the_claims_round_trip(migrate)
    _check_claims_ciphertext(raw_after)
    _check_claims_undone(undone, first_pk, second_pk)


@pytest.mark.slow
def test_undoing_the_claims_encryption_returns_a_date_range_as_no_date(migrate):
    apps = migrate(BEFORE_CLAIMS)
    _session(apps)
    apps = migrate(CLAIMS_ENCRYPTED)
    session_id = apps.get_model("intake", "IntakeSession").objects.get().pk
    DebtInfo = apps.get_model("intake", "DebtInfo")
    ranged = DebtInfo.objects.create(
        session_id=session_id,
        creditor_name="A",
        debt_type="credit_card",
        amount_owed=Decimal("1.00"),
        date_incurred="Various 2019-2024",
    )
    single = DebtInfo.objects.create(
        session_id=session_id,
        creditor_name="B",
        debt_type="credit_card",
        amount_owed=Decimal("1.00"),
        date_incurred="2019-05-01",
    )
    old = migrate(BEFORE_CLAIMS).get_model("intake", "DebtInfo")
    assert old.objects.get(pk=ranged.pk).date_incurred is None
    assert old.objects.get(pk=single.pk).date_incurred == datetime.date(2019, 5, 1)


@pytest.mark.slow
@pytest.mark.parametrize(
    ("table", "column"),
    [
        ("debt_info", "creditor_name"),
        ("executory_contracts", "counterparty_name"),
        ("codebtors", "name"),
    ],
)
def test_undoing_the_claims_encryption_refuses_a_value_it_cannot_read_rather_than_lose_it(
    migrate, table, column
):
    apps = migrate(BEFORE_CLAIMS)
    _one_row_in_each_claims_table(apps)
    migrate(CLAIMS_ENCRYPTED)
    foreign = Fernet(Fernet.generate_key()).encrypt(b"Prairie Card Services").decode()
    with connection.cursor() as cursor:
        cursor.execute(f"SELECT id FROM {table} ORDER BY id")
        (row_id,) = cursor.fetchone()
        cursor.execute(f"UPDATE {table} SET {column} = %s WHERE id = %s", [foreign, row_id])
    with pytest.raises(RuntimeError, match=rf"^{table} row {row_id} can't be read") as refused:
        migrate(BEFORE_CLAIMS)
    assert "Prairie" not in str(refused.value) and foreign not in str(refused.value)


@pytest.mark.postgres
@ON_POSTGRES
def test_encrypting_the_claims_columns_keeps_every_row_both_ways_on_postgres(migrate):
    raw_after, undone, first_pk, second_pk = _run_the_claims_round_trip(migrate)
    _check_claims_ciphertext(raw_after)
    _check_claims_undone(undone, first_pk, second_pk)
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT data_type FROM information_schema.columns"
            " WHERE table_name = 'debt_info' AND column_name = 'creditor_name'"
        )
        assert cursor.fetchone()[0] == "character varying"


BEFORE_PRIORITY = [("intake", "0040_claims_questions")]
PRIORITY_ANSWERS_ADDED = [("intake", "0041_debt_priority_answers")]


@pytest.mark.slow
def test_debts_saved_before_3d_start_with_the_priority_question_unanswered(migrate):
    apps = migrate(BEFORE_PRIORITY)
    session = _session(apps)
    flagged = _debt(apps, session, "Demo Tax Office", "other", is_priority=True)
    labelled = _debt(
        apps, session, "Demo Loan Servicing", "student_loan", priority_classification="priority"
    )
    apps = migrate(PRIORITY_ANSWERS_ADDED)
    DebtInfo = apps.get_model("intake", "DebtInfo")
    for pk in (flagged.pk, labelled.pk):
        debt = DebtInfo.objects.get(pk=pk)
        assert debt.priority_answer is None
        assert debt.priority_other is None
        assert (debt.priority_amount, debt.nonpriority_amount, debt.past_due_amount) == (
            None,
            None,
            None,
        )


SPLIT_COLUMNS = [("intake", "0046_expenseinfo_split_utilities_and_insurance")]
COMBINED_LABELLED = [("intake", "0047_label_combined_expense_figures")]


def _combined_round_trip(migrate):
    """Six expense rows saved before the split, read after 0047 and again after undoing it.

    A: both figures, no words. B: both $0. C: a typed utilities text. D: insurance whose typed
    text equals the migration's words. E: unreadable utilities (the encrypted empty text copied
    into the amount column, which reads back as None; any other text would raise). F: a
    utilities figure beside a rent column nothing here can read (another key's ciphertext),
    which the migration must not load.
    """
    apps = migrate(SPLIT_COLUMNS)
    user = User.objects.create_user(username="filer", password="pw")
    district = District.objects.create(
        code="ILND",
        name="Illinois Northern",
        state="IL",
        court_name="U.S. Bankruptcy Court ILND",
    )
    IntakeSession = apps.get_model("intake", "IntakeSession")
    ExpenseInfo = apps.get_model("intake", "ExpenseInfo")
    rows = {}
    for name, fields in {
        "A": {"utilities": Decimal("180.00"), "insurance_not_deducted": Decimal("120.00")},
        "B": {},
        "C": {"utilities": Decimal("50.00"), "utilities_specify": "Propane"},
        "D": {
            "insurance_not_deducted": Decimal("30.00"),
            "insurance_specify": "Insurance (combined)",
        },
        "E": {"insurance_specify": "Demo words"},
        "F": {"utilities": Decimal("40.00")},
    }.items():
        session = IntakeSession.objects.create(user_id=user.pk, district_id=district.pk)
        rows[name] = ExpenseInfo.objects.create(session_id=session.pk, **fields).pk
    foreign = Fernet(Fernet.generate_key()).encrypt(b"3000.00").decode()
    with connection.cursor() as cursor:
        cursor.execute(
            "UPDATE expense_info SET utilities = utilities_specify WHERE id = %s", [rows["E"]]
        )
        cursor.execute(
            "UPDATE expense_info SET rent_or_mortgage = %s WHERE id = %s", [foreign, rows["F"]]
        )

    def read(apps):
        model = apps.get_model("intake", "ExpenseInfo")
        out = {}
        for name, pk in rows.items():
            row = model.objects.only(
                "utilities", "insurance_not_deducted", "utilities_specify", "insurance_specify"
            ).get(pk=pk)
            out[name] = (
                row.utilities,
                row.insurance_not_deducted,
                row.utilities_specify,
                row.insurance_specify,
            )
        return out

    after = read(migrate(COMBINED_LABELLED))
    undone = read(migrate(SPLIT_COLUMNS))
    return after, undone


def _check_combined_round_trip(after, undone):
    zero = Decimal("0.00")
    # Forward: a figure above $0 with no words gets its old words; nothing else moves.
    assert after["A"] == (
        Decimal("180.00"),
        Decimal("120.00"),
        "Utilities (combined)",
        "Insurance (combined)",
    )
    assert after["B"] == (zero, zero, "", "")
    assert after["C"] == (Decimal("50.00"), zero, "Propane", "")
    assert after["D"] == (zero, Decimal("30.00"), "", "Insurance (combined)")
    assert after["E"] == (None, zero, "", "Demo words")
    assert after["F"] == (Decimal("40.00"), zero, "Utilities (combined)", "")
    # Reverse: only a text equal to the migration's words is blanked.
    assert undone["A"] == (Decimal("180.00"), Decimal("120.00"), "", "")
    assert undone["C"] == (Decimal("50.00"), zero, "Propane", "")
    assert undone["D"] == (zero, Decimal("30.00"), "", "")
    assert undone["E"] == (None, zero, "", "Demo words")
    assert undone["F"] == (Decimal("40.00"), zero, "", "")


@pytest.mark.slow
def test_a_figure_saved_before_the_split_keeps_its_line_and_its_words(migrate):
    _check_combined_round_trip(*_combined_round_trip(migrate))


@pytest.mark.postgres
@ON_POSTGRES
def test_a_figure_saved_before_the_split_keeps_its_line_and_its_words_on_postgres(migrate):
    _check_combined_round_trip(*_combined_round_trip(migrate))


RETIRED_TABLES = ("form_answers", "sofa_creditor_payments", "sofa_prior_income", "sofa_reports")
RETIRED_MODELS = ("FormAnswer", "SOFACreditorPayment", "SOFAPriorIncome", "SOFAReport")
DROP_ACTION = "retired_table_dropped"


def _drop_log(apps):
    """The drop's audit rows, oldest first.

    It clears nothing: callers clear the action with `_clear_drop_log` before they plant.
    """
    AuditLog = apps.get_model("audit", "AuditLog")
    return list(AuditLog.objects.filter(action=DROP_ACTION).order_by("pk"))


def _clear_drop_log(apps):
    apps.get_model("audit", "AuditLog").objects.filter(action=DROP_ACTION).delete()


def _plant_on_one_session(apps):
    """Two answers, one report, one income row and one payment row on a single session."""
    session = _session(apps)
    for key in ("q1", "q2"):
        apps.get_model("intake", "FormAnswer").objects.create(
            session_id=session.pk, form_type="form_107", field_key=key, value="Demo answer"
        )
    report = apps.get_model("intake", "SOFAReport").objects.create(session_id=session.pk)
    apps.get_model("intake", "SOFAPriorIncome").objects.create(
        report_id=report.pk, year=2025, source="Demo wages", gross_amount=Decimal("100.00")
    )
    apps.get_model("intake", "SOFACreditorPayment").objects.create(
        report_id=report.pk, creditor_name="Demo Bank", total_paid=Decimal("100.00")
    )
    return session


def _plant_for_the_count(apps):
    """Two answers, one report, three income rows and no payment row."""
    session = _session(apps)
    for key in ("q1", "q2"):
        apps.get_model("intake", "FormAnswer").objects.create(
            session_id=session.pk, form_type="form_107", field_key=key, value="Demo answer"
        )
    report = apps.get_model("intake", "SOFAReport").objects.create(session_id=session.pk)
    for year in (2023, 2024, 2025):
        apps.get_model("intake", "SOFAPriorIncome").objects.create(
            report_id=report.pk, year=year, source="Demo wages", gross_amount=Decimal("100.00")
        )


def _counts(rows):
    return [(r.resource_type, r.details, r.user_id) for r in rows]


COUNTED = [
    ("form_answers", {"count": 2}, None),
    ("sofa_creditor_payments", {"count": 0}, None),
    ("sofa_prior_income", {"count": 3}, None),
    ("sofa_reports", {"count": 1}, None),
]


@pytest.mark.slow
def test_dropping_the_retired_tables_logs_each_tables_row_count_and_no_values(migrate):
    apps = migrate(BEFORE_DROP)
    _clear_drop_log(apps)
    _plant_for_the_count(apps)

    after = migrate(TABLES_DROPPED)

    rows = _drop_log(after)
    assert _counts(rows) == COUNTED
    assert all(r.resource_id is None and r.ip_address is None and r.user_agent == "" for r in rows)
    assert set(RETIRED_TABLES).isdisjoint(connection.introspection.table_names())


@pytest.mark.slow
def test_undoing_the_drop_brings_the_tables_back_empty_and_keeps_the_counts(migrate):
    apps = migrate(BEFORE_DROP)
    _clear_drop_log(apps)
    _plant_for_the_count(apps)
    migrate(TABLES_DROPPED)

    back = migrate(BEFORE_DROP)

    assert set(RETIRED_TABLES) <= set(connection.introspection.table_names())
    for model in RETIRED_MODELS:
        assert back.get_model("intake", model).objects.count() == 0
    assert _counts(_drop_log(back)) == COUNTED

    # Applying it again counts each recreated, empty table: four more rows, in the same order.
    again = migrate(TABLES_DROPPED)

    recounted = [(table, {"count": 0}, None) for table, _, _ in COUNTED]
    assert _counts(_drop_log(again)) == COUNTED + recounted


@pytest.mark.slow
def test_a_filer_whose_session_had_rows_in_the_dropped_tables_still_deletes(migrate):
    apps = migrate(BEFORE_DROP)
    session = _plant_on_one_session(apps)
    migrate(TABLES_DROPPED)
    migrate(MigrationExecutor(connection).loader.graph.leaf_nodes())

    User.objects.get(pk=session.user_id).delete()

    assert not LiveIntakeSession.objects.filter(pk=session.pk).exists()


@pytest.mark.postgres
@ON_POSTGRES
def test_dropping_the_retired_tables_on_postgres_logs_each_count_and_a_filer_still_deletes(
    migrate,
):
    apps = migrate(BEFORE_DROP)
    _clear_drop_log(apps)
    session = _plant_on_one_session(apps)

    after = migrate(TABLES_DROPPED)
    assert _counts(_drop_log(after)) == [
        ("form_answers", {"count": 2}, None),
        ("sofa_creditor_payments", {"count": 1}, None),
        ("sofa_prior_income", {"count": 1}, None),
        ("sofa_reports", {"count": 1}, None),
    ]
    migrate(MigrationExecutor(connection).loader.graph.leaf_nodes())

    User.objects.get(pk=session.user_id).delete()

    assert not LiveIntakeSession.objects.filter(pk=session.pk).exists()
    assert set(RETIRED_TABLES).isdisjoint(connection.introspection.table_names())


def test_the_retired_models_are_gone():
    for name in RETIRED_MODELS:
        with pytest.raises(LookupError):
            django_apps.get_model("intake", name)
        assert not hasattr(intake_models, name)


BEFORE_COLUMN_DROP = [
    ("intake", "0056_drop_form_answers_and_sofa_tables"),
    ("audit", "0003_fix_user_agent_default"),
]
COLUMNS_DROPPED = [
    ("intake", "0057_drop_retired_debt_and_asset_columns"),
    ("audit", "0003_fix_user_agent_default"),
]
COLUMN_ACTION = "retired_column_dropped"
INTAKE_COLUMNS = (
    "debt_info.consumer_business_classification",
    "debt_info.priority_classification",
    "debt_info.is_priority",
    "asset_info.amount_owed",
)


def _column_log(apps):
    """The column drop's audit rows for the intake columns, oldest first."""
    AuditLog = apps.get_model("audit", "AuditLog")
    return list(
        AuditLog.objects.filter(action=COLUMN_ACTION, resource_type__in=INTAKE_COLUMNS).order_by(
            "pk"
        )
    )


def _clear_column_log(apps):
    apps.get_model("audit", "AuditLog").objects.filter(action=COLUMN_ACTION).delete()


def _plant_debts_and_assets(apps):
    """Two debts, one carrying the retired labels, and three assets with a loan figure.

    The counts differ (2 and 3), so a column counted on the wrong table shows.
    """
    session = _session(apps)
    _debt(
        apps,
        session,
        "Demo Supply Co",
        "other",
        consumer_business_classification="business",
        priority_classification="priority",
        is_priority=True,
    )
    _debt(apps, session, "Demo Clinic", "medical")
    AssetInfo = apps.get_model("intake", "AssetInfo")
    for description, owed in (
        ("Demo car", Decimal("111.11")),
        ("Demo van", Decimal("0")),
        ("Demo bike", Decimal("5")),
    ):
        AssetInfo.objects.create(
            session_id=session.pk, asset_type="vehicle", description=description, amount_owed=owed
        )


def _drop_and_undo_columns(migrate):
    apps = migrate(BEFORE_COLUMN_DROP)
    _clear_column_log(apps)
    _plant_debts_and_assets(apps)

    after = migrate(COLUMNS_DROPPED)

    assert [(r.resource_type, r.details, r.user_id) for r in _column_log(after)] == [
        (column, {"count": 3 if column.startswith("asset_info.") else 2}, None)
        for column in INTAKE_COLUMNS
    ]
    for column in INTAKE_COLUMNS:
        table, name = column.split(".")
        with connection.cursor() as cursor:
            described = connection.introspection.get_table_description(cursor, table)
        assert name not in [c.name for c in described]

    back = migrate(BEFORE_COLUMN_DROP)

    debts = back.get_model("intake", "DebtInfo").objects.order_by("pk")
    labels = ("consumer_business_classification", "priority_classification", "is_priority")
    assert list(debts.values_list(*labels)) == [("consumer", "unsecured", False)] * 2
    amounts = back.get_model("intake", "AssetInfo").objects.order_by("pk")
    assert list(amounts.values_list("amount_owed", flat=True)) == [Decimal("0")] * 3


@pytest.mark.slow
def test_dropping_the_retired_debt_and_asset_columns_counts_each_table_and_undoing_brings_back_the_defaults(
    migrate,
):
    _drop_and_undo_columns(migrate)


@pytest.mark.postgres
@ON_POSTGRES
def test_dropping_the_retired_debt_and_asset_columns_counts_each_table_and_undoing_brings_back_the_defaults_on_postgres(
    migrate,
):
    _drop_and_undo_columns(migrate)


def test_the_retired_debt_and_asset_columns_are_gone():
    for name in ("consumer_business_classification", "priority_classification", "is_priority"):
        with pytest.raises(FieldDoesNotExist):
            intake_models.DebtInfo._meta.get_field(name)
    with pytest.raises(FieldDoesNotExist):
        intake_models.AssetInfo._meta.get_field("amount_owed")
    assert not hasattr(intake_models.DebtInfo, "PRIORITY_CHOICES")
    assert intake_models.DebtInfo._meta.get_field("amount_owed")


FEE_AND_EXEMPTIONS_SHIFT = [("intake", "0059_shift_current_step_for_fee_and_exemptions")]
BEFORE_FEE_AND_EXEMPTIONS = [("intake", "0058_exemptionclaim_had_property")]


def _run_the_fee_and_exemptions_shift(migrate):
    """Sessions saved before steps 12 and 13, read after 0059; then rows on Filing fee (12), Exempt
    property (13) and Review (14) read after undoing it."""
    apps = migrate(BEFORE_FEE_AND_EXEMPTIONS)
    IntakeSession = apps.get_model("intake", "IntakeSession")
    first = _session(apps)
    before = {
        step: IntakeSession.objects.create(
            user_id=first.user_id, district_id=first.district_id, current_step=step
        )
        for step in (3, 11, 12)
    }
    apps = migrate(FEE_AND_EXEMPTIONS_SHIFT)
    IntakeSession = apps.get_model("intake", "IntakeSession")
    after = {
        step: IntakeSession.objects.get(pk=row.pk).current_step for step, row in before.items()
    }
    new = {
        step: IntakeSession.objects.create(
            user_id=first.user_id, district_id=first.district_id, current_step=step
        )
        for step in (12, 13, 14)
    }
    apps = migrate(BEFORE_FEE_AND_EXEMPTIONS)
    IntakeSession = apps.get_model("intake", "IntakeSession")
    undone = {step: IntakeSession.objects.get(pk=row.pk).current_step for step, row in new.items()}
    undone_old = IntakeSession.objects.get(pk=before[11].pk).current_step
    return after, undone, undone_old


def test_review_moves_to_step_14_and_undoing_it_reads_12(migrate):
    after, undone, undone_old = _run_the_fee_and_exemptions_shift(migrate)
    assert after == {3: 3, 11: 11, 12: 14}
    # Filing fee, Exempt property and Review all read as the old Review; 11 stays 11
    assert undone == {12: 12, 13: 12, 14: 12}
    assert undone_old == 11


@pytest.mark.postgres
@ON_POSTGRES
def test_review_moves_to_step_14_and_undoing_it_reads_12_on_postgres(migrate):
    after, undone, undone_old = _run_the_fee_and_exemptions_shift(migrate)
    assert after == {3: 3, 11: 11, 12: 14}
    assert undone == {12: 12, 13: 12, 14: 12}
    assert undone_old == 11


MEANS_TEST_SHIFT = [("intake", "0060_shift_current_step_for_means_test")]
BEFORE_MEANS_TEST = [("intake", "0059_shift_current_step_for_fee_and_exemptions")]


def _run_the_means_test_shift(migrate):
    """Sessions saved before step 14, read after 0060; then rows on Exempt property (13), Means
    test (14) and Review (15) read after undoing it."""
    apps = migrate(BEFORE_MEANS_TEST)
    IntakeSession = apps.get_model("intake", "IntakeSession")
    first = _session(apps)
    before = {
        step: IntakeSession.objects.create(
            user_id=first.user_id, district_id=first.district_id, current_step=step
        )
        for step in (3, 13, 14)
    }
    apps = migrate(MEANS_TEST_SHIFT)
    IntakeSession = apps.get_model("intake", "IntakeSession")
    after = {
        step: IntakeSession.objects.get(pk=row.pk).current_step for step, row in before.items()
    }
    new = {
        step: IntakeSession.objects.create(
            user_id=first.user_id, district_id=first.district_id, current_step=step
        )
        for step in (13, 14, 15)
    }
    apps = migrate(BEFORE_MEANS_TEST)
    IntakeSession = apps.get_model("intake", "IntakeSession")
    undone = {step: IntakeSession.objects.get(pk=row.pk).current_step for step, row in new.items()}
    undone_old = IntakeSession.objects.get(pk=before[3].pk).current_step
    return after, undone, undone_old


def test_review_moves_to_step_15_and_undoing_it_reads_14(migrate):
    after, undone, undone_old = _run_the_means_test_shift(migrate)
    assert after == {3: 3, 13: 13, 14: 15}
    # Means test and Review both read as the old Review; 13 stays 13
    assert undone == {13: 13, 14: 14, 15: 14}
    assert undone_old == 3


@pytest.mark.postgres
@ON_POSTGRES
def test_review_moves_to_step_15_and_undoing_it_reads_14_on_postgres(migrate):
    after, undone, undone_old = _run_the_means_test_shift(migrate)
    assert after == {3: 3, 13: 13, 14: 15}
    assert undone == {13: 13, 14: 14, 15: 14}
    assert undone_old == 3
