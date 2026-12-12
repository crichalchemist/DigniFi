# Step 5-0a: Uploads That Work — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** An upload is read whenever any configured reader can read it, the filer is told the truth when none can, and a filer can come back to uploads from any later step.

**Architecture:**

- **Reading:** `DocumentProcessor` prepares the text or page images once, then hands them to a `ReaderChain`. The chain tries the configured hosted slots in order, then a local Tesseract reader, under one deadline. A per-process memory skips slots that failed recently.
- **Recording:** the chain's outcome (who read it, or why nobody could) is stored on `OCRResult` and serialized to the page.
- **The page:** it builds its disclosure from a configuration-only `readers` endpoint, lists earlier uploads, offers "Try again" where the file is kept, and returns the filer to the step they left.

**Tech Stack:**

- Backend: Django 5.0 and DRF, the `openai` and `google-genai` SDKs, PyMuPDF and Pillow, and Tesseract 5 run as a subprocess.
- Frontend: React 19, TypeScript and Vite, with vitest and MSW for tests.

**Spec:** `docs/superpowers/specs/2026-12-11-step5-0a-uploads-design.md`. Read it whole; the words in §9.1 are owner-approved and used verbatim.

## Global Constraints

**Logging and privacy:**

- Never put a key, a provider's error text, a filer's value or OCR text in a log, in `error_message` or in a response. Logs carry the slot, the exception class, `status_code` and `code` only, with no `exc_info` (DIG-105).
- `error_message` and `extracted_data` are never serialized. Raw OCR text is never stored.

**Synthetic data only:**

- Every test document is invented and carries "SYNTHETIC TEST DOCUMENT".
- Never open `backend/media/`. Never read a `.env` file. No test calls a hosted model.

**The no-AI reader's rules:**

- It never sets `creditor_type` to `auto_loan` or `mortgage`.
- A blank amount beats a guessed one. An amount comes only from the high-trust labels: Amount due, Total amount due, Balance due, New balance, Current balance, Pay this amount, Total due. With two such labels that disagree, the amount stays blank.

**Fall-through and timing:**

- No fall-through on a refusal, `content_filter`, 400, 422, a Gemini `ClientError` 400, or a non-JSON reply.
- `OCR_DEADLINE_SECONDS` defaults to 25, counted from request arrival.
- `OCR_CALL_TIMEOUT_SECONDS` defaults to 8.
- A hosted call starts only while at least 4 s remain. It is capped at min(call timeout, remaining − 3 s).
- Hosted clients use `max_retries=0`.
- The memory keeps a slot open 600 s after a lasting failure (429 billing or quota codes, 401, 403, 404) and 60 s after a passing one.

**Slot 1 and fixed names:**

- When slot 1 is `openai` with no `OCR_BASE_URL`, its client is built without `base_url`, so the SDK still reads `OPENAI_BASE_URL` (the CI fake-OpenAI journey depends on this). Every other client gets an explicit `base_url`.
- Provider names: `openai`, `gemini`, `openrouter`. OpenRouter's base URL is `https://openrouter.ai/api/v1` and its default model is `openai/gpt-4o`.
- `ocr_provider` values: `pending` (at upload), `openai`, `gemini`, `openrouter`, `local`, `none`.
- Failure reasons: `nothing_found`, `processing_error`, `service_unavailable`, `no_reader`.

**The page's locator contract stays:**

