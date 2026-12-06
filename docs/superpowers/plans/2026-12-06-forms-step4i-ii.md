<!-- prettier-ignore-start -->

# Forms step 4i-ii: the ask pages, the `answer:` namespace and the SOFA tables are removed Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Remove what the old questions pages left behind:
- `FormAnswer` and `POST answers/bulk/`;
- the ui-spec view and `UIFieldSpec`;
- `AskModulePage` and `DynamicFormWizard`;
- the `answer:` binding namespace and its four predicates;
- the three SOFA tables. Intake `0056` counts each of the four tables into the audit log, then drops it.

An old `/ask/<form>` or `/sofa` link lands on the forms dashboard. A pending card shows Answer Questions only when it has somewhere to go. A test with a backend half and a frontend half holds every link and every refusal to a route or a wizard step the app serves.

**Architecture:**

- **Callers go before callees, and every commit leaves the suite green (R-1).**
  - Task 1 removes the frontend, which is the only caller of the two endpoints. It also makes the card button need a destination and turns the two old paths into redirects.
  - Task 2 removes the endpoints.
  - Task 3 removes every non-test reader of `FormAnswer` and the `answer:` namespace, so the startup check refuses `answer:`.
  - Task 4 deletes the four models, with one migration that counts each table and then drops it.
  - Task 5 adds the no-dead-links test.
  - Task 6 updates the docs.
- **Old links redirect (I16, I17).** `/ask/:formType` and `/sofa` each become a `<Navigate to="/forms" replace />` route, as `/fee-waiver` did in 3f. `AskModulePage` is still deleted. Both halves of the no-dead-links test read a redirect apart from a served route (PL-2).
- **`0056` is the point of no return for the rows (I13, R-12, R2-16).** It writes one `AuditLog` row per table, holding only that table's count, and then drops the table. Undoing it brings the tables back empty.
- **No new filer-facing words (R-22).** Every filer-visible change removes words, or sends an old path to the dashboard.

**Tech Stack:** No new dependency (Django 5.0 + DRF, pytest-django, React 19 + Vite 7 + TypeScript, react-router-dom v7, vitest + MSW, Playwright).

**Spec:** `docs/superpowers/specs/2026-11-18-forms-step4-design.md` (`S:line`), as its 4d-4i-i blocks amend it, corrected by "Spec amendment, 4i-ii" below, which Task 6 appends.

**Design:** `.superpowers/plan-4i/plan-design-4i-ii.md` (`D§n`), round 2: §12 the tasks, §11 the order and gates, §10 the rulings, §7 Review Focus, §8 the costs, §4 the drop, §5 I8, §6 the no-dead-links test, §13 the PR body.

D§14's three points are settled by I16-I18 (2026-12-06). This plan applies them wherever D says otherwise.

Authorities, highest first:

1. `.superpowers/plan-4i/owner-decisions.md` (`OD`, I1-I18; I3, I8, I13 and I16-I18 govern here), with `.superpowers/plan-1226/owner-decisions.md` R1-R8 (R1 sets the order).
2. D.
3. `.superpowers/plan-4i/plan-design-4i-ii-dispositions.md` (`R1-n`, `R2-n`).
4. The spec.
5. Root `CLAUDE.md`.

`PR1-n` and `PR2-n` cite this plan's own review, rounds 1 and 2: finding n, logged as `R1-n` or `R2-n` in `.superpowers/plan-4i/plan-4i-ii-dispositions.md`. They are not the design dispositions' `R1-n` and `R2-n`, which this plan cites bare.

