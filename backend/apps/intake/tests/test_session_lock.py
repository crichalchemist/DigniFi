"""One save at a time on an intake session (DIG-188).

Business intent: a filer can send two saves of one list at once (Continue pressed twice),
an upload can write a scanned debt while the filer saves, and Complete can run while a save
or an upload's findings arrive. Every write to a session's intake data locks the session
first, so they run one after the other: a new row is stored once, a scanned debt waits for
the save in progress instead of slipping into it, and an edit or a pay stub that lands
while Complete runs still sends the filer back to press Complete again.

select_for_update does nothing on sqlite, so these tests run only on Postgres:
    DJANGO_SETTINGS_MODULE=config.settings.test_postgres pytest -m postgres
Each request runs on its own thread and database connection, as two browser requests do.
A request "waits" when Postgres reports its connection waiting on a lock.
"""

import threading
import time
from contextlib import contextmanager
from datetime import date
from decimal import Decimal
from unittest.mock import patch

import pytest
from django.conf import settings as django_settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection, transaction
from rest_framework.test import APIClient

from apps.districts.models import District
from apps.documents import views as document_views
from apps.documents.models import (
    DocumentType,
    IngestedAggregate,
    OCRResult,
    OCRStatus,
    UploadedDocument,
)
from apps.documents.services.processor import ExtractionResult
from apps.intake import completion as intake_completion
from apps.intake import serializers as intake_serializers
from apps.intake import views as intake_views
from apps.intake.locking import lock_session
from apps.intake.means_page import NOT_AN_OPEN_DEBT
from apps.intake.means_test import MEANS_TOO_LONG
from apps.intake.models import (
    AssetInfo,
    DebtInfo,
    DebtorInfo,
    ExecutoryContract,
    ExemptionAnswers,
    ExemptionClaim,
    ExpenseInfo,
    IncomeInfo,
    IntakeSession,
    MeansTestAnswers,
    SecuredDebtAnswers,
)
from apps.intake.serializers import FAIR_MARKET_VALUE_AMOUNT_REFUSAL
from apps.intake.tests.builders import (
    answer_asset_lines,
    answer_household,
    answer_petition,
    complete_codebtor,
    complete_contract,
    complete_debt,
    linked_loan,
    linked_row,
)
from apps.users.models import User

# CI runs these with config.settings.test_postgres. If those settings ever reach anything
# but Postgres, stop the run here instead of letting every test skip quietly.
if (
    django_settings.SETTINGS_MODULE == "config.settings.test_postgres"
    and connection.vendor != "postgresql"
):
    raise RuntimeError(f"config.settings.test_postgres reached {connection.vendor}, not Postgres")

pytestmark = [
    pytest.mark.postgres,
    pytest.mark.skipif(
        connection.vendor != "postgresql",
        reason=(
            "needs Postgres: select_for_update does nothing on sqlite; "
            "CI runs it with config.settings.test_postgres"
        ),
    ),
    pytest.mark.django_db(transaction=True),
]

# Seconds a test waits for a request. Under test_postgres's lock_timeout (10 s), so a
# deadlock fails the test here instead of hanging the run.
WAIT = 5

NEW_DEBT = {
    "creditor_name": "Prairie Card Services",
    "debt_type": "credit_card",
    "amount_owed": "75.00",
}
NEW_CONTRACT = {
    "counterparty_name": "Oak Street Apartments",
    "contract_type": "lease",
    "description": "",
}


@pytest.fixture
def ready(transactional_db):
    """A filer's intake with everything Complete checks, still in progress."""
    district = District.objects.create(
        code="ILND",
        name="Illinois Northern",
        state="IL",
        court_name="U.S. Bankruptcy Court ILND",
    )
    user = User.objects.create_user(username="filer", password="pw")
    session = IntakeSession.objects.create(
        user=user, district=district, status="in_progress", current_step=9
    )
    DebtorInfo.objects.create(
        session=session,
        first_name="Jane",
        last_name="Doe",
        ssn="900-12-3456",  # IRS-reserved range: synthetic
        date_of_birth=date(1990, 1, 15),
        phone="312-555-0100",
        email="jane.doe@example.com",
        street_address="123 Main St",
        city="Chicago",
        state="IL",
        zip_code="60601",
    )
    IncomeInfo.objects.create(
        session=session,
        marital_status="not_married",
        monthly_gross_wages=Decimal("3000.00"),
    )
    answer_household(session)
    ExpenseInfo.objects.create(session=session, expenses_include_others="no")
    answer_petition(session)
    return user, session


def _client(user):
    client = APIClient()
    client.force_authenticate(user=user)
    return client


def _session_url(session, action=""):
    return f"/api/intake/sessions/{session.pk}/{action}"


