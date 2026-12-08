<!-- prettier-ignore-start -->

# Forms step 4i-c: Schedule C moves to the court's 12/26 edition, with its Column C total Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Schedule C (Official Form 106C) prints on the court's 12/26 edition: 13 claim slots, each claim's law across four one-line boxes, line 2.1's Column C total, and print below 6 pt only where a box is too short for 6 pt. A Schedule C filed on 04/25 is refused before it is drawn. Closes Plane DIG-519.

**Architecture:**

- **Task 1, the engine, inert at abfca9f:** R3's size rule in `text_fit.fit`, `split_into_boxes` beside `split_at_box`, and `_headers` widened to a single-page field whose producer a field on another page shares. A scan pin, the unedited oracle tiers and a byte check of the limits files prove nothing moves.
- **Tasks 2 and 3, add then switch (D R-26).** Task 2 commits the 12/26 PDF, a hand-table index tool and its index, which no schema names yet (as 4h did for Form 103A). Task 3 is the switch, one commit in two dispatches: the schema and hash, the readers, line 2.1's rule, the 04/25 deletion and every test that reads Schedule C.
- **Tasks 4 and 5:** `FORM_REVISIONS.schedule_c = '12/26'` with the form-words pin, and R6's refusal of a filed 04/25 row before drawing.
- **No new sentence.** R6's is the owner's own. Three new boxes (line 2.1, page 2's name, the line-from box) can be refused in today's `ValueTooLong` sentence, which quotes the form's own words (cost 8).
- **No migration** (D R-16).

**Tech Stack:** No new dependency (Django 5.0 + DRF, pytest-django, pypdf 6.13.1 and PyMuPDF, React 19 + Vite + TypeScript, vitest, Playwright).

**Spec:** `docs/superpowers/specs/2026-11-18-forms-step4-design.md` (`S:line`), as its 4d-4i-ii blocks amend it, corrected by "Spec amendment, 4i-c" below, which Task 6 appends.

**Design:** `.superpowers/plan-1226/plan-design-4i-c.md` (`D§n`, `D R-n`, `RFn`), round 2. The owner's R9 and R10 (2026-12-07) settle D§17's two points as D's defaults. This plan applies them wherever D offers a choice.

Authorities, highest first:

1. `.superpowers/plan-1226/owner-decisions.md` (`OD`, R1-R10; R3-R6, R9 and R10 govern here), with `.superpowers/plan-4i/owner-decisions.md` (I2) and `.superpowers/plan-1226/planner-rulings.md` ("4i-c (Schedule C)", and Ruling 4i0-2).
2. D.
3. `.superpowers/plan-1226/plan-design-4i-c-dispositions.md` (`R1-n`, `R2-n`).
4. The spec.
5. Root `CLAUDE.md`.

**Branch and PR:** `feat/forms-step4i-c`, at develop `abfca9f2` (4i-0 #70, 4i-i #71, 4i-ii #72), tracking `origin/develop`, with no remote branch yet. No task pushes, merges, rebases or switches branch. After Task 5's head gate and E2E and Task 6's docs commit, the controller pushes and opens the PR to `develop` (Task 6 Step 4); the owner squash-merges it on his yes.

**Line cites** read "(at abfca9f)"; the symbol named beside a cite rules, and each task re-greps its targets in Step 0.

**Task map (PL-1).** Task 1 = T1, Task 2 = T2a, Task 3 = T2b (two dispatches, one commit), Task 4 = T3, Task 5 = T4, Task 6 = T5. Commit subjects read `Forms 4i-c Task N (Tx): …`; a committed comment names this plan's task, never D's number. Labels: `4i-c-t3` (E2E after Task 3) and `4i-c-head` (the gate and E2E on Task 5's commit).

**Briefs.** `task-brief` cuts from one `### Task` heading to the next, so Task 6's brief runs to the end of the file, which it needs (the amendment, the CLAUDE.md list, the README, Plane and the PR-body costs). The controller also hands every implementer "Global Constraints" (with "In practice"), "Reference: Schedule C (12/26)" and "Rulings carried". Task 3's parts are headed `#### Part 1 (T2b-1)` and `#### Part 2 (T2b-2)`, never `Task`; each is dispatched with the whole brief, naming the part.

### Built here (each name's task; later tasks read it under this spelling)

| Name | Where | Task |
|---|---|---|
| R3's rule inside `fit()` | `backend/apps/forms/services/text_fit.py` | 1 |
| `split_into_boxes(text, template, box, count) -> tuple[list[str], str]` | `backend/apps/forms/services/explain_split.py` | 1 |
| `_producer_key(field) -> str`; the widened `_headers` | `backend/apps/forms/services/fill_resolver.py` | 1 |
| `EXPECTED`, `_FLOOR_RULING`, `_prints_below_the_floor(widget, template) -> bool`, `_short_box(height, **change)` | `backend/apps/forms/tests/test_check.py` | 1 (`EXPECTED` set in 2) |
| `COPY_HEADERS` | `backend/apps/forms/tests/test_continuation_copies.py` | 1 (Schedule C's entry rewritten in 3) |
| `form-106c-final.pdf`; `build_form_106c_index.py` (`TEMPLATE`, `SOURCE_URL`, `TEMPLATE_SHA256`, `TYPES`, `ROWS`, `index_rows`, `render_tagged`); `form-106c-final.index.json`; `DAGGER` | `data/forms/…`, `backend/apps/forms/tests/test_form_106c_template.py` | 2 |
| `LAW_LINE`, `_law_words(text) -> str`, `law_lines(text) -> tuple[str, str, str, str]`, the four-line `fits_law`, `ExemptionRow.law_lines`, `_LINE_1_ANSWERS`, `_LINE_3_ANSWERS` | `backend/apps/forms/services/exemption_items.py` | 3 |
| `_AMOUNT_KINDS`, `_UNMAPPED`, `_answer_tick(answer, box, known) -> str`; `EXEMPTION_CELLS`' ten cells; `_EXEMPTION_ANSWER_BINDING`'s eight keys | `backend/apps/forms/services/fill_resolver.py` | 3 |
| `_schedule_c_column_c_total(session) -> str`; `"schedule_c_column_c_total"` in `DERIVATIONS` and `RULE_FIXES` | `backend/apps/forms/services/derivations.py` | 3 |
| `_box(row, cell) -> str` | `backend/apps/forms/tests/test_schedule_c_rows.py` | 3 |
| `FORM_REVISIONS.schedule_c = '12/26'`; `mark_c` | `frontend/src/constants/formText.ts`, `backend/apps/intake/tests/test_petition_frontend_copy.py` | 4 |
| `SCHEDULE_C_FILED_ON_EARLIER_REVISION`, `_RETIRED_REVISION_SENTENCES` | `backend/apps/forms/views.py` | 5 |
| `_SCHEDULE_C_HASH_OF_04_25`, `_SCHEDULE_C_FILED_ON_04_25`, `_SCHEDULE_C_KEYS_THAT_STILL_RESOLVE`, `_filed_schedule_c` | `backend/apps/forms/tests/test_download_action.py` | 5 |

## Pre-flight (the controller's, before Task 1)

1. On `feat/forms-step4i-c`, `/opt/local/bin/git status --short` shows only `?? docs/superpowers/plans/2026-12-07-forms-step4i-c.md` and `/opt/local/bin/git rev-parse HEAD` is `abfca9f27803b7b344a2733493d84d5cda79b394`. Commit this plan alone, with no trailer (Rule 14): `/opt/local/bin/git add docs/superpowers/plans/2026-12-07-forms-step4i-c.md`, then `/opt/local/bin/git commit -m "Plan Forms 4i-c: Schedule C's 12/26 edition"`. Then `/opt/local/bin/git show HEAD:docs/superpowers/plans/2026-12-07-forms-step4i-c.md | cmp - docs/superpowers/plans/2026-12-07-forms-step4i-c.md` prints nothing (prettier left the plan alone).
2. Start the ledger, `.superpowers/plan-1226/sdd-4i-c-ledger.md` (never staged), for every measured value: pre-run red lists, mutations, measurements, counts, E2E results.
3. The download, read-only: `shasum -a 256 /Users/controlroom/.claude/jobs/bb720722/tmp/1226-dl/106c-form/form-106c-final.pdf` prints `e15e4a5f13de36399cc267ff02b98bd11c57e7bfca1a8bd57350a990e97d3f42` and `wc -c <` it `278814`; `shasum -a 256 data/forms/pdfs/b_106c_0425-form.pdf` prints `913519a5c94e449d98e57dc5b5fef00be0c096725b51d404d75694710d4e2a88`, abfca9f's `schedule_c.json` `template_version`. Any other value stops the plan.
4. Tools: `test -x` on `/Users/controlroom/.claude/jobs/bb720722/tmp/venv-mac/bin/python` and `…/venv-mac/bin/ruff`; `test -f` on `$J/pt.sh`, `py.sh`, `fe.sh`, `gate_task.sh` (with its `gate.sh` and `gate_pg.sh`) and `e2e-one.sh`; `… venv-mac/bin/python -I -c 'import pypdf, fitz; print(pypdf.__version__)'` prints `6.13.1`. Anything else stops the plan.
5. Migrations: `/bin/ls -1 backend/apps/intake/migrations/0*.py | tail -1` prints `backend/apps/intake/migrations/0056_drop_form_answers_and_sofa_tables.py`, and for `forms` `…/0013_form_103a.py` (`/bin/ls`, never the rtk-rewritten `ls`). This PR adds none; Task 5 Step 11 checks again.
6. The count baseline (D§12). 4i-ii's final gate: backend 14694 passed and 74 skipped; vitest 5832; Postgres 74; E2E 8 passed and 1 failed (DIG-523). At abfca9f, collect the whole backend per file into the job dir, never stdout (Rule 16): `zsh $J/pt.sh --ds=config.settings.test --collect-only -q > $J/collect-abfca9f.txt`, then `/usr/bin/grep '::' $J/collect-abfca9f.txt | cut -d: -f1 | sort | uniq -c > $J/collect-abfca9f-files.txt`. The ledger names the baseline of every test file a task touches (Task 1: `test_check.py`, `test_explain_split.py`, `test_continuation_copies.py`; Task 2: `test_form_106c_template.py`, 0; Task 3: its Part 1 and Part 2 test lists; Task 4: `test_petition_frontend_copy.py`, `test_exemption_copy.py`; Task 5: `test_download_action.py`). Each task's pre-commit step records the touched files' counts after; Task 5 Step 11 reconciles.
7. Prod, read-only, for the PR body (D§16), each result in the ledger: `/opt/local/bin/git rev-parse origin/prod` and `origin/main` each print `9bb9917f6bf4a339bd5c89de5a04ecd6eee6696c` (2026-11-01, step 3e1); `/opt/local/bin/git ls-tree origin/prod data/forms/pdfs/` lists `b_106c_0425-form.pdf`, blob `3dbda9e0c04da94d6bd85a5e1445b1d208e6f7f2`; `/opt/local/bin/git show origin/prod:data/forms/schemas/schedule_c.json` holds `"template_version": "913519a5…2a88"`; `/opt/local/bin/git grep -c "class ExemptionClaim" origin/prod -- backend/apps/intake/models.py` finds nothing (no prod database holds a typed law, R9's context). All held at plan time, 2026-12-07; Task 6 re-runs them before the PR body.

## Global Constraints

These are verbatim:

- vitest runs with --maxWorkers=2
- never tsc -b
- ruff==0.8.5; files under data/forms/field_index/tools are linted with ruff check --config backend/pyproject.toml and ruff format --check --config backend/pyproject.toml
- backend tests with --ds=config.settings.test
- each task's commit stages by explicit path, never .serena/, DESIGN.md, assets/, .impeccable, .claude/, .superpowers/
- no Co-Authored-By, Claude-Session or other agent trailer in any commit message or the PR body (owner Rule 14 overrides the harness's attribution reminder)
- git through /opt/local/bin/git, one plain command per call; no push, merge, rebase or branch change in a task
- the pre-commit hook runs black 24.10 (line length 100) and prettier, which can reformat staged files: re-add them and commit again; where black and ruff format disagree, black's layout stays and the ledger records it (DIG-292)
- line cites are at abfca9f; the symbol named beside a cite rules
- no new filer-facing words: no new sentence, and R6's is the owner's, verbatim; a new box's refusal quotes the form's own words through today's ValueTooLong sentence (cost 8)
- no migration: makemigrations --check --dry-run says "No changes detected"
- MIN_SIZE stays 6.0; the five limits files and their four frontend copies stay byte-identical
- ASSERTED_CASES 2288 and CASES_OUTSIDE_PART_2 2019 hold in Tasks 1, 2, 4 and 5 and become 2333 and 2064 in Task 3; known_defects.json stays []; WIZARD_STEP_COUNT stays 12
- 21 form types; 70 PDFs in data/forms/pdfs after Task 2, 69 after Task 3 (counted with /bin/ls -1 data/forms/pdfs/*.pdf | wc -l)
- E2E never runs while a gate, a pre-run or a worktree edit runs
- implementers never run a gate, an unfiltered backend run or E2E; those steps are marked (controller)
- backend tests pin the fill date to Friday 2026-10-16; test data is synthetic ("Demo")
- never read a .env file or print an environment value; /usr/bin/grep with quoted --include globs; markdown tables are read with the Read tool, never through Bash stdout (Rule 16)
- the template is read only with /Users/controlroom/.claude/jobs/bb720722/tmp/venv-mac/bin/python -I
- DIG-523 (Priya's checkPhoneWidth, macOS only) is a known local E2E failure; DIG-595 (vitest's 5 s limit on step 11's line 20) is re-run before it is called a failure

In practice (`J=/Users/controlroom/.claude/jobs/bb720722/tmp/4b-sdd`):

- **Backend.** `zsh $J/pt.sh <paths under backend/> --ds=config.settings.test -q` ("`pt.sh`") passes no `-m`, so a named file's slow cases run; "the fast suites" (`pt.sh apps/forms apps/intake --ds=config.settings.test -q -m "not slow"`) never stand in for a named file. Counts come from pytest's last line through a one-line `printf` (Rule 16). `check` is `zsh $J/py.sh manage.py check --settings=config.settings.test`; migrations, `zsh $J/py.sh manage.py makemigrations --check --dry-run --settings=config.settings.test`.
- **Tools.** A tool that reads only the repo (`build_schedule_c.py`, `build_form_106c_index.py`) runs from the repo root as `/Users/controlroom/.claude/jobs/bb720722/tmp/venv-mac/bin/python -I data/forms/field_index/tools/<tool>.py [mode]`; one that imports the backend (`build_form_101.py`, any whose docstring says so) as `zsh $J/py.sh ../data/forms/field_index/tools/<tool>.py`.
- **Frontend.** `zsh $J/fe.sh npx vitest run --maxWorkers=2 [files]` (no files: the whole suite), then `zsh $J/fe.sh npx tsc -p tsconfig.app.json --noEmit` ("`tsc`"), `zsh $J/fe.sh npx eslint <files>`, and `zsh $J/fe.sh ./node_modules/.bin/prettier --write <files>` then `--check`. `frontend/e2e` has no typecheck (DIG-570).
- **Lint.** `ruff check` and `ruff format --check` (`/Users/controlroom/.claude/jobs/bb720722/tmp/venv-mac/bin/ruff`) on every Python file a task touches, tests included, lines at most 100 columns. The gate lints only `backend/`, so a task lints its `data/forms/field_index/tools/` files itself, with `--config backend/pyproject.toml`.
- **Order within a task.** Failing tests, red, code, green, mutations, pre-commit checks (with each touched test file's `pt.sh <file> --ds=config.settings.test --collect-only -q` count beside pre-flight item 6's), commit; then the controller's steps.
- **The gate:** `zsh $J/gate_task.sh <full sha> <label> [nofe]`, on a `git archive` snapshot: ruff and ruff format; `check` (E002's hash, E003-E007); `makemigrations --check --dry-run`; the whole backend with no `-m`; without `nofe`, vitest, both tsc projects, eslint and prettier; then `gate_pg.sh` (Postgres). A red gate or pre-run stops the work: the fix is committed by explicit path with its red shown, the new head is gated or pre-run again, and the next task waits for green.
- **Pre-runs (controller):** `/opt/local/bin/git archive -o $J/prerun-4i-c-<label>.tar <sha>`, untarred into `$J/prerun-4i-c-<label>/`; apply by hand only the change the step names; run `GATE_WT=$J/prerun-4i-c-<label> zsh $J/pt.sh --ds=config.settings.test -q > $J/prerun-4i-c-<label>.log 2>&1` (no `-m`, no `--cov`); put the `FAILED` and `ERROR` files in the ledger; delete the tree. Never beside a gate or E2E.
- **E2E (controller):** `zsh $J/e2e-one.sh all <label>`, only once any gate or pre-run has finished and never while an implementer edits the worktree. It migrates (still `0056`), loads the district data and reseeds; the journeys register fresh accounts.
- **Scratch (PL-6).** Measurement scripts live under `$J/scratch-4i-c/`, run as `… venv-mac/bin/python -I <script> <args>` or through `pt.sh` by absolute path, are never staged, and are deleted once their numbers are in the ledger (`/opt/local/bin/git status --short` then lists no scratch path). If the toolsmith hook refuses one, the implementer gets it from the toolsmith with its step's brief. Renders go to `$J/scratch-4i-c/crops/`, each image viewed listed in the ledger.
- **Tests encode intent (Rule 10).** A test is named for its outcome. Each new test runs red first with the failure its step names, and the implementer shows that run; any other failure, or an unexpected green, stops the task. A guard green on arrival gets a named mutation step, run once, shown red and reverted, its output in the ledger.
- **Frozen (D§1):** 4i-iii's guide; every other template, schema and index; the exemptions page (`ExemptionsPage.tsx`, `src/pages/exemptions/*`: questions, words, caps 60 and 300, E2E names); `apps/intake/exemptions.py`; Schedule C's audit files (`schedule_c.audit.json`, its `verification.json` rows, `conversion_report.json`, `ocr_cross.json`); `convert_schemas.py` and `record_known_defects.py`; `time_packet.py` (DIG-593); and `FILED_ON_EARLIER_REVISION`'s name and words.
- **Carried on purpose, so nobody "fixes" them:** the seeded shorts (`seed_demo_data.py`, `personas.ts`); `exemption_answer`'s four raw keys; `MIN_SIZE` and its direct readers (the five build tools, `_venue_reason_lines`, `test_list_of_creditors.py`, `test_form_101_schema.py`); `binding_fix`'s `exemptions.` branch; `serializers.py`'s `fits_law` call; `test_explain_split.py`'s four old tests; and tier 1's `test_a_value_pypdf_would_print_below_6_pt_is_refused`.

## Reference: Schedule C (12/26)

These facts were read on the template at plan time (D§0.2, D§3.2), and the controller hands them with every brief.

- **The 12/26 template:** `form-106c-final.pdf`, 278,814 bytes, sha256 `e15e4a5f13de36399cc267ff02b98bd11c57e7bfca1a8bd57350a990e97d3f42`, served at `https://www.uscourts.gov/sites/default/files/document/form-106c-final.pdf`.
  - A HEAD request gave `Last-Modified: Tue, 03 Nov 2026 15:46:59 GMT` and `ETag "4411e-65f612c4af345"` (0x4411e = 278,814).
  - Page 1's PyMuPDF text, whitespace collapsed, holds "Schedule C: The Property You Claim as Exempt 12/26".
- **The 04/25 template**, deleted in Task 3: `b_106c_0425-form.pdf`, sha256 `913519a5c94e449d98e57dc5b5fef00be0c096725b51d404d75694710d4e2a88`. That is abfca9f's `schedule_c.json` `template_version`, and prod's.
- **Widgets.** There are 145: 112 Text, 31 CheckBox and 2 RadioButton. Page 1 has 22 text boxes, 9 checkboxes and 2 radio kids; page 2 has 90 text boxes and 22 checkboxes.
  - There is no push button, combo, page-number box or `/MK /BG`, and no widget has a default value.
  - Every text box is `/Helv 0 Tf` (auto size) and single-line, with no `/MaxLen`, `/MK` or `/BS`, so its margin is 1.0. Each carries its own `/DR` with no `/Encoding`, the R32 case that `pdf_filler._draw` handles.
  - 99 text boxes are 8.64 pt tall and print at 5.7 pt; 13 are 8.52 pt tall and print at 5.6 pt.
  - Every on-state draws a solid black square.
- **R6's sentence** (the owner's, verbatim): "This form was filed on an older version of Schedule C. DigniFi can no longer print it. Keep the copy you gave the court."
- **Line 2.1's sentence** (page 1, verbatim; `undefined_7`'s schema label, R-9): "Add the dollar value of all entries with a specific amount from Column C, including any entries for pages you have attached."
- **The 13 claim rows** (D§3.2), with cells in the schema's order. Rows 1-2 are on page 1, and rows 3-13 are page 2's rows 1-11. Law lines run top to bottom by `y0`, and † marks the row's 8.52 pt line.
  - Two abbreviations, used only in this table and Task 2's widget table: `fmv_N` is the full name `100 of fair market value up to_N` (row 1's is `100 of fair market value up to`), and `limit…` is `any applicable statutory limit…` (so `limit_3` is `any applicable statutory limit_3` and `limit 1_2` is `any applicable statutory limit 1_2`; row 1's `limit` is `any applicable statutory limit`).
  - Task 3's `_ROWS` and `_TABLE` spell every name in full.

| Row | description | line | value | amount_kind_dollars | amount_kind_fair_market_value | amount | law_1 | law_2 | law_3 | law_4 |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | `description` | `Schedule AB` | `undefined` | `undefined_3` | `fmv` | `undefined_2` | `1` | `2` | `3`† | `limit` |
| 2 | `description_2` | `Schedule AB_2` | `undefined_4` | `undefined_6` | `fmv_2` | `undefined_5` | `1_2` | `2_2` | `3_2`† | `limit_2` |
| 3 | `description_3` | `Line from` | `undefined_9` | `undefined_11` | `fmv_3` | `undefined_10` | `1_3` | `2_3` | `3_3`† | `limit 1` |
| 4 | `description_4` | `Schedule AB_3` | `undefined_12` | `undefined_13` | `fmv_4` | `undefined_14` | `limit 2` | `undefined_15` | `limit 3` | `limit_3`† |
| 5 | `description_5` | `Schedule AB_4` | `undefined_16` | `undefined_18` | `fmv_5` | `undefined_17` | `1_4` | `2_4` | `3_4`† | `limit_4` |
| 6 | `description_6` | `Line from_2` | `undefined_19` | `undefined_21` | `fmv_6` | `undefined_20` | `1_5` | `2_5` | `3_5`† | `limit 1_2` |
| 7 | `description_7` | `Schedule AB_5` | `undefined_22` | `undefined_23` | `fmv_7` | `undefined_24` | `limit 2_2` | `undefined_25` | `limit 3_2`† | `limit_5` |
| 8 | `description_8` | `Schedule AB_6` | `undefined_26` | `undefined_28` | `fmv_8` | `undefined_27` | `1_6` | `2_6` | `3_6`† | `limit_6` |
| 9 | `description_9` | `Line from_3` | `undefined_29` | `undefined_31` | `fmv_9` | `undefined_30` | `1_7` | `2_7` | `3_7`† | `limit 1_3` |
| 10 | `description_10` | `Schedule AB_7` | `undefined_32` | `undefined_34` | `fmv_10` | `undefined_33` | `limit 2_3` | `1_8` | `2_8`† | `limit_7` |
| 11 | `description_11` | `Schedule AB_8` | `undefined_35` | `undefined_37` | `fmv_11` | `undefined_36` | `1_9` | `2_9`† | `3_8` | `limit_8` |
| 12 | `description_12` | `Line from_4` | `undefined_38` | `undefined_40` | `fmv_12` | `undefined_39` | `1_10` | `2_10`† | `3_9` | `limit 1_4` |
| 13 | `description_13` | `Schedule AB_9` | `undefined_41` | `undefined_42` | `fmv_13` | `undefined_43` | `limit 2_4` | `undefined_44`† | `limit 3_3` | `limit_9` |

- **`DAGGER`**, the 13 text boxes 8.52 pt tall, as (page, full name): `(1, "3")`, `(1, "3_2")`, `(2, "3_3")`, `(2, "any applicable statutory limit_3")`, `(2, "3_4")`, `(2, "3_5")`, `(2, "any applicable statutory limit 3_2")`, `(2, "3_6")`, `(2, "3_7")`, `(2, "2_8")`, `(2, "2_9")`, `(2, "2_10")`, `(2, "undefined_44")`.
- **The other boxes** (D§6.3, D§6.4). Tags are the plan-time reading order, `(round(y0 / 4), x0)`. The tool's output rules: a tag in this plan that its output contradicts stops the task for the controller, and it is never retargeted silently.

| Page, tag | Full name | Binding | Choices |
|---|---|---|---|
| 1 T1 | `Debtor 1` | derived `full_name` | — |
| 2 T1 | `Debtor 1_2` | derived `full_name` | — |
| 1 T3 | `United States Bankruptcy Court for the` | derived `court_district` (`legal_review: false`) | — |
| 1 T4 | `District of` | derived `court_state` (`legal_review: false`) | — |
| 1 T7 | `You are claiming state and federal nonbankruptcy exemptions 11 USC  522b3` (two spaces before `522b3`) | asked `exemptions.line_1_state_and_federal` | `{"true": "/On"}` |
| 1 T8 | `You are claiming federal exemptions 11 USC  522b2` (two spaces) | asked `exemptions.line_1_federal` | `{"true": "/On"}` |
| 1 T29 | `undefined_7` | derived `schedule_c_column_c_total` (`legal_review: false`) | — |
| 1 T30 | `No` | asked `exemptions.line_3_no` | `{"true": "/On"}` |
| 1 T31 | `Yes Did you acquire the property covered by the exemption within 1215 days before you filed this case` | asked `exemptions.line_3_yes` | `{"true": "/On"}` |
| 1 T32, T33 | `undefined_8` (radio: `/No_2`, `/Yes`) | asked `exemptions.line_3_1` | `{"no": "/No_2", "yes": "/Yes"}` |

  Every asked box is `legal_review: true`. Left unbound: p1 T2 `Debtor 2`, p1 T5 `Case number`, p1 T6 `Check if this is an` (the amended-filing box), and p2 T2 `Case number if known`.
- **Room (width less 4 × margin) at 5.7 pt** on 12/26's `/Helv` (D§0.2). A description field has 93.32 pt, a law field 120.56, the value field 67.16, the amount field 49.28, the line-from field 22.64, line 2.1's field 53.84, page 2's name field 210.2 (36.9 em) and page 1's 252.92 (44.4 em). 04/25's two name boxes were each 256.8 pt wide at a fixed `/Helv 10`, so 252.8 pt of room at the 6 pt floor (42.1 em).
  - `"M"*19` is 90.21 pt and fits; `"M"*20` is 94.96 and doesn't.
  - 8 × "word" is 109.91 and fits a law line. 9 × "word" is 123.84 (121.67 at 5.6) and doesn't. So four lines hold 32 × "word" (159 characters) and refuse 33.
  - `"x"*43` is 122.55 at 5.7 (over a law line's room) and 120.40 at 5.6 (within it): a token that only a † line holds (PL-16; Part 1 measures it).
  - "11 U.S.C. § 522(b)(3)(C)", the longest catalog citation, is 62.4 and takes line 1 alone.
  - `"9"*14 + ".99"` (17 characters) is 52.29 and fits line 2.1; 18 characters (55.46) don't.
  - "17a.100" is 20.6 and fits the line-from box; "17a.1000" is 23.77 and doesn't.
  - James's "Bed, couch, table, kitchenware (secondhand)" (114.06) and Andrés's line 38 and 40 names (142.57, 130.85) don't fit a description box. The three seeded shorts (77.62, 58.61, 81.41) do.

## Rulings carried

**The owner's decisions (`OD`, the owner's words; task in parentheses):**

- R1: two PRs, in the order 4i-0, 4i-i, 4i-ii and 4i-c, 4i-iii; this PR closes DIG-519 (all). I2: "With 106C too" (all).
- R3: a box too short for 6 pt prints at its own size, never smaller; nothing else changes (1-3).
- R4: a typed law flows across four lines by whole words; the rest is refused in today's words; 300 stays (1, 3).
- R5: line 2.1 prints 0.00 always, with no counsel mark and no total on the page (3).
- R6: a filed Schedule C whose hash isn't live is refused in R6's sentence, with no `step` or `page`; 04/25 is not kept (3, 5). R8 (4i-0): an empty hash refuses too (5).
- R9: a stored law that no longer fits is refused at Generate (`ValueTooLong`, `/exemptions`); the page's next save shows today's sentence; Review and the dashboard list nothing (3; Plane).
- R10: Mark as Filed on a row prepared on 04/25 is unchanged, and its download refuses (5).
- The three items decided by ruling (R-16; the page 2 name refused at Generate; R-28) go to the owner as reversible costs.

**The planner's rulings** (`planner-rulings.md`, "4i-c"): P2 with R3; P3-P12 and P14 as written, with P12 following R4 and P11's empty case R5; P5 (the 04/25 PDF and index are deleted); Q6/R6 (the filed-row branch is extended, keyed the same way); P13 (Schedule C's half); P18 (Schedule C's half); P19 (the E2E gate, `short` re-derived); P20 (the overlap list); Ruling 4i0-2 (`filed` means status `filed` and stored values).

**D§11's rulings R-1 to R-30**, with R9 and R10 applied (R-12 is now R9). D§11 holds each one's reason and cost, and each task's "Rulings carried" line names the ones it applies; R-27 and R-30 (pre-runs B and A0) are the controller's.

**Plan rulings**, each reported to the controller and listed in the self-review:

- **PL-1. The task map** (above), used by the tier 2 comment and every commit subject.
- **PL-2. `_answer_tick(answer, box, known) -> str` refuses an answer no box names.** It normalizes as `_emit` does (`.strip().lower()`) and returns `"true"` for the box's own answer, `""` for the line's other known answer or a blank, else `_UNMAPPED = "unmapped"` (in neither `_TICK` nor `_NO_TICK`), so `_emit` raises `UnmappedChoice`, naming only the box. It serves the two amount ticks and the four line keys. Its name is new: `fill_resolver.py` already has `_tick(on: bool)` (`:309`, the claims schedules' ticks), which stays as it is. `_read_rows` reads the stored kind once through the same normalization, for `amount_kind` and the amount, so a ticked dollars box always prints its amount and counts in line 2.1. Why: D's helper passed an unknown answer through (a stored `"on"` ticked both boxes, `"off"` neither), and at abfca9f a stored `" Dollars "` ticked `$` but printed no amount. Cost: a directly stored odd spelling refuses; no PUT can store one.
- **PL-3. `_producer_key(field)`** is `f"{source}:{rule or binding or value or ingest_key or ''}"`; a key ending `":"` (no producer, such as a signature) never counts. The literal pin is the guard on the five other copy forms.
- **PL-4. The index's labels, kinds and lines** (Task 2's Interfaces): the tool exits on a repeated label, so line 1's, line 3's and the radio's boxes get words of their own (D§6.7 fixed only the slot form).
- **PL-5. `_box(row, cell) -> str`** (`test_schedule_c_rows.py`) returns the `pdf_field` of the schema field on that row bound to `exemptions.claims[].<cell>`. Every blank assertion goes through it (R-17); `_TABLE` stays the literal the row-and-column test checks the schema against.
- **PL-6. Scratch, renders and the ledger** follow "In practice".
- **PL-7. R9 is pinned by the stored-law gate test** (Task 3): Generate's 422 carries `page: "/exemptions"`, a PUT sending the claims back as the GET returned them is a 400 in today's `other_law` sentence, and the `/gaps/` reply is the same before and after the write.
- **PL-8. R10 is pinned by RF4's marked-after-the-switch test:** `field_values` and `template_version` are byte-equal before and after `mark_filed`, with its own mutation (Task 5 Step 8a).
- **PL-9. RF4's names follow `test_download_action.py`** (`_SCHEDULE_C_HASH_OF_04_25` for D's `OLD_SCHEDULE_C_HASH`); the sentence is asserted against the owner's literal words, then the constant.
- **PL-10. RF4's Generate All and Regenerate case runs on `generated_form_factory`'s completed session,** its row converted as `_filed_form_101` converts one. A whole-call refusal stops the task; no fixture is edited.
- **PL-11. `split_into_boxes`' body is given** (Task 1): when `split_at_box` returns a blank line, `rest` stays as it was, so a leading space is never lost.
- **PL-12. R9's Plane follow-up is filed** (D§15, since the owner kept §17 point 1's default).
- **PL-13. D§4.2 item 1's comb and multi-line cases get their own test,** named for its outcome.
- **PL-14. RF1's unbroken-word case refuses through `PDFFormFiller().check("schedule_c", {"1": "M" * 40})`,** the `check()` Generate runs, on the same box.
- **PL-15. RF4's resolvable-keys case wraps `fill` in a spy.** A patch that fails would make its red the patch's own failure, never the misprint; with the spy the red is a real 200 and the green proves no draw (`call_count == 0`).
- **PL-16. A law with a rest goes whole on line 1:** `law_lines` returns `(_law_words(text), "", "", "")`. Why: D§5.2 put the rest in the first blank line, so on a row whose † line (5.6 pt) took it, a rest that fits at 5.6 but not 5.7 printed while the PUT (box `"1"`, 5.7) refused it. No line 1 is a † line and every law box has box `"1"`'s room, so `check()` refuses line 1 exactly when `fits_law` is False, on every row (R9). Cost: none a filer sees; the four law cells share one label and fix.
- **PL-17. RF4 gets a tenth test:** an unfiled 04/25 row, which Download and Generate All prepare again on the live edition (D§7.2).
- **PL-18. Corrections to D's mechanics:** Part 1's hand-off patch is `git diff --binary HEAD`, since `git rm` stages its deletions (D R-26); on Task 2's tree RF1's PUT test fails at 33 words, not 32, since 04/25's law box `2.1` takes 40 "word "s (`test_exemption_items.py:175`); Task 6 runs the one test that reads `CLAUDE.md`, not a gate (D§12).
- **PL-19. Part 1 stays one dispatch** (D R-26 fixes two), with two recovery points inside it: after Step 2's red runs and after Step 6's green, the implementer writes `/opt/local/bin/git diff --binary HEAD` to `$J/4i-c-t2b-1-red.patch` and `$J/4i-c-t2b-1-green.patch`. A stalled Part 1 is re-dispatched from the later patch, naming the step to resume.

## Review Focus

D§8's six situations, then R9, R10 and PL-2, each with its owning tests (written before the code):

1. **A long law of the filer's own (RF1, R4):** 32 words save and print on four lines, a 33rd is refused at the PUT in today's words, no blank line sits above a printed one, and the page and Generate agree on every row (PL-16). Task 1's box-split test; Task 3's four-lines PUT test, flow test, agree test and every-row sweep.
2. **Below 6 pt only on Schedule C, only at the box's own size (RF2, R3):** Task 1's own-size test and scan pin; Task 2's `EXPECTED`; Task 3's full-page test, the durable proof. R-29's spike (Task 2 Step 10) is ledger evidence, not a test.
3. **Line 2.1 adds the dollar claims, 0.00 with none (RF3, R5):** Task 3's eight-row table, the too-wide case and tier 3's six hand sums.
4. **A filed 04/25 Schedule C is refused, an unfiled one prepared again (RF4, R6, PL-17):** Task 5's ten, starting with the resolvable-keys case, whose red is a misprint (PL-15).
5. **Claims from 14 on copies of page 2, with the filer's name and every cell (RF5):** Task 1's copy-header test; Task 3's fourteenth-claim, 24/25 boundary and drawn-copies tests.
6. **Values at the edges of 12/26's boxes, and the seeded shorts (RF6):** Task 3's full-name, line-from and seeded-shorts tests.
7. **A stored law that no longer fits (R9):** Task 3's stored-law gate test (PL-7).
8. **A 04/25 row marked filed after the switch (R10):** Task 5's marked-after-the-switch test (PL-8).
9. **A stored answer no box names (PL-2):** Task 3's any-spelling and other-case tests.

---

### Task 1: A box too short for 6 pt prints at its own size, a text splits across n boxes, and a copy takes a header a shared producer names (T1)

The engine only, inert on every template at abfca9f (D§4, D§5.1, D§6.6).

Rulings carried: R3, R4; P2; R-7, R-8 (the split), R-11; PL-3, PL-6, PL-11, PL-13; D§4.2 item 2 (a flagged template stops the task).

**Files** (at abfca9f):
- `backend/apps/forms/services/text_fit.py`: the module docstring (`:1-8`), `fit()`'s docstring (`:116-130`) and size block (`:144-152`). `MIN_SIZE`, `_sizes`, the comb, single-line, multi-line and number-box paths and today's `start` expression are unchanged.
- `backend/apps/forms/services/explain_split.py`: `split_into_boxes` right after `split_at_box` (`:35-48`), and one docstring sentence (Schedule C's law lines split across four boxes the same way, 4i-c, R4). `split_at_box` and `split_explain` keep their bytes.
- `backend/apps/forms/services/fill_resolver.py`: `_headers` (`:744-768`), with `_producer_key` just above it.
- Tests: `test_check.py`, `test_explain_split.py` (new tests below its four old ones, unedited) and `test_continuation_copies.py`, all in `backend/apps/forms/tests/`.

**Interfaces:**
- Consumes: nothing.
- Produces:
  - `fit(widget, template_filename, text, number_box=False) -> tuple[str, float] | None`, signature unchanged. For an auto-size (`size == 0`), single-line, non-comb box whose own size, `round((height − 2 × margin) / _leading(font), 1)`, is below `MIN_SIZE`, the only size tried is that own size. Every other box behaves as today.
  - `split_into_boxes(text: str, template: str, box: str, count: int) -> tuple[list[str], str]`, with D§5.1's docstring verbatim: "Up to `count` lines, each the longest run of whole leading words of what is left that fits `box` (split_at_box, check()'s own test); the first line that takes no word ends the split. Returns the lines (always `count` of them, blank from the first that took none) and what is left." Body in Step 4 (PL-11).
  - `_producer_key(field: FieldSpec) -> str` (PL-3).
  - `_headers(schema, form, page) -> dict[str, str]` returns today's headers plus each form key whose name prints on `page` alone, that is not in `own`, and that is `_key(f)` of a field `f` whose `_producer_key(f)` doesn't end with `":"` and equals the `_producer_key` of a field with `repeat is None` drawn on another page.
  - `test_check.py`: `EXPECTED: set[str] = set()` (Task 2 sets it), `_FLOOR_RULING`, `_prints_below_the_floor(widget, template) -> bool`, `_short_box(height=8.64, **change)`. `test_continuation_copies.py`: `COPY_HEADERS: dict[tuple[str, int], frozenset[str]]`, each (form, extra page)'s header keys at abfca9f.

- [ ] **Step 0: Check for drift.**
  - `/opt/local/bin/git rev-parse HEAD` is the plan commit on `abfca9f`.
  - `/usr/bin/grep -n "^def fit\|^def _sizes\|^MIN_SIZE" backend/apps/forms/services/text_fit.py` prints `:113`, `:101` and `:26`; `/usr/bin/grep -n "^def split_at_box\|^def _headers" backend/apps/forms/services/explain_split.py backend/apps/forms/services/fill_resolver.py` prints `:35` and `:744`.
  - Record ruff and ruff format baselines of the six files in the ledger.
  - The leading check (D§4.2 item 1): `/Users/controlroom/.claude/jobs/bb720722/tmp/venv-mac/bin/python -I -c "import sys,pypdf; from pypdf._font import Font; f=Font.from_font_resource(pypdf.PdfReader(sys.argv[1]).root_object['/AcroForm']['/DR']['/Font']['/Helv']); b=f.font_descriptor.bbox; print((b[3]-b[1])/1000)" <pdf>`, on `data/forms/pdfs/form_b101.pdf` and on the job's 12/26 copy, prints `1.156` for both. If they differ, stop for the controller; the expected values are never recomputed from the formula.
- [ ] **Step 1: Measure the copy headers at abfca9f (before any engine edit).** Run:

  `zsh $J/py.sh manage.py shell --settings=config.settings.test -c "from apps.forms.registry import get_all_form_types as g; from apps.forms.schema import load_schema as l; from apps.forms.services.fill_resolver import _headers, _key; [print(t, p, sorted(_headers(s, {_key(f): 'x' for f in s.fields}, p))) for t in g() for s in [l(t)] for p in sorted({x.extra_page for x in s.groups.values() if x.extra_page})]"`

  The ledger records each line. Nine cases are expected: `list_of_creditors` 2, `schedule_c` 2, `schedule_d` 2 and 3, `schedule_e_f` 2, 4 and 5, `schedule_g` 2 and `schedule_h` 2. A different case list is recorded and explained before Step 2.
- [ ] **Step 2: Write the failing tests.**
  - `test_check.py`, near the auto-size tests. Widths come from the file's `_helvetica` and `_room`, its second source (module docstring), never `text_fit._width`, so no import is added:

    ```python
    _FORM_101 = "form_b101.pdf"


    def _short_box(height=8.64, **change):
        """Form 101's First name, made as short as a 12/26 Schedule C box (4i-c, D§4.2 item 1)."""
        (box,) = [w for w in _widgets("form_101", "First name") if w.page == 1]
        return dataclasses.replace(box, height=height, size=0.0, margin=1.0, **change)


    @pytest.mark.parametrize("height,size", [(8.64, 5.7), (8.52, 5.6)])
    def test_a_box_too_short_for_6_pt_prints_at_its_own_size_and_never_smaller(height, size):
        # Owner R3 (4i-c): a box too short to print at 6 pt prints at its own size, never smaller.
        box = _short_box(height)
        assert fit(box, _FORM_101, "Demo") == ("Demo", size)
        over = next("M" * n for n in range(1, 200) if _helvetica("M" * n, size) >= _room(box) + 0.1)
        assert _helvetica(over, 5.0) <= _room(box)  # it would fit smaller
        assert fit(box, _FORM_101, over) is None


    @pytest.mark.parametrize(
        "change",
        [{"comb": True, "max_len": 4, "multiline": False}, {"multiline": True, "comb": False}],
        ids=["comb", "multi-line"],
    )
    def test_a_short_comb_or_multi_line_box_never_takes_its_own_size(change):
        # R3 reaches only a single-line, non-comb box (P2): these refuse as today.
        assert fit(_short_box(8.64, **change), _FORM_101, "Demo") is None
    ```

    Then the scan pin and its agreement case. `_prints_below_the_floor` is D§4.2 item 2's, verbatim:

    ```python
    def _prints_below_the_floor(widget, template) -> bool:
        """fit() itself plans a drawn text box below MIN_SIZE: only R3 can (two probes)."""
        if widget.kind not in ("Text", "ComboBox") or not widget.drawn:
            return False
        for probe in ("1", ""):
            planned = fit(widget, template, probe)
            if planned is not None and planned[1] < MIN_SIZE:
                return True
        return False
    ```

    `_FLOOR_RULING` is "Owner ruling R3 (4i-c) lets only Schedule C's boxes print below 6 pt. A template here that isn't in EXPECTED needs a new owner ruling before EXPECTED changes."

    ```python
    def test_only_schedule_c_has_a_box_too_short_for_6_pt():
        indexed = {
            p.name.removesuffix(".index.json") + ".pdf"
            for p in Path(settings.FORM_INDEX_DIRECTORY).glob("*.index.json")
        }
        assert {load_schema(t).template_filename for t in get_all_form_types()} <= indexed
        assert all((Path(settings.PDF_FORMS_DIRECTORY) / t).is_file() for t in indexed)
        flagged = {
            t for t in indexed if any(_prints_below_the_floor(w, t) for w in template_widgets(t))
        }
        assert flagged == EXPECTED, _FLOOR_RULING


    @pytest.mark.parametrize(
        "height,change,flagged",
        [
            (8.64, {}, True),
            (8.52, {}, True),
            (9.0, {}, False),  # its own size is 6.1
            (8.64, {"comb": True, "max_len": 4, "multiline": False}, False),
            (8.64, {"multiline": True, "comb": False}, False),
        ],
        ids=["8.64", "8.52", "9.0", "comb", "multi-line"],
    )
    def test_the_floor_scan_flags_a_box_too_short_for_6_pt_and_not_one_tall_enough(
        height, change, flagged
    ):
        assert _prints_below_the_floor(_short_box(height, **change), _FORM_101) is flagged
    ```

  - `test_explain_split.py`. Import `split_at_box` and `split_into_boxes`. The tests run on `form_b108.pdf`'s `Explain1 1a`, with `count` 3, over the file's `TEXTS`:
    - `test_the_box_split_keeps_every_word_and_never_leaves_a_blank_line_above_a_printed_one(text)`, parametrized over `TEXTS`: `lines, rest = split_into_boxes(text, "form_b108.pdf", "Explain1 1a", 3)`; then `len(lines) == 3`, `" ".join(p for p in [*lines, rest] if p) == text`, and `all(lines[k] or not lines[k + 1] for k in range(2))`.
    - `test_a_first_word_too_wide_for_the_box_leaves_every_line_blank_and_returns_the_text`: `split_into_boxes("M" * 40, "form_b108.pdf", "Explain1 1a", 3) == (["", "", ""], "M" * 40)`.
    - `test_the_split_stops_at_count_and_returns_what_is_left`: with `words = " ".join(["word"] * 60)` and `count` 2, both lines are non-blank and `rest` is non-blank. `lines[0] == split_at_box(words, …)[0]`, and `lines[1] == split_at_box(split_at_box(words, …)[1], …)[0]`.
  - `test_continuation_copies.py`. Import `get_all_form_types`, `load_schema`, and `_headers` and `_key` from `fill_resolver`. Write `COPY_HEADERS` from Step 1's ledger lines, one `frozenset` of keys per (form, page). Its comment: "Measured on abfca9f's _headers (4i-c Task 1). A key a copy gains or loses here is a change to what every copy of that page prints." Then:
    - `test_every_group_continued_on_copies_has_its_headers_written_down`: the set of `(form_type, page)` over every registered form's groups with an `extra_page` equals `set(COPY_HEADERS)`;
    - `test_a_copy_repeats_its_pages_headers_and_nothing_else(form_type, page)`, parametrized over `sorted(COPY_HEADERS)`: `set(_headers(schema, {_key(f): "x" for f in schema.fields}, page)) == COPY_HEADERS[(form_type, page)]`.
- [ ] **Step 3: Run them red.** `pt.sh apps/forms/tests/test_check.py apps/forms/tests/test_explain_split.py apps/forms/tests/test_continuation_copies.py --ds=config.settings.test -q`. Expected:
  - the 5.7 and 5.6 cases fail on the first assertion (`None`, since `_sizes(5.7) == []`);
  - the agreement case's `8.64` and `8.52` rows fail (False);
  - `test_explain_split.py` errors at collection on the module-level import (`split_into_boxes` doesn't exist), so its four old tests don't run either until Step 5.

  Green on arrival, and proven by the mutations in Steps 6-9: the comb and multi-line tests, the agreement case's other three rows, the scan pin (`EXPECTED` is empty and nothing can plan below 6 pt yet), and both copy-header tests. Any other result stops the task.
- [ ] **Step 4: Implement.**
  - `text_fit.fit` (D§4.1): add `own_size = None` before `if widget.size:`. In the auto-size `else` branch, after `start`, add `own_size = round(field_height / _leading(font), 1)`. After `sizes = _sizes(start)`, add `if own_size is not None and own_size < MIN_SIZE and not widget.comb: sizes = [own_size]`, with a one-line comment naming owner R3 (4i-c). Change no other line.
  - The docstrings (`:1-8`, `:116-118`) say "down to 6 pt, or, for a single-line box too short to print at 6 pt, at the box's own size and never smaller (R3)".
  - `split_into_boxes` (PL-11):

    ```python
    lines, rest = [], text
    while len(lines) < count and rest:
        line, after = split_at_box(rest, template, box)
        if not line:  # nothing more fits: rest is kept whole, its spaces as typed
            break
        lines.append(line)
        rest = after
    return lines + [""] * (count - len(lines)), rest
    ```

  - `_producer_key` and the widened `_headers`, as in Interfaces. `_headers`' docstring keeps R24's reason ("never a box that prints on one page alone, such as a page total") and adds the second kind: a single-page field that a field drawn on another page fills from the same producer, such as Schedule C (12/26)'s page 2 name, `Debtor 1_2`. A page total is a group box with no producer, so it never qualifies.
- [ ] **Step 5: Run them green.** The same command as Step 3: every test passes. If the scan pin flags any template, stop the task for the controller and record the flagged names in the ledger: R3 reaches a box the owner didn't rule on, and `EXPECTED` is never widened to pass (D§4.2 item 2).
- [ ] **Step 6: Mutation M1.** Delete `and not widget.comb` from R3's condition. `test_a_short_comb_or_multi_line_box_never_takes_its_own_size[comb]` and the agreement case's `comb` row fail (the box plans `("Demo", 5.7)`). Revert.
- [ ] **Step 7: Mutation M2.** Compute `own_size` for every auto-size box (an `if not widget.size:` before the branch chain). The `multi-line` rows of the same two tests fail. Revert.
- [ ] **Step 8: Mutation M3.** Change `_prints_below_the_floor`'s `< MIN_SIZE` to `< 9.0`. `test_only_schedule_c_has_a_box_too_short_for_6_pt` fails, naming templates and showing `_FLOOR_RULING`. Revert.
- [ ] **Step 9: Mutation M4.** Widen `_headers` to take every single-page form key not in `own` (drop the field-and-producer test). `test_a_copy_repeats_its_pages_headers_and_nothing_else` fails; the ledger names each failing (form, page), and none failing stops the task. Revert.
- [ ] **Step 9a: Mutation M5.** Delete `("schedule_g", 2)` from `COPY_HEADERS`. `test_every_group_continued_on_copies_has_its_headers_written_down` fails. Revert. (The positive case, a shared producer joining a copy's headers, is first reachable on Schedule C (12/26) and is proven by Task 3 Step 13.)
- [ ] **Step 10: Named runs, green and unedited** (D§4.2 item 3): `pt.sh apps/forms/tests/test_number_boxes.py apps/forms/tests/test_printed_page.py apps/forms/tests/test_box_background.py apps/forms/tests/test_oracle_tier1.py apps/forms/tests/test_oracle_tier2.py apps/forms/tests/test_oracle_tier3.py apps/forms/tests/test_list_of_creditors.py apps/forms/tests/test_form_101_schema.py apps/forms/tests/test_affairs_cells.py apps/forms/tests/test_answer_records.py apps/intake/tests/test_affairs_gaps.py apps/intake/tests/test_affairs_part_2_gaps.py apps/intake/tests/test_intention_gaps.py --ds=config.settings.test -q`. Every test passes, and none of these files is edited. A red here stops the task: R3 or the widening has reached another form.
- [ ] **Step 11: P2's byte check** (D§4.2 item 4).
  - Rerun `build_form_101.py`, `build_form_101a.py`, `build_form_107.py`, `build_form_108.py` and `build_schedule_i_limits.py`, each the way its docstring says ("In practice").
  - Then `/opt/local/bin/git status --porcelain` lists only this task's six files. Any other path stops the task: a limits file, a schema, `step2_verification.json`, `petitionLimits.ts`, `affairsLimits.ts`, `claimTextLimits.ts` or `scheduleILimits.ts`.
  - Compare files with `cmp`, never `rtk diff`.
- [ ] **Step 12: Pre-commit checks.** `ruff check` and `ruff format --check` on the six files, against Step 0's baselines; the three test files' collected counts in the ledger.
- [ ] **Step 13: Commit.**
  - `/opt/local/bin/git add backend/apps/forms/services/text_fit.py backend/apps/forms/services/explain_split.py backend/apps/forms/services/fill_resolver.py backend/apps/forms/tests/test_check.py backend/apps/forms/tests/test_explain_split.py backend/apps/forms/tests/test_continuation_copies.py`.
  - Then `/opt/local/bin/git commit -m "Forms 4i-c Task 1 (T1): A box too short for 6 pt prints at its own size, a text splits across n boxes, and a copy takes a header a shared producer names"`.

---

### Task 2: Schedule C's 12/26 template and its index, by page and rectangle (T2a)

This task only adds files; no schema names them and nothing is deleted (D R-15, R-26).

Rulings carried: I2, R3; P4, P6; R-1, R-7, R-13, R-15, R-23, R-26, R-29; PL-4, PL-6.

**Files:**
- Create `data/forms/pdfs/form-106c-final.pdf` (the job's download byte for byte), `data/forms/field_index/tools/build_form_106c_index.py`, `data/forms/field_index/form-106c-final.index.json` (written by the tool) and `backend/apps/forms/tests/test_form_106c_template.py`.
- Modify `backend/apps/forms/tests/test_check.py`: `EXPECTED`.
- Read only: `build_form_103a_index.py` (the pattern for `_key`, `_in_reading_order`, `index_rows`, `render_tagged`, `dumps` and `main`), `test_form_103a_template.py` (the template test's pattern), and the widget table below.

**Interfaces:**
- Consumes: Task 1's R3 rule, and the scan pin's `EXPECTED`.
- Produces:
  - `build_form_106c_index.py`'s constants: `TEMPLATE = "form-106c-final.pdf"`; `SOURCE_URL = "https://www.uscourts.gov/sites/default/files/document/form-106c-final.pdf"`; `TEMPLATE_SHA256 = "e15e4a5f13de36399cc267ff02b98bd11c57e7bfca1a8bd57350a990e97d3f42"`; `TYPES = {"Text": "adjudicated", "CheckBox": "adjudicated", "RadioButton": "adjudicated"}`; `ROWS`, keyed by `_key(page, rect)` (each PyMuPDF rect value rounded to 1 pt), values `(line, label, column, kind, option_text)`.
  - Its modes: `index` writes the index and prints `wrote …/form-106c-final.index.json: 145 rows`; `render <dir>` writes one tagged PNG per page, one crop per widget (`p<page>-T<n>.png`) and contact sheets (`p<page>-sheet-<k>.png`, 12 crops a sheet in tag order, each captioned with its tag and label: 3 for page 1, 10 for page 2), built with PyMuPDF alone (a new page, `insert_image` per crop, `insert_text` per caption).
  - `index_rows` exits on a template whose sha256 isn't `TEMPLATE_SHA256`, a widget type outside `TYPES`, a widget with no row, a row with no widget, or a label on more than one row. Every row is `basis: "adjudicated"`; `/TU` goes only into `tooltip`, never into a label (its tooltips read "undefined", "[1]" and "[2]").
  - The module docstring, on `build_form_103a_index.py`'s pattern, names the template, source, bytes, hash, `Last-Modified` and ETag (Reference), the method (a hand table by page and rectangle, every crop read by eye), and D§3.4's traps: names reuse 04/25 spellings with other meanings (`description_3` is page 2's first row, `undefined_7` line 2.1's total); the law lines' names follow no order; line 3-1 is a radio whose No state is `/No_2`; page 2's name is `Debtor 1_2`, on one page; every text widget carries its own `/DR` with no `/Encoding`.
  - **Labels, lines, kinds and option texts (PL-4),** unique as the tool requires.
    - **Claim boxes.** The label is `Row {n}: {words}`, `n` from 1 to 13 (Reference's rows), with these words per cell:
      - `description`: "Brief description of the property"
      - `line`: "Line from Schedule A/B"
      - `value`: "Current value of the portion you own"
      - `amount_kind_dollars`: "Amount of the exemption you claim, $"
      - `amount_kind_fair_market_value`: "Amount of the exemption you claim, 100% of fair market value"
      - `amount`: "Amount of the exemption you claim, specific dollar amount"
      - `law_k`: "Specific laws that allow exemption, line {k}"

      Each claim box's `line` is `"2"`; its `kind` is `"text"` (description, line-from, law), `"amount"` (value, amount) or `"checkbox"` (the two ticks). The dollar tick's `option_text` is `"$"`, the 100% tick's `"100% of fair market value, up to any applicable statutory limit"`.
    - **The other boxes** (label: line, kind, `option_text`, which is `""` unless given):
      - p1 T1 "Debtor 1 (First Name, Middle Name, Last Name)", T2 "Debtor 2 (Spouse, if filing) (First Name, Middle Name, Last Name)", T3 "United States Bankruptcy Court for the: district", T4 "United States Bankruptcy Court for the: District of (state)", T5 "Case number (if known)": `""`, `"text"`;
      - p1 T6 "Check if this is an amended filing": `""`, `"checkbox"`, the same words;
      - p1 T7 "Line 1: state and federal nonbankruptcy exemptions": `"1"`, `"checkbox"`, "You are claiming state and federal nonbankruptcy exemptions. 11 U.S.C. § 522(b)(3)";
      - p1 T8 "Line 1: federal exemptions": `"1"`, `"checkbox"`, "You are claiming federal exemptions. 11 U.S.C. § 522(b)(2)";
      - p1 T29 "Line 2.1: total of Column C's specific dollar amounts": `"2"`, `"amount"`;
      - p1 T30 "Line 3: No", T31 "Line 3: Yes": `"3"`, `"checkbox"`, "No" and "Yes";
      - p1 T32 "Line 3-1: No", T33 "Line 3-1: Yes" (the radio kids, kind `"checkbox"` as Form 101's): `"3"`, "No" and "Yes";
      - p2 T1 "Page 2 header: Debtor 1", T2 "Page 2 header: Case number (if known)": `""`, `"text"`.
    - **Column:** the form's own column head as printed on page 1, read on the render, or `""` off the claim rows. Nothing reads it.
  - `test_form_106c_template.py` defines `DAGGER`, Reference's 13 (page, full name) pairs as a literal `frozenset`, which Task 3's every-box size test imports.

The widget table, read at plan time with PyMuPDF on the job's copy: `tag x0 y0 x1 y1 full name`, each rect rounded to 1 pt as `_key` rounds it, each tag in the reading order `(round(y0 / 4), x0)`, and names in Reference's two abbreviations (`fmv…`, `limit…`). Types, on-states and the radio's states are Reference's; a text box is 8.52 pt tall exactly when it is in `DAGGER`, else 8.64. Page 1:

```text
T1 87 64 344 73 Debtor 1
T2 92 84 341 92 Debtor 2
T3 169 109 266 117 United States Bankruptcy Court for the
T4 299 109 344 117 District of
T5 92 126 259 135 Case number
T6 498 126 509 135 Check if this is an
T7 60 388 70 397 You are claiming state and federal nonbankruptcy exemptions 11 USC  522b3
T8 60 400 70 409 You are claiming federal exemptions 11 USC  522b2
T9 457 514 582 522 1
T10 120 519 217 527 description
T11 237 520 308 528 undefined
T12 318 519 328 528 undefined_3
T13 336 520 390 529 undefined_2
T14 457 523 582 531 2
T15 318 531 328 540 fmv
T16 457 532 582 541 3
T17 457 541 582 550 limit
T18 120 545 146 553 Schedule AB
T19 457 567 582 575 1_2
T20 120 572 217 580 description_2
T21 237 573 308 581 undefined_4
T22 318 572 328 581 undefined_6
T23 336 573 390 582 undefined_5
T24 457 576 582 584 2_2
T25 318 584 328 593 fmv_2
T26 457 585 582 594 3_2
T27 120 591 146 600 Schedule AB_2
T28 457 594 582 603 limit_2
T29 334 660 392 669 undefined_7
T30 60 707 70 716 No
T31 60 720 70 728 Yes Did you acquire the property covered by the exemption within 1215 days before you filed this case
T32 73 734 83 742 undefined_8
T33 73 746 83 754 undefined_8
```

Page 2:

```text
T1 85 32 300 40 Debtor 1_2
T2 430 32 574 40 Case number if known
T3 457 152 582 161 1_3
T4 120 157 217 166 description_3
T5 237 158 308 167 undefined_9
T6 318 157 328 166 undefined_11
T7 336 158 390 167 undefined_10
T8 457 161 582 170 2_3
T9 318 170 328 178 fmv_3
T10 457 170 582 179 3_3
T11 120 175 146 183 Line from
T12 457 180 582 188 limit 1
T13 457 199 582 208 limit 2
T14 120 204 217 213 description_4
T15 237 205 308 214 undefined_12
T16 318 204 328 213 undefined_13
T17 336 205 390 214 undefined_14
T18 457 208 582 217 undefined_15
T19 318 217 328 225 fmv_4
T20 457 217 582 226 limit 3
T21 120 227 146 235 Schedule AB_3
T22 457 227 582 235 limit_3
T23 457 253 582 262 1_4
T24 120 258 217 267 description_5
T25 237 259 308 268 undefined_16
T26 318 259 328 267 undefined_18
T27 336 259 390 268 undefined_17
T28 457 262 582 271 2_4
T29 318 271 328 279 fmv_5
T30 457 272 582 280 3_4
T31 120 278 146 287 Schedule AB_4
T32 457 281 582 289 limit_4
T33 457 305 582 313 1_5
T34 120 310 217 318 description_6
T35 237 311 308 319 undefined_19
T36 318 310 328 319 undefined_21
T37 336 311 390 320 undefined_20
T38 457 314 582 323 2_5
T39 318 322 328 331 fmv_6
T40 457 323 582 332 3_5
T41 120 328 146 336 Line from_2
T42 457 332 582 341 limit 1_2
T43 457 352 582 360 limit 2_2
T44 120 357 217 365 description_7
T45 237 358 308 366 undefined_22
T46 318 357 328 366 undefined_23
T47 336 358 390 367 undefined_24
T48 457 361 582 370 undefined_25
T49 318 369 328 378 fmv_7
T50 457 370 582 379 limit 3_2
T51 120 379 146 388 Schedule AB_5
T52 457 379 582 388 limit_5
T53 457 406 582 414 1_6
T54 120 411 217 420 description_8
T55 237 412 308 420 undefined_26
T56 318 411 328 420 undefined_28
T57 336 412 390 421 undefined_27
T58 457 415 582 424 2_6
T59 318 424 328 432 fmv_8
T60 457 424 582 433 3_6
T61 120 431 146 440 Schedule AB_6
T62 457 433 582 442 limit_6
T63 457 457 582 466 1_7
T64 120 462 217 471 description_9
T65 237 463 308 472 undefined_29
T66 318 463 328 471 undefined_31
T67 336 464 390 472 undefined_30
T68 457 467 582 475 2_7
T69 318 475 328 484 fmv_9
T70 457 476 582 484 3_7
T71 120 480 146 489 Line from_3
T72 457 485 582 494 limit 1_3
T73 457 504 582 513 limit 2_3
T74 120 510 217 518 description_10
T75 237 510 308 519 undefined_32
T76 318 510 328 519 undefined_34
T77 336 511 390 519 undefined_33
T78 457 514 582 522 1_8
T79 318 522 328 531 fmv_10
T80 457 523 582 531 2_8
T81 120 532 146 541 Schedule AB_7
T82 457 532 582 541 limit_7
T83 457 559 582 568 1_9
T84 120 564 217 573 description_11
T85 237 565 308 574 undefined_35
T86 318 565 328 573 undefined_37
T87 336 565 390 574 undefined_36
T88 457 568 582 577 2_9
T89 318 577 328 585 fmv_11
T90 457 577 582 586 3_8
T91 120 584 146 593 Schedule AB_8
T92 457 587 582 595 limit_8
T93 457 611 582 619 1_10
T94 120 616 217 624 description_12
T95 237 617 308 625 undefined_38
T96 318 616 328 625 undefined_40
T97 336 617 390 626 undefined_39
T98 457 620 582 628 2_10
T99 318 628 328 637 fmv_12
T100 457 629 582 638 3_9
T101 120 634 146 642 Line from_4
T102 457 638 582 647 limit 1_4
T103 457 658 582 666 limit 2_4
T104 120 663 217 671 description_13
T105 237 664 308 672 undefined_41
T106 318 663 328 672 undefined_42
T107 336 664 390 673 undefined_43
T108 457 667 582 675 undefined_44
T109 318 675 328 684 fmv_13
T110 457 676 582 685 limit 3_3
T111 120 686 146 694 Schedule AB_9
T112 457 685 582 694 limit_9
```

- [ ] **Step 0: Check for drift.**
  - `/opt/local/bin/git rev-parse HEAD` is Task 1's commit.
  - `/bin/ls -1 data/forms/pdfs/*.pdf | wc -l` prints 69.
  - `ls data/forms/pdfs/form-106c-final.pdf data/forms/field_index/form-106c-final.index.json` finds neither.
  - `/usr/bin/grep -n "^EXPECTED" backend/apps/forms/tests/test_check.py` prints `EXPECTED: set[str] = set()`.
  - Record a prettier baseline: `zsh $J/fe.sh ./node_modules/.bin/prettier --check ../data/forms/field_index/form_b103a.index.json` passes, which shows that a tool's `dumps()` writes prettier's layout.
- [ ] **Step 1: Add the template.**
  - `cp /Users/controlroom/.claude/jobs/bb720722/tmp/1226-dl/106c-form/form-106c-final.pdf data/forms/pdfs/form-106c-final.pdf`.
  - `cmp` against the job file prints nothing, and `shasum -a 256 data/forms/pdfs/form-106c-final.pdf` prints `e15e4a5f…3f42`.
- [ ] **Step 2: Write the failing tests** in `test_form_106c_template.py`, on `test_form_103a_template.py`'s pattern (`_tool()` loads the tool by path, and `_rows()` reads the committed index):
  - `test_the_committed_index_is_what_the_tool_writes`: `_tool().dumps(_tool().index_rows(PDF_DIR / TEMPLATE)) == INDEX.read_text()`.
  - `test_the_template_is_the_courts_12_26_form`: 278814 bytes, sha256 `e15e4a5f13de36399cc267ff02b98bd11c57e7bfca1a8bd57350a990e97d3f42`, equal to the tool's `TEMPLATE_SHA256`; page 1's PyMuPDF text, whitespace collapsed, matches `r"Schedule C: The Property You Claim as Exempt\s+12/26"`.
  - `test_every_widget_has_one_row`: 145 rows (112 `Text`, 31 `CheckBox`, 2 `RadioButton`), each (page, tag) once, each matching one PyMuPDF widget by page and 1-pt rect.
  - `test_no_row_is_stacked_and_every_row_is_adjudicated`: every `template_widgets("form-106c-final.pdf")` widget has `stacked` False and `printed` True; every row's `basis` is `"adjudicated"`.
  - `test_each_claim_row_sits_in_one_band_and_its_law_lines_run_down_the_row` (D§3.3): labels parsed with `^Row (\d+): (.+)$` into 13 rows of 10 boxes; every rect read from the PDF's own widgets (`page.widgets()`, found by the index row's page and name, and by rect for a shared name), never from the index's one-decimal rects; each row's boxes on one page, each box's vertical centre within [law line 1's `y0` − 1, law line 4's `y1` + 1]; the four law lines' `y0` strictly increasing, each pitch 9.0-9.4; no box in two rows; `undefined_7` in none.
  - `test_one_box_stands_for_every_description_and_every_law_line` (R-13): the 13 description boxes share one size (97.32 × 8.64); the 52 law boxes are all 124.56 wide, each 8.64 or 8.52 tall; box `"1"` is 8.64, the tallest.
  - `test_no_box_has_a_background_of_its_own`: no widget has `/MK /BG`, read with pypdf off the PDF (the fact behind Task 3's `FORMS_WITH_WORDS_UNDER_THE_DISTRICT` change and ruled-lines deletion).
  - `test_the_short_text_boxes_are_exactly_the_thirteen_dagger_law_lines`: the (page, full name) of PyMuPDF `Text` widgets under 8.6 pt tall, read off the PDF, equals `DAGGER`.

  The other tests find their boxes through the index (`_rows()` or `template_widgets`).
- [ ] **Step 3: Run them red.** `pt.sh apps/forms/tests/test_form_106c_template.py --ds=config.settings.test -q`. Every test that reads the tool or the index fails on its absence (`FileNotFoundError`), the template test included (it reads `TEMPLATE_SHA256`). The background and `DAGGER` tests read the PDF alone, are green on arrival, and are proven in Steps 3a and 3b. Any other result stops the task.
- [ ] **Step 3a: Mutation (backgrounds).** Point the background test's PDF path at a scratch copy in `$J/scratch-4i-c/` whose first text widget gains `/MK << /BG [1] >>`. Write the copy with pypdf in an inline snippet of five lines or fewer. The test fails. Revert the path and delete the copy.
- [ ] **Step 3b: Mutation (`DAGGER`).** Drop `(2, "undefined_44")` from `DAGGER`. The test fails, naming the box. Revert.
- [ ] **Step 4: Write the tool**, as in Interfaces, with `ROWS` holding 145 entries keyed by the widget table's (page, rect) keys.
- [ ] **Step 5: The look.** `… venv-mac/bin/python -I data/forms/field_index/tools/build_form_106c_index.py render $J/scratch-4i-c/crops/`.
  - View the two page PNGs and the 13 contact sheets with the Read tool, and list each crop's tag in the ledger with what it shows. A crop too small to judge on its sheet is opened alone and listed.
  - A crop that contradicts its row's label is fixed in `ROWS`, then re-rendered and viewed again.
  - A tag the render shows that differs from the widget table stops the task for the controller.
- [ ] **Step 6: Write the index.** `… build_form_106c_index.py index`. It prints `wrote …/form-106c-final.index.json: 145 rows`. If it exits ("no row for the widget …", "rows with no widget: …", "labels on more than one row: …"), fix `ROWS` and run it again.
- [ ] **Step 7: Run them green.** Step 3's command passes. `prettier --check ../data/forms/field_index/form-106c-final.index.json` passes.
- [ ] **Step 7a: Mutation (the band and pitch tests).** Copy the index to `$J/scratch-4i-c/`. In `ROWS`, swap row 1's `law_2` and `law_3` labels, run `index`, and run `test_each_claim_row_sits_in_one_band_and_its_law_lines_run_down_the_row`: it fails on the law lines' `y0` order. Swap them back, run `index` again, and `cmp` the index against the copy (nothing printed).
- [ ] **Step 8: The scan pin flags the real template.** With the index on disk, run `pt.sh apps/forms/tests/test_check.py::test_only_schedule_c_has_a_box_too_short_for_6_pt --ds=config.settings.test -q`. It fails with `flagged == {"form-106c-final.pdf"}` and `_FLOOR_RULING`, and nothing else is flagged; show the run. Then set `EXPECTED = {"form-106c-final.pdf"}`, with its comment "Owner ruling R3 (4i-c): Schedule C (12/26)'s 8.64 and 8.52 pt boxes", and run it green. Any other template flagged stops the task for the controller (R-7).
- [ ] **Step 9: Measure P3 (R-23), before any binding is written.**
  - A scratch pytest, `$J/scratch-4i-c/test_p3_personas.py`, run through `pt.sh` with its absolute path. For each cell of every seeded claim (Maria, James, Priya, DeShawn and Andrés; Sarah claims none), in the row it prints in (`ordered_claims`' order), it calls `text_fit.fit` and `pdf_filler._refused_letter` on the 12/26 widget of that row and cell (`template_widgets("form-106c-final.pdf")`).
  - The values are each item's name, its seeded short where one exists, A/B line labels, values, amounts and citations, typed from `seed_demo_data.py`'s `_asset` and `_exempt` rows (Andrés's around `:1598-1599` and `:1849-1860`).
  - The ledger records each planned size or refusal.
  - Expected: James's "(secondhand)" name and Andrés's line 38 and 40 names are refused (114.06, 142.57 and 130.85 pt against 93.32), their three shorts plan at 5.7, and every other value plans at 5.7 (5.6 on a † line). Any other result goes to the controller before Task 3 (it would move P19).
  - Delete the script (PL-6).
- [ ] **Step 10: R3 end to end (R-29), before any binding is written.** A scratch pytest, `$J/scratch-4i-c/test_r3_spike.py`, builds a stand-in schema naming `form-106c-final.pdf` with two bindings, `description` and `3` (a `FormSchema` built in the test with the loader `pdf_filler` reads monkeypatched, or a hand `schedule_c.json` in a temporary schemas directory on `conftest.py`'s `_with_group` pattern; record which). It runs `PDFFormFiller().fill("schedule_c", {"description": "Laptop", "3": "735 ILCS 5/12-1001(b)"})`, gives each baked `get_text("dict")` span to the widget whose rect holds its centre, and records, for the same two widgets, pypdf's `/Helv … Tf` in the appearance `TextStreamAppearance` builds with the widget's own `/DR` and with it deleted. Pass: the description's span rounds to 5.7 and the law line's to 5.6. **Any other size stops the work, and Task 3 is not dispatched**; the fix (T1's rule, pypdf under 6 pt, or the bake) lands on top of this task. Delete the script.
- [ ] **Step 11: Named runs.** `pt.sh apps/forms/tests/test_form_106c_template.py apps/forms/tests/test_check.py apps/forms/tests/test_field_index.py apps/forms/tests/test_checks.py --ds=config.settings.test -q`, then `check`. The schemas are unchanged, so `check` stays green with a 70th PDF on disk. `/bin/ls -1 data/forms/pdfs/*.pdf | wc -l` prints 70.
- [ ] **Step 12: Pre-commit checks.**
  - `ruff check --config backend/pyproject.toml` and `ruff format --check --config backend/pyproject.toml` on the tool.
  - `ruff check` and `ruff format --check` on the two test files, and their collected counts in the ledger.
  - `/opt/local/bin/git status --short` lists exactly the four new paths and `test_check.py`, and no scratch path.
- [ ] **Step 13: Commit.**
  - `/opt/local/bin/git add data/forms/pdfs/form-106c-final.pdf data/forms/field_index/tools/build_form_106c_index.py data/forms/field_index/form-106c-final.index.json backend/apps/forms/tests/test_form_106c_template.py backend/apps/forms/tests/test_check.py`.
  - Then `/opt/local/bin/git commit -m "Forms 4i-c Task 2 (T2a): Schedule C's 12/26 template and its index, by page and rectangle"`.
- [ ] **Step 14 (controller): Pre-run A0** (R-30). Archive Task 2's commit as it is, with both templates and both indexes, into `$J/prerun-4i-c-a0/`, and run the whole backend unfiltered. Every red is a Task 1 or Task 2 slip: by file, Task 1's engine tests, or Task 2's template test and the scan pin. It is fixed on top of Task 2 by an explicit-path commit with its red shown, and A0 is re-run on that head; pre-run A and Task 3 wait for a green A0.
- [ ] **Step 15 (controller): Pre-run A.** Archive Task 2's (green) head into `$J/prerun-4i-c-a/`, move `data/forms/pdfs/b_106c_0425-form.pdf` and `data/forms/field_index/b_106c_0425-form.index.json` out of that tree, change nothing else, and run the whole backend unfiltered. Every red A0 didn't show reads Schedule C's 04/25 files; sort each file into Task 3's Part 1 or Part 2 list, adding one on neither to the part that owns its kind (Schedule C's own tests to Part 1; oracle, printed-page and count tests to Part 2) and reporting it. Pre-run A seeds Task 3's list without completing it (R2-17); pre-run B checks what is left.

---

### Task 3: Schedule C moves to the 12/26 edition, with its Column C total (T2b)

The switch: one commit, in two dispatches on one tree (D R-26). Part 1: the tool, schema, readers, rule, Schedule C's own tests and the RF tests. Part 2: the oracle tiers, the printed-page and box tests and the count pins. One reviewer reviews the combined diff before the commit.

Rulings carried: R3, R4, R5, R6 (the deletion), R9; P3-P12, P19, P20; R-2 to R-6, R-8 to R-10, R-12, R-15, R-17, R-24, R-26, R-28; PL-2, PL-4, PL-5, PL-7, PL-14, PL-16, PL-18, PL-19.

**Before dispatch (controller):** pre-runs A0 (green) and A have run (Task 2 Steps 14-15); each part's brief carries pre-run A's red files for it; Task 2's ledger holds R-29's two `/DR` readings, which Part 1 Step 3 reads.

**Files** (at abfca9f):
- **Part 1, modify:** `data/forms/field_index/tools/build_schedule_c.py` (`TEMPLATE` `:29`, `COLUMNS` and `_ROWS` `:31-53`, `CELL_WORDS` `:55-62`, `AMOUNT_KIND_CHOICES` and `LINES` `:65-87`, `DISTRICT` `:88`, `PAGE_NUMBERS` `:91-94`, `slot()`, `evidence()`, `build()`); `backend/apps/forms/services/exemption_items.py` (`SCHEDULE_C` `:33`, `fits_law`, `ExemptionRow`, `_read_rows`, `exemption_answer`); `…/fill_resolver.py` (`EXEMPTION_CELLS` and `_EXEMPTION_ANSWER_BINDING` `:447-457`, `resolve_binding`'s docstring `:487-490`); `…/derivations.py` (the new rule, `DERIVATIONS` `:1680`, `RULE_FIXES` `:1934`).
- **Part 1, regenerate:** `data/forms/schemas/schedule_c.json` and Schedule C's rows in `data/forms/field_index/audit/step2_verification.json` (every other row byte for byte; `merged()` keeps Schedule C's place).
- **Part 1, delete:** `data/forms/pdfs/b_106c_0425-form.pdf` and `data/forms/field_index/b_106c_0425-form.index.json`.
- **Part 1, tests:** `backend/apps/forms/tests/test_schedule_c_schema.py`, `test_schedule_c_rows.py`, `test_exemption_items.py`, `test_exemption_rows.py`, `test_schedule_c_gate.py`, `test_rule_fixes.py`, `test_check.py` (two rows); `backend/apps/intake/tests/test_exemptions_api.py`.
- **Part 2, tests:** `backend/apps/forms/tests/test_oracle_tier1.py`, `test_oracle_tier2.py`, `test_oracle_tier3.py`, `test_printed_page.py`, `test_box_background.py`, `test_group_fixes.py`, `test_pdf_filler.py`, `test_continuation_copies.py`.
- **Re-run only:** `backend/apps/forms/tests/test_schedule_c_generator.py`, `test_form_101_estimate.py`, `test_form_108_prints.py`, `test_api_readback.py`, `test_registry.py`, `test_form_103a_generator.py`; `backend/apps/intake/tests/test_seed_demo_data.py`, `test_exempt_states.py`.
- **Untouched:** `apps/intake/exemptions.py`, `serializers.py` (its `fits_law` call is carried), `binding_fix`, `time_packet.py`.

**Interfaces:**
- Consumes: Task 1's R3, `split_into_boxes(text, template, box, count)` and widened `_headers`; Task 2's `form-106c-final.pdf`, its index with PL-4's labels, and `DAGGER` (from `test_form_106c_template.py`).
- Produces:
  - **The schema** (D§6): `template_filename` `"form-106c-final.pdf"`, `template_version` `e15e4a5f…3f42`, `groups` `{"c_part_2": {"extra_page": 2}}`, no `page_numbers`. 140 fields: 13 slots × 10 cells, each `asked`, `legal_review: true`, `binding="exemptions.claims[].<cell>"`, labelled `f"Exemption claim: {CELL_WORDS[cell]}"`, with `choices={"true": "/On"}` on the two ticks; and Reference's ten other boxes. `CELL_WORDS` keeps today's words (the two ticks and `amount` "Amount of the exemption you claim", `law_1`-`law_4` "Specific laws that allow exemption"). The line boxes carry today's `LINES` labels (line 1's two "Which set of exemptions are you claiming?", line 3's two "Are you claiming a homestead exemption of more than $214,000?", line 3-1's radio its question); the court boxes "United States Bankruptcy Court for the" and "District of"; both name boxes "Debtor 1"; `undefined_7` line 2.1's sentence (Reference).
  - **In `exemption_items.py`:**
    - `SCHEDULE_C = "form-106c-final.pdf"` and `LAW_LINE = "1"`;
    - `_law_words(text: str) -> str`, returning `" ".join(_as_printed(text).split())` (R-28);
    - `law_lines(text: str) -> tuple[str, str, str, str]` (D§5.2, PL-16): `lines, rest = split_into_boxes(_law_words(text), SCHEDULE_C, LAW_LINE, 4)`. With no `rest` it returns `tuple(lines)`; with one it returns `(_law_words(text), "", "", "")`, which `check()` refuses on line 1 of any row;
    - `fits_law(text: str) -> bool`: `split_into_boxes(_law_words(text), SCHEDULE_C, LAW_LINE, 4)[1] == ""`;
    - `ExemptionRow` gains `law_lines: tuple[str, str, str, str]` as its last field, with no default. `law` stays;
    - `_read_rows`: a typed law's `law` is `_law_words(claim.other_law or "")` (in place of `.strip()`), and each row's `law_lines` is `law_lines(law)`, computed once a row. The stored kind is read once as `kind = (claim.amount_kind or "").strip().lower()`, which is `amount_kind` and decides the amount (`… if kind == "dollars" else ""`; PL-2);
    - `_LINE_1_ANSWERS = frozenset({"state_and_federal", "federal"})` and `_LINE_3_ANSWERS = frozenset({"no", "yes"})`;
    - `exemption_answer(session, key)` answers `line_1_state_and_federal`, `line_1_federal`, `line_3_no` and `line_3_yes` as `_answer_tick(<stored line_1 or line_3>, <box answer>, <known set>)`, importing `_answer_tick` from `fill_resolver` beside `ASSET_CELLS` (a module-level import already, so no new cycle). With no record it returns `""`. The raw `line_1`, `line_3`, `line_3_1` and `funds_available` keep today's behaviour.
  - **In `fill_resolver.py`:**
    - `_AMOUNT_KINDS = frozenset({"dollars", "fair_market_value"})` and `_UNMAPPED = "unmapped"`;
    - `_answer_tick(answer: str, box: str, known: frozenset[str]) -> str` (PL-2), defined below the existing `_tick(on: bool)`, which keeps its bytes and callers;
    - `EXEMPTION_CELLS` holds exactly `description`, `line`, `value`, `amount_kind_dollars` (`_answer_tick(row.amount_kind, "dollars", _AMOUNT_KINDS)`), `amount_kind_fair_market_value` (`_answer_tick(row.amount_kind, "fair_market_value", _AMOUNT_KINDS)`), `amount`, and `law_1` to `law_4` (`row.law_lines[0]` to `[3]`);
    - `_EXEMPTION_ANSWER_BINDING` takes the eight keys `line_1`, `line_3`, `line_3_1`, `funds_available`, `line_1_state_and_federal`, `line_1_federal`, `line_3_no` and `line_3_yes` (it stays a `fullmatch`).
  - **In `derivations.py`**, D§6.5's rule, verbatim, defined above `DERIVATIONS`:

    ```python
    def _schedule_c_column_c_total(session) -> str:
        """Line 2.1: the dollar claims Schedule C prints, added up; 0.00 with none (owner R5)."""
        from apps.forms.services.exemption_items import exemption_rows  # it imports this module

        return _fmt(sum((Decimal(r.amount) for r in exemption_rows(session) if r.amount), _ZERO))
    ```

    It is registered as `"schedule_c_column_c_total"` in `DERIVATIONS`, with `"schedule_c_column_c_total": {"page": "/exemptions"}` in `RULE_FIXES`.
  - `COPY_HEADERS[("schedule_c", 2)] == frozenset({"Debtor 1_2"})`, measured in Part 2 Step 1.

#### Part 1 (T2b-1)

- [ ] **Step 0: Check for drift.**
  - `/opt/local/bin/git rev-parse HEAD` is Task 2's commit, or a pre-run fix on top of it.
  - Re-grep `SCHEDULE_C =`, `def fits_law`, `class ExemptionRow`, `def _read_rows`, `def exemption_answer`, `^EXEMPTION_CELLS`, `^_EXEMPTION_ANSWER_BINDING`, `^DERIVATIONS` and `^RULE_FIXES`.
  - `/usr/bin/grep -n "^def _tick\|^def _answer_tick" backend/apps/forms/services/fill_resolver.py` prints only `def _tick(on: bool) -> str:` (`:309`); after Step 5 it prints that line and `_answer_tick`, and `_tick`'s line is unchanged.
  - Record ruff baselines of every Part 1 Python file, the tool's with `--config backend/pyproject.toml`.
  - Read pre-run A's Part 1 red list from the brief.
- [ ] **Step 1: Write the failing tests.**
  - **`test_schedule_c_schema.py`**, rebuilt from the new index (P6): `_index()` reads `form-106c-final.index.json`, `LABEL = re.compile(r"^Row (?P<n>\d+): (?P<words>.+)$")`, `COLUMN_BY_WORDS` maps PL-4's words to the ten cells, and the `page_number_keys` import goes. Tests:
    - `test_every_box_a_claim_prints_is_on_the_row_and_column_its_label_names`: each `exemptions.claims[]` field's label is `{(f.row, cell)}`, `len(bound) == 130`, every labelled pair bound;
    - `test_every_exemptions_binding_is_the_filers_own_answer`: every `exemptions.` field `asked`, `legal_review` True;
    - `test_the_rules_are_the_name_the_court_and_line_2_1s_total`: derived rules exactly `{"full_name", "court_district", "court_state", "schedule_c_column_c_total"}`; `full_name` binds `Debtor 1` and `Debtor 1_2`; `undefined_7`'s one field is `derived`, that rule, `legal_review` False, labelled with line 2.1's sentence;
    - `test_every_box_schedule_c_draws_is_bound`: all but `{(1, "T2"), (1, "T5"), (1, "T6"), (2, "T2")}`;
    - `test_line_1_3_and_3_1_tick_the_box_the_filers_answer_names`: Reference's five line fields, binding and `choices` exactly;
    - `test_c_part_2_continues_on_copies_of_page_2_with_no_page_numbers`: `extra_page` 2, no `number`, `number_boxes`, `totals`, `sheet` or schema `page_numbers`; 130 slot fields, `repeat_capacity` 13, rows 1-13;
    - `test_a_refusal_quotes_the_forms_own_words_for_the_box`, re-pointed: `words` gains the ten cells with `CELL_WORDS`' words, `len(slots) == 130`, each slot labelled `"Exemption claim: " + words[cell]`, and the five line fields carry `LINES`' words under their 12/26 names.
  - **`test_schedule_c_rows.py`:**
    - `_COLUMNS` holds the ten cells and `_TABLE` Reference's 13 rows, every name in full; `_box(row, cell)` follows PL-5, and `_TABLE` is read only by the row-and-column test.
    - `test_each_claim_prints_in_its_own_row_and_column`: 13 claims, each cell read at `_TABLE`'s name; `odd_kind` keeps its 100% claims, which tick only `amount_kind_fair_market_value`.
    - `test_line_1_3_and_3_1_print_the_filers_answers` and `test_line_3_1_stays_blank_under_line_3_no`: line 1 `state_and_federal` ticks T7 only and `federal` T8 only; line 3 `no` ticks `No` only and `yes` T31 only; line 3-1 prints `/No_2` or `/Yes` only under line 3 Yes; with no answers every one is blank.
    - `test_the_fourteenth_claim_continues_on_a_copy_of_page_2_with_the_filers_name` (RF5, was the 16th): parts `[form, copy(page=2, number=1)]`; the copy's `description_3` is item 14's name and its `Debtor 1_2` the full name; no copy key starts with `page`; the form's `undefined_7` adds all 14.
    - `test_twenty_five_claims_print_two_copies_and_twenty_four_print_one` (replacing the 28-claim test). Claim 14 is 100% of fair market value with `other_law` of 32 × "word"; claim 24 is $24.00 under a catalog law the file's other claims use; the rest are $1.00. Then:
      - with 24 claims, one copy holds claims 14-24 in `description_3` … `description_13`; with 25, copy 2 holds claim 25 in `description_3`, `description_4` absent or blank;
      - every one of the ten cells of copy 1's row 3 (claim 14) and row 13 (claim 24), read as `copy["values"].get(_box(r, c), "")`: `description`, `line` and `value` are the item's name, A/B line and value as the test typed them; claim 14 ticks `amount_kind_fair_market_value` only, `amount` is `""`, and `law_1`-`law_4` each read "word" × 8; claim 24 ticks `amount_kind_dollars` only, `amount` is `"24.00"`, `law_1` is the catalog citation and `law_2`-`law_4` are `""`;
      - no copy holds any of rows 1 and 2's boxes (`_box(1, c)`, `_box(2, c)`).
    - `test_a_claim_with_no_answers_prints_no_law_no_tick_and_no_amount`: row 1's ticks, `amount` and `law_1`-`law_4` blank.
    - `test_an_amount_kind_no_answer_can_have_is_refused_not_printed_blank`: unchanged (`"demo"`, `UnmappedChoice`).
    - `test_an_answer_no_box_names_is_refused_whatever_its_spelling` (PL-2), over `("amount_kind", "on")`, `("amount_kind", "off")`, `("amount_kind", "true")`, `("line_1", "on")` and `("line_3", "off")`, each stored directly: `resolve_parts(load_schema("schedule_c"), _fresh(session))` raises `UnmappedChoice`.
    - `test_a_known_answer_stored_in_another_case_still_ticks_only_its_own_box`: `amount_kind=" Dollars "`, `amount=Decimal("100")`, stored directly, ticks only `_box(1, "amount_kind_dollars")`, prints `"100.00"` in `_box(1, "amount")`, and `undefined_7` reads `"100.00"`.
    - `test_a_long_typed_law_flows_across_the_claims_four_law_lines` (RF1): 32 × "word"; row 1's `1`, `2`, `3` and `any applicable statutory limit` each print "word" × 8.
    - `test_a_law_prints_whole_or_is_refused_on_every_row_as_the_exemptions_page_says` (PL-16):
      - premise: no `_box(r, "law_1")` is a `DAGGER` name, and each has box `"1"`'s `width`, `height`, `margin`, `font` and `size`;
      - the token is the shortest run of "x" whose `text_fit._width` on 12/26's `/Helv` exceeds a law line's room at 5.7 but not 5.6 (expected `"x"*43`), in the ledger;
      - texts: 32 × "word", and 8, 16 and 24 × "word" each followed by the token (so it reaches line 2, 3 and 4);
      - for each text and row r, `PDFFormFiller().check("schedule_c", dict(zip((_box(r, f"law_{k}") for k in range(1, 5)), law_lines(text))))` raises `ValueTooLong` exactly when `fits_law(text)` is False.
    - `test_every_box_of_a_full_page_prints_at_its_own_boxs_size` (RF2): 13 dollar claims on items with a known value, each law 32 × "word"; Generate, then `fill()`; each `get_text("dict")` span goes to the widget whose rect holds its centre; each of the 109 bound text boxes (13 × 8 text cells, both names, the court's two boxes, `undefined_7`) draws one; a `DAGGER` span rounds to 5.6, every other to 5.7.
    - `test_line_2_1_adds_the_dollar_claims_schedule_c_prints` (RF3), parametrized over D's eight rows, verbatim:

      | Claims | `undefined_7` |
      |---|---|
      | $100.00 dollars, $250.50 dollars, one 100% claim | `"350.50"` |
      | only one 100% claim | `"0.00"` |
      | `no_claims` | `"0.00"` |
      | a $40.00 claim whose property was deleted, beside a $10.00 one | `"10.00"` |
      | 14 claims of $1.00 | `"14.00"` (row 14 is on the copy) |
      | a 100% claim stored directly with `amount=Decimal("500.00")`, beside a $10.00 dollar claim | `"10.00"`, and that 100% row's `amount` box `""` |
      | one $0.00 dollar claim | `"0.00"`, and its `amount` box `"0.00"` |
      | one $0.00 dollar claim beside a $5.00 one | `"5.00"` |

    - `test_a_line_2_1_total_too_wide_for_its_box_is_refused_with_the_exemptions_page_link` (RF3): `check("schedule_c", {"undefined_7": "9" * 14 + ".99"})` passes; `"9" * 15 + ".99"` raises `ValueTooLong` with `.page == "/exemptions"`, `.step is None`, and a message naming the box by line 2.1's sentence and ending "Shorten it.".
    - `test_a_long_schedule_c_bakes_its_copies_right_after_page_2_each_with_the_filers_name` (RF5), over 14 and 25 dollar claims of $1.00 on items "Demo item 1" … "Demo item n": Generate, `pdf = PDFFormFiller().fill("schedule_c", parts)`, `read_drawn("schedule_c", pdf, parts)`. Then:
      - `len(pymupdf.open("pdf", pdf))` is 3 or 4;
      - page 2's `description_3` reads "Demo item 3" and `Debtor 1_2` the full name;
      - copy 1's `description_3` reads "Demo item 14", its `_box(3, "amount")` `"1.00"`, its `Debtor 1_2` the full name, and with 14 claims its `description_4` `""`;
      - with 25, copy 1's `description_13` reads "Demo item 24", and copy 2's `description_3` "Demo item 25", its `Debtor 1_2` the full name and its `description_4` `""`;
      - page 1's `undefined_7` reads `"14.00"` or `"25.00"`.
    - `test_a_full_name_one_letter_too_long_for_page_2s_name_box_is_refused_with_the_your_information_link` (RF6): two synthetic names ("Demo …"), a letter apart, measured at 5.7 pt with PyMuPDF's Helvetica (`pymupdf.get_text_length(…, fontname="helv")`, the second source `test_check.py` uses), widths in the ledger: the shorter fits 210.2 pt and the longer doesn't. With 14 claims the shorter prints in `Debtor 1`, `Debtor 1_2` and the copy's `Debtor 1_2`; the longer is refused at Generate with 422 `{"form_type": "schedule_c", "error": <ValueTooLong's sentence naming the box>, "step": "debtor_info"}`.
    - `test_a_schedule_ab_number_of_four_digits_after_its_line_is_refused_on_the_line_from_box` (RF6): `check("schedule_c", {"Schedule AB": "17a.100"})` passes, `"17a.1000"` raises `ValueTooLong`, and that field's `fix_for` is `{"page": "/exemptions"}`.
  - **`test_exemption_items.py`:**
    - `test_a_description_fits_until_the_box_is_full`: `"M" * 19` fits, `"M" * 20` doesn't.
    - `test_a_law_fits_until_its_four_lines_are_full` (renamed): 32 × "word" fits, 33 doesn't.
    - `test_a_letter_the_form_cannot_print_never_fits`: kept.
    - `test_every_listed_law_prints_on_its_first_line_alone` (renamed from `:199`): `law_lines(c) == (c, "", "", "")` for every citation in force.
    - `test_a_typed_laws_spaces_tabs_and_line_breaks_print_as_single_spaces`, over `" a b "`, `"a  b"`, `"a\nb"`, `"a\tb"`, `"\n".join(["word"] * 33)` and `"M" * 40`: no line starts or ends with a space or holds two in a row, and the non-blank lines joined by one space equal `_law_words(text)`.
    - `test_an_unbroken_word_too_wide_for_a_line_never_fits_and_never_prints_below_a_blank_line` (PL-14): `fits_law("M" * 40)` is False, `law_lines("M" * 40) == ("M" * 40, "", "", "")`, and `check("schedule_c", {"1": "M" * 40})` raises `ValueTooLong`.
    - `test_the_seeded_short_descriptions_fit_and_the_names_they_replace_do_not` (RF6): "Bed, couch, table, kitchenware", "Driving payouts earned" and "Delivery bags, mount, dash cam" fit and appear verbatim in `seed_demo_data.py` and `frontend/e2e/fixtures/personas.ts`, read as text; "Bed, couch, table, kitchenware (secondhand)", "Driving payouts already earned, not yet paid by the apps" and "Insulated delivery bags, phone mount, dash camera" don't fit.
  - **`test_exemption_rows.py`** (R2-1): both `ExemptionRow(...)` constructions gain `law_lines`.
    - `test_each_column_binding_reads_its_cell_of_every_row` expects exactly the ten cells, one list per cell in print order (the line 3 car, then the line 7 laptop): `description`, `line`, `value` and `amount` are `[getattr(r, attr) for r in rows]`; `amount_kind_dollars == ["", "true"]`, `amount_kind_fair_market_value == ["true", ""]`; `law_1 == [r.law for r in rows]`, `law_2`-`law_4 == ["", ""]`; `exemptions.claims[].law` and `….amount_kind` raise `ValueError`.
    - `test_a_resolve_reads_the_rows_once_for_every_box_that_asks`: its schema's `columns` become `("description", "line", "law_1")`.
    - `test_a_short_description_prints_only_while_the_items_name_does_not_fit` (`:112`) gains cost 3's boundary: `"M" * 19` with a stored short prints its name, `"M" * 20` prints the short.
  - **`test_schedule_c_gate.py`:** `test_a_stored_law_longer_than_four_lines_refuses_schedule_c_with_a_link_to_the_exemptions_page` (RF1, PL-7):
    - read `GET /api/intake/sessions/{id}/gaps/` first;
    - store an `ExemptionClaim` directly, its `asset` the file's `_laptop(session)` row (`ab_line="7"`), `other_law` 33 × "word", and assert `exemption_rows(session)` holds it, so it is a printed claim;
    - Generate returns 422 `{"form_type": "schedule_c", "error": "“Exemption claim: Specific laws that allow exemption” is too long to fit on the court form, even in small print. Shorten it.", "page": "/exemptions"}`;
    - `GET …/exemptions/`, then a PUT of `{"claims": <the GET's claims as returned>}`, is 400 `{"claims": {"0": {"other_law": ["This law doesn't fit in its box on Schedule C."]}}}`, the stored claim unchanged;
    - the `/gaps/` reply equals the one read first.

    The file's catalog cases (`:109`, `:116`, `:142`) re-run unedited.
  - **`test_exemptions_api.py`:**
    - `test_a_typed_law_four_lines_hold_saves_and_one_word_more_is_refused` (RF1): 32 × "word" (159 characters) is 200; 33 is 400 `{"claims": {"0": {"other_law": ["This law doesn't fit in its box on Schedule C."]}}}`; `"x" * 301` is the existing max-length 400.
    - `test_the_exemptions_page_and_generate_agree_on_a_typed_law`, over `" a b "`, `"a  b"`, `"a\nb"`, `"a\tb"`, `"\n".join(["word"] * 33)` and `"\n".join(["word"] * 32)`, importing `law_lines` inside its body (so the file's other tests still collect): the PUT's 200 or 400 matches whether `check("schedule_c", dict(zip(("1", "2", "3", "any applicable statutory limit"), law_lines(text))))` passes; 33 words are refused by both, 32 accepted by both.
  - **`test_rule_fixes.py`:** the rule-fix table (`:448`) gains `("schedule_c_column_c_total", {"page": "/exemptions"})`.
  - **`test_check.py`:** `test_an_auto_size_box_starts_where_pypdf_would_size_it` gains `("schedule_c", "description", 1, "Laptop", "height")` and `("schedule_c", "3", 1, "735 ILCS 5/12-1001(b)", "height")`.
- [ ] **Step 2: Run them red** on Task 2's tree: `pt.sh` with every Part 1 test file. Expected (after D §13 T2b step 6, corrected by PL-18):
  - RF1's PUT test fails at 33 words (200, not 400: 04/25's law box `2.1` takes 40 "word "s, `test_exemption_items.py:175`); 32 words pass;
  - the agree test fails on its in-body import of `law_lines`, and `test_exemption_items.py` errors at collection on the module-level import of `law_lines` and `_law_words`;
  - the two pypdf rows fail (`description` is 04/25's box);
  - RF3's table, RF5's part, boundary and drawn tests, RF6's name test, PL-16's sweep and the other-case test fail (`undefined_7` is 04/25 row 2's amount, `Debtor 1_2` is unknown, copies start at row 16, `_box` finds no `law_1` or `amount_kind_dollars`);
  - the `test_exemption_rows.py` rewrites fail on unknown cells and `law_lines`, and cost 3's `"M" * 19` case prints the short (04/25's box holds under 15.83 em);
  - the schema and rows rewrites fail on 04/25's names;
  - the R9 gate test fails at its 422 (33 words fit 04/25's box).

  RF3's too-wide case names a box whose meaning changes, so the ledger records whatever red this tree gives; its proof is Step 11. PL-2's spelling test is green on 04/25's two-state map; its proof is Step 12. Show each run, then write `$J/4i-c-t2b-1-red.patch` (PL-19).
- [ ] **Step 3: The pypdf helper.** If R-29's two `/DR` readings in Task 2's ledger differ, `_pypdf_stream` (`test_check.py`) deletes the widget's own `/DR` first, as `_draw` does. If they are equal, it is unchanged. The ledger says which.
- [ ] **Step 4: Implement the tool, then run it.**
  - `build_schedule_c.py`, as in Interfaces: `TEMPLATE = "form-106c-final.pdf"`; `COLUMNS` the ten cells and `_ROWS` Reference's 13 rows, every name in full; `slot()` sets `{"true": "/On"}` on the two ticks and asserts the widgets' states are `{"/On"}`; `LINES` Reference's five line fields; the court boxes, both names and `undefined_7` as `rule_field`s; `AMOUNT_KIND_CHOICES`, `DISTRICT` and `PAGE_NUMBERS` gone; `build()` writes `"groups": {GROUP: {"extra_page": 2}}` and no `page_numbers`; `evidence()` gains a basis for `court_district` and `court_state` ("prints the court as on Form 101 (4i-c P10)") and for `schedule_c_column_c_total` ("line 2.1 adds the dollar claims Schedule C prints, 0.00 with none (owner R5)"). The module docstring names the 12/26 template and `build_form_106c_index.py`'s index.
  - Run `… venv-mac/bin/python -I data/forms/field_index/tools/build_schedule_c.py`. It prints `addendum rows for schedule_c: 140`.
  - Don't run `check` yet: the schema names the rule `schedule_c_column_c_total`, which `DERIVATIONS` gains in Step 5.
  - `/opt/local/bin/git diff --stat data/forms/field_index/audit/step2_verification.json` touches only Schedule C's run of rows.
  - Delete `data/forms/pdfs/b_106c_0425-form.pdf` and `data/forms/field_index/b_106c_0425-form.index.json` (`/opt/local/bin/git rm` each).
- [ ] **Step 5: Implement the readers and the rule**, as in Interfaces: `exemption_items.py`, `fill_resolver.py` (with `resolve_binding`'s docstring naming the ten cells and the eight answer keys) and `derivations.py`. Then run `check` and record it: E002's hash and E003-E007 read the new schema against Task 2's index, and any error stops the task.
- [ ] **Step 6: Run them green.** Every Part 1 test file passes. Write `$J/4i-c-t2b-1-green.patch` (PL-19).
- [ ] **Step 7: Mutation (invariant 1).** `_read_rows` prints `money_or_blank(claim.amount)` whatever the kind. `test_exemption_rows.py`'s 100%-claim test (`:158`) and `test_a_claim_with_no_answers_prints_no_law_no_tick_and_no_amount`, or RF3's stored-amount row, fail. Revert.
- [ ] **Step 8: Mutation (invariant 2).** `exemption_answer` returns `line_3_1` whatever line 3 says. `test_exemption_rows.py`'s line 3-1 test (`:214`) and `test_line_3_1_stays_blank_under_line_3_no` fail. Revert.
- [ ] **Step 9: Mutation (invariant 3).** In `_read_rows`, drop `if c.asset_id in by_id` from the claims comprehension and read `item = by_id.get(claim.asset_id) or ExemptionItem(id=0, name="Demo gone", line_label="", value=None, description_fits=True)`. `test_a_claim_whose_property_is_gone_never_prints` (`test_exemption_rows.py:72`) fails, and RF3's deleted-property row reads `"50.00"`. Revert.
- [ ] **Step 10: Mutation (RF3's stored amount).** The rule returns `_fmt(sum((c.amount for c in session.exemption_claims.all() if c.amount is not None and c.asset_id in {i.id for i in exemption_items(session)}), _ZERO))`: every stored amount on a live item, whatever its kind. RF3's stored-amount row reads `"510.00"`. Revert.
- [ ] **Step 11: Mutation (RF3's fix).** Drop the total's `RULE_FIXES` entry. The too-wide test fails on `.page is None`. Revert.
- [ ] **Step 12: Mutation (PL-2).** `_answer_tick` returns the normalized answer in place of `_UNMAPPED`, which is D's pass-through. All five rows of `test_an_answer_no_box_names_is_refused_whatever_its_spelling` fail: `on` and `true` tick both boxes and `off` ticks neither, so none raises. Revert.
- [ ] **Step 12a: Mutation (PL-2's amount).** Restore `claim.amount_kind == "dollars"` as `_read_rows`' amount test. The other-case test fails on the amount box (`""`) and `undefined_7` (`"0.00"`). Revert.
- [ ] **Step 12b: Mutation (PL-16).** Restore D's rule in `law_lines`: the rest goes into the first blank line, or after line 4's words. The row sweep fails on the token texts' † rows (rows 11-13 for 8 words, the rows whose line 3 is a † line for 16, row 4 for 24), where `check()` now passes. Revert.
- [ ] **Step 13: Mutation (RF5's widening).** Drop Task 1's widening from `_headers`. The drawn-copies test fails: copy 1's `Debtor 1_2` reads `""`. Revert.
- [ ] **Step 13a: Mutation (R9's silence, PL-7).** Make `completion_gaps` append a `Gap(message="Demo", step="review", kind="detail", forms=("schedule_c",))` whenever a stored claim's `other_law` fails `fits_law`. The R9 gate test fails on its `/gaps/` equality. Revert.
- [ ] **Step 13b: Mutation (a copy row's other cells).** In `_copies`' `for f in printed` loop, skip a field whose binding ends in `.law_4` (`continue`). The 24/25 boundary test fails on copy 1's row 3 `law_4`, while the description, name and page 2 tests stay green. Revert.

  Invariant 4 (the catalog is read only for a printed claim's law) needs no mutation. `test_schedule_c_gate.py:109`, `:142` and `test_exemption_rows.py:346` re-run unedited, since `law_lines` runs only on printed rows.
- [ ] **Step 14: Named runs.**
  - Every Part 1 test file, then `pt.sh apps/forms/tests/test_checks.py apps/forms/tests/test_schedule_c_generator.py apps/forms/tests/test_form_103a_generator.py apps/forms/tests/test_form_101_estimate.py apps/forms/tests/test_form_108_prints.py apps/forms/tests/test_api_readback.py apps/forms/tests/test_registry.py apps/intake/tests/test_seed_demo_data.py apps/intake/tests/test_exempt_states.py --ds=config.settings.test -q`. All green.
  - Then `check`, and `makemigrations --check --dry-run` ("No changes detected").
  - Run ruff on every Part 1 Python file, the tool's with the config, and record each Part 1 test file's collected count.
- [ ] **Step 15: Hand back. No commit.** Every Part 1 change is to a tracked file or a deletion; no file is created. Report every red, run and mutation.
- [ ] **Step 16 (controller): Save and check Part 1's tree.**
  - `/opt/local/bin/git diff --binary HEAD > $J/4i-c-t2b-1.patch` (PL-18). `/usr/bin/grep -c '^deleted file mode' $J/4i-c-t2b-1.patch` prints 2.
  - Run the fast suites and list the reds left in the ledger. Each must be one of pre-run A's Part 2 files or a Part 2 file under "Files"; any other red goes back to Part 1.
  - Dispatch Part 2 on this tree. If Part 2 stalls, the patch restores Part 1's tree.

#### Part 2 (T2b-2)

- [ ] **Step 1: Fill the pin checklist before editing** (D§12): each pin's value now, new value and source. Part 1 changed several of these files, so "Now" is read from HEAD (still Task 2's commit): `/opt/local/bin/git grep -n <literal> HEAD -- <file>`, and for the addendum rows `/opt/local/bin/git show HEAD:data/forms/field_index/audit/step2_verification.json > $J/scratch-4i-c/step2-head.json`, then `… venv-mac/bin/python -I -c "import json,sys; print(sum(x['schema']=='schedule_c' for x in json.load(open(sys.argv[1]))))" $J/scratch-4i-c/step2-head.json` prints 95.

  | Pin | Now | After this task | Source |
  |---|---|---|---|
  | `test_oracle_tier2.py` `ASSERTED_CASES` (`:37`) | 2288 | 2333 | R-6's arithmetic: one case a field, the radio once |
  | `test_oracle_tier2.py` `CASES_OUTSIDE_PART_2` (`:43`) | 2019 | 2064 | the same delta |
  | `test_schedule_c_schema.py` bound pairs and slot fields | 90, 90 | 130, 130 | 13 × 10 (Part 1) |
  | `test_schedule_c_rows.py` copies boundary | 28 → two copies | 25 → two, 24 → one | 13 + 11 + 1 (Part 1) |
  | `test_schedule_c_rows.py` first copy | 16th claim | 14th claim | 13 slots (Part 1) |
  | `test_group_fixes.py` Schedule C page numbers (`:52-61`) | one case | deleted | P9 |
  | `test_check.py` `EXPECTED` | `{"form-106c-final.pdf"}` | unchanged | R-7 (Task 2) |
  | `test_continuation_copies.py` `COPY_HEADERS[("schedule_c", 2)]` | 04/25's set | `{"Debtor 1_2"}`, measured below | D§6.6 |
  | `step2_verification.json` Schedule C rows | 95 | 140 | R-6 (Part 1) |
  | `test_registry.py:53`, `:117`; `test_form_103a_generator.py:48` | `schedule_c` listed; 103A's rows after Schedule C's | unchanged | `merged()` |
  | PDFs in `data/forms/pdfs/` | 70 | 69 | one replaced |

  Then measure Schedule C's header set on Part 1's tree with Task 1 Step 1's command. The ledger records the `schedule_c 2` line. Expected: `['Debtor 1_2']`. A different set is explained in the ledger before the literal is written.
- [ ] **Step 2: Edit the Part 2 files.**
  - **`test_oracle_tier1.py`**, `test_every_exemptions_binding_reads_the_row_it_names` (`:538`), with a declared fixture set per binding (D§2.6, R2-7): a second fixture beside `exemptions_session` (one claim, a typed 32-word law, 100% of fair market value, line 1 `federal`, line 3 `no`); `_FIXTURE_1_ONLY = {"exemptions.claims[].amount_kind_dollars", "exemptions.claims[].amount", "exemptions.line_1_state_and_federal", "exemptions.line_3_yes", "exemptions.line_3_1"}`, non-blank under fixture 1 and blank under 2; `_FIXTURE_2_ONLY = {"exemptions.claims[].amount_kind_fair_market_value", "exemptions.claims[].law_2", "exemptions.claims[].law_3", "exemptions.claims[].law_4", "exemptions.line_1_federal", "exemptions.line_3_no"}`, the reverse; every other `_exemptions_bindings()` binding non-blank under both; and a pin that both sets are disjoint subsets of `_exemptions_bindings()`. Fixture 1 (`answer_exemptions(session, line_3="yes", line_3_1="no", no_claims=False)`, line 1 `state_and_federal` by default) stays as it is. The checkbox-choices test (`:992`) and the generic draw tests (`:252`, `:267`, `:284`, `:304`, `:329`) re-run on the new schema's cases.
  - **`test_oracle_tier2.py`:**
    - `ASSERTED_CASES = 2333` and `CASES_OUTSIDE_PART_2 = 2064`;
    - the `:37` comment gains, at its end: "- 95 + 140 (4i-c Task 3): Schedule C's 95 04/25 cases go with its template; the 12/26 template's 140 bindings (13 slots x 10 cells, both names, the court's two boxes, lines 1, 3 and 3-1 and line 2.1's total; the radio one case), each asserted through a row build_schedule_c.py writes, 2288 - 95 + 140 = 2333.";
    - the new guard `test_every_schedule_c_binding_is_asserted_through_its_own_row`: `load_schema("schedule_c").fields` has 140 fields; none has `_expected_target("schedule_c", f) == ""`; and each `(f.pdf_field, _binding_key(f))` is the `(pdf_field, producer)` of a `schedule_c` row in `step2_verification.json`.

    The run confirms the arithmetic. A run that differs is explained in the ledger before a constant is written.
  - **`test_oracle_tier3.py`:**
    - Before editing, write each persona's claims into the ledger from `seed_demo_data.py`'s `_exempt` rows: the count, the row each prints in (`ordered_claims`' order), and which are 100% claims. The controller checks the table against the six sums below before the dicts are written.
    - Rebuild the six persona dicts' Schedule C entries (`:479`, `:675`, `:918`, `:1341`, `:1582`, `:1755`) by geometry, from that table, Reference's rows and the new index, never by editing old names.
    - Line 2.1, worked out by hand from the seed (tier 3's docstring, "never from the app's derivations"): Maria `"7600.00"`, James `"6740.00"`, Priya `"4000.00"`, DeShawn `"27600.00"`, Sarah `"0.00"`, Andrés `"2917.00"`. The court boxes are `"Northern"` and `"Illinois"`. A run that disagrees is a bug to find, never a number to copy.
    - Add `test_some_persona_ticks_a_100_percent_box_and_prints_a_schedule_c_row_on_page_2`: across the six dicts, at least one `amount_kind_fair_market_value` box is ticked and at least one key is a page 2 row box (Maria's seven claims do both).
  - **`test_printed_page.py`:**
    - `:221`'s tuple gains `"schedule_c"`;
    - `:707` becomes `if form_type not in ("form_101", "schedule_c"):`;
    - `_R38_HAIRLINES`' twelve Schedule C rows (`:538-549`) are re-derived from a run. Delete them, run the file, and write exactly what its boundary assertion reports for Schedule C (expected: none, since `_overshoot` returns `{}` for an auto-size box). Never delete them without that run.
  - **`test_box_background.py`:**
    - its docstring (`:3-7`) drops Schedule C's boxes;
    - `"schedule_c"` leaves `FORMS_WITH_WORDS_UNDER_THE_DISTRICT` (`:36`);
    - delete `test_a_schedule_c_box_prints_clean_over_the_forms_ruled_lines` (`:88-91`). 12/26 has no `/BG` (Task 2's `test_no_box_has_a_background_of_its_own`) and no box named `2.1`. No automated pin of the text's legibility over the rules replaces it; Step 12a's look is the check, and cost 11 says so.
  - **`test_group_fixes.py`:**
    - delete Schedule C's page-number case (`:52-61`);
    - `test_a_forms_groups_on_copies_share_one_fix` keeps Schedule C;
    - the docstring keeps "Schedule C's c_part_2: the page /exemptions", and adds that Schedule C (12/26) has no page-number box and that line 2.1's refusal takes its fix from its rule's `RULE_FIXES` entry.
  - **`test_pdf_filler.py`:** `:133` becomes `("schedule_c", "description", _NAME),  # page 1`.
  - **`test_continuation_copies.py`:** `COPY_HEADERS[("schedule_c", 2)] = frozenset({"Debtor 1_2"})`.
- [ ] **Step 3: Run the Part 2 files green:** `pt.sh` with the eight Part 2 files. `pt.sh` passes no `-m`, so `test_printed_page.py`'s slow cases run; the ledger records the Schedule C cases of its padding test (`_past_padding`, `:667`), the first boxes below 6 pt it judges.
- [ ] **Step 4: Mutation (tier 1, fixture 2 dropped).** Run the exemptions test with the second fixture removed. The six `_FIXTURE_2_ONLY` cases fail. Revert.
- [ ] **Step 5: Mutation (tier 1, a blank under one fixture).** `_read_rows` writes `description=""` for a `fair_market_value` claim. `description` fails under fixture 2 alone. Revert.
- [ ] **Step 6: Mutation (the solid-square ticks).** `pdf_readback._black_fills` returns `[]`. Tier 1's Schedule C checkbox cases fail, which shows the ticks are read through the filled-path branch (cost 12). Revert.
- [ ] **Step 7: Mutation (tier 2's guard).** Copy `step2_verification.json` to `$J/scratch-4i-c/`, then remove one `schedule_c` row from the tree's file. `test_every_schedule_c_binding_is_asserted_through_its_own_row` fails, and so does the count. Copy the file back, and check that `cmp` against the copy prints nothing.
- [ ] **Step 8: Mutation (tier 3's guard).** Remove Maria's 100% tick from her dict. The guard fails. Revert.
- [ ] **Step 9: Named runs.**
  - Every Part 2 file, every Part 1 file, every file pre-run A listed, and the fast suites. All green.
  - `/usr/bin/grep -n "^ASSERTED_CASES = \|^CASES_OUTSIDE_PART_2 = " backend/apps/forms/tests/test_oracle_tier2.py` prints 2333 and 2064.
  - `/bin/ls -1 data/forms/pdfs/*.pdf | wc -l` prints 69.
  - `/usr/bin/grep -rln "b_106c" backend data/forms/field_index data/forms/schemas --include='*.py' --include='*.json'` prints only `data/forms/field_index/audit/ocr_cross.json` (frozen audit). `formText.ts:779`'s comment is Task 4's.
  - Run ruff on every touched Python file, and record each Part 2 test file's collected count.
  - Hand back. No commit.
- [ ] **Step 10 (controller): One review of the combined diff.** Dispatch one reviewer on `/opt/local/bin/git diff HEAD` (Part 1's and Part 2's changes together) before the commit.
- [ ] **Step 11: Fix and commit** (Part 2's implementer, re-dispatched with the review's findings, or with none; D R-26).
  - Each finding is fixed on the tree with its red shown, then the files it touched re-run.
  - Before staging, `/opt/local/bin/git status --short` lists exactly, and nothing else tracked: Part 1's modified files and the two deletions; `data/forms/schemas/schedule_c.json` and `data/forms/field_index/audit/step2_verification.json`; Part 2's eight files.
  - Stage each by name with `/opt/local/bin/git add` (the deletions are staged by `git rm`).
  - `/opt/local/bin/git commit -m "Forms 4i-c Task 3 (T2b): Schedule C moves to the court's 12/26 edition, with line 2.1's Column C total"`. DIG-519 is named in the PR, never in a commit subject.
- [ ] **Step 12 (controller): Pre-run B** (R-27). Archive Task 3's commit into `$J/prerun-4i-c-b/`, and run the whole backend unfiltered. Every red is a test that reads what Schedule C now prints and that this task missed. It is fixed on top of Task 3, with the fix's red shown, before anything else runs.
- [ ] **Step 12a (controller): A filled page, looked at.** In a scratch pytest under `$J/scratch-4i-c/`, bake RF2's fixture (13 dollar claims, each law 32 × "word") with `fill()`, render pages 1 and 2 with PyMuPDF to `$J/scratch-4i-c/crops/`, view both with the Read tool, and list them in the ledger with what they show: text on the printed fill-in rules (cost 11), solid-square ticks (cost 12), four law lines a row. Delete the script.
- [ ] **Step 13 (controller): E2E.** `zsh $J/e2e-one.sh all 4i-c-t3`, from the worktree, with nothing else running. The journeys run Generate All on every persona, so Schedule C goes through `check()` on real data (P19). DIG-523 is the known red. Task 4 isn't dispatched until this run has ended.

---

### Task 4: Schedule C's words and edition are pinned to the 12/26 page (T3)

Rulings carried: P14; R-20, R-21.

**Files:**
- Modify `frontend/src/constants/formText.ts`:
  - `:779`, the comment. "Schedule C (b_106c.pdf) page 1" becomes "Schedule C (form-106c-final.pdf, the 12/26 revision) page 1";
  - `FORM_REVISIONS` (`:1611-1621`) gains `schedule_c: '12/26',` after `form_103b`.
- Modify `backend/apps/intake/tests/test_petition_frontend_copy.py`, `test_the_revision_the_wizard_names_is_the_one_the_template_prints` (`:195-245`).
- Modify `backend/apps/intake/tests/test_exemption_copy.py`: one new test, with `import fitz` and `from apps.intake.tests.test_petition_frontend_copy import PDFS, _form_text_strings` (as `test_fee_form_words.py` imports them). The file's own `_copy_source`/`_copy_sentence` read `copy.ts`, and every `EXEMPTIONS_*` form constant is in `formText.ts`.

**Interfaces:**
- Consumes: Task 3's `schedule_c.json` (line 2.1's label) and `form-106c-final.pdf`.
- Produces:
  - `FORM_REVISIONS.schedule_c = '12/26'`, which 4i-iii's guide reads;
  - `mark_c`.

- [ ] **Step 0: Check for drift.** `/usr/bin/grep -n "export const FORM_REVISIONS\|Schedule C (b_106c.pdf)" frontend/src/constants/formText.ts` prints two lines. `/usr/bin/grep -n "mark_103b" backend/apps/intake/tests/test_petition_frontend_copy.py` prints three.
- [ ] **Step 1: Write the failing tests.**
  - In the revision test, after `mark_103b`:
    - `with fitz.open(PDFS / "form-106c-final.pdf") as doc_c: page_c = " ".join(doc_c[0].get_text().split())`;
    - `mark_c = re.search(r"Schedule C: The Property You Claim as Exempt\s+(\d{2}/\d{2})", page_c)`;
    - `assert mark_c, "Schedule C's page 1 has no title line with an edition mark"`;
    - the record's equality gains `"schedule_c": mark_c.group(1),`.
  - In `test_exemption_copy.py`, `test_schedule_cs_form_words_are_the_12_26_pages_own`: page 1's PyMuPDF text of `PDFS / "form-106c-final.pdf"`, whitespace collapsed, holds each of these, whitespace collapsed: `_form_text_strings(name)` for `EXEMPTIONS_LINE_1_QUESTION`, `EXEMPTIONS_LINE_1_WORDS` (the reader returns both values of the record and skips its bare keys), `EXEMPTIONS_FAIR_MARKET_WORDS`, `EXEMPTIONS_LINE_3_QUESTION`, `EXEMPTIONS_LINE_3_NOTE` and `EXEMPTIONS_LINE_3_1_QUESTION`, and the `label` of `schedule_c.json`'s `undefined_7` field.

    A string that isn't on the page stops the task for the controller. No word is changed to fit, since that would be new words.
- [ ] **Step 2: Run them red.** `pt.sh apps/intake/tests/test_petition_frontend_copy.py apps/intake/tests/test_exemption_copy.py --ds=config.settings.test -q`. The record equality fails: there is no `schedule_c` key. The words pin is green on arrival.
- [ ] **Step 3: Mutation (the words pin).** Change the "4/01/28" inside `EXEMPTIONS_LINE_3_NOTE` (`formText.ts:795` at abfca9f; the string also appears at `:1037` and `:1565`, which stay) to "4/01/29". The words pin fails, naming that string. Revert.
- [ ] **Step 4: Implement.** The two `formText.ts` edits.
- [ ] **Step 5: Run them green.** Step 2's command passes.
- [ ] **Step 6: Named runs.**
  - `pt.sh apps/forms/tests/test_form_107_words.py apps/forms/tests/test_form_108_frontend_copy.py --ds=config.settings.test -q`: green and unedited, since each reads its own key.
  - The whole vitest suite, `zsh $J/fe.sh npx vitest run --maxWorkers=2` (R2-28). DIG-595 may flake; re-run that file alone before calling it red.
  - `tsc`, then `eslint` and `prettier --check` on `src/constants/formText.ts`.
  - `/usr/bin/grep -rln "b_106c" frontend/src frontend/e2e --include='*.ts' --include='*.tsx'` prints nothing.
  - Run ruff (import order included) on the two test files, and record their collected counts.
- [ ] **Step 7: Commit.**
  - `/opt/local/bin/git add frontend/src/constants/formText.ts backend/apps/intake/tests/test_petition_frontend_copy.py backend/apps/intake/tests/test_exemption_copy.py`.
  - Then `/opt/local/bin/git commit -m "Forms 4i-c Task 4 (T3): Schedule C's words and edition are pinned to the 12/26 page"`.

---

### Task 5: A Schedule C filed on the 04/25 edition is refused before it is drawn (T4)

Rulings carried: R6, R8, R10; P5, P18; Ruling 4i0-2; R-14; PL-8, PL-9, PL-10, PL-15, PL-17.

**Files:**
- `backend/apps/forms/views.py`: the comment and constant (`:52-59`), `download()`'s docstring (`:730-731`), and the branch with its comment (`:738-752`).
- `backend/apps/forms/tests/test_download_action.py`: constants and a helper beside `_HASH_OF_11_26` and `_filed_form_101` (`:75-105`), the ten tests, and the `:277` comment ("Only Form 101 has a retired revision" becomes "Form 101 and Schedule C have retired revisions; Schedule H has none").

**Interfaces:**
- Consumes: Task 3's live `schedule_c.json` hash.
- Produces, in `views.py`, D§7.1 verbatim:
  - the comment: "A form filed on an earlier edition (Form 101 on 06/24 or 11/26, Schedule C on 04/25) was drawn on that edition's page art, so download refuses it before drawing (owner R8, 4i-0; owner R6, 4i-c; 4b-R7). Form 101's wording approved 2026-11-21 (4b-i T6-sentence), Schedule C's 2026-12-04 (R6).";
  - `FILED_ON_EARLIER_REVISION`, unchanged;
  - `SCHEDULE_C_FILED_ON_EARLIER_REVISION = ("This form was filed on an older version of Schedule C. " "DigniFi can no longer print it. Keep the copy you gave the court.")`;
  - `_RETIRED_REVISION_SENTENCES = {"form_101": FILED_ON_EARLIER_REVISION, "schedule_c": SCHEDULE_C_FILED_ON_EARLIER_REVISION}`;
  - the branch: `sentence = _RETIRED_REVISION_SENTENCES.get(form_type)`. Then `if filed and sentence is not None and generated_form.template_version != load_schema(form_type).template_version:`, which runs `logger.warning("filed %s on an earlier template revision", form_type)` and returns `Response({"form_type": form_type, "error": sentence}, status=422)`.
- Produces, in the tests (PL-9):
  - `_SCHEDULE_C_HASH_OF_04_25 = "913519a5c94e449d98e57dc5b5fef00be0c096725b51d404d75694710d4e2a88"`. Its comment: "read with /opt/local/bin/git show abfca9f:data/forms/schemas/schedule_c.json".
  - `_SCHEDULE_C_FILED_ON_04_25 = json.dumps({"version": 2, "parts": [{"kind": "form", "values": {"2.1": "735 ILCS 5/12-1001(b)", "check 2.1": "/On"}}]})`.
  - `_SCHEDULE_C_KEYS_THAT_STILL_RESOLVE = json.dumps({"version": 2, "parts": [{"kind": "form", "values": {"description_2": "Demo laptop", "undefined_7": "100.00"}}]})`.
  - Both are JSON strings, as `_FILED_ON_11_26` is, since `field_values` is an encrypted text column the download `json.loads`; "byte-equal" below compares these strings.
  - `_filed_schedule_c(factory, status, values, version)`, on `_filed_form_101`'s pattern: the factory's row becomes `form_type="schedule_c"` with the given status, values and `template_version`.

- [ ] **Step 0: Check for drift.** `/usr/bin/grep -n "^FILED_ON_EARLIER_REVISION\|filed form_101 on an earlier template revision" backend/apps/forms/views.py` prints two lines; `/usr/bin/grep -n "_EARLIER_REVISION_LOG\|def _filed_form_101\|Only Form 101 has a retired revision" backend/apps/forms/tests/test_download_action.py` the three anchors; `/opt/local/bin/git show abfca9f:data/forms/schemas/schedule_c.json`'s `"template_version"` is `913519a5…2a88`; and `/usr/bin/grep -n "def mark_filed\|if form_type in filed:\|def _generate_and_persist" backend/apps/forms/views.py` finds the three seams Steps 8 and 8a mutate.
- [ ] **Step 1: Write the ten tests** (D RF4, with PL-8 to PL-10, PL-15 and PL-17). Every refusal case except the first, and the Generate All and Regenerate case, patch `PDFFormFiller.fill` to fail if called. The 200 cases draw for real.
  1. `test_a_04_25_schedule_c_whose_keys_still_name_12_26_boxes_is_refused_not_misprinted`, written first (PL-15): filed, `_SCHEDULE_C_HASH_OF_04_25`, `_SCHEDULE_C_KEYS_THAT_STILL_RESOLVE`; `fill` wrapped, not replaced (`patch.object(PDFFormFiller, "fill", autospec=True, side_effect=PDFFormFiller.fill)`, the original taken before the patch). Expects 422 `{"form_type": "schedule_c", "error": …}`, `"step"` and `"page"` absent, and `call_count == 0`.
  2. `test_a_schedule_c_filed_on_the_04_25_edition_is_refused_before_it_is_drawn`: filed, the 04/25 hash, `_SCHEDULE_C_FILED_ON_04_25`. The 422 above; its `error` equals the literal "This form was filed on an older version of Schedule C. DigniFi can no longer print it. Keep the copy you gave the court." and `SCHEDULE_C_FILED_ON_EARLIER_REVISION` (PL-9); `"filed schedule_c on an earlier template revision"` is in `caplog.text`; `field_values` and `status` unchanged.
  3. `test_a_filed_schedule_c_with_no_stored_template_version_is_refused`: `template_version=""`, the same 422.
  4. `test_a_schedule_c_prepared_on_04_25_and_marked_filed_after_the_switch_is_refused` (R10, PL-8): unfiled, the 04/25 hash, `_SCHEDULE_C_FILED_ON_04_25`; `POST` `generated-forms-mark-filed` is 200; `field_values` and `template_version` are byte-equal to before; the download then gives the 422.
  5. `test_a_filed_schedule_c_with_nothing_stored_is_drawn_from_the_intake_on_the_live_edition` (4i0-2): filed, `field_values` empty, the 04/25 hash; 200, and the row ends with `load_schema("schedule_c").template_version` and stored parts.
  6. `test_a_schedule_c_filed_on_the_live_edition_downloads_what_was_filed`: filed, the live hash, `json.dumps({"version": 2, "parts": [{"kind": "form", "values": {"description": "Demo laptop"}}]})`; 200, and `read_drawn` reads "Demo laptop" in `description`.
  7. `test_a_filed_form_outside_the_retired_revisions_is_drawn_whatever_its_stored_hash`: a filed `schedule_h` row, `"0" * 64`, stored values that resolve on its live template; 200, drawn, and no `"filed schedule_h on an earlier template revision"` in `caplog.text`.
  8. `test_form_101_and_schedule_c_each_refuse_in_their_own_sentence`: a filed Form 101 with `_HASH_OF_11_26` gets `FILED_ON_EARLIER_REVISION`, a filed 04/25 Schedule C `SCHEDULE_C_FILED_ON_EARLIER_REVISION`, and the two differ.
  9. `test_a_schedule_c_filed_on_04_25_stays_as_filed_through_generate_all_and_regenerate` (PL-10), on the factory's completed session with case 2's row: `POST /api/forms/generate_all/` with `{"session_id": …}` is 200 with the row's id in `generated` at Schedule C's packet position; `status`, `field_values` and `template_version` byte-equal to before; no "earlier template revision" warning and no `ERROR` record in `caplog`; `POST` `generated-forms-regenerate` is 422 `{"form_type": "schedule_c", "error": "This form is marked as filed, so it keeps the answers it was filed with."}`, the row unchanged again. A whole-call 422 stops the task for the controller.
  10. `test_a_schedule_c_prepared_on_04_25_and_still_unfiled_is_prepared_again_on_the_live_edition` (PL-17), over `download` and `generate_all`, on the completed session with an unfiled row (status `generated`), the 04/25 hash and `_SCHEDULE_C_FILED_ON_04_25`: the download is 200 and the row ends with the live hash, status `downloaded` and stored parts with no `2.1` key; Generate All is 200 with the row's id in `generated`, the live hash and no `2.1` key.

  Every refusal case but 1 and 9 patches `PDFFormFiller.fill` to fail if called; the 200 cases draw for real.
- [ ] **Step 2: Run them red.** `pt.sh apps/forms/tests/test_download_action.py --ds=config.settings.test -q`, case 1 shown first. Expected, by case number:
  - 1 is **200**, the misprint; read `undefined_7` off that response once with `read_drawn` and record "100.00";
  - 2, 3 and 4 give a non-422 at the download (4's `mark_filed` and byte-equality pass): a logged 500 from `check()`'s unknown key `2.1` or from the patched `fill`, whichever comes first, recorded per case;
  - 8 fails (Schedule C gets no 422);
  - 5, 6, 7, 9 and both rows of 10 pass, proven by Steps 5-8b.

  Any other result stops the task.
- [ ] **Step 3: Implement** `views.py`, as in Interfaces. The docstring's last sentence names Schedule C on 04/25 beside Form 101. Fix the `:277` comment.
- [ ] **Step 4: Run them green.** Step 2's command passes, and Form 101's R8 tests (`:152-247`) stay green unedited.
- [ ] **Step 5: Mutation (nothing stored, still unfiled).** Drop `filed and` from the branch. Case 5 and case 10's `download` row fail with 422. Revert.
- [ ] **Step 6: Mutation (the live hash).** `if filed and sentence is not None:`. Case 6 fails with 422. Revert.
- [ ] **Step 7: Mutation (the map).** `sentence = _RETIRED_REVISION_SENTENCES.get(form_type, FILED_ON_EARLIER_REVISION)`. Case 7 fails. Revert.
- [ ] **Step 8: Mutation (Generate All).** Make all three filed-row guards skip `schedule_c`: in `generate_all`, the `if form_type in filed:` branch that appends the filed row and `continue`s; in `_generate_and_persist`, the early `….filter(…, status="filed").exists()` raise of `FormIsFiled` and the conditional update's `.exclude(status="filed")`. Case 9 fails on its byte-equality (`status`, `field_values` and `template_version` all change). Revert. (Skipping the first guard alone would end in a `FormIsFiled` entry in `errors`, a different red.)
- [ ] **Step 8a: Mutation (R10's document and hash, PL-8).** In `mark_filed`'s non-means `else:` branch, also set `generated_form.template_version = load_schema(generated_form.form_type).template_version` and add `"template_version"` to `update_fields`. Case 4 fails on its byte-equality. Revert.
- [ ] **Step 8b: Mutation (an unfiled 04/25 row, Generate All).** In `_generate_and_persist`, name `get_or_create`'s flag `created` and return an existing row untouched (`if not created: return generated_form`, before `_store`). Case 10's `generate_all` row fails: the row keeps the 04/25 hash and its `2.1` key. Revert.
- [ ] **Step 9: Named runs.** `pt.sh apps/forms/tests/test_download_action.py apps/forms/tests/test_form_views.py apps/forms/tests/test_rule_fixes.py --ds=config.settings.test -q`, then ruff on the two files, and `test_download_action.py`'s collected count in the ledger.
- [ ] **Step 10: Commit.**
  - `/opt/local/bin/git add backend/apps/forms/views.py backend/apps/forms/tests/test_download_action.py`.
  - Then `/opt/local/bin/git commit -m "Forms 4i-c Task 5 (T4): A Schedule C filed on the 04/25 edition is refused before it is drawn (R6)"`.
- [ ] **Step 11 (controller): The head gate, against a computed count.**
  - Before the gate, collect the whole backend on Task 5's commit per file, as pre-flight item 6 did, into `$J/collect-head-files.txt`, and compare it with `$J/collect-abfca9f-files.txt` (`join`/`diff` on the two files, output to the ledger). Every file whose count moved is a touched file whose delta matches its task's ledger entry, or a file parametrized over schemas, indexes or templates (such as tier 1), explained in the ledger; any other file stops the work.
  - The expected backend count is 14694 plus the sum of the collected deltas, with 74 skipped (a change in skips is explained). Write it in the ledger before the gate.
  - Then `zsh $J/gate_task.sh <Task 5's full sha> 4i-c-head`, without `nofe`. Its passed count equals the expected one; tier 2 asserts 2333; Postgres stays 74; vitest stays 5832. Each figure goes to the ledger through `printf`.
  - No migration (R-16): `/bin/ls -1 backend/apps/intake/migrations/0*.py | tail -1` and the same for `forms` print pre-flight item 5's two names, and `/opt/local/bin/git diff --stat abfca9f..HEAD -- '*/migrations/*'` prints nothing. The gate's `makemigrations --check` can't see a hand-written migration.
- [ ] **Step 12 (controller): E2E on the head.** `zsh $J/e2e-one.sh all 4i-c-head`, after the gate has finished. Expected: 8 passed and 1 failed (DIG-523).

---

### Task 6: Docs for Schedule C's 12/26 edition, and Plane (T5)

This task touches docs only. Its hunks are the ones 4i-iii rebases onto (D§18).

Rulings carried: R9, R10 (in words); R-18, R-19, R-22, R-25; PL-12, PL-18.

**Files:**
- Modify `CLAUDE.md`, as in "CLAUDE.md sections" below.
- Modify `data/forms/field_index/README.md`, as in "README" below.
- Modify `docs/superpowers/specs/2026-11-18-forms-step4-design.md`: append the block in "Spec amendment, 4i-c" below, after 4i-ii's block, and inside the file's one `<!-- prettier-ignore-end -->`, with a blank line before that marker.

**Interfaces:** none. This task changes no code.

- [ ] **Step 0: Check for drift.**
  - `/usr/bin/grep -n "^## Spec amendment, 4i-ii" docs/superpowers/specs/2026-11-18-forms-step4-design.md` prints `:1358`.
  - `tail -1` of the spec file is `<!-- prettier-ignore-end -->`.
  - Re-grep each CLAUDE.md anchor listed below, by its quoted words, since a line number may have moved.
  - The prod check, re-run and recorded: `/opt/local/bin/git rev-parse origin/prod`, `/opt/local/bin/git rev-parse origin/main`, `/opt/local/bin/git ls-tree origin/prod data/forms/pdfs/`, and `/opt/local/bin/git grep -c "class ExemptionClaim" origin/prod -- backend/apps/intake/models.py`. A change from pre-flight item 7 goes to the controller before the PR body.
- [ ] **Step 1: Write the three docs edits** from the sections below. Use the words given; where an item quotes the sentence to replace, replace exactly that, and leave every other sentence of the section as it is (R-18: rebase onto 4i-ii's words).
- [ ] **Step 2: Check them.**
  - `/opt/local/bin/git diff --stat` lists the three files only.
  - `/usr/bin/grep -c "b_106c_0425" CLAUDE.md` prints `0`, and the same on `data/forms/field_index/README.md` prints `1` or more (only its 12/26 section's record of the deleted file; the ledger quotes each hit).
  - `/usr/bin/grep -n "page 100\|C \`page 2\`\|15 slots" CLAUDE.md` finds no Schedule C mention.
  - The new facts: `for p in form-106c-final build_form_106c_index.py "13 slots" schedule_c_column_c_total SCHEDULE_C_FILED_ON_EARLIER_REVISION line_1_state_and_federal line_3_yes "owner R9" "owner R10" "a stored answer no box names refuses" "the 20 district boxes"; do /usr/bin/grep -cF "$p" CLAUDE.md; done` prints eleven counts, each `1` or more; `/usr/bin/grep -cF` of `form-106c-final.index.json` and of `## Schedule C (12/26)` on the README each print `1` or more.
  - The one test that reads these docs passes: `pt.sh apps/intake/tests/test_claude_md_asset_order.py --ds=config.settings.test -q`. `/usr/bin/grep -rln "CLAUDE.md\|forms-step4-design\|field_index/README" --include='*.py' --include='*.ts' --include='*.tsx' backend/apps frontend/src frontend/e2e` lists it, `field_index.py` (a docstring) and two tests that name `CLAUDE.md` only in a comment (`test_form_views.py`, `test_schedule_i_schema.py`). Any other file is opened by the controller before the commit.
  - The pre-commit prettier may reformat `CLAUDE.md` or the README. If it does, re-add them and commit again. It must leave the spec's block byte for byte, since the block sits inside the spec's `prettier-ignore` pair. After the commit, `/opt/local/bin/git show HEAD:docs/superpowers/specs/2026-11-18-forms-step4-design.md | cmp - docs/superpowers/specs/2026-11-18-forms-step4-design.md` prints nothing.
- [ ] **Step 3: Commit.**
  - `/opt/local/bin/git add CLAUDE.md data/forms/field_index/README.md docs/superpowers/specs/2026-11-18-forms-step4-design.md`.
  - Then `/opt/local/bin/git commit -m "Forms 4i-c Task 6 (T5): Docs for Schedule C's 12/26 edition"`.
- [ ] **Step 4 (controller): Push.** No gate: D§12 gives Task 6 none, since Task 5's head gate stands and Step 2 ran the one test that reads a doc. Push (`/opt/local/bin/git push -u origin feat/forms-step4i-c`) and open the PR: `gh pr create --base develop --title "Forms 4i-c: Schedule C moves to the court's 12/26 edition, with its Column C total"`. The body is "Owner-visible costs and the PR body" below, with no trailer (Rule 14).
- [ ] **Step 5 (controller): Plane**, as in "Plane follow-ups" below. DIG-519 is set to Done only after the owner merges.

## Self-review

Done against D§13, the rules and the authorities, 2026-12-07, and after rounds 1 and 2 (`.superpowers/plan-1226/plan-4i-c-dispositions.md`):

- **Coverage.** One `### Task N` per D task (PL-1), T2b's two dispatches as Task 3's two parts. Every D§2.6 file is in a task's Files; each Review Focus item names its tests; every green-on-arrival guard has a named mutation; every touched test file's collected count is recorded and reconciled (Task 5 Step 11).
- **R9 and R10** are pinned by PL-7 and PL-8 (with Step 8a's mutation), PL-16 makes R9 hold on every row, and PL-17 pins the unfiled path R10 depends on. The three ruled items are reversible costs.
- **Values verbatim:** Reference, Task 2's 145-widget table, and every pin's old and new value (Task 3 Part 2 Step 1).
- **Corrections to D made here:** PL-1, PL-2 (D's pass-through helper, renamed `_answer_tick` beside the existing `_tick`), PL-4, PL-15, PL-16, PL-17, PL-18, PL-19.
- **Placeholders:** none; every name a later task reads is in "Built here".

## Spec amendment, 4i-c

Task 6 appends this block as written:

> ## Spec amendment, 4i-c (owner decisions R3-R6, 2026-12-04, and R9-R10, 2026-12-07; as built)
>
> 1. **The template.** Schedule C moves from 04/25 to the court's 12/26 edition: `form-106c-final.pdf`, 278,814 bytes, sha256 `e15e4a5f…3f42`, from uscourts.gov. Its index is hand-adjudicated by `build_form_106c_index.py`. The 04/25 template and index are deleted (P5). Authority: I2, R1, P4, P5.
> 2. **What changed.** The form has 13 claim rows with four law lines each; single boxes for the amount kind and for lines 1 and 3; a radio for line 3-1; two court text boxes; line 2.1's Column C total; no page numbers; and auto-size boxes 8.64 and 8.52 pt tall.
> 3. **R3.** A single-line, non-comb, auto-size box too short for 6 pt prints at its own size (5.7 or 5.6 pt), never smaller. Only Schedule C has one, which a pin proves by asking `fit()` on every indexed template. `MIN_SIZE` and every cap are unchanged. A later re-template whose boxes the pin flags needs a new owner ruling before the pin's `EXPECTED` takes it: R3 covers Schedule C only. Authority: R3, P2.
> 4. **R4 and R9.** A law flows across the four lines by whole words, and four lines hold 32 × "word". The PUT refuses the rest in today's words, and the 300-character limit stays. A stored law too long for four lines is refused at Generate (`ValueTooLong`, `page="/exemptions"`) on every row, since such a law is placed whole on its first line, which no row prints at 5.6 pt; the exemptions page's next save shows today's sentence, and Review and the dashboard list nothing (R9). A typed law's runs of spaces, tabs or line breaks are measured and printed as one space, as Form 101's venue reason is (R-28). Authority: R4, R9, P12.
> 5. **R5.** Line 2.1 prints the sum of the dollar claims Schedule C prints, 0.00 with none, with no counsel mark. The page shows no total. Authority: R5, P11.
> 6. **R6 and R10.** A filed Schedule C whose stored `template_version` is not the live hash, an empty one included, refuses with `SCHEDULE_C_FILED_ON_EARLIER_REVISION`, before drawing, with no `step` or `page`. A filed row with nothing stored draws from the intake (4i0-2). Mark as Filed on a row prepared on 04/25 files its 04/25 document and hash, and its download then refuses (R10, as Form 101's has since 4i-0). There is no counting migration (4i0-4 followed, R-16). Authority: R6, R8, R10, P18.
> 7. **Copies.** Rows from 14 print on copies of page 2, 11 a copy, with no page numbers (P9) and with the filer's name through the shared-producer header (R-11).
> 8. **Corrections:**
>    - S:44 and S:151 (the non-goals "outside step 4"): 106C's amendment is 4i-c's;
>    - S:484 ("stays on its 04/25 template in step 4"): Form 106C moves to 12/26 in 4i-c;
>    - S:740 ("Form 106C stays on `b_106c_0425` … the guide's revision line will show 'Form 106C (04/25)' until that ticket lands"): 4i-c moved it, and the guide names "Form 106C (12/26)";
>    - S:1018 (Appendix A's DIG-519 row, "outside step 4"): read "4i-c".
>
>    Authority: R1 ("a Schedule C (106C) 12/26 PR before 4i-iii … closes DIG-519"), I2 ("With 106C too").
> 9. **Counts:**
>    - 21 form types;
>    - 69 PDFs (one replaced);
>    - Schedule C has 145 widgets, and 140 bindings and addendum rows (13 slots × 10 cells and 10 scalars);
>    - `ASSERTED_CASES` 2333 (2288 − 95 + 140);
>    - no migration.

## CLAUDE.md sections Task 6 rewrites

D§14's items with R9, R10, PL-2 and PL-16 merged in, each anchor re-grepped by its quoted words (line numbers at abfca9f), rebased onto 4i-ii's words and never restoring older ones (R-18). Quoted old words are replaced exactly; every other sentence stays.

- **"The packet decides which forms a filer gets" (`:33`).** "a value too long for its box even at 6 pt (`ValueTooLong`)" gains "(at its own 5.7 or 5.6 pt on Schedule C, whose boxes are too short for 6 pt, R3)".
- **"GenerateAll vs single" (`:39`).**
  - "a filed Form 101 whose stored `template_version` (the template PDF's SHA-256) …" becomes "a filed Form 101 or Schedule C whose stored `template_version` …", and "(owner R8, 4i-0)" becomes "(owner R8, 4i-0; owner R6, 4i-c)". Its sentence clause becomes "a 422 with its own sentence (`FILED_ON_EARLIER_REVISION` for Form 101; `SCHEDULE_C_FILED_ON_EARLIER_REVISION` for Schedule C, 'This form was filed on an older version of Schedule C. DigniFi can no longer print it. Keep the copy you gave the court.')".
  - "(one filed on 06/24 or 11/26)" becomes "(a Form 101 filed on 06/24 or 11/26, a Schedule C filed on 04/25)".
  - After that sentence, add: "Mark as Filed on a Schedule C prepared on 04/25 files its 04/25 document and hash, and its download then refuses (owner R10, 4i-c); a Download or Generate before that prepares it again on 12/26."
- **"Schemas are checked at startup" (`:40`).**
  - Drop ", on Schedule C, page 100 (its page-number boxes carry `/MaxLen` 2)".
  - "`exemptions.claims[].<attr>` resolves Schedule C's printed claims through `EXEMPTION_CELLS`" names its ten cells (`description`, `line`, `value`, `amount_kind_dollars`, `amount_kind_fair_market_value`, `amount`, `law_1` to `law_4`), and the scalars gain the four computed keys `line_1_state_and_federal`, `line_1_federal`, `line_3_no` and `line_3_yes`.
- **"Known form defects are strict xfails" (`:41`).** Drop "C `page 2`" from the blank-default list, and the sentence "C's `page 2` now prints its position with copies…".
- **"Blank, not 0.00, on the forms" (`:43`).**
  - "On Schedule C … it has no totals" ends instead: "…; line 2.1 (`undefined_7`, rule `schedule_c_column_c_total`) prints the dollar claims added up, 0.00 with none (R5); each claim's law prints across its four one-line boxes by whole words (R4); and the dollar and 100% ticks are each their own box".
  - "Schedule C's claims (`c_part_2`, 15 slots, copies of page 2 from row 16, which no persona reaches)" becomes "(`c_part_2`, 13 slots, copies of page 2 from row 14)".
  - The copy sentence gains: "A copy repeats a page's headers: a box whose full name prints on another page too, or a single-page field whose producer (its rule or binding) a field on another page shares (Schedule C's `Debtor 1_2`, 4i-c)."
- **"`field_values`, not `form_data`" (`:44`).** Both passages on "a Form 101 stored on an earlier edition's hash" and "a filed Form 101 whose stored `template_version` is not the live template's hash" name Schedule C beside it ("or a Schedule C stored on 04/25's"), with `SCHEDULE_C_FILED_ON_EARLIER_REVISION` beside `FILED_ON_EARLIER_REVISION`.
- **"Exemptions are the filer's own" (`:79`).**
  - The `fits_law` sentence says it measures four lines of the typed law with its whitespace collapsed (`" ".join(_as_printed(text).split())`, as Form 101's venue reason), the same string the four lines print (R4, R-28). Add: "A stored law too long for four lines is refused at Generate (`ValueTooLong`, `page="/exemptions"`) on every row and listed nowhere else (owner R9)."
  - "Its claims are the group `c_part_2`: 15 slots, 3 on page 1 and 12 on page 2, and rows from 16 on copies of page 2, 12 a copy (the form's three page-number boxes, `page@1:T33`, `page 2` and `page@2:T88`, print only with copies)" becomes "…: 13 slots, 2 on page 1 and 11 on page 2, and rows from 14 on copies of page 2, 11 a copy, with no page numbers and the filer's name".
  - "the amount tick is the filer's (`/On` for dollars, `/fair market` for 100%)" becomes "each amount kind ticks its own box, and a stored answer no box names refuses (`UnmappedChoice`)".
  - "Line 1 prints `/state and federal` or `/federal`, line 3 `/no` or `/yes`" becomes "lines 1 and 3 tick one of two single boxes, line 3-1 is a radio (`/No_2`, `/Yes`)".
  - Add the court's two boxes ("Northern", "Illinois") and line 2.1.
  - "`build_schedule_c.py` writes `schedule_c.json` and Schedule C's rows" adds "from the index `build_form_106c_index.py` writes".
- **Architecture "PDF" (`:103`).** "the 21 district boxes … (two on 103B, two on 103A, one on each of 17 other forms, Form 108's among them, so 19 forms; Form 101 (12/26) names its court in two text boxes with none) and 15 of Schedule C's boxes have one" becomes "the 20 district boxes … (two on 103B, two on 103A, one on each of 16 other forms, Form 108's among them, so 18 forms; Form 101 (12/26) and Schedule C (12/26) name their court in two text boxes with none) have one"; drop "and the ruled lines under Schedule C's".
- **"PDF templates" (`:104`) and the Data list's PDF line (`:193`).** Keep 69, and add "Schedule C is `form-106c-final.pdf`, the 12/26 revision, its index hand-adjudicated by `tools/build_form_106c_index.py`".
- **File Map (`:197`).** `build_schedule_c.py`'s "(`c_part_2`, lines 1, 3 and 3-1, page numbers)" becomes "(`c_part_2`'s 13 slots, lines 1, 3 and 3-1, the court's two boxes, both name boxes and line 2.1's total)".
- **Data list.** Add `data/forms/field_index/form-106c-final.index.json` and `tools/build_form_106c_index.py`, worded as the Form 103A entries are.

## README (`data/forms/field_index/README.md`, D§2.8)

- `:9-10`: a Files bullet for `form-106c-final.index.json`.
- `:31`: "the repeating rows on Schedules C, D, …" drops C.
- A new `## Schedule C (12/26)` section after Form 103A's (`:61-65`). It gives:
  - the template, bytes, sha256, `Last-Modified` and ETag (Reference);
  - the method: a hand table by page and rectangle, every crop read;
  - the 04/25 record: `b_106c_0425-form.pdf` and its index, deleted in 4i-c, with hash `913519a5c94e449d98e57dc5b5fef00be0c096725b51d404d75694710d4e2a88`;
  - the traps, as Task 2's docstring lists them (D§3.4).
- The basis table's counts are left as they are (R-22, DIG-231).

## Plane follow-ups (the controller files these)

- **DIG-519:**
  - when the PR opens, a comment with the PR link and the owner's R3-R6, R9 and R10 in his words;
  - after the owner merges, set it to Done.
- **DIG-231** (the field-index README is stale): a comment. The basis table's counts were stale before 4i-c (1350 and 66 against 1476 and 74 recounted). 4i-c removes 04/25's 125 rows and adds 145 `adjudicated` ones. The table needs one recount from the index files.
- **DIG-593** (`time_packet` draws a filed Form 101 from an earlier edition that the download refuses): a comment that a filed 04/25 Schedule C now meets the same gap. No new ticket.
- **New, low (PL-12, R9):** "Schedule C: a typed law saved before 12/26 that no longer fits four lines is refused only at Generate, not listed on Review."
- **New, low (cost 4):** "Schedule C: a legal name between 36.9 and 42.1 em refuses Schedule C on page 2's header; the filer's only fix is retyping the name shorter." It stays open whether the owner keeps (a) or not, and closes if he picks (b).
- **No ticket** for cost 8, unreachable in practice.

## Owner-visible costs and the PR body

The PR body carries all of the following, with no trailer (Rule 14):

- **What changed for the filer; closes DIG-519 on merge.** Schedule C prints on the court's 12/26 edition. It has 13 claim rows, each law on four lines, and line 2.1's Column C total. A ticked box is a solid square.
- **The owner's R3-R6, R9 and R10,** in his words (`OD`).
- **D§9's costs:**
  1. **Schedule C prints at 5.7 pt, with one line in each row at 5.6** (R3). Two law lines of one claim may differ by 0.1 pt.
  2. **A typed law holds about 32 short words, on four lines.** A longer one is refused at the PUT in today's sentence. A law saved before the switch that fit 04/25's box (up to about 40 "word"s) is refused at Generate, on every row (PL-16), with `ValueTooLong` and a link to `/exemptions`, and the page's next save shows today's sentence. The filer sees it only as Schedule C's refusal on its dashboard card (and Generate All's `errors` entry), linked to `/exemptions`, never in the gaps list: Review and the dashboard's list name nothing (R9, the owner's choice). Until that law is shortened, the page's one PUT, which carries every answer on it, is refused whole: line 1, line 3, line 17's estimate and the other claims don't save, and Continue stays on the page. Prod and main (`9bb9917f`) have no `ExemptionClaim`, so only a develop database can hold such a law.
  3. **The description box holds a little more** (16.37 em against under 15.83). A short description saved for a name that now fits stops printing, and the name prints instead (3g2's rule; pinned at `"M" * 19` and `"M" * 20`). No name that fit 04/25 stops fitting.
  4. **Page 2's name box holds less** (210.2 pt of room at 5.7 pt, 36.9 em). 04/25's page 2 box held 42.1 em (252.8 pt of room at its 6 pt floor), and 12/26's page 1 box holds 44.4 em. A legal name between 36.9 and 42.1 em, which printed on both 04/25 pages, now makes Generate refuse Schedule C, whatever the claim count, with the Your Information link. The filer's only fix is retyping the legal name shorter (for example without a middle name); option (b) below is the one that removes this dead end. RF6 pins the boundary with two measured names, and a low Plane ticket tracks it. **But it is no new dead end in the packet** (controller measurement, 2026-12-07, the toolsmith's `box-capacity --rule full_name` at abfca9f). Every packet already holds narrower one-box name headers: Form 101's on pages 3, 5, 6 and 8, Form 122A-1's, Form 122A-2's and the List of Creditors', each 42 "M" at 6 pt, about 35.0 em. So a name too long for 12/26's page 2 (over 36.9 em) is already refused by Form 101, which every packet holds, before Schedule C changes anything.
  5. **The court's page footers stay blank** ("page 1 of __", "page ___ of __"). They are static text with no box, as the List of Creditors prints as published (O2).
  6. **A Schedule C already filed on 04/25 can't be downloaded again.** It gets R6's sentence: "This form was filed on an older version of Schedule C. DigniFi can no longer print it. Keep the copy you gave the court." A Schedule C prepared on 04/25 and unfiled at the switch can still be marked filed: it keeps its 04/25 document and hash, and its download refuses (R10, the owner's choice; Form 101 has the same path). A filer who presses Mark as Filed on that card first can no longer download the form at all; a Download or Generate All before it prepares the row again on 12/26 (PL-17), and Mark as Filed then files that.
  7. **Line 2.1 prints 0.00** for every filer with no dollar claim (R5).
  8. **Three new boxes can be refused, in today's `ValueTooLong` sentence, quoting the form's own words for the box:** page 2's name (cost 4); the line-from box, for a Schedule A/B number of four digits after its line ("17a.1000", only a thousandth row of one kind); and line 2.1, for a total of 18 characters or more ($100 trillion). Line 2.1's refusal ends "Shorten it.", the sentence's generic ending, since `undefined_7` is a rule's box, not a group total box (whose refusal ends "Check the amounts you entered."). No new sentence.
  9. **The court prints in two boxes,** "Northern" and "Illinois", as on Form 101.
  10. **A typed law's whitespace prints as single spaces** (R-28).
  11. **The form's printed fill-in rules show under the typed text,** since 12/26 has no white box backgrounds. No automated test pins that the text stays legible over them; the controller looks at one filled page (Task 3 Step 12a).
  12. **A ticked box prints as a solid black square,** the template's own appearance.
- **Decided by ruling, which the owner can reverse:**
  - **No count of filed 04/25 rows (R-16, following Ruling 4i0-4).** Reversal: `forms 0014_count_schedule_c_filed_on_0425` on `0010`'s model, about 30 lines and a test. Cost: item 6.
  - **A full name too long for page 2's header is refused at Generate** (every one-box header's behaviour). Two options: (a) as planned, refuse, so page 1, page 2 and every copy carry the full name or the form isn't prepared; (b) a Schedule-C-only blank-when-too-long rule for `Debtor 1_2`, as Form 101's split header boxes have: page 1 still prints the name (up to 44.4 em), and page 2 and every copy print no name. Cost: item 4.
  - **A typed law's whitespace is printed as single spaces (R-28).** Reversal: measure and print the law as stored, which lets a double space start a line and a line break fuse two words. Cost: item 10.
- **The 04/25 template is deleted, and filed 04/25 rows refuse.** This is stated as data, written from Task 6 Step 0's re-run and never as an instruction. At plan time:
  - `origin/prod` and `origin/main` are `9bb9917f` (2026-11-01, step 3e1);
  - prod holds `b_106c_0425-form.pdf` (blob `3dbda9e0`) and stamps its hash `913519a5…` on every stored Schedule C, so any Schedule C row filed on prod carries that hash, and R6 refuses it wherever 4i-c's code runs;
  - prod's code has no `ExemptionClaim`, so no prod database holds a typed law;
  - whether prod holds a filed Schedule C row is unchecked;
  - no migration counts them;
  - no sentence says when or how prod is deployed.
- **A green backend suite doesn't prove the journeys pass the exemptions page (P19).** Report the E2E results after Task 3 and on the head.
- **The gate counts, reconciled,** with tier 2 2288 → 2333, and Postgres 74.
- **The known reds:** DIG-523, and DIG-595 if it flakes.

## Hand-off to 4i-iii

4i-iii rebases onto 4i-c's words, never the reverse (R1; D§18). The shared hunks: `FORM_REVISIONS.schedule_c` (4i-iii reads it and adds no Schedule C key), `formText.ts:779`'s comment, `test_check.py`'s floor pin (a re-template it flags asks the owner first), `mark_c` in `test_petition_frontend_copy.py`, the spec block (4i-iii appends after it; S:740 names "Form 106C (12/26)"), and the CLAUDE.md sections above. Task 6 is last so its docs hunks can be amended in a rebase without touching code.

## Out of scope

- 4i-iii's guide.
- Form 101 and every other template, schema and index.
- The exemptions page, its words, caps and E2E names, and `apps/intake/exemptions.py`.
- A law-fit gap on Review (R9).
- A refusal at Mark as Filed (R10).
- A counting migration (R-16).
- Page numbers on Schedule C (P9).
- `time_packet.py` (DIG-593).
- The README basis table's recount (DIG-231).
- DESIGN.md.
- Any deploy of prod.

<!-- prettier-ignore-end -->
