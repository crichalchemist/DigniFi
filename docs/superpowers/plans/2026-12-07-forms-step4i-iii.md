<!-- prettier-ignore-start -->

# Forms step 4i-iii: the signing and filing guide Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The signing and filing guide of spec §16: one static component, `frontend/src/components/guide/FilingGuide.tsx`, closed on Review after step 12's questions and open on the forms dashboard after the cards, in the words the owner approved (I19), each cited sentence linked to its source and every source listed with one read date. Around it: the amendment fee as a dated table, a read-only `guide` carrier (the filing fee, the amendment fee and the division) on the session read and the packet reply, 20 form editions pinned to their templates, Form 103B's signing lines held blank, and DIG-574's guard.

**Architecture:**

- **Task 1 runs before any code.** It checks the approved words read-only (grades, imperatives, ADVICE, the whole-export scanners), re-reads all 27 sources against them, and sets `GUIDE_SOURCES_READ_ON` in a commit of its own (R-DATES). A changed fact stops the build.
- **Tasks 2-4, backend:** `AmendmentFeeSchedule` (districts `0014`, `0015`: $34 through 2026-11-30, $38 from 2026-12-01); `guide_facts(session)` riding on `IntakeSessionSerializer` (every session read and PATCH/PUT reply) and on the packet reply, never building the packet (I9); `FORM_REVISIONS` from 8 keys to 20, each pinned to page 1; `SIGNING_LINES` gains 103B's Part 5, with two non-slow guards that read the raw field index. The mid gate follows Task 4.
- **Tasks 5-6, the words:** the sources record (`guideSources.ts`), the forms', statutes' and court's quotes (`formText.ts`, unscored and unmarked) and the 101 new `GUIDE_` constants (`copy.ts`), each pinned word for word, with the imperative checker of R-IMP.
- **Tasks 7-10, the component:** the tags (`GUIDE_CITES`), the conditional set and the backend test of the layout facts the words state; then `FilingGuide.tsx`, one file, built a section group a task, the guide-wide checks last.
- **Task 11:** the two mounts, then the head gate. **Task 12:** E2E, docs, the spec block and Plane.
- **No intake migration, no schema, binding, form type or addendum change, and no shipped sentence changed.**

**Tech Stack:** No new dependency (Django 5.0 + DRF, pytest-django, pypdf 6.13.1 and PyMuPDF, React 19 + Vite + TypeScript, vitest, MSW, Playwright).

**Spec:** `docs/superpowers/specs/2026-11-18-forms-step4-design.md` (`S:line`; §16 at S:689-741, Review at S:384-398, the rules at S:153-189), as its 4d-4i-c blocks amend it, corrected by "Spec corrections" below, which Task 12 appends.

**Design:** `.superpowers/plan-4iii/plan-design-4i-iii.md` (`D§n`, `D R-n`), round 2, with `.superpowers/plan-4iii/plan-design-4i-iii-dispositions.md` (`R1-n`, `R2-n`). **Words:** `.superpowers/plan-4iii/owner-copy-4i-iii.md` (`W§n`), draft 2, approved whole by I19.

Authorities, highest first:

1. The owner: `.superpowers/plan-4iii/owner-decisions.md` (I19, I20, I21); `.superpowers/plan-4i/owner-decisions.md` (I3, I9, I10, I14 (8) and (12)); `.superpowers/plan-1226/owner-decisions.md` (R1-R10). The controller's rulings: `.superpowers/plan-4iii/planner-rulings.md` (R-IMP, R-DATES, R-OP-a, R-OP-b and R-OP-d; R-OP-c is replaced by I20).
2. W: every constant, quote, mark, placeholder and source entry verbatim. This plan never rewords one.
3. D, with its dispositions.
4. The spec.
5. Root `CLAUDE.md`.