def _on_its_own_thread(request):
    """Start request() on a thread with its own database connection.

    Returns the thread and a dict that gets the response, or the exception it raised.
    """
    outcome = {}

    def run():
        try:
            outcome["response"] = request()
        except BaseException as exc:
            outcome["error"] = exc
        finally:
            connection.close()

    thread = threading.Thread(target=run, daemon=True)
    thread.start()
    return thread, outcome


def _waits_on_a_lock(thread):
    """True once a connection to the test database waits on a lock while `thread` runs;
    False when the thread ends first or WAIT runs out."""
    deadline = time.monotonic() + WAIT
    while thread.is_alive() and time.monotonic() < deadline:
        with connection.cursor() as cursor:
            # Postgres reads pg_stat_activity once per transaction; drop that copy.
            cursor.execute("SELECT pg_stat_clear_snapshot()")
            cursor.execute(
                "SELECT count(*) FROM pg_stat_activity"
                " WHERE datname = current_database() AND wait_event_type = 'Lock'"
            )
            if cursor.fetchone()[0]:
                return True
        time.sleep(0.02)
    return False


def _finished(thread, outcome):
    thread.join(WAIT)
    assert not thread.is_alive(), "the request never finished: a save deadlocked"
    if "error" in outcome:
        raise outcome["error"]
    return outcome["response"]


def test_two_saves_of_the_same_new_contract_store_it_once(ready):
    # Continue on the Contracts step sends the whole list. Pressed twice, both saves carry
    # the lease the filer just typed, which has no id yet. Each save reads the stored rows
    # before it writes; this pauses the first save after its writes, before it commits.
    user, session = ready
    first_saved = threading.Event()
    go_on = threading.Event()
    save_rows = intake_views._save_rows_by_id

    def first_save_pauses_before_commit(*args, **kwargs):
        saved = save_rows(*args, **kwargs)
        if not first_saved.is_set():
            first_saved.set()
            go_on.wait(WAIT)
        return saved

    def save():
        return _client(user).put(_session_url(session, "contracts/"), [NEW_CONTRACT], format="json")

    with patch.object(intake_views, "_save_rows_by_id", first_save_pauses_before_commit):
        first, first_outcome = _on_its_own_thread(save)
        assert first_saved.wait(WAIT)
        second, second_outcome = _on_its_own_thread(save)
        second_waited = _waits_on_a_lock(second)
        go_on.set()
        assert _finished(first, first_outcome).status_code == 200
        assert _finished(second, second_outcome).status_code == 200

    assert ExecutoryContract.objects.filter(session=session).count() == 1
    assert second_waited, "the second save ran while the first was still writing"


@contextmanager
def _the_hosted_model_pauses(reading_of_the_upload):
    """While active, the hosted model's read of an upload sets `reading`, waits for `go_on`
    and returns `reading_of_the_upload`. Yields (reading, go_on)."""
    reading = threading.Event()
    go_on = threading.Event()

    def read(*args):
        reading.set()
        go_on.wait(WAIT)
        return reading_of_the_upload

    run_processing = document_views._run_processing

    def run_processing_then_close(*args, **kwargs):
        try:
            run_processing(*args, **kwargs)
        finally:
            connection.close()  # the executor's thread opens its own connection

    with (
        patch.object(document_views, "_get_processor") as get_processor,
        patch.object(document_views, "_run_processing", run_processing_then_close),
    ):
        get_processor.return_value.process.side_effect = read
        yield reading, go_on


@contextmanager
def _complete_pauses_in_its_checks():
    """While active, Complete sets `checking` once it holds the lock and is checking the
    intake, then waits for `go_on`. Yields (checking, go_on)."""
    checking = threading.Event()
    go_on = threading.Event()
    gaps = intake_completion.income_step_gaps

    def check_gaps(session):
        checking.set()
        go_on.wait(WAIT)
        return gaps(session)

    with patch.object(intake_completion, "income_step_gaps", check_gaps):
        yield checking, go_on


def _upload(user, session, document_type, filename):
    return _client(user).post(
        "/api/documents/upload/",
        {
            "file": SimpleUploadedFile(filename, b"%PDF-1.4 scan", content_type="application/pdf"),
            "document_type": document_type,
            "session_id": session.pk,
        },
        format="multipart",
    )