- The h1 "Upload your documents", the zone names `${label}: drop files here or click to upload`, and `<ul aria-label="Upload queue">`.
- A read row's status stays exactly "✓ Done".
- The button reads "Skip for now", then "Continue" (this visit's queue only), and the page keeps one `role="status"` and one `role="alert"`.
- The detour after step 1 is unchanged. "Add documents" is a link whose name never matches `/continue/i` or `/complete/i`.

**Copy:**

- New sentences go in `frontend/src/constants/copy.ts` with the prefix `UPLOAD_`, never `PAYSTUB_`.
- Each carries `// DRAFT: counsel C-48`, scores grade 9 or below, and uses the §9.1 text verbatim.

**Working rules:**

- Backend tests run in this worktree's own venv against `config.settings.test` (sqlite). Never use the `forms-step4b-ii` compose stack: it holds real data.
- The venv does not exist yet. Task 1 Step 0 creates it: `cd backend && python3.11 -m venv .venv && .venv/bin/pip install -r requirements/test.txt`.
- Every backend command below runs from `backend/` as `.venv/bin/python -m pytest …`.
- Postgres-marked tests run against a throwaway Postgres container started for the run, never the owner's.

**Tests never depend on the machine:**

- `config/settings/test.py` pins these to `""`: `OPENAI_API_KEY`, `GEMINI_API_KEY`, `OCR_API_KEY`, `OCR_API_KEY_2`, `OCR_PROVIDER_2`, `OCR_BASE_URL` and `OCR_BASE_URL_2`. It also pins `OCR_LOCAL = "off"`.
- A test that needs a key, a second slot or the local reader turns it on through the `settings` fixture.
- An autouse fixture in the root `backend/conftest.py` resets `readers.MEMORY` before each test.
- Git: `/opt/local/bin/git`, one plain command per call, from the worktree root. Never stage `.superpowers/`, `.claude/` or `.serena/`. No agent attribution trailer in commit messages.

## Review Focus

1. **A photo uploaded where the no-AI reader handles text PDFs only and no AI company is configured.** The row shows R7 with no "Try again", never "try again later". Pinned in Task 3: `test_a_photo_with_only_a_text_pdf_reader_is_no_reader`.
2. **Two browser tabs press "Try again" on one row.** One reads; the other gets a 409 and no second draft debt. Pinned in Task 6: `test_a_second_reread_while_one_runs_is_refused`.
3. **A bill's OCR drops a leading digit ("$1,034.81" read as "$,034.81" or "034.81").** The amount is left blank, never 34.81. Pinned in Task 4: `test_a_dropped_leading_digit_leaves_the_amount_blank`.
4. **A returning filer whose earlier upload is still `processing` because the worker died.** The row shows E2, not a spinner forever. Pinned in Task 6 (`test_a_stuck_row_is_listed_as_service_unavailable`) and Task 9 (`shows an earlier upload that never finished`).
5. **"Add documents" pressed while the step has an unsaved edit and the save fails.** The filer stays on the step with the save error and loses nothing. Pinned in Task 10: `stays on the step when the save before leaving fails`.

---

## File map

Backend, under `backend/`:

- Modify `config/settings/base.py` and `config/settings/production.py`: the slot settings, timing, `OCR_LOCAL`, `UPLOADS_PERSIST`.
- Create `apps/documents/services/readers.py`, holding:
  - `Slot` and `build_readers()`, the reader list from the settings;
  - `falls_through()`;
  - `SlotMemory`;
  - `Deadline`;
  - `ReaderChain`.
- Modify `apps/documents/services/providers/base.py` (`ModelRefused`, `AllReadersFailed`), `openai_provider.py` and `gemini.py`: each takes a key, a base URL and a timeout.
- Modify `apps/documents/services/processor.py`: prepare once, then call the chain. `ExtractionResult` gains its outcome fields.
- Create `apps/documents/services/local_reader/`:
  - `__init__.py` (`LocalReader`);
  - `ocr.py` (Tesseract and preprocessing);
  - `money.py`;
  - `bill.py`;
  - `credit_report.py`;
  - `paystub.py`.
- Modify `apps/documents/models.py` and add the migration `0007_reader_outcomes.py`.
- Modify `apps/documents/views.py`, `apps/documents/services/aggregator.py` and `apps/documents/urls.py` (if the router needs it).
- Tests in `apps/documents/tests/`: `test_readers.py`, `test_reader_chain.py`, `test_local_rules.py`, `test_local_ocr.py`, `test_reader_endpoints.py`, `local_cases/*.json`, and edits to `test_provider_selection.py` and `test_processing_outcomes.py`.
- Modify `backend/Dockerfile`, `Dockerfile.heroku`, `.github/workflows/ci.yml`, `.env.example`, `backend/.env.example`.

Frontend, under `frontend/src/`:

- `types/api.ts`, `api/client.ts`, `test/mocks/handlers.ts`.
- `constants/copy.ts`, `test/upl-upload-copy.test.ts`.
- `pages/DocumentUploadPage.tsx`, `components/documents/UploadQueue.tsx`, and a new `components/documents/EarlierUploads.tsx`.
- `components/wizard/WizardLayout.tsx`, `pages/IntakeWizard.tsx`, `components/wizard/steps/scheduleI/EmploymentBlock.tsx`, `components/wizard/steps/DebtsStep.tsx`.

Docs: `CLAUDE.md` (the gotchas this changes).

---

### Task 1: Settings, slots and providers that take their own key

**Files:**

- Modify: `backend/config/settings/base.py:249-276`, `backend/config/settings/production.py`
- Modify: `backend/apps/documents/services/providers/base.py`, `openai_provider.py`, `gemini.py`
- Create: `backend/apps/documents/services/readers.py` (this task adds `Slot` and `build_readers` only)
- Modify: `backend/apps/documents/views.py:37-55` (`_get_processor` uses `build_readers`)
- Test: `backend/apps/documents/tests/test_readers.py`, `test_provider_selection.py`

**Interfaces:**

- Produces:

  - Settings: `OCR_PROVIDER`, `OCR_API_KEY`, `OCR_MODEL`, `OCR_BASE_URL`, `OCR_PROVIDER_2`, `OCR_API_KEY_2`, `OCR_MODEL_2`, `OCR_BASE_URL_2`, `OCR_LOCAL` (`"auto"` | `"off"`), `OCR_DEADLINE_SECONDS = 25`, `OCR_CALL_TIMEOUT_SECONDS = 8`, `UPLOADS_PERSIST` (True in base, False in production).
  - `@dataclass(frozen=True) class Slot: name: str; provider: BaseOCRProvider` (the name is `"openai"`, `"gemini"` or `"openrouter"`).
  - `build_readers() -> tuple[list[Slot], LocalReader | None]`. It raises `ImproperlyConfigured` for an unknown provider name. In this task the second item is always `None`; Task 4 fills it.
  - `OpenAIProvider(model: str, api_key: str, base_url: str | None, timeout: float)`. A `base_url` of None means the SDK's own environment reading.
  - `GeminiProvider(model: str, api_key: str, base_url: str | None, timeout: float)`. It is built with `genai.Client(api_key=..., http_options=types.HttpOptions(timeout=int(seconds * 1000), base_url=...))`: genai's timeout is in milliseconds, and genai has no `max_retries`.
  - `class ModelRefused(EmptyModelReply)`, raised by `OpenAIProvider._complete` when the refusal is present or `finish_reason == "content_filter"`.
  - `class AllReadersFailed(RuntimeError)`, whose `str()` is a token-only trail.
  - Each provider's `extract(images, prompt, *, deadline: "Deadline | None" = None)` caps each SDK call at `min(OCR_CALL_TIMEOUT_SECONDS, deadline.remaining() - 3)`. `OpenAIProvider._complete`'s one empty-reply retry runs only while `deadline.remaining() >= 4`, so one slot never spends two full call timeouts. `Deadline` lands in `readers.py` in this task: `Deadline(seconds: float, clock=time.monotonic)`, with `remaining() -> float`.

- [ ] **Step 0: Set up.** Create the venv (Global Constraints). Pin the test settings and add the autouse `MEMORY` reset; `MEMORY` itself arrives in Task 2, so the fixture lands with it. Confirm the documents suite passes before any change: `.venv/bin/python -m pytest --ds=config.settings.test apps/documents -q`.
- [ ] **Step 1: Write the failing tests** in `test_readers.py`:

  - `test_today_settings_build_one_openai_slot` (only `OPENAI_API_KEY` set, `OCR_PROVIDER` unset → one slot named `openai`);
  - `test_a_second_slot_is_built_from_ocr_provider_2` (`OCR_PROVIDER_2="openrouter"`, `OCR_API_KEY_2="sk-test"` → two slots; slot 2's client `base_url` is `https://openrouter.ai/api/v1/` and its model is `openai/gpt-4o`);
  - `test_a_slot_with_no_key_is_skipped_not_a_keyerror` (no keys anywhere → `[]`, no exception; DIG-115);
  - `test_slot_one_openai_without_base_url_keeps_the_sdk_env` (`monkeypatch.setenv("OPENAI_BASE_URL", "http://127.0.0.1:4010/v1")` → slot 1 client `base_url` starts with `http://127.0.0.1:4010`);
  - `test_openrouter_ignores_openai_base_url` (same env var → slot 2 base_url is still OpenRouter's);
  - `test_hosted_clients_never_retry_on_their_own`: `client.max_retries == 0` on OpenAI-SDK slots. A Gemini slot's `HttpOptions` has no `retry_options`, and its `timeout` is 8000.
  - `test_an_empty_reply_is_retried_only_with_time_left`: a fake client returns an empty reply. With 10 s remaining it is called twice; with 3.5 s remaining after the first call, only once.
  - `test_an_unknown_provider_name_is_improperly_configured`.

  In `test_openai_provider.py`, add `test_a_refusal_raises_model_refused` and `test_a_content_filter_raises_model_refused`: `isinstance(exc, ModelRefused)`, and the message carries no refusal text.

- [ ] **Step 2: Run** `cd backend && python -m pytest --ds=config.settings.test apps/documents/tests/test_readers.py apps/documents/tests/test_openai_provider.py -q`. Expected: the new tests FAIL (ImportError or AssertionError).
- [ ] **Step 3: Implement the settings, `Slot`, `build_readers()`, the provider constructors and `ModelRefused`.**
  - Read keys from settings, never `os.environ`. Slot 1's key is `OCR_API_KEY`, else `OPENAI_API_KEY` / `GEMINI_API_KEY` by provider.
  - Remove `OCR_TIMEOUT_SECONDS` and `OCR_MAX_RETRIES` (DIG-32).
  - `_get_processor()` now builds `DocumentProcessor(slots, local)` from `build_readers()`. The processor still uses only `slots[0]` until Task 3.
  - Update every test that builds a provider or a processor the old way, keeping each test's intent. Read keys through `settings`, and pass `api_key`, `base_url` and the deadline explicitly:
    - `test_provider_selection.py` (five tests);
    - `test_openai_provider.py`;
    - `test_gemini_provider.py`;
    - `test_processor.py`;
    - the `openai_client` fixture in `test_processing_outcomes.py`.
- [ ] **Step 4: Run** the same command plus `apps/documents/tests/test_provider_selection.py`. Expected: PASS.
- [ ] **Step 5: Commit** `feat(documents): OCR slots from settings, each provider with its own key (DIG-488, DIG-115, DIG-32)`.

### Task 2: Which failures move on, and the memory of failed slots

**Files:**

- Modify: `backend/apps/documents/services/readers.py`
- Test: `backend/apps/documents/tests/test_readers.py`

**Interfaces:**

- Produces:

  - `falls_through(exc: BaseException) -> bool`.
  - `failure_token(slot: str, exc: BaseException) -> str` (e.g. `"openai:RateLimitError(429,billing_not_active)"`).
  - `is_lasting(exc: BaseException) -> bool`.
  - `class SlotMemory`, with `__init__(clock: Callable[[], float] = time.monotonic)`, `is_open(slot: str) -> bool` and `record(slot: str, exc: BaseException) -> None`.
  - A module-level `MEMORY = SlotMemory()`.

- [ ] **Step 1: Write the failing tests.** Build real SDK exceptions: `openai.RateLimitError("x", response=httpx.Response(429, request=httpx.Request("POST", "https://x")), body={"error": {"code": "billing_not_active"}})`, likewise `AuthenticationError` (401), `PermissionDeniedError` (403), `NotFoundError` (404), `InternalServerError` (500), `BadRequestError` (400), `UnprocessableEntityError` (422), `APITimeoutError`, `APIConnectionError`, and `google.genai.errors.ClientError` / `ServerError` built with `code`. Tests:
  - `test_falls_through_on_outages_and_bad_keys`: parametrized; 429 (two codes), 401, 403, 404, 500, timeout, connection, genai `ServerError` 503, genai `ClientError` 429, and `EmptyModelReply("model reply was empty (finish_reason=stop, refusal=absent)")` all give True.
  - `test_never_falls_through_on_what_would_fail_anywhere`: 400, 422, `ModelRefused`, genai `ClientError` 400 and `json.JSONDecodeError` give False.
  - `test_failure_token_carries_no_message_text`: the token for a 429 whose message is `"sk-SECRET quota for org-PRIVATE"` contains neither `SECRET` nor `PRIVATE`.
  - `test_a_lasting_failure_keeps_a_slot_open_ten_minutes`: billing 429 at t=0; `is_open` is True at 599 s and False at 601 s.
  - `test_a_passing_failure_keeps_a_slot_open_one_minute`: 500 at t=0; True at 59 s, False at 61 s.
- [ ] **Step 2: Run** `.venv/bin/python -m pytest --ds=config.settings.test apps/documents/tests/test_readers.py -q`. Expected: FAIL.
- [ ] **Step 3: Implement.** Add the autouse fixture to the root `backend/conftest.py`: `readers.MEMORY = SlotMemory()` before each test, so the intake app's upload tests are covered too. Read only the class, `status_code`, `body["error"]["code"]` (openai) and `code` (genai), never `str(exc)`. Lasting means a 429 whose code is `billing_not_active`, `insufficient_quota` or `quota_exceeded`, or a 401, 403 or 404. Gemini's 400 is not lasting and doesn't fall through: comment it as a known limit.
- [ ] **Step 4: Run** again. Expected: PASS.
- [ ] **Step 5: Commit** `feat(documents): fall-through rules and a per-process memory of failed OCR slots`.

### Task 3: The reader chain, the deadline and recorded outcomes

**Files:**

- Modify: `backend/apps/documents/services/readers.py` (`Deadline`, `ReaderChain`), `services/processor.py`, `views.py` (`_run_processing`, `upload`), `models.py`
- Create: `backend/apps/documents/migrations/0007_reader_outcomes.py`
- Test: `backend/apps/documents/tests/test_reader_chain.py`, `test_processing_outcomes.py`, `test_processor.py`, `backend/apps/intake/tests/test_session_lock.py` (its `run_processing_then_close` wrapper becomes `(*args, **kwargs)`)

**Interfaces:**

- Consumes: `Slot`, `build_readers`, `Deadline`, `falls_through`, `failure_token`, `SlotMemory`, `ModelRefused` and `AllReadersFailed` (Tasks 1-2). `LocalReader` is a protocol here: `read(text: str, images: list[bytes], doc_type: str, budget: float) -> ExtractionResult`, plus the instance attribute `handles_images: bool`.
- Produces:

  - `_run_processing(doc_id: int, deadline: Deadline | None = None)`. With None it makes a fresh `Deadline(OCR_DEADLINE_SECONDS)`, so existing callers keep working.
  - `ExtractionResult` gains these fields:
    - `reader: str = ""` (`openai`|`gemini`|`openrouter`|`local`|`none`);
    - `failure: str = ""` (`""`|`service_unavailable`|`no_reader`|`processing_error`|`nothing_found`);
    - `incomplete: bool = False`;
    - `read_locally: bool = False`.
  - `DocumentProcessor(slots: list[Slot], local: LocalReader | None, memory: SlotMemory = MEMORY)`, with `process(file_bytes, mime_type, doc_type, deadline: Deadline) -> ExtractionResult`.
  - `OCRFailureReason` gains `SERVICE_UNAVAILABLE = "service_unavailable"` and `NO_READER = "no_reader"`.
  - `OCRResult` gains:
    - `incomplete = BooleanField(default=False)`;
    - `drafts_added = PositiveIntegerField(default=0)`;
    - `processing_started_at = DateTimeField(null=True)`, set when a read starts (at upload and at each reread);
    - `unfinished = BooleanField(default=False)`, true only on a row Task 6's stale rule released.
  - The `ocr_provider` default becomes `"pending"`, and `upload` creates the row with `ocr_provider="pending"` instead of the setting.
  - Migration `0007` alters the choices and the default and adds the four fields.

- [ ] **Step 1: Write the failing tests** in `test_reader_chain.py`. Use fake slots whose `extract` raises or returns, a fake local reader and an injected clock.

  - `test_slot_two_reads_when_slot_one_is_out_of_billing`: slot 1 raises a billing 429 and slot 2 returns a bill JSON. The result has `reader == "openrouter"`, and slot 2 received the same `images` and `prompt` that slot 1 did.
  - `test_a_refusal_never_reaches_the_next_company`: slot 1 raises `ModelRefused`. Slot 2's `extract` is never called, and `failure == "processing_error"`.
  - `test_a_hosted_answer_with_nothing_in_it_ends_the_list` (C2): slot 1 returns `{"creditor_name": null}`. Slot 2 and local are not called, and `reader == "openai"`.
  - `test_every_reader_down_is_service_unavailable`: both slots raise 503 and there is no local reader. `failure == "service_unavailable"`, `reader == "none"`, and `error` matches `^openai:InternalServerError\(500\); openrouter:InternalServerError\(500\)$`.
  - `test_local_finding_nothing_after_hosted_failures_is_service_unavailable` (C3): `failure == "service_unavailable"` and `reader == "none"`, never `"local"`.
  - `test_every_slot_skipped_and_no_local_is_service_unavailable`: both slots are open in memory and there is no local reader. The trail is `openai:skipped(open); openrouter:skipped(open)`.
  - `test_a_text_pdf_is_read_locally_without_tesseract`: no slots, `LocalReader(handles_images=False)`, a text-layer bill PDF → `reader == "local"`, and the creditor is read.
  - `test_local_reads_when_both_slots_fail`: `reader == "local"` and `read_locally` is True.
  - `test_an_open_slot_is_skipped_without_a_call`.
  - `test_a_hung_slot_hands_off_inside_the_budget`: with a clock that advances 8 s per hosted call and a 25 s deadline, the local reader still runs, and no hosted call starts with under 4 s remaining.
  - `test_no_readers_at_all_is_no_reader`.
  - `test_a_photo_with_only_a_text_pdf_reader_is_no_reader` (Review Focus 1): no slots, local `handles_images=False`, a JPEG → `failure == "no_reader"`.

  In `test_processing_outcomes.py`, add:

  - `test_the_reader_that_answered_is_recorded` (`ocr_provider == "openrouter"`, `processing_duration > 0`);
  - `test_a_service_outage_is_stored_as_service_unavailable` (status `failed`, `failure_reason == "service_unavailable"`, `error_message` equal to the trail);
  - `test_fall_through_logs_carry_class_and_code_only` (caplog; no `exc_info`, no message text).

- [ ] **Step 2: Run** `python -m pytest --ds=config.settings.test apps/documents/tests/test_reader_chain.py apps/documents/tests/test_processing_outcomes.py -q`. Expected: FAIL.
- [ ] **Step 3: Implement.**
  - Create `Deadline` in `upload` at request entry and pass it into `_run_processing(doc_id, deadline)`.
  - The processor prepares the input (text layer ≥ 30 characters, else up to 3 page images) before the chain. The text handed to the local reader is the full text layer, never cut at 4000 characters.
  - In the chain:
    - Skip a slot whose memory is open.
    - Skip a hosted slot when `remaining() < 4`. Otherwise call with `timeout=min(OCR_CALL_TIMEOUT_SECONDS, remaining() - 3)`.
    - On `falls_through`, record the failure in memory, log one line and continue. On any other exception, stop with `processing_error`.
    - After the hosted slots, run the local reader if present and able to take the input, with `budget=max(remaining() - 3, 0)`.
  - `_run_processing` maps `failure` to `OCRFailureReason` and sets `ocr_provider = result.reader` and `processing_duration`. At its start it clears `failure_reason`, `error_message`, `incomplete`, `drafts_added` and `unfinished`, so a reread never keeps the last attempt's outcome.
  - `error_message` gets `AllReadersFailed`'s trail on `service_unavailable`, `EmptyModelReply`'s text as today, and otherwise the exception's class name as today. The existing empty-reply outcome test changes: an empty reply after the retry now falls through, so with one slot it expects `service_unavailable` and the trail `openai:EmptyModelReply`.
  - Generate the migration with `python manage.py makemigrations documents --name reader_outcomes`.
- [ ] **Step 4: Run** the two files, then the whole documents app: `.venv/bin/python -m pytest --ds=config.settings.test apps/documents -q`. Expected: PASS. Then run the lock test against a throwaway Postgres (`DJANGO_SETTINGS_MODULE=config.settings.test_postgres DATABASE_URL=<throwaway> .venv/bin/python -m pytest -m postgres apps/intake/tests/test_session_lock.py`). Expected: PASS, not a hang.
- [ ] **Step 5: Commit** `feat(documents): read through an ordered list of readers under one deadline (DIG-488, DIG-29)`.

### Task 4: The no-AI reader: Tesseract and the rules

**Files:**

- Create: `backend/apps/documents/services/local_reader/{__init__,ocr,money,bill,credit_report,paystub}.py`
- Create: `backend/apps/documents/tests/local_cases/{bills,credit_reports,paystubs}.json`
- Modify: `backend/apps/documents/services/readers.py`. Under `OCR_LOCAL == "auto"`, `build_readers` always returns `LocalReader(handles_images=shutil.which("tesseract") is not None)`, and it returns None only under `"off"`. Without Tesseract the reader still reads text-layer PDFs; this is the spec's `text_pdf` mode (Q7, §6 condition 2), which supersedes §5.1's "only when … finds the program".
- Modify: `backend/requirements/base.txt`: add Pillow, pinned with `==` to the release pip resolves today.
- Test: `backend/apps/documents/tests/test_local_rules.py`, `test_local_ocr.py`

**Interfaces:**

- Consumes: the `LocalReader` protocol and `ExtractionResult` (Task 3).
- Produces:

  - `parse_money(text: str) -> Decimal | None`, a strict pattern: optional `$`, digits with comma groups of exactly three, exactly two decimals. Anything else gives None.
  - `read_bill(text: str) -> dict`, with keys `creditor_name`, `amount_owed` (str or absent), `account_number`, `creditor_type`.
  - `read_credit_report(text: str) -> tuple[dict, bool]`, giving `{"tradelines": [...]}` and `incomplete`.
  - `read_paystub(text: str) -> dict`, giving `{"employer_name": ...}` only.
  - `ocr_images(images: list[bytes], budget: float) -> str`.
  - `class LocalReader(handles_images: bool)`, implementing the `read(...)` of Task 3. With `handles_images=False`, images are never sent to `ocr_images`.
  - A `build_readers` test that monkeypatches `shutil.which` to None expects a reader with `handles_images is False`. With `OCR_LOCAL="off"` it expects None.

- [ ] **Step 1: Write the case files and the failing rules tests.**
  - **The corpus:** a second synthetic corpus written for these tests, never copied from `.superpowers/step5-0a/spike/`. About 15 bills, 8 stubs and 6 reports, as text. Each case is `{"name", "text", "expect"}`.
  - **Tests in `test_local_rules.py`:**
    - `test_bill_cases` and `test_credit_report_cases`: parametrized over the case files, asserting each `expect` exactly.
    - `test_a_dropped_leading_digit_leaves_the_amount_blank` (Review Focus 3): `"Amount due $,034.81"` and `"Amount due 034.81"` give no `amount_owed`.
    - `test_previous_balance_beside_amount_due_takes_amount_due`.
    - `test_minimum_payment_and_credit_limit_are_never_the_amount`.
    - `test_two_disagreeing_amount_labels_leave_it_blank`.
    - `test_a_logo_only_header_invents_no_creditor`.
    - `test_car_loan_wording_never_gives_auto_loan`: no case in any file yields `auto_loan` or `mortgage`.
    - `test_a_half_parsed_report_block_is_dropped_and_marks_incomplete`.
    - `test_a_paystub_reads_only_the_employer`: keys are exactly `{"employer_name"}`.
  - **Tests in `test_local_ocr.py`:**
    - `test_tesseract_reads_a_rendered_synthetic_bill`: build with `builders.text_pdf`, render at 150 dpi, then `LocalReader().read("", images, "creditor_bill", 20)` gives the case's creditor and amount. Mark it `@pytest.mark.skipif(shutil.which("tesseract") is None, reason="tesseract not on PATH")` so it skips with a visible reason.
    - `test_ocr_respects_its_budget`: a fake subprocess that sleeps, `budget=0.5` → returns `""` within 1 s.
- [ ] **Step 2: Run** `python -m pytest --ds=config.settings.test apps/documents/tests/test_local_rules.py apps/documents/tests/test_local_ocr.py -q -rs`. Expected: FAIL.
- [ ] **Step 3: Implement.**
  - **`ocr.py`:**
    - Convert each image to grayscale and apply `ImageOps.autocontrast`. Upscale 2x when the long side is under 1600 px, then cap the long side at 2500 px.
    - Run `tesseract stdin stdout --psm 6 -l eng` through `subprocess.run`, with `timeout` from the remaining budget split across pages.
    - On a timeout, return what has been read so far. Raw text is never logged.
  - **The rules:**
    - Boilerplate lines, the keyword sets and the label lists are the implementer's, within the Global Constraints.
    - The bill's type keywords map to `medical`, `credit_card`, `utility` and `student_loan`, else `other`.
    - A report block needs a creditor name and a balance labelled as the balance.
- [ ] **Step 4: Run** again. Expected: PASS, with the Tesseract test passing on this Mac (5.5.5 at `/opt/local/bin/tesseract`).
- [ ] **Step 5: Commit** `feat(documents): a reader with no hosted model, Tesseract plus fail-closed rules (DIG-620)`.

### Task 5: Local findings land as drafts, with incomplete and drafts_added

**Files:**

- Modify: `backend/apps/documents/views.py` (`_record_findings`, `_run_processing`), `services/aggregator.py`
- Test: `backend/apps/documents/tests/test_processing_outcomes.py`, `test_aggregator.py`

**Interfaces:**

- Consumes: `ExtractionResult.read_locally` and `.incomplete` (Task 3); the `OCRResult` fields `incomplete` and `drafts_added` (Task 3).
- Produces: `_record_findings(doc, result) -> int | None`. None means nothing found; an int is the number of draft debts added. `ocr.drafts_added` and `ocr.incomplete` are stored.

- [ ] **Step 1: Write the failing tests:**

  - `test_a_local_paystub_with_an_employer_counts_as_read`: status `completed`, and the session read's `paystub_employer_name` is the name;
  - `test_a_local_paystub_without_an_employer_is_nothing_found`;
  - `test_drafts_added_counts_the_debts_an_upload_made` (a bill gives 1; a report with 3 non-zero accounts gives 3; a pay stub gives 0);
  - `test_an_incomplete_local_report_is_stored_as_incomplete`.

  In `test_aggregator.py`, add `test_the_employer_hint_comes_from_any_completed_stub_naming_one`: a local stub with only an employer, plus no gross. `paystub.employer_name` is set, and the gross aggregate is computed only over stubs passing `PayStubExtraction`.

- [ ] **Step 2: Run** `python -m pytest --ds=config.settings.test apps/documents/tests/test_processing_outcomes.py apps/documents/tests/test_aggregator.py -q`. Expected: FAIL.
- [ ] **Step 3: Implement.**
  - A pay stub with `read_locally` counts as read when `employer_name` is non-blank. A hosted stub keeps today's `PayStubExtraction` check.
  - In `_calc_paystubs`, write `paystub.employer_name` from the completed stub with the latest `document.uploaded_at` whose `employer_name` is non-blank, whether or not it validates.
  - When no stub validates, delete only the gross aggregates, never the employer.
  - Add `test_a_later_local_stub_names_the_employer_over_an_earlier_hosted_one`.
- [ ] **Step 4: Run** again. Expected: PASS.
- [ ] **Step 5: Commit** `feat(documents): local reads become drafts; count drafts added; employer hint from any stub`.

### Task 6: The readers endpoint, "Try again", stuck rows and the serializer

**Files:**

- Modify: `backend/apps/documents/views.py` (`readers`, `reread`, `_serialize_ocr`, `list`, `retrieve`)
- Modify: `backend/apps/documents/urls.py`. It maps each action by hand, with no router. Add `path("readers/", DocumentViewSet.as_view({"get": "readers"}))` before the `<int:pk>/` route, and `path("<int:pk>/reread/", DocumentViewSet.as_view({"post": "reread"}))`.
- Test: `backend/apps/documents/tests/test_reader_endpoints.py`, `test_views.py` (its exact `ocr_result` dict gains `read_by`, `incomplete`, `drafts_added` and `unfinished`). Tests hit the real URLs.

**Interfaces:**

- Consumes: `build_readers`, `Deadline`, `_run_processing(doc_id, deadline)` and the model fields.
- Produces:

  - `GET /api/documents/readers/` returns `{"hosted": [{"company": str, "passes_to"?: str}], "local": "full" | "text_pdf" | false, "persist": bool}`.
    - The company words are `OpenAI`, `Google` (gemini) and `OpenRouter`.
    - `passes_to` comes from the model prefix: `openai/` gives `OpenAI`, `google/` gives `Google`, `anthropic/` gives `Anthropic`, and anything else gives `"another AI company"`.
    - `persist` is `settings.UPLOADS_PERSIST`.
  - `POST /api/documents/{id}/reread/` returns 200 with `_serialize_doc`.
    - It is a 400 unless the row is `failed`/`service_unavailable`, and a 409 while it is `processing`.
    - It is a 410 when `UPLOADS_PERSIST` is false or the stored file doesn't exist.
    - It reads with `doc.document_type`.
  - `_serialize_ocr` adds:
    - `read_by`: on a `completed` row or a `nothing_found` row, `"local"` if `ocr_provider == "local"`, else `"ai"`. Null on every other row.
    - `incomplete`;
    - `drafts_added`;
    - `unfinished`.
  - **The stale rule (C4):**
    - A row is stale when it is `pending` or `processing` and its `processing_started_at` is older than `OCR_DEADLINE_SECONDS + 30` s (55 s by default). This supersedes the spec §5.5's "3 minutes", which C4 already replaced.
    - `list`, `retrieve` and `reread` release a stale row with a conditional update to `failed`/`service_unavailable` and `unfinished=True`. The update is `filter(pk=…, status__in=[pending, processing], processing_started_at__lt=cutoff)`.
  - **The reread transition** is one conditional update: `filter(pk=…, status=FAILED, failure_reason=SERVICE_UNAVAILABLE).update(status=PROCESSING, processing_started_at=now)`.
    - 0 rows updated: the reply is 409 if the row is processing, else 400.
    - It works on sqlite, where `select_for_update` does nothing.
  - **The page's rule for E2:** an earlier row with `unfinished` shows E2. Where `persist` is true it also shows "Try again". A young `pending` or `processing` earlier row shows as still reading and is polled, as this visit's rows are.

- [ ] **Step 1: Write the failing tests:**
  - `test_readers_names_every_company_and_no_key` (two slots; the body never contains `sk-`);
  - `test_openrouter_names_who_it_passes_to` (four prefixes, one per `passes_to` value);
  - `test_readers_reports_text_pdf_only_when_tesseract_is_missing`;
  - `test_reread_reads_a_saved_file_again`;
  - `test_reread_refuses_a_row_that_was_read` (400, no new `DebtInfo`);
  - `test_a_second_reread_while_one_runs_is_refused` (Review Focus 2): `transactional_db`. The first POST runs in a thread, held inside the processor by a `threading.Event`. A second POST gets 409. On release there is exactly one new draft;
  - `test_a_list_during_a_reread_of_an_old_upload_leaves_it_reading`: a 10-minute-old upload is reread, a GET of the list lands mid-read, and the row stays `processing`;
  - `test_a_stale_processing_row_can_be_reread`;
  - `test_a_successful_reread_clears_the_old_failure` (`failure_reason == ""`, `error_message == ""`, `unfinished` False);
  - `test_reread_of_a_gone_file_is_410`;
  - `test_reread_where_files_are_not_kept_is_410`;
  - `test_a_stuck_row_is_listed_as_service_unavailable` (Review Focus 4);
  - `test_the_serializer_never_returns_error_message_or_provider_names`;
  - `test_reread_is_throttled`: an 11th reread within a minute is a 429. Add a `RereadThrottle` (a `ScopedRateThrottle` with scope `reread`) and set `reread: 10/minute` in base's `DEFAULT_THROTTLE_RATES` and in production's, as `polish` is (spec C11).
- [ ] **Step 2: Run** `python -m pytest --ds=config.settings.test apps/documents/tests/test_reader_endpoints.py -q`. Expected: FAIL.
- [ ] **Step 3: Implement.**
  - `reread` releases a stale row, then makes the conditional transition above. It then runs `_run_processing` through the same `ThreadPoolExecutor` pattern as `upload`, with a `Deadline` made at request entry.
  - The readers endpoint is a method on `DocumentViewSet`, routed in `urls.py`. Its `local` value comes from the `LocalReader` that `build_readers` returns: `"full"` if `handles_images`, `"text_pdf"` if not, and `false` if there is none.
- [ ] **Step 4: Run** again, then all of `apps/documents`. Expected: PASS.
- [ ] **Step 5: Commit** `feat(documents): readers endpoint, Try again for kept files, stuck rows released (DIG-27)`.

### Task 7: Tesseract in the images and CI, and the Heroku memory gate

**Files:**

- Modify: `backend/Dockerfile`, `.github/workflows/ci.yml` (backend job), `.env.example`, `backend/.env.example`
- Modify (conditionally, after Step 3): `Dockerfile.heroku`

- [ ] **Step 1: Install Tesseract in the image and CI.**
  - Add `tesseract-ocr tesseract-ocr-eng` to the apt line of `backend/Dockerfile`.
  - The CI backend job has no apt step. Add one before "Install dependencies": `sudo apt-get update && sudo apt-get install -y tesseract-ocr tesseract-ocr-eng`.
  - Check in the job's `-rs` output that the Tesseract test ran rather than skipped.
- [ ] **Step 2:** In both `.env.example` files, document every new setting from Task 1, without values for keys. Explain `OCR_PROVIDER_2=openrouter` with `OCR_API_KEY_2`.
- [ ] **Step 3: Measure Heroku's limit.**
  - Build `Dockerfile.heroku` with Tesseract added, as a throwaway tag.
  - Run it with `docker run --rm --memory 512m --cpus 1` and the production command (gunicorn, 2 workers), with `DATABASE_URL` pointing at a throwaway Postgres container started for this step. Never use the `forms-step4b-ii` stack.
  - Set it up first:
    - Set `FIELD_ENCRYPTION_KEY` to CI's synthetic key and `SECRET_KEY` to a dummy, and leave every OCR key empty.
    - Run `migrate`, then create a test user and a session.
    - Send `X-Forwarded-Proto: https` so production's redirect doesn't stall the requests.
  - Load it the heavy way: upload a scanned, image-only synthetic PDF on two requests at once, so both workers run the JVM text read, page rendering and Tesseract together. Repeat three times.
  - Record peak memory from `docker stats --no-stream`, polled each second.
  - Pass means no OOM kill and a peak under 460 MB. Write the numbers to `.superpowers/step5-0a/heroku-memory.md`.
- [ ] **Step 4:** If it passes, keep Tesseract in `Dockerfile.heroku`. If it fails, leave `Dockerfile.heroku` without it: the readers endpoint then reports `local: "text_pdf"` there, by design. Record the outcome in the commit message.
- [ ] **Step 5:** Run `python -m pytest --ds=config.settings.test apps/documents -q -rs`. Expected: PASS. Then remove the throwaway images and containers by their own names.
- [ ] **Step 6: Commit** `build: Tesseract in the backend image and CI; Heroku <kept|text-PDF only> (<peak> MB under 512)`.

### Task 8: Frontend types, client calls, MSW and the words

**Files:**

- Modify: `frontend/src/types/api.ts:1450-1470`, `frontend/src/api/client.ts:736-775`, `frontend/src/test/mocks/handlers.ts:358-376`, `frontend/src/constants/copy.ts`
- Create: `frontend/src/test/upl-upload-copy.test.ts`

**Interfaces:**

- Produces:

  - `OCRFailureReason = 'nothing_found' | 'processing_error' | 'service_unavailable' | 'no_reader'`.
  - `OCRResult` gains `read_by: 'ai' | 'local' | null`, `incomplete: boolean` and `drafts_added: number`.
  - `interface DocumentReaders { hosted: { company: string; passes_to?: string }[]; local: 'full' | 'text_pdf' | false; persist: boolean }`.
  - `getDocumentReaders(): Promise<DocumentReaders>` and `rereadDocument(id: number): Promise<UploadedDocument>`. `rereadDocument` goes through `apiFetchOnce`: one press is one send.
  - MSW handlers for `GET /documents/?session_id=`, `GET /documents/readers/` and `POST /documents/:id/reread/`. The readers and list handlers are registered before the existing `/documents/:id/` handler, which would otherwise swallow `readers/`. Page tests that override `:id` with `server.use` add a readers handler in the same call.
  - `OCRResult` also gains `unfinished: boolean`.
  - The copy constants, one per §9.1 ID, with the text verbatim:
    - `UPLOAD_DISCLOSURE_FIRST` (D1), `UPLOAD_DISCLOSURE_SECOND` (D2), `UPLOAD_DISCLOSURE_PASSES_TO` (D2a), `UPLOAD_DISCLOSURE_PASSES_TO_UNKNOWN` (D2b);
    - `UPLOAD_DISCLOSURE_LOCAL_FALLBACK` (D3), `UPLOAD_DISCLOSURE_LOCAL_ONLY` (D4), `UPLOAD_DISCLOSURE_TEXT_PDF_ONLY` (D4t), `UPLOAD_NO_READER` (D5), `UPLOAD_DISCLOSURE_OPT_OUT` (D6);
    - `UPLOAD_ROW_SERVICE_SAVED` (R1), `UPLOAD_TRY_AGAIN` (R1B), `UPLOAD_ROW_SERVICE_NOT_KEPT` (R2), `UPLOAD_ROW_GONE` (R3), `UPLOAD_ROW_READ_LOCALLY` (R4), `UPLOAD_ROW_READ_LOCALLY_PAYSTUB` (R4P), `UPLOAD_ROW_INCOMPLETE` (R5), `UPLOAD_ROW_NO_EMPLOYER` (R6), `UPLOAD_ROW_NO_READER` (R7);
    - `UPLOAD_EARLIER_TITLE` (E1), `UPLOAD_EARLIER_UNFINISHED` (E2), `UPLOAD_NEW_DEBTS_WAITING` (L1), `UPLOAD_ADD_DOCUMENTS` (A1), `UPLOAD_INCOME_HINT` (A2), `UPLOAD_DEBTS_HINT` (A3).
    - Each has `// DRAFT: counsel C-48`. The placeholders are `{company}`, `{company2}`, `{passes_to}` and `{link}`.
  - The page's existing inline sentences (NOTHING*FOUND, COULD_NOT_READ, the area help and the opening paragraphs) move to `copy.ts` unchanged as `UPLOAD*` constants, except the OpenAI sentence, which D1–D6 replace.

- [ ] **Step 1: Write the failing test** `upl-upload-copy.test.ts`.
  - It pins each §9.1 constant's text exactly and counts 24 C-48 marks.
  - It checks no `UPLOAD_` string against the advice regexes used in `upl-frame-copy.test.ts`.
  - It checks that `UPLOAD_ADD_DOCUMENTS` matches neither `/continue/i` nor `/complete/i`.
- [ ] **Step 2: Run** `cd frontend && npx vitest run src/test/upl-upload-copy.test.ts src/test/reading-level.test.ts`. Expected: FAIL.
- [ ] **Step 3: Implement** the types, the client functions, the handlers and the constants.
- [ ] **Step 4: Run** the same files. Expected: PASS. If `reading-level.test.ts` fails on D3, D4t, R3, R4P, R7 or A2, stop: report the sentence and its grade instead of rewording it. The owner approved those words.
- [ ] **Step 5: Commit** `feat(frontend): upload types, reader and reread calls, C-48 words`.

### Task 9: The upload page: disclosure, row messages, earlier uploads, the way back

**Files:**

- Modify: `frontend/src/pages/DocumentUploadPage.tsx`, `frontend/src/components/documents/UploadQueue.tsx`
- Create: `frontend/src/components/documents/EarlierUploads.tsx`
- Test: `frontend/src/pages/__tests__/DocumentUploadPage.test.tsx` (or the page test's existing path), `frontend/src/components/documents/__tests__/EarlierUploads.test.tsx`

**Interfaces:**

- Consumes: everything Task 8 produces.
- Produces:

  - `<EarlierUploads documents={UploadedDocument[]} persist={boolean} onReread={(id) => void} />`, a `<ul aria-label="Earlier uploads">` under an `h2` reading E1.
  - The page reads `?from=<key>` and checks it against `WIZARD_STEPS`.

- [ ] **Step 1: Write the failing tests.**
  - **Disclosure, one test per setup:**
    - `names the one company documents go to` (D1 + D6);
    - `names both companies in order and who OpenRouter passes to` (D1, D2, D2a);
    - `says the local program reads when AI is down` (D3);
    - `says documents stay on this computer when no AI is configured` (D4);
    - `says photos can't be read under a text-PDF-only reader` (D4t);
    - `disables the zones and says so when nothing can read` (D5; each zone has `aria-disabled="true"`).
  - **Row messages:**
    - `shows the saved message and Try again where files are kept` (R1, R1B);
    - `shows the upload-again message where files are not kept` (R2, no button);
    - `shows the gone message after a 410` (R3);
    - `keeps "✓ Done" and adds the local note` (R4: the status span's text is exactly `✓ Done` and the note is a separate element);
    - `adds the incomplete note for a local credit report` (R4, R5);
    - `shows the pay stub local note` (R4P);
    - `shows the no-employer message for a local pay stub` (R6);
    - `shows the no-reader message` (R7).
  - **Earlier uploads:**
    - `lists earlier uploads without changing Skip for now` (a returning visit with two read rows: the button still reads "Skip for now" and `getByRole('status')` still finds one element);
    - `shows an earlier upload that never finished` (E2 for a row with `unfinished: true`, plus Try again when `persist`; Review Focus 4);
  - `polls an earlier upload that is still being read`.
  - **Leaving:**
    - `returns to the step the filer came from` (`?from=review` → navigates to `/intake?step=review`);
    - `ignores an unknown from` (→ `/intake`);
    - `says new debts are waiting when a late upload added drafts` (`from=review`, a row with `drafts_added: 1` → L1 is in an `aria-live="polite"` element without `role="status"`);
    - `says nothing about new debts when from is Amounts Owed or earlier`. "After Amounts Owed" is judged by the key's position in `WIZARD_STEPS`, relative to `debts`, never by a step number.
- [ ] **Step 2: Run** `cd frontend && npx vitest run src/pages src/components/documents`. Expected: FAIL.
- [ ] **Step 3: Implement.**
  - Load `getDocumentReaders()` and `listDocuments(session.id)` once the session exists.
  - On a failed readers read, fall back to showing D6 only. On a failed list read, show no earlier list.
  - Earlier rows exclude this visit's queue items by id.
  - A row's message is chosen by `failure_reason` first:
    - `service_unavailable` gives R1 or R2 (E2 instead when `unfinished`);
    - `no_reader` gives R7;
    - `nothing_found` with `read_by === 'local'` on a pay stub gives R6;
    - any other `nothing_found` keeps today's sentences.
  - `read_by` then picks R4 or R4P only on a completed row.
  - The disclosure sentences are built in order: D1, D2 and their D2a/D2b, then D3 or D4 (plus D4t when `local === 'text_pdf'`), then D6. With `hosted` empty and `local` false, the page shows D5 alone and disables the zones.
- [ ] **Step 4: Run** again, plus `npx vitest run src/test/no-dead-links.test.ts`. Expected: PASS.
- [ ] **Step 5: Commit** `feat(frontend): upload page names every reader, tells outcomes apart, lists earlier uploads (DIG-96, DIG-25)`.

### Task 10: "Add documents" in the wizard

**Files:**

- Modify: `frontend/src/components/wizard/WizardLayout.tsx:23-42,176-200`, `frontend/src/pages/IntakeWizard.tsx:938-1000,1692`, `components/wizard/steps/scheduleI/EmploymentBlock.tsx:~103`, `components/wizard/steps/DebtsStep.tsx:~518`
- Test: `frontend/src/pages/__tests__/IntakeWizard.test.tsx` (the existing file), `frontend/src/components/wizard/__tests__/WizardLayout.test.tsx` (create if absent)

**Interfaces:**

- Consumes: `UPLOAD_ADD_DOCUMENTS`, `UPLOAD_INCOME_HINT` and `UPLOAD_DEBTS_HINT` (Task 8). `saveNow(): Promise<boolean>` comes from `useAutoSave` (`IntakeWizard.tsx:938`).
- Produces: the `WizardLayout` prop `onAddDocuments?: () => void | Promise<void>`, rendered as a link-styled `<a href="/documents">` in the footer between Go Back and Continue. Its click handler calls `preventDefault` and then the prop. The wizard passes it on every step whose key isn't `debtor_info`, chosen by key and never by number, so 5-0b's added steps get it unchanged.

- [ ] **Step 1: Write the failing tests:**
  - `shows Add documents on every step but debtor_info` (role `link`, name `Add documents`; loop over `WIZARD_STEPS` keys, not numbers);
  - `saves the step before leaving for the upload page` (the step's PATCH lands, then the URL is `/documents?from=income_info`);
  - `stays on the step when the save before leaving fails` (Review Focus 5: the PATCH answers 500, the path stays `/intake`, the save error shows);
  - `Income shows the pay stub sentence with its link` (A2 beside the employer box);
  - `Amounts Owed shows the documents sentence with its link` (A3);
  - `no button anywhere in the wizard matches /continue/i twice` (a guard for the E2E locator).
- [ ] **Step 2: Run** `cd frontend && npx vitest run src/pages/__tests__/IntakeWizard.test.tsx src/components/wizard`. Expected: FAIL.
- [ ] **Step 3: Implement.**
  - **Saving before leaving:** the wizard's handler follows autosave's own rule.
    - Where the step can be saved (`canProceed`, or the step is in `ALWAYS_AUTOSAVE_STEPS`), it runs `const saved = await saveNow()` and navigates to `/documents?from=${key}` only when `saved`.
    - Where the step can't be saved, it leaves without sending a save. Edits stay in the wizard's state, as a Go Back would leave them, and are lost when the wizard unmounts, as CLAUDE.md says of leaving the wizard.
  - It shares `pressInFlightRef` with Continue, so a double press sends one save.
  - The A2 and A3 links call the same handler, passed down as a prop.
  - Add `leaves without saving a step whose checks fail`.
  - A2 shows only where `PAYSTUB_EMPLOYER_HINT` could show: the filer's own column.
  - The detour after step 1 stays as it is.
- [ ] **Step 4: Run** again, plus `npx vitest run src/test/no-dead-links.test.ts`, then `npm test`. Expected: PASS.
- [ ] **Step 5: Commit** `feat(frontend): Add documents from any step, saving first (DIG-25)`.

### Task 11: Docs, the whole suite and the journeys

**Files:**

- Modify: `CLAUDE.md`. Update the gotchas: "OCR provider is config-driven", "`OPENAI_BASE_URL` comes from the SDK" (slot 1 only), "An empty scan is FAILED", "The documents API never returns…" (add `read_by`, `incomplete`, `drafts_added`), "Upload page locator contract" (the earlier-uploads list), "Document upload sits mid-wizard" ("Add documents"). Add one gotcha for the reader chain and Tesseract.

- [ ] **Step 1:** Edit those gotchas so they match the build. Each edit names its functions and settings as the code names them.
- [ ] **Step 2:** Run the full backend suite: `cd backend && python -m pytest --ds=config.settings.test -q -rs`. Expected: PASS. Skips are listed, and the Tesseract test is not skipped on this Mac.
- [ ] **Step 3:** Run `cd frontend && npm test && npm run lint`. Expected: PASS.
- [ ] **Step 4:** Run the E2E journeys against a throwaway stack. This uses a compose project of its own (`-p step5-0a`) on the journeys' usual ports. Playwright's `reuseExistingServer` would otherwise drive whatever already holds them, so run it only after confirming that nothing listens on :8000 or :5173. If the owner's `forms-step4b-ii` stack holds them, stop and ask. Run it with no gate or other edits going.
  - `OCR_PROVIDER=openai`, a dummy `OPENAI_API_KEY`, and `OPENAI_BASE_URL=http://127.0.0.1:4010/v1` for `scanned-bill-journey`.
  - Expected: all 8 journeys pass unchanged.
- [ ] **Step 5:** Run the Postgres-marked tests against a throwaway Postgres: `DJANGO_SETTINGS_MODULE=config.settings.test_postgres .venv/bin/python -m pytest -m postgres -q`. Expected: PASS.
- [ ] **Step 6: Commit** `docs: CLAUDE.md for the reader chain, outcomes and Add documents`.
- [ ] **Step 7: The controller's rollout work.** This step isn't the implementer's, and none of it is committed.
  - The 22-day deletion is already DIG-256: comment there. File lasting upload storage (Q6) after searching for an existing ticket.
  - On merge, close in Plane what the spec's Tickets line names, each with what was fixed. Verify DIG-5's open part before closing it.
  - Once the branch's journeys pass, tell the owner the local override can retire. They set `OCR_PROVIDER_2=openrouter`, and the git-ignored `compose.openrouter.yml` and its `/run-dignifi` note are removed. That stack holds real data and the change is the owner's.
  - The Heroku settings stay the owner's (spec §7).
