# Step 5-0a: uploads that work

Status: draft for the owner's approval, 2026-12-11. It builds on develop 93097cb (forms 4j merged).
Tickets: DIG-488 (fall back across providers), DIG-620 (a reader with no hosted model), DIG-25 (a way back to the upload page). It also closes DIG-96 (the disclosure names only OpenAI), DIG-29 and DIG-32 (no timeout; dead settings), and DIG-115 (a missing key is a `KeyError`). It also closes DIG-27 (rows stuck at processing) and, once verified, the open part of DIG-5 (`/documents` was reachable only from the detour).
Step 5-0b (DIG-623: the fee, exemptions and 122A-2 pages become wizard steps) is a separate PR, by the owner's decision of 2026-12-11.

## 1. Why

The owner is filing his own case on the local app. On 2026-12-10 both of his uploads, a credit report and a pay stub, failed with `RateLimitError`.

- **The cause:** the OpenAI account answers `429 billing_not_active`. The page told him "We couldn't read this file", though nothing was wrong with the files.
- **The fallback he had already set up:** a second key, `OCR_PROVIDER_2` / `OCR_API_KEY_2`, naming OpenRouter. It works (`openai/gpt-4o`, vision and `json_object`, tested on `e2e/fixtures/synthetic-bill.png`), but no code reads it.

His notes on the architecture page, 2026-12-10, in his words:

- "we should use all of the provider api keys as backups. as the page loads, there should be status collection on the keys, and a determination made on the backend which key has the bandwidth for OCR"
- "this step should be something users can return to later."
- "oss version running locally should attempt to find common OCR programs on the machine's PATH. additionally, we should have an alternative OCR absent the need for an LLM if none of the keys hold the balances needed for the bandwidth mentioned above."
- "aren't there smaller OCR models like docling that we could use in the build- able to use CPU only?"

Success:

- An upload reads whenever any configured reader can read it.
- When none can, the filer is told the truth: the reading service is down and their file is saved, not that the file is unreadable.
- A self-hoster with no key still gets bills, credit-report accounts and the pay stub's employer read by a program on their own machine.
- A filer who skipped uploads can come back to them from any later step.

## 2. Goals, non-goals, anti-goals

Goals:

- **G1:** an ordered list of readers. Each configured hosted key is tried in turn, then the no-AI reader.
- **G2:** fall through on failures another reader can fix. Never fall through on a refusal or a content block.
- **G3:** a key that just failed for a lasting reason is remembered and skipped for a while. No paid probe is made.
- **G4:** every read fits a fixed time budget, under the Heroku router's 30-second cut.
- **G5:** a no-AI reader: Tesseract plus rules, for bills, credit-report accounts and the pay stub's employer.
- **G6:** three outcomes the page tells apart: the service isn't working (file saved), nothing was found, and read without AI.
- **G7:** a way back to the upload page from the wizard, and earlier uploads listed on return.
- **G8:** the upload page names every company a document can go to, built from the configuration.

Non-goals:

- Asynchronous uploads and batch pricing. This was option 2, set aside for later; batch APIs answer in hours, and uploads wait for an answer.
- Pre-filling intake answers from uploads (DIG-619, DIG-176).
- Gemini's block and finish reasons (DIG-35), beyond classifying its errors.
- An upload size limit (DIG-266).
- The 22-day deletion promise, which no code carries out. It is already DIG-256 (no purge); this PR fixes nothing there.
- The landing page's "never shared" claim (DIG-42) and providers' data retention (DIG-117). Both stay open; this PR adds OpenRouter to what DIG-117 must cover.
- New document types.

Anti-goals: this PR fails, even if it works, if it ships any of these:

- A wrong figure that looks right. A blank amount is always better than a guessed one.
- A document that one company refused or content-blocked, sent on to another.
- A key, a provider's error text, a filer's value or OCR text in a log, `error_message` or the browser.
- An upload that holds the request past the router cut, or a row left at `processing` forever by a new path.
- Wording that gives advice. All new sentences are information (`docs/UPL_COMPLIANCE.md`), scored for reading level, and marked `DRAFT: counsel C-48`.
- A reader that sets a debt's type to `auto_loan` or `mortgage` on a guess. Either one makes the debt secured and brings in Form 108 questions.

## 3. Approaches considered