def test_an_uploads_scanned_debt_waits_for_a_save_in_progress_then_is_stored(
    ready, settings, tmp_path
):
    # The draft is written by the upload's worker thread while the request thread waits for
    # it, so only the worker may take the lock: a lock held by the request thread, or held
    # across the call to the hosted model, would stop the save below from starting.
    user, session = ready
    settings.MEDIA_ROOT = tmp_path
    bill = ExtractionResult(
        fields={
            "creditor_name": "Lakeshore Medical Billing",
            "amount_owed": "1284.50",
            "creditor_type": "medical",
        },
        confidence={"overall": 88},
        detected_type=DocumentType.CREDITOR_BILL,
    )

    with _the_hosted_model_pauses(bill) as (reading, go_on):
        uploading, outcome = _on_its_own_thread(
            lambda: _upload(user, session, DocumentType.CREDITOR_BILL, "bill.pdf")
        )
        assert reading.wait(WAIT)
        with transaction.atomic():
            lock_session(session.pk)  # the filer's save starts while the bill is being read
            go_on.set()
            findings_waited = _waits_on_a_lock(uploading)
            stored_during_the_save = DebtInfo.objects.filter(session=session).exists()
        response = _finished(uploading, outcome)

    assert not stored_during_the_save
    assert findings_waited, "the scanned debt was written while the save was in progress"

    assert response.status_code == 202
    draft = DebtInfo.objects.get(session=session)
    assert (draft.creditor_name, draft.is_draft) == ("Lakeshore Medical Billing", True)
    assert OCRResult.objects.get(document_id=response.json()["id"]).status == OCRStatus.COMPLETED


def test_an_edit_made_while_complete_runs_reopens_the_intake(ready):
    user, session = ready

    with _complete_pauses_in_its_checks() as (checking, go_on):
        completing, completed = _on_its_own_thread(
            lambda: _client(user).post(_session_url(session, "complete/"))
        )
        assert checking.wait(WAIT)
        editing, edited = _on_its_own_thread(
            lambda: _client(user).patch(_session_url(session), {"debts": [NEW_DEBT]}, format="json")
        )
        edit_waited = _waits_on_a_lock(editing)
        go_on.set()
        assert _finished(completing, completed).status_code == 200
        assert _finished(editing, edited).status_code == 200

    assert IntakeSession.objects.get(pk=session.pk).status == "in_progress"
    assert edit_waited, "the edit saved while Complete was checking"


@pytest.mark.parametrize(
    ("endpoint", "body"),
    [
        ("filing-fee", {"payment_choice": "pay_in_full"}),
        ("exemptions", {"line_1": "federal"}),
        ("means-test", {"line_16": "0.00"}),
    ],
)
def test_a_fee_exemptions_or_means_test_save_made_while_complete_runs_reopens_the_intake(
    ready, endpoint, body
):
    user, session = ready

    with _complete_pauses_in_its_checks() as (checking, go_on):
        completing, completed = _on_its_own_thread(
            lambda: _client(user).post(_session_url(session, "complete/"))
        )
        assert checking.wait(WAIT)
        saving, saved = _on_its_own_thread(
            lambda: _client(user).put(_session_url(session, f"{endpoint}/"), body, format="json")
        )
        save_waited = _waits_on_a_lock(saving)
        go_on.set()
        assert _finished(completing, completed).status_code == 200
        assert _finished(saving, saved).status_code == 200

    assert IntakeSession.objects.get(pk=session.pk).status == "in_progress"
    assert save_waited, "the save landed while Complete was checking"


def test_a_pay_stub_read_while_complete_runs_reopens_the_intake(ready, settings, tmp_path):
    # A pay stub's findings reopen the intake before they write anything that waits on the
    # session row, so only the worker's own lock keeps them from landing inside Complete.
    user, session = ready
    settings.MEDIA_ROOT = tmp_path
    pay_stub = ExtractionResult(
        fields={
            "employer_name": "Lakeview Logistics",
            "gross_pay": "1000.00",
            "pay_period_start": "2026-01-01",
            "pay_period_end": "2026-01-14",
        },
        confidence={"overall": 90},
        detected_type=DocumentType.PAY_STUB,
    )

    with (
        _the_hosted_model_pauses(pay_stub) as (reading, read_on),
        _complete_pauses_in_its_checks() as (checking, complete_on),
    ):
        uploading, uploaded = _on_its_own_thread(
            lambda: _upload(user, session, DocumentType.PAY_STUB, "stub.pdf")
        )
        assert reading.wait(WAIT)
        completing, completed = _on_its_own_thread(
            lambda: _client(user).post(_session_url(session, "complete/"))
        )
        assert checking.wait(WAIT)
        read_on.set()
        findings_waited = _waits_on_a_lock(uploading)
        complete_on.set()
        assert _finished(completing, completed).status_code == 200
        assert _finished(uploading, uploaded).status_code == 202

    assert IntakeSession.objects.get(pk=session.pk).status == "in_progress"
    employer = IngestedAggregate.objects.get(session=session, ingest_key="paystub.employer_name")
    assert employer.value == "Lakeview Logistics"
    assert findings_waited, "the pay stub's findings were written while Complete was checking"


