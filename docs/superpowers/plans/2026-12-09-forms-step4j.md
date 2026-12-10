<!-- prettier-ignore-start -->

# Forms step 4j: housekeeping (the retired columns, the unread rules, the household questions, stale docs) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Close forms step 4 with spec row 10 (S:816) as the owner amended it (J1-J4):
- drop the twelve retired columns J1 names. Each drop first writes the table's row count to the audit log, and each undo re-adds an empty column with its default;
- delete the rules and predicates no form reads, so Form 121's "no Social Security number" box is unbound (DIG-224, DIG-225);
- move the household questions onto `YesNoThenDetails` (No then Yes, no required mark) and retire the boolean `YesNoQuestion` (J2, B4);
- tie "Not answered yet" to its question for screen readers (DIG-445), and move four literals into `copy.ts` unchanged (DIG-446);
- fix the stale docs of DIG-215, 426, 428 and 539.

**Architecture:**
- **Districts go first (R-25),** so no later task's new test writes the fee kwarg. There are four migrations, one per app, each counting before it drops (R-1, R-2): districts `0016`, intake `0057`, eligibility `0008`, forms `0014`. Each is hand-written and diffed against the autodetector (R-3), and each has a slow sqlite test, a Postgres twin and a fast field-gone test (R-4). The mid gate follows Task 4.
- **Task 5** deletes six rules and predicates, unbinds `form_121:Check Box1`, and adds one guard: every registered rule and predicate is read by a schema (R-15).
- **Task 6** is the frontend: the household block, the `YesNoField` file, DIG-445 inside `YesNoThenDetails` (D-9) and DIG-446. The head gate follows it.
- **Task 7** is docs only: CLAUDE.md, `data-protection.md`, `REFERENCE_TABLES.md`, four code comments and the spec block. E2E runs on its commit.
- **No new filer words.** The only schema change is `form_121.json`'s one binding. No `step2_verification.json` or `known_defects.json` change.

**Tech Stack:** No new dependency (Django 5.0 + DRF, pytest-django, React 19 + Vite + TypeScript, vitest + MSW, Playwright).

**Spec:** `docs/superpowers/specs/2026-11-18-forms-step4-design.md` (`S:line`): row 10 at S:816 with its amendments, S:46, S:642, S:882 (B4), S:892 (B14), S:1377-1378; the 3h spec `3H:55`, `3H:332`, `3H:816`. Its argument is the design, `.superpowers/plan-4j/plan-design-4j.md` (`D§n`, rulings `R-n`), with its dispositions, `.superpowers/plan-4j/plan-design-4j-dispositions.md` (`D-n`), which overrule the design where the two differ.

Authorities, highest first:
1. `.superpowers/plan-4j/owner-decisions.md` J1-J4, with `decision-facts.md`.
2. The dispositions D-1..D-23.
3. The design R-1..R-26.
4. The spec.
5. Root `CLAUDE.md`.

This plan's own rulings are `PL-n` ("Rulings carried"). Each was measured at 9a0bc945 and is reported to the controller.