1. **An ordered list of readers behind the reading step (chosen by the owner, 2026-12-11).** The processor prepares the text or page images once, then tries readers in order. Everything after reading (drafts, Amounts Owed, Review) is unchanged. Uploads stay synchronous, so the list runs under a strict time budget.
2. **The same list, with uploads made asynchronous.** A job queue and a background worker; the page shows "reading…" while the filer moves on. This would allow batch pricing. Set aside: it's much larger, needs a worker dyno on Heroku, and isn't needed to fix today's failure.
3. **The no-AI reader first, AI only when it finds nothing.** Cheapest, and keeps documents in-house more often. Rejected: the reads most likely to be wrong would become the normal path.

## 4. Owner decisions (2026-12-11)

- **Q1, what the no-AI reader reads: (b).**
  - Bills: the creditor's name, and the amount only when it sits beside a clear amount-due label.
  - Credit-report accounts.
  - The pay stub's employer name.
  - Everything it finds stays a draft the filer confirms on Amounts Owed.
- **Q2: the second company is automatic.** Once a second key is set, documents fall through to it, with no separate on/off setting. The upload page names every company a document can go to.
- **Q3: the way back is both.**
  - An "Add documents" link in the wizard's bottom bar from Income on.
  - A sentence with a link on the Income and Amounts Owed steps.
  - On return, the upload page lists earlier uploads with their results.
- **Q4: a late upload that adds draft debts returns the filer to the step they left.** Before they leave, the upload page says new debts are waiting on Amounts Owed. Nothing moves them automatically.
- **Q5: three distinct messages.**
  - The reading service isn't working; the file is saved.
  - The details weren't found in the file (today's per-type sentences).
  - Read without AI; check each figure on Amounts Owed.
- **Approach 1.** Settings stay `OCR_PROVIDER` / `OCR_PROVIDER_2`, each slot with its own key, model and address. Tesseract ships in the Heroku image if the spike shows it fits.

## 5. Design

### 5.1 Settings (`config/settings/base.py`, `.env.example`, `backend/.env.example`)

Two hosted slots, each read from settings and never from `os.environ` inside a provider:

| Slot | Provider                                         | Key                                                                                                            | Model         | Address          |
| ---- | ------------------------------------------------ | -------------------------------------------------------------------------------------------------------------- | ------------- | ---------------- |
| 1    | `OCR_PROVIDER` (default `openai`)                | `OCR_API_KEY`, else the provider's own (`OPENAI_API_KEY` / `GEMINI_API_KEY`), so today's settings keep working | `OCR_MODEL`   | `OCR_BASE_URL`   |
| 2    | `OCR_PROVIDER_2` (default empty: no second slot) | `OCR_API_KEY_2`                                                                                                | `OCR_MODEL_2` | `OCR_BASE_URL_2` |

- Provider names are `openai`, `gemini` and `openrouter`.
  - `openrouter` is the OpenAI client with base URL `https://openrouter.ai/api/v1` and default model `openai/gpt-4o`.
  - Any other name is `ImproperlyConfigured` when the reader list is built, as today's `_get_processor` does.
- **Slot 1's address:** when slot 1 is `openai` with no `OCR_BASE_URL`, its client keeps the SDK's own `OPENAI_BASE_URL` reading. CI's fake-OpenAI journey depends on this. Every other client is built with an explicit `base_url`, so the variable can't leak into it.
- **A slot with no key is skipped,** never a `KeyError` (DIG-115).
- **The no-AI reader:** `OCR_LOCAL` takes `auto` (the default) or `off`. Under `auto`, the reader is in the list only when `shutil.which("tesseract")` finds the program.
- **Timing:**
  - `OCR_DEADLINE_SECONDS` (default 25) is the whole reading budget.
  - `OCR_CALL_TIMEOUT_SECONDS` (default 8, lowered from 12 after the spike so two slow hosted failures still leave the no-AI reader time) caps one hosted call.
  - Hosted clients are built with `max_retries=0`, because the list does the retrying.
  - The dead `OCR_TIMEOUT_SECONDS` and `OCR_MAX_RETRIES` are removed (DIG-32).
- **Starting values only:** the numbers above are where the build starts. The plan confirms them against the spike's timings.

### 5.2 The reader list (`apps/documents/services/`)