def test_a_save_keeps_the_step_a_continue_stored_while_it_waited(ready):
    # A session save writes the whole session row back. Read before the lock, it would put
    # back the step and status it saw, over a Continue that committed meanwhile.
    user, session = ready

    with transaction.atomic():
        lock_session(session.pk)
        IntakeSession.objects.filter(pk=session.pk).update(current_step=5)  # a Continue
        saving, outcome = _on_its_own_thread(
            lambda: _client(user).patch(_session_url(session), {"debts": [NEW_DEBT]}, format="json")
        )
        save_waited = _waits_on_a_lock(saving)
    response = _finished(saving, outcome)

    assert response.status_code == 200
    assert IntakeSession.objects.get(pk=session.pk).current_step == 5
    assert save_waited, "the save ran while the Continue was in progress"


def test_not_claiming_sent_while_a_claim_is_being_saved_is_refused(ready):
    # P12: "not claiming" is refused beside a stored claim. The PUT reads the stored claims
    # only once it holds the lock; read before it, it would miss the claim the save in
    # progress is writing and store "not claiming" beside it.
    user, session = ready

    with transaction.atomic():
        lock_session(session.pk)  # a save of the claim list in progress, as the PUT writes it
        ExemptionClaim.objects.create(session=session)
        answers = ExemptionAnswers.objects.get(session=session)  # ready's "not claiming"
        answers.no_claims = False  # P21: saving a claim clears it
        answers.save()
        sending, outcome = _on_its_own_thread(
            lambda: _client(user).put(
                _session_url(session, "exemptions/"), {"no_claims": True}, format="json"
            )
        )
        waited = _waits_on_a_lock(sending)
    response = _finished(sending, outcome)

    assert waited, "the exemptions PUT ran while the claims save was in progress"
    assert response.status_code == 400, response.content
    assert ExemptionAnswers.objects.get(session=session).no_claims is False


@pytest.mark.parametrize(
    "endpoint, kind, model", [("assets", "asset", AssetInfo), ("debts", "debt", DebtInfo)]
)
def test_a_row_deleted_while_its_update_waited_is_not_found_and_stays_deleted(
    ready, endpoint, kind, model
):
    # The Assets or Amounts Owed step's save deletes a row the filer removed while a
    # per-item update of that row waits for the lock.
    user, session = ready
    row = _rows(session)[kind]

    with transaction.atomic():
        lock_session(session.pk)
        model.objects.filter(pk=row.pk).delete()  # the step's save drops the row
        updating, outcome = _on_its_own_thread(
            lambda: _client(user).patch(
                f"/api/intake/{endpoint}/{row.pk}/", {"amount_owed": "10.00"}, format="json"
            )
        )
        update_waited = _waits_on_a_lock(updating)
    response = _finished(updating, outcome)

    assert response.status_code == 404
    assert not model.objects.filter(pk=row.pk).exists()
    assert update_waited, "the update ran while the save was in progress"


def test_a_row_moved_to_another_session_while_its_update_waited_is_not_found(ready):
    # The update locked only the session the row was on; writing it now would change the
    # other session without that session's lock.
    user, session = ready
    other = IntakeSession.objects.create(user=user, district=session.district)
    debt = _rows(session)["debt"]

    with transaction.atomic():
        lock_session(session.pk)
        DebtInfo.objects.filter(pk=debt.pk).update(session=other)  # a move by another request
        updating, outcome = _on_its_own_thread(
            lambda: _client(user).patch(
                f"/api/intake/debts/{debt.pk}/", {"amount_owed": "10.00"}, format="json"
            )
        )
        update_waited = _waits_on_a_lock(updating)
    response = _finished(updating, outcome)

    assert response.status_code == 404
    moved = DebtInfo.objects.get(pk=debt.pk)
    assert (moved.session_id, moved.amount_owed) == (other.pk, Decimal("1000.00"))
    assert update_waited, "the update ran while the save was in progress"


def test_an_asset_moved_to_another_session_while_its_update_waited_is_not_found(ready):
    # Validation reads the stored row, so it must not run on a row whose new session this
    # request never locked (and locking that session now would break id order).
    user, session = ready
    other = IntakeSession.objects.create(user=user, district=session.district)
    asset = _rows(session)["asset"]

    with transaction.atomic():
        lock_session(session.pk)
        AssetInfo.objects.filter(pk=asset.pk).update(session=other)  # a move by another request
        updating, outcome = _on_its_own_thread(
            lambda: _client(user).patch(
                f"/api/intake/assets/{asset.pk}/", {"current_value": "10.00"}, format="json"
            )
        )
        update_waited = _waits_on_a_lock(updating)
    response = _finished(updating, outcome)

    assert response.status_code == 404
    moved = AssetInfo.objects.get(pk=asset.pk)
    assert (moved.session_id, moved.current_value) == (other.pk, Decimal("5000.00"))
    assert update_waited, "the update ran while the save was in progress"