**Branch and PR:**
- The branch is `feat/forms-step4i-ii`, at develop `3eb40327` (4i-0 PR #70 and 4i-i PR #71). It tracks `origin/develop` and has no remote branch yet.
- No task pushes, merges, rebases or switches branch.
- After Task 5's head gate, the head E2E and Task 6's docs commit, the controller runs `/opt/local/bin/git push -u origin feat/forms-step4i-ii`, then `gh pr create --base develop`.
- The owner squash-merges it on his yes.

**Line cites** read "(at 3eb4032)". Each task moves the lines after it, so the symbol named beside a cite rules. Every task re-greps its targets in its Step 0 before editing.

**Task map (PL-1).** Task 1 = T1, Task 2 = T2, Task 3 = T3, Task 4 = T4, Task 5 = T5, Task 6 = T6. Commit subjects read `Forms 4i-ii Task N (Tx): …`. Gate and E2E labels: `4i-ii-t1` (E2E after Task 1), `4i-ii-head` (the gate and E2E on Task 5's commit).

**Briefs.** `task-brief` extracts one task. Task 6's brief runs to the end of the file, which it needs: the amendment, the CLAUDE.md list, the data-protection edit, Plane and the PR-body costs all sit after it. Beside each brief, the controller hands every implementer this plan's "Global Constraints" (with "In practice") and "Rulings carried".

### Built here (each name's task; later tasks read it under this spelling)

| Name | Where | Task |
|---|---|---|
| The two redirect routes (I16, I17); `FormCard`'s `destination`; `fixLink` with no `/ask/` branch; `_pages()` = `PAGE_LINK_LABELS`' keys | `App.tsx`, `FormCard.tsx`, `FormDashboard.tsx`, `test_rule_fixes.py` | 1 |
| `urlpatterns = router.urls`; `FieldSpec` with no `ui`; `load_schema`'s `FieldSpec(**field_data)` | `forms/urls.py`, `forms/schema.py` | 2 |
| `_section_applies(field, session)`; `_BINDING_NAMESPACES` without `"answer:"`; predicates taking the session alone | `fill_resolver.py`, `schema.py`, `derivations.py` | 3 |
| `0056_drop_form_answers_and_sofa_tables` (`TABLES`, `count`); `BEFORE_DROP`, `TABLES_DROPPED` | `intake/migrations/`, `test_data_migrations.py` | 4 |
| `_routes()`, `_named_steps_and_pages()`; `ROUTES`, `REDIRECTS`, `LINK_PATTERNS` | `test_rule_fixes.py`, `frontend/src/test/no-dead-links.test.ts` | 5 |

## Pre-flight (the controller's, before Task 1)

1. On `feat/forms-step4i-ii`:
   - `/opt/local/bin/git status --short` shows only `?? docs/superpowers/plans/2026-12-06-forms-step4i-ii.md`;
   - `/opt/local/bin/git rev-parse HEAD` is `3eb40327…`.

   Commit this plan alone, with no trailer (Rule 14): `/opt/local/bin/git add docs/superpowers/plans/2026-12-06-forms-step4i-ii.md`, then `/opt/local/bin/git commit -m "Plan Forms 4i-ii: the ask pages, the answer: namespace and the SOFA tables are removed"`. `status --short` is then empty.
2. Start the ledger, `.superpowers/sdd/2026-12-06-forms-step4i-ii/progress.md` (never staged). Every measured value goes there: pre-run red lists, mutation runs, counts, E2E results.
3. Migrations:
   - `ls backend/apps/intake/migrations | tail -2` ends at `0055_exemptionanswers_funds_available.py`;
   - `ls backend/apps/audit/migrations | tail -2` ends at `0003_fix_user_agent_default.py`.

   If 4i-c has landed an intake migration first, Task 4 takes the next number, and every name in Task 4 follows it.
4. The E2E database `dignifi_e2e4b` was last migrated by 4i-i's head (`0055`). The planned order (Task 1's E2E at `0055`, then the head's at `0056`) never needs it dropped. D§11's drop rule applies only to a later re-run of a commit that lacks `0056`.
5. Count baseline for the reconciliation (D§11, R1-23):
   - `pytest --collect-only -q` on every test file and node this PR deletes, at `3eb4032`;
   - `vitest list` on Task 1's deleted and rewritten test files.

   Record the counts in the ledger.
6. Which branch serves what (PR1-25). Record in the ledger:
   - `/opt/local/bin/git show origin/prod:frontend/src/App.tsx` serves `/sofa` (`SOFAStep`) and `/ask/:formType` (`AskModulePage`) at its lines 81-82 (prod `9bb9917f`, 2026-11-01, as read at planning);
   - develop's `frontend/src/App.tsx` serves `/ask/:formType` and no `/sofa` (4f removed it).

## Global Constraints

These are verbatim:

- vitest runs with --maxWorkers=2
- never tsc -b
- ruff==0.8.5; files under data/forms/field_index/tools are linted with ruff check --config backend/pyproject.toml (this PR touches none)
- backend tests with --ds=config.settings.test
- each task's commit stages by explicit path, never .serena/, DESIGN.md, assets/, .impeccable, .claude/, .superpowers/
- no Co-Authored-By, Claude-Session or other agent trailer in any commit message (owner Rule 14 overrides the harness's attribution reminder)
- git through /opt/local/bin/git, one plain command per call; no push, merge, rebase or branch change in a task
- the pre-commit hook runs black 24.10 (line length 100) and prettier, which can reformat staged files: re-add them and commit again; where black and ruff format disagree, black's layout stays and the ledger records it (DIG-292)
- line cites are at 3eb4032; the symbol named beside a cite rules
- no new filer-facing words (R-22); the two redirect lines are I16's and I17's, verbatim
- ASSERTED_CASES stays 2288 and CASES_OUTSIDE_PART_2 2019 (test_oracle_tier2.py asserts both); known_defects.json stays []; no step2_verification.json row changes; WIZARD_STEP_COUNT stays 12
- migration: intake 0056_drop_form_answers_and_sofa_tables, depending on intake 0055_exemptionanswers_funds_available and audit 0003_fix_user_agent_default
- E2E never runs while a gate, a pre-run or a worktree edit runs; an E2E run follows every task that edits a page object, a journey or a route the journeys use (frontend/e2e has no typecheck, DIG-570)
- implementers never run a gate, an unfiltered backend run or E2E; those steps are marked (controller)
- backend tests pin the fill date to Friday 2026-10-16; test data is synthetic ("Demo")
- never read a .env file or print an environment value; /usr/bin/grep; markdown tables are read with the Read tool, never through Bash stdout (Rule 16)
- DIG-523 (Priya's checkPhoneWidth, macOS only) is a known local E2E failure; DIG-595 (LastFewYears2Step vitest load flake) is re-run before it is called a failure; FMT-KNOWN drift is left alone

In practice (`J=/Users/controlroom/.claude/jobs/bb720722/tmp/4b-sdd`):

- **Backend.**
  - `zsh $J/pt.sh <paths relative to backend/> --ds=config.settings.test -q` ("`pt.sh`") adds no `-m` of its own, so a named file's slow cases run. "The fast suite" is `pt.sh <app dirs> --ds=config.settings.test -q -m "not slow"`, and it never stands in for a named file.
  - Counts come from pytest's last line through a one-line `printf` (Rule 16).
  - The Postgres runner is `zsh $J/ppt.sh <paths> -rs`. It uses its own database, never the gate's `dignifi_gate`.
  - `check`: `zsh $J/py.sh manage.py check --settings=config.settings.test`.
  - Migrations: `zsh $J/py.sh manage.py makemigrations --check --dry-run --settings=config.settings.test`.
- **Frontend.**
  - `zsh $J/fe.sh npx vitest run --maxWorkers=2 <files>`, where no files means the whole suite.
  - The typecheck is `zsh $J/fe.sh npx tsc -p tsconfig.app.json --noEmit` ("`tsc`").
  - Then `zsh $J/fe.sh npx eslint <files>` and `zsh $J/fe.sh ./node_modules/.bin/prettier --write <files>`, then `--check`.
  - Use `userEvent` with no fake timers.
  - In vitest, each `it` title is the string the step gives.
- **Lint:** `ruff check` and `ruff format --check` on every Python file a task touches, test files included. Lines are at most 100 columns. The output goes in the ledger.
- **Order within a task:** the failing tests, red, the code, green, the pre-commit checks, the commit. Then, where the task says so, the controller's run on that commit.
- **The gate:** `zsh $J/gate_task.sh <full sha> <label> [nofe]`. It runs `gate.sh` on a `git archive` snapshot:
  - ruff, ruff format, `check`, `makemigrations --check --dry-run`;
  - the whole backend with no `-m`;
  - without `nofe`: vitest, both tsc projects, eslint and prettier.

  Then it runs `gate_pg.sh` (Postgres, `-m postgres` over its listed files, `apps/intake/tests/test_data_migrations.py` among them). A red gate stops the task. The fix is committed by explicit path, and the new head is gated.
- **Pre-runs** (the controller's, before Tasks 2 and 4; D§11):
  - snapshot the task's base with `/opt/local/bin/git archive -o $J/prerun-<label>.tar <base sha>`, and untar it into `$J/prerun-<label>/`;
  - apply only the named deletions there, by hand;
  - run the whole backend with no `-m`: `GATE_WT=$J/prerun-<label> zsh $J/pt.sh --ds=config.settings.test -q > $J/prerun-<label>.log 2>&1`;
  - list the red test files from the `FAILED` and `ERROR` lines in the brief, then delete the scratch tree.

  Never run a pre-run beside a gate or E2E.
- **E2E (controller):** `zsh $J/e2e-one.sh <spec substring|all> <label>`, only after any gate has finished, never beside one. It migrates, loads the district data and reseeds, and the journeys register fresh accounts.
  - The journeys: `andres-gig-driver`, `deshawn-assets`, `eviction-statement-journey`, `james-borderline`, `maria-happy-path`, `priya-ineligible`, `sarah-simplest`, `scanned-bill-journey`.
  - Before any E2E on a commit that lacks `0056`, once a run has applied `0056` (R2-3): `zsh /Users/controlroom/.claude/jobs/bb720722/tmp/3c2-sdd/pgstart.sh`, then `/usr/local/bin/dropdb -h 127.0.0.1 -p 55432 -U dry dignifi_e2e4b`.
- **Gate baseline** (4i-i's final gate on 4acad91, squash-merged as 3eb4032): backend 14698 passed, 73 skipped; vitest 5820; Postgres 73. This PR deletes tests, so the backend count falls. Postgres must reach **74**: the baseline's 73, which the controller confirms from the 4i-i gate log and records in the ledger before Task 4, plus Task 4's one twin. The controller reconciles each total against the expected one (D§11, R1-23).
- **Full backend runs (D§11, PR1-15).** There is no backend gate after Tasks 1-3 and no extra unfiltered run after Task 4. Pre-run A (on Task 1's commit, with Tasks 2-3's deletions) and pre-run B (on Task 3's real commit, R2-12) are the unfiltered runs of Tasks 2 and 3. The head gate on Task 5's commit is the first full gate, and a slip it finds is fixed with a fix commit.
- **Tests encode intent (Rule 10).**
  - Names say the outcome.
  - Each new test runs red first, with the failure its step names, and the implementer shows that run. For a deletion, the red test is the one that pins the outcome (the redirect lands, the button is absent, the endpoint is a 404, the startup check refuses, the migration counts and drops).
  - Any other failure, or an unexpected green, stops the task.
  - A guard that is green on arrival (each of Task 5's tests, and the ones its step names) has no red before the code. Its red evidence is a named mutation, run once and reverted, with its output in the ledger.
- **Frozen (D§1):**
  - 4i-c's Schedule C 12/26 files (template, index, `schedule_c.json`, `build_schedule_c.py`, the exemptions files);
  - 4i-iii's guide, `FORM_REVISIONS`, 103B Part 5's signing lines and `ReviewStep.tsx`'s guide placeholder;
  - `GeneratedForm.form_data`;
  - `data/forms/field_index/audit/*.json`;
  - `data/forms/field_index/tools/convert_schemas.py`;
  - `DESIGN.md` (I18);
  - `data/forms/pdfs/*`.
- **Carried on purpose, so nobody "fixes" them:**
  - `no_ssn_check` and `joint_filer_name` (`DERIVATIONS`, 4j's sweep, R-9, R2-7);
  - `test_answer_records.py`'s `_LIST_BINDING.fullmatch("answer:x.y[].z")` assert;
  - `test_form_101_schema.py::test_no_binding_reads_the_retired_form_answers`;
  - tier 2's `test_an_audit_row_spelled_loosely_joins_the_binding_it_names`;
  - `test_completion.py::test_the_sofa_report_route_is_gone`;
  - `test_consumer_debts_and_paid_help.py::test_no_form_prints_an_answer_from_the_old_ask_pages`;
  - `FormDashboard.test.tsx`'s `no refusal links to a page the app no longer serves`;
  - `answerPathOf`'s body.

## Rulings carried

**The owner's decisions (`OD`)**, applied wherever they reach, one line each (task numbers in parentheses):

- **I3, narrowed by I16.** 4i-ii removes `FormAnswer`, `answers/bulk`, the ui-spec view, `AskModulePage` and `DynamicFormWizard`, the `answer:` namespace code and the SOFA tables, with the drop migration and the no-dead-links test. The `/ask/:formType` path redirects rather than going. (1-6)
- **I8.** The six `answerPathOf` destinations stay (Form 101A `/intake?step=contracts`; Forms 103A and 103B `/filing-fee`; Form 122A-1Supp `/intake?step=debts`; Form 108 `/intake?step=plans`; Form 107 `/intake?step=last_few_years_1`; Form 122A-2, and Form 122A-1 while the packet holds 122A-2, `/means-test`); any other pending card shows Answer Questions only when a refusal names a destination, and Generate stays. (1, 5)
- **I13.** The tables drop now. Before the drop, the migration writes one `AuditLog` row per table holding only its count. No production count is taken. DIG-168 closes with a note that backups taken before the drop keep the plain-text rows until they expire. (4, 6, Plane)
- **I16.** `<Route path="/ask/:formType" element={<Navigate to="/forms" replace />} />`. No new words, and the no-dead-links test covers it. (1, 5, 6)
- **I17.** `<Route path="/sofa" element={<Navigate to="/forms" replace />} />`. No new words, and the no-dead-links test covers it. This widens the scope by one line beyond I3. (1, 5, 6)
- **I18.** DESIGN.md is not touched. The controller has already commented on DIG-565, so this PR adds nothing there. (6, Plane)
- **R1 (1226).** The order is 4i-0, then 4i-i, then 4i-ii and 4i-c in either order, then 4i-iii. (hand-off)
- **I4.** DIG-590 stays open. Nothing here touches the preparer question. (Plane)

**D§10's rulings**, one line each, with I16-I18 applied:

- **R-1.** One PR and six tasks, ordered so every commit leaves the suite green: callers go before callees, and `fixLink` changes together with `test_rule_fixes._pages()` (H6). (all)
- **R-2.** Deleted in full: D§2.1's six files; `askModulesAPI`, the four ask-module types and the session type's `form_answers?` and `sofa_report?`; `bulk_answers` and its two serializers; `FormSchemaUIView` and its URL; `UIFieldSpec`, `FieldSpec.ui` and its pop; the four models; the `answer:` branches; `_form_answer_predicate`, its four predicates and `joint_filer_check`; every `answer_cache`. No MSW handler names the endpoints. (1-4)
- **R-3, replaced by I16 and I17.** `/ask/:formType` and `/sofa` each redirect to `/forms`. They sit in the `ProtectedRoute` > `IntakeLayout` block, beside `/fee-waiver`'s redirect (PL-3). The "Old links" block in `App.test.tsx` pins that each lands on the dashboard for a signed-in filer (PL-4) and on the sign-in page for a signed-out visitor (PL-10). D's "deleted with no redirect" and its empty-page tests are superseded. (1)
- **R-4.** `FormCard` renders the pending card's second button only when `const destination = refusal?.link?.to ?? answerPath;` is set. It navigates to `destination`, and its label is `refusal?.link?.label ?? 'Answer Questions'`. `answerPathOf` stays a closure, carried as it is. (1)
- **R-5.** `fixLink` loses its `/ask/` branch and the label "Answer the questions for {form}". `FormDashboard.tsx` keeps its `FORM_TYPE_METADATA` and `FormType` imports: the means pair's partner label and each Generate All error's label read the metadata. `PAGE_LINK_LABELS` keeps its five pages. (1)
- **R-6.** `form_answers?` and `sofa_report?` leave the session type (DIG-169, and the frontend half of DIG-558). (1)
- **R-7.** Both endpoint URLs return 404. A schema field carrying `"ui"` now fails at load with a `TypeError`. (2)
- **R-8.** The `answer:` namespace leaves all three of its places: `resolve_binding` raises `ValueError("unrecognized binding: …")` for such a binding, `binding_fix` returns `{}`, and `_BINDING_NAMESPACES` no longer lists it, so the startup check refuses it as forms.E007; `_LIST_BINDING` is unchanged and the tiers' counts don't move. (3)
- **R-9.** `has_insider_payments`, `has_prior_bankruptcy`, `has_joint_filer` and `has_address_history` are deleted with `_form_answer_predicate`, as are the rule `joint_filer_check` and every predicate's `answer_cache`. `joint_filer_name` is carried (R2-7). (3)
- **R-10.** Tests that used `answer:` only as an engine fixture are re-pointed, never deleted. The four `_emit` tests use a monkeypatched derived rule, and `test_checks.py`'s helper binds `exemptions.line_1`. (3)
- **R-11.** `test_form_107_schema.py`'s two old-rows tests and `test_consumer_debts_and_paid_help.py`'s competing-answer test and `_answer` are deleted, and `test_completion.py`'s old-SOFA delete test becomes the fast suite's user-cascade guard, with no SOFA rows. (4)
- **R-12.** The drop is intake `0056_drop_form_answers_and_sofa_tables`, `RunPython(count, noop)` first, then `makemigrations`' own operations, as Task 4's Interfaces fix it; its five tests live in `test_data_migrations.py`. (4)
- **R-13.** Deleting a user or a session keeps working. The cascade follows model relations, and the same migration drops the tables, so no orphan foreign key is left. It is pinned on both engines. (4)
- **R-14.** No test may assume `0056`'s audit rows exist or are absent. The migration tests delete their action's rows first and filter by action. (4)
- **R-15, widened by PL-2.** The no-dead-links test has two halves, each reading the other side's source, with no shared case file, as Task 5 builds them. (5)
- **R-16.** The persona briefs need no change. Task 6 records the grep. (6)
- **R-17, with I16-I18 applied.** CLAUDE.md is rewritten at the sections "CLAUDE.md sections Task 6 rewrites" names. (6)
- **R-18.** `docs/security/data-protection.md` loses its SOFA columns and gains one backup sentence. DESIGN.md is not edited (I18). (6)
- **R-19.** The spec gets "Spec amendment, 4i-ii" after the 4i-i block. (6)
- **R-20, with I16-I18 applied.** Plane, by the controller after Task 6. The DIG-565 comment is dropped, since I18 says it is done. The catch-all follow-up is dropped, since its own condition was "only if the owner declines the redirects". The DIG-183 comment says `/ask` now redirects. ("Plane follow-ups")
- **R-21.** The gate cadence is D§11's (below). (controller)
- **R-22.** No new filer-facing words. (all)

**The planner's rulings:**
- **P8.** The predicates and `joint_filer_check` go now, not in 4j. (3)
- **P9.** The drop counts each table first. (4)
- **P10.** The no-dead-links test, in two halves. (5)
- **P20.** This PR's docs slice is CLAUDE.md, the data-protection doc, the spec block and Plane. (6)
- **"Card button (I8)".** As R-4. (1)

**Plan rulings**, each reported to the controller:

- **PL-1.** Tasks are numbered in D's order (the task map).
- **PL-2. A served route is not a redirect, on both sides.** A served route is a static `path` (no `:`) whose element is not `<Navigate`; a redirect is a `path` → `to` pair. At Task 5's base: served `/`, `/login`, `/register`, `/terms`, `/intake`, `/forms`, `/documents`, `/filing-fee`, `/exemptions`, `/means-test`; redirects `/fee-waiver` → `/filing-fee`, and `/ask/:formType` and `/sofa` → `/forms`. `_routes()` and `ROUTES` are the served routes, so a link or a `PAGE_LINK_LABELS` page naming `/sofa` or `/fee-waiver` fails (D's plain `path="(/[^":]*)"` would count `/sofa` as served). The redirect assertions are subsets, never an exact set (R2-10).
- **PL-3. The redirect lines' place.** Inside the `ProtectedRoute` > `IntakeLayout` block, where prod's `App.tsx` serves `/sofa` and `/ask` today (`origin/prod:frontend/src/App.tsx:81-82`; develop dropped `/sofa` in 4f) and where `/fee-waiver`'s redirect sits: the `/ask/:formType` line replaces the `AskModulePage` route in place, right after `/fee-waiver`, and the `/sofa` line follows it. A signed-out visitor meets the sign-in check first, as on any protected page. No landing test can see the place: a line outside the block would send a signed-out visitor to `/forms`, whose own `ProtectedRoute` then sends them to `/login`, so the landing is the same either way (PL-10). Task 5's retired-page test pins it from the source instead: I16's line comes right after `/fee-waiver`'s and I17's right after it (PR2-13).
- **PL-4. The landing tests need a session id.** `FormDashboard` renders its `Your Court Forms` h1 only once a session has loaded. With no `current_session_id` it shows "No active intake session found." and no h1. So each old-link test sets both `refresh_token` and `current_session_id` (`'1'`, the MSW session), as `FormDashboard.test.tsx`'s `renderFormDashboard` does. They replace D§7.1's empty-page test and its null-`main` and wordmark assertions.
- **PL-5. The link counts at Task 5's base.** D measured `to=` 17 at 3eb4032 (`/fee-waiver`'s redirect among them), and Task 1 adds two `<Navigate to="/forms"`, so the `to=` floor is **19**; the others are D's (navigate 15, `href=`, `page:` and `to:` 1 each).
- **PL-6. The retired-page check's exceptions are I16's and I17's lines, verbatim.** The banned strings are `'/ask`, `"/ask`, `` `/ask ``, `'/sofa`, `"/sofa` and `` `/sofa `` (D listed four; `"/sofa` and `` `/sofa `` are added, since `App.tsx` now holds a `"/sofa`). No non-test source other than `App.tsx` holds any of the six, and in `App.tsx` the lines holding one are exactly the two redirect lines, trimmed.
- **PL-7. Plane, with I16-I18 applied** (R-20 above): the DIG-565 comment is dropped; the catch-all follow-up is not filed; DIG-183's comment is reworded.
- **PL-8. `FormCard.test.tsx`'s location probe shows `pathname + search`,** so the refusal-link test can tell `/intake?step=debtor_info` from `/intake`. The existing `/means-test` assertion still holds.
- **PL-9. The I8 dashboard tests sit in the existing describe blocks and use their helpers:** the all-types test and the below-median rewrite in `where a pending card's Answer Questions goes` (`packetWith`, `formsWith`), the Supp-partner test in `Form 122A-1 with the Supp` (`SUPP_PACKET`, `CARD_1`, `SUPP_CARD`, `renderWithWhere`), and the refused-card test in `when a form's Generate or Download is refused` (`cardOf(PENDING)`, `generateOne`). So 122A-1's card is pinned in all three packet shapes: with 122A-2 (the carried pair test), alone below the median, and beside the Supp.
- **PL-10. The signed-out landing is pinned by a landing test, the place by Task 5 (PR1-1, PR2-13).** The "Old links" block also holds a signed-out test for each old path: no tokens, and the visit ends on `/login`'s `Welcome back` h1 (`ProtectedRoute` sends a signed-out visitor to `/login`). This pins cost 2's promise. It can't pin PL-3's place, for the reason PL-3 gives; Task 5's adjacency assertion does. Its red evidence: `/sofa`'s test is red before Task 1 (no route renders nothing), and `/ask`'s is green on arrival (AskModulePage's route already sits in the block), so both are shown red by one mutation, `ProtectedRoute.tsx`'s `<Navigate to="/login" replace />` → `to="/"`.
- **PL-11. Task 5 is one task with one commit, done in two halves (PR1-4).** D§11 and D§12 give T5 one commit, and this plan gives each design task one heading. The implementer finishes the backend half (write, green, its mutations) before starting the frontend half, so each half's red story stands alone. Its tests are green on arrival, and their mutations are their red evidence (Global Constraints).

## Review Focus

D§7's five situations, with I16 and I17 applied to the first. Each owning test is written before the code, in its task:

1. **The owner, or a production filer, opens an old `/ask/form_107` or `/sofa` bookmark or history entry after the deploy.** Prod's `App.tsx` serves both today (develop already dropped `/sofa`). The link now lands on the forms dashboard, or on the sign-in page for a signed-out visitor.
   - Task 1: `App.test.tsx`'s `an old link to a forms questions page opens the forms dashboard`, `an old link to the SOFA page opens the forms dashboard`, `a signed-out visitor following an old forms questions link meets the sign-in page` and `a signed-out visitor following an old SOFA link meets the sign-in page`.
   - Task 5: `no-dead-links.test.ts`'s `nothing links to a retired page, and its old links redirect to the forms dashboard` and `every redirect lands on a page the app serves`.
2. **A pending card for a form with no destination (Form 101, every schedule).** It shows Generate and never a button that leads nowhere.
   - Task 1, `FormCard.test.tsx`: `a pending card with no destination offers Generate and no Answer Questions`.
   - Task 1, `FormDashboard.test.tsx`: `only the forms answerPathOf names offer Answer Questions on a pending card`, `below the median the 122A-1 card offers Generate and no Answer Questions` and `with the Supp as its partner, the 122A-1 card offers Generate and no Answer Questions`.
3. **A refusal that names no page or step, or a page that no longer exists.**
   - Task 1, `FormCard.test.tsx`: `a refusal that names no destination shows its words and no button`, and the precedence pair, `a refusal's link wins over the card's answerPath` and `a refusal that names no destination leaves Answer Questions on the card's answerPath` (PR2-1).
   - Task 1, `FormDashboard.test.tsx`: `a pending card refused with no named fix shows the refusal and no button` and `offers no link for a page it has no words for, such as %s` (`/ask/form_107`, `/ask/constructor`).
   - Task 3: `test_fill_resolver.py::test_a_bindings_fix_comes_from_its_namespace`'s row `("answer:form_101.mailing_zip", {})`.
   - Task 5: both halves.
4. **A filer whose session held `FormAnswer` or SOFA rows before the drop deletes their account, or the seed's `--reset` deletes them.** The seed deletes demo users with `User.objects.filter(username__in=usernames).delete()` (`seed_demo_data.py`), the same collector cascade as `user.delete()`, so the user-delete tests below own both (PR1-13).
   - Task 4: the Postgres twin, `test_dropping_the_retired_tables_on_postgres_logs_each_count_and_a_filer_still_deletes`, is the orphan-table guard: under Step 5's mutation 1 (a table left behind with its foreign key) it goes red at the user delete. The count test's `table_names()` assertion goes red there too, on sqlite (PR2-3).
   - Task 4: `test_data_migrations.py::test_a_filer_whose_session_had_rows_in_the_dropped_tables_still_deletes` pins, on sqlite, that the delete works over the migrated graph. It may stay green under mutation 1, so it is not the orphan guard.
   - Task 4: `test_completion.py::test_a_filer_with_a_completed_intake_and_a_debt_still_deletes`, the fast suite's cascade guard (mutation 3).
5. **The Heroku release runs `0056` on a database whose four tables hold rows.** Task 4:
   - `test_dropping_the_retired_tables_logs_each_tables_row_count_and_no_values`;
   - `test_undoing_the_drop_brings_the_tables_back_empty_and_keeps_the_counts`;
   - `test_dropping_the_retired_tables_on_postgres_logs_each_count_and_a_filer_still_deletes`.

---

### Task 1: The ask pages leave the app, old links land on the dashboard, and a pending card's button needs a destination (T1)

Frontend removal, I8 and the two redirects, plus the backend test whose `_pages()` reads `fixLink` (H6, same commit).

Rulings carried: R-1, R-2, R-3 (I16, I17), R-4, R-5, R-6, R-22; I8; PL-2, PL-3, PL-4, PL-8, PL-9, PL-10.

One task and one commit, as D§11 and D§12 size T1 (PR1-5). The removal is mostly four whole-file deletions. FormCard's pending button, `` navigate(refusal?.link?.to ?? answerPath ?? `/ask/${formType}`) ``, is the expression I8 rewrites, and it is also the one the page's removal would leave pointing at a redirect back to the dashboard.

**Files** (at 3eb4032):
- Delete:
  - `frontend/src/pages/AskModulePage.tsx`;
  - `frontend/src/components/forms/DynamicFormWizard.tsx`;
  - `frontend/src/pages/__tests__/AskModulePage.test.tsx`;
  - `frontend/src/components/forms/__tests__/DynamicFormWizard.test.tsx`.
- Modify:
  - `frontend/src/App.tsx`: the `AskModulePage` import (`:24`), the `/ask/:formType` route (`:85`), and the I17 line after it;
  - `frontend/src/api/client.ts`: `FormUISpec` and `AnswerPayload` in the type import (`:43-44`), the "SP4: Ask-Modules API" header with `askModulesAPI` (`:791-812`), and `askModules: askModulesAPI,` in `api` (`:820`);
  - `frontend/src/types/api.ts`: `form_answers?` and `sofa_report?` on the session interface (`:64-65`), and the "SP4: Ask-Modules UI Spec" block, `UIFieldSpec`, `UIStep`, `FormUISpec` and `AnswerPayload` (`:1676-1706`);
  - `frontend/src/components/forms/FormCard.tsx`: `answerPath`'s doc (`:48-52`) and the pending branch's second `Button` (`:161-167`);
  - `frontend/src/pages/FormDashboard.tsx`: `fixLink`'s doc (`:102-107`) and its `/ask/` branch (`:114-122`), and the seven comments above `answerPathOf` (`:490-496`);
  - `backend/apps/forms/tests/test_rule_fixes.py`: the module docstring, `_pages`, and the comment in `test_every_fix_is_a_step_or_page_the_dashboard_links`.
- Tests:
  - `frontend/src/App.test.tsx` ("Old links", `:52-62`);
  - `frontend/src/components/forms/__tests__/FormCard.test.tsx` (`:117-140`);
  - `frontend/src/pages/__tests__/FormDashboard.test.tsx` (the tests and comments named in Step 1).
- Carry:
  - `Navigate`'s import in `App.tsx`;
  - `FormDashboard.tsx`'s `FormType` and `FORM_TYPE_METADATA` imports (R-5);
  - `answerPathOf`'s body;
  - the six destination tests (101A, 108, 107, 103A, the pair, 103B, the Supp) and the refused 121 card's "Go to Your Information" test in `FormDashboard.test.tsx`;
  - `frontend/src/components/auth/ProtectedRoute.tsx`, unchanged (Step 2 mutates it once and reverts).

**Interfaces:**
- Consumes: nothing.
- Produces:
  - `App.tsx` imports no `AskModulePage`. Inside the `ProtectedRoute` > `IntakeLayout` block, right after `/fee-waiver`'s line, are exactly these two lines (I16, I17; PL-3):

    ```tsx
    <Route path="/ask/:formType" element={<Navigate to="/forms" replace />} />
    <Route path="/sofa" element={<Navigate to="/forms" replace />} />
    ```

  - `FormCard`'s `answerPath?: string` doc reads: "Where a pending card's Answer Questions goes; the button shows only with one, or with a refusal's link (I8)."
    - `const destination = refusal?.link?.to ?? answerPath;` is declared in the component body, right after `const navigate = useNavigate();` (`:85` at 3eb4032), since the pending branch is a JSX expression and holds no declaration (PR2-12). In that branch the second `Button` renders as `{destination && <Button … onClick={() => navigate(destination)}>…</Button>}`, with label `{refusal?.link?.label ?? 'Answer Questions'}`.
    - Generate is unchanged.
  - `fixLink(fix: Fix): FormRefusal['link']` returns a wizard step's link, else a `PAGE_LINK_LABELS` page's link, else `undefined`. Its doc drops the `/ask/<form type>` clause.
  - `answerPathOf` is carried, under one comment line in place of the seven: "The six forms whose questions sit on a step or a page; any other pending card shows Answer Questions only with a refusal's link (I8)". Task 5 reads its source from `const answerPathOf` to its closing `};`.
  - `test_rule_fixes._pages() -> set[str]` is `PAGE_LINK_LABELS`' keys only. Task 5 reads it.

- [ ] **Step 0: Check for drift.**
  - `/opt/local/bin/git rev-parse HEAD` is the plan commit on `3eb40327`.
  - `/usr/bin/grep -rln "AskModulePage\|DynamicFormWizard\|askModules\|FormUISpec\|AnswerPayload\|UIFieldSpec\|UIStep\|form_answers\|sofa_report" frontend/src frontend/e2e` lists only this task's files.
  - `/usr/bin/grep -rn "Answer Questions\|/ask\|answers/bulk\|ui-spec" frontend/e2e` finds nothing (R-16). This grep and Step 4's are one-time evidence, not a standing guard: Task 5's frontend half reads `frontend/src` only (D§6), so a later page object or journey that visits a retired path is outside it ("Plane follow-ups" 6; PR2-5).
  - `/usr/bin/grep -n "path=" frontend/src/App.tsx` shows `/fee-waiver` right before `/ask/:formType`.
  - Record eslint and prettier baselines of the touched files in the ledger.
- [ ] **Step 1: Write the failing tests.**
  - `App.test.tsx`, "Old links". Its comment becomes "§3, I16, I17: a retired page's old link (a bookmark, an old email, a history entry) still lands". It gains two tests, each with `localStorage.setItem('refresh_token', 'refresh-token')` and `localStorage.setItem('current_session_id', '1')` (PL-4):
    - `an old link to a forms questions page opens the forms dashboard`: `const depth = window.history.length;`, `renderAt('/ask/form_107')`, then `expect(await screen.findByRole('heading', { level: 1, name: 'Your Court Forms' })).toBeInTheDocument()`, `expect(window.location.pathname).toBe('/forms')` and `expect(window.history.length).toBe(depth + 1)`. The last is `replace`'s outcome: `renderAt`'s own `pushState` adds the one entry, and the redirect adds none, so Back from the dashboard doesn't return to the old link (PR2-4). Nothing else on the way pushes (read at 3eb4032): `ProtectedRoute` renders its `Outlet` for a signed-in filer, `IntakeLayout`, `AuthContext`, `IntakeContext` and `FormDashboard` call no `navigate`, and `AppHeader`'s one is sign-out's, with `replace`.
    - `an old link to the SOFA page opens the forms dashboard`: the same, from `renderAt('/sofa')`.

    It also gains two tests that set no token (PL-10; `setup.ts` clears `localStorage` after each test, and with no refresh token `AuthContext`'s `restoreSession` sets `isLoading` false at once, with no network call):
    - `a signed-out visitor following an old forms questions link meets the sign-in page`: `renderAt('/ask/form_107')`, then `expect(await screen.findByRole('heading', { level: 1, name: 'Welcome back' })).toBeInTheDocument()` and `expect(window.location.pathname).toBe('/login')`.
    - `a signed-out visitor following an old SOFA link meets the sign-in page`: the same, from `renderAt('/sofa')`.

    Task 5 also pins both lines verbatim, `replace` included (PR1-14).
  - `FormCard.test.tsx`. The location probe renders `useLocation().pathname + useLocation().search` (PL-8).
    - `:117-140` becomes `a pending card's Answer Questions goes to its answerPath`: the first half, unchanged (`form_122a2`, `answerPath="/means-test"`, lands on `/means-test`). The `/ask/form_106dec` half goes.
    - `a pending card with no destination offers Generate and no Answer Questions`: `formType="form_106dec"`, no `answerPath`, no refusal. `screen.getAllByRole('button').map((b) => b.textContent)` equals `['Generate']`.
    - `a refusal that names no destination shows its words and no button`: `formType="form_121"`, `refusal={{ message: 'Demo refusal with no step.' }}`. The text shows, `queryByRole('button', { name: 'Answer Questions' })` is null, and Generate is present.
    - `a refusal's link is the button even with no answerPath`: `formType="form_106dec"`, the file's existing `refusal` constant (`message: 'Enter your name on the Your Information step.'`, `link: { to: '/intake?step=debtor_info', label: 'Go to Your Information' }`), no `answerPath`. Clicking "Go to Your Information" shows `/intake?step=debtor_info`.
    - The precedence pair (R-4; PR2-1), each card holding both an `answerPath` and a refusal:
      - `a refusal's link wins over the card's answerPath`: `formType="form_122a2"`, `answerPath="/means-test"`, the file's `refusal` constant. `queryByRole('button', { name: 'Answer Questions' })` is null, and clicking "Go to Your Information" shows `/intake?step=debtor_info`.
      - `a refusal that names no destination leaves Answer Questions on the card's answerPath`: `formType="form_108"`, `answerPath="/intake?step=plans"`, `refusal={{ message: 'Demo refusal with no step.' }}`. The text shows, and clicking "Answer Questions" shows `/intake?step=plans`.
  - `FormDashboard.test.tsx` (PL-9):
    - `only the forms answerPathOf names offer Answer Questions on a pending card`, in `where a pending card's Answer Questions goes`:
      - `packetWith({}, Object.keys(FORM_TYPE_METADATA))`, `formsWith()` with no rows, `current_session_id` `'1'`, rendered as `answerQuestionsOf` renders;
      - `expect(Object.keys(FORM_TYPE_METADATA)).toHaveLength(21)`;
      - `await screen.findAllByRole('article')` has length 21, and `getAllByRole('button', { name: 'Generate' })` has length 21 (the exact name, so Generate All is not counted);
      - the accessible names of the cards that hold a `button` named "Answer Questions" equal, as a set, the labels (`FORM_TYPE_METADATA[t].label`) of this written-out list: `['form_101a', 'form_103a', 'form_103b', 'form_107', 'form_108', 'form_122a1', 'form_122a1_supp', 'form_122a2']`. The list is written out, never read from `answerPathOf` (Rule 10, R1-5).
    - `below the median the 122A-1 card offers Generate and no Answer Questions` replaces `below the median, the 122A-1 card still goes to its own questions`. The packet is `['form_101', 'form_121', 'form_122a1']`. In the card named `Form 122A-1 - Means Test`, `getByRole('button', { name: 'Generate' })` is present and `queryByRole('button', { name: 'Answer Questions' })` is null.
    - `with the Supp as its partner, the 122A-1 card offers Generate and no Answer Questions`, new, in `Form 122A-1 with the Supp` (PR1-2):
      - `packetWith({ outcome: 'military_exclusion', family_size: 4, tables_gap: null, open_on: null }, SUPP_PACKET)`, `formsWith()`, `renderWithWhere()`;
      - in the card named `CARD_1`, `getByRole('button', { name: 'Generate' })` is present and `queryByRole('button', { name: 'Answer Questions' })` is null;
      - in the card named `SUPP_CARD`, `getByRole('button', { name: 'Answer Questions' })` is present. The carried test `sends a pending Supp card’s Answer Questions to Amounts Owed` pins where it goes.
    - `a pending card refused with no named fix shows the refusal and no button`, in `when a form's Generate or Download is refused`: Generate replies 422 `{ form_type: 'form_121', error: 'Demo refusal with no step.' }`. After `generateOne(await cardOf(PENDING))`, the card shows the text, holds no `Answer Questions` button, and still shows Generate.
    - `offers no link for a page it has no words for, such as /ask/constructor` becomes `it.each(['/ask/form_107', '/ask/constructor'])('offers no link for a page it has no words for, such as %s', …)`, with its body unchanged but for the error's `page`, which becomes the row's value: the alert has no link and says "You can try generating them individually below.".
    - `names each page that fixes a form Generate All refused` loses its `form_107` / `/ask/form_107` error and link: three errors, `total_errors: 3`, three links. The comment above it drops "and Form 107's asked answers".
    - The comments above the 108 test (`:608`), the 107 test (`:642-643`), the 103A test (`:661-662`) and the Supp test (`:3477`) say "its questions are on …" with no `/ask`.
- [ ] **Step 2: Run them red.** `fe.sh npx vitest run --maxWorkers=2 src/App.test.tsx src/components/forms/__tests__/FormCard.test.tsx src/pages/__tests__/FormDashboard.test.tsx`. Expected:
  - both signed-in old-link tests fail, because the `Your Court Forms` heading never appears or the pathname stays put. `/ask/form_107` renders AskModulePage, and `/sofa` renders nothing. For `/ask/form_107`, an uncaught error from AskModulePage's fetch of the unmocked ui-spec URL (MSW's `onUnhandledRequest: 'warn'`, `src/test/setup.ts`) also counts as this test's red (PR1-18);
  - the signed-out `/sofa` test fails on the `Welcome back` heading and the pathname, which stays `/sofa`. The signed-out `/ask/form_107` test is green on arrival, since AskModulePage's route already sits in the `ProtectedRoute` block;
  - the FormCard and dashboard I8 tests fail on the button that is still there, the Supp-partner test included (the 122A-1 card's fallback is `/ask/form_122a1`). FormCard's precedence pair is green before and after the change, since the old expression already puts the refusal's link first; its red is Step 4's;
  - the `it.each` `/ask/form_107` row fails on the "Answer the questions for Form 107 - Financial Affairs" link.

  Three guards are green before the change. Show each red once, then revert:
  - the all-types test's two count assertions, by serving `Object.keys(FORM_TYPE_METADATA).slice(1)`;
  - both signed-out tests, by changing `ProtectedRoute.tsx`'s `<Navigate to="/login" replace />` to `to="/"`. Each then lands on the landing page.

  The ledger gets each red line.
- [ ] **Step 3: Implement** as in Interfaces:
  - delete the four files;
  - remove the ask-module API and types;
  - edit `App.tsx`, `FormCard.tsx` and `FormDashboard.tsx`;
  - in `test_rule_fixes.py`:
    - the docstring's "an asked answer on its form's questions page" becomes "an asked answer on the step or page that asks it";
    - `_pages()` returns `set(re.findall(r"'(/[^']*)':", labels))` alone, with its docstring saying so, and the `ask` search, its assert and the questions set go;
    - the comment in `test_every_fix_is_a_step_or_page_the_dashboard_links` drops "or the questions pages' prefix in fixLink".
- [ ] **Step 4: Run them green.**
  - The whole vitest suite (`fe.sh npx vitest run --maxWorkers=2`), `tsc`, then eslint and prettier on the touched files.
  - Four guards green on arrival or by the change, each shown red by one mutation on the code as built, then reverted (Global Constraints):
    - `const destination = answerPath ?? refusal?.link?.to;`: `a refusal's link wins over the card's answerPath` goes red at the pathname (`/means-test`) (PR2-1);
    - `const destination = refusal ? refusal.link?.to : answerPath;`: `a refusal that names no destination leaves Answer Questions on the card's answerPath` goes red, with no Answer Questions button;
    - ` replace` dropped from I16's line: the signed-in `/ask/form_107` test goes red at `depth + 2` (PR2-4);
    - ` replace` dropped from I17's line: the signed-in `/sofa` test goes red the same way.
  - `pt.sh apps/forms/tests/test_rule_fixes.py --ds=config.settings.test -q`.
  - `/usr/bin/grep -rn "/ask\|AskModule\|DynamicForm\|askModules" frontend/src` finds exactly these, and nothing else (PR2-7):
    - `App.tsx`: I16's line;
    - `App.test.tsx`: the two `renderAt('/ask/form_107')` lines (the signed-in and the signed-out test);
    - `FormDashboard.test.tsx`: the `it.each` row line or lines holding `'/ask/form_107'` and `'/ask/constructor'`.

    Any other hit is a missed Step 1 or Step 3 edit. At 3eb4032 those are `FormCard.test.tsx` `:117` (the old title) and `:139`; `FormDashboard.test.tsx` `:608`, `:642`, `:662`, `:1647`, `:1666`, `:1706`, `:1711`, `:2685` and `:3477`; `FormDashboard.tsx` `:104`, `:114-115` and `:491-495`; `FormCard.tsx` `:49` and `:164`; `App.tsx` `:24` and `:85`; and `client.ts` `:795` and `:820`.
  - `/usr/bin/grep -rn "answers/bulk\|ui-spec" frontend/src frontend/e2e` finds nothing. At 3eb4032 only `client.ts` names them, and no MSW handler does. The ledger records this run as R-2's evidence for the frontend (PR1-11).
  - `/opt/local/bin/git status --short` doesn't list `ProtectedRoute.tsx`, so Step 2's mutation is reverted.
- [ ] **Step 5: Pre-commit checks.** `ruff check` and `ruff format --check` on `test_rule_fixes.py`. eslint and `prettier --check` on the touched TypeScript, against Step 0's baselines.
- [ ] **Step 6: Commit.** Stage by path with `/opt/local/bin/git add`:
  - `frontend/src/App.tsx`, `frontend/src/App.test.tsx`;
  - `frontend/src/api/client.ts`, `frontend/src/types/api.ts`;
  - `frontend/src/components/forms/FormCard.tsx`, `frontend/src/components/forms/__tests__/FormCard.test.tsx`;
  - `frontend/src/pages/FormDashboard.tsx`, `frontend/src/pages/__tests__/FormDashboard.test.tsx`;
  - `backend/apps/forms/tests/test_rule_fixes.py`;
  - and, with `/opt/local/bin/git rm`, the four deleted files.

  Then `/opt/local/bin/git commit -m "Forms 4i-ii Task 1 (T1): The ask pages leave the app, old links land on the dashboard, and a pending card's button needs a destination (I8, I16, I17)"`.
- [ ] **Step 7 (controller): E2E.** `zsh $J/e2e-one.sh all 4i-ii-t1`, before Task 2's pre-run. The routes and the dashboard changed. DIG-523 is the known red.

---

### Task 2: The answers/bulk and ui-spec endpoints are gone, and a ui block no longer loads (T2)

Backend only. It runs after Task 1 has removed the endpoints' only caller.

Rulings carried: R-1, R-2, R-7.

**Before dispatch (controller):** Pre-run A on Task 1's commit (D§11). Apply by hand both Task 2's and Task 3's source deletions:
- the endpoints, `UIFieldSpec` and `FieldSpec.ui`;
- `fill_resolver.py`'s `FormAnswer` reader, prefetch and `answer:` branches;
- the four predicates, `_form_answer_predicate` and `joint_filer_check`;
- every `answer_cache`;
- `"answer:"` in `_BINDING_NAMESPACES`.

Then run the whole backend with no `-m`. List each red file in the Task 2 or the Task 3 brief, under the task whose deletion names its symbol.

**Files** (at 3eb4032):
- Delete: `backend/apps/intake/tests/test_bulk_answers.py`; `backend/apps/forms/tests/test_schema_views.py`.
- Modify:
  - `backend/apps/forms/views.py`: the `NotFound` import (`:19`), the `APIView` import (`:22`) and `FormSchemaUIView` (`:788-848`);
  - `backend/apps/forms/urls.py`;
  - `backend/apps/forms/schema.py`: `UIFieldSpec` (`:35-49`), `FieldSpec.ui` (`:76`) and `load_schema`'s field loop (`:220-223`);
  - `backend/apps/intake/views.py`: `FormAnswer,` (`:47`) and `BulkAnswerPayloadSerializer,` (`:61`) in the imports, and `IntakeSessionViewSet.bulk_answers` (`:430-459`);
  - `backend/apps/intake/serializers.py`: `BulkAnswerItemSerializer` and `BulkAnswerPayloadSerializer` (`:2418-2435`);
  - `backend/apps/intake/models.py`: `IntakeSession.reopen`'s docstring (`:65-66`) only.
- Tests:
  - `backend/apps/intake/tests/test_completion.py`: the docstring (`:1-8`), and `test_form_answers_leave_a_completed_intake_complete` (`:1272-1292`);
  - `backend/apps/forms/tests/test_form_views.py`: the end of the file;
  - `backend/apps/forms/tests/test_schema.py`: `test_load_schema_with_ui_metadata` (`:55-97`);
  - each red file pre-run A listed for Task 2.

**Interfaces:**
- Consumes: Task 1 (no frontend caller of either endpoint).
- Produces:
  - `forms/urls.py`'s `urlpatterns = router.urls`, with no `path` import;
  - `FieldSpec` with no `ui` field;
  - `load_schema` builds `fields.append(FieldSpec(**field_data))`, so an unexpected key raises `TypeError`;
  - no `bulk_answers` action;
  - `reopen()`'s docstring sentence reads "The filing fee, exemptions and means-test pages are not intake data and never call this."

- [ ] **Step 0: Check for drift.**
  - `/usr/bin/grep -rn "FormSchemaUIView\|UIFieldSpec\|bulk_answers\|BulkAnswer\|ui-spec\|answers/bulk" backend/apps` finds only this task's files.
  - `/usr/bin/grep -c '"ui"' data/forms/schemas/*.json` is 0 for every schema.
  - `/usr/bin/grep -n "NotFound\|APIView" backend/apps/forms/views.py` shows only the two imports and `FormSchemaUIView`'s uses.
- [ ] **Step 1: Write the failing tests.**
  - `test_completion.py`:
    - The docstring's last sentence becomes "The filing fee, exemptions and means-test pages are not intake data and never reopen it."
    - `test_the_old_answers_endpoint_is_gone_and_a_completed_intake_stays_complete(filer, completed)` replaces `test_form_answers_leave_a_completed_intake_complete`. It posts the same body to `_session_url(completed, "answers/bulk/")`: `{"answers": [{"form_type": "form_103b", "binding": "answer:form_103b.paid_anyone_for_services", "value": "Yes"}]}`, `format="json"`. Then `status_code == 404` and `_status(completed) == "completed"`.
  - `test_form_views.py`: `test_the_ui_spec_endpoint_is_gone(api_client, unauth_client)` asserts `api_client.get("/api/forms/schema/form_101/ui-spec/").status_code == 404` and the same for `unauth_client`. The view had `permission_classes = []`.
  - `test_schema.py`: `test_a_schema_field_with_a_ui_block_is_refused_at_load(tmp_path, settings)` replaces `test_load_schema_with_ui_metadata`. It writes the same tmp schema with its `"ui"` block, then `with pytest.raises(TypeError, match="ui"): load_schema("test_form")`.
- [ ] **Step 2: Run them red.** `pt.sh apps/intake/tests/test_completion.py apps/forms/tests/test_form_views.py apps/forms/tests/test_schema.py --ds=config.settings.test -q`. Expected:
  - the bulk endpoint gives 200, not 404;
  - the ui-spec endpoint gives 200 for both clients;
  - the ui schema loads.

  If the bulk endpoint gives 405, the action is still routed, and the test stays red until it goes.
- [ ] **Step 3: Implement** the deletions as in Files. After them, `ruff check` on each touched file is clean. Remove exactly the imports ruff then names as unused, and nothing else.
- [ ] **Step 4: Run them green.**
  - By path: `test_completion.py`, `test_schema.py`, `apps/forms/tests/test_checks.py`, `test_form_views.py`, and pre-run A's Task 2 files.
  - Then `pt.sh apps/forms apps/intake --ds=config.settings.test -q -m "not slow"`.
  - `check`, then `makemigrations --check --dry-run`, which prints "No changes detected" (R2-14's baseline re-check before Task 4). Its output goes in the ledger.
- [ ] **Step 5: Pre-commit checks.** ruff on every touched Python file.
- [ ] **Step 6: Commit.** Stage by path with `/opt/local/bin/git add`:
  - `backend/apps/forms/views.py`, `backend/apps/forms/urls.py`, `backend/apps/forms/schema.py`;
  - `backend/apps/intake/views.py`, `backend/apps/intake/serializers.py`, `backend/apps/intake/models.py`;
  - `backend/apps/intake/tests/test_completion.py`, `backend/apps/forms/tests/test_form_views.py`, `backend/apps/forms/tests/test_schema.py`;
  - plus each swept file;
  - and, with `/opt/local/bin/git rm`, the two deleted test files.

  Then `/opt/local/bin/git commit -m "Forms 4i-ii Task 2 (T2): The answers/bulk and ui-spec endpoints are gone, and a ui block no longer loads"`.

---

### Task 3: Nothing reads FormAnswer, and an answer: binding is an unknown namespace at startup (T3)

Backend only. Every non-test reader goes, so Task 4 can delete the models.

Rulings carried: R-1, R-2, R-8, R-9, R-10; P8.

**Files** (at 3eb4032):
- Modify:
  - `backend/apps/forms/services/fill_resolver.py`:
    - the models import (`:71`);
    - `resolve_binding`'s docstring line `"answer:<form_type>.<key>" → …` (`:480`) and its `answer:` branch (`:502-505`);
    - `_section_applies` (`:568-574`);
    - `binding_fix`'s `answer:` branch (`:625-629`);
    - in `_resolve_parts`, the `FormAnswer` prefetch with its comment (`:1001-1002`) and the two `_section_applies` calls (`:1008`, `:1023`).
  - `backend/apps/forms/services/derivations.py`:
    - `_means_parts_1_and_2_print`;
    - the lambdas of `_PETITION_PREDICATES`, `_DEBT_NATURE_PREDICATES`, `_MEANS_ROUTE_PREDICATES`, `_SUPP_PREDICATES` and `_SCHEDULE_I_PREDICATES`;
    - `_affairs_rows_under_yes`'s returned lambda;
    - `_affairs_l6_rows`;
    - `DERIVATIONS["joint_filer_check"]` (`:1711-1713`);
    - `_form_answer_predicate` (`:2169-2179`);
    - `PREDICATES`' four FormAnswer entries (`:2183-2194`).
  - `backend/apps/forms/schema.py`: `"answer:",` in `_BINDING_NAMESPACES` (`:297`).
- Tests:
  - `backend/apps/forms/tests/test_fill_resolver.py` (`:20-25`, `:44-50`, `:184-217`, `:518`);
  - `backend/apps/forms/tests/test_checks.py` (`_makes_asked_on_ask_page`, `:1290-1295`; its case, `:1423-1434`; one new test);
  - `backend/apps/forms/tests/test_rule_fixes.py` (the `answer` case `:263` and its id `:275`);
  - `backend/apps/forms/tests/test_form_107_schema.py` (`RETIRED_FORM_ANSWER_PREDICATES` and its test, `:150-173`);
  - each red file pre-run A listed for Task 3.

**Interfaces:**
- Consumes: Task 2's tree.
- Produces:
  - `_section_applies(field: FieldSpec, session: IntakeSession) -> bool` calls `pred(session)`.
  - Every `PREDICATES` value takes the session alone. `_means_parts_1_and_2_print(session: IntakeSession) -> bool` and `_affairs_l6_rows(session: IntakeSession) -> bool` drop `answer_cache`. `_PETITION_PREDICATES`' builder lambda is `lambda s, key=key, value=value: …`.
  - `/usr/bin/grep -rc answer_cache backend/apps --include=*.py` is 0 in every file (30 in `derivations.py` and 4 in `fill_resolver.py` today).
  - `resolve_binding("answer:…", session)` reaches its last `raise ValueError(f"unrecognized binding: {binding!r}")`.
  - `binding_fix("answer:…")` reaches its `return {}`.
  - `validate_form` reports a field bound `answer:…` as forms.E007 `'<pdf_field>': unknown binding namespace '<binding>'`, prefixed with `<form_type>: `.
  - `fill_resolver.py` imports `AssetInfo, IntakeSession` from `apps.intake.models`, and nothing in `backend/apps` outside tests and models imports `FormAnswer`.

- [ ] **Step 0: Check for drift.**
  - `/usr/bin/grep -c '"answer:' data/forms/schemas/*.json` is 0 for every schema.
  - A one-line count of `step2_verification.json` rows whose `producer` starts `asked:answer:` or `binding:answer:` prints 0.
  - `/usr/bin/grep -rn --include=*.py --include=*.json "has_insider_payments\|has_prior_bankruptcy\|has_joint_filer\|has_address_history\|joint_filer_check" backend/apps data/forms/schemas` finds only `derivations.py`, `test_form_107_schema.py` and `test_oracle_tier2.py:318` (PR2-10). That last hit, `"rule:full_name (conditional_on has_joint_filer)"`, is a producer spelling in `test_an_audit_row_spelled_loosely_joins_the_binding_it_names`'s parameters, audit-join data and no registry reference, beside its `"binding:answer:schedule_c.statute_2.2"` row (`:323-324`). Both are carried, untouched. (The `--include`s keep `__pycache__`'s `.pyc` out.)
  - The `answer_cache` counts are 30 and 4.
- [ ] **Step 1: Write the failing tests.**
  - `test_fill_resolver.py`:
    - `FormAnswer` leaves the models import.
    - `test_resolve_answer_binding` and `test_resolve_answer_binding_missing_returns_empty` become `test_a_retired_answer_binding_is_refused_rather_than_read_blank(session)`: `with pytest.raises(ValueError, match="unrecognized binding"): resolve_binding("answer:form_107.q9", session)`.
    - `_answer` and `_box` are re-pointed (R-10). `_box(**kw)` becomes `_field(type="checkbox", source="derived", rule="demo_answer", **kw)`. Each of the four `_emit` tests replaces its `_answer(session, v)` with `monkeypatch.setitem(DERIVATIONS, "demo_answer", lambda s: v)`, adding a `monkeypatch` argument. The tests keep their names, values (`"Yes"`, `"false"`, `"Chapter_7"`, `"maybe"`) and assertions (`{"Box": "/Yes"}`, `"Box" not in`, `"/Chapter 7"`, `UnmappedChoice`). `DERIVATIONS` is imported from `apps.forms.services.derivations`.
    - `test_a_bindings_fix_comes_from_its_namespace`'s first row becomes `("answer:form_101.mailing_zip", {})`.
  - `test_checks.py`:
    - `_makes_asked_on_ask_page` becomes `_makes_bound_to_a_scalar`. It binds what the old helper bound to `answer:schedule_a_b.make` to `exemptions.line_1`: each slot with `f["repeat"] == "ab_line_3"` whose binding ends with `name`, and column 0. Its case expects exactly this one tuple (PR1-6, R1-20):

      ```python
      ("forms.E007", f"{_AB}: sheet column 'Make' binds 'exemptions.line_1', not a household.dependents[].<attr>, income.statement[].<attr>, assets.line_<key>[].<attr>, means.line_<key>[].<attr>, claims.<list>[].<attr>, petition.<key>[].<attr>, schedule_i.<key>[].<attr> or affairs.<list>[].<cell> list")
      ```

      Read from `schema.py` at 3eb4032:
      - column 0 and the make slots bind one value, so the sheet checks for a column no slot binds and a slot no column prints both pass;
      - `schema.py` checks an `exemptions.` binding only against `_BINDING_NAMESPACES`;
      - only `_LIST_BINDING.fullmatch` refuses column 0.

      Binding the column alone is no fallback. It adds "sheet column 'Make' binds 'exemptions.line_1', which no slot of the group binds" and "no sheet column prints 'affairs.l6_rows[].name', which a slot of the group binds" (PR1-22). The case passes before and after Task 3's code, since it tests the column check, not the namespace. Any other error list stops the task for a controller ruling. Don't try another binding.
    - `test_an_answer_binding_is_an_unknown_namespace_at_startup(schema_copy)`: `_edit(schema_copy, "form_106dec", lambda d: _field(d, "check1").update(binding="answer:form_101.paid_non_attorney_preparer"))`. Then `_errors("form_106dec") == [("forms.E007", "form_106dec: 'check1': unknown binding namespace 'answer:form_101.paid_non_attorney_preparer'")]`. The list is exact, read from `schema.py` at 3eb4032, so no run decides it (PR2-8): `check1` has no `repeat`, so no group check reads it; E006 counts writers by `pdf_field`, and the binding change adds none; the prefix checks after the field loop read only `petition.`, `schedule_i.` and `affairs.` bindings; and the field loop's only binding test is the namespace test (`if f.binding is not None and not f.binding.startswith(_BINDING_NAMESPACES)`). Equality is kept: a second error from an `answer:` binding would itself be a defect. The ledger records the red run's list (`[]`) and the green run's.
  - `test_rule_fixes.py`: the `_field("asked", binding="answer:form_107.gift_description")` case and its `"answer"` id go together.
  - `test_form_107_schema.py`:
    - `RETIRED_FORM_ANSWER_PREDICATES` gains `"has_insider_payments"`, `"has_prior_bankruptcy"`, `"has_joint_filer"` and `"has_address_history"`, giving 12 names.
    - `test_no_schema_names_a_retired_form_answer_predicate` becomes `test_nothing_registers_the_ask_pages_predicates_or_rule`. None of the 12 is a key of `PREDICATES`, `"joint_filer_check"` is not a key of `DERIVATIONS`, and no schema JSON's text contains any of the 13. Its comment says P8 deleted the last four, with `joint_filer_check`, in 4i-ii.
- [ ] **Step 2: Run them red.** `pt.sh apps/forms/tests/test_fill_resolver.py apps/forms/tests/test_checks.py apps/forms/tests/test_form_107_schema.py --ds=config.settings.test -q`. Expected:
  - the retired-binding test fails, because it returns `""`;
  - the fix row gives `{"page": "/ask/form_101"}`;
  - the startup test gives `[]`;
  - the registry test fails, because the four predicates and the rule are registered;
  - the four re-pointed `_emit` tests and the `_makes_bound_to_a_scalar` case pass, since they test the engine and the column check, not the namespace.
- [ ] **Step 3: Implement** as in Files and Interfaces:
  - in `_resolve_parts`, the two calls become `_section_applies(f, session)`;
  - delete each `answer_cache` keyword in `derivations.py` (19 mentions outside `_form_answer_predicate` and the four entries, which go whole);
  - remove `"answer:",` from `_BINDING_NAMESPACES`.

  `test_form_101_schema.py`'s two `_section_applies` callers already pass the session alone.
- [ ] **Step 4: Run them green.**
  - By path:
    - `test_fill_resolver.py`, `test_checks.py`, `test_rule_fixes.py`, `test_form_107_schema.py`, `test_form_101_schema.py`;
    - `apps/forms/tests/test_affairs_cells.py`, `test_petition_derivations.py`, `test_form_122a1_supp_schema.py`;
    - `apps/forms/tests/test_oracle_tier2.py` (2288 holds), `test_consumer_debts_and_paid_help.py`;
    - pre-run A's Task 3 files.
  - Then `pt.sh apps/forms --ds=config.settings.test -q -m "not slow"`, and `check`.
  - The `answer_cache` count prints 0 everywhere. That grep is the pin for "every predicate takes the session alone", and no signature test is added (PR1-12): `_section_applies` calls `pred(session)`, so a predicate that kept an unused `answer_cache=None` would still work, and a test of parameter names would break on a harmless refactor (Rule 10).
  - The full backend run of this commit is pre-run B, before Task 4 (Global Constraints, "Full backend runs").
- [ ] **Step 5: Pre-commit checks.** ruff on every touched Python file.
- [ ] **Step 6: Commit.** Stage by path with `/opt/local/bin/git add`:
  - `backend/apps/forms/services/fill_resolver.py`, `backend/apps/forms/services/derivations.py`, `backend/apps/forms/schema.py`;
  - `backend/apps/forms/tests/test_fill_resolver.py`, `backend/apps/forms/tests/test_checks.py`, `backend/apps/forms/tests/test_rule_fixes.py`, `backend/apps/forms/tests/test_form_107_schema.py`;
  - plus each swept file.

  Then `/opt/local/bin/git commit -m "Forms 4i-ii Task 3 (T3): Nothing reads FormAnswer, and an answer: binding is an unknown namespace at startup"`.

---

### Task 4: The four tables are counted and dropped (T4)

The models go, and one migration counts each table into the audit log before dropping it (I13).

Rulings carried: R-11, R-12, R-13, R-14; I13; P9.

**Before dispatch (controller):** Pre-run B on Task 3's commit (D§11, R2-12).
- In the scratch tree, delete the four model classes and run `zsh $J/py.sh manage.py makemigrations intake --name drop_form_answers_and_sofa_tables --settings=config.settings.test`. Then run the whole backend with no `-m`.
- Sort the reds into two groups: those this task's deletion explains (a test importing a deleted model, a test the drop reaches), and any other. Any other red is a Task 2 or Task 3 slip. It goes back to that task as a fix commit on top of Task 3 before this task is dispatched, and pre-run B is repeated.
- Read the scratch migration. Any operation other than dropping the four models (a `DeleteModel` of each, and `AlterUniqueTogether` or `RemoveField`s on them) stops the task for a controller ruling (R2-14).
- The brief lists the explained reds.

**Files** (at 3eb4032):
- Create: `backend/apps/intake/migrations/0056_drop_form_answers_and_sofa_tables.py` (written by `makemigrations`, then edited as Step 3 says).
- Modify: `backend/apps/intake/models.py`: `SOFAReport`, `SOFAPriorIncome`, `SOFACreditorPayment` and `FormAnswer` (`:2180-2238`).
- Tests:
  - `backend/apps/intake/tests/test_data_migrations.py` (the constants, then five tests at the end);
  - `backend/apps/forms/tests/test_consumer_debts_and_paid_help.py`: `FormAnswer,` in the import (`:37`), `_answer` (`:145-146`), and `test_form_107_names_the_helper_the_filer_named_once_for_every_form` (`:415-420`);
  - `backend/apps/forms/tests/test_form_107_schema.py`:
    - the docstring's sentence "An old SOFA report, whose tables stay until 4i, and an answer the old questions pages stored for lines 1-12, change nothing the form prints." (`:8-9`);
    - `from apps.forms.registry import build_field_values` (`:22`), whose only uses go with the two tests (R2-1);
    - the models import, which becomes `DebtorInfo, IntakeSession` (`:29-36`);
    - `test_an_old_sofa_report_alone_changes_nothing_form_107_prints` and `test_an_old_form_107_answer_and_an_old_report_change_nothing_form_107_prints` (`:85-116`);
  - `backend/apps/intake/tests/test_completion.py`: `SOFACreditorPayment` and `SOFAReport` in the models import (`:50-51`; `Decimal` stays), and `test_a_session_with_an_old_sofa_report_still_deletes` (`:1299-1310`);
  - each explained red file from pre-run B.

**Interfaces:**
- Consumes: Task 3 (no non-test reader of the four models).
- Produces:
  - `apps.intake.models` has no `SOFAReport`, `SOFAPriorIncome`, `SOFACreditorPayment` or `FormAnswer`;
  - `IntakeSession` has no `sofa_report` or `form_answers` relation;
  - migration `0056_drop_form_answers_and_sofa_tables` has dependencies `[("intake", "0055_exemptionanswers_funds_available"), ("audit", "0003_fix_user_agent_default")]`, and its `operations` are `[migrations.RunPython(count, migrations.RunPython.noop), *<makemigrations' operations, in their generated order>]`.

  The module-level names are binding (D§4):

  ```python
  TABLES = (  # (model, table), children before their parent, as the drop runs
      ("FormAnswer", "form_answers"),
      ("SOFACreditorPayment", "sofa_creditor_payments"),
      ("SOFAPriorIncome", "sofa_prior_income"),
      ("SOFAReport", "sofa_reports"),
  )


  def count(apps, schema_editor):
      AuditLog = apps.get_model("audit", "AuditLog")
      for model, table in TABLES:
          n = apps.get_model("intake", model).objects.count()
          AuditLog.objects.create(
              user=None, action="retired_table_dropped", resource_type=table, details={"count": n}
          )
  ```

  - The module docstring says, in `forms/0010_count_form_101_filed_on_0624.py`'s style:
    - the four tables go (4i-ii, I13);
    - one `AuditLog` row each is written first, holding only the count and no value, id or session;
    - the reverse recreates them empty and keeps the audit rows;
    - this migration is the point after which the rows exist only in backups taken before it;
    - to roll code back past 4i-ii, first run `migrate intake 0055` with 4i-ii's code, then deploy the older code. That code's graph has no `0056`, so its own `migrate` leaves the tables dropped, and it reads `form_answers` on every form resolve (PR1-7);
    - on Heroku, the first step is `heroku run python manage.py migrate intake 0055` while the 4i-ii release is live. `heroku releases:rollback` alone is the older deploy: its release phase runs the older code's `migrate`, which skips the applied `0056` it doesn't know, so `0056` stays applied and the tables stay dropped (PR2-14);
    - re-applying it after an undo writes four more rows, each counting the recreated table, so a database that was rolled back and redeployed holds more than one set (PR1-24).
  - `resource_id` is left at its default (null).
  - `test_data_migrations.py` gains these constants, beside the others:
    - `BEFORE_DROP = [("intake", "0055_exemptionanswers_funds_available"), ("audit", "0003_fix_user_agent_default")]`;
    - `TABLES_DROPPED = [("intake", "0056_drop_form_answers_and_sofa_tables"), ("audit", "0003_fix_user_agent_default")]`.

    The audit node is named in both, because a state without it has no `AuditLog`.

- [ ] **Step 0: Check for drift.**
  - `/usr/bin/grep -rn "FormAnswer\|SOFAReport\|SOFAPriorIncome\|SOFACreditorPayment\|sofa_report\|form_answers" backend/apps --include=*.py`, outside `migrations/`, finds only `models.py` and this task's test files.
  - The newest intake migration is `0055`.
- [ ] **Step 1: Write the failing tests.**
  - In `test_data_migrations.py`, after `BEFORE_DROP` and `TABLES_DROPPED`. Each sqlite test is `@pytest.mark.slow` and takes `migrate`. Rows are planted through the historical apps on `_session(apps)`. The `AuditLog` reads filter `action="retired_table_dropped"` and order by `pk`.
    - `test_dropping_the_retired_tables_logs_each_tables_row_count_and_no_values`:
      - `apps = migrate(BEFORE_DROP)`; delete every `AuditLog` of that action;
      - plant two `FormAnswer` rows (`field_key` `"q1"` and `"q2"`, `form_type="form_107"`, `value="Demo answer"`), one `SOFAReport`, three `SOFAPriorIncome` (`source="Demo wages"`, years 2023-2025, `gross_amount=Decimal("100.00")`) and no `SOFACreditorPayment`;
      - `after = migrate(TABLES_DROPPED)`;
      - then:
        - `[(r.resource_type, r.details, r.user_id) for r in rows] == [("form_answers", {"count": 2}, None), ("sofa_creditor_payments", {"count": 0}, None), ("sofa_prior_income", {"count": 3}, None), ("sofa_reports", {"count": 1}, None)]`;
        - `"Demo"` is in no row's `json.dumps(r.details)`, `r.action` or `r.resource_type`;
        - none of the four tables is in `connection.introspection.table_names()`.
    - `test_undoing_the_drop_brings_the_tables_back_empty_and_keeps_the_counts`:
      - the count test's steps up to its forward run (the audit delete, the plant, `migrate(TABLES_DROPPED)`), then `back = migrate(BEFORE_DROP)`;
      - all four tables are in `table_names()`;
      - each of the four `back.get_model("intake", model).objects.count() == 0`;
      - the four audit rows are still there, with the same `(resource_type, details)`.
    - `test_a_filer_whose_session_had_rows_in_the_dropped_tables_still_deletes`:
      - at `BEFORE_DROP`, plant two `FormAnswer` rows, one `SOFAReport`, one `SOFAPriorIncome` and one `SOFACreditorPayment` (`creditor_name="Demo Bank"`, `total_paid=Decimal("100.00")`) on one session;
      - `migrate(TABLES_DROPPED)`, then `migrate(MigrationExecutor(connection).loader.graph.leaf_nodes())`;
      - `User.objects.get(pk=session.user_id).delete()` raises nothing, and `LiveIntakeSession.objects.filter(pk=session.pk).exists()` is False.
    - `test_dropping_the_retired_tables_on_postgres_logs_each_count_and_a_filer_still_deletes`:
      - `@pytest.mark.postgres` and `@ON_POSTGRES`, the file's own markers, with no `skipif` of its own (R2-8);
      - in this order (R2-13):
        - at `BEFORE_DROP`, delete every `AuditLog` of the action (R-14), then plant as the delete test does;
        - migrate to `TABLES_DROPPED`, and assert the four audit rows as the count test does, with the planted counts (2, 1, 1, 1);
        - migrate to the leaf nodes;
        - the user's delete raises nothing and the session is gone;
        - **then** none of the four tables is in `table_names()`.
    - `test_the_retired_models_are_gone` (not slow, no db): for each of `FormAnswer`, `SOFAReport`, `SOFAPriorIncome` and `SOFACreditorPayment`, `django_apps.get_model("intake", name)` raises `LookupError` and `not hasattr(intake_models, name)`. The imports are `from django.apps import apps as django_apps` and `from apps.intake import models as intake_models`.
  - `test_completion.py`: `test_a_filer_with_a_completed_intake_and_a_debt_still_deletes(filer, completed)` replaces `test_a_session_with_an_old_sofa_report_still_deletes`:
    - `client, user = filer`;
    - `DebtInfo.objects.create(session=completed, creditor_name="Demo Bank", amount_owed=Decimal("100.00"))`;
    - `user.delete()` raises nothing;
    - `IntakeSession.objects.filter(pk=completed.pk).exists()` is False, and `DebtInfo.objects.filter(session_id=completed.pk).exists()` is False.
- [ ] **Step 2: Run them red.** `pt.sh apps/intake/tests/test_data_migrations.py -k "retired or dropped_tables or drop_brings" --ds=config.settings.test -q`. Expected:
  - the three sqlite migration tests fail, because the node `0056` doesn't exist (`NodeNotFoundError` at `migrate(TABLES_DROPPED)`);
  - `test_the_retired_models_are_gone` fails, because the models import;
  - the Postgres twin is selected (`-k retired`) and **skipped** under sqlite (`ON_POSTGRES`), so this run shows no red for it (PR2-2).

  Then run the twin once on Postgres, before Step 3: `zsh $J/ppt.sh "apps/intake/tests/test_data_migrations.py::test_dropping_the_retired_tables_on_postgres_logs_each_count_and_a_filer_still_deletes" -rs`. Expected: **failed, not skipped**, with the same `NodeNotFoundError`. That red proves only that the twin runs on Postgres and needs `0056`; its delete guard's red is Step 5's mutation 1.

  The completion test is green on arrival, so its mutation is Step 5's. Ledger the red lines.
- [ ] **Step 3: Implement.**
  - Delete the four classes.
  - Run `zsh $J/py.sh manage.py makemigrations intake --name drop_form_answers_and_sofa_tables --settings=config.settings.test`.
  - Read the generated file before adding anything. An operation that doesn't drop one of the four models stops the task for a controller ruling. Keep every generated operation in its order. The autodetector orders the parent `SOFAReport` after its children.
  - Then add only:
    1. the docstring;
    2. the audit dependency;
    3. `TABLES` and `count`;
    4. `RunPython(count, noop)` first in `operations`.
  - Edit the three test files as in Files.
- [ ] **Step 4: Run them green.**
  - By path, slow cases included:
    - `apps/intake/tests/test_data_migrations.py`, `test_completion.py`;
    - `apps/forms/tests/test_consumer_debts_and_paid_help.py`, `test_form_107_schema.py`;
    - `apps/forms/tests/test_filed_on_0624_migration.py`, which migrates forms around audit rows;
    - pre-run B's explained files.
  - Then the Postgres twin, once, on the named file: `zsh $J/ppt.sh apps/intake/tests/test_data_migrations.py -rs`. The ledger shows the twin **passed, not skipped** (R1-4), and the file's 16 existing `@pytest.mark.postgres` tests passing, those that migrate back and forward now reversing and replaying `0056` (R2-9). (16 by `grep -c "mark.postgres"` at 3eb4032; D said 15, PR1-21.)
  - `makemigrations --check --dry-run` prints "No changes detected", and its output goes in the ledger. Then `check`.
- [ ] **Step 5: Mutations.** Each runs once, on single test nodes, never the whole file, and is reverted, with its output in the ledger (R1-4, R1-24, R2-13):
  1. **Remove every generated operation that names `formanswer`** from `0056`: its `DeleteModel`, and any `AlterUniqueTogether` or `RemoveField` on it (PR2-11). Both the table and its foreign key to `intake_sessions` then survive, whichever operations `makemigrations` wrote.
     - Must go red: the count test's `table_names()` assertion (`form_answers` is still there).
     - Must go red: the Postgres twin, at the user delete, with an `IntegrityError`: `zsh $J/ppt.sh "apps/intake/tests/test_data_migrations.py::test_dropping_the_retired_tables_on_postgres_logs_each_count_and_a_filer_still_deletes" -rs`. This run is the orphan-table delete guard's proof (Review Focus 4).
     - May stay green: the sqlite delete test. D expects a red at commit under sqlite's deferred foreign keys, but nothing rests on it (PR1-17, PR2-3).
  2. **Move `RunPython(count, noop)` after the drops.** Must go red: the count test, with a `LookupError`. `RunPython` gets the migration state at its own position, which no longer holds the four models once their `DeleteModel`s have run.
  3. **`IntakeSession.user`'s `on_delete` → `models.PROTECT`** (`models.py`). Must go red: `test_a_filer_with_a_completed_intake_and_a_debt_still_deletes`, with `ProtectedError`.

  A mutation marked "must go red" that stays green stops the task. For each mutation the ledger records which tests went red, and on which engine (PR2-3).

  After reverting, re-run the named file on both engines, by `pt.sh` and `ppt.sh`, before committing.
- [ ] **Step 6: Pre-commit checks.** `ruff check` and `ruff format --check` on the migration and every touched test file, with the output in the ledger (R2-1).
- [ ] **Step 7: Commit.** Stage by path with `/opt/local/bin/git add`:
  - `backend/apps/intake/models.py`, `backend/apps/intake/migrations/0056_drop_form_answers_and_sofa_tables.py`;
  - `backend/apps/intake/tests/test_data_migrations.py`, `backend/apps/intake/tests/test_completion.py`;
  - `backend/apps/forms/tests/test_consumer_debts_and_paid_help.py`, `backend/apps/forms/tests/test_form_107_schema.py`;
  - plus each explained file.

  Then `/opt/local/bin/git commit -m "Forms 4i-ii Task 4 (T4): form_answers and the three SOFA tables are counted into the audit log and dropped (I13)"`.

---

### Task 5: Every link and every refusal names a route or a wizard step the app serves (T5)

Tests only: a backend half and a frontend half (P10, S:662), each reading the other side's source.

Rulings carried: R-15 (PL-2), PL-5, PL-6, PL-11; I8, I16, I17.

One task and one commit (D§11, D§12), done in two parts (PL-11). Part A, the backend half, is finished before Part B, the frontend half, starts. Every test here is green on arrival, so the order in each part is: write, run green, then run the named mutations as the red evidence, reverting each (Global Constraints). **The checkpoint between the parts is required (PR2-6):** after Step 3, `/opt/local/bin/git add backend/apps/forms/tests/test_rule_fixes.py`, and the ledger holds Part A's green run, its clause sets and each mutation's red line, before Step 4 starts. If a dispatch runs out before Part B, the controller re-dispatches Part B alone from that staged file and those ledger lines, and the one commit still comes at Step 9.

**Files** (at 3eb4032):
- Modify: `backend/apps/forms/tests/test_rule_fixes.py` (helpers after `_pages`; `test_every_fix_is_a_step_or_page_the_dashboard_links`; `test_no_fix_names_a_route_the_app_no_longer_serves`; three new tests).
- Create: `frontend/src/test/no-dead-links.test.ts`.

**Interfaces:**
- Consumes:
  - Task 1's `_pages()`, its two redirect lines and `answerPathOf`;
  - Task 3's `binding_fix` (`{}` for `answer:`);
  - `WIZARD_STEPS` (`frontend/src/constants/wizardSteps.ts`);
  - `get_all_form_types()`.
- Produces (backend, beside `_wizard_steps` and `_pages`):
  - `_routes() -> set[str]`: the served routes (PL-2), `set(re.findall(r'<Route path="(/[^":]*)" element=\{<(?!Navigate\b)', app))` over `frontend/src/App.tsx`. Its docstring says a redirect is no served route, and that the pattern reads one `<Route …>` line at a time.
  - `_named_steps_and_pages() -> dict[str, dict[str, set[str]]]`: keyed `"a"` … `"f"`, each `{"step": set[str], "page": set[str]}`, built by an AST walk of every `apps/**/*.py` outside `tests/` and `migrations/` (the clauses are in Step 1).
- Produces (frontend):
  - `ROUTES: Set<string>`, `new Set([...appSource.matchAll(/<Route path="(\/[^":]*)" element=\{<(?!Navigate\b)/g)].map((m) => m[1]))`, the backend's pattern;
  - `REDIRECTS: Map<string, string>`, `new Map([...appSource.matchAll(/<Route path="([^"]+)" element=\{<Navigate to="([^"]+)" replace \/>\} \/>/g)].map((m) => [m[1], m[2]]))`;
  - `LINK_PATTERNS: { name: string; pattern: RegExp; sentinel: [file: string, link: string]; floor: number }[]`.

  The route floors (`_routes()` and `ROUTES` at least 10, `REDIRECTS` at least 3, the counts at Task 5's base) turn a wrapped `<Route …>` line into a plain message, not a confusing "not a route" failure (PR1-19).

- [ ] **Step 0: Check for drift.**
  - `/usr/bin/grep -n "path=" frontend/src/App.tsx` shows ten served routes and three redirects (PL-2).
  - `/usr/bin/grep -n "const answerPathOf" frontend/src/pages/FormDashboard.tsx` finds one.
  - Record eslint and prettier baselines.

**Part A: the backend half.**

- [ ] **Step 1: Write the backend tests.**
  - **Backend** (`test_rule_fixes.py`). Each new test skips when `FRONTEND` is absent, as its neighbours do.
    - `test_every_page_the_dashboard_links_is_a_route_the_app_serves`: `len(_routes()) >= 10`, with the message "the route pattern read fewer routes than App.tsx serves; a <Route> line may have wrapped"; `_pages()` is non-empty; and `_pages() <= _routes()`.
    - `test_every_fix_is_a_step_or_page_the_dashboard_links`, extended (R1-3). `fixes` also gains:
      - `binding_fix(column.binding)`, and `binding_fix(b)` for each `b` in `column.covers or []`, for every sheet column of every group of every schema;
      - `binding_fix(f.binding)` for every field, of any type, whose `source != "derived"` and whose `binding` is set.

      A derived box stays out, since `fix_for` on a derived checkbox may have no `RULE_FIXES` entry.
    - `test_every_step_and_page_the_backend_names_is_one_the_app_serves`. The steps of every clause are a subset of `_wizard_steps()` and the pages a subset of `_pages()`, and **each clause collects at least one constant** (R2-11). Each assert names its clause, so a mutation's red says which clause caught it: with `named = _named_steps_and_pages()`, `steps = _wizard_steps()` and `pages = _pages()`, for each `clause, found in named.items()`, `assert found["step"] | found["page"], f"clause ({clause}) found no constant"`, `assert found["step"] <= steps, (clause, found["step"] - steps)` and `assert found["page"] <= pages, (clause, found["page"] - pages)`. `_named_steps_and_pages()` collects each string constant that is:
      - (a) a `step=` or `page=` keyword value in any call;
      - (b) the second positional argument of a call to `Gap` or `ClaimStepGap`, which is a step;
      - (c) the value assigned to a name or attribute named `step`, `STEP`, `page` or `PAGE` (`Assign` or `AnnAssign`, class bodies included), when the value is a string constant, or a conditional expression whose branches are string constants or such conditionals, recursively. Any other value is skipped, never searched;
      - (d) the value under a constant `"step"` or `"page"` key in a dict literal;
      - (e) the argument a call by bare name passes to a parameter named `step` or `page` of a function defined in the same module, nested `def`s included, by keyword or by position;
      - (f) the constant at the position of a field named `step` or `page` in a call to a `namedtuple` the same module assigns from a constant field string.

      The docstring names what holds the step sources the walk doesn't read:
      - `PETITION_STEP_OF_KEY` (`test_answer_records.py`);
      - `_PETITION_FIXES` and `_AFFAIRS_FIXES`, which are spread into `RULE_FIXES` and checked by the test above;
      - `record_step`'s branches (`test_every_step_a_namespace_names_is_a_wizard_step`).

      It also says a comparison such as `g.step == "debtor_info"` is no link.
    - `test_the_dashboards_form_types_are_the_registrys`: every `'(\w+)'` between `export type FormType =` and its first `;` in `frontend/src/types/api.ts` equals `set(get_all_form_types())`, and both have 21 members (R1-5).
    - `test_no_fix_names_a_route_the_app_no_longer_serves` keeps its two asserts and gains:
      - `binding_fix("answer:form_107.q1") == {}`;
      - no `page` that starts `/ask` or `/sofa` in any of `RULE_FIXES.values()`, `fix_for(f)` over every field of every schema with `f.type in ("text", "choice") or f.source != "derived"`, or `binding_fix` over every sheet column and `covers` entry. The filter is needed because `fix_for` reads `RULE_FIXES[field.rule]` for a derived field, and a derived checkbox or radio may have no entry (R1-3), so an unfiltered sweep raises `KeyError`.
- [ ] **Step 2: Run the backend half green.** `pt.sh apps/forms/tests/test_rule_fixes.py --ds=config.settings.test -q`. Each test is green on arrival. The ledger lists, from the first green run, each clause's step and page sets beside the expected sets below. A constant that is neither a wizard key nor a `PAGE_LINK_LABELS` page stops the task for a controller ruling, with no allowlist added (D§6).

  The expected sets per clause, from greps at 3eb4032 that Tasks 2-4 don't change:
  - (a) steps `debts`, `debtor_info`, `review`, `income_info`, `contracts`; pages `/filing-fee`, `/exemptions`, `/means-test`;
  - (b) `contracts`, `expense_info`, `debtor_info`, `take_home_pay`, `plans`, `assets`, `debts`, `codebtors`;
  - (c) `income_info` and `/intake` (`cmi.py`'s `IncomeNotSplit.step`, `views.py`'s `IntakeNotFinished.page`), `assets`, `debtor_info`, `debts`, `review`, `expense_info`;
  - (d) steps `income_info`, `expense_info`, `debts`, `assets`, `debtor_info`, `codebtors`, `take_home_pay`, `plans`, `contracts`, `review`; pages `/filing-fee`, `/exemptions`, `/means-test`, `/documents`;
  - (e) `debts`, `contracts`, `plans` (`intentions.py`'s `check`); `debtor_info`, `assets`, `debts`, `contracts` (`petition.py`'s `_detail` and `_too_long`);
  - (f) `last_few_years_1`, `last_few_years_2` (`affairs.py`'s `AffairsPart`).

  Their union is all 12 `WIZARD_STEPS` keys and exactly the five `PAGE_LINK_LABELS` pages. The tests assert subsets, never these sets (Rule 10).
- [ ] **Step 3: The backend half's mutations (its red evidence).** Each runs once on `test_rule_fixes.py`, is seen red and reverted, with its output in the ledger. A mutation that stays green stops the task.
  - **The walk, one per clause** (PR1-3). The new walk test goes red each time, its message naming the clause:
    - (a) `registry.py`'s `page="/means-test"` in `_needs_the_122a2_questions` → `"/means-tests"`. Every clause (a) constant sits in a `PreconditionMissing` raise in `registry.py`, which `_precondition_fixes` also reads, so `test_every_fix_is_a_step_or_page_the_dashboard_links` goes red too, as expected;
    - (b) `intentions.py`'s `Gap(…, "plans", …)` in `intention_step_gaps` → `"plan"`;
    - (c) `review.py`'s `STEP = "review"` → `"reveiw"`, and `schedule_i.py`'s conditional `step = "expense_info" if … else "income_info"` with `"expense_info"` → `"expenses_info"`;
    - (d) `fill_resolver.py`'s `return {"page": "/documents"}` in `fix_for` → `"/document"`. `test_a_refusal_sends_the_filer_to_where_the_value_came_from`'s two `ingested` and `db_aggregate` rows go red too, as expected;
    - (e) `intentions.py`'s `check(…, "debts")` in `claim_text_gaps` → `"debt"`;
    - (f) `affairs.py`'s `PART_1` `"last_few_years_1"` → `"last_few_years1"`.
  - **The other backend tests:**
    - delete `App.tsx`'s `/means-test` route: `test_every_page_the_dashboard_links_is_a_route_the_app_serves` goes red;
    - turn `App.tsx`'s `/exemptions` route into `<Navigate to="/forms" replace />`: the same test goes red (PL-2);
    - delete `'form_108'` from `FormType` in `api.ts`: `test_the_dashboards_form_types_are_the_registrys` goes red.

  After reverting, run `test_rule_fixes.py` green again, and `/opt/local/bin/git status --short` shows only `test_rule_fixes.py`. Then the checkpoint above: stage it and write Part A's ledger lines.

**Part B: the frontend half.**

- [ ] **Step 4: Write the frontend test.**
  - **Frontend** (`frontend/src/test/no-dead-links.test.ts`, new):
    - **Sources.**
      - `import appSource from '../App.tsx?raw'` and `import dashboardSource from '../pages/FormDashboard.tsx?raw'`.
      - `SOURCES` is `import.meta.glob<string>('../**/*.{ts,tsx}', { query: '?raw', import: 'default', eager: true })`, dropping each key that contains `/__tests__/`, starts `../test/`, or ends `.test.ts` or `.test.tsx`.
      - The form is Vite 7's (PR1-16): the repo's Vite is 7.3.1, whose `types/importGlob.d.ts` types `query` and `import` and marks `as` deprecated. No typecheck reads this file: `tsconfig.app.json` excludes `src/**/*.test.ts`, `tsconfig.node.json` includes only `vite.config.ts`, and vitest's esbuild transform checks no types. So the glob form rests on that reading of Vite's types and on the first assertion below, and eslint is the file's only static check (PR2-9). The keys are the pattern's own relative paths, such as `../App.tsx` and `../test/setup.ts`, which the filters above read. The first test's first assertion is that `SOURCES` holds `../App.tsx` and `../pages/ExemptionsPage.tsx`, so an empty glob can't pass.
    - **Routes.** `ROUTES` and `REDIRECTS` as in Interfaces (PL-2).
    - **`LINK_PATTERNS`** (D§6, with PL-5's floor). Template literals contribute their text up to the first `${`.

      | name | pattern | sentinel | floor |
      |---|---|---|---|
      | `navigate(` | `navigate\(\s*['"\`](\/[^'"\`$]*)` | `['../pages/ExemptionsPage.tsx', '/means-test']` | 15 |
      | `to=` | `\bto=\{?\s*['"\`](\/[^'"\`$]*)` | `['../components/common/AppHeader.tsx', '/intake']` | 19 |
      | `href=` | `href="(\/[^"#]*)"` | `['../pages/RegisterPage.tsx', '/terms']` | 1 |
      | `page:` | `\bpage:\s*['"\`](\/[^'"\`$]*)` | `['../pages/FormDashboard.tsx', '/means-test']` | 1 |
      | `to:` | `\bto:\s*['"\`](\/[^'"\`$]*)` | `['../pages/FormDashboard.tsx', '/intake?step=']` | 1 |

    - **Tests:**
      - `every in-app link names a route the app serves`:
        - `SOURCES` holds `../App.tsx` and `../pages/ExemptionsPage.tsx` (the glob read something), and `ROUTES.size` is at least 10;
        - for every pattern's link, `link.split(/[?#]/)[0]` is in `ROUTES`, and each `?step=(\w+)` names a `WIZARD_STEPS` key;
        - each pattern finds its sentinel;
        - each pattern's own count is at least its floor, with no total (R2-2). The comment says a removed link lowers its pattern's floor on purpose.
      - `the six forms with a destination each name a route and a step that exist`: slice `dashboardSource` from `const answerPathOf` to its closing `};`. Its `'(\/[^']*)'` literals equal the set `{'/intake?step=contracts', '/filing-fee', '/intake?step=debts', '/intake?step=plans', '/intake?step=last_few_years_1', '/means-test'}`, each path is in `ROUTES`, and each step is a key.
      - `nothing links to a retired page, and its old links redirect to the forms dashboard` (PL-6, I16, I17):
        - no source but `../App.tsx` contains any of `'/ask`, `"/ask`, `` `/ask ``, `'/sofa`, `"/sofa`, `` `/sofa ``;
        - `appSource`'s lines that contain one are, trimmed, exactly `['<Route path="/ask/:formType" element={<Navigate to="/forms" replace />} />', '<Route path="/sofa" element={<Navigate to="/forms" replace />} />']`;
        - in `appSource`'s lines, trimmed, I16's line is the one right after `<Route path="/fee-waiver" element={<Navigate to="/filing-fee" replace />} />`, and I17's the one right after I16's, so both sit inside the `ProtectedRoute` > `IntakeLayout` block (PL-3; PR2-13);
        - `REDIRECTS.get('/ask/:formType') === '/forms'` and `REDIRECTS.get('/sofa') === '/forms'`;
        - `ROUTES` holds neither `/ask` nor `/sofa`.
      - `every redirect lands on a page the app serves`: `REDIRECTS.size` is at least 3, every `REDIRECTS` target is in `ROUTES`, and no `REDIRECTS` key is in `ROUTES`.
- [ ] **Step 5: Run the frontend half green.** `fe.sh npx vitest run --maxWorkers=2 src/test/no-dead-links.test.ts`. Each test is green on arrival. The ledger lists each pattern's count. The expected counts are navigate 15, `to=` 19, `href=` 1, `page:` 1 and `to:` 1 (PL-5).
- [ ] **Step 6: The frontend half's mutations (its red evidence).** Each runs once on `src/test/no-dead-links.test.ts`, is seen red and reverted, with its output in the ledger. A mutation that stays green stops the task.
  - narrow the navigate pattern to `navigate\(\s*['"\`](\/(?=means-test)[^'"\`$]*)`: the sentinel is still found, but the count falls under 15, so only the floor goes red (R2-2);
  - `ExemptionsPage.tsx`'s `navigate('/means-test')` → `navigate('/means-tests')`;
  - `RegisterPage.tsx`'s `href="/terms"` → `href="/termz"`: `every in-app link names a route the app serves` goes red, on the missing sentinel and on `/termz` (PR1-3);
  - `FormDashboard.tsx`'s `fixLink({ page: '/means-test' })` (`meansLink`) → `'/means-tests'`;
  - `fixLink`'s `` `/intake?step=${…}` `` → `` `/intak?step=${…}` ``;
  - I16's line with `to="/forms"` → `to="/form"`: the retired-page test and the redirect test go red;
  - I17's line with `to="/forms"` → `to="/form"`: the same two tests go red (PR1-26);
  - move both redirect lines, in their order, to right after `/terms`'s route, outside the block: only the retired-page test goes red, on the place (PR2-13). `App.test.tsx`'s landings stay green, as PL-3 says;
  - `/fee-waiver`'s `to="/filing-fee"` → `to="/filing-fees"`: only `every redirect lands on a page the app serves` goes red.
- [ ] **Step 7: Run everything green again** after reverting:
  - `test_rule_fixes.py` by path;
  - the whole vitest suite;
  - `tsc`, which re-checks the non-test sources the mutations touched and not the new file (PR2-9), then eslint and prettier on the new file.

  `/opt/local/bin/git status --short` shows only the two task files, so every mutation has been reverted.
- [ ] **Step 8: Pre-commit checks.** ruff on `test_rule_fixes.py`. eslint and `prettier --check` on the new file.
- [ ] **Step 9: Commit.** `/opt/local/bin/git add backend/apps/forms/tests/test_rule_fixes.py frontend/src/test/no-dead-links.test.ts`, then `/opt/local/bin/git commit -m "Forms 4i-ii Task 5 (T5): Every link and every refusal names a route or a wizard step the app serves"`.
- [ ] **Step 10 (controller): Head gate, then head E2E.**
  - `zsh $J/gate_task.sh <full sha> 4i-ii-head`, frontend included.
  - The Postgres count must be **74**. A count of 73 means the twin skipped, and it stops the PR until the ledger explains it.
  - Reconcile the backend and vitest totals against the expected ones: the 4i-i baseline, minus Pre-flight 5's and the pre-runs' deleted cases, plus each task's added cases. A difference is explained in the ledger before the PR opens.
  - Then `zsh $J/e2e-one.sh all 4i-ii-head`. Packet counts are unchanged, and DIG-523 is the known red.

---

### Task 6: CLAUDE.md, the data-protection doc and the spec amendment for the removal (T6)

Docs only, so the head gate stands.

Rulings carried: R-16, R-17, R-18, R-19; I13, I16, I17, I18.

**Files:**
- Modify:
  - `CLAUDE.md` ("CLAUDE.md sections Task 6 rewrites", below);
  - `docs/security/data-protection.md` ("data-protection.md, as Task 6 edits it", below);
  - `docs/superpowers/specs/2026-11-18-forms-step4-design.md` ("Spec amendment, 4i-ii", below, appended after the 4i-i block, which ends the file before `<!-- prettier-ignore-end -->`).
- Unchanged: `docs/testing/persona-briefs/*.md` (R-16); `DESIGN.md` (I18).

**Interfaces:**
- Consumes: every task's names as built. Re-grep each before writing it.
- Produces: no code.

- [ ] **Step 0: Check for drift.**
  - `tail -1 docs/superpowers/specs/2026-11-18-forms-step4-design.md` is `<!-- prettier-ignore-end -->`, and `/usr/bin/grep -c "^## Spec amendment, 4i-i " docs/superpowers/specs/2026-11-18-forms-step4-design.md` is 1.
  - Record a prettier baseline: `zsh $J/fe.sh ./node_modules/.bin/prettier --check ../CLAUDE.md ../docs/security/data-protection.md`.
  - The persona-brief grep (R-16): `/usr/bin/grep -rni "ask\|answer questions\|formanswer\|sofa\|statement of financial\|dashboard" docs/testing/persona-briefs/` finds only Maria's furniture ("sofa") and unrelated uses of "ask". Record the hits in the ledger.
- [ ] **Step 1: CLAUDE.md.** Rewrite each section the list names, against the code as built. Keep each section's shape (Rule 12).
- [ ] **Step 2: data-protection.md**, as below.
- [ ] **Step 3: The spec.** Append "Spec amendment, 4i-ii" below as its own section.
- [ ] **Step 4: Check.**
  - `prettier --check` on CLAUDE.md and data-protection.md, against Step 0's baseline. The spec is inside `prettier-ignore`.
  - The done-check (R1-25), in two greps, each hit listed in the ledger with its section (PR1-9, PR1-20):
    - `/usr/bin/grep -n -E "FormAnswer|form_answers|answers/bulk|/ask|AskModule|DynamicForm|ui-spec|answer:|SOFA|sofa_|/sofa|DIG-168|answer_cache" CLAUDE.md`. Every hit must be one of the new sentences, which say what 4i-ii removed or redirected, with one exception: "Form 107's answers (lines 13–28)" quotes the server's error `"Not a Form 107 line 13-28 answer: {key}."` (`:84` at 3eb4032). That is no binding, and it stays as it is. Any other hit is a missed mention.
    - `/usr/bin/grep -n -E "Answer Questions|pending card" CLAUDE.md`. Each hit is read once against I8. At 3eb4032 they are "GenerateAll vs single" (`:39`, rewritten), "Form 108's choices" (`:82`, whose pending card answers at `/intake?step=plans`, true under I8, kept) and "Form 107's step 11" (`:86`, rewritten).
  - The operator words (R-18, PR1-7, PR2-16), each count in the ledger:
    - `/usr/bin/grep -c "migrate intake 0055"` is at least 1 in each of `CLAUDE.md`, `docs/security/data-protection.md` and `backend/apps/intake/migrations/0056_drop_form_answers_and_sofa_tables.py`;
    - `/usr/bin/grep -c "releases:rollback"` is at least 1 in `docs/security/data-protection.md` and in the `0056` file;
    - `/usr/bin/grep -n -i "sofa" docs/security/data-protection.md` shows one line, the added sentence, so the SOFA columns are gone (`:50`, and `:58`'s two names).
  - DESIGN.md is outside both checks (I18).
  - In the spec, `Spec amendment, 4i-ii` counts 1, it comes after the 4i-i heading, and `tail -1` is still `<!-- prettier-ignore-end -->`.
- [ ] **Step 5: Commit.** `/opt/local/bin/git add CLAUDE.md docs/security/data-protection.md docs/superpowers/specs/2026-11-18-forms-step4-design.md`, then `/opt/local/bin/git commit -m "Forms 4i-ii Task 6 (T6): CLAUDE.md, the data-protection doc and the spec amendment for the removal"`.
- [ ] **Step 6 (controller): Plane, push and the PR.**
  - First, the files this PR changed (PR1-10): `/opt/local/bin/git diff --name-only 3eb40327..HEAD`. The list is the plan file plus the files Tasks 1-6 name, and it holds no path under `DESIGN.md`, `.superpowers/`, `.claude/`, `.serena/`, `assets/`, `.impeccable`, `data/forms/pdfs/`, `data/forms/schemas/`, `data/forms/field_index/` or `docs/testing/persona-briefs/`. The ledger records the list. Anything else stops the push.
  - File "Plane follow-ups" below.
  - Push with `/opt/local/bin/git push -u origin feat/forms-step4i-ii`, then `gh pr create --base develop`. The body carries:
    - "Owner-visible costs" below, in full;
    - the gate counts, reconciled;
    - the E2E summary.
  - After the merge, write the 4i-c hand-off from "Hand-off to 4i-c and 4i-iii".

---

## Self-review

Run against D§0-§14, the dispositions and the owner decisions after the plan was written:

1. **Coverage.** Every D§12 task and every D§2 row is in a task (DESIGN.md and the persona briefs unchanged on purpose); D§12.3's entries are in the amendment; D§13 is in the costs and the hand-off; R-20 is in "Plane follow-ups".
2. **Where I16-I18 change D, applied:** R-3; D§7.1 (Review Focus 1, with PL-4's tests); D§6 (PL-2, PL-5, PL-6); D§8 item 1; D§12.3 item 6 and D§12.4's S:683 row; D§13's redirect bullet; R-17's gotcha; R-18 and R-20; D§14 (settled).
3. **Gaps D left, settled as plan rulings:** PL-3 to PL-11; both startup-check cases' exact E007 lists, read from `schema.py` at 3eb4032 (PR1-6, PR1-22, PR2-8); the planted SOFA rows' values; the field filter on the `fix_for` sweep (a derived checkbox may have no `RULE_FIXES` entry); the `/ask/form_107` landing test's red under MSW's `warn` (PR1-18).
4. **Names across tasks.** `_pages`, `_routes`, `_named_steps_and_pages`, `_wizard_steps`, `ROUTES`, `REDIRECTS`, `LINK_PATTERNS`, `SOURCES`, `BEFORE_DROP`, `TABLES_DROPPED`, `TABLES`, `count`, `retired_table_dropped`, `destination`, `answerPathOf`, `fixLink` and `_section_applies(field, session)` are spelled the same in every task that names them.
5. **Review Focus.** Each of the five situations names its tests in their owning tasks, and the first now pins the redirects.
6. **Proportion.** The plan carries names, signatures, values, test names and assertions, and cites D for the reasons. The code blocks are the two redirect lines (owner words) and the migration's `TABLES` and `count` (binding names).
7. **Plan review, rounds 1 and 2.** Each finding's disposition is in `.superpowers/plan-4i/plan-4i-ii-dispositions.md` (`R1-n` and `R2-n` there, `PR1-n` and `PR2-n` here). Task 1 and Task 5 stay one task and one commit each (D§11, D§12); Task 5 gains a required checkpoint between its parts (PR2-6).

## Spec amendment, 4i-ii

Task 6 appends this block to the spec as written here, after the 4i-i block. Line cites are at 3eb4032.

> ## Spec amendment, 4i-ii (owner decisions I3, I8, I13, I16-I18, 2026-12-04 and 2026-12-06; as built)
>
> 1. **S:436-437 (§7.6).**
>    - The drop is intake `0056_drop_form_answers_and_sofa_tables`, after `0055`. S:436's numbering is long stale.
>    - It writes one `AuditLog` row per table: `action` `retired_table_dropped`, `resource_type` the table, `details` `{"count": n}` only, no user. It writes the row even at 0, then drops `form_answers`, `sofa_creditor_payments`, `sofa_prior_income` and `sofa_reports`.
>    - Undoing it brings the tables back empty and keeps the counts. No production count was taken (I13 declines S:437's offer). Authority: I13, P9.
> 2. **S:648 and S:794.** "A test says so" is `test_no_form_prints_an_answer_from_the_old_ask_pages` (4i-i). Since 4i-ii, the startup check also refuses an `answer:` binding as forms.E007. "`FormAnswer` not importable" is pinned by `test_the_retired_models_are_gone`. Authority: R-8, R-12.
> 3. **S:650.**
>    - The deletion list's line cites are superseded by the 4i-ii design's §2 (at 3eb4032).
>    - The four `FormAnswer` predicates and `joint_filer_check` are deleted in 4i-ii, not 4j.
>    - No `test_derivations.py`, `test_coverage.py` or `test_signing_lines.py` constructed `FormAnswer` at 3eb4032.
>    - `test_schema.py`'s ui-metadata test is replaced by `test_a_schema_field_with_a_ui_block_is_refused_at_load`.
>
>    Authority: P8, R-9, R-7.
> 4. **S:652 and B35 (S:913).** "Renders only when a refusal names one" is refined by I8: `answerPathOf`'s six destinations stay (101A, 103A and 103B, 122A-1Supp, 108, 107, the 122A pair). Any other pending card shows Answer Questions only with a refusal's link, and Generate stays. The refusal region's own link still drops on a pending card. Authority: I8.
> 5. **S:662 (§14.3).** As built, the no-dead-links test has two halves. `test_rule_fixes.py` holds every page the dashboard links to a route `App.tsx` serves (a redirect is none), every backend step and page literal in six shapes to a wizard key or a linked page, every asked binding's fix to a link, no fix to `/ask` or `/sofa`, and `FormType` to the registry's 21. `frontend/src/test/no-dead-links.test.ts` holds every in-app link in five shapes to a served route and every `?step=` to a key, pins the six destinations, allows `/ask` and `/sofa` only in their two redirect lines to `/forms`, beside `/fee-waiver`'s, and lands every redirect on a served route.
>
>    The `test_continuation_copies.py`, `test_number_boxes.py` and `test_attached_sheets.py` rewrites were done in 4f. Authority: P10, R-15, I16, I17.
> 6. **S:683 (§15.2) and `/ask`.** `AskModulePage` is deleted. `/ask/:formType` redirects to `/forms` (`<Route path="/ask/:formType" element={<Navigate to="/forms" replace />} />`, I16), and `/sofa`, which 4f removed with no redirect, now redirects there too (`<Route path="/sofa" element={<Navigate to="/forms" replace />} />`, I17), as `/fee-waiver` has redirected to `/filing-fee` since 3f. S:683's "no redirect" for `/sofa` is superseded. `App.test.tsx`'s "Old links" block pins both, for a signed-in filer (the dashboard) and a signed-out visitor (the sign-in page). Authority: I16, I17.
> 7. **S:816 (§19 row 10, 4j).** `joint_filer_check`, `has_prior_bankruptcy`, `has_joint_filer` and `has_address_history` leave 4j's list (deleted in 4i-ii). `no_ssn_check` and `has_attorney`'s remains stay 4j's. 4j's list gains the unread rule `joint_filer_name`, which reads `_full_name`, not `FormAnswer`, and so stayed in 4i-ii. Authority: P8 (critic C3); R-9 (R2-7).
> 8. **S:1241 (4f-ii block).** "`has_insider_payments` stays registered … left to 4j's sweep" is superseded: it was deleted in 4i-ii, since it imports `FormAnswer`. Authority: P8 (R-9).
> 9. **S:1226 (4f-i block) and S:1294 (4g-ii block).** `binding_fix`'s `answer:` → `/ask/<form>` return is gone, an old `/ask/form_107` link lands on the dashboard (I16), and the "old plaintext rows" are dropped. Authority: I3, I13, I16.
> 10. **S:1001, S:1008, S:1315 and S:1354.** DIG-168 closed with 4i-ii by removal, with I13's backup note. DIG-558 closed with the same note for the SOFA tables. Authority: I13, P20.
> 11. **S:815 (§19 row 9).** The row's removal half is 4i-ii's (I3), and its "the File Map (`AskModulePage`)" gotcha is done. Authority: I3.
> 12. **DESIGN.md.** Its two mentions of the SOFA page are left for DIG-565 (I18). 4i-ii doesn't touch DESIGN.md.

## CLAUDE.md sections Task 6 rewrites

Each section is rewritten against the code as built. Line cites are at 3eb4032, and the section name rules.

- **"Forms need a completed intake"** (`:34`).
  - "Form answers (`answers/bulk`), the filing fee, exemptions and means-test pages are not intake data and never reopen it" → "The filing fee, exemptions and means-test pages are not intake data and never reopen it".
  - Check that no other mention of the bulk endpoint stays in that paragraph's reopen list.
  - Add, as the paragraph's last sentences: "**The ask pages and their tables are gone (4i-ii).** `FormAnswer`, `answers/bulk`, the ui-spec view, `AskModulePage`, `DynamicFormWizard` and the SOFA tables are deleted. An old `/ask/<form>` or `/sofa` link redirects to `/forms` (I16, I17), as `/fee-waiver` redirects to `/filing-fee`; `App.test.tsx`'s "Old links" block pins all three. Intake `0056_drop_form_answers_and_sofa_tables` writes one `AuditLog` row per dropped table, `action` `retired_table_dropped`, `resource_type` the table, `details` `{"count": n}`, then drops it, so every fresh database holds four such rows beside 0010's. Undoing it brings the tables back empty, and re-applying it writes four more rows. To roll code back past 4i-ii, first run `migrate intake 0055` with 4i-ii's code, then deploy the older code, whose own `migrate` would leave the tables dropped."
- **"GenerateAll vs single"** (`:39`).
  - Drop "; or, for `/ask/<form type>`, that form type's label in `FORM_TYPE_METADATA`".
  - Replace "A refused pending card offers one way forward, its Answer Questions button, which then carries the refusal's link and label (4a-R10); Form 101A has no `/ask` page, so … Form 103A's and Form 103B's go to `/filing-fee`, which asks … (4h, R-27)" with: "A pending card shows Answer Questions only with a destination (I8, 4i-ii): its refusal's link, with the refusal's label (4a-R10), or one of `answerPathOf`'s six: Form 101A `/intake?step=contracts`, Form 103A and 103B `/filing-fee` (which asks 103A's schedule and 103B's lines 4, 5, 7, 9 and 17–19, 4h, R-27), Form 122A-1Supp `/intake?step=debts`, Form 108 `/intake?step=plans`, Form 107 `/intake?step=last_few_years_1`, and Form 122A-2 (and Form 122A-1 while 122A-2 is in the packet) `/means-test`. Any other pending card shows Generate alone."
  - Keep the 122A-1Supp card-label sentence (4d-R20) and the 103A card-label sentence (R-28).
- **"Schemas are checked at startup"** (`:40`). The namespace list loses `answer:`. Add: "An `answer:` binding is an unknown namespace (forms.E007) since 4i-ii."
- **"Blank, not 0.00, on the forms"** (`:43`).
  - "and SOFA's tables stay until 4i-ii, read by nothing: … and `has_insider_payments` stays registered in `derivations.py` with no schema reading it" → "4i-ii dropped SOFA's tables and deleted the `FormAnswer` predicates (`has_insider_payments` among them)".
  - "so no schema binds `answer:` any more and DIG-168 closes with 4i-ii" → "and 4i-ii removed the `answer:` namespace and `FormAnswer` (DIG-168)".
- **"The filing fee"** (`:78`). "no schema binds `answer:` since 4i-i (…); DIG-168 closes with 4i-ii, which removes the `answer:` namespace code and the SOFA tables" → "4i-ii removed the `answer:` namespace and dropped `form_answers` and the SOFA tables (intake `0056`, counted into `AuditLog`); DIG-168 is closed".
- **"Schedule I's answers"** (`:81`). "each taking `(session, answer_cache=None)`" → "each taking the session".
- **"Form 107's answers (lines 1–12)"** (`:83`). "SOFA's three model classes and tables stay, unread, until 4i-ii drops them." → "4i-ii dropped SOFA's three tables (intake `0056`)."
- **"Form 107's step 11"** (`:86`). "since `/ask/form_107` serves none (R-33)" → "(`answerPathOf`, R-33)".
- **The File Map** (`:183`).
  - Delete the `src/pages/AskModulePage.tsx` line.
  - The `src/App.tsx` line gains "and the old-link redirects (`/fee-waiver`, `/ask/:formType`, `/sofa`)".
- Nothing else. DESIGN.md mentions stay the owner's (I18), and the persona briefs are unchanged (R-16).

## data-protection.md, as Task 6 edits it

- Delete the line "`SOFAPriorIncome.gross_amount`, `SOFACreditorPayment.total_paid` - Financial affairs amounts" (`:50`).
- In "**Not encrypted (among others):**" (`:58`), drop `SOFACreditorPayment.creditor_name` and `SOFAPriorIncome.source`, and keep the rest as it reads.
- Add after that line: "4i-ii dropped `form_answers` (whose `value` was plain text, DIG-168) and the three SOFA tables. A database backup taken before that release still holds their rows until the backup expires. Undoing intake `0056` recreates the tables empty, so no row comes back that way; to roll code back past 4i-ii, run `migrate intake 0055` with 4i-ii's code first. On Heroku that is `heroku run python manage.py migrate intake 0055` while the 4i-ii release is live: `heroku releases:rollback` alone runs the older code's `migrate`, which leaves `0056` applied and the tables dropped." These words are for operators, not filers (R-18, PR1-7, PR2-14).

## Plane follow-ups

The controller files these after Task 6. Resolve each state by name first: every ticket below is in Backlog (`b8c1edcc…`).

1. **DIG-168 → Done**, with this note: "Closed by removal in Forms 4i-ii (PR #<n>, <sha>). `FormAnswer`, its table `form_answers`, `POST answers/bulk/`, the ui-spec view, `AskModulePage` and the `answer:` binding namespace are gone, and an old `/ask/<form>` link now redirects to `/forms` (I16). Intake migration `0056_drop_form_answers_and_sofa_tables` wrote one AuditLog row (`action` `retired_table_dropped`, `resource_type` `form_answers`, `details` `{"count": n}`, no user) before dropping the table. No row was carried over, and no production count was taken before the merge (I13). Backups taken before the drop keep the plain-text `form_answers.value` rows until they expire (I13)."
2. **DIG-558 → Done**, with this note: "Closed with Forms 4i-ii. Intake `0056` counted `sofa_reports`, `sofa_prior_income` and `sofa_creditor_payments` into one AuditLog row each, then dropped them (I13). `DynamicFormWizard`'s `sofa_report` read and the `sofa_report?` type went with the ask pages, and an old `/sofa` link now redirects to `/forms` (I17). Backups taken before the drop keep these tables' rows, the plain-text `creditor_name`, `dates_of_payments`, `source` and `year` among them, until they expire (I13)."
3. **DIG-169, DIG-175, DIG-70 → Done**, each with "Closed by removal in Forms 4i-ii: the code it describes is deleted." DIG-70 adds: "Every asked box now has a wizard or page source (4b-4i-i)."
4. **DIG-183, comment only:** "Since Forms 4i-ii, `/ask/:formType` redirects to `/forms` (I16), and `/sofa` too (I17), as `/fee-waiver` has redirected to `/filing-fee` since 3f, so none of them shows a page of its own. `/documents` is still to check."
5. **New, low:** "After the 4i-ii deploy, run `manage.py remove_stale_contenttypes` for intake's FormAnswer and the three SOFA models (stale `django_content_type` and `auth_permission` rows)."
6. **New, low, related to DIG-570** (PR2-5): "`frontend/src/test/no-dead-links.test.ts` reads `frontend/src` only. A page object or journey under `frontend/e2e` that visits `/ask/…` or `/sofa`, or clicks Answer Questions on a card with no destination, passes it, and e2e has no typecheck. 4i-ii checked `frontend/e2e` once by grep. Consider a second glob over `frontend/e2e` with the same banned strings."
7. **Not filed** (PL-7):
   - the catch-all ticket, since R-20 filed it only if the owner declined the redirects, and he took both (I16, I17);
   - no DIG-565 comment, since I18 records that the controller has already commented on DIG-565.
8. **Unchanged:** DIG-590 stays open (I4), and DIG-519 is 4i-c's.

## Owner-visible costs

For the PR body (D§8 and §13, with I16-I18 applied):

1. **What goes, and the order.**
   - Task 1 removes the frontend ask pages and their API.
   - Task 2 removes the two endpoints.
   - Task 3 removes every `FormAnswer` reader, the `answer:` namespace, its four predicates and `joint_filer_check`.
   - Task 4 removes the four models and their tables.
   - Task 5 adds the two-half no-dead-links test.
   - Task 6 updates the docs.

   The callers go before the callees (R-1).
2. **An old `/ask/<form>` or `/sofa` link opens the forms dashboard (I16, I17).** Prod's `App.tsx` serves both paths today (`9bb9917f`, its lines 81-82), while develop already dropped `/sofa` in 4f, so bookmarks and history entries from production may exist. No words explain the jump. A signed-out visitor lands on the sign-in page, as on any protected page, and `App.test.tsx` pins both landings. A signed-in filer whose browser holds no intake session lands on the dashboard's "No active intake session found.", as any visit to `/forms` does (PR1-14). Two precedents named the other way: 4f removed `/sofa` with no redirect (S:683), and 3f redirected `/fee-waiver`. The owner chose the redirect for both (I16, I17). DESIGN.md's two mentions of the SOFA page stay for DIG-565 (I18).
3. **Most pending cards lose Answer Questions (I8).**
   - Thirteen form types always lose it: Form 101, 106Dec, 106Sum, Schedules A/B, C, D, E/F, G, H, I and J, Form 121 and the List of Creditors.
   - Form 122A-1 loses it whenever Form 122A-2 isn't in the packet.
   - Each keeps Generate.
   - A refused card whose refusal names no fix offers only its words. Before, its button opened `/ask/<form>`, which asked nothing.
   - The label "Answer the questions for {form}" is gone.
   - Schedule C's card points to `/exemptions` only through a refusal.
4. **Two API endpoints return 404:** `POST /api/intake/sessions/{id}/answers/bulk/`, and `GET /api/forms/schema/{form_type}/ui-spec/`. The second was unauthenticated, so its removal also closes an endpoint anyone could call.
5. **Four tables and their rows are deleted at the release that carries 4i-ii (I13):** `form_answers`, `sofa_reports`, `sofa_prior_income` and `sofa_creditor_payments`. The only trace is four `AuditLog` rows, each holding a count. No production count is taken before the merge, and there is no backup export. The same happens, earlier, on any self-hosted install that pulls `main` once develop is promoted and runs `migrate`. Item 6's rollback order applies there too.
6. **`0056` is the point of no return for the rows (R2-16).** Undoing it recreates the four tables **empty**, so a rollback is no way to recover a row.
   - A **code** rollback past 4i-ii first needs `migrate intake 0055`, run with 4i-ii's code, and only then the older deploy. The older code has no `0056` in its graph, so its own `migrate` leaves the tables dropped, while that code (production's today) reads `form_answers` on every form resolve.
   - Done the other way round, every form resolve fails with a 500 until the tables exist.
   - On Heroku the first step is `heroku run python manage.py migrate intake 0055` while the 4i-ii release is live. `heroku releases:rollback` alone is the wrong order: Heroku runs the release phase on a rollback, but with the older code, whose `migrate` skips the applied `0056` it doesn't know (PR2-14).
   - The same order is written into `0056`'s docstring, CLAUDE.md and `docs/security/data-protection.md` (PR1-7).
   - This is operator information, not a choice.
7. **Backups taken before the drop keep those rows until they expire (I13).** That covers the plain-text `form_answers.value`, and SOFA's plain-text `creditor_name`, `dates_of_payments`, `source` and `year`. The note goes on DIG-168 and DIG-558, and into `docs/security/data-protection.md`.
8. **During the release,** Heroku runs `migrate` before restarting the dynos. For the seconds the old dynos still run, any request whose old code touches the dropped tables fails with a 500: every form resolve, any user or session delete, the SOFA page, and a `POST` to `answers/bulk`, so a filer saving on an old questions page in that window loses that save (PR2-15). This is the cost of Q12's option (c), which I13 chose not to pay for.
9. **Stale bookkeeping rows stay:** `django_content_type` and `auth_permission` rows remain for the four dropped models, as they did for `FeeWaiverApplication` (0031). A low Plane follow-up says to run `remove_stale_contenttypes`.
10. **Every fresh database** (dev, CI, a self-hoster's install) gains four `retired_table_dropped` audit rows with count 0, beside 0010's one. In a test database they last only until the first transactional test's teardown, and no test relies on them. A database that undoes and re-applies `0056` (an operator's rollback and redeploy) gains four more, each counting the recreated, usually empty, table, so a reader of the audit log can meet more than one set (PR1-24).
11. **No seed or persona change,** and no `seed_demo_data --reset` is needed.
12. **The counts.**
    - The backend total falls, since tests are deleted, and is reconciled against the expected total (D§11, R1-23).
    - vitest is reported the same way.
    - Postgres goes 73 → 74.
    - `ASSERTED_CASES` stays 2288, and `known_defects` stays `[]`.
13. **Tickets.**
    - Closed: DIG-168, DIG-558, DIG-169, DIG-175 and DIG-70.
    - Commented: DIG-183.
    - Already commented: DIG-565 (I18).
    - Still open: DIG-590.
14. **Machine time:**
    - two unfiltered pre-runs, about 33 minutes each;
    - Task 4's Postgres runs (the file, and the twin alone under mutation 1);
    - one full gate with Postgres;
    - two E2E runs.

    The slow suite grows a little, since every round trip in `test_data_migrations.py` now reverses and replays `0056`.
15. **Plan rulings the owner may want to see:** PL-2 (a link to `/sofa` or `/fee-waiver` fails the no-dead-links test, since a redirect is no served route); PL-3 and PL-10 (the redirects sit beside `/fee-waiver`'s, behind sign-in; a landing test pins the signed-out visit and the no-dead-links test the lines' place); PL-6 (the two redirect lines are the only source naming `/ask` or `/sofa`).

## Hand-off to 4i-c and 4i-iii

The PR body, and the 4i-c hand-off (`.superpowers/plan-4i/handoff-4i-c.md`, written by the controller after the merge), carry D§13's four lines:

- Intake `0056` is this PR's. A later PR that adds an intake migration takes `0057` after rebasing. `makemigrations --check` reports two leaf nodes until it does.
- Task 6 edits the CLAUDE.md sections listed above. A later PR rebases onto those words rather than restoring the old ones.
- Tier 2's `ASSERTED_CASES` doesn't move here, so nothing in tier 2 is left for a later PR to reconcile.
- A database that 4i-ii's code has migrated (`dignifi_e2e4b`, a local dev database) has no `form_answers` or SOFA tables. Code from before 4i-ii fails against it, on form resolves and in `seed_demo_data --reset`.
  - Before running such code there (4i-c before it rebases onto 4i-ii, for one), drop and recreate that database. For the E2E database, run `pgstart.sh`, then `dropdb`, as "In practice" says.
  - Migrating intake back to `0055` works only with 4i-ii's code checked out.

## Out of scope

- 4i-c (R1): Schedule C's 12/26 re-template and DIG-519. Its files are frozen here.
- 4i-iii: the guide, `FORM_REVISIONS`, 103B Part 5's signing lines, and `ReviewStep.tsx`'s guide placeholder.
- `GeneratedForm.form_data`'s column drop.
- The audit history JSON (`data/forms/field_index/audit/*.json`) and `convert_schemas.py`.
- `no_ssn_check`, `joint_filer_name` and `has_attorney`'s remains (4j's sweep).
- DESIGN.md (I18; DIG-565).
- A catch-all route for unknown URLs (not filed: the owner took the two redirects).
- `/documents`' UPL disclaimer (DIG-183).
- The persona briefs (R-16).
- Any new filer-facing words (R-22), and any template change (`data/forms/pdfs/*`).

<!-- prettier-ignore-end -->