- **Who drives it:** `DocumentProcessor` gets an ordered list of readers instead of one provider.
  - It prepares the input once, as today: the text layer, or up to 3 page images.
  - It tries each reader until one answers or the deadline passes.
  - Hosted readers keep today's prompts and `extract(images, prompt)`.
  - The no-AI reader takes the same text or images plus the document type, and returns the same `fields` dict the importers read.
- **Which failures move on:** one predicate, `falls_through(exc)`, decides whether a failure moves to the next reader. It reads the exception's class, its HTTP status (`status_code`, or a google-genai error's `code`), the provider's error code (`exc.code`, else `body["code"]`, a string only) and, for a moderation block, only the keys of the body's `metadata`; never its message. (Amended 2026-12-13: as first written it named genai's `status`, which the code never reads.)

> **Amended 2026-12-13 (owner, after the build).** The table and the slot-memory list below now
> describe what `backend/apps/documents/services/readers.py` and `providers/openai_provider.py`
> do in b1044191, the merge of PR #77. The build changed five rules from the table as first
> written: a moderation or guardrail 403 stops the chain; 402 and 408 move on; a 200 with no
> choices stops; an empty reply with `finish_reason="error"` is retried once and then moves on;
> and a Gemini quota 429, which carries no code, is held 60 seconds, not 10 minutes.

| Failure                                                                                                                                                                                                                                                                                                                                                      | Next reader?                             |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------- |
| 429 of any code (billing, quota, rate limit)                                                                                                                                                                                                                                                                                                                 | yes                                      |
| 401, 402 (OpenRouter's "insufficient credits"), 404 (model not found: a configuration fault on that slot)                                                                                                                                                                                                                                                    | yes                                      |
| 403, unless it is a moderation or guardrail block (below)                                                                                                                                                                                                                                                                                                    | yes                                      |
| 408, 5xx, timeout, connection error (google-genai's raw `httpx`/`httpx2` transport errors included, which its sync path never wraps)                                                                                                                                                                                                                         | yes                                      |
| An empty reply after `EmptyModelReply`'s one retry (`finish_reason="error"` with no content included), with no refusal and no `content_filter` (DIG-488 lists it). The retry runs only while the deadline leaves time for it. Only the OpenAI SDK slots (OpenAI, OpenRouter) raise it; an empty Gemini reply is a reply that isn't JSON (below).             | yes                                      |
| A moderation or guardrail block: an error whose `metadata` holds `reasons` or `flagged_input` (`is_moderation_block`, judged by the keys alone; their values are never read, logged or stored, since `flagged_input` is the document's own words). The next reader would block the same document, and sending it on would show its words to another company. | no; the read fails as `processing_error` |
| A refusal, or `finish_reason == "content_filter"`, judged on the reply kept: raised as `ModelRefused`, a subclass of `EmptyModelReply`                                                                                                                                                                                                                       | no; the read fails as `processing_error` |
| A 200 with no choices (OpenRouter's error in a 200 body): raised as `ModelReplyMissing`, a subclass of `EmptyModelReply`                                                                                                                                                                                                                                     | no; the read fails as `processing_error` |
| 400, 422 (the same input would fail anywhere)                                                                                                                                                                                                                                                                                                                | no                                       |
| A Gemini `ClientError` 400 (a bad Gemini key can't be told from a bad request without the message; a known limit, noted in the code)                                                                                                                                                                                                                         | no                                       |
| A reply that isn't JSON                                                                                                                                                                                                                                                                                                                                      | no; as today                             |
| Anything else: any other status below 500 (409, 413, 415, …), or an exception with no status that no row names (`falls_through`'s default)                                                                                                                                                                                                                   | no; the read fails as `processing_error` |

A failure that stops the chain is never remembered.

- **Remembering a failed slot:**
  - Lasting failures (a 429 whose code is `billing_not_active`, `insufficient_quota` or `quota_exceeded`, and 401, 402, 403, 404) open the slot for 10 minutes. Passing failures (any other 429, 408, 5xx, timeout, connection, an empty reply) open it for 60 seconds. A Gemini quota 429 carries no code, so it is held 60 seconds only.
  - The memory is keyed by slot position and provider (`"1:openai"`, `"2:openai"`), so a second key of the same company is still tried when the first fails.
  - An open slot is skipped without a call.
  - The memory is per process, through an injectable clock. It is the owner's "determination made on the backend which key has the bandwidth", with no paid probe.
  - If every hosted slot is open, the no-AI reader still runs.
- **What gets recorded on `OCRResult`:**
  - `ocr_provider` is set after processing to the reader that answered: `openai`, `gemini`, `openrouter` or `local`.
  - It is `none` when none answered, and `pending` at upload.
  - The model default `"gemini"` is corrected by migration.
  - `processing_duration` is set.
  - On total failure, `error_message` holds a trail of class names and code tokens only, such as `openai:RateLimitError(429,billing_not_active); openrouter:APITimeoutError`. It is carried by a new `AllReadersFailed`, whose `str()` the processor stores just as it stores `EmptyModelReply`'s. The contract stays operations-only.
- **Logging:** one line per fall-through: the slot, the class, the status and the code. No `exc_info`, body or message. A `caplog` test pins this, modelled on `test_processing_outcomes.py:432-459`.
- **Concurrency:** the list runs in the upload's worker thread before `lock_session`, as the model call does today, so no session lock is held while it waits.

### 5.3 The no-AI reader (`apps/documents/services/local_reader/`)

- **Text:**
  - The PDF text layer (opendataloader, as today), read in full, not cut at 4000 characters.
  - Otherwise Tesseract on the page images: up to 3 pages, each scaled to at most 2500 px on its long side, run as a subprocess with a timeout taken from the remaining deadline.
- **Rules, one module per type, each pure** (text in, `fields` out):
  - **Bill:**
    - `creditor_name` is the first letterhead line that isn't boilerplate. The boilerplate list (statement, invoice, page, remit, address and date lines) is the builder's.
    - `amount_owed` is taken only from a value beside a label in the high-trust set: Amount due, Total amount due, Balance due, New balance, Current balance, Pay this amount, Total due. It is never taken from previous balance, minimum, past due, credit limit or available credit. With no such label, or two labels that disagree, the amount is left out.
    - `account_number` is taken by label.
    - `creditor_type` comes from a keyword set: medical, credit card, utility, student loan, else `other`. It never gives `auto_loan` or `mortgage`.
  - **Credit report:**
    - An account is emitted only when its block parses fully: a creditor name and a balance clearly labelled as the balance.
    - A block that half-parses is dropped, and the read is marked incomplete.
    - It never invents a type that makes a debt secured.
    - When the report has blocks the rules can't read, the result says so (5.4).
  - **Pay stub:** `employer_name` only. Gross pay and pay dates are not read: a current-versus-year-to-date mix-up would silently inflate `paystub.gross`, which DIG-176 would later read.
- **Outcomes:**
  - A local pay-stub read that finds the employer counts as read. `_record_findings` accepts a `local` pay stub with an employer.
  - `AggregateIngestionService` takes the employer hint from any completed stub that names one. It averages gross only over stubs that pass `PayStubExtraction`, as today.
  - A local read that finds nothing is `nothing_found`.
  - Raw OCR text is never stored or logged; `extracted_data` holds the fields only.
- **Images:**
  - Heroku: `tesseract-ocr` and `tesseract-ocr-eng` are added to `Dockerfile.heroku` and `backend/Dockerfile` if the spike passes.
  - Self-hosters: Tesseract is found on `PATH`.
  - CI: the backend job installs Tesseract, so a real-engine test runs there. It skips with a visible reason wherever the program is missing, like `TestRealJvmContract`.

### 5.4 What the browser learns (`documents/views.py`, `types/api.ts`)

- **New `OCRFailureReason`: `service_unavailable`.** It means every reader that ran failed for a reason that falls through, or no reader is configured. Choices change, so there is a migration. A file that one reader refused stays `processing_error`.
- **`_serialize_ocr` gains `read_by`:** `"ai"`, `"local"` or null. It also gains `incomplete` (true only for a local credit-report read that dropped blocks). Never the company's name per row, and never `error_message`.
- **New `GET /api/documents/readers/`:**
  - It returns the companies a document can go to, in order, from the configuration only: no calls, no keys.
  - Example: `{"hosted": [{"company": "OpenAI"}, {"company": "OpenRouter", "passes_to": "OpenAI"}], "local": "full"}`.
  - `local` is `"full"` (Tesseract found), `"text_pdf"` (the no-AI reader runs on text-layer PDFs only, per Q7) or `false`.
  - `passes_to` comes from the model's prefix: `openai/` gives OpenAI, `google/` gives Google, `anthropic/` gives Anthropic, and any other prefix gives "another AI company". OpenRouter may route a model to another firm that runs it (Azure, Bedrock, Vertex), so the words say so (C9).
  - The upload page loads it and builds its disclosure from it. This replaces the fixed "we send them to OpenAI" sentence (DIG-96).
  - It is the owner's "status on page load", made from what is configured, at no cost.
- **New `POST /api/documents/{id}/reread/`:**
  - It reads a stored file again. It is allowed only while the row is `failed` with `service_unavailable`, and refused with a 400 otherwise, so a read bill can't be read twice into duplicate drafts (DIG-10).
  - It runs the same synchronous path as an upload, and makes "your file is saved" true.

### 5.5 The upload page and the way back (frontend)

- **Copy:** the page's sentences move from `DocumentUploadPage.tsx` and `UploadQueue.tsx` into `copy.ts` under a new `UPLOAD_` prefix (not `PAYSTUB_`, whose count a test pins). They are then scored for reading level and checked by a new `upl-upload-copy.test.ts`. Every new sentence is marked `// DRAFT: counsel C-48`. The words go to the owner for approval before the plan.
- **Row messages:**
  - `service_unavailable` shows the service sentence with a "Try again" button that calls `reread`.
  - `nothing_found` keeps today's per-type sentences.
  - `read_by == "local"` keeps the row's status span exactly `✓ Done` (the locator contract) and adds a separate note beneath it: read without AI, check each figure on Amounts Owed. A credit report also gets "some accounts may be missing" when `incomplete`.
- **Earlier uploads:**
  - On mount, once the session exists, the page calls `listDocuments` (a bare array; this endpoint isn't paginated).
  - It shows the files in a separate list, `<ul aria-label="Earlier uploads">`, with each file's result.
  - This visit's queue, its summary and the "Skip for now"/"Continue" rule are unchanged, so the locator contract holds.
  - An earlier row still `pending` or `processing` after 3 minutes is shown as not finished (with "Try again" only where `reread` allows it), not polled forever (DIG-27).
  - Filenames are rendered as text.
- **Leaving:**
  - The page reads `?from=<stepKey>` (a `WIZARD_STEPS` key). Its button goes to `/intake?step=<key>`, or `/intake` without one.
  - When this visit's uploads made draft debts and `from` is a step after Amounts Owed (judged by position in `WIZARD_STEPS`, never by number), a sentence above the button says new debts are waiting on Amounts Owed. It is an `aria-live` element, not a second `role="status"`, because the page test's single `getByRole('status')` must stay unique.
- **The wizard:**
  - **Bottom bar:** an "Add documents" link (a link, not a button, whose name never matches `/continue/i` or `/complete/i`) on every step but the first (`debtor_info`), chosen by key, so 5-0b's new steps get it without change.
  - **Before leaving,** it saves the step the way Continue does (`saveNow`). On a failed save it stays and shows the save error.
  - **Where it goes:** to `/documents?from=<current step key>`.
  - **On Income and Amounts Owed:** one sentence with the same link, beside what an upload fills in.
  - `no-dead-links.test.ts` covers the new links.
- **The detour after step 1 is unchanged,** so every journey's `DocumentsPage.skip()` still works.

### 5.6 Tests (beyond each part's own unit tests)

- **Fall-through tests with real SDK exception objects** (`openai.RateLimitError` built with an `httpx.Response`, `AuthenticationError`, `APITimeoutError`, genai `ClientError` and `ServerError`).
  - Each case from the table in 5.2 is covered.
  - Slot 2 gets the same images and prompt.
  - `ocr_provider` names the reader that answered.
  - Total failure gives `service_unavailable` and a token-only trail.
  - A memory test opens and closes a slot on an injected clock.
  - A deadline test shows a hung slot handing off and the whole read ending inside the budget.
- **Rules tests on synthetic text only.** Each type has a case file of label variants, and the trap cases are pinned:
  - previous balance beside amount due;
  - minimum payment;
  - a credit limit;
  - two disagreeing amount labels, which leave the amount blank;
  - a half-parsed credit-report block, which is dropped and marks the read incomplete;
  - a car-loan wording, which never gives `auto_loan`.
- **A real-Tesseract test** on a rasterised synthetic bill (`builders.text_pdf` then rendered), skipping with a visible reason where the program is missing.
- **Frontend:** MSW handlers for the list, the readers and `reread`; the disclosure built from `readers`; the three row messages; the earlier-uploads list; the late-draft sentence; the bottom-bar link saving before it leaves.
- **E2E:** the existing journeys stay green unchanged. `scanned-bill-journey` keeps its one fake OpenAI. A fall-through E2E is not added; the backend tests cover it.

## 6. The spike, before the plan (DIG-620)

The owner said yes to a quick measured test before building. It is throwaway work, kept out of the PR.

- **Inputs, all synthetic:**
  - The repo's `synthetic-bill.png`.
  - Synthetic bills, pay stubs and credit reports generated with `builders.text_pdf`, each also rendered to images. The image ladder is 200 dpi flat, 150 dpi (the processor's own), JPEG quality 40, an 800 px screenshot, and a 4° tilt with blur.
  - Nothing under `backend/media/` is opened. No real document is used, and no hosted model is called.
- **Measures, per input:**
  - Tesseract word recall.
  - The rules' field hits: creditor, amount, account last 4, credit-report accounts, employer.
  - Wrong non-blank amounts, which must be zero.
  - Invented accounts, which must be zero.
  - Cold and warm time per page.
  - Peak memory, and the image-size increase in a `python:3.11-slim` build.
- **Pass bar:**
  - Zero wrong non-blank amounts and zero invented accounts on every input.
  - Creditor and amount right on at least 95% of the clean renders.
  - Each page within the deadline.
  - Two workers' memory within the Heroku dyno's.
- **If Tesseract misses the bar,** RapidOCR (ONNX, no torch) is measured the same way before the plan picks one.
- **The results go to the owner before the plan.**

**Results (2026-12-11, `.superpowers/step5-0a/spike/REPORT.md`, git-ignored): the bar is met; the reader ships in full.**

- Text-layer PDFs: creditor and amount 20 of 20 bills, employer 10 of 10 stubs, 39 of 39 report accounts, 0 wrong amounts, 0 invented accounts, 4 of 4 malformed reports flagged incomplete.
- Images pass only with preprocessing, which the build carries: grayscale, autocontrast, 2x upscale of small images, Tesseract `--psm 6`. Defaults fail (70% on clean bills, one wrong amount, one invented account).
- Degraded report images still miss accounts (25 to 35 of 39) but are flagged incomplete. One last-4 was misread on the tilted scan.
- Two rule bugs found and fixed: a logo-only bill invented a creditor; a dropped leading digit gave a wrong amount. The build uses a strict money pattern.
- Cost: about 75 MB peak per Tesseract run; image +43 to +146 MB depending on the measure; 1.2 to 4.2 s per page warm on a loaded host.
- **Two conditions for the build:**
  - The rules were tuned on the corpus they were scored on. The build's rules tests use a second synthetic corpus written separately, held to the same bar.
  - Heroku's 512 MB with two workers and the JVM is unproven. The plan measures it before Tesseract enters `Dockerfile.heroku`. If it doesn't fit, Heroku runs `local: "text_pdf"` and self-hosted setups keep the full reader.

## 7. Rollout

- **Local:** set `OCR_PROVIDER_2=openrouter` (the key `OCR_API_KEY_2` already exists). Then retire the git-ignored compose override `.claude/skills/run-dignifi/compose.openrouter.yml` and the `/run-dignifi` note that points at it.
- **Heroku:** the owner sets `OCR_PROVIDER_2`, `OCR_API_KEY_2` and, optionally, the models before the deploy that carries this. With them unset the app runs as today: one slot, then the no-AI reader.
- **Migrations:** this adds one, documents `0007_reader_outcomes` (the failure-reason choices, the `ocr_provider` default and four fields), to production's long first run (CLAUDE.md "Production … far behind 4j").

## 7a. Owner decisions after the builder check (2026-12-11)

- **Q6, files on Heroku: (a), honest per setup.**
  - Heroku's disk is wiped on every restart and deploy, because production uses `FileSystemStorage`. So the page's words depend on whether stored files last.
  - A new setting, `UPLOADS_PERSIST`, is true by default and false in `production.py`:
    - Where it is true, the service message says the file is saved and offers "Try again".
    - Where it is false, the message says to upload the file again later, and offers no "Try again".
  - `reread` on a file that is gone is refused with a 410. The page then shows the upload-again sentence.
  - The earlier-uploads list shows each file's result whether or not the file remains.
  - Lasting storage gets its own Plane ticket and is out of scope.
- **Q7, if the spike fails: (b), then (a).**
  - The no-AI reader is built in tasks of its own, separate from the fallback list, the messages and the way back.
  - If OCR misses the bar but the rules pass on text-layer PDFs, the reader ships for text PDFs only. Photos and scans then get no local read and end as `service_unavailable`.
  - If the rules also miss the bar, the reader is left out and returns to the owner as its own piece. Everything else ships.

## 7b. Calls made after the builder check (mine, for the owner to check)

- **C1. When the clock starts.** The deadline counts from when the upload request arrives.
  - Preparing the file (the JVM text read, rendering pages) spends from it.
  - A hosted call starts only while at least 4 seconds remain, and is capped at the lesser of `OCR_CALL_TIMEOUT_SECONDS` and the time left minus 3 seconds. The 3 seconds are kept back for saving.
  - When too little time is left for a hosted call, the no-AI reader runs with whatever time remains.
- **C2. A hosted reader that answers, even with nothing found, ends the list.** Its result decides the outcome, as today (`nothing_found` when the importer finds nothing). No later reader second-guesses a model's empty answer.
- **C3. The outcome when no reader answers.**
  - Any `ModelRefused` gives `processing_error`.
  - Otherwise it is `service_unavailable`. That includes the case where the no-AI reader ran after hosted failures and found nothing, because the AI readers never got to try.
  - `nothing_found` is kept for a reader that answered and found nothing.
- **C4. Guarding `reread`.**
  - It takes the row with `select_for_update` and changes `failed`/`service_unavailable` to `processing` before reading. A second request finds `processing` and is refused with a 409.
  - It reads with the document's stored type.
  - A row read without AI can't be read again in this PR.
  - A row left at `pending` or `processing` for longer than the deadline plus 30 seconds is treated as `failed`/`service_unavailable` when it is listed or re-read, so a killed worker never strands a file (DIG-27).
- **C5. The memory of failed slots is per process.** With 2 workers, a dead key costs each worker one failed call per memory period. A restart forgets it.
- **C6. `readers` reports configuration only,** never the per-process memory, which could mislead.
- **C7. New field `drafts_added`.** The document reply gains `drafts_added`, the number of draft debts that upload created. The late-draft sentence keys on this visit's rows having any.
- **C8. `?step=` from `from` needs nothing new.** The wizard already opens any `WIZARD_STEPS` key from a link.
- **C9. A file no configured reader can handle is not an outage.** Found by the words check: with no reader at all, or a photo under `local: "text_pdf"` with no hosted company, "try again later" can never succeed.
  - New `OCRFailureReason` `no_reader`: no reader in the list accepts this file, for a configuration reason. It takes no "Try again".
  - With `hosted: []` and `local: false`, the page shows its no-reader sentence and disables the drop zones.
  - `service_unavailable` keeps its meaning: at least one reader that could read the file was tried and failed in a way that falls through.
- **C10. Plan-time corrections, from the plan's review (2026-12-11).**
  - Under `OCR_LOCAL=auto` the no-AI reader is always built. It reads images only when Tesseract is found, so `text_pdf` mode is real (Q7, §6). This supersedes §5.1's "only when `shutil.which` finds the program".
  - A stuck row is released after `OCR_DEADLINE_SECONDS + 30` s, measured from when its read started (`processing_started_at`), not from upload. It is flagged `unfinished`, and that flag is what shows E2. This supersedes §5.5's "3 minutes".
  - "Try again" moves a row by one conditional update, so two presses can't both read.
- **C11. From the step 5 scope review (2026-12-11).**
  - `reread` gets its own throttle scope, `reread: 10/minute`, in base settings (as `polish` is), because each press can spend a paid hosted call.
  - A late upload that adds a draft debt or an employer name reopens a completed intake, as every upload does today (CLAUDE.md "Forms need a completed intake"). The filer presses Complete again.
  - The earlier-uploads list is per session. A filer with stray sessions (DIG-11) may not see uploads made under another one; that stays DIG-11's.

## 8. Left to the builder

- Module and class names beyond those named here.
- The boilerplate line list and keyword sets, within the rules above.
- How Tesseract is called (pytesseract or a plain subprocess).
- The exact image scaling.
- The memory's data structure.
- Test file layout.
- Whether the readers endpoint lives on the documents router or a small view of its own.

## 9. Still to settle with the owner

- **The words:** the disclosure built from `readers`; the three row messages and the incomplete note; the late-draft sentence; the "Add documents" link and the step sentences; "Try again". These are drafted and brought for approval as one set, each marked C-48.

### 9.1 Words (C-48), approved by the owner 2026-12-11

Drafted by three writers (calm, accurate, the page's voice), merged, then checked against the repo's reading-level formula, its advice patterns and every setup above. Grades are the worst sentence; D3 and the C9 sentences are rescored at build.

| ID  | Where                                         | Draft                                                                                                                                          |
| --- | --------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------- |
| D1  | Disclosure, first company                     | To read your documents, we send them to {company}, an outside AI service.                                                                      |
| D2  | Disclosure, second company                    | If {company} isn't working, we send them to {company2}.                                                                                        |
| D2a | After D1/D2 when that company is OpenRouter   | {company} then sends them on to {passes_to}, or to a firm that runs {passes_to}'s AI.                                                          |
| D2b | …when the model's maker is unknown            | {company} then sends them on to an AI company it picks.                                                                                        |
| D3  | When the no-AI reader is present, after D1/D2 | If no AI service is working, a program on the computer that runs DigniFi tries to read them instead. That program does not send them anywhere. |
| D4  | No AI company, no-AI reader present           | To read your documents, we use a program on the computer that runs DigniFi. Your documents do not leave that computer.                         |
| D4t | Added under `local: "text_pdf"`               | This program can read PDFs that already contain text, but not photos or scans.                                                                 |
| D5  | No reader at all (drop zones disabled)        | We can't read uploaded documents here. You can skip this step and type your information in by hand.                                            |
| D6  | Closing line, every case but D5               | If you'd rather not have your documents read this way, you can skip this step and type your information in by hand.                            |
| R1  | Row: service down, file kept                  | The reading service isn't working right now. Your file is saved. You can try again later, or type the details in yourself.                     |
| R1B | Button on R1 rows                             | Try again                                                                                                                                      |
| R2  | Row: service down, file not kept (Heroku)     | The reading service isn't working right now. You can upload this file again later, or type the details in yourself.                            |
| R3  | Row: "Try again" on a file that is gone       | We can't read this file because we no longer have it. You can upload it again.                                                                 |
| R4  | Note under "✓ Done", read without AI          | We read this file without AI. You can check what we found on the Amounts Owed step.                                                            |
| R4P | Same, pay stub                                | We read this file without AI, and only for the employer's name. It can show beside your employer box on the Income step.                       |
| R5  | Added for an incomplete credit report         | Some accounts may be missing. You can add any that are missing on the Amounts Owed step.                                                       |
| R6  | Pay stub read without AI, no employer found   | We couldn't find the employer's name in this file. You can upload a different page, or type the name in yourself on the Income step.           |
| R7  | Row: `no_reader` (C9)                         | We can't read this kind of file here. You can type the details in yourself.                                                                    |
| E1  | Heading and list name                         | Earlier uploads                                                                                                                                |
| E2  | Earlier upload never finished                 | We didn't finish reading this file.                                                                                                            |
| L1  | Above the button, late drafts                 | New debts from these files are waiting on the Amounts Owed step for you to check.                                                              |
| A1  | Wizard bottom-bar link                        | Add documents                                                                                                                                  |
| A2  | Income step, beside the employer box          | A pay stub you add can show its employer's name here, beside your employer box. {link}                                                         |
| A3  | Amounts Owed step                             | Bills and credit reports you add can show up here as debts, marked "From scan," for you to check. {link}                                       |

Notes for the owner:

- R4 drops "check each figure" (Q5's words): a bill read without AI often leaves the amount blank, so "each figure" would point at figures that aren't there.
- D2a: OpenRouter can serve an `openai/` model through Microsoft's Azure, or an `anthropic/` one through Amazon or Google, so a flat "passes them to OpenAI" could be false.
- D3 replaces "your documents do not leave this computer", which is untrue after D1/D2 have said they may go to an AI company first.
- R1 and R2 drop "in a later step": a filer who came through "Add documents" from a later step has no later step to go to.