def _rows(session):
    """One stored row of each kind a write below changes."""
    bill = UploadedDocument.objects.create(
        session=session,
        uploaded_by=session.user,
        document_type=DocumentType.CREDITOR_BILL,
        user_declared_type=DocumentType.CREDITOR_BILL,
        original_filename="bill.pdf",
        file_size=100,
        mime_type="application/pdf",
        file="documents/bill.pdf",
    )
    OCRResult.objects.create(
        document=bill,
        status=OCRStatus.COMPLETED,
        extracted_data='{"creditor_name": "Lakeshore Medical"}',
        confidence_scores={},
        overall_confidence=80,
    )
    # The car sits on Schedule A/B line 3, finished, with line 3 answered Yes, so Complete
    # has no Assets step gap to refuse.
    car = AssetInfo.objects.create(
        session=session,
        asset_type="vehicle",
        ab_line="3",
        description="Car",
        current_value=Decimal("5000.00"),
        entire_value=Decimal("5000.00"),
    )
    car.set_details({"who": "only_you", "make": "Honda"})
    car.save()
    answer_asset_lines(session, ["3"])
    # Every claims answer is given, so Complete has no claim gap to refuse either.
    debt = complete_debt(
        session, creditor_name="Prairie Card Services", amount_owed=Decimal("1000.00")
    )
    return {
        # A lease of personal property, which Form 108 asks about, so the intention_answers PATCH
        # below stores its answer instead of pruning it (a residential lease is never asked)
        "contract": complete_contract(
            session,
            counterparty_name="Demo Equipment Leasing",
            contract_type="lease",
            lease_kind="other_personal_property",
            description="Equipment lease",
        ),
        "codebtor": complete_codebtor(session, name="Sam Doe", relationship="relative"),
        "asset": car,
        "debt": debt,
        "bill": bill,
    }