**Branch and PR:** `feat/forms-step4i-iii`, at develop `636dd23c` (4i-c #73), tracking `origin/develop`, with no remote branch yet. No task pushes, merges, rebases or switches branch. After Task 12's commit and its E2E run, the controller pushes and opens the PR to `develop` (Task 12 Step 8); the owner squash-merges it on his yes. Nothing deploys.

**Line cites** read "(at 636dd23)". The symbol named beside a cite rules, and each task re-greps its targets in Step 0.

**Task map (PL-1).** Task 1 = T1, Task 2 = T2, Task 3 = T3, Task 4 = T4, Task 5 = T5, Task 6 = T6, Task 7 = T7a, Task 8 = T7b, Task 9 = T7c, Task 10 = T7d, Task 11 = T8, Task 12 = T9. Commit subjects read `Forms 4i-iii Task N (Tx): …`, and a committed comment names this plan's task, never D's number. Gate labels: `4i-iii-mid` (Task 4's commit) and `4i-iii-head` (Task 11's commit); E2E label `4i-iii-e2e` (Task 12's commit).

**Briefs.** `task-brief` cuts from one `### Task` heading to the next, so Task 12's brief runs to the end of the file, which it needs (the spec corrections, the CLAUDE.md list, Plane, the costs and the PR body). The controller also hands every implementer "Global Constraints" (with "In practice"), the six "Reference" sections and "Rulings carried".

### Built here (each name's task; later tasks read it under this spelling)

| Name | Where | Task |
|---|---|---|
| `GUIDE_SOURCES_READ_ON: string` (`'YYYY-MM-DD'`) | `frontend/src/components/guide/guideSourcesReadOn.ts` | 1 |
| `AmendmentFeeSchedule(DatedTable)` | `backend/apps/districts/models.py` | 2 |
| `ROWS`, `load_rows(apps, schema_editor)`, `unload_rows(apps, schema_editor)` | `backend/apps/districts/migrations/0015_amendment_fee_schedule_2023_2026.py` | 2 |
| `AMENDMENT_FEE_TABLE = "Amendment fee"`, `amendment_fee_in_force(on: date \| None = None) -> AmendmentFeeSchedule` | `backend/apps/districts/amendment_fee.py` | 2 |
| fixture `amendment_fees` | `backend/conftest.py` | 2 |
| `amendment_fee_reply() -> dict \| None`, `guide_facts(session) -> dict` | `backend/apps/intake/filing_guide.py` | 3 |
| `IntakeSessionSerializer.guide`, `get_guide(self, obj) -> dict`; the packet reply's `"guide"` | `backend/apps/intake/serializers.py`, `backend/apps/forms/views.py` | 3 |
| `GuideFacts`; `IntakeSession.guide?`; `FormPacketResponse.guide?`; `Packet.guide?` | `frontend/src/types/api.ts` | 3 |
| `api.forms.packet`'s `guide: response.guide` (the packet reply's `guide`, passed through) | `frontend/src/api/client.ts` | 3 |
| `mockGuide: GuideFacts` (exported) | `frontend/src/test/mocks/handlers.ts` | 3 |
| 12 `FORM_REVISIONS` keys | `frontend/src/constants/formText.ts` | 4 |
| `PAGE_1_TITLES` | `backend/apps/intake/tests/test_petition_frontend_copy.py` | 4 |
| `SIGNING_LINES["form_103b"]`, `STILL_PRINTS["form_103b"]`, `DEBTOR_1_SIGNING_BOXES`, `_is_debtor_1_signing_box(row, page_rows) -> bool` | `backend/apps/forms/tests/test_signing_lines.py` | 4 |
| `SourceId`, `GuideSource`, `GUIDE_SOURCES` | `frontend/src/components/guide/guideSources.ts` | 5 |
| `FORM_101_PART_7_HEADING`, `FORM_122A1_SUPP_INSTRUCTION`, six `STATUTE_` and nine `ILND_` constants | `frontend/src/constants/formText.ts` | 5 |
| `FORM_122A1_PREFIXES` | `backend/apps/intake/tests/test_petition_frontend_copy.py` | 5 |
| 101 new `GUIDE_` constants (102 with `GUIDE_FORM_101A_BOXES_BLANK`) | `frontend/src/constants/copy.ts` | 6 |
| `GUIDE_NAMES`, `REUSED_IN_GUIDE`, `EXACT_WORDS`, `imperativeClauses(text: string): string[]` | `frontend/src/test/upl-guide-copy.test.ts` | 6 |
| `GUIDE_CONDITIONAL_FORMS: readonly FormType[]` | `frontend/src/components/guide/guideForms.ts` | 7 |
| `GUIDE_CITES: Readonly<Record<string, readonly SourceId[]>>` | `frontend/src/components/guide/guideSources.ts` | 7 |
| `test_guide_layout_facts.py` (seven tests) | `backend/apps/forms/tests/` | 7 |
| `FilingGuide`, `FilingGuideProps` (the dashboard's `packet` takes `null`, I20) | `frontend/src/components/guide/FilingGuide.tsx` | 8 (9, 10 add sections) |
| `sentenceText(el: Element): string`, `BASE_PACKET`, `RENDERS` (the four union-render states), `SWEEP` (the render-sweep table) | `frontend/src/components/guide/__tests__/FilingGuide.test.tsx` | 8 (9, 10 extend) |
| `ReviewStep`'s required prop `guideFacts: GuideFacts \| null`; the wizard's `guideFacts` state; the dashboard's `guide` state, its `guideReads` ref and its helpers `guideFromPacket(reply: Packet)` and `guideFromSession(sessionId: number)` (I20, PL-16) | `ReviewStep.tsx`, `IntakeWizard.tsx`, `FormDashboard.tsx` | 11 |
| `filingGuide()` (both page objects), `openFilingGuide()` (wizard) | `frontend/e2e/pages/dashboard.page.ts`, `frontend/e2e/pages/wizard.page.ts` | 12 |

## Pre-flight (the controller's, before Task 1)

1. On `feat/forms-step4i-iii`, `/opt/local/bin/git status --short` shows only `?? docs/superpowers/plans/2026-12-07-forms-step4i-iii.md`, and `/opt/local/bin/git rev-parse HEAD` is `636dd23ca31f3a3f704bc4ebbbd458ffc8a3917d`. Commit this plan alone, with no trailer (Rule 14): `/opt/local/bin/git add docs/superpowers/plans/2026-12-07-forms-step4i-iii.md`, then `/opt/local/bin/git commit -m "Plan Forms 4i-iii: the signing and filing guide"`. Then `/opt/local/bin/git show HEAD:docs/superpowers/plans/2026-12-07-forms-step4i-iii.md | cmp - docs/superpowers/plans/2026-12-07-forms-step4i-iii.md` prints nothing.
2. Start the ledger, `.superpowers/plan-4iii/sdd-4i-iii-ledger.md` (never staged), for every measured value: Task 1's word checks and per-source table, red runs, mutations, count tables, gate and E2E results.
3. Tools: `test -x` on `/Users/controlroom/.claude/jobs/bb720722/tmp/venv-mac/bin/python`, `…/venv-mac/bin/ruff` and `/Users/controlroom/.local/share/toolsmith/tools/projects/DigniFi-84ee36/bin/dignifi-grade`; `test -f` on `$J/pt.sh`, `ppt.sh`, `py.sh`, `fe.sh`, `gate_task.sh` (with `gate.sh` and `gate_pg.sh`) and `e2e-one.sh`; `command -v pdftotext` prints a path. Anything else stops the plan.
4. Migrations, with `/bin/ls` (never the rtk-rewritten `ls`): `/bin/ls -1 backend/apps/intake/migrations/0*.py | tail -1` prints `…/0056_drop_form_answers_and_sofa_tables.py`; `/bin/ls -1 backend/apps/districts/migrations/0*.py | tail -1` prints `…/0013_filing_fee_schedule_2023.py`. This PR adds districts `0014` and `0015` and no intake migration.
5. **The count baseline** (D§11) is 4i-c's head gate on `1cb27db`: backend **15047 passed, 74 skipped**; vitest **5832**; Postgres **74**; ruff format 68 files (pre-existing); E2E 8 passed, 1 failed (`priya-ineligible.spec.ts:23`, DIG-523). `/opt/local/bin/git diff 1cb27db 636dd23 -- backend frontend` touches two files only, `backend/apps/forms/services/pdf_filler.py` (one docstring rewrapped) and `backend/apps/forms/tests/test_form_106c_template.py` (one comment shortened); read at plan time, it changes no executable line and no test count, so the baseline stands (PL-6). Collect the whole backend per file into the job dir, never stdout (Rule 16): `zsh $J/pt.sh --ds=config.settings.test --collect-only -qq > $J/collect-636dd23.txt`.
6. **Prod, read-only, for the PR body and for any sentence about prod** (R-30): `/opt/local/bin/git rev-parse origin/prod` and `origin/main` each print `9bb9917f6bf4a339bd5c89de5a04ecd6eee6696c`; `/opt/local/bin/git ls-tree --name-only origin/prod backend/apps/districts/migrations/` lists `0001_initial.py`, `0002_alter_district_state_and_more.py`, `0003_medianincome_dated_table.py` and `__init__.py` only. All held at plan time. Task 12 re-runs them before writing any doc.

## Global Constraints

**From the owner (verbatim):**

- I19: "The words file is approved as written, with each of its ten open points' recommendations"
- I19: "The 23 owner-visible costs in section 6 stand as listed. Each can be reversed as it says."
- I19: "Read dates are placeholders. The build sets them from its own re-read, and any fact that changed at that re-read returns to the owner and counsel."
- I9: "On Review the guide shows its general sections and names the signature forms by rule, for example "Form 108, when it is in your packet"." / "The dashboard shows this filer's own list from `packet(session)`." / "Nothing on Review builds the packet before Complete."
- I10: "The guide cites Cornell LII for every statute and rule, each dated by the builder's read." / "The amendment fee becomes a small dated table, with a $34 row through 2026-11-30 and a $38 row from 2026-12-01, and a section in `docs/REFERENCE_TABLES.md`. The guide shows the fee in force on the fill date."
- I14: "(8) the certificate-timing conflict waits for 4i-iii;" / "(12) page 8's notice paragraphs are not shown;"
- I20 (2026-12-08, replacing R-OP-c): "Show it anyway (Recommended)". "W§0's rule stands: the dashboard shows the guide whenever the forms list holds a generated form. When the packet read is refused, the guide's figures (fill date, Chapter 7 fee, amendment fee, division) come from a session read the dashboard makes for this, and its conditional forms are named by rule, as on Review. No new words."
- I21 (2026-12-08): "Change to "Most facts" (Recommended)". "`GUIDE_INTRO` reads "Here is some of what the court, the forms and the law say about signing and filing. Most facts give the number of their source, listed at the end." (grade 3.9, C-36). R-OP-a (the untagged sentences ship as approved) stands, now true against this wording."

**From the controller's rulings (verbatim):**

- R-IMP: "the guide gives no instruction in DigniFi's own voice. A court's or form's requirement is stated with its source. A pointer to the clerk is a statement, with the number taken from CLERK_PHONE_* after a colon."
- R-DATES: "no literal read date appears in any guide string or source entry. One build-time task re-reads every source and sets one shared read date in its own commit. A fact that has changed stops the build and goes back to the owner and counsel."
- R-OP-a: "GUIDE_INTRO and the untagged sentences ship as approved (option ii). No "from the form" label is added."
- R-OP-b: "GUIDE_SIGNING_PAGE_8 sits under the page-8 sub-row, as the words file's table places it."
- (The controller's note, not a quote.) R-OP-c is replaced by I20 (above) and binds nothing; what is left of it is PL-16's hiding while the session read is out or if it fails, and PL-17's refused first load, which shows no guide.
- R-OP-d: "the sources footer lists all 27 sources on both views."

**From the design (verbatim, D§1 and D§12 "Common to every task"):**

- "Binding verbatim: no sentence is reworded by this design or by the build."
- "Every `copy.ts` and `formText.ts` string is pasted from the words file, never retyped."
- "A test that fails an approved sentence is fixed in the test. A sentence that fails a test for a real reason stops the task for the owner."
- "No literal read date appears in any other task" than Task 1 (the controller's brief); effective dates of fee rows are not read dates.
- "Each new test runs **red first**, with the failure its step names, and the implementer shows that run."
- "A guard that is green on arrival gets a named mutation, run once and reverted."
- "Data is synthetic ("Demo")." "Order-sensitive fixtures use distinct tokens (journal 2026-12-07)."
- "implementers never run a gate, an unfiltered backend run, the whole vitest suite (R-37) or E2E."
- "Pins that hold in every task: `ASSERTED_CASES` 2333, `CASES_OUTSIDE_PART_2` 2064, `known_defects.json` `[]`, `WIZARD_STEP_COUNT` 12, no schema or addendum row change, and no intake migration."
- "No change to any shipped sentence. `PLANS_EFFECTS_HELP` (C-37), `FEE_TERMS_*` (C-38), `REVIEW_COUNSELING_*` (C-40) and the rest are reused as they are."
- "The guide does not render `FORM_101B_LINK`, `FEE_AMOUNT`, `FEE_TERMS_READ`, `LINE_8_INSTALLMENTS_ATTACH` or `AFFAIRS_COUNT_BACK`."
- "**`frozen`:** `data/forms/schemas/*.json`, `data/forms/field_index/**`, `backend/apps/forms/services/**`, `backend/apps/intake/models.py`, `frontend/src/components/wizard/steps/petition/ReviewQuestions.tsx`, `frontend/src/components/wizard/WhatDoesThisMean.tsx`, DESIGN.md."
- "No certificate upload and no 180-day check (DIG-259 stays open)." "No scheduled link checker." "No counsel ruling."

**From the task (verbatim):**

- vitest runs with --maxWorkers=2; never tsc -b
- ruff==0.8.5 on every touched Python file, lines ≤ 100; backend tests with --ds=config.settings.test
- each commit stages by explicit path, never .serena/, DESIGN.md, assets/, .impeccable, .claude/ or .superpowers/
- commits: no Co-Authored-By, Claude-Session or other agent trailer (owner Rule 14)
- git through /opt/local/bin/git, one plain command per call; no push, merge, rebase or branch change in a task
- the pre-commit hook runs black 24.10 (line length 100) and prettier, which can reformat staged files: re-add them and commit again; where black and ruff format disagree, black's layout stays and the ledger records it (DIG-292)
- E2E never runs at the same time as a gate, a pre-run or worktree edits
- any sentence telling an operator what to do on prod is checked against /opt/local/bin/git ls-tree origin/prod (prod = main = 9bb9917f, Nov 1); nothing deploys
- never read a .env file or print an environment value; /usr/bin/grep with quoted --include globs; markdown tables are read with the Read tool; long files in chunks; Python is /Users/controlroom/.claude/jobs/bb720722/tmp/venv-mac/bin/python -I
- DIG-523 (Priya's 44 px check, macOS) is a known E2E red; DIG-595 (`LastFewYears2Step.test.tsx`, line 20, near vitest's 5 s limit) is re-run alone once before it is called a failure

In practice (`J=/Users/controlroom/.claude/jobs/bb720722/tmp/4b-sdd`):

- **Backend.** `zsh $J/pt.sh <paths under backend/> --ds=config.settings.test -q` ("`pt.sh`") passes no `-m`, so a named file's slow cases run; the fast suite never stands in for a named file. Collected counts: `pt.sh <files> --ds=config.settings.test --collect-only -qq`. Postgres twin: `zsh $J/ppt.sh <node>`. `check`: `zsh $J/py.sh manage.py check --settings=config.settings.test`; migrations: `zsh $J/py.sh manage.py makemigrations --check --dry-run --settings=config.settings.test`. Counts reach the ledger through a one-line `printf` of pytest's last line (Rule 16).
- **Frontend.** `zsh $J/fe.sh npx vitest run --maxWorkers=2 <files>` (never the whole suite in a task, R-37); `zsh $J/fe.sh npx vitest list <files>` for counts; `zsh $J/fe.sh npx tsc -p tsconfig.app.json --noEmit` ("`tsc`"); `zsh $J/fe.sh npx eslint <files>`; `zsh $J/fe.sh ./node_modules/.bin/prettier --write <files>` then `--check`. `frontend/e2e` has no typecheck (DIG-570).
- **Grader.** `/Users/controlroom/.local/share/toolsmith/tools/projects/DigniFi-84ee36/bin/dignifi-grade --backend backend --python /Users/controlroom/.claude/jobs/bb720722/tmp/venv-mac/bin/python --json [--sub NAME=VALUE …] FILE`, where FILE is a JSON list of `{"key", "text"}`; run from the worktree root, output into `$J/scratch-4iii/`.
- **Scratch (PL-5).** Input data and measurement scripts live under `$J/scratch-4iii/`, are never staged, and are deleted once their results are in the ledger. A script the toolsmith hook refuses is obtained from the toolsmith with its step's brief. A downloaded PDF goes into its own new, empty directory and is read with `pdftotext`; Python that reads it runs with `-I`.
- **Order within a task.** Step 0 (drift), failing tests, red, code, green, mutations (each its own step), pre-commit checks with the count table, commit; then the controller's steps.
- **The count table (D§11, required in every report):** one row per touched test file, `file | cases at parent | cases at commit | skipped under sqlite`, backend from `--collect-only -qq` and vitest from `vitest list`, each at the task's parent and its commit; parametrize and `it.each`/`describe.each` expansions count as cases.
- **Gates (controller).** `zsh $J/gate_task.sh <full sha> <label>` on a `git archive` snapshot: ruff and ruff format (68 known), `check`, `makemigrations --check --dry-run`, the whole backend with no `-m`, vitest, both tsc projects, eslint and prettier, then `gate_pg.sh`. Before dispatching a gate, the controller sums the count tables and writes the expected totals in the ledger:
  - backend passed = 15047 + Σ(cases at commit − cases at parent) − Σ added cases that skip under sqlite;
  - backend skipped = 74 + 1 (Task 2's Postgres twin) = **75**;
  - vitest = 5832 + Σ vitest deltas (Task 6's `reading-level.test.ts` grows by one case per new string, record value or array item of five words or more);
  - Postgres = **75**; a 74 means the twin skipped, and the PR stops until the ledger explains it;
  - any skip in `test_guide_layout_facts.py` is a gate failure (the gate's tree holds the frontend).
  A total that differs is explained in the ledger before the next task (mid) or before the PR opens (head). A red gate stops the work: the fix is committed on top with its red shown, and the new head is gated again.
- **E2E (controller).** `zsh $J/e2e-one.sh all <label>`, once, on Task 12's commit, after the head gate has finished, never beside a gate, a pre-run or an implementer's edit. It migrates (districts now through `0015`) and reseeds; the journeys register fresh accounts. Expected: the baseline's 8 passed and DIG-523's red.

## Reference A: the sources record (`GUIDE_SOURCES`, D§5.4, W§3)

27 shipped ids; S13, S22 and S23 stay reserved and absent. Each title is the source's own. Entries carry `{id, title, url, read}` (and `also` on S14 only), no pinpoint, no note, no date literal. Task 1's re-read may correct a title or URL (recorded, applied in Task 5). S5 has one URL (D§5.4 builder reading); its Local Rules page is re-read in Task 1, not shipped.

| id | title | url |
|---|---|---|
| S1 | Instructions Packet for Filing Bankruptcy (Effective February 2026) | https://www.ilnb.uscourts.gov/sites/ilnb/files/InstructionsPacketforFilingBankruptcyEffectiveFebruary2026.pdf |
| S2 | Electronic Drop Box (eDB) | https://www.ilnb.uscourts.gov/electronic-drop-box-edb |
| S3 | Chapter 7 - Additional Documents | https://www.ilnb.uscourts.gov/sites/ilnb/files/Chapter7AdditionalDocuments_Dec1_2026.pdf |
| S4 | Chapter 7 Required Documents - 12/1/2026 | https://www.ilnb.uscourts.gov/sites/ilnb/files/RequiredDocsCh7_2026DEC1.pdf |
| S5 | Local Rules (9/1/24) | https://www.ilnb.uscourts.gov/sites/ilnb/files/Local-Rules-9-1-2024.pdf |
| S6 | 11 U.S. Code § 109 - Who may be a debtor | https://www.law.cornell.edu/uscode/text/11/109 |
| S7 | List of Credit Counseling Agencies Approved Pursuant to 11 U.S.C. § 111 | https://www.justice.gov/ust/list-credit-counseling-agencies-approved-pursuant-11-usc-111 |
| S8 | Rule 1007. Lists, Schedules, Statements, and Other Documents; Time to File | https://www.law.cornell.edu/rules/frbp/rule_1007 |
| S9 | Guide for Individuals Filing a Bankruptcy without an Attorney | https://www.ilnb.uscourts.gov/sites/ilnb/files/GuideforIndividualsFilingaBankruptcywithoutanAttorney2025NOVEMBER.pdf |
| S10 | 11 U.S. Code § 521 - Debtor’s duties | https://www.law.cornell.edu/uscode/text/11/521 |
| S11 | Clerk's Office Drop Box | https://www.ilnb.uscourts.gov/clerks-office-drop-box |
| S12 | Fee Schedule | https://www.ilnb.uscourts.gov/fee-schedule |
| S14 | Fee Schedule Changes 2026; `also`: Changes to Miscellaneous Bankruptcy Fees, the Federal Rules of Bankruptcy Procedure and Bankruptcy Forms | https://www.ilnb.uscourts.gov/sites/ilnb/files/Rules-Fee-Schedule-Changes-2026.pdf; `also`: https://www.ilnb.uscourts.gov/news/changes-miscellaneous-bankruptcy-fees-federal-rules-bankruptcy-procedure-and-bankruptcy-forms |
| S15 | Installment Information | https://www.ilnb.uscourts.gov/installment-information |
| S16 | Rule 2003. Meeting of Creditors or Equity Security Holders | https://www.law.cornell.edu/rules/frbp/rule_2003 |
| S17 | Trustee Meeting Remote/Zoom Information | https://www.ilnb.uscourts.gov/trustee-meeting-remotezoom-information |
| S18 | Section 341 Meeting of Creditors | https://www.justice.gov/ust/moc |
| S19 | Chapter 7 Trustee 341 Preferences | https://www.ilnb.uscourts.gov/chapter-7-trustee-341-preferences |
| S20 | List of Approved Providers of Personal Financial Management Instructional Courses (Debtor Education) Pursuant to 11 U.S.C. § 111 | https://www.justice.gov/ust/list-approved-providers-personal-financial-management-instructional-courses-debtor-education |
| S21 | Rule 4004. Granting or Denying a Discharge | https://www.law.cornell.edu/rules/frbp/rule_4004 |
| S24 | 11 U.S. Code § 343 - Examination of the debtor | https://www.law.cornell.edu/uscode/text/11/343 |
| S25 | 11 U.S. Code § 362 - Automatic stay | https://www.law.cornell.edu/uscode/text/11/362 |
| S26 | Rule 5009. Closing a Chapter 7, 12, 13, or 15 Case; Declaring Liens Satisfied | https://www.law.cornell.edu/rules/frbp/rule_5009 |
| S27 | Electronic Self-Representation (eSR) | https://www.ilnb.uscourts.gov/electronic-self-representation-esr |
| S28 | Chicago Bankruptcy Pro Se Help Desk | https://www.ilnb.uscourts.gov/chicago-bankruptcy-pro-se-help-desk |
| S29 | Fees | https://www.ilnb.uscourts.gov/fees |
| S30 | Rule 1006. Filing Fee | https://www.law.cornell.edu/rules/frbp/rule_1006 |

## Reference B: the tags (`GUIDE_CITES`, D§5.5; exactly 60 keys)

Keyed by the `copy.ts` constant the sentence renders from, from W's Source cells (Signing 5, Credit counseling 8, Filing 29, After filing 17, Help 1). Under R-OP-a no key is added: `GUIDE_FORM_108_DIFFER` stays untagged (PL-3). D§5.5's table has 61, with `GUIDE_FEE_NONE` [S12]; W§2.4.7's Source cell for it ("survey-critic §5 item 19; `FEE_NO_FEE`'s pattern") gives no [Sn], so it ships untagged (PL-11). [S12] stays cited through `GUIDE_FEE` and `GUIDE_AMEND_FEE`.

| Section | Keys and tags |
|---|---|
| Signing | `GUIDE_SIGNING_HAND` [S1, S2]; `GUIDE_SIGNING_FORMS_REVIEW`, `GUIDE_SIGNING_FORMS_PACKET` [S3, S4]; `GUIDE_COPIES` [S1]; `GUIDE_PHOTO_ID` [S4] |
| Credit counseling | `GUIDE_COUNSELING_180`, `GUIDE_COUNSELING_EXCEPTIONS` [S6]; `GUIDE_COUNSELING_HOW` [S4]; `REVIEW_COUNSELING_LIST` [S7]; `GUIDE_COUNSELING_PACKET_LIST` [S1]; `GUIDE_CERTIFICATE_CHECKLIST` [S4]; `GUIDE_CERTIFICATE_GUIDE` [S9]; `GUIDE_CERTIFICATE_DIFFER` [S4, S9] |
| Filing | `GUIDE_AT_FILING_LEAD`, `GUIDE_AT_FILING_PAGE_9`, `GUIDE_SUPP_TIMING` [S4]; `GUIDE_REST_LEAD` [S8, S9]; `GUIDE_REST_LATER` [S9]; `GUIDE_PAY_ADVICES` [S8, S10]; `GUIDE_FORM_101A_LINE_11` [S4]; `GUIDE_FORM_101A_DEPOSIT` [S1, S3, S4, S5, S9]; `GUIDE_FORM_108_LAW` [S10]; `GUIDE_FORM_108_COPIES` [S8]; `GUIDE_FORM_108_PACKET` [S1]; `GUIDE_WAYS_LEAD` [S9]; `GUIDE_EDB_LIMITS`, `GUIDE_EDB_UNSAID` [S2]; `GUIDE_ESR`, `GUIDE_ESR_DOCS` [S27]; `GUIDE_WHERE_OFFICE`, `GUIDE_WHERE_BOTH` [S9]; `GUIDE_DROP_BOX_LEAD` [S11]; `GUIDE_FEE` [S12]; `GUIDE_FEE_LR_A` [S5, S30]; `GUIDE_FEE_LR_C` [S5]; `GUIDE_PACKET_SAYS`, `GUIDE_FEE_EDB_LEAD` [S1]; `FEE_TERMS_RULE` [S5]; `FEE_TERMS_JUDGE` [S15]; `FEE_TERMS_FEES_PAGE` [S29]; `GUIDE_FEE_WAIVER` [S9]; `GUIDE_FEE_WAIVER_TABLE` [S1] |
| After filing | `GUIDE_MEETING` [S9, S16]; `GUIDE_MEETING_ZOOM` [S9, S17]; `GUIDE_MEETING_OATH` [S24]; `GUIDE_TRUSTEE_TAX` [S10, S9]; `GUIDE_TRUSTEE_LEAD` [S9, S18]; `GUIDE_TRUSTEE_PREFERENCES` [S19]; `GUIDE_COURSE` [S9]; `GUIDE_COURSE_LIST` [S20]; `GUIDE_GUIDE_SAYS` [S9]; `GUIDE_COURSE_DISCHARGE` [S21]; `GUIDE_COURSE_CERTIFICATE` [S8]; `GUIDE_COURSE_NOTICE` [S26]; `GUIDE_FORM_108_PERFORM` [S10]; `GUIDE_FORM_108_STATUTES` [S25, S10]; `GUIDE_AMEND_FEE`, `GUIDE_AMEND_FEE_NONE` [S12, S14]; `GUIDE_AMEND_SERVE` [S5] |
| Help | `PLANS_EFFECTS_HELP` [S28, S9] |

The tags' union is exactly the 27 ids. **Untagged on purpose** (render no tag; the render sweep asserts it): `GUIDE_REVISIONS_LEAD`, `GUIDE_SIGNING_BLANK`, `GUIDE_SIGNING_PAGE_8`, `GUIDE_SIGNING_BLANKS`, `GUIDE_FORM_101A_BOXES_BLANK`, `GUIDE_COUNSELING_NOT_YET`, `GUIDE_SOURCES_NOTE`; `GUIDE_SIGNING_DATE`, `GUIDE_SIGNING_LINE_15`, `GUIDE_SIGNING_NONE`, `GUIDE_REVISION_LIST_OF_CREDITORS`, `GUIDE_FORM_108_DIFFER`, `GUIDE_FEE_NONE` (PL-11); `GUIDE_COUNT_BACK`; `GUIDE_SIGNING_SUPP` and `GUIDE_SIGNING_SUPP_REVIEW` (each followed by `GUIDE_FROM_THE_FORM`, below); the seven `REUSED_IN_GUIDE` sentences of five words or more outside `GUIDE_CITES` (`REVIEW_COUNSELING_LIST_LINK`, `VENUE_DIVISION_EASTERN`, `VENUE_DIVISION_WESTERN`, `FORM_101A_DEPOSIT`, `FORM_101A_DEPOSIT_WITH_CLERK`, `FORM_101B_NOT_PREPARED`, `FEE_TERMS_NOT_CHECKED`; D§5.5: a reused sentence not in `GUIDE_CITES` renders no tag); and the leads, labels and pointers (`GUIDE_CERTIFICATE_FORM_LEAD`, `GUIDE_PAGE_LABEL`, the clerk pointers, the link label, the headings, item lists, `GUIDE_INTRO`). Two places show `GUIDE_FROM_THE_FORM` instead of a tag: the 122A-2 sign-place row and the Supp sentence (`GUIDE_SIGNING_SUPP` or `_REVIEW`); nowhere else (R-OP-a).

## Reference C: the quotes' leads (D§5.5)

A `formText.ts` quote carries no tag. It renders after its lead, inside the block the lead opens, in an element of its own. Every lead ends with a colon. A cited lead's tags sit inside the lead's element, after its colon and before the quote (`<p>The court's instructions say: <a …>[S1]</a></p>`, then the quote). The nine cited leads: `GUIDE_SUPP_TIMING`, `GUIDE_FORM_101A_LINE_11`, `GUIDE_FORM_108_LAW`, `GUIDE_PACKET_SAYS`, `GUIDE_FEE_EDB_LEAD`, `GUIDE_DROP_BOX_LEAD`, `GUIDE_GUIDE_SAYS`, `GUIDE_FORM_108_PERFORM`, `GUIDE_FORM_108_STATUTES`.

| Quote(s) | Lead |
|---|---|
| `FORM_101_PART_7_HEADING`, `FORM_101_PAGE_8_HEADING` | `GUIDE_PAGE_LABEL` (filled) |
| `FORM_101_LINE_15_NO_CERTIFICATE_NOTE` | `GUIDE_CERTIFICATE_FORM_LEAD` |
| `FORM_122A1_SUPP_INSTRUCTION` | `GUIDE_SUPP_TIMING` |
| `FORM_101_LINE_11_NOTICE` | `GUIDE_FORM_101A_LINE_11` |
| `FORM_101A_SERVICE_SENTENCE`, `FORM_101A_SERVICE_CONDITIONS`, `FORM_101A_GATE_SENTENCE` | `FORM_101A_SAYS` (first) |
| `FORM_101A_STAY_HEADING_B`, `FORM_101B_STAY_SENTENCE` | `FORM_101A_SAYS` (second) |
| `FORM_108_DEADLINE` | `PLANS_DEADLINE_LABEL` |
| `STATUTE_521_A_2_A` (with its citation) | `GUIDE_FORM_108_LAW` |
| `FORM_103A_LINE_2_DEADLINE` | `FORM_103A_SAYS` |
| `ILND_PACKET_COUNTER_PAYMENTS` | `GUIDE_PACKET_SAYS` |
| `ILND_PACKET_FEE_ROUTES`, `ILND_PACKET_MAIL_PAYMENT_LEAD`, `ILND_PACKET_MAIL_*` | `GUIDE_FEE_EDB_LEAD` |
| `ILND_DROP_BOX_LOCATION_*`, `ILND_DROP_BOX_DAYS` | `GUIDE_DROP_BOX_LEAD` |
| `ILND_GUIDE_DISCHARGE` | `GUIDE_GUIDE_SAYS` |
| `STATUTE_521_A_2_B` (with its citation) | `GUIDE_FORM_108_PERFORM` |
| `STATUTE_362_H`, `STATUTE_521_A_6` (each in its panel) | `GUIDE_FORM_108_STATUTES` |

## Reference D: the imperative check (R-21, R-IMP)

- **Split** each string, and each array item and record value, into sentences at `/(?<=[.;:!?])\s+/`, each sentence into clauses at a comma (`/(?<=,)\s+/`) and before a clause-initial "then" or "or" (`/\s+(?=(?:then|or)\s)/`).
- **Openers.** A clause fails when it begins, after an optional "then" or "or", with one of (case-insensitive, `\b` after each): ask, attend, bring, call, check, choose, click, complete, contact, date, do, don't, enter, file, fill, find, follow, get, give, go, include, keep, look, mail, make, note, pay, print, remember, see, select, send, serve, sign, submit, take, tell, try, type, use, visit, wait, write, read, review, show, put, leave, let, answer, add, pick, mark, provide, upload, save, start, open, stop, confirm, ensure, consider, plan, be, never, please.
- **"and".** An "and" followed by an opener fails only when no attributing verb (`says`, `say`, `asks`, `ask`, `lists`, `list`, `names`, `name`, `gives`, `give`, `requires`, `require`) comes before it in the same sentence.
- **Skips:** whole-URL values, `CLERK_PHONE_*`, and `GUIDE_SOURCE_READ` by key. Quotes (`formText.ts`) are never run through it; their attribution is the lead test (Reference C).
- **Cases** (`the_imperative_check_reads_these_cases`): fail "Ask the clerk."; "Please call the office."; "Read the rule."; "Be sure to sign."; "You sign, then bring the forms."; "Gather your papers and file them."; "Or call the clerk."; "Never sign it twice."; and `FORM_101B_LINK`'s value. Pass `GUIDE_MEETING_OATH`, `GUIDE_AMEND_SERVE`, "the rule says you black out all but the last 4 digits", "If it has not, the rule says you file the provider's certificate.", "When DigniFi can check your answers, this page lists any you have not given yet.", "Through eSR, the court's online system", and `GUIDE_SOURCE_READ` under its key.
- **Dry run at 636dd23** (D R-21): over W's 97 `| GUIDE_… |` cells, the 15 reused values that are not URLs or `CLERK_PHONE_*`, the four headings and the nine `GUIDE_LABELS` values, only `FORM_101B_LINK` fails, and the guide doesn't render it. (Measured before I21: `GUIDE_INTRO`'s new sentence opens with "Most" and its second clause with "listed", neither an opener, and Task 1 Step 2 runs the check on W as it now stands.)
- **`REUSED_IN_GUIDE`, the 19 shipped `copy.ts` names the guide renders** (D§12 T6), each keeping its own mark: `REVIEW_COUNSELING_LIST`, `REVIEW_COUNSELING_LIST_LINK`, `UST_COUNSELING_AGENCIES_URL`; `VENUE_DIVISION_EASTERN`, `VENUE_DIVISION_WESTERN`, `CLERK_PHONE_EASTERN`, `CLERK_PHONE_WESTERN`; `FORM_101A_SAYS`, `FORM_101A_DEPOSIT`, `FORM_101A_DEPOSIT_WITH_CLERK`, `FORM_101B_NOT_PREPARED`, `COURT_FORM_101B_URL`; `PLANS_EFFECTS_HELP`, `PLANS_DEADLINE_LABEL`, `FORM_103A_SAYS`; `FEE_TERMS_RULE`, `FEE_TERMS_JUDGE`, `FEE_TERMS_FEES_PAGE`, `FEE_TERMS_NOT_CHECKED`. `FORM_101B_LINK` is not among them.

**The ADVICE list (R-20 (c))** is `upl-review-copy.test.ts`'s `ADVICE` array, copied whole, plus `/eligib/i`, `/change it later/i`, `/it is better/i`, `/\bbest\b/i`, `/make sure/i`, `/don't forget/i`, `/\(\d{3}\) \d{3}-\d{4}/`, `/https?:\/\//`, `/U\.S\.C\./`, `/a\.m\./i`, run over every string of the 102 `GUIDE_` names (never over reused names: `PLANS_EFFECTS_HELP` and the URLs would fail it, R1-21).

## Reference E: the component's props and helpers (D§6.1)

```ts
type Division = 'Eastern' | 'Western' | null;
export type FilingGuideProps =
  | { view: 'review'; facts: GuideFacts | null; division: Division; counselingNotYet: boolean }
  | { view: 'dashboard'; facts: GuideFacts | null; packet: readonly FormType[] | null };
```

- The division: Review takes the `division` prop (`divisionOf(county)`, the filer's live answer, never `facts.division`); the dashboard takes `facts?.division ?? null` (R-7), whatever its `packet`.
- **`packet: null`** (I20, PL-16): the dashboard's packet read was refused, so the guide names the conditional forms by rule, as Review does, with no new words. `byRule` is `view === 'review' || packet === null`. Wherever this reference or Reference F splits Review from the dashboard over which forms show or how a form is named, Review's side is `byRule`'s: `shows()` and `named()` below, item 2's revision list, item 3's signing lead (`GUIDE_SIGNING_FORMS_REVIEW` against `_PACKET`), its places list and its Supp sentence (`GUIDE_SIGNING_SUPP_REVIEW` against `GUIDE_SIGNING_SUPP`), and item 5's fee sub-items (through `shows()`). The frame stays on `view`: item 1's container and the heading levels, the division's source, and `GUIDE_COUNSELING_NOT_YET` (Review only). The words file's "Review only" notes on `GUIDE_WHEN_IN_PACKET`, `GUIDE_SIGNING_FORMS_REVIEW` and `GUIDE_SIGNING_SUPP_REVIEW` describe I9's placement; I20 adds the refused dashboard. Task 8 builds it with the rest of this reference.
- `shows(form)` is `byRule || packet.includes(form)`. `named(form, text)` gives `fill(GUIDE_WHEN_IN_PACKET, { form: text })` for a form in `GUIDE_CONDITIONAL_FORMS` while `byRule`, and `text` otherwise.
- Phones: `CLERK_PHONE_EASTERN` or `CLERK_PHONE_WESTERN` by division. A clerk pointer renders `` `${GUIDE_…_CLERK} ${phone}.` `` with a division and `GUIDE_…_CLERK_NO_DIVISION` without, in `PublicRecordNotice`'s exact shape.
- Imports (PL-4): `fill` from `../wizard/steps/assets/assetGaps`; `cents` and `money` from `../../pages/filingFee/installmentGaps` (never `pages/meansTest/money`, whose `cents` returns a bigint); `formatIsoDate` from `../../utils/formatIsoDate`; `WhatDoesThisMean` from `../wizard/WhatDoesThisMean`; `GuideFacts` and `FormType` from `../../types/api`; `GUIDE_SOURCES`, `GUIDE_CITES` and `SourceId` from `./guideSources`; `GUIDE_CONDITIONAL_FORMS` from `./guideForms`; the quotes and `FORM_REVISIONS` from `../../constants/formText`; from `../../constants/copy`, exactly the 102 `GUIDE_` names and the 19 `REUSED_IN_GUIDE` names (R-20 (g)), so `FORM_101B_LINK` and every other URL is never imported.
- **Tags.** After each sentence in `GUIDE_CITES`, inside the sentence's own element, a space and one link per id: `<a href={url} target="_blank" rel="noopener noreferrer" aria-label={`[${id}] ${title}`}>[{id}]</a>`. No new words.
- **One element a sentence.** Each `GUIDE_CITES` sentence, and each sentence a `SWEEP` row names, renders in an element of its own (a `<p>`, `<li>` or `<span>`), so two sentences sharing a block never share an element and the sweep measures each on its own.
- **Test states (`FilingGuide.test.tsx`, Task 8; D R-20).** `RENDERS: Record<1 | 2 | 3 | 4, FilingGuideProps>`: (1) Review, `division: 'Eastern'`, `counselingNotYet: true`, `mockGuide`; (2) Review, `division: null`, `counselingNotYet: false`, facts `{fee: null, amendment_fee: null, division: null}`; (3) dashboard, `BASE_PACKET` plus the six conditional forms, facts `{...mockGuide, division: 'Western', amendment_fee: {amount: '38.00', source_url: 'https://www.ilnb.uscourts.gov/fee-schedule', effective_date: '2026-12-01'}}`; (4) dashboard, `BASE_PACKET`, facts `null`. The sweep and Task 10's union render share them.
  - `SWEEP: Array<[name: string, render: 1 | 2 | 3 | 4, text: string, count?: number]>`. **Its rows are sentences only:** the 60 `GUIDE_CITES` keys, whatever their length, and Reference B's untagged strings of five words or more (counted as the union render counts): its two named `GUIDE_` groups, `GUIDE_COUNT_BACK`, the two Supp sentences, the seven reused sentences, `GUIDE_INTRO`, `GUIDE_CERTIFICATE_FORM_LEAD`, the clerk pointers and the 101B link label, each where it reaches five words; and `FORM_101A_SAYS`, the one shorter row (each of its two leads is an element of its own, so it is counted, below). Headings, `GUIDE_LABELS`, item lists, `GUIDE_PAGE_LABEL`, `GUIDE_FROM_THE_FORM` and every other string under five words are not rows, since a contains-lookup can't count them ("Filing" sits inside source titles); Task 10 Step 1's short-string list pins them. A row renders `RENDERS[1]` unless its sentence shows only elsewhere: 2 for the no-division clerk pointers, `GUIDE_WHERE_BOTH`, `FORM_101A_DEPOSIT`, `GUIDE_FEE_NONE` and `GUIDE_AMEND_FEE_NONE`; 3 for `GUIDE_SIGNING_FORMS_PACKET`, `GUIDE_SIGNING_SUPP`, `VENUE_DIVISION_WESTERN` and the $38.00 fill (Task 10 Step 1's coverage table). `text` is the rendered words, filled where the sentence has a placeholder.
  - The lookup: the innermost elements whose `sentenceText` contains `text` (none of whose descendants also contains it). There must be exactly `count ?? 1`; none found fails the row by name. `count` is set only where a string renders more than once in its render (`FORM_101A_SAYS`, 2: the 101A bullet's two leads). Each element found holds the row's tags exactly.
- **Never:** `role="status"`, `"alert"` or `"note"`; `.form-dashboard-error`, `.form-dashboard-progress-text` or `.upl-disclaimer--banner`; a button, input or in-app link. CSS reuses `review-section`, `review-list`, `review-list-item` and `form-help-text`; new rules, if spacing needs any, sit only under `.filing-guide` in `global.css`.

## Reference F: what the guide renders, in order (D§6.2; both views unless marked)

Every constant below is a W name, rendered as W's cell holds it. Labels from `GUIDE_LABELS` render as `<strong>`, never headings.

1. **Title.** Review: `<details className="review-section filing-guide" aria-labelledby={id}>`, `<summary><h4 id={id} className="review-section-title">{GUIDE_TITLE}</h4></summary>`, closed. Dashboard: `<section className="filing-guide" aria-labelledby={id}>`, `<h2 id={id}>{GUIDE_TITLE}</h2>`. Sub-headings `h5` (Review) or `h3` (dashboard).
2. **Opening.** `GUIDE_INTRO`, `GUIDE_COUNT_BACK`, `GUIDE_REVISIONS_LEAD`, then a list: each row `fill(GUIDE_REVISION_ITEM, { form: GUIDE_FORM_NAMES[t], edition: FORM_REVISIONS[t] })`, `list_of_creditors` as `GUIDE_REVISION_LIST_OF_CREDITORS`. Review lists all 21 in `GUIDE_FORM_NAMES` order, each conditional row through `named`; the dashboard lists the packet's forms in packet order.
3. **Signing** (`GUIDE_HEADING_SIGNING`): `GUIDE_SIGNING_HAND`, `GUIDE_SIGNING_BLANK`; `GUIDE_SIGNING_FORMS_REVIEW` (Review) or `GUIDE_SIGNING_FORMS_PACKET` (dashboard), then a list of `GUIDE_SIGN_PLACES` rows (Review all 10, conditional through `named`; the dashboard those in the packet). Form 101's row holds two sub-rows, `` `${fill(GUIDE_PAGE_LABEL, { n: '7' })} "${FORM_101_PART_7_HEADING}"` `` and the same for 8 with `FORM_101_PAGE_8_HEADING` (straight quotation marks, as Review's print note writes the form's words); **page 8's sub-row holds `GUIDE_SIGNING_PAGE_8`** (R-OP-b). The 122A-2 row ends with `GUIDE_FROM_THE_FORM`. Then `GUIDE_SIGNING_DATE`, `GUIDE_SIGNING_LINE_15`, `GUIDE_SIGNING_NONE`. Then, dashboard holding the Supp: `GUIDE_SIGNING_SUPP`; Review: `GUIDE_SIGNING_SUPP_REVIEW`; each followed by `GUIDE_FROM_THE_FORM`. Then `GUIDE_SIGNING_BLANKS`, `GUIDE_COPIES`, `GUIDE_PHOTO_ID`.
4. **Credit counseling** (`GUIDE_HEADING_COUNSELING`): `GUIDE_COUNSELING_180`, `_EXCEPTIONS`, `_HOW`; `REVIEW_COUNSELING_LIST` with its link `REVIEW_COUNSELING_LIST_LINK` to `UST_COUNSELING_AGENCIES_URL`, as `ReviewQuestions` renders it; `GUIDE_COUNSELING_PACKET_LIST`, `GUIDE_CERTIFICATE_CHECKLIST`; `GUIDE_CERTIFICATE_FORM_LEAD`, then `FORM_101_LINE_15_NO_CERTIFICATE_NOTE`; `GUIDE_CERTIFICATE_GUIDE`, `GUIDE_CERTIFICATE_DIFFER`; the certificate clerk pointer; Review only, while `counselingNotYet`: `GUIDE_COUNSELING_NOT_YET`.
5. **Filing** (`GUIDE_HEADING_FILING`):
   - `GUIDE_LABELS.at_filing`: `GUIDE_AT_FILING_LEAD`, the `GUIDE_AT_FILING_ITEMS` list; under "The filing fee" the sub-items `fill(GUIDE_OR_FORM, { form: named('form_103a', 'Form 103A') })` and the same for 103B (Review both; the dashboard only the one in the packet, none for pay in full); `GUIDE_AT_FILING_PAGE_9`; the Supp bullet (`shows('form_122a1_supp')`, labelled `named('form_122a1_supp', GUIDE_FORM_NAMES.form_122a1_supp)`): `GUIDE_SUPP_TIMING`, then `FORM_122A1_SUPP_INSTRUCTION`.
   - `GUIDE_LABELS.rest`: `GUIDE_REST_LEAD`, the `GUIDE_REST_ITEMS` list, `GUIDE_REST_LATER`, `GUIDE_PAY_ADVICES`.
   - The Form 101A bullet (`shows('form_101a')`, labelled `named('form_101a', GUIDE_FORM_NAMES.form_101a)`), W§2.4.3's seven steps in order: `GUIDE_FORM_101A_LINE_11`, `FORM_101_LINE_11_NOTICE`; `FORM_101A_SAYS`, `FORM_101A_SERVICE_SENTENCE`, `FORM_101A_SERVICE_CONDITIONS`, `FORM_101A_GATE_SENTENCE`; `GUIDE_FORM_101A_BOXES_BLANK`; `GUIDE_FORM_101A_DEPOSIT`; `` `${FORM_101A_DEPOSIT_WITH_CLERK} ${phone}.` `` with a division, `FORM_101A_DEPOSIT` without; `FORM_101A_SAYS`, `FORM_101A_STAY_HEADING_B`, `FORM_101B_STAY_SENTENCE`; `FORM_101B_NOT_PREPARED`, then a link whose text is `GUIDE_FORM_101A_FORM_101B_LINK`, `href={COURT_FORM_101B_URL}` (R-34).
   - The Form 108 bullet (`shows('form_108')`, labelled `named('form_108', GUIDE_FORM_NAMES.form_108)`): `PLANS_DEADLINE_LABEL`, `FORM_108_DEADLINE`; `GUIDE_FORM_108_LAW`, then `STATUTE_521_A_2_A` as a `<blockquote>`, one `<p>` a line as `PlansDefinitions` splits it, `STATUTE_521_A_2_A_CITATION` under it; `GUIDE_FORM_108_COPIES`, `_PACKET`, `_DIFFER`.
   - `GUIDE_LABELS.ways`: `GUIDE_WAYS_LEAD`, the `GUIDE_WAYS_ITEMS` list; `GUIDE_EDB_LIMITS`, `GUIDE_EDB_UNSAID`; the eDB clerk pointer; `GUIDE_ESR`, `GUIDE_ESR_DOCS`.
   - `GUIDE_LABELS.office`: with a division, `VENUE_DIVISION_*`, `GUIDE_WHERE_OFFICE`, `GUIDE_DIVISION_NAMES[div]`, the `GUIDE_ADDRESS_*` lines and `` `${GUIDE_PHONE_LABEL} ${phone}` ``, then `GUIDE_DROP_BOX_LEAD`, `ILND_DROP_BOX_LOCATION_*`, `GUIDE_DROP_BOX_HOURS[div]`, `ILND_DROP_BOX_DAYS`. Without: `GUIDE_WHERE_BOTH`, then both blocks, each headed by `GUIDE_DIVISION_NAMES`, and no `VENUE_DIVISION_*`.
   - `GUIDE_LABELS.fee`: with facts, `fill(GUIDE_FEE, { fee: money(cents(facts.fee.amount)) })` or, while `facts.fee` is null, `GUIDE_FEE_NONE`; with `facts === null`, neither (R-36). `GUIDE_FEE_LR_A`, `GUIDE_FEE_LR_C`; `GUIDE_PACKET_SAYS`, `ILND_PACKET_COUNTER_PAYMENTS`; `GUIDE_FEE_EDB_LEAD`, `ILND_PACKET_FEE_ROUTES`, `ILND_PACKET_MAIL_PAYMENT_LEAD` and the division's `ILND_PACKET_MAIL_*` block (both with none); the installment block (`shows('form_103a')`, labelled `named('form_103a', GUIDE_FORM_NAMES.form_103a)`): `FORM_103A_SAYS`, `FORM_103A_LINE_2_DEADLINE`, `FEE_TERMS_RULE`, `FEE_TERMS_JUDGE`, `FEE_TERMS_FEES_PAGE`, `FEE_TERMS_NOT_CHECKED`; the waiver block (103B, likewise): `GUIDE_FEE_WAIVER`, `GUIDE_FEE_WAIVER_TABLE`.
6. **After filing** (`GUIDE_HEADING_AFTER`): `GUIDE_LABELS.meeting`: `GUIDE_MEETING`, `_ZOOM`, `_OATH`. `GUIDE_LABELS.trustee`: `GUIDE_TRUSTEE_TAX`; `GUIDE_TRUSTEE_LEAD` and the `GUIDE_TRUSTEE_ITEMS` list; `GUIDE_TRUSTEE_PREFERENCES`. `GUIDE_LABELS.course`: `GUIDE_COURSE`, `GUIDE_COURSE_LIST`, `GUIDE_GUIDE_SAYS`, `ILND_GUIDE_DISCHARGE`, `GUIDE_COURSE_DISCHARGE`, `GUIDE_COURSE_CERTIFICATE`, `GUIDE_COURSE_NOTICE`. The Form 108 bullet (as in Filing): `GUIDE_FORM_108_PERFORM`, `STATUTE_521_A_2_B` as a `<blockquote>`, one `<p>` a line, `STATUTE_521_A_2_B_CITATION` under it; `GUIDE_FORM_108_STATUTES`, then two `WhatDoesThisMean` panels, `label={STATUTE_362_H_CITATION}` and `label={STATUTE_521_A_6_CITATION}`, each holding its statute, closed. `GUIDE_LABELS.amend`: with facts, `fill(GUIDE_AMEND_FEE, { fee: money(cents(facts.amendment_fee.amount)) })` or `GUIDE_AMEND_FEE_NONE` while that field is null; with `facts === null`, neither; then `GUIDE_AMEND_SERVE`.
7. **Help:** `PLANS_EFFECTS_HELP`.
8. **Sources:** `GUIDE_SOURCES_HEADING` at the four headings' level, `GUIDE_SOURCES_NOTE`, then an `<ol>` of all 27 `GUIDE_SOURCES` on every view (R-OP-d): `[Sn]`, a link of its title to its url (and `also`'s, for S14), and `fill(GUIDE_SOURCE_READ, { read_date: formatIsoDate(source.read) })`.

## Rulings carried

**The owner (verbatim where quoted; tasks in parentheses):**

- **I19** (2026-12-07): "Approve as recommended (Recommended)". The ten points, verbatim:
  1. "Form 101 page 7's "If you are not represented by an attorney, you do not need to file this page." is not quoted until counsel C-36 rules. Neither is page 8's sentence (I14 (12)). The guide names Form 101's two signature places by their headings." (5, 8)
  2. "The $245 / $78 / $15 split is left out." (6)
  3. "DIG-288's 60-day pay advices are built (`GUIDE_PAY_ADVICES`; Rule 1007(b)(1)(E) and § 521(a)(1)(B)(iv), attributed, C-36)." (6, 9)
  4. "R19 / S:844 is met by one pointer, `GUIDE_SIGNING_BLANKS`, with no new plumbing." (6, 8)
  5. ""(Room 710)" is cut from the drop box's location (S:735)." (5)
  6. "The meeting's dismissal sentence is left out until a rule is read behind it, or counsel rules." (6)
  7. "The court's payment mailing block shows in the fee section, not under "By mail"." (9)
  8. "The draft's smaller wording choices are kept: no Part 7 declaration quote, § 521(a)(6)'s closing paragraph shown, and `PLANS_EFFECTS_HELP` unchanged." (5, 10)
  9. "Form 122A-1Supp's timing quotes Form 122A-1's own instruction (`GUIDE_SUPP_TIMING` and `FORM_122A1_SUPP_INSTRUCTION`)." (5, 6, 9)
  10. "Form 122A-2 is out of the 14-day list." (6, 9)
- **I20** (2026-12-08, replacing R-OP-c): the dashboard shows the guide whenever the forms list holds a generated form, also after a refused packet read; then its figures come from a session read the dashboard makes for this and its conditional forms are named by rule, as on Review, with no new words. PL-16 settles the read, its state, its stale replies and the hiding while it is out or if it fails; PL-17 rules that a refused first load still shows no guide (cost 31). (3 note, 8, 10, 11)
- **I21** (2026-12-08): `GUIDE_INTRO`'s second sentence is "Most facts give the number of their source, listed at the end." (grade 3.9, C-36). The words file already holds it, and Task 6 pastes it from there; R-OP-a stands, true against this wording (cost 29). (6)
- **I3:** 4i-iii is the signing and filing guide, built after the 12/26 re-template. **I2, R1 (1226):** the order ends with 4i-c, then this PR; it names the 12/26 editions and rebases onto 4i-c's words (`FORM_REVISIONS.schedule_c`, the spec block). (4, 12)
- **I9:** by rule on Review, the packet's list on the dashboard, no packet before Complete. (3, 8-11)
- **I10:** Cornell LII for every statute and rule; the amendment fee as a dated table and a `REFERENCE_TABLES.md` section. (2, 5)
- **I14 (8), (12):** the certificate-timing conflict is named, not decided; page 8's notice paragraphs are not shown. (6, 8)
- **R7 (1226):** `FORM_REVISIONS.form_101 = '12/26'` stands. **R1-R10 otherwise** touch nothing here.

**The controller:** R-IMP (6, 10); R-DATES (1, 5); R-OP-a, (ii): `GUIDE_CITES` holds W's Source cells' 60 keys (PL-11) and `GUIDE_FROM_THE_FORM` shows only on the 122A-2 row and after the Supp sentence (7, 8, 10; PL-3); R-OP-b: `GUIDE_SIGNING_PAGE_8` in page 8's sub-row, pinned there (8; PL-2); R-OP-d: all 27 sources on both views (8). Each is a reversible owner-visible cost. R-OP-c is replaced by I20 (8, 10, 11; PL-16), its record kept as cost 24; PL-17 (cost 31) leaves a refused first load without a guide.

**D§10's rulings, one line each:**

- **R-1.** `AmendmentFeeSchedule(DatedTable)`, national, unencrypted, two rows citing [S12]. (2)
- **R-2.** `0014` by hand in `0012`'s shape, diffed against a scratch `makemigrations`; `0015` data with `ROWS` inline. (2)
- **R-3.** No subclass and no server sentence: `amendment_fee_reply` turns `NoTableInForce` into `None`. (2, 3)
- **R-4.** The restore fixture `amendment_fees` loads both rows when the table is empty. (2)
- **R-5.** `guide_facts` is `{fee, amendment_fee, division}`, each `None` rather than raising, with no `fill_date` key. (3)
- **R-6.** It rides on the session read, every PATCH and PUT reply (one serializer) and the packet reply. (3)
- **R-7.** Review's division is `divisionOf(county)`; the dashboard's is the packet reply's `guide.division`. (8, 9, 11)
- **R-8.** The wizard holds `guideFacts` from the mount's fresh read only, never a PATCH reply (cost 27). (11)
- **R-9** (as I20 amends it). The dashboard renders on `!isLoading && forms.length > 0 && guide !== undefined`; every packet read sets `guide`: a reply its own facts and list (`guideFromPacket`), each `catch` `undefined` and then a session read's facts, by rule (`guideFromSession`); a session read that fails leaves `undefined` (PL-16). `isLoading` hides it with the cards while `loadForms` runs (PL-16), and a refused first load leaves `forms` at `[]`, so no guide shows (PL-17). (11)
- **R-10.** Review never builds the packet: a `Mock` patch of `apps.forms.registry.packet`, a mutation, and a wizard test seeing no `/forms/packet/` request. (3, 11)
- **R-11.** 12 `FORM_REVISIONS` keys, single-quoted, one a line, in registry order, each pinned by a page-1 title pattern. (4)
- **R-12.** 103B joins `SIGNING_LINES` with both name boxes in `STILL_PRINTS`, the `WAIVER` answers, the sort key and the two packet assertions. (4)
- **R-13.** DIG-574's two non-slow guards read the raw index; the predicate's result is pinned exactly. (4)
- **R-14.** `guideSources.ts`, one `GUIDE_SOURCES_READ_ON`, `also` on S14 only (cost 25). (1, 5)
- **R-15.** `GUIDE_CITES`; in-sentence tag links named `[Sn] title`; the render sweep and the lead test, both through `sentenceText`. (7-10)
- **R-16.** The six statutes hold W's text; `STATUTE_521_A_2_A` keeps its uscode.house.gov URL line and gains a comment naming the guide's Cornell copy, with no date, and `PlansStep.test.tsx`'s describe names no source and no date (PL-15); a closed list of 29. (1, 5)
- **R-17.** Nine `ILND_` quotes, unscored and unmarked, guarded by the closed list, a render test, Task 1 and C-36; never called "pinned to the source". (5)
- **R-18.** `FORM_101_PART_7_HEADING`'s `QUOTES` row; `FORM_122A1_SUPP_INSTRUCTION` pinned squeezed; `FORM_122A1_PREFIXES`. (5)
- **R-19.** 102 `GUIDE_` names, verbatim, each mark directly above its export. (6)
- **R-20.** `upl-guide-copy.test.ts`: (a) closed list, (b) exact words, (c) ADVICE, (d) imperatives, (e) no date literal, (f) marks (6); (h) the quotation marks (8); (g) the import pin and the union render (10).
- **R-21.** The imperative check of Reference D. (1, 6)
- **R-22.** `US_FILLED` gains `GUIDE_COURSE_LIST`; four fills scored; three names join `upl-petition-copy.test.ts`'s lists. (1, 6)
- **R-23.** One component, two prop shapes, `<details>` (group) on Review and `<section>` (region) on the dashboard; no live region. (8-10)
- **R-24.** `GUIDE_CONDITIONAL_FORMS` equals the registry's non-`_always` forms, in order. (7)
- **R-25.** Fees through `money(cents())`, dates through `formatIsoDate`. (8)
- **R-26.** The shipped tests at risk and their handling (D§10's table), carried into each task's named runs. (3-11)
- **R-27.** `test_guide_layout_facts.py`, its exact imports and its array reader. (7)
- **R-28.** Task 1 runs first; a stop stops the build, Task 4 included. (1)
- **R-29.** E2E locators and the three journeys. (12)
- **R-30.** Docs; no operator sentence about prod unless written from `ls-tree origin/prod`. (2, 12)
- **R-31.** Plane comments after the PR opens; five tickets move to Done on merge; two new tickets, plus a third for the owner (the Supp's two name families, Task 5). (12)
- **R-32.** Gates on Task 4 and Task 11; expected counts first; Postgres 75. (4, 11)
- **R-33.** The spec block from the ledger, after the build. (12)
- **R-34.** `COURT_FORM_101B_URL` stays outside the sources record; Task 1 re-reads it; its comment loses its date; every guide `href` is a source or that page. (1, 6, 10)
- **R-35.** I9 on Review tested on the whole surface, with the `named()` and `shows()` mutations. (10)
- **R-36.** `facts === null` renders no fee and no amendment-fee sentence. (9, 10)
- **R-37.** Implementers run named files, never the whole vitest suite. (all)

**Plan rulings**, each listed in the self-review:

- **PL-1. The task map** (above).
- **PL-2. R-OP-b is pinned.** D left `GUIDE_SIGNING_PAGE_8`'s place unpinned pending the owner. R-OP-b settles it, and its cost line ("one test pin changes") assumes a pin, so Task 8's `form_101s_two_places_are_named_by_the_forms_own_headings_in_quotation_marks` asserts it inside page 8's sub-row's list item.
- **PL-3. R-OP-a's (ii) is pinned both ways.** `GUIDE_CITES` holds exactly Reference B's 60 keys (`GUIDE_FORM_108_DIFFER` and `GUIDE_FEE_NONE` absent), and the render sweep's rows for `GUIDE_SIGNING_DATE`, `GUIDE_SIGNING_LINE_15`, `GUIDE_SIGNING_NONE`, `GUIDE_FORM_108_DIFFER` and `GUIDE_FEE_NONE` assert no tag and no `GUIDE_FROM_THE_FORM` in their elements. D's option (i) is the reversal, not a recommendation.
- **PL-4. Import paths** are Reference E's. `fill` comes from its definition, `assetGaps.ts` (`export function fill`, at 636dd23), not from `claimNames.ts`, which only re-exports it for the claims steps (D§0.2 names `ReviewStep`'s import, not the guide's).
- **PL-5. Scratch** follows "In practice"; Task 1's word checks run on data files and scripts there.
- **PL-6. The baseline diff** is a docstring and a comment (Pre-flight 5), where D said "no code file".
- **PL-7. The re-read reads with WebFetch** (ilnb.uscourts.gov refuses curl), with Exa's page fetch as D§5.1's fallback, and the PDFs WebFetch saves, each copied into its own empty directory.
- **PL-8. Every mutation is its own numbered step:** thirty-five (Tasks 2, 3, 4 ×2, 5, 6, 7 ×8, 9 ×3, 10 ×7, 11 ×11; I20 added Task 10's Step 10 and Task 11's Steps 10-12, and the I20 check added Task 11's Steps 13-15), plus Task 4's slow RED. A guard green on arrival, and an absence assertion that passes before its code exists, each get one. A mutation of a `frozen` file (Task 7's two on `form_101.json`) is reverted with `/opt/local/bin/git checkout -- <path>`, then `/opt/local/bin/git diff --exit-code -- data/forms/schemas` exits 0 before the next step.
- **PL-9.** D's `test_form_views.py:1137` is `TestPacketEndpoint::test_lists_the_filers_forms_in_filing_order` (at 636dd23).
- **PL-10. Task 12's E2E runs on the controller**; its implementer runs eslint, prettier, `test_claude_md_asset_order.py` and the byte check. No gate runs on Task 12's commit: it changes no backend or `frontend/src` file, the head gate on Task 11 stands for every file a gate checks, `frontend/e2e` has no typecheck (DIG-570), and Step 1's eslint and prettier, Step 4's doc test and Step 6's E2E cover what it touches (as 4i-c's Task 6).
- **PL-11. `GUIDE_FEE_NONE` carries no tag.** W outranks D: W§2.4.7's Source cell gives it no [Sn] (`GUIDE_AMEND_FEE_NONE`'s cell reads "same", so it keeps [S12, S14]), and R-OP-a ships the untagged sentences as approved. D§5.5's 61 becomes 60; the union stays 27. Cost 29 names it. Reverse: add `GUIDE_FEE_NONE: ['S12']` to `GUIDE_CITES` and its sweep row's tags (no new words).
- **PL-12. `GUIDE_SIGN_PLACES.form_101` is `'Form 101'`.** W's cell reads "form_101: Form 101 (two sub-rows below)"; the parenthetical is the table's note on layout (Reference F renders the sub-rows), as D T7b's `'Form 101'` reads it. The other nine values are W's cells whole.
- **PL-13. The footer fixture date is `'2001-02-03'`** (Task 8), not D T7b's `'2026-12-01'`: a formatting fixture that can't be taken for a read date under R-DATES. It tests the same thing.
- **PL-14. The PR body ends with the attribution footer** the controller's session gives for PR bodies (D§13: "the robot line and session link"); commits carry none (Rule 14, which concerns commit messages, and the task applies it under Commits). This departs from 4i-c's plan, which extended Rule 14 to the PR body; D§13 outranks a format precedent.
- **PL-15. Only § 521(a)(2)(A) gains a Cornell citation.** `formText.ts:896-903` (at 636dd23) is one header for Your Plans' four statutes (their uscode.house.gov fetch, its date and the normalisation rule), and `:904-905` is the only 521 line; `PlansStep.test.tsx:505`'s describe pins all four. The guide quotes only `STATUTE_521_A_2_A` (W:39, W:170; I10 covers what the guide cites), and Task 1 re-reads only it, so § 722, § 524(c) and § 365(p)(2) keep their uscode source. Task 5 keeps the header and the 521 URL line byte for byte, since step 9's text was pasted from uscode.house.gov and a comment naming another source would misstate its provenance (controller, PL-15 as amended before owner review). It adds one comment line after `:905` naming the guide's Cornell copy, and gives the describe a title with no source and no date (W:170 asks only "with no date"), where D T5 and R-16 named Cornell for all four pins. The comment states only what the guide cites, never the outcome of a comparison: Task 1's re-read checks equality, and a difference stops the build.
- **PL-16. I20's refused read, as Task 11 builds it** (Tasks 3, 8 and 10 serve it).
  - **The read** is `api.intake.getSession(session.id)` (`frontend/src/api/client.ts:376`, at 636dd23), called by `FormDashboard` itself. It never goes through `IntakeContext`'s `loadSession` or `completeSession`: both call `setSession`, `loadForms` is a `useCallback` on `[session]`, and a context read would run `loadForms` again, which would be refused again and read again, without end (the gap and dischargeability effects would run again too).
  - **When:** only from the two `catch` blocks a refused packet read reaches, `loadForms`' and Generate All's reload's; never on mount and never after a packet reply. `loadForms`' one `catch` also takes a failed forms-list read (one `Promise.all`), so a failed forms-list read on a reload reads the session too; the cards it held stay, and the guide shows beside them by rule, as W§0's rule reads on the cards shown. On a first-load refusal `forms` stays `[]`, so no card and no guide show, and the read changes nothing on the page (one session GET); PL-17 rules on that. `loadForms` is otherwise untouched.
  - **`isLoading`:** the mount also waits on `!isLoading`. Every `loadForms` run sets it (the first load, and the reloads after a Download, a Mark as Filed, the pair's Mark as Filed and the `try again` button), and while it is true the loading text replaces the cards and the guide together. Generate All's inline reload never sets it.
  - **The state** is one value, `guide: { facts: GuideFacts | null; byRule: boolean } | undefined`, so the facts and the way forms are named never disagree. The mount passes `packet={guide.byRule ? null : packet}`: neither `catch` clears `packet`, which still holds the list from the last reply that landed, and I20 names the forms by rule instead.
  - **Stale replies:** the ref `guideReads` takes the next number whenever a packet reply lands, success (`guideFromPacket`) or refusal (`guideFromSession`). A session reply writes only while the number it took is still the latest. "Later" means "landed later", the rule every other packet field on the dashboard follows: a packet reply that lands after a refusal wins over that refusal's session read, and a session reply that lands first is replaced when the packet reply lands. A session read's failure calls no setter (its `catch` only logs), so a failure landing late can't hide a later packet reply's guide (Task 11's `a_session_read_failing_after_a_later_packet_read_changes_nothing`, with its Step 15 mutation).
  - **The figures:** the session read's `guide` is the packet reply's `guide_facts` (Task 3). I20's "fill date" is no key (R-5): the guide shows no date of its own, and the server's fill date chooses the two fee rows `guide_facts` reads.
  - **The view:** `<FilingGuide view="dashboard" packet={null} />` (Reference E). Rendering `view="review"` on the dashboard was rejected: it would put a closed `<details>` with `h4` and `h5` headings on a page whose own heading is `h1`, which I20 didn't ask for.
  - **The hiding.** One `setGuide(undefined)`, before the GET, does both jobs below, since the `catch` calls no setter. The cards and the refusal stay throughout.
    - **If the session read fails (the owner's instruction given with I20: a plan ruling, with its cost):** `guide` stays `undefined` and the dashboard shows no guide. Why: the owner's instruction given with I20; the session read is the only source I20 names for the guide's figures. **Cost** (owner-visible, cost 24): a filer whose packet read and session read both fail sees no guide on the dashboard until a later read succeeds; Review still shows it. **Reverse:** render it by rule with `facts={null}`, which R-36 already renders (no fee or amendment-fee sentence, both offices): in the `catch`, under the same `read === guideReads.current` check, `setGuide({ facts: null, byRule: true })`; no new words.
    - **While the session read is out (the plan's own ruling):** from the refusal until the read lands, `guide` is `undefined` and the dashboard shows no guide. Why: the guide on screen was the last packet reply's, and the refusal means that reply's list no longer applies. **Cost:** for the length of one session GET after a refused packet read, the dashboard shows no guide. **Reverse:** render it by rule with `facts={null}` until the read lands (`setGuide({ facts: null, byRule: true })` in place of `setGuide(undefined)` before the GET) and, so that a failure still hides it as the owner's instruction asks, `setGuide(undefined)` in the `catch` under the same check; no new words.
- **PL-17. A refused first load shows no guide** (the I20 check's F2, option (a)).
  - **Ruling:** on a first load whose packet read is refused, `loadForms`' `Promise.all` discards the forms list it read, `forms` stays `[]`, and no card and no guide show. `guideFromSession` still runs (one session GET), and its facts wait unseen until a later read fills `forms`. That is today's dashboard behaviour, which 4i-iii does not change. I20 is served once a load has filled `forms`: Generate All's reload, and every later `loadForms` packet read (a Download's, a Mark as Filed's, the `try again` button's), since a refused `loadForms` keeps the cards it held. The guide also hides, with the cards, while `isLoading` is true (PL-16).
  - **Why:** W§0's rule reads on the forms list the dashboard holds, and a refused first load holds none. Serving I20 there means reading the forms list apart from the packet, which changes the dashboard's first load for every refusal, not only the guide's.
  - **Cost if wrong** (owner-visible, cost 31, reversible): during a refused-read window, such as April 2027 before the next median table is loaded, a fresh dashboard load shows no cards and no guide, though Review still shows the guide. **Reverse** (option (b)): read the forms list so its result survives a packet refusal (for example `Promise.allSettled`), and gate the guide on a separate "holds a generated row" flag rather than on `forms` (setting `forms` while `packet` is empty would label filed rows "no longer in your current packet"), with a test that a refused first load whose forms list holds a row shows the guide by rule from the session read. That changes the dashboard's existing first-load behaviour.

## Review Focus

D§7's six filer situations, then R-IMP and R-DATES, each with its owning tests (written before the code):

1. **A waiver filer on the dashboard never sees Form 103A** (D§7.1, I9). Task 11: `a_waiver_filers_guide_names_form_103b_and_never_form_103a`. Task 10: `the_dashboard_names_only_the_conditional_forms_its_packet_holds`, with the `shows()` mutation. Task 9: `the_at_filing_list_names_the_fee_forms_by_rule_or_packet` and `a_base_packet_never_shows_the_supp_bullet`, each with its own mutation. Task 12: Maria's journey.
2. **A Western filer on Review whose line 15 is "not yet"** gets Rockford, the by-rule names and no packet read (D§7.2). Task 11: `review_shows_the_filers_own_division_and_names_conditional_forms_by_rule`, `review_with_no_county_shows_both_offices`, `review_shows_the_guide_from_the_session_read_and_reads_no_packet`, with its Step 14 mutation. Tasks 8 and 9: the view × division matrices. Task 10: `review_names_every_conditional_form_by_rule`, with the `named()` mutation. Task 3: `test_the_session_read_never_builds_the_packet`, with its mutation.
3. **No fee row in force** (D§7.3): no failed read, no figure from nowhere. Task 3: `test_a_session_read_with_no_fee_row_in_force_still_answers` and the two mixed-state tests. Task 10: `with_no_fee_in_force_the_guide_names_the_schedule_and_shows_no_figure`, the mixed states and no facts. Task 2: `test_no_amendment_fee_before_december_2023_refuses_with_one_log_line`.
4. **The amendment fee either side of December 1, 2026** (D§7.4). Task 2: the four lookup tests and the twin's mutation. Task 3: `test_the_session_reads_amendment_fee_changes_on_december_1`. Task 12: `$38.00` on the real date.
5. **A filer above the median, and one with a Supp outcome** (D§7.5): 122A-2 out of the 14-day list. Task 9: `the_dashboard_keeps_form_122a2_out_of_the_fourteen_day_list` (with its mutation) and `a_supp_packet_shows_the_supp_has_no_place_to_sign_and_quotes_form_122a1`. Task 11: the shipped Supp absence test runs with the guide rendered.
6. **A packet changed or refused after Generate All** (D§7.6, I20, PL-16). Task 11: `a_refused_packet_reload_after_generate_all_shows_the_guide_from_a_session_read_by_rule`, `a_refused_packet_read_after_a_download_shows_the_guide_from_a_session_read_by_rule`, `a_refused_packet_read_whose_session_read_fails_hides_the_guide_and_keeps_the_cards`, `a_later_successful_packet_read_replaces_the_by_rule_guide_with_the_packets_own`, `a_session_reply_landing_after_a_later_packet_read_changes_nothing`, `a_session_read_failing_after_a_later_packet_read_changes_nothing` and `generate_all_takes_the_reloaded_packets_guide`, with nine mutations (Steps 5-8, 10-13, 15). A refused first load shows no guide (PL-17, cost 31). Task 8: `a_dashboard_with_no_packet_renders_reviews_words`, with Task 10's Step 10 mutation.
7. **An instruction in DigniFi's own voice reaching the guide** (R-IMP). Task 6: `the_imperative_check_reads_these_cases`, the `FORM_101B_LINK` mutation. Task 10: R-20 (g)'s import pin and `every_link_is_a_source_or_the_101b_page`.
8. **A read date typed by hand, or two dates** (R-DATES). Task 1: `the_read_date_is_one_real_day`. Task 5: `every_source_was_read_on_the_one_date`. Task 6: R-20 (e).

---

### Task 1: The words are checked, the guide's sources are re-read, and the read date is set (T1)

Runs before any code (R-28). It checks the approved words read-only, re-reads every source the guide cites, and commits one value. A changed fact, or a real defect in an approved sentence, stops the build for the controller, who takes it to the owner and counsel C-36 (C-38 for [S12], [S15] or LR 1006-1). No task is released past a stop (R-28).

Rulings carried: R-DATES, R-IMP; I19; R-14, R-16, R-21, R-22, R-28, R-34; PL-5, PL-7.

**Files** (at 636dd23):
- Create: `frontend/src/components/guide/guideSourcesReadOn.ts`, `frontend/src/components/guide/__tests__/guideSourcesReadOn.test.ts`.
- Read only: W§1-§3 (with the Read tool), Reference A and D, `frontend/src/constants/copy.ts`, `frontend/src/constants/formText.ts`.
- Scratch (never staged): `$J/scratch-4iii/` (input data, scripts, saved sources).

**Interfaces:**
- Consumes: nothing.
- Produces:
  - `export const GUIDE_SOURCES_READ_ON = '<YYYY-MM-DD>';` in `guideSourcesReadOn.ts`, the day of the re-read in America/Chicago, the file's only export. Task 5's `GUIDE_SOURCES` entries read it.
  - The ledger's word-check table (Steps 1-2) and per-source table (source, fetched, facts checked, verdict, any correction). Task 5 applies each recorded title or URL correction; Task 12's PR body names the date and every source re-read.

- [ ] **Step 0: Check for drift.**
  - `/opt/local/bin/git rev-parse HEAD` is the plan commit on `636dd23`.
  - `test -d frontend/src/components/guide` fails (no such directory yet).
  - `/usr/bin/grep -c "^export const GUIDE_" frontend/src/constants/copy.ts` prints `1` (`GUIDE_FORM_101A_BOXES_BLANK`); `/usr/bin/grep -c "DRAFT: counsel C-36" frontend/src/constants/copy.ts frontend/src/constants/formText.ts` prints `0` for each.
- [ ] **Step 1: Grade the approved words as the tests will score them** (D§5.1 step 0, R-22). Write two data files with the Read tool's text of W§2, never retyped:
  - `$J/scratch-4iii/guide-words.json`: one `{"key", "text"}` per value, each whole string under its name, each record value under `NAME.key`, each array item under `NAME#i`; the four headings; the nine `GUIDE_LABELS` values; `GUIDE_FORM_101A_BOXES_BLANK` from `copy.ts`; `GUIDE_COURSE_LIST` once more as `GUIDE_COURSE_LIST@US`, with "U.S." replaced by "US".
  - `$J/scratch-4iii/guide-fills.json`, already filled: `GUIDE_FEE` with `$338.00`; `GUIDE_AMEND_FEE` with `$38.00` and with `$34.00`; `GUIDE_WHEN_IN_PACKET` with `Form 122A-1Supp (12/15)`; `GUIDE_OR_FORM` with `Form 103A, when it is in your packet`.
  - Run the grader ("In practice") on the first with `--sub fee=fee --sub form=form --sub edition=edition --sub n=n --sub read_date=read_date` (a placeholder's own letters as words, as `reading-level.test.ts` scores the raw string) into `raw.json`, and on the second with no `--sub` into `filled.json`.
  - Expected: no entry of five words or more over 9, and each whole string's grade equal to W's "Grade (highest)" first figure (`GUIDE_COURSE_LIST`'s recorded figure is the "US" one, 6.9). Through `printf`, the ledger records the entry counts, the OVER keys and each key whose grade differs from W's. An OVER key stops the task for the owner; a difference at or under 9 is recorded only.
- [ ] **Step 2: Run the imperative, ADVICE and whole-export checks over the approved words** (D§5.1 step 0). A scratch script (PL-5) applies:
  - Reference D's imperative rule over W§2's 97 `| GUIDE_… |` cells, the four headings, the nine `GUIDE_LABELS` values and the 19 `REUSED_IN_GUIDE` values read from `copy.ts`, with `FORM_101B_LINK` as its control. Expected: the control fails and nothing else does.
  - Reference D's ADVICE list over the 102 `GUIDE_` values. Expected: no hit.
  - The scanners' stand-in: no `GUIDE_` string of five words or more is a substring of any other string export of `copy.ts` or `formText.ts` (step 11 renders only those files' words, so this covers `LastFewYears2Step.test.tsx`'s `copySentences`), and no value matches `/overcome|rebut/i` or `/change it later/i`.
  - Output: a ledger table, one row per check, with each hit. **Any hit stops Task 1 for the owner before any code is written.** A hit that is the check's own fault is recorded as such, and Task 6 fixes the check.
- [ ] **Step 3: Re-read every source** (D§5.1, PL-7). For each source of Reference A, plus S5's Local Rules page (`https://www.ilnb.uscourts.gov/court-info/local-rules-and-orders/local-rules`, checked, not shipped) and `COURT_FORM_101B_URL` (R-34):
  - **How.** WebFetch the page. For a PDF, copy the file WebFetch saves into a new, empty `$J/scratch-4iii/src/<id>/` and read it with `pdftotext`. Each comparison is made by a scratch script that prints only "same" or the first differing words. Never quote a tool result without scanning it for the compression marker (Rule 16); a large page is searched inside a script and only the verdict printed.
  - **What is checked:**
    - Cornell: §§ 521(a)(2)(A), 521(a)(2)(B), 521(a)(6) with its closing paragraph, and 362(h), each compared whitespace-insensitively with `STATUTE_521_A_2_A` (`formText.ts`) and with W§1.3's text; the facts of § 109(h)(1), (h)(3), (h)(4), § 343, § 521(a)(1)(B)(iv) and (e)(2)(A)(i); Rules 1006(b) and (c), 1007(b)(1)(E), (b)(2)(B), (b)(7) and (c)(1), 2003(a)(1)(A), 4004(c)(1)(H) and 5009(b)(2), each as its `GUIDE_` sentence states it.
    - **The nine `ILND_` quotes, word for word** (W§1.4, each against its own source): the five `ILND_PACKET_*` against [S1] lines 43-45 and 107-119; `ILND_DROP_BOX_LOCATION_EASTERN`, `_WESTERN` and `ILND_DROP_BOX_DAYS` against [S11]; `ILND_GUIDE_DISCHARGE` against [S9] p.4. The script applies W§1.4's own transforms and no other, so none reads as a false stop: each drop-box location drops its "Chicago Office -" or "Rockford Office -" prefix, and the Eastern one also drops "(Room 710)" (I19 (5)); `ILND_PACKET_FEE_ROUTES` leaves out the "PAYMENT OF FILING FEE." run-in heading; `ILND_DROP_BOX_DAYS` is compared as the close of its sentence; each `ILND_PACKET_MAIL_*` array is compared as its lines joined by single spaces.
    - [S1]: the handwritten-signature lines, two copies and 50¢, the agency list, Form 108's 14 days and the fee-waiver figures page. [S2]: 3 submissions a day of 5 documents, scans of hand-signed pages, and nothing about a whole petition made outside eSR. [S3]: the PDF is there. [S4]: the at-filing items, the page 9 contact line, the photo ID front and back, the briefing's modes, and the embedded Form 122A-1's first page, whose page number the ledger records (W§3's S4 row: "the build confirms the page") with its instruction equal to `FORM_122A1_SUPP_INSTRUCTION` after `_squeezed`.
    - **The recorded absence** (W§3, W§2.4.3, behind `GUIDE_FORM_101A_DEPOSIT`'s second sentence): search [S1], [S3], [S4], [S5] and [S9] for how a Form 101A rent deposit is given to the clerk. Still absent: no stop, and the ledger and Task 12's `REFERENCE_TABLES.md` section record "not found in [S1], [S3], [S4], [S5] or [S9]" with the read date's constant. Any procedure found: **stop**, since the sentence would no longer be true.
    - [S27]: G-20 and the facts its sentences state, then its "Mail to courthouse" list for the eSR documents, with the Eastern Division address and Room 710 (W§3's S27 row: "the build confirms it"); the ledger records the block as read. It is not shown, so a difference is recorded, not a stop. [S5]: LR 1006-1(A), (C) and (D) and 1009-1(C). [S9]: pp. 3, 4, 7, 9, 10, 11 and 16, both office addresses and both `CLERK_PHONE_*` numbers. [S11]: both drop-box locations, the hours, and "Monday through Friday, excluding federal holidays.". [S12]: $338, the amendment row's $34 and $38, and the header "Effective 12/01/2023". [S14]: "Amended Schedules $34 $38". [S15], [S17], [S19] and [S29] (four equal payments, the first within 30 days): the facts their sentences state. [S28]: (312) 229-6344.
    - justice.gov: [S7], [S18] and [S20] answer and are titled as listed. `COURT_FORM_101B_URL` still answers as the Form 101B page.
  - **Stop** (R-28): any change to a word of a quote, a figure, an effective date, an address, a phone number, hours, or a statement a `GUIDE_` sentence makes (the recorded absence included), or a page that no longer answers. Report it to the controller with the old and new words, and stop.
  - **Not a stop:** a moved line, page or paragraph pinpoint (it reaches only comments), or a changed page title or URL while the page says the same thing. Each is recorded as a correction for Task 5.
  - The ledger's per-source table: source, fetched (WebFetch or Exa), facts checked, verdict, correction.
- [ ] **Step 4: Write the failing test** `guideSourcesReadOn.test.ts`:

  ```ts
  import { GUIDE_SOURCES_READ_ON } from '../guideSourcesReadOn';

  it('the_read_date_is_one_real_day', () => {
    expect(GUIDE_SOURCES_READ_ON).toMatch(/^\d{4}-\d{2}-\d{2}$/);
    expect(new Date(`${GUIDE_SOURCES_READ_ON}T00:00:00Z`).toISOString().slice(0, 10)).toBe(
      GUIDE_SOURCES_READ_ON,
    );
    // Never in the future: today in Chicago, as YYYY-MM-DD.
    const today = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/Chicago' }).format(
      new Date(),
    );
    expect(GUIDE_SOURCES_READ_ON <= today).toBe(true);
  });
  ```

  The test can't hold a lower bound without a date literal (R-DATES), so the controller checks it at Step 9.
- [ ] **Step 5: Run it red.** `fe.sh npx vitest run --maxWorkers=2 src/components/guide/__tests__/guideSourcesReadOn.test.ts` fails: the import can't be resolved.
- [ ] **Step 6: Implement.** Create `guideSourcesReadOn.ts` holding only the comment "The day DigniFi last re-read every source the signing and filing guide cites. Set only by a re-read of every source, in a commit of its own; docs/REFERENCE_TABLES.md says how." and `export const GUIDE_SOURCES_READ_ON = '<YYYY-MM-DD>';`, the value printed by `TZ=America/Chicago date +%F` on the day Step 3's last source was read.
- [ ] **Step 7: Run it green.** The same file; `tsc`; `eslint` and `prettier --check` on the two files.
- [ ] **Step 8: Pre-commit checks.** The count table (one vitest file, 0 → 1).
- [ ] **Step 9: Commit.**
  - `/opt/local/bin/git add frontend/src/components/guide/guideSourcesReadOn.ts frontend/src/components/guide/__tests__/guideSourcesReadOn.test.ts`.
  - Then `/opt/local/bin/git commit -m "Forms 4i-iii Task 1 (T1): The guide's sources are re-read, and the read date is set"`.
  - (controller) `/opt/local/bin/git log -1 --format=%cI` prints the commit's time with its offset. Converted to America/Chicago, its date is the value, or the day after it for a commit made past midnight. Anything else goes back to the implementer. The ledger records both.
- **Repeatable.** When the controller or the owner asks (for example when the merge lags), Steps 1-3 run again and one commit changes only the value, with the subject `Forms 4i-iii: The guide's sources are re-read again`. The PR body names the date.

---

### Task 2: The amendment fee is a dated table (T2)

I10: $34 through November 30, 2026 and $38 from December 1, 2026, looked up on the fill date like every dated table (D§3).

Rulings carried: I10; R-1 to R-4, R-30.

**Files** (at 636dd23):
- Modify `backend/apps/districts/models.py`: `AmendmentFeeSchedule` right after `FilingFeeSchedule` (`:174-199`).
- Create `backend/apps/districts/migrations/0014_amendmentfeeschedule.py`, `backend/apps/districts/migrations/0015_amendment_fee_schedule_2023_2026.py`, `backend/apps/districts/amendment_fee.py`, `backend/apps/districts/tests/test_amendment_fee.py`.
- Modify `backend/conftest.py`: the fixture `amendment_fees` right after `filing_fee_2023` (`:73-89`).
- Modify `docs/REFERENCE_TABLES.md`: "Last updated" (`:4`), and a section "Amendment fee" after the filing fee's (`:114-144`) and before exemptions (`:148`).

**Interfaces:**
- Consumes: `DatedTable` (`apps/districts/models.py`); `in_force(rows, on, table, district="") -> models.Model`, `fill_date() -> date` and `NoTableInForce` (`apps/districts/dated_tables.py`).
- Produces:
  - `class AmendmentFeeSchedule(DatedTable)`: `amount = models.DecimalField(max_digits=8, decimal_places=2)`; Meta `verbose_name = "Amendment fee"`, `ordering = ["-effective_date"]`, `constraints = [UniqueConstraint(fields=["effective_date"], name="unique_amendment_fee_effective_date")]`; `__str__` returns `f"Amendment fee ({self.effective_date})"`. National and unencrypted. Its docstring names [S12]'s row "Amendment to Debtor's Schedule of Creditors, List of Creditors or Mailing List".
  - Migration `0014_amendmentfeeschedule` (`CreateModel` and `AddConstraint`, written by hand in `0012_filingfeeschedule`'s shape, depending on `("districts", "0013_filing_fee_schedule_2023")`).
  - Migration `0015_amendment_fee_schedule_2023_2026`: `ROWS` inline (a migration keeps running the code it shipped with), `load_rows(apps, schema_editor)`, `unload_rows(apps, schema_editor)` (each row removed by its `effective_date`), `RunPython(load_rows, unload_rows)`. Its comment cites [S12]'s two columns and [S14]'s "Amended Schedules $34 $38", with no read date. The rows:

    | amount | effective_date | valid_through | source_url |
    |---|---|---|---|
    | `Decimal("34.00")` | `date(2023, 12, 1)` | `date(2026, 11, 30)` | `"https://www.ilnb.uscourts.gov/fee-schedule"` |
    | `Decimal("38.00")` | `date(2026, 12, 1)` | `None` | `"https://www.ilnb.uscourts.gov/fee-schedule"` |
  - `apps/districts/amendment_fee.py`: `AMENDMENT_FEE_TABLE = "Amendment fee"`; `amendment_fee_in_force(on: date | None = None) -> AmendmentFeeSchedule`, returning `in_force(AmendmentFeeSchedule.objects.all(), on or fill_date(), AMENDMENT_FEE_TABLE)` and letting `NoTableInForce` out (no subclass, no sentence, R-3). Its docstring says the exception's message is the income-figures default, so no caller shows it to a filer.
  - The root `conftest.py` fixture `amendment_fees(db)`: when `AmendmentFeeSchedule.objects.exists()` is false, `importlib.import_module("apps.districts.migrations.0015_amendment_fee_schedule_2023_2026").load_rows(apps, None)`; returns the queryset. Its comment follows `filing_fee_2023`'s (a transactional teardown empties both rows together).

- [ ] **Step 0: Check for drift.** `/bin/ls -1 backend/apps/districts/migrations/0*.py | tail -1` prints `…/0013_filing_fee_schedule_2023.py`; `/usr/bin/grep -n "^class FilingFeeSchedule\|^def filing_fee_2023" backend/apps/districts/models.py backend/conftest.py` finds both. Record ruff baselines of the touched Python files.
- [ ] **Step 1: Write the failing tests** in `test_amendment_fee.py`, modelled on `test_fee_schedule.py` (its `ON_POSTGRES` and `migrate` fixture shape):
  - `test_the_amendment_fee_in_force_on_the_fill_date_is_34(db)`: `amendment_fee_in_force()` on the pinned 2026-10-16 has `(amount, effective_date, valid_through, source_url) == (Decimal("34.00"), date(2023, 12, 1), date(2026, 11, 30), "https://www.ilnb.uscourts.gov/fee-schedule")`.
  - `test_the_amendment_fee_is_34_on_november_30_2026(db)`: `on=date(2026, 11, 30)` gives `Decimal("34.00")`.
  - `test_the_amendment_fee_is_38_from_december_1_2026(db)`: `on=date(2026, 12, 1)` gives `(Decimal("38.00"), date(2026, 12, 1), None, "https://www.ilnb.uscourts.gov/fee-schedule")`.
  - `test_the_amendment_fee_is_38_in_2030(db)`: `on=date(2030, 6, 1)` gives `Decimal("38.00")` (a stray `valid_through` fails here and in the December 1 tuple under sqlite).
  - `test_no_amendment_fee_before_december_2023_refuses_with_one_log_line(db, caplog)`: `on=date(2023, 11, 30)` raises `NoTableInForce`; exactly one ERROR record, naming `"Amendment fee"` and `"2023-11-30"`.
  - `test_the_restore_fixture_puts_both_migrated_rows_back(request)` (`@pytest.mark.django_db(transaction=True)`): delete every row, `request.getfixturevalue("amendment_fees")`, then the count is 2.
  - `test_the_restore_fixture_leaves_the_migrated_rows_alone(amendment_fees)`: the count is 2.
  - `test_undoing_the_amendment_fees_removes_both_rows_and_redoing_loads_them_once(migrate)` (`@pytest.mark.slow`): at `0014` the table holds 0 rows; at `0015`, `[(r.amount, r.effective_date, r.valid_through, r.source_url) for r in rows]` in `-effective_date` order equals both rows of the `ROWS` table above, whole: `(Decimal("38.00"), date(2026, 12, 1), None, "https://www.ilnb.uscourts.gov/fee-schedule")`, then `(Decimal("34.00"), date(2023, 12, 1), date(2026, 11, 30), "https://www.ilnb.uscourts.gov/fee-schedule")`.
  - `test_undoing_the_amendment_fees_removes_both_rows_and_redoing_loads_them_once_on_postgres(migrate)` (`@ON_POSTGRES`, `@pytest.mark.postgres`), the same body, so the twin reads every field Step 5's mutation touches.
- [ ] **Step 2: Run them red.** `pt.sh apps/districts/tests/test_amendment_fee.py --ds=config.settings.test -q` errors at collection on the import of `AmendmentFeeSchedule`. Nothing else. That collection error is this file's RED, since no case can run without the model; after Step 3, `--collect-only -qq` lists the nine cases, and the ledger records them.
- [ ] **Step 3: Implement** the model, `0014`, `0015`, `amendment_fee.py` and the fixture, as in Interfaces. Prove `0014` (R-2): in a scratch copy of `backend/` (`$J/scratch-4iii/mm/`), run `makemigrations districts --name amendmentfeeschedule` and diff its operations against the hand-written file; the ledger records the diff (expected: field order and formatting only). The scratch copy is deleted.
- [ ] **Step 4: Run them green**, by path with no `-m`: `pt.sh apps/districts/tests/test_amendment_fee.py apps/districts/tests/test_fee_schedule.py apps/districts --ds=config.settings.test -q`. The ledger shows `test_fee_schedule.py`'s `migrate` round trip green (back to `0012` now also unapplies `0015` then `0014`, and the teardown re-applies the leaves) and the new round trip's reverse (`0015`: 0 rows; `0014`: no table). Then `check` and `makemigrations --check --dry-run` ("No changes detected"). The twin: `zsh $J/ppt.sh "apps/districts/tests/test_amendment_fee.py::test_undoing_the_amendment_fees_removes_both_rows_and_redoing_loads_them_once_on_postgres"`, collected and passing.
- [ ] **Step 5: Mutation.** Set the $38 row's `valid_through` in `0015`'s `ROWS` to `date(2026, 12, 31)`. Three fail under sqlite, `test_the_amendment_fee_is_38_from_december_1_2026` (its tuple's `None`), `test_the_amendment_fee_is_38_in_2030` (`NoTableInForce`) and the slow round trip, and the twin fails through `ppt.sh`, each on the $38 row's `valid_through`. Revert, and rerun all four green.
- [ ] **Step 6: `docs/REFERENCE_TABLES.md`.** "Last updated" takes this commit's day. The "Amendment fee" section has the four subsections `:8` asks of a new table:
  - where it is posted: [S12]'s row "Amendment to Debtor's Schedule of Creditors, List of Creditors or Mailing List", its two columns (header "Effective 12/01/2023", second column "FEES Effective 12/01/26"), and [S14]'s "Amended Schedules $34 $38";
  - how to add a row: a data migration that sets the previous row's `valid_through` to the day before the new row's `effective_date`, and the restore fixture `amendment_fees` loading it; undoing that migration removes its row (written on the code's own migrations, never about prod, R-30);
  - a check each December 1, beside the filing fee's;
  - the words that name it: the guide fills `{fee}` in `GUIDE_AMEND_FEE`, and `GUIDE_AMEND_FEE_NONE` shows while no row is in force.
- [ ] **Step 7: Pre-commit checks.** `ruff check` and `ruff format --check` on the six Python files; `prettier --check docs/REFERENCE_TABLES.md`; the count table (`test_amendment_fee.py` 0 → 9, the twin skipped under sqlite).
- [ ] **Step 8: Commit.**
  - `/opt/local/bin/git add backend/apps/districts/models.py backend/apps/districts/migrations/0014_amendmentfeeschedule.py backend/apps/districts/migrations/0015_amendment_fee_schedule_2023_2026.py backend/apps/districts/amendment_fee.py backend/apps/districts/tests/test_amendment_fee.py backend/conftest.py docs/REFERENCE_TABLES.md`.
  - Then `/opt/local/bin/git commit -m 'Forms 4i-iii Task 2 (T2): The amendment fee is a dated table, $34 through November 30, 2026 and $38 from December 1'` (single quotes, so the shell keeps the dollar signs).

---

### Task 3: The guide's facts ride on the session read and the packet reply (T3)

One read-only `guide` carrier, `{fee, amendment_fee, division}`, on every session reply and on the packet reply, read from one function that never builds the packet and never raises (D§4).

Rulings carried: I9, I10, I20 (a note only); R-3, R-5, R-6, R-7, R-10, R-26; PL-9, PL-16.

**Files** (at 636dd23):
- Create `backend/apps/intake/filing_guide.py`, `backend/apps/intake/tests/test_filing_guide.py`.
- Modify `backend/apps/intake/serializers.py`, `IntakeSessionSerializer` (`:1385`): the method fields (`:1410-1413`), `Meta.fields` (`:1417-1444`), `Meta.read_only_fields` (`:1446-1458`), and `get_guide` beside `get_income_window` (`:1607`).
- Modify `backend/apps/forms/views.py`: the packet action's reply (`packet`, `:404`; the `Response(` dict, `:429-438`).
- Modify `backend/apps/forms/tests/test_form_views.py`: `TestPacketEndpoint::test_lists_the_filers_forms_in_filing_order` (`:1134`, PL-9).
- Modify `frontend/src/types/api.ts`: `GuideFacts` after `FilingFeeAmount` (`:1185`); `guide?` on `IntakeSession` (`:25`), on `FormPacketResponse` (`:1545`, after `means_debts_answered?` at `:1559`) and on `Packet` (`:1563`, after `means_debts_answered` at `:1572`).
- Modify `frontend/src/api/client.ts`: the `api.forms.packet` mapper (`packet: async`, `:648`), whose return literal (`:650-660`) builds `Packet` field by field with no spread, gains `guide: response.guide` after `means_debts_answered: response.means_debts_answered ?? null,` (`:659`). Without it every packet-sourced guide on the dashboard renders with `facts` null. The edit sits below `getSession` (`:376`), so Task 11 Step 0's `:376` grep still holds.
- Modify `frontend/src/api/__tests__/client.test.ts`: a new `describe('the packet request', …)` at the end of the file (194 lines at 636dd23), which has no packet test yet.
- Modify `frontend/src/test/mocks/handlers.ts`: `mockGuide` near `mockSession` (`:72`); `mockSession` and the packet handler (`:389`) carry it.

**Interfaces:**
- Consumes: `amendment_fee_in_force` (Task 2); `fee_reply()` (`apps/intake/filing_fee.py`); `ILND_COUNTIES` (`apps/districts/counties.py`, county → `"Eastern"` or `"Western"`); `NoTableInForce`.
- Produces:
  - `amendment_fee_reply() -> dict | None`: `{"amount": f"{row.amount:.2f}", "source_url": row.source_url, "effective_date": row.effective_date.isoformat()}`, or `None` on `NoTableInForce`; never raises.
  - `guide_facts(session) -> dict`: `{"fee": fee_reply(), "amendment_fee": amendment_fee_reply(), "division": ILND_COUNTIES.get(county)}`, `county` read through `getattr(session, "household", None)` (`None` with no household or no county). It imports nothing from `apps.forms.registry`; its docstring says it never builds the packet (I9) and never raises. No `fill_date` key (R-5).
  - `IntakeSessionSerializer.guide = serializers.SerializerMethodField()`, `"guide"` in `fields` and `read_only_fields`, `get_guide(self, obj) -> dict` returning `guide_facts(obj)`. Imported at module level; if `check` shows an import cycle (`filing_fee` imports `apps.forms.services.fee_waiver`), imported inside `get_guide`, as `form_103a_filed` imports `GeneratedForm`, and the ledger says which.
  - The packet reply gains `"guide": guide_facts(session)`.
  - `export interface GuideFacts { fee: FilingFeeAmount | null; amendment_fee: FilingFeeAmount | null; division: 'Eastern' | 'Western' | null; }`; `guide?: GuideFacts` on `IntakeSession`, on `FormPacketResponse` and on `Packet` (optional, as `intention_exempt?` is, so no literal stops compiling).
  - `api.forms.packet` returns `guide: response.guide` beside its nine other fields, so the dashboard's `guideFromPacket` (Task 11) reads the reply's own facts (R-7). `tsc` accepts the mapper without it, since the field is optional; only this task's client test catches the omission.
  - `export const mockGuide: GuideFacts = { fee: { amount: '338.00', source_url: 'https://www.ilnb.uscourts.gov/fee-schedule', effective_date: '2023-12-01' }, amendment_fee: { amount: '34.00', source_url: 'https://www.ilnb.uscourts.gov/fee-schedule', effective_date: '2023-12-01' }, division: 'Eastern' };` `mockSession` (returned by the session GET and spread into the PATCH replies) and the default packet reply carry `guide: mockGuide`.
  - **Note (I20, PL-16):** the forms dashboard also reads the session's `guide`, through `api.intake.getSession`, after a refused packet read (Task 11). It serves as it stands: `IntakeSession.guide?: GuideFacts` has the packet reply's shape, `mockSession` carries `mockGuide` for every test file the default session handler serves, and I20's "fill date" is no key (R-5), since the server's fill date chooses the two fee rows. `FormDashboard.test.tsx` serves its own local `completedSession` (`:76-90`, from `describe('FormDashboard')`'s `beforeEach` at `:93-99`), which this task's handlers change doesn't reach; Task 11 gives it `guide: mockGuide`. `test_the_session_read_never_builds_the_packet` covers that read too, and Step 4 already runs `FormDashboard.test.tsx`. Nothing here changes for it.

- [ ] **Step 0: Check for drift.** `/usr/bin/grep -n "^class IntakeSessionSerializer\|def get_income_window\|def get_paystub_employer_name" backend/apps/intake/serializers.py` prints `:1385`, `:1607`, `:1599`; `/usr/bin/grep -n "def packet\|\"means_debts_answered\"" backend/apps/forms/views.py` prints `:404` and `:435`; `/usr/bin/grep -rn "from apps.forms.registry import" backend/apps/intake/serializers.py backend/apps/intake/filing_fee.py backend/apps/districts/counties.py` shows `SSN_PATTERN` only (R-10's patch target holds); `/usr/bin/grep -n "getSession: async\|packet: async\|means_debts_answered: response" frontend/src/api/client.ts` prints `:376`, `:648`, `:659`; `/usr/bin/grep -n "export interface FormPacketResponse\|export interface Packet " frontend/src/types/api.ts` prints `:1545` and `:1563`.
- [ ] **Step 1: Write the failing tests** in `test_filing_guide.py`, each reading the session GET (`/api/intake/sessions/{id}/`) as `test_petition_answers.py`'s read tests do, on a session with a `Household` whose county is set through `Household.objects.update_or_create(session=session, defaults={"county": …})`. Each test that reads a fee asks for the root fixtures `filing_fee_2023` and `amendment_fees`, so a transactional teardown run earlier can't empty its rows:
  - `test_the_guide_reads_the_fee_the_amendment_fee_and_the_division`: a Cook session on the pinned day: `body["guide"] == {"fee": {"amount": "338.00", "source_url": "https://www.ilnb.uscourts.gov/fee-schedule", "effective_date": "2023-12-01"}, "amendment_fee": {"amount": "34.00", "source_url": "https://www.ilnb.uscourts.gov/fee-schedule", "effective_date": "2023-12-01"}, "division": "Eastern"}`.
  - `test_a_winnebago_filer_reads_the_western_division`: `body["guide"]["division"] == "Western"`.
  - `test_a_filer_with_no_household_reads_no_division`: `None`.
  - `test_the_session_reads_amendment_fee_changes_on_december_1`: with `monkeypatch.setattr("apps.districts.dated_tables._today", …)`, on 2026-11-30 `amendment_fee == {"amount": "34.00", "source_url": "https://www.ilnb.uscourts.gov/fee-schedule", "effective_date": "2023-12-01"}`; on 2026-12-01 `{"amount": "38.00", "source_url": "https://www.ilnb.uscourts.gov/fee-schedule", "effective_date": "2026-12-01"}`.
  - `test_a_session_read_with_no_fee_row_in_force_still_answers(caplog)`: delete every `FilingFeeSchedule` and `AmendmentFeeSchedule` row in the test; status 200 and `body["guide"] == {"fee": None, "amendment_fee": None, "division": "Eastern"}`; among the read's ERROR records, exactly one names "Chapter 7 filing fee" and exactly one names "Amendment fee" (`in_force`'s one line a table), so `guide_facts` adds none, and a reader elsewhere that logs can't break the count. Both tables are open-ended, so only an emptied table reaches this state; this pins the log at one line a table a read.
  - `test_a_missing_amendment_fee_row_leaves_the_filing_fee`: only `AmendmentFeeSchedule`'s rows deleted; `fee["amount"] == "338.00"` and `amendment_fee is None`.
  - `test_a_missing_filing_fee_row_leaves_the_amendment_fee`: only `FilingFeeSchedule`'s deleted; `fee is None` and `amendment_fee["amount"] == "34.00"`.
  - `test_the_session_read_never_builds_the_packet`: `with mock.patch("apps.forms.registry.packet", mock.Mock()) as spy:` the GET is 200, `spy.assert_not_called()`, and `set(body["guide"]) == {"fee", "amendment_fee", "division"}`. Its docstring names the limit: a caller holding `from apps.forms.registry import packet` by name would escape the patch.
  - In `test_lists_the_filers_forms_in_filing_order`, the test first sets the county itself (`Household.objects.update_or_create(session=session_with_debtor, defaults={"county": "Cook"})`, not relying on `answer_household`'s default), then the key set gains `"guide"`, and `resp.data["guide"] == guide_facts(session_with_debtor)` with its `"division"` asserted `"Eastern"` and its `"fee"` and `"amendment_fee"` non-null.
  - In `client.test.ts`, `describe('the packet request', …)` holds `the_packet_reply_keeps_the_guides_facts`: a local fixture `GUIDE = { fee: { amount: '338.00', source_url: 'https://www.ilnb.uscourts.gov/fee-schedule', effective_date: '2023-12-01' }, amendment_fee: { amount: '38.00', source_url: 'https://www.ilnb.uscourts.gov/fee-schedule', effective_date: '2026-12-01' }, division: 'Western' }`, whose tokens differ from `mockGuide`'s (Eastern, $34.00), so the test can't pass on the default handler's reply; `server.use` answers `http://localhost:8000/api/forms/packet/` with `{ session: 7, form_types: ['form_101'], tables: [], guide: GUIDE }`; `expect((await api.forms.packet(7)).guide).toEqual(GUIDE)`. The fixture is a local literal, not `mockGuide`, which doesn't exist before Step 3.
- [ ] **Step 2: Run them red.** `pt.sh apps/intake/tests/test_filing_guide.py apps/forms/tests/test_form_views.py --ds=config.settings.test -q`: the new file errors on the import of `guide_facts`; the packet test fails its key set. `fe.sh npx vitest run --maxWorkers=2 src/api/__tests__/client.test.ts`: `the_packet_reply_keeps_the_guides_facts` fails, `guide` being `undefined` because the mapper drops it. Nothing else.
- [ ] **Step 3: Implement** `filing_guide.py`, the serializer field and the packet key, as in Interfaces; then `api.ts`, `client.ts` and `handlers.ts`.
- [ ] **Step 4: Run them green.** `pt.sh apps/intake/tests/test_filing_guide.py apps/forms/tests/test_form_views.py apps/intake/tests/test_petition_answers.py apps/intake/tests/test_property_affairs_answers.py --ds=config.settings.test -q` (the two query-count tests stay green: `guide_facts` reads neither of their tables); `pt.sh apps/intake apps/forms --ds=config.settings.test -q -m "not slow"`; `check`; `tsc`. Vitest (R-37), the files that read the session or packet replies or render their consumers: `fe.sh npx vitest run --maxWorkers=2 src/context/__tests__/IntakeContext.test.tsx src/api/__tests__/client.test.ts src/pages/__tests__/IntakeWizard.test.tsx src/pages/__tests__/FormDashboard.test.tsx src/components/wizard/steps/__tests__/ReviewStep.test.tsx src/App.test.tsx src/test/accessibility.test.tsx`.
- [ ] **Step 5: Mutation.** In `get_guide`, call `from apps.forms import registry; registry.packet(obj)` before the return. `test_the_session_read_never_builds_the_packet` fails on `assert_not_called`. Revert.
- [ ] **Step 6: Pre-commit checks.** `ruff check` and `ruff format --check` on the four Python files; `eslint` and `prettier --check` on `api.ts`, `client.ts`, `client.test.ts` and `handlers.ts`; the count table (`client.test.ts` gains a row). Grep the session-read path again for a by-name `packet` import (Step 0's command); record it.
- [ ] **Step 7: Commit.**
  - `/opt/local/bin/git add backend/apps/intake/filing_guide.py backend/apps/intake/tests/test_filing_guide.py backend/apps/intake/serializers.py backend/apps/forms/views.py backend/apps/forms/tests/test_form_views.py frontend/src/types/api.ts frontend/src/api/client.ts frontend/src/api/__tests__/client.test.ts frontend/src/test/mocks/handlers.ts`.
  - Then `/opt/local/bin/git commit -m "Forms 4i-iii Task 3 (T3): The guide's fee, amendment fee and division ride on the session read and the packet reply"`.

---

### Task 4: Twenty form editions and Form 103B's signing lines are pinned (T4)

P11 and P12: `FORM_REVISIONS` grows from 8 keys to 20, each pinned to its template's page 1; Form 103B's Part 5 joins `SIGNING_LINES` (DIG-597); two non-slow guards read the raw field index (DIG-574). No word is added.

Rulings carried: R-11, R-12, R-13, R-26, R-32; PL-8.

**Files** (at 636dd23):
- Modify `frontend/src/constants/formText.ts`: `FORM_REVISIONS` (`:1611-1622`), 12 keys; its comment (`:1609-1610`), rewritten; the 103A forward-reference comment inside it (`:1617-1618`), removed.
- Modify `backend/apps/intake/tests/test_petition_frontend_copy.py`: `test_the_revision_the_wizard_names_is_the_one_the_template_prints` (`:185-249`) and two new tests beside it.
- Modify `backend/apps/forms/tests/test_signing_lines.py`: the docstring (`:1-28`), `SIGNING_LINES` (`:34`), `STILL_PRINTS` (`:65`), `_printed` (`:86-112`) and two new guards.

**Interfaces:**
- Consumes: `get_all_form_types()`, `packet()`, `load_schema`, `index_path`; `WAIVER` (`test_form_views.py:79`); `answer_installments` (`apps/intake/tests/builders.py`).
- Produces:
  - `FORM_REVISIONS` with these 12 keys added after `schedule_c`, single-quoted, one a line (`_string_record` reads only `^  (\w+): '([^'\n]+)',$`), in registry order: `form_106dec: '12/15'`, `form_106sum: '12/15'`, `form_121: '12/15'`, `form_122a1: '12/19'`, `form_122a2: '04/25'`, `schedule_a_b: '12/15'`, `schedule_d: '12/15'`, `schedule_e_f: '12/15'`, `schedule_g: '12/15'`, `schedule_h: '12/15'`, `schedule_i: '12/15'`, `schedule_j: '12/15'` (W§1.2). No `list_of_creditors` key. The comment becomes "The edition each template prints beside its title (4b-R9), one key a line: every form type but the List of Creditors, which prints none; the signing and filing guide lists them, and test_petition_frontend_copy.py pins them to page 1's title line and to the registry"; the 103A "forward reference" sentence goes.
  - `PAGE_1_TITLES: tuple[tuple[str, str, str], ...]` (form type, template, title regex), each matched with `\s+(\d{2}/\d{2})` after it on the fitz-collapsed page-1 text (`" ".join(doc[0].get_text().split())`), as the 107, 103A, 103B and C blocks are:
    - `("form_106dec", "form_b106dec.pdf", r"Declaration About an Individual Debtor’s Schedules")` (curly ’);
    - `("form_106sum", "form_b106sum.pdf", r"Certain Statistical Information")`;
    - `("form_121", "form_b121.pdf", r"Statement About Your Social Security Numbers")`;
    - `("form_122a1", "b_122a-1.pdf", r"Chapter 7 Statement of Your Current Monthly Income")`;
    - `("form_122a2", "b_122a-2_0425-form.pdf", r"Chapter 7 Means Test Calculation")` (the title also prints once before "page 1" with no mark; the pattern takes the title followed by the mark);
    - `("schedule_a_b", "form_b106ab.pdf", r"Schedule A/B: Property")`;
    - `("schedule_d", "form_b106d.pdf", r"Schedule D: Creditors Who Have Claims Secured by Property")`;
    - `("schedule_e_f", "form_b106ef.pdf", r"Schedule E/F: Creditors Who Have Unsecured Claims")`;
    - `("schedule_g", "form_b106g.pdf", r"Schedule G: Executory Contracts and Unexpired Leases")`;
    - `("schedule_h", "form_b106h.pdf", r"Schedule H: Your Codebtors")`;
    - `("schedule_i", "form_b106i.pdf", r"Schedule I: Your Income")`;
    - `("schedule_j", "form_b106j.pdf", r"Schedule J: Your Expenses")`.
  - `SIGNING_LINES["form_103b"] = ["undefined_38", "undefined_39", "Date", "Date_2"]`; `STILL_PRINTS["form_103b"] = {"Debtor 1": "Priya Sharma", "Debtor.Name1": "Priya Sharma"}` (both name boxes: all four widgets, pages 1-4).
  - `_printed`'s sort key `lambda form_type: (form_type == "form_101a", form_type == "form_103b")` (the others in dict order, 103A among them, then 103B, then 101A); right after `answer_installments(session)`, `assert "form_103a" in packet(session) and "form_103b" not in packet(session)`; before 103B is built, the session's `FilingFee` takes `WAIVER`'s answers through `setattr` and `save`, then `assert "form_103b" in packet(session) and "form_103a" not in packet(session)`. A comment says 103A and 103B are never in one real packet. The docstring's last paragraph names 103B's waiver.
  - `_is_debtor_1_signing_box(row: dict, page_rows: list[dict]) -> bool`, the measured predicate (D§0.2): **signature leg** — `row["kind"] == "signature"`, its type is not `Signature`, and its label names none of `Debtor 2`, `attorney`, `judge`, `court` (case-insensitive); or **date leg** — its page holds a `kind == "signature"` row whose label names `Debtor 1` (any type), its own `kind` is not `signature`, and its label names `Debtor 1` and matches `/date|executed/i`. The docstring states the `Signature`-type exclusion and why (Form 101's Part 7 `/Sig` lines can't be bound, `schema.py`'s `_WIDGET_TYPES` has no `Signature`, so they stay blank by construction; the date leg still uses them to find page 7's dates), so nobody "fixes" it.
  - `DEBTOR_1_SIGNING_BOXES: dict[str, set[str]]`, the predicate's exact result over the 21 schemas' templates: `form_101` {`undefined_23`, `MM`, `DD`, ` YYYY`, `MM  DD_2`, ` YYYY_4`}; `form_101a` {`undefined_38`, `Date`}; `form_103a` {`Debtor Sig.1`, `Debtor date.1`}; `form_103b` {`undefined_38`, `Date`}; `form_106dec` and `form_121` {`Debtor1.signature`, `Executed on`}; `form_107` and `form_108` {`Signature of Debtor 1`, `Date signed Debtor 1`}; `form_122a1` and `form_122a2` {`Debtor1.sig`, `Debtor1.Date signed`}.

- [ ] **Step 0: Check for drift.** `/usr/bin/grep -n "^export const FORM_REVISIONS" frontend/src/constants/formText.ts` prints `:1611`; `/usr/bin/grep -n "^SIGNING_LINES\|^STILL_PRINTS\|^def _printed\|sorted(SIGNING_LINES" backend/apps/forms/tests/test_signing_lines.py` prints `:34`, `:65`, `:87`, `:101`; `/usr/bin/grep -n "^WAIVER" backend/apps/forms/tests/test_form_views.py` prints `:79`. Record the slow file's run at the parent (Step 8 compares).
- [ ] **Step 1: Write the failing tests.**
  - In `test_the_revision_the_wizard_names_is_the_one_the_template_prints`: `PAGE_1_TITLES`' loop asserts each mark found, and the exact dict grows to 20 keys (the eight shipped plus each `PAGE_1_TITLES` mark).
  - `test_every_form_type_but_the_list_of_creditors_has_an_edition`: `set(_string_record(form_text, "FORM_REVISIONS")) == set(get_all_form_types()) - {"list_of_creditors"}`.
  - `test_the_list_of_creditors_prints_no_edition`: on each page of `ilnb_list_of_creditors.pdf` (fitz-collapsed), no match of `\d\d/\d\d` and no `Rev`.
  - `test_signing_lines.py`, both **not** slow, iterating `get_all_form_types()` and reading each schema's template index raw (`json.loads(index_path(load_schema(t).template_filename).read_text())`, a top-level list of row dicts), never the PDF directory:
    - `test_every_form_whose_template_has_a_signature_box_is_held_blank`: `{t for t in get_all_form_types() if any(r["kind"] == "signature" for r in rows(t))} == set(SIGNING_LINES)` (10 forms after 103B joins).
    - `test_every_debtor_1_signing_box_the_index_names_is_listed`: `found[t]` is the set of `full_name`s of `t`'s rows the predicate keeps. Two asserts, in this order: `{t: sorted(b) for t, b in found.items() if b} == {t: sorted(b) for t, b in DEBTOR_1_SIGNING_BOXES.items()}` (forms absent there find none); then `unlisted = {t: sorted(b - set(SIGNING_LINES.get(t, []))) for t, b in found.items()}` and `assert {t: m for t, m in unlisted.items() if m} == {}`, so a form missing from `SIGNING_LINES` reads as its boxes, never a `KeyError`.
- [ ] **Step 2: Run them red.** `pt.sh apps/intake/tests/test_petition_frontend_copy.py apps/forms/tests/test_signing_lines.py --ds=config.settings.test -q -k "revision or edition or held_blank or names_is_listed"`: the dict and registry tests fail, missing the 12 keys; guard (1) fails with `'form_103b'` among pytest's "Extra items in the left set" (a template with a signature row that `SIGNING_LINES` lacks); guard (2) passes its first assert and fails its second with `Left contains 1 more item: {'form_103b': ['Date', 'undefined_38']}`; `test_the_list_of_creditors_prints_no_edition` passes (green on arrival).
- [ ] **Step 3: Mutation.** Point `test_the_list_of_creditors_prints_no_edition` at `form_b106dec.pdf`: it fails on "12/15". Revert.
- [ ] **Step 4: Implement `FORM_REVISIONS`'** 12 keys and comment. The petition-copy tests go green.
- [ ] **Step 5: The slow test's RED** (D§12 T4, R2-8). Add 103B's `SIGNING_LINES` entry, its `STILL_PRINTS` row and the sort key, **without** the `WAIVER` block. Run one node: `zsh $J/pt.sh "apps/forms/tests/test_signing_lines.py::test_signature_lines_and_signing_dates_stay_blank_for_wet_ink[form_103b-undefined_38]" --ds=config.settings.test -q`. Expected: it errors in `build_field_values("form_103b", …)` with `PreconditionMissing` "Answer whether you expect your family's income to go up or down by more than 10% in the next 6 months." (103B's first refusal: Priya is on installments, with no 103B answers). Every case errors alike, since `_printed` builds every form and `@cache` keeps no exception, so only the one node is run. The ledger records the exception and its sentence.
- [ ] **Step 6: Add the `WAIVER` block and the two packet assertions.** Run `pt.sh apps/forms/tests/test_signing_lines.py --ds=config.settings.test -q` by path (its slow cases run): all pass, guards included. Both name boxes print "Priya Sharma" on all four pages; a blank widget stops the task for the controller with its page (R-12: a print defect for the owner, never a reason to swap keys). Print the build order once outside the test (`sorted(SIGNING_LINES, key=…)`, not committed) into the ledger.
- [ ] **Step 7: Mutation.** Drop `"MM  DD_2"` from `SIGNING_LINES["form_101"]`: `test_every_debtor_1_signing_box_the_index_names_is_listed` fails its second assert with `{'form_101': ['MM  DD_2']}`. Revert.
- [ ] **Step 8: Named runs.** `pt.sh apps/intake/tests/test_petition_frontend_copy.py apps/forms/tests/test_signing_lines.py apps/forms/tests/test_form_107_words.py apps/forms/tests/test_form_108_frontend_copy.py --ds=config.settings.test -q`; `tsc` (`formText.ts` adds no reader). The ledger carries R-12's evidence: the slow file's result at the parent and here.
- [ ] **Step 9: Pre-commit checks.** `ruff check` and `ruff format --check` on the two Python files; `prettier --check` on `formText.ts`; the count table.
- [ ] **Step 10: Commit.**
  - `/opt/local/bin/git add frontend/src/constants/formText.ts backend/apps/intake/tests/test_petition_frontend_copy.py backend/apps/forms/tests/test_signing_lines.py`.
  - Then `/opt/local/bin/git commit -m "Forms 4i-iii Task 4 (T4): Twenty form editions are pinned to their templates, and Form 103B's signing lines print blank"`.
- [ ] **Step 11 (controller): The mid gate.** Write the expected counts in the ledger from Tasks 1-4's count tables ("In practice"), then `zsh $J/gate_task.sh <Task 4's full sha> 4i-iii-mid`. Postgres must show 75. Task 5 waits for green.

---

### Task 5: The sources record, and the forms', statutes' and court's own words (T5)

The record of Reference A, and 17 quotes in `formText.ts`, unscored and unmarked, each with its source in its comment and no date (D§5.2, D§5.4).

Rulings carried: I10, I19 (1), (5), (8), (9); R-14, R-16, R-17, R-18; R-DATES; PL-15.

**Files** (at 636dd23):
- Create `frontend/src/components/guide/guideSources.ts`, `frontend/src/components/guide/__tests__/guideSources.test.ts`, `frontend/src/test/guide-quotes.test.ts`.
- Modify `frontend/src/constants/formText.ts`: `FORM_101_PART_7_HEADING` beside `FORM_101_PAGE_8_HEADING` (`:1713`); `FORM_122A1_SUPP_INSTRUCTION` before `FORM_122A1SUPP_AMENDED` (`:805`); one comment line after `STATUTE_521_A_2_A`'s URL line (`:905`; the header `:896-903` and the URL line stay, PL-15); six statute constants after `STATUTE_365_P_2` (`:927`); nine `ILND_` quotes at the end, under one comment naming the guide and the sources record, with no date.
- Modify `frontend/src/components/wizard/steps/__tests__/PlansStep.test.tsx`: the describe whose title names uscode.house.gov and its fetch day (`:505`), which pins all four Your Plans statutes.
- Modify `backend/apps/intake/tests/test_petition_frontend_copy.py`: `OWNED_PREFIXES` (`:281-284`), `QUOTES` (`:286-336`), and two tests beside the Supp tests (`SUPP_PREFIXES`, `:427-441`).

**Interfaces:**
- Consumes: `GUIDE_SOURCES_READ_ON` (Task 1); `UST_COUNSELING_AGENCIES_URL`, `COURT_FEES_URL`, `COURT_INSTALLMENT_INFO_URL` (`copy.ts`).
- Produces:
  - `guideSources.ts`: `export type SourceId = 'S1' | 'S2' | 'S3' | 'S4' | 'S5' | 'S6' | 'S7' | 'S8' | 'S9' | 'S10' | 'S11' | 'S12' | 'S14' | 'S15' | 'S16' | 'S17' | 'S18' | 'S19' | 'S20' | 'S21' | 'S24' | 'S25' | 'S26' | 'S27' | 'S28' | 'S29' | 'S30';`; `export interface GuideSource { id: SourceId; title: string; url: string; read: string; also?: { title: string; url: string } }`; `export const GUIDE_SOURCES: readonly GuideSource[]`, Reference A's 27 rows in id order (with Task 1's recorded corrections), each `read: GUIDE_SOURCES_READ_ON`. Task 7 adds `GUIDE_CITES` to this file.
  - `formText.ts`: `FORM_101_PART_7_HEADING = 'Part 7: Sign Below'` (comment: Form 101 (12/26), `form_b101.pdf`, page 7); `FORM_122A1_SUPP_INSTRUCTION`, W§1.2's sentence verbatim (comment: Form 122A-1 (12/19), `b_122a-1.pdf`, page 1); `STATUTE_521_A_2_B_CITATION`, `STATUTE_521_A_2_B`, `STATUTE_521_A_6_CITATION`, `STATUTE_521_A_6`, `STATUTE_362_H_CITATION`, `STATUTE_362_H`, each W§1.3's row verbatim (`\n` between paragraphs, R-521-LEAD's form, curly ’ as given), each comment naming Cornell LII and [S10] or [S25] with no date; the nine `ILND_` constants of W§1.4 verbatim — `ILND_PACKET_COUNTER_PAYMENTS`, `ILND_PACKET_FEE_ROUTES`, `ILND_PACKET_MAIL_PAYMENT_LEAD`, `ILND_PACKET_MAIL_CHICAGO` and `ILND_PACKET_MAIL_ROCKFORD` (four-line `readonly string[]` arrays), `ILND_DROP_BOX_LOCATION_EASTERN` (`'7th Floor outside of the Intake Office'`, "(Room 710)" cut, I19 (5)), `ILND_DROP_BOX_LOCATION_WESTERN`, `ILND_GUIDE_DISCHARGE`, `ILND_DROP_BOX_DAYS` (`'Monday through Friday, excluding federal holidays.'`) — each comment naming its source and pinpoint (W§1.4's column), no date.
  - `STATUTE_521_A_2_A` keeps its words; the header above it (`:896-903`, for all four statutes) and its uscode.house.gov URL line (`:904-905`) stay byte for byte. Once Task 1 has shown the two equal, one comment line is added after `:905`, with no date (I10, PL-15):
    `// The signing and filing guide cites Cornell LII's copy [S10]: https://www.law.cornell.edu/uscode/text/11/521`
    The URL lines of § 722, § 524(c) and § 365(p)(2) (`:911`, `:917`, `:923`) stay.
  - `FORM_122A1_PREFIXES = re.compile(r"^export const (FORM_122A1_\w*)\b", re.M)`. The owner's name `FORM_122A1_SUPP_INSTRUCTION` (W§1.2) sits outside the shipped `FORM_122A1SUPP_*` family, so a comment above each of `FORM_122A1_PREFIXES` and `SUPP_PREFIXES` names the other ("the Supp's quotes also match …"); the ledger records the split for Plane (below).

- [ ] **Step 0: Check for drift.** `/usr/bin/grep -n "export const FORM_101_PAGE_8_HEADING\|export const FORM_122A1SUPP_AMENDED\|export const STATUTE_365_P_2 \|export const STATUTE_521_A_2_A " frontend/src/constants/formText.ts` prints `:1713`, `:805`, `:927`, `:909`; `/usr/bin/grep -c "^export const ILND_\|^export const STATUTE_" frontend/src/constants/formText.ts` prints `14`; `/usr/bin/grep -n "uscode.house.gov/us/usc/t11/s521" frontend/src/constants/formText.ts` prints `:904`; `/usr/bin/grep -n "uscode.house.gov, fetched" frontend/src/components/wizard/steps/__tests__/PlansStep.test.tsx` prints `:505`; the ledger's Task 1 table holds no stop.
- [ ] **Step 1: Write the failing tests.**
  - `guideSources.test.ts`:
    - `the_record_lists_the_27_sources_the_guide_cites_and_reserves_S13_S22_S23`: `GUIDE_SOURCES.map((s) => s.id)` equals Reference A's 27 ids in order.
    - `every_source_was_read_on_the_one_date`: every `read === GUIDE_SOURCES_READ_ON`, and `guideSources.ts?raw` holds no `/\d{4}-\d{2}-\d{2}/`.
    - `every_link_is_https_on_the_courts_cornell_or_justice_gov`: each `url` and `also.url` is `https:` on `www.ilnb.uscourts.gov`, `www.law.cornell.edu` or `www.justice.gov`.
    - `the_reused_links_are_their_sources`: S7's url `=== UST_COUNSELING_AGENCIES_URL`, S29's `=== COURT_FEES_URL`, S15's `=== COURT_INSTALLMENT_INFO_URL`.
    - `only_S14_has_a_second_page`.
  - `guide-quotes.test.ts` (imports `formText.ts?raw` and the constants):
    - `the_quotes_in_formText_are_a_closed_list`: the names matched by `/^export const (ILND_\w*|STATUTE_\w*)/gm` equal the 29 names (the 14 shipped `STATUTE_`, the six new, the nine `ILND_`), sorted.
    - one `toBe` per new statute constant and court quote (`toEqual` for the two arrays), each value copied from W§1.3 or §1.4 with the Read tool, its source in a comment and no date.
  - `test_petition_frontend_copy.py`:
    - `OWNED_PREFIXES` gains `|FORM_101_PART_7_\w*`; `QUOTES` gains `("FORM_101_PART_7_HEADING", "form_b101.pdf", 7)`. If the whole-quote check (`test_the_eviction_and_hazard_words_are_the_forms_own`) refuses the heading, it joins `HEADINGS`, as `FORM_101A_CERTIFICATION_HEADING` does, and the ledger says which.
    - `test_form_122a1s_supp_instruction_is_its_page_1_words`: `_squeezed(constant) in _squeezed(pypdf page 1 text of b_122a-1.pdf)`.
    - `test_the_form_122a1_quotes_are_listed`: `set(FORM_122A1_PREFIXES.findall(form_text)) == {"FORM_122A1_SUPP_INSTRUCTION"}`.
- [ ] **Step 2: Run them red.** `fe.sh npx vitest run --maxWorkers=2 src/components/guide/__tests__/guideSources.test.ts src/test/guide-quotes.test.ts` fails on the missing module and constants; `pt.sh apps/intake/tests/test_petition_frontend_copy.py --ds=config.settings.test -q` fails on the two missing constants. `test_the_form_122a1_quotes_are_listed` fails too (an empty set); nothing else.
- [ ] **Step 3: Implement** as in Interfaces, every string pasted from W with the Read tool; a constant and its pin come from one Read of the cell. Re-title `PlansStep.test.tsx`'s describe to `"the statutes' own words"`, naming no source and no date: all four pins' text stays uscode.house.gov's (PL-15). Its tests stay.
- [ ] **Step 4: Run them green**, with `PlansStep.test.tsx` and every `src/test` file that imports `formText.ts` (re-list them with `/usr/bin/grep -ln formText frontend/src/test`): `fe.sh npx vitest run --maxWorkers=2 src/components/guide/__tests__/guideSources.test.ts src/test/guide-quotes.test.ts src/components/wizard/steps/__tests__/PlansStep.test.tsx src/test/affairs-form-words.test.ts src/test/upl-affairs-copy.test.ts src/test/upl-fee-copy.test.ts src/test/upl-means-test-copy.test.ts src/test/upl-petition-copy.test.ts src/test/upl-plans-copy.test.ts src/test/upl-review-copy.test.ts src/test/upl-schedule-i-copy.test.ts`; the backend file; `tsc`.
- [ ] **Step 5: Mutation.** Add `export const FORM_122A1_X = 'x';` to `formText.ts`: `test_the_form_122a1_quotes_are_listed` fails. Revert.
- [ ] **Step 6: Pre-commit checks.** `eslint` and `prettier --check` on the five TypeScript files; `ruff` on the Python file; the count table.
- [ ] **Step 7: Commit.**
  - `/opt/local/bin/git add frontend/src/components/guide/guideSources.ts frontend/src/components/guide/__tests__/guideSources.test.ts frontend/src/test/guide-quotes.test.ts frontend/src/constants/formText.ts frontend/src/components/wizard/steps/__tests__/PlansStep.test.tsx backend/apps/intake/tests/test_petition_frontend_copy.py`.
  - Then `/opt/local/bin/git commit -m "Forms 4i-iii Task 5 (T5): The guide's sources, and the forms', statutes' and court's own words it quotes"`.

---

### Task 6: The guide's words (T6)

101 new exports in `copy.ts`, verbatim from W§2, each mark directly above its export, and the test file that holds them to the owner's words and to R-IMP (D§5.3).

Rulings carried: I19; R-IMP; R-19 to R-22, R-26, R-34.

**Files** (at 636dd23):
- Modify `frontend/src/constants/copy.ts`: three `GUIDE_FORM_101A_*` right after `GUIDE_FORM_101A_BOXES_BLANK` (`:2699`); the comment above `COURT_FORM_101B_URL` (`:2703`); 98 constants at the end, under one comment "The signing and filing guide (4i-iii, spec §16)".
- Create `frontend/src/test/upl-guide-copy.test.ts`.
- Modify `frontend/src/test/reading-level.test.ts` (`US_FILLED`, `:76`; a new block) and `frontend/src/test/upl-petition-copy.test.ts` (`PETITION_NAMES`, after `:101`; the C-46 list, after `:193`).

**Interfaces:**
- Consumes: Reference D (the checker, the ADVICE list, `REUSED_IN_GUIDE`).
- Produces:
  - `copy.ts`:
    - **3 marked `// DRAFT: counsel C-46`:** `GUIDE_FORM_101A_LINE_11`, `GUIDE_FORM_101A_DEPOSIT`, `GUIDE_FORM_101A_FORM_101B_LINK` (W§2.4.3).
    - **98 marked `// DRAFT: counsel C-36`:** W§2.1-§2.8's 93 table names (§2.1 eight, §2.2 sixteen, §2.3 eleven, §2.4.1 five, §2.4.2 four, §2.4.4 four, §2.4.5 eight, §2.4.6 three, §2.4.7 eight, §2.5.1 three, §2.5.2 four, §2.5.3 six, §2.5.4 two, §2.5.5 three, §2.7 three, §2.8 five), the four headings `GUIDE_HEADING_SIGNING = 'Signing'`, `GUIDE_HEADING_COUNSELING = 'Credit counseling'`, `GUIDE_HEADING_FILING = 'Filing'`, `GUIDE_HEADING_AFTER = 'After filing'`, and `GUIDE_LABELS`.
    - Records are `Record<string, string>`, arrays `string[]`. Keys: `GUIDE_FORM_NAMES`, the 21 form types in `FORM_REGISTRY` order; `GUIDE_SIGN_PLACES`, W§2.2's ten in registry order, with `form_101: 'Form 101'` (PL-12: W's "(two sub-rows below)" is a layout note, not words; `EXACT_WORDS` pins `'Form 101'`); `GUIDE_LABELS`: `at_filing`, `rest`, `ways`, `office`, `fee`, `meeting`, `trustee`, `course`, `amend` (W§2.4's values); `GUIDE_DIVISION_NAMES` and `GUIDE_DROP_BOX_HOURS`: `eastern`, `western`. `GUIDE_FORM_NAMES` and `GUIDE_SIGN_PLACES` keep each value single-quoted on its own line (`_string_record` reads them in Task 7).
    - Descriptive comments sit above a mark, never between a mark and its `export`. No URL, phone number, dollar figure or date literal in any of them.
    - `COURT_FORM_101B_URL`'s comment becomes "The court's Form 101B page; the signing and filing guide links it, and each re-read of the guide's sources checks it (guideSourcesReadOn.ts)" (R-34).
  - `upl-guide-copy.test.ts` (imports `* as copy`, `copy.ts?raw`, `formText.ts?raw`):
    - `GUIDE_NAMES`, the 102 names, written out; `REUSED_IN_GUIDE`, Reference D's 19; `EXACT_WORDS: [string, string | readonly string[] | Record<string, string>][]`, one row per `GUIDE_` name, each value copied from W§2 with the Read tool.
    - `imperativeClauses(text: string): string[]`, Reference D's rule, returning the failing clauses.

- [ ] **Step 0: Check for drift.** `/usr/bin/grep -n "export const GUIDE_FORM_101A_BOXES_BLANK\|export const COURT_FORM_101B_URL\|Form 101B page, read" frontend/src/constants/copy.ts` prints `:2699`, `:2705`, `:2703`; `/usr/bin/grep -n "US_FILLED" frontend/src/test/reading-level.test.ts` finds `:76`; `/usr/bin/grep -n "GUIDE_FORM_101A_BOXES_BLANK" frontend/src/test/upl-petition-copy.test.ts` finds `:101` and the C-46 list. Record eslint and prettier baselines.
- [ ] **Step 1: Write the failing tests** in `upl-guide-copy.test.ts`:
  - (a) `the_guide_names_are_a_closed_list`: `Object.keys(copy).filter((k) => k.startsWith('GUIDE_')).sort()` equals `[...GUIDE_NAMES].sort()` (102).
  - (b) `it.each(EXACT_WORDS)('%s keeps its words')`: `toBe`, or `toEqual` for records and arrays; and `every_guide_name_is_pinned`: the `EXACT_WORDS` names equal `GUIDE_NAMES`.
  - (c) `it.each(GUIDE_NAMES)('%s matches no advice pattern')`, over every string of the value.
  - (d) `the_imperative_check_reads_these_cases`: Reference D's cases, `imperativeClauses(s).length > 0` for each fail case and `=== 0` for each pass case (`GUIDE_SOURCE_READ` by its key). Then `no_guide_or_reused_sentence_gives_an_instruction`: over the 102 and `REUSED_IN_GUIDE`, it first asserts each name's value is defined (`expect(value, name).toBeDefined()`), then, for each string, array item and record value, skipping whole URLs, `CLERK_PHONE_*` and `GUIDE_SOURCE_READ`, `imperativeClauses` returns `[]`.
  - (e) `no_guide_string_holds_a_date`: none of the 102 matches `/\b(January|February|March|April|May|June|July|August|September|October|November|December) \d{1,2}\b|\d{4}-\d{2}-\d{2}|\b\d{1,2}\/\d{1,2}\/\d{2,4}\b/`.
  - (f) `each_guide_name_carries_its_counsel_mark`: the four `GUIDE_FORM_101A_*` against `// DRAFT: counsel C-46\nexport const NAME\b`, the other 98 against C-36; `copy.ts?raw` holds exactly 98 `// DRAFT: counsel C-36` lines and `formText.ts?raw` none (both 0 at 636dd23).
  - Write (d)'s cases first against a stub `imperativeClauses = () => []`.
  - `reading-level.test.ts`: `US_FILLED` gains `'GUIDE_COURSE_LIST'`; the six-URL list is unchanged; a new test `scores_the_guides_filled_sentences_at_grade_9_or_below` scores `fill(GUIDE_FEE, { fee: '$338.00' })`, `fill(GUIDE_AMEND_FEE, { fee: '$38.00' })`, `fill(GUIDE_WHEN_IN_PACKET, { form: 'Form 122A-1Supp (12/15)' })` and `fill(GUIDE_OR_FORM, { form: 'Form 103A, when it is in your packet' })` at ≤ 9.
  - `upl-petition-copy.test.ts`: `PETITION_NAMES` and the C-46 list gain `GUIDE_FORM_101A_LINE_11`, `GUIDE_FORM_101A_DEPOSIT`, `GUIDE_FORM_101A_FORM_101B_LINK`.
- [ ] **Step 2: Run them red.** `fe.sh npx vitest run --maxWorkers=2 src/test/upl-guide-copy.test.ts src/test/reading-level.test.ts src/test/upl-petition-copy.test.ts`: (a) fails lacking 101 names (an assertion, since the file reads `import * as copy`); (b), (c) and (f) fail on missing values; (d)'s fail cases fail against the stub, and its sweep fails on the first `GUIDE_` name whose value is undefined; the reading-level and petition tests fail on the missing names.
- [ ] **Step 3: Write `imperativeClauses`** (Reference D). (d)'s cases pass; the sweep still fails on the undefined values.
- [ ] **Step 4: Implement** `copy.ts` as in Interfaces, every value pasted from W§2's cell with the Read tool; each constant and its `EXACT_WORDS` row come from one Read of the cell, the one string pasted twice, never typed twice.
- [ ] **Step 5: Run them green**, with every file that scans `copy.ts` exports (R-37): `fe.sh npx vitest run --maxWorkers=2 src/test/upl-guide-copy.test.ts src/test/reading-level.test.ts src/test/upl-petition-copy.test.ts src/test/upl-means-test-copy.test.ts src/test/upl-review-copy.test.ts` and every other `src/test/upl-*.test.ts`, then `src/components/wizard/steps/__tests__/LastFewYears2Step.test.tsx` alone (DIG-595: a timeout there is re-run alone once; a second red is real). `tsc`. Record each Task 1 Step 1 grade again beside the new `reading-level.test.ts` cases; a grade over 9 stops the task for the owner.
- [ ] **Step 6: Mutation**, on the real copy now that the sweep is green. Add `'FORM_101B_LINK'` to `REUSED_IN_GUIDE`: `no_guide_or_reused_sentence_gives_an_instruction` fails on "Get Form 101B from the U.S.". Revert.
- [ ] **Step 7: Pre-commit checks.** `eslint` and `prettier --check` on the four files against Step 0's baselines; the count table (`reading-level.test.ts` grows by one case per new string, record value or array item of five words or more, counted with `vitest list`).
- [ ] **Step 8: Commit.**
  - `/opt/local/bin/git add frontend/src/constants/copy.ts frontend/src/test/upl-guide-copy.test.ts frontend/src/test/reading-level.test.ts frontend/src/test/upl-petition-copy.test.ts`.
  - Then `/opt/local/bin/git commit -m "Forms 4i-iii Task 6 (T6): The guide's words, as the owner approved them (counsel C-36, C-46)"`.

---

### Task 7: The guide's tags, its conditional forms and the layout facts it states (T7a)

The data the component reads, and a backend test that the places DigniFi's sentences name are where the templates put them (D§5.5, D R-24, D R-27).

Rulings carried: R-OP-a; R-15, R-24, R-27; PL-3.

**Files** (at 636dd23):
- Create `frontend/src/components/guide/guideForms.ts`, `backend/apps/forms/tests/test_guide_layout_facts.py`.
- Modify `frontend/src/components/guide/guideSources.ts` (`GUIDE_CITES`) and `frontend/src/components/guide/__tests__/guideSources.test.ts`.

**Interfaces:**
- Consumes: `GUIDE_FORM_NAMES`, `GUIDE_SIGN_PLACES` (Task 6); `SIGNING_LINES` (Task 4); `SourceId`, `GUIDE_SOURCES` (Task 5); `FORM_101_PART_7_HEADING` (Task 5).
- Produces:
  - `guideForms.ts`, exactly this shape (the array reader below reads it): `export const GUIDE_CONDITIONAL_FORMS: readonly FormType[] = [`, then one line each, `  'form_101a',`, `  'form_103a',`, `  'form_103b',`, `  'form_108',`, `  'form_122a1_supp',`, `  'form_122a2',`, then `];` (no `as const`), `FormType` imported from `../../types/api`.
  - `export const GUIDE_CITES: Readonly<Record<string, readonly SourceId[]>>` in `guideSources.ts`: Reference B's 60 keys and tags, in its order.

- [ ] **Step 0: Check for drift.** Task 6's `GUIDE_FORM_NAMES` and `GUIDE_SIGN_PLACES` exist one value a line; `/usr/bin/grep -n "^def _string_record\|^def _record_body\|^def _page_words\|^FRONTEND\|^PDFS" backend/apps/intake/tests/test_petition_frontend_copy.py` finds all five.
- [ ] **Step 1: Write the failing tests.**
  - `guideSources.test.ts`: `every_source_the_guide_cites_is_listed_and_every_listed_source_is_cited` (the set of every id in `GUIDE_CITES` equals the set of `GUIDE_SOURCES` ids, 27); `the_tags_are_the_approved_words_sources` (`GUIDE_CITES` `toEqual` Reference B, written out, 60 keys, `GUIDE_FORM_108_DIFFER` and `GUIDE_FEE_NONE` absent, PL-3, PL-11).
  - `test_guide_layout_facts.py`, with exactly these imports (R-27): `from apps.intake.tests.test_petition_frontend_copy import FRONTEND, PDFS, _page_words, _record_body, _string_record`; `from apps.forms.tests.test_signing_lines import SIGNING_LINES`; `from apps.forms.registry import FORM_REGISTRY, _always, get_all_form_types`; `from apps.forms.field_index import load_index`; `from apps.forms.schema import load_schema`; `import fitz`. Plain names, never `*`. It declares its own autouse skip like that file's `_frontend_is_here`. Its array reader: path `FRONTEND / "components" / "guide" / "guideForms.ts"`; body `re.search(r"^export const GUIDE_CONDITIONAL_FORMS\b[^\n]*= \[\n(.*?)^\];", text, re.M | re.S)`, asserted found; items `re.findall(r"^  '(\w+)',$", body, re.M)`, asserted six and as many as the body's non-blank lines. The tests:
    - `test_the_guide_names_form_types_in_filing_order`: `list(_string_record(copy, "GUIDE_FORM_NAMES")) == get_all_form_types()`.
    - `test_the_six_forms_the_guide_names_by_rule_are_the_registrys_conditional_forms`: the items equal `[t for t in get_all_form_types() if FORM_REGISTRY[t].applies is not _always]`, in order.
    - `test_every_form_held_blank_for_wet_ink_is_a_place_to_sign_in_the_guide`: `set(_string_record(copy, "GUIDE_SIGN_PLACES")) == set(SIGNING_LINES)` (10).
    - `test_each_named_part_is_the_one_its_form_is_signed_under(form, box)`, parametrized over `("form_103a", "Debtor Sig.1")`, `("form_103b", "undefined_38")`, `("form_107", "Signature of Debtor 1")`, `("form_108", "Signature of Debtor 1")`, `("form_121", "Debtor1.signature")`, `("form_122a1", "Debtor1.sig")`, `("form_122a2", "Debtor1.sig")`: the box is in `SIGNING_LINES[form]`; N is `re.search(r"Part (\d+)", GUIDE_SIGN_PLACES[form])` (asserted found); the box's one widget (`load_index(load_schema(form).template_filename)[box]`, a tuple asserted to hold one `IndexWidget`) gives `.page` (1-based; fitz's index is `.page - 1`) and `.rect` (x0, y0, x1, y1 from the page's top left, as fitz measures); on that page, the hits of `page.search_for(f"Part {k}:")` for k in 1-15 with `hit.y1 <= rect[1]`, sorted by top edge, end with k == N (measured: 103A 2, 103B 5, 107 12, 108 3, 121 3, 122A-1 3, 122A-2 5).
    - `test_form_101_is_signed_under_part_7_on_page_7_and_on_page_8`: page 7 holds `MM`, `DD` and ` YYYY` and the text `FORM_101_PART_7_HEADING`; page 8 holds `MM  DD_2`, ` YYYY_4` and `undefined_23` and the text `FORM_101_PAGE_8_HEADING` (each heading read from `formText.ts` with `_string_record`'s pattern or a one-line regex, the page text through `_page_words`).
    - `test_page_8_prints_the_phone_and_email_and_leaves_the_cell_phone_blank`: `form_101.json` binds `Contact phone_2` and `Email address_2`, whose widgets are on page 8, and binds neither `Cell phone` nor `Cell phone_2`.
    - `test_line_15s_third_and_fourth_choices_are_the_laws_exceptions`: line 15's four boxes on page 5, ordered by their index rect's top edge, are bound to the rules that tick `certificate`, `no_certificate`, `exigent` and `not_required`, in that order (the rule names read from `form_101.json`; the ledger records them).
- [ ] **Step 2: Run them red.** `fe.sh npx vitest run --maxWorkers=2 src/components/guide/__tests__/guideSources.test.ts`: the two new tests fail (no `GUIDE_CITES`). `pt.sh apps/forms/tests/test_guide_layout_facts.py --ds=config.settings.test -q`: the R-24 test fails in its array reader (no `guideForms.ts`); the other six pass, green on arrival, and Steps 4 and 7-11 give each its own mutation. No test skips.
- [ ] **Step 3: Implement** `guideForms.ts` and `GUIDE_CITES`. Both runs green.
- [ ] **Step 4: Mutation.** Change `form_103b`'s value in `GUIDE_SIGN_PLACES` to `'Form 103B, Part 4'`: `test_each_named_part_is_the_one_its_form_is_signed_under[form_103b-undefined_38]` fails (the nearest heading above `undefined_38` is Part 5). Revert.
- [ ] **Step 5: Mutation.** Move `'form_108'` out of `GUIDE_CONDITIONAL_FORMS`: the R-24 test fails (five items against six). Revert.
- [ ] **Step 6: Mutation.** Join two item lines of `guideForms.ts` into one: the reader's line-count assertion fails. Revert.
- [ ] **Step 7: Mutation.** Swap the `form_101a` and `form_103a` lines of `GUIDE_FORM_NAMES` in `copy.ts`: `test_the_guide_names_form_types_in_filing_order` fails. Revert.
- [ ] **Step 8: Mutation.** Delete the `form_106dec` line of `GUIDE_SIGN_PLACES`: `test_every_form_held_blank_for_wet_ink_is_a_place_to_sign_in_the_guide` fails with `'form_106dec'` among pytest's "Extra items in the right set". Revert.
- [ ] **Step 9: Mutation.** Set `FORM_101_PART_7_HEADING`'s value to `'Part 6: Sign Below'`: `test_form_101_is_signed_under_part_7_on_page_7_and_on_page_8` fails on page 7's text. Revert.
- [ ] **Step 10: Mutation** (a `frozen` file, PL-8). In `data/forms/schemas/form_101.json`, point the binding of `Contact phone_2` at `Cell phone_2`: `test_page_8_prints_the_phone_and_email_and_leaves_the_cell_phone_blank` fails. Revert with `/opt/local/bin/git checkout -- data/forms/schemas/form_101.json`; then `/opt/local/bin/git diff --exit-code -- data/forms/schemas` exits 0.
- [ ] **Step 11: Mutation** (frozen, as Step 10). In `form_101.json`, swap the rule names of the `exigent` and `not_required` boxes of line 15: `test_line_15s_third_and_fourth_choices_are_the_laws_exceptions` fails on the order. Revert and check as in Step 10.
- [ ] **Step 12: Pre-commit checks.** `tsc`; `eslint` and `prettier --check` on the three TypeScript files; `ruff` on the Python file; the count table.
- [ ] **Step 13: Commit.**
  - `/opt/local/bin/git add frontend/src/components/guide/guideForms.ts frontend/src/components/guide/guideSources.ts frontend/src/components/guide/__tests__/guideSources.test.ts backend/apps/forms/tests/test_guide_layout_facts.py`.
  - Then `/opt/local/bin/git commit -m "Forms 4i-iii Task 7 (T7a): The guide's source tags, its conditional forms, and the layout facts it states"`.

---

### Task 8: The guide's opening, Signing, Credit counseling and Sources (T7b)

The component's shell: Reference E's props, helpers and tags, and Reference F's items 1-4 and 8. Tasks 9 and 10 add the rest in the same file.

Rulings carried: I9, I14 (8), (12), I19 (1), (4), I20; R-OP-a, R-OP-b, R-OP-d; R-7, R-15, R-20 (h), R-23, R-25; PL-2, PL-3, PL-4, PL-16.

**Files** (at 636dd23):
- Create `frontend/src/components/guide/FilingGuide.tsx`, `frontend/src/components/guide/__tests__/FilingGuide.test.tsx`.
- Modify `frontend/src/test/upl-guide-copy.test.ts` (R-20 (h)).
- Modify only if spacing needs it: `frontend/src/styles/global.css`, rules under `.filing-guide` alone (Reference E). It stays in Step 6's `git add` either way (a no-op when unchanged), and a change adds `src/test/progress-row.test.ts`, which reads the file, to Step 4's run.

**Interfaces:**
- Consumes: Tasks 3, 5, 6 and 7's names; Reference E's imports.
- Produces:
  - `export function FilingGuide(props: FilingGuideProps)`, with no return annotation, as the repo's components are (`@types/react` 19 has no global `JSX`), and `export type FilingGuideProps` (Reference E, the dashboard's `packet` taking `null` and `byRule` with it, I20).
  - In the test file: `BASE_PACKET: FormType[]`, a local copy of `handlers.ts`'s `mockPacket` (15 forms, none of the six conditional ones); `sentenceText(el: Element): string`, the element's text with its `a[aria-label^="[S"]` children removed, whitespace collapsed and trimmed; `RENDERS` and `SWEEP` as Reference E's "Test states" bullet defines them (its four states, its row rule and its lookup), which Tasks 9 and 10 extend. Renders use `mockGuide` unless a test says otherwise.

- [ ] **Step 0: Check for drift.** `/usr/bin/grep -n "^const mockPacket" frontend/src/test/mocks/handlers.ts` prints `:108`; `/usr/bin/grep -n "REVIEW_COUNSELING_LIST_LINK" frontend/src/components/wizard/steps/petition/ReviewQuestions.tsx` shows how the link renders (copied, never imported from there).
- [ ] **Step 1: Write the failing tests** in `FilingGuide.test.tsx`:
  - `the_dashboard_opens_with_the_count_back_and_its_packets_editions`: dashboard, `BASE_PACKET`; `GUIDE_INTRO` and `GUIDE_COUNT_BACK` show; the revision list's items, in order: `['Form 101 (12/26)', 'Form 106Dec (12/15)', 'Form 106Sum (12/15)', 'Form 107 (04/25)', 'Form 121 (12/15)', GUIDE_REVISION_LIST_OF_CREDITORS, 'Form 122A-1 (12/19)', 'Schedule A/B (Form 106A/B) (12/15)', 'Schedule C (Form 106C) (12/26)', 'Schedule D (Form 106D) (12/15)', 'Schedule E/F (Form 106E/F) (12/15)', 'Schedule G (Form 106G) (12/15)', 'Schedule H (Form 106H) (12/15)', 'Schedule I (Form 106I) (12/15)', 'Schedule J (Form 106J) (12/15)']` (the order is `mockPacket`'s and each name `GUIDE_FORM_NAMES`' value; if either has moved, copy both from their sources).
  - `review_lists_all_21_editions_and_names_the_six_conditional_ones_by_rule`: 21 items, among them `'Form 101A (12/15), when it is in your packet'`, `'Form 103A (12/15), when it is in your packet'`, `'Form 122A-1Supp (12/15), when it is in your packet'` and `'Form 122A-2 (04/25), when it is in your packet'`.
  - `review_lists_all_ten_places_to_sign_by_rule`, in order: `'Form 101'` (with two sub-rows), `'Form 101A, when it is in your packet'`, `'Form 103A, Part 2, when it is in your packet'`, `'Form 103B, Part 5, when it is in your packet'`, `'Form 106Dec'`, `'Form 107, Part 12'`, `'Form 108, Part 3, when it is in your packet'`, `'Form 121, Part 3'`, `'Form 122A-1, Part 3'`, `'Form 122A-2, Part 5, when it is in your packet'` followed by `GUIDE_FROM_THE_FORM`.
  - `form_101s_two_places_are_named_by_the_forms_own_headings_in_quotation_marks`: the sub-rows `'Page 7, headed: "Part 7: Sign Below"'` and `'Page 8, headed: "For you if you are filing this bankruptcy without an attorney"'`, in that order; `GUIDE_SIGNING_PAGE_8` is inside page 8's sub-row's list item and not page 7's (PL-2, R-OP-b).
  - `each_cited_sentence_renders_exactly_its_tags` (R-15): `it.each(SWEEP)`; each row renders `RENDERS[render]` and, by Reference E's lookup, finds exactly `count ?? 1` elements, each holding `[Sn]` links equal, in order, to `GUIDE_CITES[name] ?? []`, each `href` its source's url, `target="_blank"`, `rel="noopener noreferrer"` and an accessible name starting with the visible `[Sn]`. This task's rows: every `GUIDE_CITES` key of Signing and Credit counseling, and their untagged sentences in Reference E's row scope (the two Supp sentences, render 3 and 1, and `REVIEW_COUNSELING_LIST_LINK` among them, each holding no tag), the first row `GUIDE_SIGNING_HAND` (links named `[S1] Instructions Packet for Filing Bankruptcy (Effective February 2026)` and `[S2] Electronic Drop Box (eDB)`). The rows for `GUIDE_SIGNING_DATE`, `GUIDE_SIGNING_LINE_15` and `GUIDE_SIGNING_NONE` also assert their elements hold no `GUIDE_FROM_THE_FORM` (PL-3).
  - `the_sources_footer_lists_27_sources_each_read_on_the_one_date`: both views; 27 items; each holds `` `read ${formatIsoDate(GUIDE_SOURCES_READ_ON)}` ``; S14's holds two links.
  - `the_footer_date_is_built_from_the_iso_parts`: `fill(GUIDE_SOURCE_READ, { read_date: formatIsoDate('2001-02-03') }) === 'read February 3, 2001'` (a formatting fixture no re-read could be dated, R-25, PL-13).
  - `the_certificate_pointer_follows_the_division`, `it.each` over view (`review` with the `division` prop, `dashboard` with `facts.division`) × division: Eastern `` `${GUIDE_CERTIFICATE_CLERK} (312) 408-5000.` ``, Western `` `${GUIDE_CERTIFICATE_CLERK} (815) 987-4350.` ``, none `GUIDE_CERTIFICATE_CLERK_NO_DIVISION`.
  - `the_not_yet_pointer_shows_on_review_only_while_line_15_is_not_yet`: `GUIDE_COUNSELING_NOT_YET` with `counselingNotYet` true; absent with false and on every dashboard.
  - `the_signing_supp_sentence_follows_the_view`: `GUIDE_SIGNING_SUPP` on a dashboard holding `form_122a1_supp`, `GUIDE_SIGNING_SUPP_REVIEW` on Review, each followed by `GUIDE_FROM_THE_FORM`; neither on a `BASE_PACKET` dashboard.
  - `the_blank_answers_pointer_shows_in_the_signing_section`: `GUIDE_SIGNING_BLANKS` inside the Signing section on both views (R19, S:844).
  - `a_dashboard_with_no_packet_renders_reviews_words` (I20, PL-16): `{view: 'dashboard', facts: mockGuide, packet: null}` renders a `region` named `GUIDE_TITLE` whose text, whitespace collapsed, equals that of the `group` named `GUIDE_TITLE` that `{view: 'review', facts: mockGuide, division: 'Eastern', counselingNotYet: false}` renders (`mockGuide.division` is `'Eastern'`, so both views take one division). The test compares the whole render, so it covers the sections Tasks 9 and 10 add as they land; Task 10's Step 10 mutation proves it.
  - `upl-guide-copy.test.ts`, (h): `form_101s_headings_render_inside_straight_quotation_marks`: on Review, the two sub-rows' text contains `"Part 7: Sign Below"` and `"For you if you are filing this bankruptcy without an attorney"`, each inside U+0022 marks.
- [ ] **Step 2: Run them red.** `fe.sh npx vitest run --maxWorkers=2 src/components/guide/__tests__/FilingGuide.test.tsx src/test/upl-guide-copy.test.ts`: the component tests fail on the missing module; (h) fails before the sub-rows render. Nothing else.
- [ ] **Step 3: Implement** `FilingGuide.tsx`: Reference E, and Reference F items 1, 2, 3, 4 and 8.
- [ ] **Step 4: Run them green**, with `guideSources.test.ts` (and `progress-row.test.ts` if `global.css` changed); `tsc`; `eslint` and `prettier --check` on the three files (`prettier --check` on `global.css` too if changed).
- [ ] **Step 5: Pre-commit checks.** The count table.
- [ ] **Step 6: Commit.**
  - `/opt/local/bin/git add frontend/src/components/guide/FilingGuide.tsx frontend/src/components/guide/__tests__/FilingGuide.test.tsx frontend/src/test/upl-guide-copy.test.ts frontend/src/styles/global.css`.
  - Then `/opt/local/bin/git commit -m "Forms 4i-iii Task 8 (T7b): The guide's opening, signing, credit counseling and sources"`.

---

### Task 9: The guide's Filing section (T7c)

Reference F item 5, in place in `FilingGuide.tsx`.

Rulings carried: I9, I19 (7), (9), (10); R-7, R-15, R-23, R-36.

**Files** (at 636dd23): modify `frontend/src/components/guide/FilingGuide.tsx` and `frontend/src/components/guide/__tests__/FilingGuide.test.tsx`.

**Interfaces:** Consumes Task 8's component, `BASE_PACKET`, `sentenceText` and `SWEEP`. Produces the Filing section; `SWEEP` gains Filing's rows.

- [ ] **Step 0: Check for drift.** Task 8's commit is HEAD; `FilingGuide.tsx` renders items 1-4 and 8.
- [ ] **Step 1: Write the failing tests:**
  - `the_at_filing_list_names_the_fee_forms_by_rule_or_packet`: the `GUIDE_AT_FILING_ITEMS` list in order; under "The filing fee", Review shows `'Or Form 103A, when it is in your packet'` and `'Or Form 103B, when it is in your packet'`; a dashboard of `BASE_PACKET` plus `form_103b` shows `'Or Form 103B'` alone; plus `form_103a`, `'Or Form 103A'` alone; `BASE_PACKET` alone (pay in full), neither.
  - `a_base_packet_never_shows_the_supp_bullet`: `GUIDE_SUPP_TIMING` and `FORM_122A1_SUPP_INSTRUCTION` absent on a `BASE_PACKET` dashboard, present with `form_122a1_supp` added.
  - `the_dashboard_keeps_form_122a2_out_of_the_fourteen_day_list`: `BASE_PACKET` plus `form_122a2`; the signing list holds `'Form 122A-2, Part 5'` followed by `GUIDE_FROM_THE_FORM`; the rest-of-the-packet list's items equal `GUIDE_REST_ITEMS` exactly.
  - `a_supp_packet_shows_the_supp_has_no_place_to_sign_and_quotes_form_122a1`: `BASE_PACKET` plus `form_122a1_supp`; `GUIDE_SIGNING_SUPP` and `FORM_122A1_SUPP_INSTRUCTION` show; no text matches `/Form 122A-2/`.
  - `the_pay_advices_sentence_shows_under_the_rest_of_the_packet`: `GUIDE_PAY_ADVICES` follows `GUIDE_REST_LATER`, both views (DIG-288).
  - `the_form_101a_bullet_keeps_its_order_and_links_form_101b_by_a_noun`: Reference F's seven steps in order; one link named `GUIDE_FORM_101A_FORM_101B_LINK` with `href` `COURT_FORM_101B_URL`; no text matching `/^Get Form 101B/`; the label `'Form 101A, when it is in your packet'` on Review and `'Form 101A'` on a dashboard holding it.
  - `form_108s_filing_bullet_shows_its_deadline_and_statute`: `FORM_108_DEADLINE` after `PLANS_DEADLINE_LABEL`; `STATUTE_521_A_2_A`'s lines inline, one `<p>` each, with `STATUTE_521_A_2_A_CITATION` under them; then `GUIDE_FORM_108_COPIES`, `_PACKET` and `_DIFFER`; the label `'Form 108, when it is in your packet'` on Review.
  - `the_office_drop_box_mail_block_and_edb_pointer_follow_the_division`, view × division, with 101A shown: Eastern shows `VENUE_DIVISION_EASTERN`, `GUIDE_DIVISION_NAMES.eastern`, then `GUIDE_ADDRESS_EASTERN`'s lines in order, each the full text of an element of its own (`'219 South Dearborn Street'` among them), then the element `` `${GUIDE_PHONE_LABEL} (312) 408-5000` ``; `ILND_DROP_BOX_LOCATION_EASTERN` with `GUIDE_DROP_BOX_HOURS.eastern`, `ILND_PACKET_MAIL_CHICAGO`'s lines, `` `${GUIDE_EDB_CLERK} (312) 408-5000.` `` and `` `${FORM_101A_DEPOSIT_WITH_CLERK} (312) 408-5000.` ``; Western the same with `GUIDE_DIVISION_NAMES.western`, `GUIDE_ADDRESS_WESTERN`'s lines (`'327 South Church Street'`, `'Rockford, IL 61101'`), `` `${GUIDE_PHONE_LABEL} (815) 987-4350` ``, `GUIDE_DROP_BOX_HOURS.western` and Rockford's lines; none shows `GUIDE_WHERE_BOTH`, both blocks each headed by its `GUIDE_DIVISION_NAMES` value with its address lines and phone element, both drop boxes and mail blocks, `GUIDE_EDB_CLERK_NO_DIVISION` and `FORM_101A_DEPOSIT`, and no `VENUE_DIVISION_*`.
  - `the_fee_fills_from_the_facts`: `"The Chapter 7 filing fee on the court's fee schedule is $338.00."`.
  - `the_installment_and_waiver_blocks_follow_the_packet`: `FORM_103A_SAYS`, `FORM_103A_LINE_2_DEADLINE` and the four `FEE_TERMS_*` only where 103A shows; `GUIDE_FEE_WAIVER` and `GUIDE_FEE_WAIVER_TABLE` only where 103B shows; both on Review, labelled by rule.
  - `SWEEP` gains Filing's `GUIDE_CITES` keys and untagged sentences (the six reused Filing sentences, `VENUE_DIVISION_WESTERN` and `FORM_101A_DEPOSIT` in their renders 3 and 2, and `FORM_101A_SAYS`, `count` 2, among them); its `GUIDE_PACKET_SAYS` row (a cited lead) also checks `sentenceText` ends in "say:".
  - Each test asserts its present cases before its absent ones, so the RED shows the presence assertion failing.
- [ ] **Step 2: Run them red.** `fe.sh npx vitest run --maxWorkers=2 src/components/guide/__tests__/FilingGuide.test.tsx`: each new case fails on its first presence assertion (with no Filing section, nothing it looks for exists); Task 8's still pass. The absence halves (no Supp bullet on `BASE_PACKET`, no fee sub-item for pay in full, no `Form 122A-2` in the rest list) pass vacuously here; Steps 5-7 prove them against the real component.
- [ ] **Step 3: Implement** Reference F item 5.
- [ ] **Step 4: Run them green**; `tsc`; `eslint` and `prettier --check` on the two files.
- [ ] **Step 5: Mutation.** Render the Supp bullet without its `shows('form_122a1_supp')` condition: `a_base_packet_never_shows_the_supp_bullet` fails on its `BASE_PACKET` absence assertion. Revert.
- [ ] **Step 6: Mutation.** Render both fee sub-items whatever the packet holds: `the_at_filing_list_names_the_fee_forms_by_rule_or_packet` fails on its pay-in-full (`BASE_PACKET`) case. Revert.
- [ ] **Step 7: Mutation.** In the component (never `copy.ts`), add an `<li>` holding `GUIDE_FORM_NAMES.form_122a2` after the rest list's items when the packet holds it: `the_dashboard_keeps_form_122a2_out_of_the_fourteen_day_list` fails on its exact-items assertion. Revert.
- [ ] **Step 8: Pre-commit checks.** The count table.
- [ ] **Step 9: Commit.**
  - `/opt/local/bin/git add frontend/src/components/guide/FilingGuide.tsx frontend/src/components/guide/__tests__/FilingGuide.test.tsx`.
  - Then `/opt/local/bin/git commit -m "Forms 4i-iii Task 9 (T7c): The guide's filing section"`.

---

### Task 10: The guide's After filing and Help, and the checks that cover the whole guide (T7d)

Reference F items 6 and 7, then the guide-wide checks: the import pin, the union render, the short-string pins, the sweeps and seven mutations.

Rulings carried: I9, I19 (8), I20; R-15, R-20 (g), R-21, R-34, R-35, R-36; PL-16.

**Files** (at 636dd23): modify `frontend/src/components/guide/FilingGuide.tsx`, `frontend/src/components/guide/__tests__/FilingGuide.test.tsx` and `frontend/src/test/upl-guide-copy.test.ts`.

**Interfaces:** Consumes Tasks 8 and 9's component and helpers; `REUSED_IN_GUIDE` and `GUIDE_NAMES` (Task 6). Produces the finished component.

- [ ] **Step 0: Check for drift.** Task 9's commit is HEAD; `FilingGuide.tsx` renders items 1-5 and 8.
- [ ] **Step 1: Write the failing tests.** In `FilingGuide.test.tsx`:
  - `form_108s_after_filing_bullet_shows_its_statute_and_the_two_consequence_statutes_collapsed`: `GUIDE_FORM_108_PERFORM`, then `STATUTE_521_A_2_B`'s lines inline with `STATUTE_521_A_2_B_CITATION` under them; `GUIDE_FORM_108_STATUTES`, then two `<details>` whose summaries are `STATUTE_362_H_CITATION` and `STATUTE_521_A_6_CITATION`, each `open === false`; the label `'Form 108, when it is in your packet'` on Review.
  - `the_fee_and_the_amendment_fee_fill_from_the_facts`: `$338.00` with `"The court's fee schedule lists $34.00 for adding creditors after you file."`; then, with the amendment fee `{amount: '38.00', source_url: 'https://www.ilnb.uscourts.gov/fee-schedule', effective_date: '2026-12-01'}`, `$38.00`.
  - `with_no_fee_in_force_the_guide_names_the_schedule_and_shows_no_figure`: facts `{fee: null, amendment_fee: null, division: 'Eastern'}` show `GUIDE_FEE_NONE` and `GUIDE_AMEND_FEE_NONE`, and the guide's text matches no `/\$\d/`.
  - `a_missing_amendment_fee_leaves_the_filing_fee` and `a_missing_filing_fee_leaves_the_amendment_fee`: `{fee: {amount: '338.00', …}, amendment_fee: null}` shows the $338.00 sentence and `GUIDE_AMEND_FEE_NONE` and not `GUIDE_FEE_NONE`; `{fee: null, amendment_fee: {amount: '38.00', …}}` shows `GUIDE_FEE_NONE` and the $38.00 sentence and not `GUIDE_AMEND_FEE_NONE`.
  - `with_no_facts_the_guide_shows_no_fee_sentence`: `facts === null` shows neither fee sentence nor its `_NONE`, neither amendment sentence nor its `_NONE`, and no `/\$\d/`; `GUIDE_FEE_LR_A` and `GUIDE_AMEND_SERVE` still show (R-36).
  - `the_dashboard_names_only_the_conditional_forms_its_packet_holds`: `it.each` over `BASE_PACKET` and `BASE_PACKET` plus each of the six; each conditional name shows exactly when the packet holds it, by `/Form 101A\b/`, `/Form 101B\b/` (101A's bullet only), `/Form 103A\b/`, `/Form 103B\b/`, `/Form 108\b/`, `/Form 122A-1Supp/` and `/Form 122A-2/`.
  - `review_names_every_conditional_form_by_rule` (R-35): on Review, every text node containing one of the six conditional names sits in a list item, label or sentence that also contains "when it is in your packet", or inside a block whose label does (`GUIDE_SIGNING_SUPP_REVIEW` is its own by-rule sentence); the bullet labels `'Form 101A, when it is in your packet'`, `'Form 108, when it is in your packet'` (in Filing and in After filing), `'Form 122A-1Supp, when it is in your packet'`, and the sub-items `'Or Form 103A, when it is in your packet'` and `'Or Form 103B, when it is in your packet'`.
  - `each_cited_sentence_renders_exactly_its_tags` completed: `SWEEP` gains After filing's and Help's rows, and a new test `the_sweep_covers_every_tag_and_every_untagged_sentence` asserts `SWEEP`'s names equal Reference E's row scope: all 60 `GUIDE_CITES` keys, every untagged string of five words or more that Reference B names (the Supp and reused sentences included) and `FORM_101A_SAYS`, and nothing else.
  - `each_quote_sits_under_its_lead` (Reference C): for each quote, the lead renders before it inside the same block, in an element of its own that does not contain the quote; `sentenceText(lead)` ends with ":"; for each of the nine cited leads, the lead element's own `[Sn]` links equal `GUIDE_CITES[lead]` in order.
  - `every_guide_sentence_renders_in_some_state` (the union render, R-20): the four `RENDERS` of Reference E, each render's text whitespace-normalised. In scope: every string constant of five words or more (raw value split at whitespace, a placeholder counting as a word) from the 102 and `REUSED_IN_GUIDE`. The fill table: `GUIDE_FEE` `{fee: '$338.00'}`, `GUIDE_AMEND_FEE` `{fee: '$38.00'}`, `GUIDE_WHEN_IN_PACKET` `{form: 'Form 101A'}`. Asserted first, the fill guard: every in-scope value holding `{` has a fill entry (today exactly those three). Then `missing`, the in-scope names found in no render, `toEqual([])`. Eight constants rest on one render (`VENUE_DIVISION_EASTERN`, `VENUE_DIVISION_WESTERN`, `GUIDE_COUNSELING_NOT_YET`, `GUIDE_SIGNING_SUPP`, `FORM_101A_DEPOSIT`, `GUIDE_FEE_NONE`, `GUIDE_AMEND_FEE_NONE`, the $38.00 fill); a comment names them.
    - **Coverage** (D R-20, dry-run from Reference F's conditions; the sweep's rows take their render from it). Every in-scope constant not listed shows in all four renders, or in every render of its view:
      - Review, renders 1 and 2: `GUIDE_SIGNING_FORMS_REVIEW`, `GUIDE_SIGNING_SUPP_REVIEW`, `GUIDE_WHEN_IN_PACKET` (filled). Dashboard, 3 and 4: `GUIDE_SIGNING_FORMS_PACKET`.
      - 3 only: `GUIDE_SIGNING_SUPP`, `VENUE_DIVISION_WESTERN`, `GUIDE_AMEND_FEE` ($38.00). 1 only: `GUIDE_COUNSELING_NOT_YET`, `VENUE_DIVISION_EASTERN`. 2 only: `FORM_101A_DEPOSIT`, `GUIDE_FEE_NONE`, `GUIDE_AMEND_FEE_NONE`.
      - 1 and 3 (a division): `GUIDE_CERTIFICATE_CLERK`, `GUIDE_EDB_CLERK`, `GUIDE_WHERE_OFFICE`, `FORM_101A_DEPOSIT_WITH_CLERK`; (a fee row) `GUIDE_FEE` ($338.00). No division, 2 and 4: `GUIDE_CERTIFICATE_CLERK_NO_DIVISION`, `GUIDE_EDB_CLERK_NO_DIVISION`, `GUIDE_WHERE_BOTH`.
      - A conditional block, 1, 2 and 3: `GUIDE_SUPP_TIMING`; the 101A bullet's `GUIDE_FORM_101A_LINE_11`, `_BOXES_BLANK`, `_DEPOSIT`, `_FORM_101B_LINK` and `FORM_101B_NOT_PREPARED`; the 108 bullets' `GUIDE_FORM_108_LAW`, `_COPIES`, `_PACKET`, `_DIFFER`, `_PERFORM`, `_STATUTES`; the four `FEE_TERMS_*`; `GUIDE_FEE_WAIVER`, `GUIDE_FEE_WAIVER_TABLE`.
    - **Short strings, records and arrays** are not checked by presence: "Form 101" and "Signing" are substrings of longer sentences, so a presence check would pass vacuously. Each is pinned in its own context by a named test: the revision list and `GUIDE_FORM_NAMES` (Task 8's two revision tests); `GUIDE_SIGN_PLACES` and `GUIDE_PAGE_LABEL` (Task 8's sign-place and sub-row tests); `GUIDE_AT_FILING_ITEMS` and `GUIDE_OR_FORM` (Task 9's at-filing test); `GUIDE_REST_ITEMS` (Task 9's 122A-2 test); the address, phone and hours blocks (Task 9's division matrix); `GUIDE_FROM_THE_FORM` twice on Review (Task 8); `GUIDE_SOURCE_READ` in each footer item (Task 8); the headings, `GUIDE_LABELS`, `GUIDE_WAYS_ITEMS`, `GUIDE_TRUSTEE_ITEMS` and `GUIDE_DIVISION_NAMES` (the next two tests).
  - `the_labels_and_item_lists_render_as_approved`, on `RENDERS[1]` and `RENDERS[4]`: the guide's `<strong>` texts that equal a `GUIDE_LABELS` value are exactly its nine values, in its order, each the full text of its `<strong>`; the ways list's items equal `GUIDE_WAYS_ITEMS` and the trustee list's `GUIDE_TRUSTEE_ITEMS`, in order; on `RENDERS[2]`, the two office blocks are headed `GUIDE_DIVISION_NAMES.eastern` then `.western`.
  - `every_link_is_a_source_or_the_101b_page` (R-34): every `href` in the guide, both views, is a `GUIDE_SOURCES` url or `also` url, or `COURT_FORM_101B_URL`.
  - `the_guide_carries_no_live_region_note_alert_button_or_dashboard_class`, both views.
  - `the_headings_sit_one_level_under_each_pages_own`: Review `h4` then five `h5`; dashboard `h2` then five `h3`; their texts, in order, `GUIDE_TITLE`, `GUIDE_HEADING_SIGNING`, `GUIDE_HEADING_COUNSELING`, `GUIDE_HEADING_FILING`, `GUIDE_HEADING_AFTER`, `GUIDE_SOURCES_HEADING`, each a heading's full text.
  - `upl-guide-copy.test.ts`, (g): `the_guide_imports_every_word_it_renders_from_copy_and_no_other`: the named imports from `../../constants/copy` in `FilingGuide.tsx?raw` equal `[...GUIDE_NAMES, ...REUSED_IN_GUIDE]` as sets (121).
- [ ] **Step 2: Run them red.** `fe.sh npx vitest run --maxWorkers=2 src/components/guide/__tests__/FilingGuide.test.tsx src/test/upl-guide-copy.test.ts`: the After filing cases fail; the union render's `missing` lists the After filing and Help constants it can't find; the labels test fails on the four After filing labels and `GUIDE_TRUSTEE_ITEMS`, and the headings test on `GUIDE_HEADING_AFTER`; (g) fails until every name is imported. `every_link_is_a_source_or_the_101b_page` and `the_guide_carries_no_live_region_note_alert_button_or_dashboard_class` pass on Task 9's sections (green on arrival); Steps 8 and 9 prove them.
- [ ] **Step 3: Implement** Reference F items 6 and 7. All green.
- [ ] **Step 4: Mutation.** Make `shows()` return `true` on the dashboard: the `BASE_PACKET` case of `the_dashboard_names_only_the_conditional_forms_its_packet_holds` fails. Revert.
- [ ] **Step 5: Mutation.** Make `named()` return `text` on Review: `review_names_every_conditional_form_by_rule` fails. Revert.
- [ ] **Step 6: Mutation.** Drop one tag from the rendering of `GUIDE_FEE_WAIVER_TABLE`: its sweep row fails. Revert.
- [ ] **Step 7: Mutation.** Render `GUIDE_PACKET_SAYS`'s tag after `ILND_PACKET_COUNTER_PAYMENTS` instead of inside the lead: `each_quote_sits_under_its_lead` fails. Revert.
- [ ] **Step 8: Mutation.** Give the Form 101B link `href="/forms"`: `every_link_is_a_source_or_the_101b_page` fails, naming that `href`. Revert.
- [ ] **Step 9: Mutation.** Add `role="status"` to the sources `<ol>`: `the_guide_carries_no_live_region_note_alert_button_or_dashboard_class` fails on both views. Revert.
- [ ] **Step 10: Mutation** (I20; Task 8's `a_dashboard_with_no_packet_renders_reviews_words` was red only on the missing module, so its equality has never failed). Make `byRule` read `view === 'review'` alone, with `packet ?? []` wherever `packet` is read: the test fails on its text equality (the dashboard's render loses Review's by-rule names, `GUIDE_SIGNING_FORMS_REVIEW` and the conditional bullets). Revert.
- [ ] **Step 11: Named runs.** `fe.sh npx vitest run --maxWorkers=2 src/components/guide/__tests__/FilingGuide.test.tsx src/test/upl-guide-copy.test.ts src/components/guide/__tests__/guideSources.test.ts src/test/no-dead-links.test.ts`; `tsc`; `eslint` and `prettier --check` on the three files.
- [ ] **Step 12: Pre-commit checks.** The count table.
- [ ] **Step 13: Commit.**
  - `/opt/local/bin/git add frontend/src/components/guide/FilingGuide.tsx frontend/src/components/guide/__tests__/FilingGuide.test.tsx frontend/src/test/upl-guide-copy.test.ts`.
  - Then `/opt/local/bin/git commit -m "Forms 4i-iii Task 10 (T7d): The guide's after-filing steps and help, and the checks that cover the whole guide"`.

---

### Task 11: The guide shows on Review and on the dashboard (T8)

The two mounts (D§6.3, D§6.4).

Rulings carried: I9, I20; R-7 to R-10, R-23, R-26, R-32; PL-16, PL-17.

**Files** (at 636dd23):
- Modify `frontend/src/components/wizard/steps/ReviewStep.tsx`: the props interface (`:98-134`), the placeholder comment `{/* 4i-iii: the signing and filing guide goes here */}` (`:651`), imports.
- Modify `frontend/src/pages/IntakeWizard.tsx`: state beside `paystubEmployerName` (`:454`), the set beside `setPaystubEmployerName(fresh.paystub_employer_name …)` (`:588`), `<ReviewStep` (`:1589-1622`).
- Modify `frontend/src/pages/FormDashboard.tsx`: state and the `guideReads` ref beside `paymentChoice` (`:186`); the two helpers right before `loadForms` (`:212`); `loadForms` (`setPaymentChoice(loadedPacket.payment_choice)` `:226`, its `catch` `:235`, its dependency list `:244`); `handleGenerateAll`'s packet reload (`:301`; `setPaymentChoice(reloaded.payment_choice)` `:335`, its `catch` `:344`); the mount after the card grid and before `{/* Dischargeability summary */}` (`:821`).
- Modify the tests: `frontend/src/components/wizard/steps/__tests__/ReviewStep.test.tsx` (its base props; `review_keeps_its_blocks_in_order`, `:1154-1179`), `frontend/src/pages/__tests__/IntakeWizard.test.tsx`, `frontend/src/pages/__tests__/FormDashboard.test.tsx` (its local `completedSession`, `:76-90`, gains `guide: mockGuide`, imported from `../../test/mocks/handlers`, which the file doesn't import from at 636dd23), `frontend/src/test/accessibility.test.tsx`.

**Interfaces:**
- Consumes: `FilingGuide` (Tasks 8-10), its dashboard `packet: null` included (Reference E, I20); `GuideFacts`, `IntakeSession.guide?`, `Packet.guide?` (which `api.forms.packet` passes through, Task 3), `mockGuide` (Task 3); `api.intake.getSession(sessionId: number): Promise<IntakeSession>` (`api/client.ts:376`, PL-16); `divisionOf(county: string | null)` (`constants/counties.ts`).
- Produces:
  - `ReviewStep`'s required prop `guideFacts: GuideFacts | null`; the comment becomes `<FilingGuide view="review" facts={guideFacts} division={divisionOf(county)} counselingNotYet={petitionAnswers.credit_counseling === 'not_yet'} />`.
  - `IntakeWizard`: `const [guideFacts, setGuideFacts] = useState<GuideFacts | null>(null);`, `setGuideFacts(fresh.guide ?? null);` from the mount's fresh read only (never a PATCH reply, R-8), and `guideFacts={guideFacts}` on `<ReviewStep`.
  - `FormDashboard` (I20, PL-16):
    - State beside `:186`: `const [guide, setGuide] = useState<{ facts: GuideFacts | null; byRule: boolean } | undefined>(undefined);` (`undefined` hides the guide) and `const guideReads = useRef(0);`, each with a one-line comment naming I20.
    - Right before `loadForms`, two `useCallback(…, [])` helpers. Their only reads are the ref, the setter and the module's `api`, so `[]` holds, and `loadForms`' dependency list becomes `[session, guideFromPacket, guideFromSession]`.
      - `guideFromPacket(reply: Packet)`: `guideReads.current += 1;` then `setGuide({ facts: reply.guide ?? null, byRule: false });`.
      - `guideFromSession(sessionId: number)`: `guideReads.current += 1; const read = guideReads.current; setGuide(undefined);`, then `api.intake.getSession(sessionId)`. Its reply runs `setGuide({ facts: fresh.guide ?? null, byRule: true })` only while `read === guideReads.current`. Its `catch` calls no setter: it only logs, as the gap read's does (`console.error('Failed to read the session for the filing guide', err)`). So a failure leaves `guide` as the `setGuide(undefined)` before the GET left it, and a failure landing after a later packet reply leaves that reply's guide (PL-16).
    - `guideFromPacket(loadedPacket)` beside `:226`, and `guideFromSession(session.id)` in its `catch` (`:235`); `guideFromPacket(reloaded)` beside `:335`, and `guideFromSession(session.id)` in its `catch` (`:344`). Never `IntakeContext`'s `loadSession` or `completeSession`, whose `setSession` would run `loadForms` again (PL-16).
    - The mount: `{!isLoading && forms.length > 0 && guide !== undefined && <FilingGuide view="dashboard" facts={guide.facts} packet={guide.byRule ? null : packet} />}` (R-9, I20).

- [ ] **Step 0: Check for drift.** `/usr/bin/grep -n "4i-iii: the signing and filing guide goes here" frontend/src/components/wizard/steps/ReviewStep.tsx` prints `:651`; `/usr/bin/grep -n "setPaymentChoice(\|Dischargeability summary\|}, \[session\]);" frontend/src/pages/FormDashboard.tsx` prints `:226`, `:235`, `:244`, `:256`, `:268`, `:335`, `:344`, `:821` (`:244` is `loadForms`' list; `:256` and `:268` are the dischargeability and gap effects, left alone); `/usr/bin/grep -n "getSession: async" frontend/src/api/client.ts` prints `:376`; `/usr/bin/grep -n "fresh.paystub_employer_name\|<ReviewStep" frontend/src/pages/IntakeWizard.tsx` finds `:588` and `:1589`.
- [ ] **Step 1: Write the failing tests.**
  - `ReviewStep.test.tsx`: the base props gain `guideFacts: mockGuide`.
    - `review_keeps_its_blocks_in_order` gains `getByRole('group', { name: GUIDE_TITLE })` between the step region and the print note.
    - `review_shows_the_filers_own_division_and_names_conditional_forms_by_rule`: `county: 'Winnebago'`, `petitionAnswers: {credit_counseling: 'not_yet'}`, `guideFacts: {...mockGuide, division: 'Eastern'}` (a distinct token: Review must follow the county). Within the group: `VENUE_DIVISION_WESTERN`, `'327 South Church Street'`, `'Rockford, IL 61101'`, `` `${GUIDE_CERTIFICATE_CLERK} (815) 987-4350.` ``, `GUIDE_COUNSELING_NOT_YET`, `'Form 101A, when it is in your packet'`, `'Form 103B, Part 5, when it is in your packet'` and `GUIDE_SIGNING_SUPP_REVIEW`; no `'219 South Dearborn Street'` and no `GUIDE_SIGNING_SUPP`.
    - `review_with_no_county_shows_both_offices`: `county: ''` gives `GUIDE_WHERE_BOTH`, both address blocks, both mail blocks, `GUIDE_CERTIFICATE_CLERK_NO_DIVISION` and `GUIDE_EDB_CLERK_NO_DIVISION`, and no `VENUE_DIVISION_*`, whatever `guideFacts.division` says.
    - `review_shows_the_guide_closed_under_its_title`: the `group` named `GUIDE_TITLE` is a `<details>` with `open === false`.
  - `IntakeWizard.test.tsx::review_shows_the_guide_from_the_session_read_and_reads_no_packet`: opened at `?step=review`, in a `describe` whose `beforeEach` installs no session GET, so the default handler's `mockSession` answers the wizard's mount read, carrying `guide: mockGuide` (Task 3); never through `serveReview` or another fixture that may lack `guide`. A request listener on the MSW server records URLs, and none contains `/forms/packet/` while the guide's group shows. Inside the group, the filled `GUIDE_FEE` (W§2.4.7, "The Chapter 7 filing fee on the court's fee schedule is {fee}.") with `mockGuide`'s fee, `"The Chapter 7 filing fee on the court's fee schedule is $338.00."`, asserted as `a_waiver_filers_guide_names_form_103b_and_never_form_103a` asserts it. Only the session read's `guide` brings that figure to Review: with `facts` null the guide shows no fee sentence (R-36), which every other Review test, passing `guideFacts` straight to `ReviewStep`, can't see.
  - `FormDashboard.test.tsx`:
    - The file's local `completedSession` (`:76-90`), which `describe('FormDashboard')`'s `beforeEach` (`:93-99`) serves for every test in the file, gains `guide: mockGuide`, so the context's session carries Eastern and $34.00 and every guard below against the context's `session.guide` is real.
    - `a_waiver_filers_guide_names_form_103b_and_never_form_103a`: the packet reply `{form_types: ['form_101', 'form_103b', …the other 14 of mockPacket], payment_choice: 'waiver', guide: {fee: mockGuide.fee, amendment_fee: {amount: '38.00', source_url: 'https://www.ilnb.uscourts.gov/fee-schedule', effective_date: '2026-12-01'}, division: 'Eastern'}}`; within `getByRole('region', { name: GUIDE_TITLE })`: list items `'Form 103B, Part 5'` and `'Or Form 103B'`, `GUIDE_FEE_WAIVER`, `"The Chapter 7 filing fee on the court's fee schedule is $338.00."`, `"The court's fee schedule lists $38.00 for adding creditors after you file."` and `'219 South Dearborn Street'`; on the whole page `queryByText(/Form 103A/)` is null; `/Rockford/` is absent from the region.
    - `the_guide_shows_once_the_forms_list_holds_a_row`: `/forms/` answering `[]` shows no region; `[mockGeneratedForm]` shows it.
    - The refused reads after a good load (I20, PL-16), the six tests in one `describe('after a refused packet read', { timeout: 15_000 }, …)`, as the file's other refusal describes are (two of them wait out a 1 s absence beside the UPL confirmation and a Download). Each starts with the region and the cards shown, since a first-load refusal leaves `forms` at `[]`. Shared fixtures, local to that `describe`:
      - `PACKET_OK = { session: 1, form_types: ['form_101', 'form_121'], guide: mockGuide }` and `REFUSED = { error: 'Finish your intake before preparing your forms.', page: '/intake' }`, sent with status 422. Each test installs, before rendering, a `/forms/packet/` handler with a call counter that answers `PACKET_OK` or `REFUSED` by call, as the test names. `/forms/` keeps its default `[mockGeneratedForm]`.
      - `SESSION_GUIDE: GuideFacts = { fee: mockGuide.fee, amendment_fee: { amount: '38.00', source_url: 'https://www.ilnb.uscourts.gov/fee-schedule', effective_date: '2026-12-01' }, division: 'Western' }`, whose tokens differ from `mockGuide`'s (Eastern, $34.00). The session override (`/intake/sessions/:id/`, answering `{ id: 1, guide: SESSION_GUIDE }` unless a test says otherwise; the dashboard reads only `guide` from it) is installed with `server.use` only once the first load's region shows. The provider's mount read thus keeps the file's `completedSession` (`:76-90`, served by the `beforeEach` at `:93-99`), whose `guide` is `mockGuide` from this step, so a mount that took the context's `session.guide` would show Eastern and $34.00 and fail `expectTheGuideByRule`'s Western and $38.00 checks.
      - Generate All is pressed through the UPL confirmation, as the file's `openGenerateAll` does, with `generate_all` answering `{generated: [mockGeneratedForm], errors: []}`. A Download is pressed on `getByRole('article', { name: FORM_TYPE_METADATA.form_101.label })`, the download answering PDF bytes, with `URL.createObjectURL`, `URL.revokeObjectURL` and `HTMLAnchorElement.prototype.click` stubbed and restored in a `finally`, as `a refused form whose own download succeeds leaves the list` does.
      - `expectTheGuideByRule()`, a local function, first awaits `screen.findByText(REFUSED.error)`, then waits (`waitFor`) until the region named `GUIDE_TITLE` holds `'327 South Church Street'`, then asserts within it: `"The Chapter 7 filing fee on the court's fee schedule is $338.00."`; `"The court's fee schedule lists $38.00 for adding creditors after you file."`; no text matching `/\$34\.00/`; no `'219 South Dearborn Street'`; `getByText(GUIDE_SIGNING_FORMS_REVIEW)`, and `queryByText(GUIDE_SIGNING_FORMS_PACKET)` null; the list items `fill(GUIDE_WHEN_IN_PACKET, { form: GUIDE_SIGN_PLACES.form_103b })` (`'Form 103B, Part 5, when it is in your packet'`) and `'Or Form 103A, when it is in your packet'`; `GUIDE_SIGNING_SUPP_REVIEW`; and 21 items in the revision list, located as Task 8's revision tests locate it, as on Review, where `PACKET_OK`'s own list holds 2. Last, on the page, the Form 101 card still holds its `Download` button.
      - `a_refused_packet_reload_after_generate_all_shows_the_guide_from_a_session_read_by_rule`: packet call 1 `PACKET_OK`, call 2 `REFUSED`. After the first load the region holds `'219 South Dearborn Street'` and `GUIDE_SIGNING_FORMS_PACKET`. Install the session override, press Generate All (its reload is call 2), then `expectTheGuideByRule()`.
      - `a_refused_packet_read_after_a_download_shows_the_guide_from_a_session_read_by_rule`: the same, with call 2 reached through a successful Download, whose `handleDownload` runs `loadForms` (`:366`), in place of Generate All.
      - `a_refused_packet_read_whose_session_read_fails_hides_the_guide_and_keeps_the_cards`: packet call 1 `PACKET_OK`, call 2 `REFUSED`. After the first load, the session override counts its calls in `sessionReads` and answers 403 `{detail: 'You do not have permission to perform this action.'}` (a 4xx, which `withRetry` never retries). `src/test/setup.ts` sets no console trap, so the read's `console.error` fails nothing; the test spies on it (`vi.spyOn(console, 'error').mockImplementation(() => {})`, restored in a `finally`) to keep the run quiet and asserts one call whose first argument is `'Failed to read the session for the filing guide'`. Press Generate All; `await screen.findByText(REFUSED.error)`; `await waitFor(() => expect(sessionReads).toBe(1))`; then `await expect(screen.findByRole('region', { name: GUIDE_TITLE }, { timeout: 1000 })).rejects.toThrow()`, so no guide appears in the second after the read failed. The Form 101 card still holds `Download`.
      - `a_later_successful_packet_read_replaces_the_by_rule_guide_with_the_packets_own`: packet call 1 `PACKET_OK`, call 2 `REFUSED`, call 3 and later `PACKET_OK`. Install the session override, press Generate All, `expectTheGuideByRule()`; then a successful Download (call 3). Wait until the region holds `'219 South Dearborn Street'`, then within it: `GUIDE_SIGNING_FORMS_PACKET`; `"The court's fee schedule lists $34.00 for adding creditors after you file."`; `queryByText(GUIDE_SIGNING_FORMS_REVIEW)`, `queryByText(GUIDE_SIGNING_SUPP_REVIEW)` and `queryByText('327 South Church Street')` null; no text matching `/when it is in your packet/`; 2 items in the revision list, located as before.
      - `a_session_reply_landing_after_a_later_packet_read_changes_nothing` (a stale reply, and no session read after a packet reply): packet calls as in the last test. After the first load, the session override counts its calls in `sessionReads`, holds every reply on one deferred promise (`release()`), then answers `{ id: 1, guide: SESSION_GUIDE }` and sets `sessionAnswered`. Press Generate All; `await screen.findByText(REFUSED.error)`; `queryByRole('region', { name: GUIDE_TITLE })` is null while the read is held. A successful Download (call 3); wait until the region holds `'219 South Dearborn Street'` and `GUIDE_SIGNING_FORMS_PACKET`. Then `release()`, `await waitFor(() => expect(sessionAnswered).toBe(true))` and `await expect(screen.findByText('327 South Church Street', {}, { timeout: 1000 })).rejects.toThrow()`; the region still holds `GUIDE_SIGNING_FORMS_PACKET` and `'219 South Dearborn Street'`; and `sessionReads` is 1, the refusal's read alone.
      - `a_session_read_failing_after_a_later_packet_read_changes_nothing` (the stale-reply test's variant, a late failure): packet calls as in the last test. After the first load, the session override counts its calls in `sessionReads`, holds every reply on one deferred promise (`release()`), then answers 403 `{detail: 'You do not have permission to perform this action.'}` (a 4xx, which `withRetry` never retries); `console.error` is spied as in the failed-read test (`vi.spyOn(console, 'error').mockImplementation(() => {})`, restored in a `finally`). Press Generate All; `await screen.findByText(REFUSED.error)`; `queryByRole('region', { name: GUIDE_TITLE })` is null while the read is held. A successful Download (call 3); wait until the region holds `'219 South Dearborn Street'` and `GUIDE_SIGNING_FORMS_PACKET`. Then `release()`; `await waitFor(() => expect(console.error).toHaveBeenCalledWith('Failed to read the session for the filing guide', expect.anything()))`, so the `catch` has run before anything is asserted; then `await expect(waitFor(() => expect(screen.queryByRole('region', { name: GUIDE_TITLE })).toBeNull(), { timeout: 1000 })).rejects.toThrow()`, so the region doesn't go in the second after the late failure; the region still holds `GUIDE_SIGNING_FORMS_PACKET` and `'219 South Dearborn Street'`; and `sessionReads` is 1.
    - `generate_all_takes_the_reloaded_packets_guide`: the first load's `guide.division` is `'Eastern'`, Generate All's reload answers `'Western'`; `'327 South Church Street'` shows and `'219 South Dearborn Street'` doesn't.
    - `the_guide_takes_the_division_from_the_packet_reply`: the packet's `guide.division` is `'Western'` while the context session's `guide` (`completedSession`'s `mockGuide`, above) says `'Eastern'`; `'327 South Church Street'` shows and `'219 South Dearborn Street'` doesn't, so a dropped or null division, which lists both offices, fails it.
  - `accessibility.test.tsx`: `FormDashboard with the guide shown has no violations` (awaits `findByRole('region', { name: GUIDE_TITLE })`); `ReviewStep with the guide open has no violations`: a local `REVIEW_PROPS: ComponentProps<typeof ReviewStep>` holding `ReviewStep.test.tsx`'s `baseProps` values plus `onValidationChange: vi.fn()` and `guideFacts: mockGuide`, typed so tsc fails when ReviewStep gains a required prop (never an import from `ReviewStep.test.tsx`, whose top-level describes would run again here, and no export added there); it clicks the guide's summary, then runs `axe`.
- [ ] **Step 2: Run them red.** `fe.sh npx vitest run --maxWorkers=2 src/components/wizard/steps/__tests__/ReviewStep.test.tsx src/pages/__tests__/IntakeWizard.test.tsx src/pages/__tests__/FormDashboard.test.tsx src/test/accessibility.test.tsx`: every new test fails before the mounts; the order test fails with the guide asserted before its mount. Nothing else. The halves that assert an absence or a count (the failed read's missing region, the held reply's region and `sessionReads`, the late failure's kept region), the by-rule checks of `expectTheGuideByRule` and the Review test's fee sentence never run there, since each test first asserts a region or group the missing mount never renders; Steps 5, 11, 12 and 15 prove the absence and count halves, Step 13 the by-rule checks and Step 14 the fee sentence against the real mounts.
- [ ] **Step 3: Implement** the three components, as in Interfaces.
- [ ] **Step 4: Run them green**, with every file that renders a mount or reads `FormDashboard.tsx` (R-37): the four above, `src/App.test.tsx`, `src/test/no-dead-links.test.ts` and `src/components/guide/__tests__/FilingGuide.test.tsx`; `tsc`; `eslint` and `prettier --check` on the seven touched files. `FormDashboard.test.tsx`'s shipped regex tests (`/still missing/`, `/blank on your forms/`, `/median income figures/`, `/March 31/`, `/after October 31, 2026\./`, `/monthly average for/`, `/Form 103A/` absent, `/Form 122A-2/` absent on a Supp packet) now run with the guide rendered (R-9, R-26) and stay green. So do the four shipped tests whose packet reload is refused after a good load, which now render the guide by rule with `completedSession`'s `mockGuide` facts (Eastern, `'219 South Dearborn Street'`, (312) 408-5000, $338.00 and $34.00) (I20, R-26): `shows the words "Finish your intake" once when both the packet list and Generate All are refused`, `shows the packet list’s refusal when it reloads after Generate All`, `still offers a retry when the reload after Generate All fails on the server` and `clears a failed reload once a later reload after Generate All succeeds`. Read at plan time (`:1899`, `:1967`, `:1989`, `:2021`), their assertions name links (`Finish your intake`, `Go to Income`), the `try again` button, the refusal's own words (`INCOME_NOT_SPLIT`, `/unable to load your forms/i`) and whole card labels (`'Form 121 - SSN Statement'`), none of which the guide renders with those facts; a red among them goes to the controller with the ledger's reading.
- [ ] **Step 5: Mutation.** Delete `setGuide(undefined)` from `guideFromSession`: `a_refused_packet_read_whose_session_read_fails_hides_the_guide_and_keeps_the_cards` fails (the region stays, with the last reply's guide). Revert.
- [ ] **Step 6: Mutation.** Delete `guideFromSession(session.id)` from `handleGenerateAll`'s `catch`: `a_refused_packet_reload_after_generate_all_shows_the_guide_from_a_session_read_by_rule` fails (the region keeps `'219 South Dearborn Street'`, and `expectTheGuideByRule`'s wait times out). Revert.
- [ ] **Step 7: Mutation.** Delete `guideFromPacket(reloaded)`: `generate_all_takes_the_reloaded_packets_guide` fails. Revert.
- [ ] **Step 8: Mutation.** Delete `guideFromSession(session.id)` from `loadForms`' `catch`: `a_refused_packet_read_after_a_download_shows_the_guide_from_a_session_read_by_rule` fails. Revert.
- [ ] **Step 9: Mutation.** Delete `forms.length > 0 &&` from the mount: `the_guide_shows_once_the_forms_list_holds_a_row` fails on its `[]` case. Revert.
- [ ] **Step 10: Mutation.** Make `guideFromPacket` keep the earlier `byRule` (`setGuide((prev) => ({ facts: reply.guide ?? null, byRule: prev?.byRule ?? false }))`): `a_later_successful_packet_read_replaces_the_by_rule_guide_with_the_packets_own` fails (after call 3 the region still names the forms by rule). Revert.
- [ ] **Step 11: Mutation.** Delete the `read === guideReads.current` check from `guideFromSession`'s reply: `a_session_reply_landing_after_a_later_packet_read_changes_nothing` fails (after `release()` the region turns Western and by rule). Revert.
- [ ] **Step 12: Mutation.** Add `void api.intake.getSession(session.id);` right after `guideFromPacket(loadedPacket)` in `loadForms`: `a_session_reply_landing_after_a_later_packet_read_changes_nothing` fails on `sessionReads` (2, not 1). Revert.
- [ ] **Step 13: Mutation.** In the mount, pass `packet={packet}` in place of `packet={guide.byRule ? null : packet}`: `a_refused_packet_reload_after_generate_all_shows_the_guide_from_a_session_read_by_rule` fails on `getByText(GUIDE_SIGNING_FORMS_REVIEW)` (the region names the last reply's list, packet-shaped, with the session read's Western facts). Revert.
- [ ] **Step 14: Mutation.** In `IntakeWizard`, delete `setGuideFacts(fresh.guide ?? null);`: `review_shows_the_guide_from_the_session_read_and_reads_no_packet` fails on the `$338.00` fee sentence (Review renders with `facts` null, R-36). Revert.
- [ ] **Step 15: Mutation.** Add `setGuide(undefined);` first in `guideFromSession`'s `catch`, with no `read === guideReads.current` check: `a_session_read_failing_after_a_later_packet_read_changes_nothing` fails (the region goes when the late 403 lands). Revert.
- [ ] **Step 16: Pre-commit checks.** The count table.
- [ ] **Step 17: Commit.**
  - `/opt/local/bin/git add frontend/src/components/wizard/steps/ReviewStep.tsx frontend/src/pages/IntakeWizard.tsx frontend/src/pages/FormDashboard.tsx frontend/src/components/wizard/steps/__tests__/ReviewStep.test.tsx frontend/src/pages/__tests__/IntakeWizard.test.tsx frontend/src/pages/__tests__/FormDashboard.test.tsx frontend/src/test/accessibility.test.tsx`.
  - Then `/opt/local/bin/git commit -m "Forms 4i-iii Task 11 (T8): The guide shows on Review and on the dashboard"`.
- [ ] **Step 18 (controller): The head gate.** Write the expected counts in the ledger from Tasks 1-11's count tables, then `zsh $J/gate_task.sh <Task 11's full sha> 4i-iii-head`. Postgres 75; backend skipped 75; no skip in `test_guide_layout_facts.py`; `ASSERTED_CASES` 2333 asserted by tier 2 itself. Task 12 waits for green.

---

### Task 12: E2E, docs and the spec block (T9)

E2E files and docs only, written after the head gate, the spec block from the ledger (R-33).

Rulings carried: R-DATES; R-29 to R-31, R-33; PL-10.

**Files** (at 636dd23):
- Modify `frontend/e2e/pages/dashboard.page.ts` (after its locators, `:80-82`) and `frontend/e2e/pages/wizard.page.ts` (after `:901-913`).
- Modify `frontend/e2e/journeys/maria-happy-path.spec.ts` (after `:83` and `:95`), `frontend/e2e/journeys/eviction-statement-journey.spec.ts` (after `:104`), `frontend/e2e/journeys/james-borderline.spec.ts` (after `:88`).
- Modify `CLAUDE.md` ("CLAUDE.md sections" below), `docs/UPL_COMPLIANCE.md` (after `:144`), `docs/REFERENCE_TABLES.md` ("Last updated", `:4`, and after Task 2's section), and `docs/superpowers/specs/2026-11-18-forms-step4-design.md` (after 4i-c's block, which starts at `:1384`, and before the file's last line, `<!-- prettier-ignore-end -->`, with a blank line before it).

**Interfaces:**
- Consumes: the guide's names; `GUIDE_TITLE`, `GUIDE_WHEN_IN_PACKET`, `GUIDE_SIGN_PLACES`, `GUIDE_FORM_101A_LINE_11`, `GUIDE_FORM_101A_FORM_101B_LINK` (`../../src/constants/copy`); `FORM_101_LINE_11_NOTICE`, `FORM_108_DEADLINE`, `STATUTE_362_H_CITATION`, `STATUTE_521_A_6_CITATION` (`../../src/constants/formText`); `fill` (`../../src/components/wizard/steps/assets/assetGaps`).
- Produces: `filingGuide(): Locator` on the dashboard page object (`page.getByRole('region', { name: GUIDE_TITLE })`) and on the wizard page object (`page.getByRole('group', { name: GUIDE_TITLE })`); `openFilingGuide(): Promise<void>` on the wizard page object, which clicks the summary (Chromium hides a closed `<details>`'s content).

- [ ] **Step 0: Check for drift, and prod.** Re-grep each anchor by its quoted words (line numbers may have moved). `/usr/bin/grep -n "^## Spec amendment, 4i-c" docs/superpowers/specs/2026-11-18-forms-step4-design.md` prints `:1384`; `tail -1` of the spec is `<!-- prettier-ignore-end -->`. Re-run Pre-flight 6 (`rev-parse origin/prod origin/main`, `ls-tree --name-only origin/prod backend/apps/districts/migrations/`) and record it; every sentence about prod is written from that output, and a change goes to the controller first (R-30).
- [ ] **Step 1: E2E.** The page objects as in Interfaces. Maria: after `:83`, `await wizard.openFilingGuide()` and the group contains `fill(GUIDE_WHEN_IN_PACKET, { form: GUIDE_SIGN_PLACES.form_103b })`; after `:95`, the region contains `GUIDE_SIGN_PLACES.form_103b`, `$338.00`, `$38.00` (the real date) and `219 South Dearborn Street`, and doesn't contain `Form 103A` or `Rockford`. Eviction, after `:104`: the region contains `GUIDE_FORM_101A_LINE_11`, `FORM_101_LINE_11_NOTICE` and a link named `GUIDE_FORM_101A_FORM_101B_LINK`. James, after `:88`: the region contains `FORM_108_DEADLINE`, and summaries `STATUTE_362_H_CITATION` and `STATUTE_521_A_6_CITATION` are visible. `fe.sh npx eslint` and `prettier --check` on the five e2e files (no typecheck reaches them, DIG-570).
- [ ] **Step 2: The docs.** `CLAUDE.md` as in "CLAUDE.md sections" below. `docs/UPL_COMPLIANCE.md` after `:144`, this note verbatim:

  "> **Note (4i-iii, C-36):** The signing and filing guide (`frontend/src/components/guide/FilingGuide.tsx`, spec §16) shows procedural information about signing, filing and the steps after filing. Many of its sentences report what the court's pages, the official forms or the law say, and name whose words or rule they report; the forms', the court's and the statutes' own words are quoted. Others state facts about the forms, the court and DigniFi's own work. A sentence listed in `GUIDE_CITES` (`frontend/src/components/guide/guideSources.ts`) carries a numbered link to each source its approved wording cites, and the sources are listed at the guide's end. A test checks that no sentence gives an instruction of DigniFi's own (ruling R-IMP). Counsel C-36 will read the guide's own sentences and its statute and court quotes before production. Until then each of its own sentences carries `// DRAFT: counsel C-36` (C-46 for the four Form 101A sentences). The sentences it reuses keep their own marks, and the quotes in `formText.ts` carry none. The '(none is shown yet)' above predates it."

  (The owner and counsel approve it at PR review, §XII.) `docs/REFERENCE_TABLES.md`: "Last updated" (`:4`) takes this commit's day, and a section "The signing and filing guide's sources": the record (`guideSources.ts`) and its one date (`guideSourcesReadOn.ts`); the re-read (Task 1's list), its stop rule (a changed fact goes to the owner and counsel before anything ships) and its single commit; the recorded absence behind `GUIDE_FORM_101A_DEPOSIT` ("not found in [S1], [S3], [S4], [S5] or [S9]", as Task 1's ledger verdict reads, dated only by `GUIDE_SOURCES_READ_ON`); a check at each re-read and each December 1, by hand, since CI has no network; the Plane ticket for a checker.
- [ ] **Step 3: The spec block**, from the ledger: "## Spec amendment, 4i-iii (owner decisions I19, 2026-12-07, and I20 and I21, 2026-12-08; I9, I10, I14 (8) and (12); controller rulings R-IMP, R-DATES, R-OP-a, R-OP-b and R-OP-d; as built)", its numbered items following "Spec corrections" below, each with "Authority:", every as-built figure (counts, file names) from a task's report, never from this plan. The block names the read date only as the constant `GUIDE_SOURCES_READ_ON` (`guideSourcesReadOn.ts`), never its value, so no read date is written outside Task 1's file and a later re-read leaves the spec true (R-DATES); the PR body, which is no repo file, names the date.
- [ ] **Step 4: Check them.**
  - `/opt/local/bin/git diff --stat` lists the nine files only.
  - `prettier --check` on the touched markdown; `pt.sh apps/intake/tests/test_claude_md_asset_order.py --ds=config.settings.test -q` passes (the one test that reads a doc, D§0.2).
  - `/usr/bin/grep -cF` of each of `AmendmentFeeSchedule`, `amendment_fee_in_force`, `amendment_fees`, `guide_facts`, `GUIDE_SOURCES_READ_ON`, `GUIDE_CITES`, `FilingGuide.tsx` and `R-IMP` on `CLAUDE.md` prints 1 or more.
- [ ] **Step 5: Commit.**
  - `/opt/local/bin/git add frontend/e2e/pages/dashboard.page.ts frontend/e2e/pages/wizard.page.ts frontend/e2e/journeys/maria-happy-path.spec.ts frontend/e2e/journeys/eviction-statement-journey.spec.ts frontend/e2e/journeys/james-borderline.spec.ts CLAUDE.md docs/UPL_COMPLIANCE.md docs/REFERENCE_TABLES.md docs/superpowers/specs/2026-11-18-forms-step4-design.md`.
  - Then `/opt/local/bin/git commit -m "Forms 4i-iii Task 12 (T9): The guide in the journeys, the docs and the spec"`.
  - The pre-commit prettier may reformat `CLAUDE.md` or the other docs: re-add and commit again. Then byte-check each staged markdown blob: `/opt/local/bin/git show HEAD:<path> | cmp - <path>` prints nothing for each of the four docs (the spec block sits inside the spec's `prettier-ignore` pair).
- [ ] **Step 6 (controller): E2E.** `zsh $J/e2e-one.sh all 4i-iii-e2e` on Task 12's commit, with nothing else running. Expected: 8 passed and DIG-523's red. Any other red is fixed with a commit on top and re-run.
- [ ] **Step 7 (controller): The PR body**, as in "The PR body" below, ending with the footer the controller's session attribution reminder gives for PR bodies (D§13, PL-14). No commit carries a trailer (Rule 14).
- [ ] **Step 8 (controller): Push and open the PR.** `/opt/local/bin/git push -u origin feat/forms-step4i-iii`, then `gh pr create --base develop --title "Forms 4i-iii: the signing and filing guide"`.
- [ ] **Step 9 (controller): Plane**, as in "Plane follow-ups" below.

## Self-review

Done against D§12-§14, W and the authorities:

- **Coverage.** One `### Task N` per D task, in D's order (PL-1). Every D§2 file is in a task's Files. Every Review Focus item names its tests. Every guard green on arrival, and every absence assertion that passes before its code exists, has a named mutation step (PL-8: thirty-five, and Task 4's slow RED); counted per task: Task 4's list-of-creditors test (Step 3), Task 7's six layout tests (Steps 4, 7-11), Task 9's three absence halves (Steps 5-7), Task 10's link and live-region tests (Steps 8-9) and Task 8's no-packet render, red only on the missing module (Step 10), and Task 11's absence and count halves (Steps 5, 9, 11, 12 and 15), its by-rule mount (Step 13) and Review's facts from the session read (Step 14). Every touched test file is in a count table. D R-20's short strings are each pinned in context (Task 10 Step 1 lists where).
- **The controller's rulings.** R-DATES: Task 1 alone sets a date, and its value is a placeholder here; no other task, or comment, doc or spec text this plan writes, carries a read date (effective dates of fee rows are not read dates; the Your Plans statutes' header keeps step 9's own fetch date, PL-15). R-IMP: Reference D, Task 1 Step 2, Task 6's checker and Task 10's import pin. R-OP-a (PL-3), R-OP-b (PL-2) and R-OP-d (Task 8's footer test) are each pinned, and each is a cost below. R-OP-c is replaced by I20, pinned by Task 11's six refused-read tests and Task 8's no-packet render (PL-16, PL-17); cost 24 keeps its record and the cost of PL-16's hiding on a failed session read, and cost 31 is PL-17's.
- **Values verbatim:** the 27 sources, the 60 tags (W's Source cells, PL-11), the lead table, the checker, the two fee rows, the 12 editions, the signing boxes, every test value D fixes, the UPL note and the Plane texts. Sentences, statutes and court quotes are cited by W's section and row and pasted at build, never retyped.
- **Corrections to D made here:** PL-2 (R-OP-b pinned), PL-3 (R-OP-a pinned both ways), PL-6 (the baseline diff is a docstring and a comment), PL-7 (WebFetch first), PL-9 (the packet test's name), PL-11 (`GUIDE_FEE_NONE` untagged: 60 keys, not D§5.5's 61), PL-12 (`GUIDE_SIGN_PLACES.form_101`), PL-13 (the fixture date), PL-14 (the PR footer, as D§13 says, against 4i-c's plan), PL-15 (only § 521(a)(2)(A)'s line names Cornell; the describe names no source), PL-16 (I20: the refused dashboard shows the guide by rule from a session read, where D's R-9 and cost 24 hid it), PL-17 (a refused first load still shows no guide, as it shows no cards today; cost 31). Added beyond D: Task 1's absence, S4 and S27 checks (W§3), Task 2's whole-row round trip, Task 3's log count and its client test of the packet mapper's `guide` (the I20 check's F1), and the mutations PL-8 counts.
- **Anchors:** every seam is named by its symbol, with its line "(at 636dd23)".
- **Placeholders:** none but `GUIDE_SOURCES_READ_ON`'s value, which R-DATES requires.

## Spec corrections

Task 12 appends the block, its items following these rows (D§12.4), with each as-built fact from the ledger:

| S: | Correction | Authority |
|---|---|---|
| 691 | quotes of the forms, court and statutes live in `formText.ts`, unscored and unmarked; the Form 101A bullet is C-46; the guide shows on the dashboard whenever a forms row exists, not only after Generate All; after a refused packet read that follows a load which filled the forms list, its figures come from a session read and its conditional forms are named by rule; it hides while that read is out or if it fails, with the cards while the forms load (`isLoading`), and on a refused first load, which shows no cards (PL-17) | I19 (words §0, §4.1); P17; R-9 (as I20 amends it); I20; PL-16; PL-17 |
| 691, 731, 188 | one read date, `GUIDE_SOURCES_READ_ON`, set in Task 1's own commit by a full re-read; every source shows it | R-DATES |
| 694-695 | "in ink" is not said; "written by hand" attributed; [S1] lines 100-101, not 94-96 | I19 (cost 8); words §2.0 |
| 696 | the dashboard's lists come from the packet reply's `form_types`; Review names the five conditional signature forms and the Supp by rule, and so does the dashboard after a refused packet read | I9; I20 |
| 697 | "Executed on" and "Date signed" are not quoted | I19 (cost 8) |
| 698 | neither page sentence is quoted; the two places are named by their headings | I19 (1) |
| 699, 700 | [S1] lines 18-19; attributed, not quoted; LR 5005-1(E) not cited for "front and back" | words §2.2 |
| 704 | the difference is named between the checklist and the court's guide; the pointer is a statement with the clerk's number after a colon | I14 (8); R-IMP; I19 |
| 705 | [S4]'s own modes; [S1]'s list from line 334 | I19 (cost 8) |
| 711 | Supp timing quotes Form 122A-1's instruction; the List of Creditors rests on Rule 1007(a)(1) as the checklist cites it; the fee forms by rule or packet; page 9 → page 8 sentence | I19 (9); words §2.4.1 |
| 712 | Form 122A-2 is out of the 14-day list; "no further step" is not said; [S9] p.7 | I19 (10); cost 18 |
| 713 | the dead 4b clause is dropped; the deposit absence is scoped to the sources read; a noun link label replaces `FORM_101B_LINK` | words §2.4.3 |
| 714 | ILND's 14 days attributed as a time, not quoted; [S1] lines 172-174 | words §2.4.4; cost 7 |
| 715 | eDB sentences reworded; clerk pointers as statements; [S9] pp. 3 and 7 | R-IMP; 4b-R6 test; words §2.4.5 |
| 716 | the holiday words "Monday through Friday, excluding federal holidays."; "(Room 710)" cut; the mailing block is [S1]'s eDB payment block, in the fee section; Rockford's building name left out | I19 (5), (7); cost 9 |
| 717 | the split, "unchanged by Dec 1" and the case number are not said; methods per counsel's default; [S13] not cited | I19 (2); costs 2, 23 |
| 722 | the dismissal sentence and "bring photo ID" are not said; [S9] p.10 | I19 (6); cost 16 |
| 723 | [S9] pp. 10-11; the expense records left out; no "each trustee posts" | cost 10; words §2.5.2 |
| 724 | Form 423 is replaced by Rule 1007(b)(7); Rule 5009(b)'s notice added with no count; [S22] and [S23] retired | cost 6 |
| 726 | the fee comes from `AmendmentFeeSchedule`; LR 1009-1(C)'s scope as the rule gives it | I10; cost 17 |
| 727 | `PLANS_EFFECTS_HELP` reused; no Rockford number | cost 11; DIG-548 |
| 731 | [S3] and [S4] titles corrected; S24-S30 added; S13, S22 and S23 reserved; the test pins both directions; all 27 listed on both views | words §3; R-15; R-OP-d |
| 735 | "no imperative of DigniFi's own"; a clerk pointer is a statement | R-IMP |
| 739 | editions come from `FORM_REVISIONS` (20 keys) plus `GUIDE_REVISION_LIST_OF_CREDITORS`, not "each schema's `template_version` label" | words §1.2; R-11 |
| 740 | superseded: Schedule C is on 12/26 since 4i-c | 4i-c; words §2.0 |
| 185, 187 | "says to check it" reads as the clerk pointer; the guide's first paragraph states S:691's count-back sentence, not `AFFAIRS_COUNT_BACK` | R-IMP; cost 4 |
| 816 | DIG-288 is built | I19 (3) |
| 844 (R19) | met by `GUIDE_SIGNING_BLANKS`, with no new plumbing | I19 (4) |
| 1356 (P12) | 103B Part 5 joined `SIGNING_LINES` in 4i-iii, with DIG-574's guard | R-12; R-13 |

The block also records, from the ledger: the dashboard's refused-read rule (I20, with PL-16's session read and its hiding while that read is out or if it fails, and PL-17's refused first load, which shows no guide), the untagged sentences shipped as approved (R-OP-a, true against I21's `GUIDE_INTRO`) and `GUIDE_SIGNING_PAGE_8`'s place (R-OP-b).

## CLAUDE.md sections Task 12 writes

Each anchor re-grepped by its quoted words (line numbers at 636dd23); every other sentence stays.

- **"Dated tables and the fill date" (`:38`)** gains the amendment-fee run: `AmendmentFeeSchedule` (`apps/districts/models.py`), national and unencrypted, from districts `0014` (by hand) and `0015` (data); $34 effective 2023-12-01 through 2026-11-30 and $38 from 2026-12-01, open-ended, `source_url` the court's fee schedule page; `amendment_fee_in_force(on=None)` (`apps/districts/amendment_fee.py`, `AMENDMENT_FEE_TABLE`) raises `in_force`'s own `NoTableInForce` with no sentence of its own; `amendment_fee_reply` gives null; the root fixture `amendment_fees`; read only by the guide's carrier.
- **"GenerateAll vs single" (`:39`):** the packet reply's key list gains `guide` (`{fee, amendment_fee, division}`, from `guide_facts`).
- **"Form 108's choices" (`:82`):** "(§ 362(h) and § 521(a)(6) are 4i-iii's guide's, E3)" becomes "(§ 362(h) and § 521(a)(6) show, whole, in the signing and filing guide's Form 108 bullet, E3)".
- **A new gotcha bullet, "The signing and filing guide",** after "Form 107's step 11": where it renders (Review, closed, after step 12's questions; the dashboard after the cards, on `!isLoading && forms.length > 0 && guide !== undefined`), and that every packet read sets its state, Generate All's inline reload included: a reply its own facts and list, a refusal a session read's facts (`api.intake.getSession`, never the context's `loadSession`, whose `setSession` would rerun `loadForms`) with the conditional forms named by rule (`packet={null}`), the reply that lands last winning (`guideReads`, the session read's `catch` only logging), and no guide while that read is out or if it fails (I20, PL-16), none while `isLoading` is true (the loading text replaces the cards and the guide on every `loadForms` run; Generate All's inline reload never sets it), and none on a refused first load, whose `Promise.all` keeps no forms list (PL-17); I9's rule (`GUIDE_WHEN_IN_PACKET` on Review, the packet's list on the dashboard, no packet read before Complete); the carrier on `IntakeSessionSerializer` (every session reply, so two small indexed reads each) and the packet reply; the sources record, `GUIDE_SOURCES_READ_ON` set only by a full re-read in its own commit, and all 27 sources on both views; `GUIDE_CITES` (60 keys, from W's Source cells, R-OP-a); R-IMP and `upl-guide-copy.test.ts`'s checker; the C-36 and C-46 marks; the E2E locators (`filingGuide()`, `openFilingGuide()`).
- **The File Map** gains `apps/districts/amendment_fee.py` and `apps/intake/filing_guide.py` under Backend apps, `AmendmentFeeSchedule` in districts' models line, and `src/components/guide/` (`FilingGuide.tsx`, `guideSources.ts`, `guideSourcesReadOn.ts`, `guideForms.ts`) under Frontend.

## Owner-visible costs

1. **W§6's 23 costs (numbered 1-23 there) stand as I19 approved them**, each reversible as W§6 says; the PR body lists them by W§6's numbers and words. None of the 23 changes; items 2 to 4 below add costs 24 to 31 beside them (24 now the record of I20's reversal, carrying the cost of PL-16's hiding on a failed session read, so nothing is renumbered; 31 is PL-17's).
2. **Added by the design (D§8):**
   - **24 (was R-OP-c; reversed by I20, 2026-12-08).** Kept as a record. The dashboard now shows the guide after a refused packet read that follows a load which filled the forms list (Generate All's reload, a Download's or a Mark as Filed's packet read), as W§0 says, with its figures from a session read and its conditional forms named by rule (Task 11). What is left is the owner's instruction given with I20, a plan ruling (PL-16): if that session read fails, the dashboard shows no guide until a later read succeeds; Review still shows it. Reverse: as PL-16 says, render it by rule with `facts={null}` (no new words). The guide also hides while that session read is out (PL-16's own ruling, whose cost and reversal PL-16 states), with the cards while `isLoading` is true (PL-16), and on a refused first load (PL-17, cost 31).
   - **25.** One read date beside every source (R-DATES). Reverse: none under R-DATES.
   - **26.** The `UPL_COMPLIANCE.md` note is wording outside W, approved at PR review under §XII. Reverse: drop it and leave "(none is shown yet)" false.
   - **27.** On Review the two figures come from the session read made when the wizard opened, so a row that changes at midnight on December 1 during a visit shows the old figure until a reload. Reverse: take `guide` from each session reply, at two reads per save.
   - **28 (= R-OP-d).** The footer lists all 27 sources on every view, so a pay-in-full dashboard lists [S15] and [S29] and a packet with no Form 108 lists [S25]. Reverse: derive the footer from the tags the view rendered, each source keeping its number.
3. **The controller's other two rulings:**
   - **29 (R-OP-a).** R-OP-a stands, and under I21's wording it is true: `GUIDE_INTRO` now says "Most facts give the number of their source, listed at the end.", and `GUIDE_SIGNING_DATE`, `GUIDE_SIGNING_LINE_15` and `GUIDE_SIGNING_NONE` (and `GUIDE_FORM_108_DIFFER`, `GUIDE_REVISION_LIST_OF_CREDITORS`, `GUIDE_COUNT_BACK`, and `GUIDE_FEE_NONE`, PL-11) carry no tag, as their approved Source cells give none. Reverse: D's option (i), `GUIDE_FROM_THE_FORM` after the three template sentences and `GUIDE_FORM_108_DIFFER` tagged [S8, S1] (no new words; three label uses and one tag); and `GUIDE_FEE_NONE` tagged [S12] (one tag).
   - **30 (R-OP-b).** `GUIDE_SIGNING_PAGE_8` sits in page 8's sub-row, not after line 15 as W's order line reads. Reverse: move the sentence within Signing and change Task 8's one pin.
4. **The plan's own ruling, from the I20 check:**
   - **31 (PL-17, first-load refusal shows no guide).** On a first load whose packet read is refused, the dashboard shows no cards and no guide, as it shows no cards today, so during a refused-read window, such as April 2027 before the next median table is loaded, a fresh dashboard load shows neither, though Review still shows the guide. Reverse: PL-17's option (b), reading the forms list so it survives a packet refusal and gating the guide on a separate "holds a generated row" flag, which changes the dashboard's existing first-load behaviour (no new words).

## Plane follow-ups (the controller files these, after the PR opens)

Comments, verbatim (D§12 T9):
- **DIG-288:** "Built in 4i-iii: `GUIDE_PAY_ADVICES` states Rule 1007(b)(1)(E) and § 521(a)(1)(B)(iv), attributed (C-36). Done on merge."
- **DIG-259:** "4i-iii's guide states § 109(h)'s requirement (attributed, with its exceptions) and links the U.S. Trustee Program's list and the court's packet list. The certificate upload and the 180-day check remain open here."
- **DIG-548:** "4i-iii's guide ends with `PLANS_EFFECTS_HELP` unchanged; no Rockford number and no Prairie State number. The question stays counsel's (C-36)."
- **DIG-550:** "Built in 4i-iii: § 362(h) and § 521(a)(6) (its closing paragraph included, I19 8 (b)) shown whole in collapsed panels in the Form 108 bullet, from Cornell LII (I10, not uscode.house.gov), pinned word for word. Done on merge."
- **DIG-551:** "Built in 4i-iii: Form 108's deadline in the form's and § 521(a)(2)(A)'s words; the copies (Rule 1007(b)(2)(B)); the 14-day difference named, neither chosen; § 521(a)(2)(B). Done on merge."
- **DIG-574:** "Built in 4i-iii: two non-slow guards in `test_signing_lines.py` read the raw field index for signature and sign-date rows. Done on merge."
- **DIG-597:** "Built in 4i-iii: `SIGNING_LINES['form_103b']` (Part 5). Done on merge."
- **DIG-607:** "4i-iii's guide works under R-IMP; the two notices are unchanged and I19 (10) holds until they are reworded."

After the owner merges: DIG-288, DIG-550, DIG-551, DIG-574 and DIG-597 to Done; DIG-259, DIG-548 and DIG-607 stay open. Three new tickets, each after a search finds none: a scheduled checker of the guide's links; the dashboard's hard-coded texts (its subtitle, "Finish your intake", `TABLE_NOTICE_NEW_FIGURES`); and, for the owner, the Supp's quotes in two name families (`FORM_122A1_SUPP_INSTRUCTION` beside `FORM_122A1SUPP_*`, each guard naming the other since Task 5), since a rename changes an approved name.

## The PR body

It carries (D§13): what the guide is and where it shows, and the amendment-fee table, the carrier, 20 editions, 103B's signing lines and DIG-574's guard; the re-read (`GUIDE_SOURCES_READ_ON`'s date, the 27 sources, how they were read, any correction, and any owner ruling on a stop); the owner decisions applied (I19 and its ten points, I20, I21, I9, I10, I14 (8) and (12)) and the controller's (R-IMP, R-DATES, R-OP-a, R-OP-b and R-OP-d; R-OP-c replaced by I20); the owner-visible costs above, cost 24 as the record of I20's reversal, with the cost of PL-16's hiding on a failed session read, and cost 31 (PL-17); the `UPL_COMPLIANCE.md` note for approval (§XII); deployment (nothing deployed or pushed to `prod`, written from Task 12 Step 0's `ls-tree origin/prod`: prod = main = `9bb9917f`, districts migrations through `0003`); for counsel, C-36 on 98 constants and every statute and court quote, C-46 on the four Form 101A constants, and W§5's restyled phrases; the counts (backend passed and skipped against the computed figures, vitest, Postgres 75, tier 2 2333 unchanged, E2E with DIG-523 the known red); the Plane comments and the new tickets. It ends with the footer the controller's session attribution reminder gives for PR bodies (D§13: "the robot line and session link"; PL-14), written from that reminder, never copied from this plan. Commits carry no agent trailer (Rule 14).

## Out of scope

- Any intake migration; any schema, binding, form type or `step2_verification.json` change.
- Any change to a shipped sentence, `ReviewQuestions`' counseling panel (cost 22), `WhatDoesThisMean` or `MEANS_PAIR_NOTICE` and `MEANS_SUPP_PAIR_NOTICE` (DIG-607).
- The dashboard's hard-coded subtitle, "Finish your intake", `TABLE_NOTICE_NEW_FIGURES` and the Discharge Summary.
- A certificate upload and a 180-day check (DIG-259); Form 101 page 7's and page 8's sentences (I19 (1)); the fee split (I19 (2)); the dismissal sentence (I19 (6)); a Part 7 declaration quote (I19 (8)).
- A scheduled link checker (a Plane ticket); any counsel ruling.
- DESIGN.md.
- Any deploy of prod.

<!-- prettier-ignore-end -->