**Branch and PR:** `feat/forms-step4j` at `9a0bc945` (develop after 4i-iii, PR #74). It has no upstream and no remote branch (PL-10). No task pushes, merges, rebases or switches branch. After Task 7 and its E2E run, the controller pushes and opens the PR to `develop`. The owner squash-merges it on his yes. Nothing deploys.

**Line cites** read "(at 9a0bc945)". The symbol named beside a cite rules, and each task re-greps its targets in Step 0.

**Task map:** Task N = design TN. Commit subjects are `Forms 4j Task N: <outcome>`. Gate labels: `4j-mid` (Task 4's commit) and `4j-head` (Task 6's commit). E2E label: `4j-e2e` (Task 7's commit). The ledger is `.superpowers/plan-4j/sdd-4j-ledger.md` (never staged).

**Briefs:** `task-brief` cuts from one `### Task` heading to the next, so Task 7's brief runs to the end of the file. Beside each brief, the controller hands over "Global Constraints" (with "In practice"), "Planning vocabulary" and "Rulings carried".

### Built here (each name's task; later tasks read it under this spelling)

| Name | Where | Task |
|---|---|---|
| `0016_drop_district_filing_fee_chapter_7` (`APP`, `COLUMNS`, `count`) | `backend/apps/districts/migrations/` | 1 |
| `test_district_fee_column.py` (`BEFORE`, `AFTER`, `ACTION`, `FEE_COLUMN`, `_clear`, `_counts`, `_columns`, `_drop_and_undo`, `ON_POSTGRES`) | `backend/apps/districts/tests/` | 1 |
| `0057_drop_retired_debt_and_asset_columns` (`APP`, `COLUMNS`, `count`) | `backend/apps/intake/migrations/` | 2 |
| `BEFORE_COLUMN_DROP`, `COLUMNS_DROPPED`, `COLUMN_ACTION`, `INTAKE_COLUMNS`, `_column_log`, `_clear_column_log`, `_plant_debts_and_assets`, `_drop_and_undo_columns` | `backend/apps/intake/tests/test_data_migrations.py` | 2 |
| `DebtInfo.__str__` = `f"DebtInfo {self.pk} ({self.get_debt_type_display()})"` | `backend/apps/intake/models.py` | 2 |
| `0008_drop_retired_means_test_columns` (`APP`, `COLUMNS`, `count`) | `backend/apps/eligibility/migrations/` | 3 |
| `BEFORE_COLUMN_DROP`, `COLUMNS_DROPPED`, `COLUMN_ACTION`, `MEANS_COLUMNS`, `_column_log`, `_clear_column_log`, `_drop_and_undo_columns` | `backend/apps/eligibility/tests/test_migrations.py` | 3 |
| calculate reply `{cmi, median_income_threshold, family_size, details, means_test_id, outcome, tables_gap, open_on}`; summary `means_test` = `{outcome}` | `means_test_calculator.py`, `intake/views.py` | 3 |
| `0014_drop_generatedform_form_data` (`APP`, `COLUMNS`, `count`) | `backend/apps/forms/migrations/` | 4 |
| `test_form_data_drop_migration.py` (`BEFORE`, `AFTER`, `ACTION`, `ON_POSTGRES`, `_row`, `_district`) | `backend/apps/forms/tests/` | 4 |
| `test_every_registered_rule_and_predicate_is_read_by_a_form`, `_schema_reads()` | `backend/apps/forms/tests/test_derivations.py` | 5 |
| `HOUSEHOLD_TITLE`, `LIVES_WITH_YOU_QUESTION`, `CLAIMED_OR_SUPPORTED_QUESTION`, `COUNTY_NOT_CHOSEN` | `frontend/src/constants/copy.ts` | 6 |
| `YesNoField` (moved, unchanged markup) | `frontend/src/components/wizard/steps/YesNoField.tsx` | 6 |
| `YesNoThenDetails`: note `id={`${name}-unanswered`}`, fieldset `aria-describedby` while `unanswered` | `frontend/src/components/wizard/YesNoThenDetails.tsx` | 6 |

## Pre-flight (the controller's, before Task 1)

1. **The plan's commit.**
   - On `feat/forms-step4j`, `/opt/local/bin/git status --short` shows only `?? docs/superpowers/plans/2026-12-09-forms-step4j.md`, and `/opt/local/bin/git rev-parse HEAD` is `9a0bc945ad1e83361911161a5ba7a4d63543b761`.
   - Commit this plan alone, with no trailer (Rule 14): `/opt/local/bin/git add docs/superpowers/plans/2026-12-09-forms-step4j.md`, then `/opt/local/bin/git commit -m "Plan Forms 4j: housekeeping"`.
   - Then `/opt/local/bin/git show HEAD:docs/superpowers/plans/2026-12-09-forms-step4j.md | cmp - docs/superpowers/plans/2026-12-09-forms-step4j.md` prints nothing.
2. **The ledger.** Start `.superpowers/plan-4j/sdd-4j-ledger.md`. It holds every measured value: red runs, mutations, count tables, gate and E2E lines.
3. **Tools.**
   - `test -x` on `$J/venv-mac/bin/python` and `$J/venv-mac/bin/ruff` (0.8.5).
   - `test -f` on `$J/4b-sdd/pt.sh`, `ppt.sh`, `py.sh`, `fe.sh`, `gate_task.sh`, `gate.sh`, `gate_pg.sh` and `e2e-one.sh`.
   - `mkdir -p $J/scratch-4j`.
4. **Leaves, with `/bin/ls -1 backend/apps/<app>/migrations/0*.py | tail -1`:** districts `0015_amendment_fee_schedule_2023_2026`, intake `0056_drop_form_answers_and_sofa_tables`, eligibility `0007_meanstest_outcome_help_text`, forms `0013_form_103a`, audit `0003_fix_user_agent_default`. If any differs, every number in Tasks 1-4 follows it.
5. **`gate_pg.sh` (PL-2).**
   - `$J/4b-sdd/gate_pg.sh` line 20 runs `-m postgres` over `apps/districts/tests apps/eligibility/tests/test_migrations.py apps/intake/tests/test_data_migrations.py apps/intake/tests/test_session_lock.py` only. Task 4's twin, in `apps/forms/tests/test_form_data_drop_migration.py`, is outside that list.
   - Append that path to the list. This is a harness file outside the repo; record the diff in the ledger.
   - If this is declined, the gates' Postgres line reads **78**, and the forms twin's pass comes from Task 4's `ppt.sh` run and CI's `pytest -m postgres`.
6. **The baseline** is 4i-iii's head gate on `951ff33`: backend **15087 passed, 75 skipped**, vitest **6482**, Postgres **75**, ruff format 68 files (FMT-KNOWN), E2E 8 passed plus DIG-523.
   - `/opt/local/bin/git diff --stat 951ff33 9a0bc945 -- backend frontend` is empty.
   - The collect at 9a0bc945 gives `15162 tests collected` = 15087 + 75 (PL-1). Re-run it into the job dir, never stdout: `zsh $J/4b-sdd/pt.sh --ds=config.settings.test --collect-only -q > $J/scratch-4j/collect-9a0bc945.txt 2>&1`.
7. **Prod, read-only, for any operator sentence.** Heroku runs v31 `3416f4c` (facts). `/opt/local/bin/git rev-parse origin/prod` is `9bb9917f…`, which was never pushed to Heroku. Nothing in 4j deploys.
8. **The E2E database.** `dignifi_e2e4b` was last migrated by 4i-iii's head. `4j-e2e` migrates it through the four new migrations, after which a pre-4j branch needs `migrate districts 0015`, `intake 0056`, `eligibility 0007` and `forms 0013`, run with 4j's code (cost 6).

## Global Constraints

**The owner's decisions (exact values):**
- **J1 drops twelve columns:**
  - `districts.District.filing_fee_chapter_7`;
  - `intake.DebtInfo.consumer_business_classification`, `priority_classification` and `is_priority`;
  - `intake.AssetInfo.amount_owed`;
  - `eligibility.MeansTest.total_allowable_expenses`, `disposable_income`, `priority_debts_monthly`, `passes_above_median`, `above_median_calculated` and `passes_means_test`;
  - `forms.GeneratedForm.form_data`.
- **J1's reply keys go:** the calculate reply's `passes_means_test` and the session summary's `means_test.passes`.
- **J1 keeps four until after the first production deploy:** `IncomeInfo.monthly_income`; `ExpenseInfo.vehicle_payment` and `other_property_mortgages`; `IncomeInfo`/`SpouseIncome.monthly_rental_income`.
- **Step 5's:** `DebtorInfo.household_size` and `filing_type` are not touched.
- **J2:** `HouseholdList`'s three yes/no questions use `YesNoThenDetails` with `required={false}`: No then Yes, the same words, and no star or `aria-required`.
- **J3's eight tickets:** DIG-224, DIG-225, DIG-445, DIG-446, DIG-215, DIG-426, DIG-428 and DIG-539. DIG-428 and DIG-539 get a comment and stay open (D-8).
- **J4:** DIG-613 is already filed. No other ticket is proposed.
- **No new filer words.** The four moved strings move byte for byte. Their grades are 3.8 and 5.0, with two strings under five words and unscored (PL-11).

**The drops:**
- **The audit row:** `AuditLog.objects.create(user=None, action="retired_column_dropped", resource_type=f"{table}.{column}", details={"count": n})`, n being the table's row count (R-2).
  - One row per column, written even at 0, by `RunPython(count, RunPython.noop)` placed first.
  - Twelve rows on a fresh database, and twelve more per undo and redo.
- **Every reverse** re-adds the column empty with its default, never a value:
  - `"consumer"`, `"unsecured"` and `False` (the debt columns);
  - `Decimal("0")` (`amount_owed` and the three decimals);
  - `False` (the two booleans);
  - `None` (`passes_means_test`);
  - `{}` (`form_data`);
  - `Decimal("338.00")` (`filing_fee_chapter_7`, through `AlterField` before `RemoveField`, R-5).
- **Migrations:**
  - each depends on its app's leaf and `("audit", "0003_fix_user_agent_default")`;
  - each test's previous-leaf and next targets name the audit node too (D-1).
- **The `count` function (D§3.0),** the same in all four migrations, beside the module names `APP` and `COLUMNS` (a tuple of `(model, table, column)`):
  ```python
  def count(apps, schema_editor):
      AuditLog = apps.get_model("audit", "AuditLog")
      for model, table, column in COLUMNS:
          n = apps.get_model(APP, model).objects.count()
          AuditLog.objects.create(user=None, action="retired_column_dropped",
                                  resource_type=f"{table}.{column}", details={"count": n})
  ```
- **The docstring,** in intake `0056`'s style, in every 4j migration:
  - what goes, and its count rows (one per column);
  - "This migration is the point after which the values exist only in backups taken before it";
  - the reverse brings each column back empty with its default, never a stored value (districts: 338.00 on every held row, B14);
  - D-3's three sentences, verbatim, with `<app> <previous>` and `<table>` filled as below:
    1. "Undoing it alone is `migrate <app> <previous>`, run with 4j's code; then deploy or check out the older code at once."
    2. "Between the two, 4j's code can't create a row of `<table>`: the column comes back NOT NULL with no database default. On Heroku, run both steps under maintenance mode."
    3. "Intake `0056`'s 'while the newer release is live' does not hold for these drops."
  - the fills: districts `0016`: `districts 0015`, `districts_district`; intake `0057`: `intake 0056`, "`debt_info` or `asset_info`"; eligibility `0008`: `eligibility 0007`, `means_tests` (sentence 2 holds through the five NOT NULL columns; D-3: it does not apply to `passes_means_test`, which is nullable, and the docstring says so); forms `0014`: `forms 0013`, `generated_forms`;
  - for an older release, intake `0056`'s rollback paragraph;
  - applying it again after an undo writes one more set of count rows.
  - Each task adds its own lines (Task 3: D-4's sentence; Task 4: forms `0006` blanked every row).
- **Tests:**
  - each count test clears `retired_column_dropped` rows through the historical model after migrating to the previous leaf and before planting;
  - it asserts only rows filtered by that action and by its own `resource_type`s (D-1).

**Commits and git:**
- `/opt/local/bin/git`, one plain command per call, from the worktree root.
- Stage by explicit path, or with `/opt/local/bin/git add -u backend/apps` after `status --short` shows only this task's files (Task 1). Never stage .serena/, DESIGN.md, assets/, .impeccable, .claude/ or .superpowers/.
- No Co-Authored-By, Claude-Session or other agent trailer (owner Rule 14 overrides the harness's attribution reminder).
- Messages read `Forms 4j Task N: <outcome>`.
- No push, merge, rebase or branch change in a task.
- The pre-commit hook runs black 24.10 (line length 100) and prettier, which can reformat staged files: re-add and commit again. Where black and ruff format disagree, black's layout stays and the ledger records it (DIG-292).

**Counts:**
- **Baseline:** backend 15087 passed, 75 skipped; Postgres 75; vitest 6482; tier 2 `ASSERTED_CASES` 2333 and `CASES_OUTSIDE_PART_2` 2064.
- **Expected at the head (PL-1):** backend **15087** passed, **79** skipped; Postgres **79**; vitest **6489**; tier 2 **2332** and **2063**.
  - D-5 gives 15088. The collect at 9a0bc945 shows T5 also loses tier 2's parametrized case, so this plan expects 15087. The controller confirms it from the count tables.

**Pins in every task:**
- `known_defects.json` stays `[]`.
- `WIZARD_STEP_COUNT` stays 12.
- No `step2_verification.json` row changes.
- `ASSERTED_CASES` stays 2333 and `CASES_OUTSIDE_PART_2` 2064 until Task 5.

**Never by an implementer:**
- a gate;
- an unfiltered backend run;
- the whole vitest suite;
- E2E;
- a Plane write.

**Safety:**
- Never read a `.env` file or print an environment value.
- Use `/usr/bin/grep`.
- Read markdown tables with the Read tool, never through Bash stdout (Rule 16).
- Data is synthetic ("Demo").
- Backend tests pin the fill date to 2026-10-16.

**Known reds:**
- DIG-523 (Priya's 44 px check, macOS E2E);
- DIG-595 (`LastFewYears2Step.test.tsx`, which is re-run alone once before it is called a failure);
- FMT-KNOWN 68 (`ruff format --check`, left alone), plus any 4j file the ledger records where black's layout and ruff format's disagree (DIG-292, "Commits and git"). The gates expect "68 + the ledger's DIG-292 files".

**In practice** (`J=/Users/controlroom/.claude/jobs/bb720722/tmp`):
- **Backend.**
  - `zsh $J/4b-sdd/pt.sh <paths relative to backend/> --ds=config.settings.test -q` ("`pt.sh`") adds no `-m`, so a named file's slow cases run.
  - Counts: `pt.sh <files> --ds=config.settings.test --collect-only -qq`.
  - Pytest's last line reaches the ledger through a one-line `printf` (Rule 16).
- **Postgres.**
  - `zsh $J/4b-sdd/ppt.sh <paths relative to backend/> -rs` ("`ppt.sh`") sets `DJANGO_SETTINGS_MODULE=config.settings.test_postgres` and `-m postgres` itself.
  - **Never pass it `--ds=…` (PL-3).** That switches the run to sqlite: every twin skips, and the run still exits green.
  - The ledger shows each twin **passed, not skipped**.
- **Django.**
  - `zsh $J/4b-sdd/py.sh manage.py check --settings=config.settings.test` ("`check`").
  - `zsh $J/4b-sdd/py.sh manage.py makemigrations --check --dry-run --settings=config.settings.test` prints "No changes detected" ("`--check`").
  - `zsh $J/4b-sdd/py.sh manage.py makemigrations <app> --dry-run -v 3 --settings=config.settings.test` ("the autodetector").
  - `zsh $J/4b-sdd/py.sh manage.py migrate --plan --settings=config.settings.test` shows no cycle ("`--plan`").
- **Lint.** From the worktree root: `$J/venv-mac/bin/ruff check <files>` and `$J/venv-mac/bin/ruff format --check <files>` on every touched `.py` file, test files included. It may print nothing beyond FMT-KNOWN's files and a file whose black layout the ledger records (DIG-292), and lines are at most 100 columns. `ruff check --select F401 --fix` is allowed on touched files only; `ruff format` (writing) never is.
- **Frontend.**
  - `zsh $J/4b-sdd/fe.sh npx vitest run --maxWorkers=2 <files>` (never without files).
  - Counts: `zsh $J/4b-sdd/fe.sh npx vitest list <files>`.
  - Both tsc projects: `zsh $J/4b-sdd/fe.sh npx tsc -p tsconfig.app.json --noEmit` and `… -p tsconfig.node.json --noEmit`, never `tsc -b`.
  - `zsh $J/4b-sdd/fe.sh npx eslint <files>`.
  - `zsh $J/4b-sdd/fe.sh ./node_modules/.bin/prettier --write <files>`, then `--check`.
  - Use `userEvent` with no fake timers. A vitest `it` title is the string the step gives.
- **Gate (controller only).** `zsh $J/4b-sdd/gate_task.sh <full sha> <label> > $J/4b-sdd/gate-run-<label>.txt 2>&1`, in the background.
  - It runs ruff, ruff format (68 known, plus the ledger's DIG-292 files), `check`, `--check`, the whole backend with no `-m`, vitest, both tsc projects, eslint and prettier, then `gate_pg.sh`.
  - Never redirect it to `gate-<label>.out`, which the gate writes itself (memory: the cat loop filled 3.2 GB). The `gate.sh` "done" line is not the end: wait for `pg-<label>.out`.
- **E2E (controller only).** `zsh $J/4b-sdd/e2e-one.sh all 4j-e2e > $J/4b-sdd/e2e-run-4j-e2e.txt 2>&1`, never beside a gate or a worktree edit.
- **The count table** goes in every report: one row per touched test file, `file | cases at parent | cases at commit | skipped under sqlite`. Backend rows come from `--collect-only -qq` and vitest rows from `vitest list`. Parametrize and `it.each` expansions count.
- **Order within a task:**
  1. Step 0 (drift);
  2. the failing tests, and their red run;
  3. the code, and the green run;
  4. the named runs and mutations;
  5. the pre-commit checks with the count table;
  6. the commit.
- **Tests encode intent (Rule 10).**
  - Each new test runs red first, with the failure its step names, and the implementer shows that run. Any other failure, or an unexpected green, stops the task.
  - A guard that is green on arrival gets one named mutation, run once and reverted, with its output in the ledger.

## Planning vocabulary (closed; an unknown token halts)

| Token | Grammar | Meaning |
|---|---|---|
| `drop-column` | `<app>.<Model>.<field> -> <table>.<column> reverse <default>` | one `RemoveField` in that app's 4j migration, counted first, re-added with `<default>` on undo |
| `delete-symbol` | `<path>::<symbol>[:<lines>]` | remove a definition and the lines that served only it |
| `unbind` | `<schema>:<pdf_field>` | remove one binding; the widget prints blank |
| `repoint` | `<test file>::<test> <old> -> <new>` | the test keeps its purpose on another box, rule or key |
| `strip-kwarg` | `<files> <name> [keep <file>:<line>]` | delete a kwarg from current-model calls; historical-model calls keep it |
| `move-copy` | `<src>:<line> -> copy.ts::<NAME>` | move a literal into `copy.ts` byte for byte and import it |
| `doc-fix` | `<path>:<line> — <what>` | change a doc or comment sentence only |
| `migrate` | `<app> <number_name>` | one hand-written migration |
| `test` | `<file>::<name>(<assertions>)` | one test, named for its outcome |
| `mutate` | `<what> => <red test>` | a named mutation, run once and reverted |
| `carry` | `<thing>` | kept on purpose, named so nobody "fixes" it |
| `frozen` | `<path>` | not touched, even transitively |
| `gate` | `<label>` | the controller's `gate_task.sh`; never an implementer |
| `e2e` | — | the controller's E2E run |
| `plane-close` / `plane-comment` / `sweep` | `DIG-n "<text>"` | controller only, after merge and the owner's yes |
| `commit` | `"<msg>"` | one commit, no agent trailer |
| `;` | — | an ordered barrier |

## Rulings carried

**The design's rulings (D§10), as they bind here:**
- **R-1:** one migration per app, each with its own count.
- **R-2:** the count is a plain row count under the new action `retired_column_dropped`. 0056's `retired_table_dropped` is never reused.
- **R-3:** the migrations are hand-written and diffed against the autodetector; `--check` and `--plan` are clean.
- **R-4:** each drop gets a slow sqlite test, a Postgres twin and a fast `FieldDoesNotExist` test.
- **R-5:** districts runs `AlterField(default=Decimal("338.00"))` before `RemoveField`. Cost (D-10): "Postgres: no DDL. sqlite: a table remake of `districts_district`, forward and back."
- **R-6:** `strip-kwarg` is one constrained sed over an explicit file list (PL-4), then the inline and dict lines by hand, then `ruff --select F401 --fix`.
- **R-7:** historical-model kwargs stay: `test_dated_tables.py:223`, `test_data_migrations.py:1205-1211`, `eligibility/tests/test_migrations.py:65-72,98-115,142-236`, and the new tests' plants.
- **R-8:** `DebtInfo.__str__` keeps the id and the kind.
- **R-9:** the seed's 26 classification lines are deleted, not re-expressed.
- **R-10:** API payload keys the serializer already drops stay in tests: `test_asset_debt_authz.py:50,65,88`, `test_debt_answers.py:39,42`, `test_payment_move.py:73-81`, `DebtsStep.test.tsx:291`.
- **R-11:** mocks match the server; `expected` leaves the personas.
- **R-12:** `_line11_annualized_income` folds into `_line12b_annualized_cmi`.
- **R-13:** `_has_ssn` is deleted; DIG-534 gets a comment and stays open.
- **R-14:** `data/forms/field_index/**` rows that name deleted producers stay as history.
- **R-15:** one guard, with no allowlist.
- **R-16:** `chapter` and `debtor_type` go (DIG-224).
- **R-17:** `Check Box1` is unbound, not re-bound.
- **R-18:** a local `asYesNo` converts at the call site; the stored type stays boolean.
- **R-19:** `git mv` to `YesNoField.tsx`.
- **R-20:** DIG-445 is fixed inside `YesNoThenDetails` (D-9).
- **R-21:** the spouse glossary stays a sibling after the block.
- **R-22 with D-20:** CLAUDE.md :77 and :89, and the comments at `intake/models.py:280-281` and `:539-540`, say "until after the first production deploy (owner J1, 4j)".
- **R-23:** `RepeatOverflow` and `FeeWaiverApplication` stay in CLAUDE.md.
- **R-24:** specs of finished steps and `schedule_j.unbound.json` stay as records.
- **R-25:** districts goes first.
- **R-26:** no pre-run; `4j-mid` is the whole-suite check.

**The dispositions:** every D-n is applied in the header and steps of the task that names it (D-1 and D-3 in Tasks 1-4, D-3's sentences written out in Global Constraints; D-2, D-11 and D-17 in Task 2; D-4, D-15 and D-16 in Task 3; D-5 and D-13 in Task 5; D-9 and D-18 in Task 6; D-7, D-8, D-14 and D-19 to D-21 in Task 7; D-12 in the costs and the PR body; D-22 and D-6's untaken minors in the negative space; D-23 last). D-6's semicolon is PL-5, and D-6's DIG-614 is already filed.

**Plan rulings (measured at 9a0bc945):**
- **PL-1: the expected backend total is 15087, not D-5's 15088.**
  - The collect lists two cases that name Form 121's `Check Box1`: `test_oracle_tier1.py::test_checkbox_ticks_only_the_widgets_for_its_answer[form_121:Check Box1:true]` and `test_oracle_tier2.py::test_binding_targets_the_box_the_audit_verified[form_121:Check Box1:derived:no_ssn_check]`. Tier 2's test is parametrized over `CASES`, and `ASSERTED_CASES` is `len(CASES)`, so that case goes too.
  - No collected id names another deleted rule or predicate. `[form_101:…:credit_counseling_exigent]` is the rule that stays, and `[list_of_creditors:chapter]` is a constant `pdf_field`.
  - No id names a dropped column.
  - So T5 is −2 −1 +1 −1 −1 = −4, and the total is 15087 + 2 − 1 + 1 + 2 − 4 = **15087**.
- **PL-2:** `gate_pg.sh` gains Task 4's file (pre-flight 5), so the gates expect Postgres 79.
- **PL-3:** `ppt.sh` never gets `--ds`.
- **PL-4:** Task 1's sed runs on a file list captured in Step 0, before the new test file exists, because the new test plants through the historical model with `filing_fee_chapter_7=`.
- **PL-5:** D-6's semicolon. `/usr/bin/grep -n -o 'Generate alone.' CLAUDE.md` prints `39:Generate alone.`: 4i-iii already made it a period. Task 7 changes nothing there, and the report cites the grep.
- **PL-6:** `MeansTestPreview.test.tsx` holds 18 `passes` hits, more than D§3.3 names. Task 3's step ends when its grep prints zero, and three `it.each` type signatures change.
- **PL-7:** DIG-426's hits are fixed only where their own sentence doesn't already name the filed-without-values download. Task 7 gives each hit's verdict.
- **PL-8: D-9's sites are the household questions plus nine other `YesNoThenDetails` call sites that pass `unanswered`:**
  - `LineSixQuestion.tsx:79` (`LastFewYears1Step.tsx:579` only passes its prop through);
  - `LastFewYears1Step.tsx:265`;
  - `LastFewYears2Step.tsx:339`;
  - `DebtNatureQuestion.tsx:239,269`;
  - `HazardQuestion.tsx:71`;
  - `PetitionQuestions.tsx:325`;
  - `RentQuestion.tsx:199,207`.

  D-9's "ten" counted the pass-through. `ReviewQuestions`, `LineQuestion` and the `meansTest` files never pass `unanswered`.
- **PL-9:** D-15's renames cover the tests in `test_means_outcome.py` whose names or parameters say "passes" (`:78`, `:108-116`, `:269`, `:282-292`), and `IntakeWizard.test.tsx:358-386`. Names and docstrings in `test_means_test_calculator.py` that use "passes" in its legal sense stay (Rule 5).
- **PL-10:** the branch has no upstream. The controller pushes with `-u`.
- **PL-11:** the grades were measured with `dignifi-grade` (the backend formula `reading-level.test.ts` is pinned to): `HOUSEHOLD_TITLE` 3.8 (8 words), `CLAIMED_OR_SUPPORTED_QUESTION` 5.0 (9 words). `LIVES_WITH_YOU_QUESTION` and `COUNTY_NOT_CHOSEN` are unscored (3 and 4 words). No owner words are needed.
- **PL-12:** `reading-level.test.ts` grows by exactly 2, since it filters to strings of five words or more (`:118-119`). `upl-means-test-copy.test.ts:319` scans every string inside one `it`. No other copy scanner iterates every export.
- **PL-13:** the spec block names the sweep's scope only. The sweep's outcomes come after merge and go to the sweep ledger and memory, not the spec.

## Review Focus

1. **A database holding the ILND row when districts `0016` reverses.** NOT NULL with no default would fail; the AlterField-first order fills 338.00. *Pinned by* `test_dropping_the_district_fee_counts_the_rows_and_undoing_refills_each_with_338` and its `_on_postgres` twin (Task 1, with the mutation that removes the AlterField).
2. **A v31-era debt holding `"business"` and `"priority"`, an asset with a loan figure, and the seed after the drop.** *Pinned by* `test_dropping_the_retired_debt_and_asset_columns_counts_each_table_and_undoing_brings_back_the_defaults` and its twin, `test_a_gig_driver_with_a_business_entry_reaches_his_forms` and the per-persona seed tests (Task 2, with the seed mutation).
3. **The means test without `passes_means_test`.** A leftover `get_or_create` default makes every calculate raise. *Pinned by* the exact key set in `test_the_calculate_reply_carries_the_outcome_and_no_sentence` and every `test_means_test_calculator.py` case (Task 3, with the calculator-default mutation).
4. **A household answer saved as a boolean.** `false` checks No, and a click emits a boolean, never `'yes'`. *Pinned by* `a household answer saved as a boolean shows and saves as a boolean` (Task 6, with its mutation) and by E2E's `wizard.page.ts:189-208`.
5. **CI's migrate-back tests after four new migrations.** Each test reverses and replays a 4j migration and writes count rows that no exact list reads. *Pinned by* `4j-mid`'s whole backend with no `-m`. The ledger names green: the six districts files (`test_amendment_fee.py`, `test_dated_tables.py`, `test_exemption_catalog.py`, `test_fee_schedule.py`, `test_means_standards.py`, `test_poverty.py`), `intake/tests/test_data_migrations.py`, `eligibility/tests/test_migrations.py`, and `forms/tests/test_filed_before_means_test_migration.py` and `test_filed_on_0624_migration.py`.

---

### Task 1: The district loses its retired Chapter 7 fee column, and undoing the drop refills 338.00

D§3.0, D§3.1; J1, B14; R-5, R-6, R-7, R-25; D-1, D-3, D-10; PL-4.

**Files:**
- Create:
  - `backend/apps/districts/migrations/0016_drop_district_filing_fee_chapter_7.py`;
  - `backend/apps/districts/tests/test_district_fee_column.py`.
- Modify:
  - `backend/apps/districts/models.py`: the docstring line `:25` and the field `:46-48`;
  - `backend/apps/districts/fixtures/ilnd_2025_data.json`: the key `:11`;
  - the 88 files of Step 0's list, by sed;
  - by hand: `backend/apps/districts/tests/test_dated_tables.py:91`, `backend/apps/documents/tests/test_aggregator.py:25,68,105`, `backend/apps/documents/tests/test_aggregator_hooks.py:18`, `backend/apps/intake/tests/test_legacy_payments.py:318` (inline kwargs), and `backend/apps/forms/tests/test_oracle_tier1.py:516` (a dict key).
- `carry`: `test_dated_tables.py:223` (the historical model at `0002`, R-7) and the new file's historical plants.

**Interfaces:**
- Consumes: nothing.
- Produces:
  - `District` has no `filing_fee_chapter_7`.
  - `loaddata ilnd_2025_data` loads at the leaf.
  - The migration's `dependencies = [("districts", "0015_amendment_fee_schedule_2023_2026"), ("audit", "0003_fix_user_agent_default")]`.
  - Module names: `APP = "districts"`; `COLUMNS = (("District", "districts_district", "filing_fee_chapter_7"),)`; `count(apps, schema_editor)` as written in Global Constraints ("The `count` function").
  - `operations = [RunPython(count, RunPython.noop), AlterField("district", "filing_fee_chapter_7", DecimalField(max_digits=10, decimal_places=2, default=Decimal("338.00"), help_text="Chapter 7 filing fee (USD).")), RemoveField("district", "filing_fee_chapter_7")]`.
- **The docstring:** as Global Constraints fixes it ("The docstring"), with the one count row; the reverse brings the column back with 338.00 on every held row, never a stored value (B14); D-3's sentences with `<app> <previous>` = `districts 0015` and `<table>` = `districts_district`.

- [ ] **Step 0: Drift and the sed list (PL-4).**
  - These three counts print `107 90 99` (lines, files, standalone lines):
    - `/usr/bin/grep -rn 'filing_fee_chapter_7' backend/apps --include='*.py' | /usr/bin/grep -v '/migrations/' | wc -l`;
    - the same with `-rln` (files);
    - the standalone shape `:[[:space:]]*filing_fee_chapter_7=[^,]*,$`.
  - Capture the list: `/usr/bin/grep -rln 'filing_fee_chapter_7' backend/apps --include='*.py' | /usr/bin/grep -v -e '/migrations/' -e 'districts/models.py' -e 'districts/tests/test_dated_tables.py' | sort > $J/scratch-4j/t1-sed-files.txt`. `wc -l` is **88**.
  - Ledger the three numbers.
- [ ] **Step 1: Write the failing tests** in `test_district_fee_column.py`.
  - Copy the `migrate` fixture from `test_fee_schedule.py:87-103`, and `ON_POSTGRES` from its `:31-34`.
  - Constants:
    - `BEFORE = [("districts", "0015_amendment_fee_schedule_2023_2026"), ("audit", "0003_fix_user_agent_default")]`;
    - `AFTER = [("districts", "0016_drop_district_filing_fee_chapter_7"), ("audit", "0003_fix_user_agent_default")]`;
    - `ACTION = "retired_column_dropped"`;
    - `FEE_COLUMN = "districts_district.filing_fee_chapter_7"`.
  - Helpers:
    - `_clear(apps)` deletes `AuditLog` rows of `ACTION`;
    - `_counts(apps)` returns `[(r.resource_type, r.details, r.user_id) for r in AuditLog.objects.filter(action=ACTION, resource_type=FEE_COLUMN).order_by("pk")]`;
    - `_columns(table)` returns the column names from `connection.introspection.get_table_description`.
  - `_drop_and_undo(migrate)`:
    ```python
    apps = migrate(BEFORE)
    _clear(apps)
    District = apps.get_model("districts", "District")
    District.objects.create(code="ilnd", name="Demo Northern", state="IL",
                            court_name="Demo Court", filing_fee_chapter_7=Decimal("338.00"))
    District.objects.create(code="ilcd", name="Demo Central", state="IL",
                            court_name="Demo Court", filing_fee_chapter_7=Decimal("0.00"))
    after = migrate(AFTER)
    assert _counts(after) == [(FEE_COLUMN, {"count": 2}, None)]
    assert "filing_fee_chapter_7" not in _columns("districts_district")
    back = migrate(BEFORE)
    assert list(back.get_model("districts", "District").objects.order_by("code")
                .values_list("code", "filing_fee_chapter_7")) == [
        ("ilcd", Decimal("338.00")), ("ilnd", Decimal("338.00"))]
    ```
  - The three tests:
    - `@pytest.mark.slow test_dropping_the_district_fee_counts_the_rows_and_undoing_refills_each_with_338(migrate)` calls `_drop_and_undo`;
    - `@pytest.mark.postgres @ON_POSTGRES test_dropping_the_district_fee_counts_the_rows_and_undoing_refills_each_with_338_on_postgres(migrate)` calls `_drop_and_undo`;
    - `test_a_district_has_no_filing_fee_column()` (fast, no db): `pytest.raises(FieldDoesNotExist)` on `District._meta.get_field("filing_fee_chapter_7")`.
- [ ] **Step 2: Run them red.**
  - `pt.sh apps/districts/tests/test_district_fee_column.py --ds=config.settings.test -q`. Expected:
    - the slow test fails with `NodeNotFoundError` at `migrate(AFTER)`;
    - the fast test fails, since the field exists;
    - the twin is skipped.
  - `ppt.sh apps/districts/tests/test_district_fee_column.py -rs`. Expected: the twin **failed, not skipped**, with the same `NodeNotFoundError`.
  - Ledger both.
- [ ] **Step 3: The model and the fixture.**
  - `delete-symbol districts/models.py:25` (the docstring line) and `:46-48`.
  - Delete the fixture's `"filing_fee_chapter_7": "338.00",` line (`:11`) in the same commit, since `loaddata` refuses a field the model lacks.
  - Run the autodetector for `districts`, and ledger its output: only `RemoveField`.
- [ ] **Step 4: The migration.** Write it as the Interfaces fix it, with the docstring. Then:
  - `--check` prints "No changes detected";
  - `--plan` shows no cycle.
- [ ] **Step 5: `strip-kwarg` (R-6).**
  - `xargs /usr/bin/sed -i '' -E '/^[[:space:]]*filing_fee_chapter_7=[^,]*,$/d' < $J/scratch-4j/t1-sed-files.txt`.
  - By hand:
    - `test_dated_tables.py:91` (a standalone line, outside the list);
    - the five inline kwargs: delete `, filing_fee_chapter_7=…` and keep the call;
    - the dict key `test_oracle_tier1.py:516`.
  - Then `ruff check --select F401 --fix` on every touched file (a `Decimal` import may now be unused).
  - Check: `/usr/bin/grep -rn 'filing_fee_chapter_7' backend/apps --include='*.py' | /usr/bin/grep -v '/migrations/'` prints only `test_dated_tables.py:223` and the new file's two historical creates.
- [ ] **Step 6: Run them green.**
  - `pt.sh apps/districts --ds=config.settings.test -q`: the whole app with no `-m`, so the six migrate-back files run and reverse `0016` on empty tables.
  - Every touched file by path: `pt.sh $(/usr/bin/sed 's#^backend/##' $J/scratch-4j/t1-sed-files.txt) apps/districts/tests/test_dated_tables.py --ds=config.settings.test -q`. This is a long run (89 files, slow cases included): give the Bash call the 600000 ms timeout (or run it in the background, its output to a file in `$J/scratch-4j`, and wait for its exit), and ledger only pytest's last line.
  - `pt.sh apps/intake/tests/test_seed_demo_data.py --ds=config.settings.test -q`, which runs `loaddata ilnd_2025_data` at the leaf.
  - `ppt.sh apps/districts/tests/test_district_fee_column.py -rs`: the twin **passed**.
  - `check`, `--check`.
- [ ] **Step 7: Mutation.** `mutate` remove the `AlterField` from `0016` => the twin red on Postgres at the undo (NOT NULL on held rows). Also run the slow sqlite test and ledger what it shows. Revert, then re-run both.
- [ ] **Step 8: Pre-commit checks.**
  - `ruff check` and `ruff format --check` on the migration, the new test, `models.py` and every touched test file.
  - The count table: `test_district_fee_column.py` 0 → 3 (1 skipped under sqlite); every other file unchanged.
- [ ] **Step 9: Commit.**
  - `status --short` shows only this task's files.
  - `/opt/local/bin/git add -u backend/apps`.
  - `/opt/local/bin/git add backend/apps/districts/migrations/0016_drop_district_filing_fee_chapter_7.py`, then `/opt/local/bin/git add backend/apps/districts/tests/test_district_fee_column.py`.
  - `/opt/local/bin/git commit -m "Forms 4j Task 1: The district loses its retired Chapter 7 fee column, and undoing the drop refills 338.00"`.

---

### Task 2: The retired debt classification, priority label and asset loan columns are dropped

D§3.2; J1, 3H:55; R-7, R-8, R-9, R-10; D-1, D-2, D-3, D-11, D-17.

**Files:**
- Create: `backend/apps/intake/migrations/0057_drop_retired_debt_and_asset_columns.py`.
- Modify:
  - `backend/apps/intake/models.py`:
    - `AssetInfo.amount_owed` `:720-725`;
    - `PRIORITY_CHOICES` `:1721-1725`;
    - `priority_classification` `:1745-1750`;
    - the comment and `consumer_business_classification` `:1777-1786`;
    - `is_priority` `:1798-1801`;
    - `__str__` `:1899`;
  - `backend/apps/intake/management/commands/seed_demo_data.py` (26 lines).
- Tests:
  - `backend/apps/intake/tests/test_data_migrations.py` (constants and three tests);
  - `test_models.py` (`:37-58`, `:59-69` deleted; `:85-100` rewritten);
  - `test_seed_demo_data.py:413-425`;
  - `test_debt_answers.py` (`:30` kwarg, `:43` line);
  - `backend/apps/documents/tests/test_draft_debt.py:206`;
  - `test_session_nested_save.py` (`:75` kwarg, `:144` line);
  - `test_asset_lines.py` (`:142`, `:157`, and `:168`'s `"111.11"` piece).
  - The `is_priority=` lines:
    - `backend/apps/eligibility/tests/test_dischargeability_classifier.py:34,43,52`;
    - `backend/apps/eligibility/tests/test_dischargeability_service.py:31,39,87,128`;
    - `backend/apps/forms/tests/test_form_106sum_schema.py:72,79,86`;
    - `backend/apps/intake/tests/test_adversary_proceedings.py:30` and `test_dischargeability_views.py:32`.
  - `backend/apps/intake/tests/test_secured_debts_and_personal_property.py:75` (`priority_classification=`).
  - D-2's `AssetInfo(…, amount_owed=…)` lines under `backend/apps/intake/tests/`:
    - `test_contract_codebtor_answers.py:27` and `test_debt_answers.py:30`;
    - `test_e2e_intake.py:230,250,272,471,671`;
    - `test_readable_amounts.py:59,154`;
    - `test_session_lock.py:533` (Postgres-only);
    - `test_session_nested_save.py:75`.
- `carry`: `test_data_migrations.py:1205-1211` (historical, `0040`) and R-10's payload keys.

**Interfaces:**
- Consumes: Task 1 (no District kwarg).
- Produces:
  - `DebtInfo` has no `consumer_business_classification`, `priority_classification`, `is_priority` or `PRIORITY_CHOICES`, and `AssetInfo` has no `amount_owed` (`DebtInfo.amount_owed` stays).
  - `str(debt) == f"DebtInfo {debt.pk} ({debt.get_debt_type_display()})"`.
  - The migration's `dependencies = [("intake", "0056_drop_form_answers_and_sofa_tables"), ("audit", "0003_fix_user_agent_default")]`.
  - `COLUMNS = (("DebtInfo", "debt_info", "consumer_business_classification"), ("DebtInfo", "debt_info", "priority_classification"), ("DebtInfo", "debt_info", "is_priority"), ("AssetInfo", "asset_info", "amount_owed"))`.
  - `operations = [RunPython(count, RunPython.noop), RemoveField("debtinfo", "consumer_business_classification"), RemoveField("debtinfo", "priority_classification"), RemoveField("debtinfo", "is_priority"), RemoveField("assetinfo", "amount_owed")]`.
- **The docstring:** as Global Constraints fixes it ("The docstring"), with four count rows; `<app> <previous>` = `intake 0056`; `<table>` = "`debt_info` or `asset_info`". `count` is Global Constraints' function.

- [ ] **Step 0: Drift.**
  - `/usr/bin/grep -rn -E 'consumer_business_classification|priority_classification|PRIORITY_CHOICES|is_priority' backend/apps frontend/src --include='*.py' --include='*.tsx' | /usr/bin/grep -v '/migrations/'` matches Files' list, plus the seed's 26 and `models.py`'s 6.
  - `/usr/bin/grep -c -E '^ +"consumer_business_classification": "(consumer|business)",$' backend/apps/intake/management/commands/seed_demo_data.py` prints **26**.
- [ ] **Step 1: Write the failing tests.**
  - **In `test_data_migrations.py`, after the 0056 block:**
    - Constants:
      - `BEFORE_COLUMN_DROP = [("intake", "0056_drop_form_answers_and_sofa_tables"), ("audit", "0003_fix_user_agent_default")]`;
      - `COLUMNS_DROPPED = [("intake", "0057_drop_retired_debt_and_asset_columns"), ("audit", "0003_fix_user_agent_default")]`;
      - `COLUMN_ACTION = "retired_column_dropped"`;
      - `INTAKE_COLUMNS = ("debt_info.consumer_business_classification", "debt_info.priority_classification", "debt_info.is_priority", "asset_info.amount_owed")`.
    - Helpers:
      - `_column_log(apps)` filters `action=COLUMN_ACTION, resource_type__in=INTAKE_COLUMNS`, ordered by `pk`;
      - `_clear_column_log(apps)` deletes the action's rows (D-1).
    - `_plant_debts_and_assets(apps)`, at `BEFORE_COLUMN_DROP`, through the historical models:
      - `session = _session(apps)`;
      - `_debt(apps, session, "Demo Supply Co", "other", consumer_business_classification="business", priority_classification="priority", is_priority=True)`;
      - `_debt(apps, session, "Demo Clinic", "medical")`;
      - two `AssetInfo` rows (`asset_type="vehicle"`, descriptions "Demo car" and "Demo van"), `amount_owed` `Decimal("111.11")` and `Decimal("0")`.
    - `_drop_and_undo_columns(migrate)`:
      1. `apps = migrate(BEFORE_COLUMN_DROP)`; `_clear_column_log(apps)`; plant.
      2. `after = migrate(COLUMNS_DROPPED)`.
      3. `[(r.resource_type, r.details, r.user_id) for r in _column_log(after)] == [(c, {"count": 2}, None) for c in INTAKE_COLUMNS]`.
      4. None of the four columns is in its table's introspected columns.
      5. `back = migrate(BEFORE_COLUMN_DROP)`.
      6. Both debts read `("consumer", "unsecured", False)` (`values_list` ordered by `pk`), and both assets read `amount_owed == Decimal("0")`.
    - The tests:
      - `@pytest.mark.slow test_dropping_the_retired_debt_and_asset_columns_counts_each_table_and_undoing_brings_back_the_defaults(migrate)`;
      - its twin `…_on_postgres` (`@pytest.mark.postgres`, `@ON_POSTGRES`, the file's own markers);
      - `test_the_retired_debt_and_asset_columns_are_gone()` (fast): `FieldDoesNotExist` for the three on `DebtInfo` and for `amount_owed` on `AssetInfo`; `hasattr(DebtInfo, "PRIORITY_CHOICES")` is False; `DebtInfo._meta.get_field("amount_owed")` still resolves.
  - **`test_models.py:85-100`** becomes `test_a_debt_shows_its_id_and_kind_but_never_the_creditor`: no classification kwarg; `str(debt) == f"DebtInfo {debt.pk} (Other Amount Owed)"`; `"Business Supplier" not in str(debt)`. RED: the old `__str__` appends ", Consumer Debt".
  - **`test_seed_demo_data.py:413-425`** becomes `test_a_gig_driver_with_a_business_entry_reaches_his_forms`: drop the `classed` lines, and keep `assert len(packet(session)) == 17`. It is green on arrival; its red is Step 7's mutation.
- [ ] **Step 2: Run them red.**
  - `pt.sh apps/intake/tests/test_data_migrations.py -k "retired_debt_and_asset" --ds=config.settings.test -q`, then, separately (a `-k` would deselect it), `pt.sh apps/intake/tests/test_models.py --ds=config.settings.test -q`. Expected:
    - the slow test fails with `NodeNotFoundError`;
    - the fast test fails;
    - the `__str__` test fails;
    - the twin is skipped.
  - `ppt.sh "apps/intake/tests/test_data_migrations.py::test_dropping_the_retired_debt_and_asset_columns_counts_each_table_and_undoing_brings_back_the_defaults_on_postgres" -rs`: **failed, not skipped**.
- [ ] **Step 3: The models.**
  - `delete-symbol` the five spans, with the blank lines that only separated them.
  - `__str__` as the Interfaces fix it.
  - Run the autodetector for `intake`, and ledger it: four `RemoveField`s.
- [ ] **Step 4: The migration,** as the Interfaces fix it. Then `--check` and `--plan`.
- [ ] **Step 5: The seed (R-9).**
  - `/usr/bin/sed -i '' -E '/^ +"consumer_business_classification": "(consumer|business)",$/d' backend/apps/intake/management/commands/seed_demo_data.py`.
  - The Step 0 grep now prints **0**.
- [ ] **Step 6: The tests.**
  - Delete the three classification and priority tests in `test_models.py` (`:37-58`, `:59-69`).
  - Delete the lines `test_debt_answers.py:43`, `test_draft_debt.py:206` and `test_session_nested_save.py:144` (D-17).
  - In `test_asset_lines.py`: drop `amount_owed=Decimal("111.11"),` (`:142`), `"amount_owed",` (`:157`) and `"111.11"` from `plain` (`:168`).
  - Delete each `is_priority=` and `priority_classification=` kwarg line in Files.
  - `strip-kwarg` D-2's eleven `AssetInfo` lines.
  - Then `ruff check --select F401 --fix` on the touched test files: `test_seed_demo_data.py`'s `_andres_kettleby` import (`:42`) is unused once `:413-425` is rewritten.
  - **The nearest-model check (D-2),** run after the strip. It prints each `amount_owed=` line whose nearest `AssetInfo|DebtInfo` line above names `AssetInfo`:
    ```
    for f in $(/usr/bin/grep -rl 'amount_owed=' backend/apps --include='test_*.py'); do awk -v F="$f" '/AssetInfo|DebtInfo/{m=$0} /amount_owed=/{if (m ~ /AssetInfo/) print F":"NR": "$0}' "$f"; done
    ```
    - **Expected after the strip, by file and helper** (Tasks 1 and 2 shift the line numbers, so match by content):
      - a debt's own `amount_owed`, passed to a debt helper, which stays: `test_claim_rows.py`'s three `linked_loan(session, row, "100", amount_owed=Decimal("8500"))` calls (9a0bc945 `:173`, `:181`, `:196`), `test_e2e_intake.py`'s `complete_debt(…, creditor_name="Credit Card Co", …, amount_owed=Decimal("5000.00"), …)` (`:682`) and `test_session_lock.py`'s `complete_debt(session, creditor_name="Prairie Card Services", amount_owed=Decimal("1000.00"))` (`:540`);
      - historical: the new `_plant_debts_and_assets` `AssetInfo` creates in `test_data_migrations.py`.
    - Any other line stops the task. The report lists each printed line under one of those two categories.
    - Before the strip (at 9a0bc945) the same awk prints 17 lines: those five, plus the twelve to strip (`test_asset_lines.py:142` and D-2's eleven).
- [ ] **Step 7: Run them green, then the mutation.**
  - `pt.sh` by path:
    - `apps/intake/tests/test_data_migrations.py` (no `-m`; 0056's tests now reverse `0057` first);
    - `test_seed_demo_data.py`, `test_models.py`, `test_debt_answers.py`, `test_asset_lines.py`, `test_session_nested_save.py`, `test_contract_codebtor_answers.py`, `test_e2e_intake.py`, `test_readable_amounts.py`;
    - `apps/documents/tests/test_draft_debt.py`;
    - the six `is_priority` and `priority_classification` files.
  - `ppt.sh apps/intake/tests/test_data_migrations.py -rs`: the twin passed, and the file's existing twins too.
  - `ppt.sh apps/intake/tests/test_session_lock.py -rs`.
  - `check`, `--check`.
  - `mutate` restore one seed line (`"consumer_business_classification": "consumer",` in Andrés's first debt) => `test_a_gig_driver_with_a_business_entry_reaches_his_forms` errors with `TypeError` at `DebtInfo(session=session, **row)` (`seed_demo_data.py:2007`). Revert and re-run.
- [ ] **Step 8: Pre-commit checks.**
  - `ruff check` and `ruff format --check` on every touched `.py` file.
  - The count table: `test_models.py` −3; `test_data_migrations.py` +3 (1 skipped).
  - The D-17 note: `test_session_nested_save.py:144` is deleted, and "a full re-save loses nothing" is still carried by `current_value` and `account_number` (`:143`, `:145`).
- [ ] **Step 9: Commit,** staging by explicit path: `/opt/local/bin/git commit -m "Forms 4j Task 2: The retired debt classification, priority label and asset loan columns are dropped"`.

---

### Task 3: The five old above-median columns and the pass flag are dropped, with their reply keys

D§3.3; J1, 3H:816; R-7, R-11; D-1, D-3, D-4, D-15, D-16; PL-6, PL-9.

**Files:**
- Create: `backend/apps/eligibility/migrations/0008_drop_retired_means_test_columns.py`.
- Modify, backend:
  - `backend/apps/eligibility/models.py`:
    - `PASSES` with its comment, `:44-54`;
    - `passes_means_test`, `:74-83`;
    - the comment and the five fields, `:94-118`;
    - `passes_test = PASSES[outcome]`, `:223`;
    - `"passes_test": passes_test,`, `:260`;
    - `self.passes_means_test = passes_test`, `:270`;
  - `backend/apps/eligibility/services/means_test_calculator.py`: the docstring line `:56`, the default `:78`, the reply key `:103`;
  - `backend/apps/intake/views.py`: the docstring line `:334`, the summary `:416`;
  - `backend/apps/forms/registry.py:131-132` (`doc-fix` in `_above_median`'s docstring: delete the blank line `:131` and the sentence "Not above_median_calculated: …" `:132`, so no blank line is left before the closing quotes).
- Backend tests:
  - `backend/apps/eligibility/tests/test_migrations.py` (three new);
  - `test_means_outcome.py`, `test_means_test_calculator.py`, `test_cmi.py`, `test_household_means_test.py`;
  - `backend/apps/intake/tests/test_e2e_intake.py` (`:574`, `:630`) and `test_seed_demo_data.py:243`;
  - `backend/apps/forms/tests/test_filing_fee_forms.py:108`, `test_form_views.py:1496`, `test_means_hold.py:1573`, `test_registry.py:90-98,155-158`.
- Frontend:
  - `frontend/src/types/api.ts:954-957,1594`;
  - `frontend/src/test/mocks/handlers.ts:142` and `frontend/src/test/fixtures/session.ts:138`;
  - `frontend/src/hooks/__tests__/useDebouncedMeansTest.test.ts:11`;
  - `frontend/src/pages/__tests__/IntakeWizard.test.tsx:358-386,6450`;
  - `frontend/src/components/wizard/__tests__/MeansTestPreview.test.tsx`;
  - `frontend/src/context/__tests__/IntakeContext.test.tsx:39,273`;
  - `frontend/e2e/fixtures/personas.ts:457,746,918,1218,1479,1621,2007`.
- `carry`:
  - `eligibility/tests/test_migrations.py:65-72,98-115,142-236` (historical);
  - `audit/models.py:113` (a docstring example);
  - a stored row's old `calculation_details["passes_test"]`, until its next calculation.

**Interfaces:**
- Consumes: Task 1.
- Produces:
  - The replies J1 fixes (Built here). `MeansTestResult` and `SessionSummaryResponse.means_test` lose the key.
  - The migration's `dependencies = [("eligibility", "0007_meanstest_outcome_help_text"), ("audit", "0003_fix_user_agent_default")]`.
  - `COLUMNS` lists `MeansTest` / `means_tests` with `total_allowable_expenses`, `disposable_income`, `priority_debts_monthly`, `passes_above_median`, `above_median_calculated` and `passes_means_test`, in that order.
  - Operations: `RunPython(count, noop)`, then one `RemoveField("meanstest", …)` each, in `COLUMNS` order.
- **The docstring:**
  - as Global Constraints fixes it ("The docstring"), with six count rows; `count` is Global Constraints' function;
  - D-3's sentences with `<app> <previous>` = `eligibility 0007` and `<table>` = `means_tests`, noting that they don't apply to the nullable `passes_means_test`;
  - D-4's sentence verbatim: "Undoing it brings `passes_means_test` back empty on every row, so undoing eligibility `0005` afterwards refuses each one (`_no_result`). Below `0007`, restore the backup, or delete the `means_tests` rows first; the means test works them out again."

- [ ] **Step 0: Drift.** `/usr/bin/grep -rn -E 'passes_means_test|passes_test|"passes"|PASSES\b' backend/apps frontend/src frontend/e2e --include='*.py' --include='*.ts' --include='*.tsx' | /usr/bin/grep -v '/migrations/' | cut -d: -f1 | sort | uniq -c` gives at 9a0bc945:
  - backend: `audit/models.py` 1, `eligibility/models.py` 6, `means_test_calculator.py` 3, `test_cmi.py` 2, `test_household_means_test.py` 1, `test_means_outcome.py` 14, `test_means_test_calculator.py` 17, `eligibility/tests/test_migrations.py` 8, `test_filing_fee_forms.py` 1, `test_form_views.py` 1, `test_means_hold.py` 1, `test_registry.py` 1, `test_e2e_intake.py` 2, `test_seed_demo_data.py` 1, `intake/views.py` 2;
  - frontend: `personas.ts` 7, `MeansTestPreview.test.tsx` 15, `IntakeContext.test.tsx` 1, `useDebouncedMeansTest.test.ts` 1, `IntakeWizard.test.tsx` 2, `fixtures/session.ts` 1, `mocks/handlers.ts` 1, `types/api.ts` 2.

  Any other file stops the task.
- [ ] **Step 1: Write the failing tests.**
  - **`eligibility/tests/test_migrations.py`:**
    - Constants:
      - `BEFORE_COLUMN_DROP = [("eligibility", "0007_meanstest_outcome_help_text"), ("audit", "0003_fix_user_agent_default")]`;
      - `COLUMNS_DROPPED = [("eligibility", "0008_drop_retired_means_test_columns"), ("audit", "0003_fix_user_agent_default")]`;
      - `COLUMN_ACTION = "retired_column_dropped"`;
      - `MEANS_COLUMNS` = the six `means_tests.<column>` strings in `COLUMNS` order.
    - Helpers: `_column_log(apps)` filters the historical `AuditLog` by `action=COLUMN_ACTION, resource_type__in=MEANS_COLUMNS`, ordered by `pk`; `_clear_column_log(apps)` deletes the action's rows (D-1).
    - `_drop_and_undo_columns(migrate)`:
      1. `session, district = _session_and_district()`, plus a second session on `User.objects.create_user(username="filer2", password="pw")` and the same district.
      2. `apps = migrate(BEFORE_COLUMN_DROP)`; `_clear_column_log(apps)`.
      3. Historical `MeansTest` rows: one with `**VALUES` (`:107-115`) and `passes_means_test=True`; one with `calculated_cmi=Decimal("0")`, `median_income_threshold=Decimal("0")`, the five defaults and `passes_means_test=None`.
      4. `after = migrate(COLUMNS_DROPPED)`; six rows `[(c, {"count": 2}, None) for c in MEANS_COLUMNS]`; none of the six in `_columns()` (`:47-50`).
      5. `back = migrate(BEFORE_COLUMN_DROP)`; both rows read `Decimal("0")` × 3, `False` × 2 and `passes_means_test is None`, and `calculated_cmi` keeps `VALUES`' figure on the first row.
    - The tests:
      - `@pytest.mark.slow test_dropping_the_old_means_test_columns_counts_the_table_and_undoing_brings_back_empty_columns(migrate)`;
      - its twin `…_on_postgres`;
      - `test_the_means_test_keeps_no_pass_flag_or_old_above_median_figures()` (fast): `FieldDoesNotExist` for each of the six.
  - **Edited existing tests** (RED: each still expects the key):
    - `test_the_calculate_reply_carries_the_outcome_and_no_sentence` (`test_means_outcome.py:183`): drop `"passes_means_test"` from the exact set, which then pins its absence;
    - `test_the_session_summary_carries_the_outcome` (`:197`): `assert response.data["means_test"] == {"outcome": "cannot_work_out"}`.
- [ ] **Step 2: Run them red.**
  - `pt.sh apps/eligibility/tests/test_migrations.py apps/eligibility/tests/test_means_outcome.py --ds=config.settings.test -q`. Expected:
    - the two migration tests fail (`NodeNotFoundError`, and the field exists);
    - the two edited tests fail on the extra key;
    - the twin is skipped.
  - `ppt.sh "apps/eligibility/tests/test_migrations.py::test_dropping_the_old_means_test_columns_counts_the_table_and_undoing_brings_back_empty_columns_on_postgres" -rs`: failed, not skipped.
- [ ] **Step 3: The model, the calculator and the views.**
  - `delete-symbol` each span in Files.
  - Delete the calculator's `"passes_means_test": None,` default at `:78` (left in, every calculate raises `FieldError`), the reply key at `:103` and the docstring line at `:56`.
  - The summary becomes `summary_data["means_test"] = {"outcome": session.means_test.outcome}`; delete `views.py:334`.
  - The `registry.py:131-132` `doc-fix` (both lines).
  - The autodetector for `eligibility`: six `RemoveField`s.
- [ ] **Step 4: The migration;** then `--check` and `--plan`.
- [ ] **Step 5: The backend tests,** each assertion judged by its own test's outcome:
  - **Beside an outcome assertion, drop the passes half:**
    - `test_means_outcome.py:80`, `:92`, `:105`, `:135`, `:274`, `:276`, `:292`, `:300`, `:308`, `:320`;
    - `test_household_means_test.py:164`;
    - `test_means_test_calculator.py:750`, `:758`.
  - **Alone (18 assertions): `repoint` to the outcome that test works out, or delete the line where the test already asserts that outcome on the same result.** Every session here carries Form 101 line 16 `consumer` with both military answers No (`test_means_test_calculator.py`'s `session` fixture at `:117`, or `answer_household`), so a True is `at_or_below_median`. Find each by its test (Tasks 1 and 2 shift the 9a0bc945 lines):
    - **repoint** `…["passes_means_test"] is True` → `…["outcome"] == "at_or_below_median"`:
      - `test_cmi.py`: `test_a_filer_who_typed_zero_income_has_a_cmi_of_zero` (`:86`) and `test_a_filer_living_on_social_security_alone_has_a_cmi_of_zero_not_a_refusal` (`:97`);
      - `test_means_test_calculator.py`: `test_below_median_single_no_dependents` (`:192`), `test_a_spouse_at_home_counts_in_the_household` (`:214`), `test_two_children_at_home_make_a_household_of_three` (`:233`), `test_fractional_cent_cmi_rounds_before_the_median_comparison` (`:372`), `test_recalculation_updates_existing_means_test`'s `result1` (`:555`) and `test_cmi_adds_every_source_the_filer_gave` (`:645`);
      - `test_e2e_intake.py`: `test_calculate_means_test_below_median` (`:574`, `result["outcome"]`).
    - **delete** (the outcome is asserted beside it):
      - `test_means_test_calculator.py`: `test_above_median_single_filer_is_cannot_work_out_until_the_122a2_answers_exist` (`:259`; `:258`), `test_a_spouse_living_apart_isnt_counted_but_children_at_home_are` (`:311`; `:310`), `test_filer_exactly_at_median_passes_and_is_told_at_or_below_the_median` (`:336`; `:338`), `test_one_cent_over_median_is_above_median` (`:354`; `:353`), `test_no_income_gets_a_fee_waiver_verdict_from_the_means_test` (`:433`; `:436`), `test_recalculation_updates_existing_means_test`'s `result2` (`:566`; `:565`), `test_high_monthly_income_is_above_median_after_annualization` (`:668`; `:667`), `test_a_stored_household_size_of_4_is_no_longer_read` (`:706`; `:705`) and `test_above_median_full_flow` (`:817`; `:816`).
    - A repointed assertion that fails names a different outcome: stop and report it, never change the expected outcome to match.
  - `test_e2e_intake.py:630`: `== {"outcome": "at_or_below_median"}`.
  - **The parameters:** drop `passes` from the parametrize at `test_means_outcome.py:108-114` and `:282-285`, with their callbacks.
  - **D-15 renames (PL-9):**
    - `:78` → `test_a_filer_at_or_below_the_median_is_told_so`;
    - `:115` → `test_a_worked_out_result_is_the_comparisons`;
    - `:269` → `test_a_business_filer_above_the_median_is_not_consumer`;
    - `:286` → `test_a_veteran_is_exempt_and_a_military_exclusion_says_the_test_does_not_apply_now`.
  - **The current-model creates:** drop `passes_means_test=`, `above_median_calculated=` and the `above_median_flag` parameter at `test_means_outcome.py:211`, `test_filing_fee_forms.py:108`, `test_form_views.py:1496`, `test_means_hold.py:1573` and `test_registry.py:90-98`.
  - Delete `test_registry.py::test_122a2_ignores_the_sticky_above_median_flag` (`:155-158`); the column can't exist.
  - Delete `test_seed_demo_data.py:243` (`:242` keeps the outcome).
- [ ] **Step 6: The frontend (R-11).**
  - **Types first**, so tsc lists every leftover:
    - `types/api.ts:957`: delete `passes_means_test: boolean | null;`;
    - `:954-955`: the comment becomes "The words come from `outcome` (see utils/meansOutcome.ts)";
    - `:1594`: delete `passes: boolean | null;`.
  - **tsc (app)** red, listing the typed leftovers; ledger them.
  - **Mocks:** delete the key at `handlers.ts:142`, `fixtures/session.ts:138`, `useDebouncedMeansTest.test.ts:11` and `IntakeWizard.test.tsx:6450`.
  - **`MeansTestPreview.test.tsx` (PL-6):**
    - delete every `passes_means_test` key: the helper default `:49`, `:126`, `:162`, `:229`, `:265`, `:279`, `:293`, `:305`;
    - `:189`: `it.each<[MeansOutcome, boolean | null, string[]]>` → `it.each<[MeansOutcome, string[]]>`, its rows losing the middle item and its callback `(outcome, sentences)`;
    - `:237` and `:251`: `it.each<[MeansOutcome, boolean | null]>` → `it.each<[MeansOutcome]>`, rows `[outcome]`, callback `(outcome)`;
    - the older-server test (`:312-317`) becomes `openPreviewWith({})`. D-16 verified: the default at `:44-55` has no `outcome`;
    - delete the C8.1 test (`:319-330`);
    - `/usr/bin/grep -c passes frontend/src/components/wizard/__tests__/MeansTestPreview.test.tsx` prints **0**.
  - **`IntakeContext.test.tsx`:** `:39` renders `String(meansTestResult.outcome)`, and `:273` expects `'at_or_below_median'` (the handlers' outcome).
  - **`IntakeWizard.test.tsx:358-386` (D-15, D-16):**
    - rows `['at_or_below_median'], ['presumption'], ['cannot_work_out']`;
    - title `'opens the filing-fee page after Complete whatever the means test returns (%s)'`;
    - callback `(outcome)`;
    - `cmi: outcome === 'at_or_below_median' ? 1000 : 9000`;
    - no `passes_means_test`.
  - **`personas.ts`:** delete `expected: { passes_means_test: boolean };` (`:457`) and its six values. Nothing reads `expected`.
- [ ] **Step 7: Green runs, the grep and the mutation.**
  - `pt.sh apps/eligibility --ds=config.settings.test -q` (the whole app, no `-m`).
  - `pt.sh` on `apps/forms/tests/test_registry.py`, `test_means_hold.py`, `test_filing_fee_forms.py`, `test_form_views.py`, `apps/intake/tests/test_e2e_intake.py` and `test_seed_demo_data.py`.
  - `ppt.sh apps/eligibility/tests/test_migrations.py -rs`.
  - `check`, `--check`.
  - vitest on `MeansTestPreview.test.tsx`, `IntakeContext.test.tsx`, `useDebouncedMeansTest.test.ts` and `IntakeWizard.test.tsx`.
  - Both tsc projects.
  - eslint and prettier on every touched frontend file and on `personas.ts`.
  - The Step 0 grep, re-run, prints only `eligibility/tests/test_migrations.py`'s historical lines and `audit/models.py:113`.
  - `mutate` restore `"passes_means_test": None,` in the calculator's defaults => `test_the_calculate_reply_carries_the_outcome_and_no_sentence` and the calculator cases raise `FieldError`. Revert and re-run.
- [ ] **Step 8: Pre-commit checks.**
  - ruff on every touched `.py` file.
  - The count table: `eligibility/tests/test_migrations.py` +3 (1 skipped); `test_registry.py` −1; `MeansTestPreview.test.tsx` −1 (vitest); every rename 0.
- [ ] **Step 9: Commit,** by explicit path: `/opt/local/bin/git commit -m "Forms 4j Task 3: The five old above-median columns and the pass flag are dropped, with their reply keys"`.

---

### Task 4: The form data column, blank since step 1, is dropped

D§3.4; J1, 3H:332; D-1, D-3; PL-2.

**Files:**
- Create:
  - `backend/apps/forms/migrations/0014_drop_generatedform_form_data.py`;
  - `backend/apps/forms/tests/test_form_data_drop_migration.py`.
- Modify: `backend/apps/forms/models.py`: the comment and the field above `field_values` (the two comment lines "# Blank since forms step 1 (DIG-124): …" and `form_data = models.JSONField(…)`, with the blank line that only separated them; cited by text, D-11; at 9a0bc945 the comment is `:65-66` and the field `:67`).
- Tests: `backend/apps/forms/tests/test_form_views.py::TestFieldValuesStayPrivate::test_full_ssn_is_encrypted_at_rest` (`:1734-1745`). `:1730`'s `"form_data" not in body` stays.

**Interfaces:**
- Consumes: Task 1.
- Produces:
  - `GeneratedForm` has no `form_data`.
  - The migration's `dependencies = [("forms", "0013_form_103a"), ("audit", "0003_fix_user_agent_default")]`.
  - `COLUMNS = (("GeneratedForm", "generated_forms", "form_data"),)`.
  - Operations: `RunPython(count, noop)`, then `RemoveField("generatedform", "form_data")`.
- **The docstring:** as Global Constraints fixes it ("The docstring"), with the one count row, plus: forms `0006` blanked every row before this. `<app> <previous>` = `forms 0013`; `<table>` = `generated_forms`. `count` is Global Constraints' function.

- [ ] **Step 0: Drift.** `/usr/bin/grep -rn 'form_data' backend/apps --include='*.py' | /usr/bin/grep -v '/migrations/'` shows `forms/models.py`, `test_form_views.py:1730,1739-1745`, and no other reader.
- [ ] **Step 1: Write the failing tests.**
  - **`test_form_data_drop_migration.py`:**
    - Copy the `migrate` fixture from `test_filed_on_0624_migration.py:33-49`, and `ON_POSTGRES` from `test_data_migrations.py:433-436`.
    - Constants:
      - `BEFORE = [("forms", "0013_form_103a"), ("audit", "0003_fix_user_agent_default")]`;
      - `AFTER = [("forms", "0014_drop_generatedform_form_data"), ("audit", "0003_fix_user_agent_default")]`;
      - `ACTION = "retired_column_dropped"`.
    - `_district()` (current model).
    - `_row(apps, district, n, form_data)`: a user `f"filer{n}"` and session each, and a historical `GeneratedForm(form_type="form_121", status="generated", field_values="", form_data=form_data)`.
    - `_drop_and_undo(migrate)`:
      1. `apps = migrate(BEFORE)`; clear the action (D-1).
      2. Plant `_row(…, 1, {"Debtor1a.SSNum": "Demo"})` and `_row(…, 2, {})`.
      3. `after = migrate(AFTER)`; rows filtered by the action and `resource_type="generated_forms.form_data"` equal `[("generated_forms.form_data", {"count": 2}, None)]`; `"Demo"` is in no row's `json.dumps(r.details)`; the column is gone.
      4. `back = migrate(BEFORE)`; both rows read `form_data == {}`.
    - The tests:
      - `@pytest.mark.slow test_dropping_form_data_counts_the_forms_and_undoing_brings_back_empty_json(migrate)`;
      - its twin `…_on_postgres`;
      - `test_a_generated_form_has_no_form_data()` (fast): `FieldDoesNotExist`.
  - **`repoint test_full_ssn_is_encrypted_at_rest`:** select `field_values` only, keep both SSN assertions, and assert `"form_data" not in {c.name for c in connection.introspection.get_table_description(cursor, "generated_forms")}`. RED: the column is still listed.
- [ ] **Step 2: Run them red.**
  - `pt.sh apps/forms/tests/test_form_data_drop_migration.py "apps/forms/tests/test_form_views.py::TestFieldValuesStayPrivate" --ds=config.settings.test -q`: the slow, fast and repointed tests fail, and the twin is skipped.
  - `ppt.sh apps/forms/tests/test_form_data_drop_migration.py -rs`: the twin failed, not skipped.
- [ ] **Step 3: The model.** `delete-symbol forms/models.py::form_data` (the field and its two comment lines above it, as Files names them). The autodetector for `forms`: one `RemoveField`.
- [ ] **Step 4: The migration;** then `--check` and `--plan`.
- [ ] **Step 5: Green runs.**
  - `pt.sh apps/forms/tests/test_form_data_drop_migration.py apps/forms/tests/test_filed_on_0624_migration.py apps/forms/tests/test_filed_before_means_test_migration.py "apps/forms/tests/test_form_views.py::TestFieldValuesStayPrivate" --ds=config.settings.test -q`, with no `-m`.
  - `ppt.sh apps/forms/tests/test_form_data_drop_migration.py -rs`: the twin passed.
  - `check`, `--check`.
- [ ] **Step 6: Pre-commit checks.** ruff; the count table: `test_form_data_drop_migration.py` 0 → 3 (1 skipped).
- [ ] **Step 7: Commit,** by explicit path: `/opt/local/bin/git commit -m "Forms 4j Task 4: The form data column, blank since step 1, is dropped"`. Then the controller runs **`4j-mid`** ("Gates").

---

### Task 5: Unread rules and predicates are deleted, and Form 121's no-SSN box is unbound

D§4; DIG-224, DIG-225, S:642, S:1377; R-12 to R-17; D-5, D-13, D-14; PL-1. R-12's fold is in DIG-224's own fix direction (read in Plane, 2026-12-09): "Move the _line11 body into _line12b_annualized_cmi and delete the stale comment."

**Files:**
- Modify:
  - `backend/apps/forms/services/derivations.py`:
    - `_has_ssn` `:90-94`;
    - `_line11_annualized_income` `:590-592`, folded into `_line12b_annualized_cmi` `:595-596`;
    - the tuple rows `("rents_yes", …)` `:1450` and `("credit_counseling_exigent", …)` `:1453`;
    - `"chapter"` `:1699`, `"debtor_type"` `:1700`, `"no_ssn_check"` `:1703`, `"joint_filer_name"` `:1711`;
  - `data/forms/schemas/form_121.json`: the object `:91-110` (`"pdf_field": "Check Box1"` at `:92`).
- Tests, all under `backend/apps/forms/tests/`:
  - `test_derivations.py` (the tests `test_chapter_constant` and `test_debtor_type_individual` deleted, at 9a0bc945 `:94-95` and `:98-99`; plus the guard);
  - `test_form_121_schema.py` (`:69-95`);
  - `test_checks.py` (`:74-81`, `:108-112`, `:136-141`);
  - `test_fill_resolver.py` (`:447-454`);
  - `test_petition_derivations.py` (`:251`, `:253`);
  - `test_oracle_tier2.py` (`:37`, `:43`).
- `carry`:
  - the rule `credit_counseling_exigent` in `ANSWER_BOX_RULES` (`:1381`);
  - `_full_name` (`:80-85`);
  - `form_121.unbound.json:29`, `form_121.audit.json`, `schedule_e_f.audit.json` and `verification.json` (R-14, D-14).

**Interfaces:**
- Consumes: Task 4.
- Produces:
  - `DERIVATIONS` lacks `chapter`, `debtor_type`, `no_ssn_check` and `joint_filer_name`; `PREDICATES` lacks `petition_rents_yes` and `petition_credit_counseling_exigent`; `_has_ssn` and `_line11_annualized_income` are gone.
  - `_line12b_annualized_cmi(session) -> str` returns `_fmt(Decimal(_cmi(session)) * Decimal("12"))`.
  - Form 121 has no `Check Box1` binding.
  - `ASSERTED_CASES = 2332`, `CASES_OUTSIDE_PART_2 = 2063`.

- [ ] **Step 0: Drift.**
  - `/usr/bin/grep -rn -E '"(chapter|debtor_type|no_ssn_check|joint_filer_name)"|_has_ssn|_line11_annualized_income|petition_rents_yes|petition_credit_counseling_exigent' backend/apps data/forms/schemas --include='*.py' --include='*.json'` shows only the Files' lines and `list_of_creditors.json:29`, whose `"pdf_field": "chapter"` is a constant and stays.
  - Ledger `len(CASES)` (2333) and both constants (D-13).
- [ ] **Step 1: Write the failing tests.**
  - **The guard,** in `test_derivations.py`. Import `PREDICATES` and `django.conf.settings`.
    ```python
    def _schema_reads():
        rules, predicates = set(), set()
        def walk(node):
            if isinstance(node, dict):
                if isinstance(node.get("rule"), str): rules.add(node["rule"])
                if isinstance(node.get("conditional_on"), str): predicates.add(node["conditional_on"])
                for v in node.values(): walk(v)
            elif isinstance(node, list):
                for v in node: walk(v)
        for path in sorted(Path(settings.FORM_SCHEMAS_DIRECTORY).glob("*.json")):
            if not path.name.endswith(".limits.json"):
                walk(json.loads(path.read_text()))
        return rules, predicates

    def test_every_registered_rule_and_predicate_is_read_by_a_form():
        rules, predicates = _schema_reads()
        assert (set(DERIVATIONS) - rules, set(PREDICATES) - predicates) == (set(), set())
    ```
  - **`test_form_121_schema.py:69-95`'s two tests become one,** `test_form_121_never_says_the_filer_has_no_social_security_number(self, session)`:
    - no field of `load_schema("form_121")` has `pdf_field == "Check Box1"`;
    - with the `DebtorInfo` of `:80-93` (`ssn=""`), `"Check Box1" not in resolve(load_schema("form_121"), session)`;
    - `"no_ssn_check" not in DERIVATIONS`.

    RED while bound: `ssn=""` ticks it.
  - **Tier 2:** set `ASSERTED_CASES = 2332` and `CASES_OUTSIDE_PART_2 = 2063`. Append to `:37`'s comment: "- 1 (4j Task 5): Form 121's Check Box1 (derived:no_ssn_check, a moved-here case) goes with its binding, 2333 - 1 = 2332." RED: `len(CASES)` is 2333.
- [ ] **Step 2: Run them red.** `pt.sh apps/forms/tests/test_derivations.py apps/forms/tests/test_form_121_schema.py apps/forms/tests/test_oracle_tier2.py --ds=config.settings.test -q`. Expected:
  - the guard fails with exactly `({'chapter', 'debtor_type', 'joint_filer_name'}, {'petition_rents_yes', 'petition_credit_counseling_exigent'})`;
  - the form 121 test fails on the binding;
  - `test_tier2_coverage_changes_only_on_purpose` fails (`len(CASES)` is still 2333);
  - `test_part_2_coverage_is_counted_from_the_schema` stays **green**: 2332 = 2063 + 269, since Form 121's case is outside Form 107 lines 13-28.

  Ledger the guard's output verbatim (D-13).
- [ ] **Step 3: `unbind form_121:Check Box1`.** Delete the object `:91-110`, keeping the JSON valid. Run the guard again: `no_ssn_check` joins the rules' set. Ledger it.
- [ ] **Step 4: `delete-symbol`.**
  - Delete the four `DERIVATIONS` entries, `_has_ssn` and the two tuple rows.
  - Fold `_line11` into `_line12b` as the Interfaces fix it.
- [ ] **Step 5: The repoints.**
  - `test_checks.py`: `_field(d, "Check Box1")` → `_field(d, "Check Box3")` at `:76`, `:109` and `:139`, and `:111`'s message names `'Check Box3'`. `Check Box3` is bound `{"true": "/On"}` at `form_121.json:146`.
  - `test_fill_resolver.py::test_legal_review_field_not_filled_without_answer`:
    - `rule="chapter"` → `rule="district_name"`;
    - add, in the same test, the contrast: the same field with `legal_review=False` resolves `"N.D. Ill."` (the fixture, `:33-39`), so the test can't pass vacuously.
  - `test_petition_derivations.py`: delete the pairs at `:251` and `:253`.
  - Delete `test_derivations.py::test_chapter_constant` and `::test_debtor_type_individual` (at 9a0bc945 `:94-95` and `:98-99`), each with the two blank lines that follow it.
- [ ] **Step 6: Green runs, and D-13's record.**
  - `pt.sh` by path:
    - `apps/forms/tests/test_derivations.py`, `test_petition_derivations.py`, `test_fill_resolver.py`, `test_checks.py`, `test_form_121_schema.py`;
    - `test_rule_fixes.py`;
    - `test_form_101_schema.py` (it pins `ANSWER_BOX_RULES`);
    - `test_oracle_tier1.py`, `test_oracle_tier2.py`, `test_oracle_tier3.py`.
  - `check`.
  - Ledger `len(CASES)` (2332) and both constants after.
  - `mutate` add `"demo_unread": lambda s: "",` to `DERIVATIONS` => the guard red, naming `{'demo_unread'}` in the rules' half. Revert and re-run.
  - `mutate` add `"demo_unread_predicate": lambda s: False,` to the `PREDICATES` dict literal (`derivations.py:2163`) => the guard red, naming `{'demo_unread_predicate'}` in the predicates' half. Revert and re-run.
- [ ] **Step 7: Pre-commit checks.**
  - ruff on the touched `.py` files.
  - `$J/venv-mac/bin/python -I -m json.tool data/forms/schemas/form_121.json > /dev/null` exits 0.
  - **The count table (PL-1):** `test_derivations.py` −2 +1; `test_form_121_schema.py` −1; `test_oracle_tier1.py` −1 (`[form_121:Check Box1:true]`); `test_oracle_tier2.py` −1 (`[form_121:Check Box1:derived:no_ssn_check]`). The task's total is −4.
- [ ] **Step 8: Commit,** by explicit path: `/opt/local/bin/git commit -m "Forms 4j Task 5: Unread rules and predicates are deleted, and Form 121's no-SSN box is unbound"`.

---

### Task 6: The household questions use the No-then-Yes block and tell screen readers what is unanswered

D§5; J2, B4, DIG-445, DIG-446; R-18 to R-21; D-9, D-18, D-22; PL-8, PL-11, PL-12.

**Files:**
- Rename: `frontend/src/components/wizard/steps/YesNoQuestion.tsx` → `YesNoField.tsx` (`git mv`).
- Modify:
  - `frontend/src/components/wizard/steps/HouseholdList.tsx` (`:12-21` imports, `:87`, `:141-167`);
  - `frontend/src/components/wizard/YesNoThenDetails.tsx` (`:53`, `:83`);
  - `frontend/src/components/wizard/steps/IncomeInfoStep.tsx` (`:750`, `:775`);
  - `frontend/src/components/wizard/steps/DebtorInfoStep.tsx:154`;
  - `frontend/src/constants/copy.ts` (after `:871`, `:881` and `:886`);
  - the four imports `steps/assets/AssetRowFields.tsx:57`, `steps/CodebtorsStep.tsx:36`, `steps/ContractsStep.tsx:36` and `steps/DebtsStep.tsx:88`.
- Tests:
  - `frontend/src/components/wizard/__tests__/YesNoThenDetails.test.tsx` (+1);
  - `frontend/src/components/wizard/steps/__tests__/IncomeInfoStep.test.tsx` (+4);
  - `frontend/src/test/accessibility.test.tsx` (+1);
  - `frontend/src/test/reading-level.test.ts` (+2, no edit; PL-12).
- `frozen`: the source of `YesNoThenDetails`' callers.

**Interfaces:**
- Consumes: nothing from Tasks 1-5.
- Produces:
  - `YesNoThenDetails`' props are unchanged. While `unanswered`, its note has `id={`${name}-unanswered`}`, and its fieldset has `aria-describedby={unanswered ? `${name}-unanswered` : undefined}`: `YesNoGroup`'s convention, `IncomeInfoStep.tsx:223-228`.
  - `YesNoField` is imported from `./YesNoField` (or `../YesNoField`), with its markup unchanged. Its docstring reads: "A yes/no question for answers stored as "yes" or "no", Yes first, nothing checked until the filer answers."
  - The four constants, byte for byte:
    - `HOUSEHOLD_TITLE = 'People in your home, and people you support'`, after `HOUSEHOLD_NO_NAMES` (`:880-881`) and above `:883`'s `// DRAFT: counsel C-3`;
    - `LIVES_WITH_YOU_QUESTION = 'Lives with you?'` and `CLAIMED_OR_SUPPORTED_QUESTION = 'Claimed on your tax return, or supported by you?'`, after `NO_ONE_ELSE` (`:886`);
    - `COUNTY_NOT_CHOSEN = 'Please choose your county'`, after `COUNTY_OUTSIDE_DISTRICT` (`:870-871`).

    No new constant sits directly under a `// DRAFT:` line, and none gets a mark.

- [ ] **Step 0: Drift and the importers' queries (D-9).**
  - `/usr/bin/grep -rn "YesNoQuestion'" frontend/src` shows five importers: `HouseholdList` (`YesNoQuestion`) and the four `YesNoField` lines.
  - `/usr/bin/grep -rn 'unanswered=' frontend/src --include='*.tsx' | /usr/bin/grep -v __tests__` shows PL-8's nine `YesNoThenDetails` sites, plus `LastFewYears1Step.tsx:579` (a pass-through) and `HouseholdList`'s three.
  - `/usr/bin/grep -n -E "getByRole\('group', \{ name|getByLabelText|toHaveAccessibleDescription|aria-describedby"` over the importers' test files:
    - `YesNoThenDetails.test.tsx`, `AssetsStep.test.tsx`, `CodebtorsStep.test.tsx`, `ContractsStep.test.tsx`, `DebtsStep.test.tsx`, `LastFewYears1Step.test.tsx`, `LastFewYears2Step.test.tsx`;
    - `petition/__tests__/{DebtNatureQuestion,HazardQuestion,PetitionQuestions,RentQuestion,ReviewQuestions}.test.tsx`;
    - `scheduleI/__tests__/LineQuestion.test.tsx`, `pages/__tests__/MeansTestPage.test.tsx`, `pages/meansTest/__tests__/Line43.test.tsx`.

    List each exact-description assertion in the report.
- [ ] **Step 1: Write the failing tests** (vitest titles as given).
  - **`YesNoThenDetails.test.tsx`:** `'an unanswered question's note describes its group until it is answered'`. With `unanswered`, `getByRole('group', { name: <question> })` has accessible description `NOT_ANSWERED_YET`; re-rendered without it, the description is `''`. RED: no description.
  - **`IncomeInfoStep.test.tsx`,** with the file's `renderStep(… { rows })`, `person(…)`, `pick` and `lastRows`:
    1. `'the household questions offer No before Yes and mark nothing required'`:
       - the `lives_with_you_0` radios' values in DOM order are `['no', 'yes']`;
       - that group holds no `[aria-label="required"]`;
       - no radio has `aria-required`.

       RED: Yes first.
    2. `'a household answer saved as a boolean shows and saves as a boolean'`:
       - a row `{lives_with_you: false, claimed_or_supported: true}` checks `lives_with_you_0` `no` and `claimed_or_supported_0` `yes`;
       - `pick('lives_with_you_0', 'yes')` gives `lastRows()[0].lives_with_you === true`, the boolean, never `'yes'`.
    3. `'an unanswered household question tells a screen reader it is not answered'`: a touched row with `claimed_or_supported: null` → the group named `CLAIMED_OR_SUPPORTED_QUESTION` has description `NOT_ANSWERED_YET`. RED: no description.
    4. `'the married-not-filing question tells a screen reader until it is answered'`:
       - after `pick('marital_status', 'not_filing')`, the group named `MARRIED_NOT_FILING` has a description containing "Not answered yet";
       - after `pick('spouse_household', 'married_together')`, it doesn't.

       RED.
  - **`accessibility.test.tsx`:** `'HouseholdList with an unanswered spouse row has no violations'`: one row whose relationship is `spouse` and whose other answers are null (its relationship makes it touched, and the spouse question's `unanswered` is ungated) → `toHaveNoViolations()`.
    - Imports: `{ HouseholdList }` from `'../components/wizard/steps/HouseholdList'` and `{ newHouseholdMember }` from `'../utils/householdRows'`.
    - Render `<HouseholdList rows={[newHouseholdMember({ relationship: 'spouse' })]} onRowsChange={() => {}} noOneElse={false} onNoOneElseChange={() => {}} ageErrors={{}} followedKey={null} onFollowedKeyChange={() => {}} />` (its seven props, `HouseholdList.tsx:26-38`).
- [ ] **Step 2: Run them red.** vitest on the three files. Expected: tests 1, 3 and 4 of the Income step and the `YesNoThenDetails` test fail as named. Test 2 and the axe test may pass today; their red is Step 8's first and second mutations (controller ruling on fix-log M-2).
- [ ] **Step 3: `move-copy` × 4,** in this order:
  - `HouseholdList.tsx:87`'s heading → `{HOUSEHOLD_TITLE}`;
  - `:142` → `LIVES_WITH_YOU_QUESTION`;
  - `:150` → `CLAIMED_OR_SUPPORTED_QUESTION`;
  - `DebtorInfoStep.tsx:154`'s literal → `COUNTY_NOT_CHOSEN`.

  `IntakeWizard.test.tsx:4861`'s `stringContaining('Please choose your county')` still holds.
- [ ] **Step 4: `YesNoThenDetails` and the marriage note.**
  - `YesNoThenDetails.tsx`: `:53`'s fieldset gains the `aria-describedby`, and `:83`'s note gains the `id`.
  - `IncomeInfoStep.tsx:750`'s `not_filing` fieldset gains `aria-describedby={!formData.marital_status ? 'spouse_household-unanswered' : undefined}`, and `:775`'s note gains `id="spouse_household-unanswered"`. The id is free: the radios at `:752-765` are bare inputs, and the only `-unanswered` id is `YesNoGroup`'s template.
- [ ] **Step 5: `HouseholdList`.**
  - Imports: replace `import { YesNoQuestion } from './YesNoQuestion';` (`:21`) with `import { YesNoThenDetails } from '../YesNoThenDetails';`, and add `YesNo` to the `types/api` type import (`:23`). Step 3's three constants join the `copy` import (`:13-20`). tsc confirms all three.
  - A local `const asYesNo = (answer: boolean | null | undefined): YesNo | null => (answer == null ? null : answer ? 'yes' : 'no');` (R-18).
  - Each `YesNoQuestion` becomes:
    ```tsx
    <YesNoThenDetails question={LIVES_WITH_YOU_QUESTION} name={`lives_with_you_${index}`}
      value={asYesNo(row.lives_with_you)} onChange={(next) => answerLivesWithYou(index, next === 'yes')}
      unanswered={touched && row.lives_with_you == null} required={false} />
    ```
  - The same goes for `claimed_or_supported_${index}`, and for `spouse_is_dependent_${index}` (`SPOUSE_DEPENDENT_QUESTION`, its ungated `unanswered` kept as it is).
  - The spouse glossary `<p>` stays a sibling after the block (R-21).
  - `NOT_ANSWERED_YET` stays imported: `FormSelect` and `FormField` use it.
  - Stored types, the wire format, `utils/householdRows.ts` and the personas stay boolean. Names and values are unchanged, so `wizard.page.ts:189-208` holds.
- [ ] **Step 6: Retire `YesNoQuestion`.**
  - `/opt/local/bin/git mv frontend/src/components/wizard/steps/YesNoQuestion.tsx frontend/src/components/wizard/steps/YesNoField.tsx`.
  - Delete `YesNoQuestion`, its props and the now-unused `NOT_ANSWERED_YET` import. Apply the `YesNoField` docstring `doc-fix`.
  - Change the four import specifiers.
  - `/usr/bin/grep -rn YesNoQuestion frontend/src frontend/e2e` prints nothing.
- [ ] **Step 7: Green runs.**
  - vitest:
    - `YesNoThenDetails.test.tsx`, `IncomeInfoStep.test.tsx`, `IntakeWizard.test.tsx`, `accessibility.test.tsx`, `reading-level.test.ts`, `DebtorInfoStep.test.tsx`;
    - the `YesNoField` importers' tests (`AssetsStep`, `CodebtorsStep`, `ContractsStep`, `DebtsStep`);
    - every `YesNoThenDetails` importer's tests (Step 0's list);
    - the 12 `frontend/src/test/upl-*-copy.test.ts`.
  - An exact-description assertion from Step 0 that now meets "Not answered yet" is updated in its test and named in the report (R-20).
  - Backend, by path, the 14 tests that open `copy.ts`: `pt.sh` on
    - `apps/eligibility/tests/test_means_copy.py`;
    - `apps/forms/tests/test_guide_layout_facts.py`;
    - `apps/intake/tests/test_affairs_frontend_copy.py`, `test_asset_gaps.py`, `test_claim_gaps.py`, `test_claims_builders.py`, `test_exemption_copy.py`, `test_fee_copy.py`, `test_intention_frontend_copy.py`, `test_means_test_copy.py`, `test_petition_frontend_copy.py`, `test_review_frontend_copy.py`, `test_schedule_i_frontend_copy.py`, `test_step_12_counsel_marks.py`.

    Locate each with `/usr/bin/find backend/apps -name <file>`.
  - Both tsc projects; eslint and prettier on every touched file.
- [ ] **Step 8: Mutation.** `mutate` `onChange={(next) => answerLivesWithYou(index, next === 'yes')}` → `…(index, next as unknown as boolean)` => `'a household answer saved as a boolean shows and saves as a boolean'` red (`'yes'` emitted). Revert and re-run.
  - **Second mutation (the axe test; controller ruling on fix-log M-2).** `mutate` in `YesNoThenDetails.tsx`: give the "Not answered yet" note the fixed id `unanswered`, and point `aria-describedby` at that id => `'HouseholdList with an unanswered spouse row has no violations'` red. The spouse row's three unanswered notes then share one id that ARIA references, so axe should report `duplicate-id-aria`. Revert and re-run.
  - **If that mutation leaves the axe test green** (it depends on the installed axe-core's rules), try no other mutation. Delete the axe test, record the mutation's output and why in the report (Rule 13), and change Step 9's `accessibility.test.tsx` row to 0. The vitest total at `4j-head` is then **6488**, and the controller changes the gate's expected count to match.
- [ ] **Step 9: Pre-commit checks.** The count table, from `vitest list` at parent and commit: `YesNoThenDetails.test.tsx` +1, `IncomeInfoStep.test.tsx` +4, `accessibility.test.tsx` +1, `reading-level.test.ts` +2.
- [ ] **Step 10: Commit,** by explicit path, the renamed file included: `/opt/local/bin/git commit -m "Forms 4j Task 6: The household questions use the No-then-Yes block and tell screen readers what is unanswered"`. Then the controller runs **`4j-head`**.

---

### Task 7: CLAUDE.md, the security notes and the spec say what 4j dropped and fixed

D§6; DIG-215, DIG-426, DIG-428, DIG-539; R-22, R-23, R-24; D-7, D-8, D-14, D-19, D-20, D-21; PL-5, PL-7, PL-13.

**Files:**
- Modify:
  - `CLAUDE.md`;
  - `docs/security/data-protection.md:43,51` and `docs/REFERENCE_TABLES.md:53`;
  - the comments in `backend/apps/forms/models.py` (`field_values`' comment, "for a form filed before 3a2"), `backend/apps/intake/models.py:280-281,539-540`, `backend/apps/intake/serializers.py:1757` and `frontend/src/api/client.ts:634` (`generateAll`'s doc comment);
  - `docs/superpowers/specs/2026-11-18-forms-step4-design.md`: a block appended after 4i-iii's, before `:1461`'s `<!-- prettier-ignore-end -->`.
- `carry` (R-24):
  - the 3a2 spec §1 items 1 and 3 and `:253`;
  - the 3h spec's H27 table;
  - the personas spec;
  - `schedule_j.unbound.json`;
  - the heading "`field_values`, not `form_data`" (three cross-references);
  - `RepeatOverflow` (`:43`) and `FeeWaiverApplication` (`:78`) (R-23).

**Interfaces:** Consumes the ledger of Tasks 1-6 and both gates (D-21). Produces docs only.

- [ ] **Step 0: Drift.**
  - Re-run D-19's grep (Step 4) and the DIG-426 grep below, and ledger both before editing.
  - Confirm PL-5: `/usr/bin/grep -n -o 'Generate alone.' CLAUDE.md` prints `39:Generate alone.`, so nothing changes there.
- [ ] **Step 1: DIG-539's check.** Confirm in `derivations.py` that the five `schedule_j_*` amount rules (`schedule_j_electricity_heat_gas`, `_water_sewer_garbage`, `_phone_internet_cable`, `_life_insurance`, `_health_insurance`) print only above $0. Cite file:line in the report. If any prints at $0, drop the "6a–6d and 15a–15d" clause and report it.
- [ ] **Step 2: CLAUDE.md `doc-fix`es** (before → after; each `:line` is a 9a0bc945 line, the symbol rules):
  - **:27:**
    - "`equity`, `account_number`, `financial_institution` and `amount_owed` are off the API (the `amount_owed` column stays one release)" → "`equity`, `account_number` and `financial_institution` are off the API (`amount_owed` was dropped in 4j, intake `0057`)".
  - **:29:**
    - "an asset's `account_number` and `amount_owed` are off the API" → "an asset's `account_number` is off the API".
  - **:33:**
    - delete "Never read `above_median_calculated`: a row calculated before DIG-128 was fixed can still carry a stale True."
  - **:36:**
    - drop the five from "The `MeansTest` columns `calculated_cmi`, `median_income_threshold`, …, `calculation_details` and `outcome` are encrypted";
    - replace the sentence from "`passes_means_test` stays a plain nullable boolean for one release (`PASSES`: …" through "…and no screen picks its words from it." with "`passes_means_test` and the five old above-median columns were dropped in 4j (eligibility `0008`).";
    - the calculate reply becomes "`{cmi, median_income_threshold, family_size, details, means_test_id, outcome, tables_gap, open_on}`";
    - ", and nothing reads `is_priority`." → ". `is_priority` was dropped in 4j (intake `0057`)." (D-19).
  - **:34**, after "…four such rows beside forms `0010`'s (`form_101_filed_on_0624`).", add:
    - "4j's drops (districts `0016`, intake `0057`, eligibility `0008`, forms `0014`) write one row per dropped column, `action` `retired_column_dropped`, `resource_type` `<table>.<column>`, `details` `{"count": n}`, n being the table's rows: twelve more on a fresh database."
  - **:38:**
    - "nothing in them reads `District.filing_fee_chapter_7`" → "`District.filing_fee_chapter_7` was dropped in 4j (districts `0016`; its undo re-adds 338.00)".
  - **:39 (DIG-428):**
    - "(`apiFetchOnce`, never `withRetry`)" → "(`apiFetchOnce`: sent again once only after a 401 and a successful token refresh, never through `withRetry`)".
  - **:43:**
    - "`priority_classification` and `is_priority` stay in the table, unread, and set by nothing but their column defaults, until they drop a release after 3d is live." → "`priority_classification` and `is_priority` were dropped in 4j (intake `0057`).";
    - DIG-539: "(4–21, 122A-2 lines 19 and 21)" → "(lines 4–21, 6a–6d and 15a–15d included, and 122A-2 lines 19 and 21)";
    - "`check2x`" → "`check2a`–`check2g`" (`form_108.json`).
  - **:44:**
    - "`form_data` is blank; its column is dropped one release after this code is live." → "`form_data` was dropped in 4j (forms `0014`).";
    - DIG-428: "A form filed before forms step 3a2 holds" → "A form whose values were stored before forms step 3a2 holds".
  - **:77 and :89 (R-22):**
    - "it stays one release" → "it stays until after the first production deploy (owner J1, 4j)";
    - "their columns stay one release" → "their columns stay until after the first production deploy (owner J1, 4j)".
  - **:81:**
    - "`_full_name` and `_has_ssn` keep their own guards (a ticket in Plane)" → "`_full_name` and `_ssn_formatted` keep their own guards (DIG-534)".
  - **:152 (DIG-215):**
    - "GeneratedFormViewSet (generate, generate_all, download, mark_filed)" → "GeneratedFormViewSet (list, retrieve, packet, generate, generate_all, mark_pair_filed, regenerate, mark_downloaded, mark_filed, download)" (`forms/views.py:375`, `:405`, `:448`, `:482`, `:548`, `:631`, `:658`, `:675`, `:729`).
- [ ] **Step 3: DIG-426 (D-7, PL-7).**
  - The grep: `/usr/bin/grep -n -o -E '.{60}(an unfiled download|download of an unfiled form).{70}' CLAUDE.md docs/REFERENCE_TABLES.md`.
  - The two spellings take two replacements:
    - "an unfiled download" → "an unfiled download or the download of a filed form with no stored values";
    - "the download of an unfiled form" → "the download of an unfiled form or of a filed one with no stored values".
  - The verdicts:
    - :30, first list ("every caller of `_prepare` (Generate, Generate All, Regenerate, an unfiled download, Mark as Filed …"): **fix**;
    - :30, second ("an unfiled download and the download of a filed form with no stored values"): has it, leave;
    - :33, first ("the download of an unfiled form and the packet list of a completed intake work the means test out"): **fix**;
    - :33, second ("the download of an unfiled form or of a filed one with no stored values meet it"): has it, leave;
    - :34, (a) ("Generate, Regenerate and the download of an unfiled form through `_prepare`"): **fix**;
    - :34, (b) ("refuses whatever Complete would: Generate, Generate All, Regenerate, an unfiled download, …"): its own sentence ends "and the download of a filed form with no stored values does", so leave;
    - :34, (c) ("Generate All, Generate, Regenerate, an unfiled download and a completed intake's packet list work the means test out"): **fix**, as "…, an unfiled download, the download of a filed form with no stored values and a completed intake's packet list work the means test out";
    - :38: has it, leave;
    - `REFERENCE_TABLES.md:53` ("the download of an unfiled form,"): **fix** (path: `forms/views.py:747`).
  - The report names every hit as fixed or left, with the reason.
- [ ] **Step 4: The other docs and comments.**
  - `data-protection.md:43`: drop `` `amount_owed`, `` from the `AssetInfo` line.
  - `data-protection.md:51`: "- `MeansTest.calculated_cmi`, `median_income_threshold` and `outcome` - from 3h1 (the five old above-median columns and `passes_means_test` were dropped in 4j)".
  - `forms/models.py`: "for a form filed before 3a2" → "for a form whose values were stored before 3a2" (DIG-428).
  - `client.ts:634`: "Sent once, never retried" → "Sent once, and again only after a 401 and a successful token refresh (`apiFetchOnce`); never retried" (DIG-428). The comment names the function only, never a line range (`apiFetchOnce` spans `:214-275` at 9a0bc945).
  - `intake/serializers.py:1757`: "all 13 amounts" → "all 29 amounts" (`EXPENSE_FIELDS`, DIG-539).
  - `intake/models.py:280-281`: "…and stays for one release as the only record of what an earlier filer entered." → "…and stays until after the first production deploy (owner J1, 4j) as the only record of what an earlier filer entered." (D-20).
  - `intake/models.py:539-540`: "They stay in the table, encrypted, and no total reads them." → "They stay in the table, encrypted, until after the first production deploy (owner J1, 4j), and no total reads them." (D-20).
- [ ] **Step 5: The spec block (D-21, PL-13),** written from the ledger after `4j-head`, inside the spec's `prettier-ignore` region. Heading: `## Spec amendment, 4j (owner decisions J1-J4, 2026-12-09; dispositions D-1..D-23; as built)`. Numbered items, each citing "Authority: J… / R-n / D-n":
  1. S:816 as built: D§1's (a)-(e), with the superseded parts (4i-ii's and 4b's names, DIG-613, DIG-288 and DIG-519 Done);
  2. S:46 = J1's twelve, with the kept four and step 5's two;
  3. the audit rows and the reverses (B14's 338.00), and D-3's undo order;
  4. S:642: `Check Box1` unbound, DIG-225's path gone, DIG-613 filed. `form_121.unbound.json:29`'s reason is stale, and DIG-613 holds the real one (D-14);
  5. B4: `required={false}` (J2); DIG-445 inside `YesNoThenDetails` at PL-8's nine sites; DIG-446's four strings;
  6. 3H:55 and 3H:816 done, except the retired expense columns (J1);
  7. the CLAUDE.md re-read: `RepeatOverflow` and `FeeWaiverApplication` kept as history (R-23); PL-5;
  8. the counts as built, from the gates: tier 2 at 2332/2063, backend, skipped, Postgres and vitest, with PL-1's correction of D-5;
  9. J3's tickets fixed here, D-8's two left open, and the sweep's scope (35 tickets, verified after merge).
- [ ] **Step 6: The closing grep (D-19).**
  - For each of the twelve names (`consumer_business_classification`, `filing_fee_chapter_7`, `total_allowable_expenses`, `disposable_income`, `priority_debts_monthly`, `passes_above_median`, `above_median_calculated`, `passes_means_test`, `priority_classification`, `is_priority`, `form_data`, `amount_owed`), run `/usr/bin/grep -n -o "<name>" CLAUDE.md`.
  - Each hit must be a "dropped in 4j" sentence, a named historical one, a cross-reference to the "`field_values`, not `form_data`" heading, or, for `amount_owed`, a debt's column. The report lists each.
  - `/usr/bin/grep -n -E 'passes_means_test|filing_fee_chapter_7|_has_ssn|check2x|stays? one release' CLAUDE.md` shows only the new sentences.
- [ ] **Step 7: Checks.**
  - `pt.sh apps/intake/tests/test_claude_md_asset_order.py --ds=config.settings.test -q`.
  - prettier `--check` on the touched markdown, and eslint and prettier on `client.ts`.
  - ruff on the three `.py` files.
  - After the commit hook, `/opt/local/bin/git show HEAD:<path> | cmp - <path>` for each markdown file (memory: prettier mangles plan markdown).
- [ ] **Step 8: Commit,** by explicit path: `/opt/local/bin/git commit -m "Forms 4j Task 7: CLAUDE.md, the security notes and the spec say what 4j dropped and fixed"`. Then the controller runs **E2E**.

---

## Gates (the controller's)

Before reading each gate, sum the count tables in the ledger:
- passed = 15087 + Σ(cases at commit − cases at parent) − Σ added cases that skip under sqlite;
- skipped = 75 + twins;
- vitest = 6482 + Σ vitest deltas.

A total that differs is explained in the ledger before the next task (mid) or before the PR (head). A red gate stops the work: the fix is committed on top with its red shown, and the new head is gated again.

- **`4j-mid`, on Task 4's commit:** `zsh $J/4b-sdd/gate_task.sh <sha> 4j-mid > $J/4b-sdd/gate-run-4j-mid.txt 2>&1`, in the background.
  - Expected: backend **15091 passed, 79 skipped**; vitest **6481**; Postgres **79** (78 without PL-2); tier 2 still 2333/2064; `--check` clean; ruff format 68 + the ledger's DIG-292 files.
  - Review Focus 5: the ledger names each migrate-back file green.
- **`4j-head`, on Task 6's commit:** the same command with label `4j-head`.
  - Expected: backend **15087 passed, 79 skipped**; vitest **6489**; Postgres **79**; tier 2 2332/2063; ruff format 68 + the ledger's DIG-292 files.
- **E2E `4j-e2e`, on Task 7's commit,** after `4j-head` finishes, with nothing else running: `zsh $J/4b-sdd/e2e-one.sh all 4j-e2e > $J/4b-sdd/e2e-run-4j-e2e.txt 2>&1`.
  - It migrates through `0016`, `0057`, `0008` and `0014`, loads the district data and reseeds.
  - Expected: 8 passed, and DIG-523's `priya-ineligible` red.
  - Task 7 changes only docs and comments, so a backend or frontend red is a Task 1-6 slip and is fixed on top.

## After the tasks (the controller's)

1. **The final whole-branch review** (superpowers:requesting-code-review) over `9a0bc945..HEAD`, pointed at Review Focus and PL-1..PL-13. Fixes are committed on top, each with its red, and re-gated (`4j-head-2`) and re-run (E2E) as their reach needs.
2. **The PR.**
   - `/opt/local/bin/git push -u origin feat/forms-step4j`, then `gh pr create --base develop --title "Forms 4j: housekeeping"`.
   - The body ends with the attribution line the harness gives. It carries:
     - the goal and the four migrations;
     - **D-9 / PL-8:** "DIG-445 is fixed inside `YesNoThenDetails`. Screen readers now hear "Not answered yet" on the household questions and on nine other call sites: `LineSixQuestion.tsx:79` (step 10 line 6), `LastFewYears1Step.tsx:265` (step 10's lines), `LastFewYears2Step.tsx:339` (step 11's lines), `DebtNatureQuestion.tsx:239,269` (Amounts Owed), `HazardQuestion.tsx:71` (Assets' Part 7), `PetitionQuestions.tsx:325` (step 1), and `RentQuestion.tsx:199,207` (Contracts & Leases). It also ties step 2's marriage follow-up note (`IncomeInfoStep.tsx:750,775`, the Income step DIG-445 names). D-9 counted eleven sites; there are ten, because `LastFewYears1Step.tsx:579` only passes its prop to `LineSixQuestion`. No word or visible element changes.";
     - **D-12:** "Dropped values survive only in a backup taken before these migrations. That includes the production deploy, and anyone migrating from `main` (3e1) when develop is promoted: back up first.";
     - **D-18:** "The household questions move from the stacked checkbox-style labels to the bordered `.ab-yes-no` boxes, No before Yes, as spec B4 approves.";
     - the owner-visible costs below, and PL-1's count note.
3. **After merge only, on the owner's yes** (D-8, design §7, PL-13):
   - `plane-close` DIG-224, DIG-225, DIG-215, DIG-426, DIG-445 and DIG-446, each citing the squash SHA and file:line. DIG-446's comment says two of the four strings are under five words and unscored by design.
   - `plane-comment` DIG-428 and DIG-539 with what 4j fixed and what remains, naming R-24's records, and leave them open. DIG-539's comment says the personas spec item has owner D3 behind it. The owner may instead ask for erratum blocks in the 3a2 and 3h specs.
   - `plane-comment DIG-534 "_has_ssn went in 4j with no_ssn_check; _full_name and _ssn_formatted remain."`
   - `plane-comment DIG-494 "Eligibility 0008 (4j) drops the five columns that 0005/0006 encrypt; the first deploy runs both in one migrate under maintenance mode."`
   - DIG-613 stays open. DIG-614 is already filed (D-6), so there is nothing to do.
   - **The sweep** (`sweep DIG-n`, design §7) of the 35: DIG-522, 487, 481, 480, 442, 417, 374, 369, 368, 355, 302, 270, 261, 203, 179, 176, 161, 151, 139, 126, 115, 109, 108, 102, 99, 97, 79, 76, 54, 48, 46, 37, 24, 16 and 5.
     - Its read-only verification may run once the PR is open, with two read-only sonnet or haiku subagents per ticket: (a) finds the evidence that the claim no longer holds, and (b), adversarial, tries to show it still holds.
     - A close needs (a)'s evidence and (b)'s failure, judged at `origin/develop`, or at the squash SHA where 4j's diff touches the evidence.
     - Outcomes are `FIXED`, `FIXED-BY-4J`, `STILL-HOLDS` and `UNCLEAR`, one row each in `.superpowers/plan-4j/sweep-ledger.md`.
     - In Plane (J3): `FIXED` and `FIXED-BY-4J` close with a comment naming the evidence; `STILL-HOLDS` and `UNCLEAR` get a comment naming the evidence and stay open.
     - Every Plane write waits for merge and the owner's yes.
4. **Memory and the journal (D-23).**
   - Update `forms-step4-state.md`: 4j's merge SHA, step 4 complete, the sweep's tallies, and the E2E database's migrate-back note.
   - Write `journal-2026-12-xx-forms-4j-sdd.md`: what surprised, what to do differently. Add one line for each in `MEMORY.md`.

## Owner-visible costs (each reversible)

1. **Dropped values survive only in the pre-deploy backup** (J1, accepted), probably including the owner's own session. The audit rows hold counts, not values. The same goes for anyone migrating from `main` (3e1) when develop is promoted: back up first (D-12). *Undo:* restore that backup; the reverses bring back only empty columns.
2. **Household questions show No before Yes, in bordered boxes** (J2, B4, D-18). *Undo:* revert Task 6's `HouseholdList` hunk; nothing stored changes.
3. **Screen readers announce "Not answered yet"** while a question is unanswered (D-9, DIG-445), with no word or visible element changed:
   - the household questions (step 2);
   - nine other `YesNoThenDetails` call sites: `LineSixQuestion.tsx:79` (step 10, line 6), `LastFewYears1Step.tsx:265` (step 10's lines), `LastFewYears2Step.tsx:339` (step 11's lines), `DebtNatureQuestion.tsx:239,269` (Amounts Owed), `HazardQuestion.tsx:71` (Assets' Part 7), `PetitionQuestions.tsx:325` (step 1) and `RentQuestion.tsx:199,207` (Contracts & Leases);
   - step 2's marriage question: the note in the follow-up shown under "married, not filing" (the `not_filing` fieldset, `IncomeInfoStep.tsx:750,775`), which DIG-445's own title ("Household and Income step") covers.
   - D-9 counted eleven sites (the household questions and ten others); there are ten, because `LastFewYears1Step.tsx:579` only passes its prop to `LineSixQuestion`, whose call at `:79` is listed (PL-8).
   - *Undo:* revert two lines of `YesNoThenDetails` and the two of `IncomeInfoStep`. The owner may choose the narrow form instead: an opt-in prop passed from `HouseholdList` only.
4. **The API replies lose `passes_means_test` and `means_test.passes`.** No frontend reads them. *Undo:* with 4j's code, `migrate eligibility 0007`; then revert Task 3 (D-3). The column comes back null, and the next calculation fills it.
5. **Form 121's "no Social Security number" box can't print until step 5** (DIG-613). *Undo:* revert Task 5's binding and rule.
6. **A local or E2E database migrated past 4j breaks any pre-4j branch.** *Undo:* with 4j's code checked out, `migrate districts 0015`, `intake 0056`, `eligibility 0007` and `forms 0013`, then switch branches. Between the two steps, 4j's code can't create a row of the tables whose column came back NOT NULL (D-3).
7. **Twelve `retired_column_dropped` rows on each fresh database,** and twelve more per undo and redo. They hold counts only.
8. **Tickets:** six close; DIG-428 and DIG-539 get comments and stay open (D-8); DIG-534 (R-13) and DIG-494 (the design's gap G3) get one comment each, with no state change; and up to 35 sweep closes follow, each where the code shows the ticket fixed, while a `STILL-HOLDS` or `UNCLEAR` ticket gets a comment naming the evidence and stays open (J3). *Undo:* reopen; each comment names its evidence.

## Negative space (4j does not touch)

- **Kept by J1 until after the first production deploy:** `IncomeInfo.monthly_income`, `ExpenseInfo.vehicle_payment` and `other_property_mortgages`, and `monthly_rental_income`.
- **Step 5's:** `DebtorInfo.household_size` and `filing_type`.
- **About 110 triage tickets** stay in the backlog. Not touched: `AssetInfo.financial_institution`, `DebtInfo.is_in_collections`, `notes`, and the ten unbound cell printers.
- **No new filer words** and no new required mark. No change to `YesNoField`'s order or markup, or to step 2's marriage question beyond `aria-describedby`.
- **D-22:** `HouseholdList`'s other literals stay ("Person {n}", "Relationship", "Age", "Remove", "+ Add a person"), since DIG-446 names only the four strings.
- **D-6's parked minors** stay where they are recorded (the 4i-ii ledger; spec item 11, `S:1451-1459`): the six lambdas' parentheses in `derivations.py`, the registry test's masked `joint_filer_check` assert, and the rest of item 11.
- **The only schema change is `form_121.json`'s one binding.** No `step2_verification.json` or `known_defects.json` change, and `WIZARD_STEP_COUNT` stays 12.
- **No Plane write by an implementer,** and none by the controller before merge.
- **`frozen`:**
  - `data/forms/field_index/**` (R-14, D-14);
  - every schema JSON but `form_121.json`;
  - existing migrations;
  - DESIGN.md;
  - the personas, 3h and 3a2 specs (R-24);
  - `docs/AI_SPECIAL_CIRCUMSTANCES_DESIGN.md`;
  - the source of `YesNoThenDetails`' callers.
- **Carried on purpose:**
  - historical-model kwargs (R-7) and payload keys (R-10);
  - `audit/models.py:113`'s docstring example;
  - stored `calculation_details["passes_test"]`;
  - the rule `credit_counseling_exigent`;
  - the CLAUDE.md heading "`field_values`, not `form_data`".

<!-- prettier-ignore-end -->