# Every intake-data write: (method, path, body, expected status).
WRITES = {
    "session PATCH": lambda s, r: ("patch", _session_url(s), {"debts": [NEW_DEBT]}, 200),
    "debts PATCH with links": lambda s, r: (
        "patch",
        _session_url(s),
        {"debts": [{**NEW_DEBT, "secured_by": r["asset"].pk}]},
        200,
    ),
    "household PATCH": lambda s, r: (
        "patch",
        _session_url(s),
        {"household": {"county": "Cook"}},
        200,
    ),
    "income PATCH": lambda s, r: (
        "patch",
        _session_url(s),
        {"income_info": {"business_and_rental": [{"kind": "business"}]}},
        200,
    ),
    "asset_lines PATCH": lambda s, r: (
        "patch",
        _session_url(s),
        {"asset_lines": {"6": "no"}},
        200,
    ),
    "session PUT": lambda s, r: ("put", _session_url(s), {"district": s.district_id}, 200),
    "Continue": lambda s, r: ("post", _session_url(s, "update_step/"), {"current_step": 3}, 200),
    "Complete": lambda s, r: ("post", _session_url(s, "complete/"), {}, 200),
    "means-test PUT": lambda s, r: (
        "put",
        _session_url(s, "means-test/"),
        {"line_16": "0.00"},
        200,
    ),
    "claim_answers PATCH": lambda s, r: (
        "patch",
        _session_url(s),
        {"claim_answers": {"contracts_answer": "no"}},
        200,
    ),
    "petition_answers PATCH": lambda s, r: (
        "patch",
        _session_url(s),
        {"petition_answers": {"mailing_answer": "no"}},
        200,
    ),
    "schedule_i_answers PATCH": lambda s, r: (
        "patch",
        _session_url(s),
        {"schedule_i_answers": {"line_13_answer": "no"}},
        200,
    ),
    "intention_answers PATCH": lambda s, r: (
        "patch",
        _session_url(s),
        {"intention_answers": {"leases": {str(r["contract"].pk): {"assumed": "no"}}}},
        200,
    ),
    "financial_affairs PATCH": lambda s, r: (
        "patch",
        _session_url(s),
        {"financial_affairs": {"l2_answer": "no"}},
        200,
    ),
    "property_affairs PATCH": lambda s, r: (
        "patch",
        _session_url(s),
        {"property_affairs": {"l13_answer": "no"}},
        200,
    ),
    "Continue to step 7": lambda s, r: (
        "post",
        _session_url(s, "update_step/"),
        {"current_step": 7},
        200,
    ),
    "contracts PUT": lambda s, r: (
        "put",
        _session_url(s, "contracts/"),
        [{"counterparty_name": "Metro Gym", "contract_type": "contract", "description": ""}],
        200,
    ),
    "contract POST": lambda s, r: (
        "post",
        _session_url(s, "contracts/"),
        {"counterparty_name": "Metro Gym", "contract_type": "contract", "description": ""},
        201,
    ),
    "contract DELETE": lambda s, r: (
        "delete",
        _session_url(s, f"contracts/{r['contract'].pk}/"),
        None,
        204,
    ),
    "codebtors PUT": lambda s, r: (
        "put",
        _session_url(s, "codebtors/"),
        [{"name": "Ana Ruiz", "relationship": "friend"}],
        200,
    ),
    "codebtor POST": lambda s, r: (
        "post",
        _session_url(s, "codebtors/"),
        {"name": "Ana Ruiz", "relationship": "friend"},
        201,
    ),
    "codebtor DELETE": lambda s, r: (
        "delete",
        _session_url(s, f"codebtors/{r['codebtor'].pk}/"),
        None,
        204,
    ),
    "filing-fee PUT": lambda s, r: (
        "put",
        _session_url(s, "filing-fee/"),
        {"payment_choice": "waiver"},
        200,
    ),
    # No schedule here (R-4): a teardown can empty the fee table a schedule is checked against.
    "filing-fee PUT, lines 17-19": lambda s, r: (
        "put",
        _session_url(s, "filing-fee/"),
        {
            "payment_choice": "waiver",
            "paid_anyone_answer": "yes",
            "paid_whom": ["attorney"],
            "paid_amount": "150.00",
        },
        200,
    ),
    "exemptions PUT": lambda s, r: (
        "put",
        _session_url(s, "exemptions/"),
        {"line_1": "federal"},
        200,
    ),
    "asset POST": lambda s, r: (
        "post",
        "/api/intake/assets/",
        {
            "session": s.pk,
            "ab_line": "3",
            "description": "Second car",
            "current_value": "2000.00",
            "amount_owed": "0",
        },
        201,
    ),
    "asset PATCH": lambda s, r: (
        "patch",
        f"/api/intake/assets/{r['asset'].pk}/",
        {"description": "Paid-off car"},
        200,
    ),
    "asset DELETE": lambda s, r: ("delete", f"/api/intake/assets/{r['asset'].pk}/", None, 204),
    "debt POST": lambda s, r: (
        "post",
        "/api/intake/debts/",
        {
            "session": s.pk,
            "creditor_name": "Lakeshore Medical Billing",
            "debt_type": "medical",
            "amount_owed": "120.00",
            "monthly_payment": "0.00",
        },
        201,
    ),
    "debt PATCH": lambda s, r: (
        "patch",
        f"/api/intake/debts/{r['debt'].pk}/",
        {"amount_owed": "900.00"},
        200,
    ),
    "debt DELETE": lambda s, r: ("delete", f"/api/intake/debts/{r['debt'].pk}/", None, 204),
    "scanned bill correction": lambda s, r: (
        "post",
        f"/api/documents/{r['bill'].pk}/validate/",
        {"fields": {"creditor_name": "Lakeshore Medical Billing"}},
        200,
    ),
    # Proves the lock, not the write: `ready` is in progress and below the median, so once the
    # lock is held _prepare refuses with IntakeNotFinished; `waited` is what the entry is for.
    "mark_pair_filed POST": lambda s, r: (
        "post",
        "/api/forms/mark_pair_filed/",
        {"session_id": s.pk},
        422,
    ),
}


@pytest.mark.parametrize("write", WRITES)
def test_every_intake_write_waits_for_a_save_in_progress(ready, write):
    # Also proves each write runs inside its own transaction: Postgres refuses a lock
    # taken outside one, which sqlite never does.
    user, session = ready
    method, url, body, expected = WRITES[write](session, _rows(session))

    def send():
        return getattr(_client(user), method)(url, body, format="json")

    with transaction.atomic():
        lock_session(session.pk)  # a save in progress
        sending, outcome = _on_its_own_thread(send)
        waited = _waits_on_a_lock(sending)
    response = _finished(sending, outcome)

    assert waited, f"{write} wrote without waiting for the save in progress"
    assert response.status_code == expected, response.content


@pytest.mark.parametrize(
    "write,row_serializer",
    [
        ("contracts PUT", intake_serializers.ExecutoryContractRowSerializer),
        ("codebtors PUT", intake_serializers.CodebtorRowSerializer),
        ("contract POST", intake_serializers.ExecutoryContractSerializer),
        ("codebtor POST", intake_serializers.CodebtorSerializer),
    ],
)
def test_a_list_save_checks_its_rows_while_it_holds_the_lock(ready, write, row_serializer):
    # A row check that reads the stored rows must see the last save's, so it runs inside the lock.
    user, session = ready
    method, url, body, expected = WRITES[write](session, _rows(session))
    checked = threading.Event()

    real_validate = row_serializer.validate

    def checks(self, attrs):
        checked.set()
        return real_validate(self, attrs)

    def send():
        return getattr(_client(user), method)(url, body, format="json")

    with patch.object(row_serializer, "validate", checks):
        with transaction.atomic():
            lock_session(session.pk)  # a save in progress
            sending, outcome = _on_its_own_thread(send)
            waited = _waits_on_a_lock(sending)
            checked_while_locked = checked.is_set()
        response = _finished(sending, outcome)

    assert response.status_code == expected, response.content
    assert waited, f"{write} wrote without waiting for the save in progress"
    assert not checked_while_locked, "the save checked its rows before it held the lock"
    assert checked.is_set()


