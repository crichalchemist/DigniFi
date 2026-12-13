from datetime import date

import django
import pytest
from django.conf import settings

# Configure Django settings for pytest
django_settings_module = "config.settings.test"

# Standalone manual test scripts — not pytest tests.
collect_ignore = [
    "test_debt_classification.py",
    "test_schedule_ab_logic.py",
    # A settings module, not tests: its name matches python_files, and importing it during
    # collection would point the running settings' default database at DATABASE_URL.
    "config/settings/test_postgres.py",
]


def pytest_configure():
    settings.DJANGO_SETTINGS_MODULE = django_settings_module
    django.setup()


@pytest.fixture(autouse=True)
def _fill_forms_on_a_fixed_day(monkeypatch):
    # Dated tables are looked up by the day the forms are filled (3a1 spec §3.3). Pinning
    # that day keeps CI the same every month: on the real clock, the fixture's newest
    # median table would stop being in force on November 1 and every forms test would
    # refuse. Tests of the lookup itself set their own date.
    monkeypatch.setattr("apps.districts.dated_tables._today", lambda: date(2026, 10, 16))


@pytest.fixture(autouse=True)
def _forget_failed_ocr_slots():
    # readers.MEMORY remembers a failed slot for a minute or ten, per process. A fresh one
    # before each test keeps one test's failure from skipping a slot in the next.
    from apps.documents.services import readers

    readers.MEMORY = readers.SlotMemory()


@pytest.fixture
def poverty_2026(db):
    # The 2026 HHS poverty guideline, which 0005_poverty_guideline_2026 loads. A transactional
    # test's teardown empties every table, the migrated row included, so a test that needs the
    # row after one asks for this fixture. Imported here: this module loads before django.setup().
    from apps.districts.models import PovertyGuideline

    row, _ = PovertyGuideline.objects.get_or_create(
        effective_date=date(2026, 1, 15),
        defaults={
            "first_person": 15960,
            "each_additional": 5680,
            "valid_through": date(2027, 1, 31),
            "source_url": (
                "https://www.federalregister.gov/documents/2026/01/15/2026-00755/"
                "annual-update-of-the-hhs-poverty-guidelines"
            ),
        },
    )
    return row


@pytest.fixture
def exemption_catalog_2026(db):
    # The 2026 exemption laws, which 0007_exemption_catalog_2026 loads. A transactional test's
    # teardown empties every table, the migrated rows included, so a test that needs the list
    # after one asks for this fixture. Imported here: this module loads before django.setup().
    import importlib

    from django.apps import apps

    from apps.districts.models import ExemptionCatalog

    if not ExemptionCatalog.objects.filter(effective_date=date(2026, 1, 1)).exists():
        migration = importlib.import_module("apps.districts.migrations.0007_exemption_catalog_2026")
        migration.load_2026(apps, None)
    return ExemptionCatalog.objects.get(effective_date=date(2026, 1, 1))


@pytest.fixture
def filing_fee_2023(db):
    # The Chapter 7 fee, which 0013_filing_fee_schedule_2023 loads. A transactional test's
    # teardown empties every table, the migrated rows included, so a test that needs the fee
    # after one asks for this fixture. Imported here: this module loads before django.setup().
    import importlib

    from django.apps import apps

    from apps.districts.models import FilingFeeSchedule

    if not FilingFeeSchedule.objects.filter(effective_date=date(2023, 12, 1)).exists():
        migration = importlib.import_module(
            "apps.districts.migrations.0013_filing_fee_schedule_2023"
        )
        migration.load_2023(apps, None)
    return FilingFeeSchedule.objects.get(effective_date=date(2023, 12, 1))


@pytest.fixture
def amendment_fees(db):
    # The amendment fee's two rows, which 0015_amendment_fee_schedule_2023_2026 loads. A
    # transactional test's teardown empties every table, both rows included, so a test that needs
    # the fee after one asks for this fixture. Imported here: this module loads before
    # django.setup().
    import importlib

    from django.apps import apps

    from apps.districts.models import AmendmentFeeSchedule

    if not AmendmentFeeSchedule.objects.exists():
        migration = importlib.import_module(
            "apps.districts.migrations.0015_amendment_fee_schedule_2023_2026"
        )
        migration.load_rows(apps, None)
    return AmendmentFeeSchedule.objects.all()


@pytest.fixture
def means_standards_2026(db):
    # The U.S. Trustee's July 15, 2026 standards, which 0010_means_standards_2026 loads. A
    # transactional test's teardown empties every table, the migrated rows included, so a test
    # that needs the set after one asks for this fixture. Imported here: this module loads
    # before django.setup().
    import importlib

    from django.apps import apps

    from apps.districts.models import MeansStandards

    if not MeansStandards.objects.filter(effective_date=date(2026, 7, 15)).exists():
        migration = importlib.import_module("apps.districts.migrations.0010_means_standards_2026")
        migration.load_2026(apps, None)
    return MeansStandards.objects.get(effective_date=date(2026, 7, 15))


@pytest.fixture
def section_104_2025(db):
    # The Bankruptcy Code dollar amounts of April 1, 2025, which 0011_section_104_2025 loads;
    # put back after a transactional test's teardown as means_standards_2026 is.
    import importlib

    from django.apps import apps

    from apps.districts.models import Section104Amounts

    if not Section104Amounts.objects.filter(effective_date=date(2025, 4, 1)).exists():
        migration = importlib.import_module("apps.districts.migrations.0011_section_104_2025")
        migration.load_2025(apps, None)
    return Section104Amounts.objects.get(effective_date=date(2025, 4, 1))