def test_the_means_test_save_checks_its_rows_while_it_holds_the_lock(ready):
    # A debt deleted while the save waited must be a 400, not a foreign key error: the checks
    # read the stored rows only after the lock is held.
    user, session = ready
    car = linked_row(session, "3", description="Demo car")
    loan = linked_loan(session, car, Decimal("450.00"))
    body = {"debts": [{"id": loan.pk, "payments_left": 5}]}

    def send():
        return _client(user).put(_session_url(session, "means-test/"), body, format="json")

    with transaction.atomic():
        lock_session(session.pk)  # a save in progress
        sending, outcome = _on_its_own_thread(send)
        waited = _waits_on_a_lock(sending)
        loan.delete()
    response = _finished(sending, outcome)

    assert waited, "the means test save wrote without waiting for the save in progress"
    assert response.status_code == 400, response.content
    assert not SecuredDebtAnswers.objects.filter(debt_id=loan.pk).exists()


def test_the_means_test_save_reads_the_cars_after_it_holds_the_lock(ready):
    # The view's session prefetches its assets before the lock: a car deleted while the save
    # waited must be a 400, not a stored claim on a dead reference.
    user, session = ready
    car = linked_row(session, "3", description="Demo car")
    body = {"vehicle_claims": {f"asset-{car.pk}": "yes"}}

    def send():
        return _client(user).put(_session_url(session, "means-test/"), body, format="json")

    with transaction.atomic():
        lock_session(session.pk)  # a save in progress
        sending, outcome = _on_its_own_thread(send)
        waited = _waits_on_a_lock(sending)
        car.delete()
    response = _finished(sending, outcome)

    assert waited, "the means test save wrote without waiting for the save in progress"
    assert response.status_code == 400, response.content
    assert not MeansTestAnswers.objects.filter(session=session).exists()


def test_a_means_test_save_that_waited_keeps_what_the_save_before_it_stored(ready):
    # The step's answers are one record, written back whole, with the counter that keeps a
    # spouse vehicle's id from being reused. Read before the lock, this save would write its
    # old copy over the line 16 figure just stored and hand out the same id again.
    user, session = ready
    MeansTestAnswers.objects.create(session=session)
    body = {
        "line_17": "20.00",
        "spouse_vehicles": [
            {"ref": "new-1", "description": "Demo truck", "leased": "no", "claimed": "yes"}
        ],
    }

    def send():
        return _client(user).put(_session_url(session, "means-test/"), body, format="json")

    with transaction.atomic():
        lock_session(session.pk)  # a save in progress
        sending, outcome = _on_its_own_thread(send)
        waited = _waits_on_a_lock(sending)
        record = MeansTestAnswers.objects.get(session=session)
        record.merge({"line_16": "10.00"})
        record.new_spouse_ref("spouse_vehicles")  # that save added a vehicle: spouse-1 is taken
        record.save()
    response = _finished(sending, outcome)

    assert waited, "the means test save wrote without waiting for the save in progress"
    assert response.status_code == 200, response.content
    stored = MeansTestAnswers.objects.get(session=session).get_answers()
    assert stored.get("line_16") == "10.00", "the earlier save's answer was lost"
    assert stored["line_17"] == "20.00"
    assert [row["ref"] for row in stored["spouse_vehicles"]] == ["spouse-2"]


def test_a_spouse_loan_naming_a_debt_the_save_before_it_made_secured_is_refused(ready):
    # A spouse's loan may name only a debt Amounts Owed doesn't list as secured, or Form
    # 122A-2 would count its payment twice. Which debts those are is read under the lock.
    user, session = ready
    card = complete_debt(session)
    body = {"spouse_loans": [{"on_amounts_owed": "yes", "debt": card.pk}]}

    def send():
        return _client(user).put(_session_url(session, "means-test/"), body, format="json")

    with transaction.atomic():
        lock_session(session.pk)  # a save in progress
        sending, outcome = _on_its_own_thread(send)
        waited = _waits_on_a_lock(sending)
        debt = DebtInfo.objects.get(pk=card.pk)
        debt.is_secured = True
        debt.save()
    response = _finished(sending, outcome)

    assert waited, "the means test save wrote without waiting for the save in progress"
    assert response.status_code == 400, response.content
    assert response.json() == {"spouse_loans": {"0": {"debt": [NOT_AN_OPEN_DEBT]}}}
    assert not MeansTestAnswers.objects.filter(session=session).exists()


def test_a_means_test_save_measures_its_boxes_under_the_marriage_answer_stored_before_it(ready):
    # Line 3's boxes print only for a filer married together. If that answer was saved while
    # this save waited, a purpose too long for its box must be refused now, not at Generate.
    user, session = ready
    body = {"line_3_answer": "yes", "line_3_rows": [{"purpose": "Demo " * 30, "amount": "10.00"}]}

    def send():
        return _client(user).put(_session_url(session, "means-test/"), body, format="json")

    with transaction.atomic():
        lock_session(session.pk)  # a save in progress
        sending, outcome = _on_its_own_thread(send)
        waited = _waits_on_a_lock(sending)
        income = IncomeInfo.objects.get(session=session)
        income.marital_status = "married_together"
        income.save()
    response = _finished(sending, outcome)

    assert waited, "the means test save wrote without waiting for the save in progress"
    assert response.status_code == 400, response.content
    assert response.json() == {"line_3_rows": {"0": {"purpose": [MEANS_TOO_LONG]}}}
    assert not MeansTestAnswers.objects.filter(session=session).exists()


def test_a_save_of_the_same_debt_answer_stored_while_it_waited_stamps_no_new_day(ready):
    # The dashboard tells the filer the day they last answered the secured debts' questions.
    # A second press of Continue changes no answer, so it must not move that day.
    user, session = ready
    car = linked_row(session, "3", description="Demo car")
    loan = linked_loan(session, car, Decimal("450.00"))
    body = {"debts": [{"id": loan.pk, "payments_left": 5}]}

    def send():
        return _client(user).put(_session_url(session, "means-test/"), body, format="json")

    with transaction.atomic():
        lock_session(session.pk)  # a save in progress
        sending, outcome = _on_its_own_thread(send)
        waited = _waits_on_a_lock(sending)
        SecuredDebtAnswers.objects.create(debt=loan, payments_left="5")
    response = _finished(sending, outcome)

    assert waited, "the means test save wrote without waiting for the save in progress"
    assert response.status_code == 200, response.content
    assert SecuredDebtAnswers.objects.get(debt=loan).payments_left == "5"
    assert MeansTestAnswers.objects.get(session=session).debts_answered_on is None


def test_a_partial_claim_is_checked_against_what_the_save_before_it_stored(ready):
    # A row sent with only its id and a figure is judged against the stored claim. A claim
    # of the full fair market value takes no dollar figure, even one made while this waited.
    user, session = ready
    car = linked_row(session, "3", description="Demo car")
    claim = ExemptionClaim.objects.create(
        session=session, asset=car, amount_kind="dollars", amount=Decimal("100.00")
    )
    answers = ExemptionAnswers.objects.get(session=session)  # ready's "not claiming"
    answers.no_claims = False
    answers.save()
    body = {"claims": [{"id": claim.pk, "amount": "5.00"}]}

    def send():
        return _client(user).put(_session_url(session, "exemptions/"), body, format="json")

    with transaction.atomic():
        lock_session(session.pk)  # a save in progress
        sending, outcome = _on_its_own_thread(send)
        waited = _waits_on_a_lock(sending)
        stored = ExemptionClaim.objects.get(pk=claim.pk)
        stored.amount_kind = "fair_market_value"
        stored.amount = None
        stored.save()
    response = _finished(sending, outcome)

    assert waited, "the exemptions PUT ran while the save was in progress"
    assert response.status_code == 400, response.content
    assert response.json() == {"claims": {"0": {"amount": [FAIR_MARKET_VALUE_AMOUNT_REFUSAL]}}}
    after = ExemptionClaim.objects.get(pk=claim.pk)
    assert (after.amount_kind, after.amount) == ("fair_market_value", None)


def test_an_exemptions_save_that_waited_keeps_the_answers_stored_before_it(ready):
    # A save sets only the answers it sends, but writes the whole record back. Read before
    # the lock, it would undo the line 3 answer stored while it waited.
    user, session = ready

    def send():
        return _client(user).put(
            _session_url(session, "exemptions/"), {"line_1": "federal"}, format="json"
        )

    with transaction.atomic():
        lock_session(session.pk)  # a save in progress
        sending, outcome = _on_its_own_thread(send)
        waited = _waits_on_a_lock(sending)
        answers = ExemptionAnswers.objects.get(session=session)  # line 3 is "no" so far
        answers.line_3 = "yes"
        answers.save()
    response = _finished(sending, outcome)

    assert waited, "the exemptions PUT ran while the save was in progress"
    assert response.status_code == 200, response.content
    after = ExemptionAnswers.objects.get(session=session)
    assert (after.line_1, after.line_3) == ("federal", "yes")
