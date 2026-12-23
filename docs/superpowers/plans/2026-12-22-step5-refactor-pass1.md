# Step 5 Refactor, Pass 1 (Dead Code): Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Delete every dead name, file and dependency that design 8.1 and Appendix A find in the backend (with the generator tools) and in the frontend (with E2E). This takes two PRs that change no function, a check that nothing dead is left (S2), and a docs PR that applies every stale CLAUDE.md line from the CI batch, the pilot and pass 1.

**Architecture:**

- The coordinator re-checks both units at their base commit and cuts each unit's branch and worktree on the external drive.
- One workflow runs two agents at once, one per unit, each from its brief (Template 1). Each agent deletes its unit's items, runs the quick local gates, commits, pushes and opens a draft PR against develop.
- The proof compares each PR's CI run with develop's run on the commit the PR's run merged into:
  - every test keeps its outcome, except exactly the tests this plan's dry run removed;
  - coverage changes only on the lines the PR's diff removes, plus the few live lines the dry run found that only deleted tests covered.
- Each PR gets three reviews, and the owner merges each.
- A fresh finder run on the merged develop checks that nothing dead is left (S2). A docs PR records the pass.

**Tech Stack:**

- Claude Code workflows; git worktrees; uv with Python 3.11.
- pytest 8.3.3 with pytest-django 4.9.0, pytest-xdist 3.9.0 and pytest-cov 4.1.0.
- ruff 0.8.5 and pre-commit through uvx.
- npm, vitest 4.0.18, TypeScript 5.9.3, Playwright's test lister, knip, and vulture through uvx.
- gh; agy; Serena.
- From the shared tools repo: `junit-compare` (with `--expect-removed`), `coverage-diff-check` (with `--expect`) and `django-url-list` (every resolved URL pattern and its name, sorted, with no database access and no .pyc writes).

**Spec:** `docs/superpowers/specs/2026-12-22-step5-refactor-design.md`: sections 7.3, 8.1, 9 and 10 (S2), with sections 5 and 6, R1 to R3 and R5 to R8, and Appendix A.

## Global Constraints

**The two units** (7.3). Line numbers are at f404b849.

- The backend unit, DIG-662:
  - branch `refactor/pass1-backend-dead-code`;
  - it changes files under backend/ and data/forms/field_index/tools/ only;
  - its items are Table B (The items, below).
- The frontend unit, DIG-663:
  - branch `refactor/pass1-frontend-dead-code`;
  - it changes files under frontend/ only (src, e2e, package.json, package-lock.json);
  - its items are Table F.
- The two touch disjoint files, so they can merge in either order (9.7).
- Neither edits CLAUDE.md, docs/, .github/, a migration, a generated file or a repository-root file.
- A unit's diff is exactly its table, plus what the table's changes strand: an import, a blank line, an emptied `__all__`, or a line pre-commit's black or prettier rewraps.

**Function stays the same** (section 5). Every surviving test keeps its ID, its outcome and its assertions, except where a table row applies R2 (follow a rename, move or deletion) or R3 (delete a deleted name's test or entry, or move a sample value inline). The tests that disappear are exactly the dry run's lists:

- the backend's, in `$PROOF/expected-removed-backend.txt` (20 cases);
- the frontend's, in `$PROOF/expected-removed-frontend.txt` (26 tests).

**Placeholders.** The repository is public, so this plan, commits, PR bodies and comments name no drive, local path, machine or person. The coordinator fills these in at run time, as absolute paths, outside the repository:

- `$COORD`: the coordinator's worktree, .claude/worktrees/step5-pass1, on feat/step5-pass1.
- `$EXT`: the folder that holds agent worktrees on the external drive the owner chose (9.2). Never use the owner's other external drive.
- `$BUNIT`: `$EXT/pass1-backend`. `$FUNIT`: `$EXT/pass1-frontend`. `$DEPS`: `$EXT/.deps`.
- `$PY`: the shared backend interpreter, `$DEPS/backend-venv/bin/python` (9.10, P4).
- `$PROOF`: `$HOME/.cache/dignifi-step5-pass1-proof`: the evidence, the briefs, the dry run, the expected sets, reports, CI downloads and compare reports.
- `$JC`, `$CDC` and `$URLS`: the paths to `junit-compare`, `coverage-diff-check` and `django-url-list`. Run `$URLS` only under `$PY` (`"$PY" "$URLS" --settings config.settings.test`): the machine's bare python3 has a different Django.
- `$BASE`: the commit both units' branches are cut from (Task 1; f404b849 when this plan was written).
- `$BHEAD` and `$FHEAD`: the units' head commits. `$BPR` and `$FPR`: their PR numbers.

**The leak check.** Run it on everything before it is published: a commit message, a PR title or body, the diff a push publishes, a squash message. `/usr/bin/grep -n -i -F -f "$PROOF/leak-patterns.txt" <files>` must print nothing. The patterns file is outside the repository, and this plan never holds its values. One known false match: matched without case, the home-folder pattern also hits the path of the backend's `users` app and its `users` route, so the dry run's backend diff gives 4 hits, all of them those, and its frontend diff none. On a unit's diff the check must print exactly those lines.

**Local runs.** Local runs are native: never compose and never a local E2E.

- Read the 1-minute load first (`sysctl -n vm.loadavg`). Above 10, use `-n 2` for pytest and `--maxWorkers=2` for vitest. Run tests under `nice -n 10`. An agent's gate 2 has its own rule (Template 1).
- A shell call ends at 10 minutes. The coordinator runs anything longer in the background (`run_in_background`), writing to a log that ends with an exit line.

**Git and pre-commit.**

- Git goes through `/opt/local/bin/git`, one git command per call, each prefixed by `cd <worktree> &&`. Never `git -C` on the shared checkout.
- Stage files by name. Serena keeps an untracked, unignored backend/.serena folder in `$COORD`, so a broad `git add` there would commit it.
- Before each commit: `PRE_COMMIT_HOME="$PROOF/pre-commit" uvx pre-commit run --files <each changed file that still exists>`, then `git commit --no-verify`.
- No agent attribution trailer or footer in a commit message, a squash commit's included (9.6).
- Never force-push or amend a pushed commit. Never push to develop, main or prod.
- Merge only on the owner's explicit word for that PR (9.7).
- Compare files with `/usr/bin/diff` or `/usr/bin/cmp`: a command hook rewrites a bare `diff`, and the rewritten one has reported two different files as identical (9.10, P5).

**The PRs and Plane.**

- Each unit's PR opens as a draft against develop, so the paid review workflow skips it until Task 5 marks it ready. That happens once per PR, after its last push. Before any later push, run `gh pr ready --undo`.
- In Plane, pass 1 is DIG-662 (backend PR) and DIG-663 (frontend PR), children of DIG-655.
- The backend PR also closes DIG-39 (9.9).
- Comments are fine; a state change waits for the owner's word.

**What the owner approves with this plan.**

- The coordinator creates the two unit worktrees and branches on the external drive, and removes them when done.
- If an agent is refused a push or `gh pr create`, the coordinator runs them from that unit's worktree.
- The coordinator marks each PR ready once and runs the reviews. Marking a PR ready a second time, after a fix round, needs the owner's yes, since each ready starts a paid review run.
- The docs PR (Task 6).

Not approved here, so the coordinator stops and asks first:

- a settings change outside R6's two `INSTALLED_APPS` lines and commented-out code;
- a force-push (a rebase, Task 5);
- each merge;
- a second ready;
- a Plane state change;
- any stray file from the Rulings' "Asked" list, unless the owner has answered.

**Precondition.**

- The owner approved this plan, and it is committed and pushed on feat/step5-pass1.
- Develop's latest push run is green (R8). Run 51175873760 on f404b849 was, with all 8 jobs.

## Rulings

- **The items, after the rerun at f404b849** (8.1). One workflow reran the finder and the skeptic over four areas at the plan's base: intake, forms, the rest of the backend (with config, the requirements and the generator tools), and the frontend (with E2E and package.json). One more agent then checked across the areas.
  - The finders started from Appendix A, `uvx vulture backend/apps backend/config data/forms/field_index/tools --min-confidence 60 --exclude '*/migrations/*'` (718 candidates) and knip (default and `--production`).
  - The coordinator then checked every backend item with Serena (9.5). It agreed with every verdict.
  - Result: 80 items went into the dry run. The rulings below take one out and add six, and the coordinator applied all seven changes to the dry run's commits and checked them (Rulings: The dry run).
    - The backend unit takes 45 rows: intake 14, forms 3, the rest 28. These include the two the skeptic added (the schemas package's `PayStubExtraction` re-export, and `D = Decimal` in two eligibility test files) and three rows of test shorthands, intake-16 to intake-18. `LINE_WIDTH` (forms-1) left it (Rulings: aliases).
    - The frontend unit takes 37, plus three comment rows, fe-39 to fe-41.
  - Every Appendix A pass 1 item is among them, apart from the survivors below.
- **Four test constants are live, read by a string.** `SPOUSE_ENTRY_UNANSWERED`, `SPOUSE_CURRENT_NOT_GIVEN`, `SPOUSE_ASSISTANCE_UNANSWERED` and `SPOUSE_CASH_AMOUNT_MISSING` (`apps/intake/tests/test_completion.py`) each have no word-match reader. But `test_complete_names_each_spouse_gap_in_the_spouses_words` reads them through `globals()["SPOUSE_" + name]`, over `NEW_INCOME_GAPS`. Both the finder and the skeptic called them dead. They stay, and Task 1 Step 3 searches every unit file for such lookups. Cost if wrong: none; they are read.
- **An alias goes when nothing reads it, or only tests do; one that production code reads stays, for pass 2.** 8.1 counts "an alias of a live name, even one a test reads" as dead, and gives the reason: "that test can follow to the live name (R2)". R2 lets a test follow. Nothing in the design lets live code follow, and changing a live function belongs to pass 2 (8.2), as the providers' branches below do. So:
  - **These go, their test readers following to the live name (R2):**
    - the re-exports: the 14 `WAIVER_GAP_*` names in apps/forms/registry.py, which only test_form_103b_payment_lines.py reads, now from apps.intake.fee_gaps; the schemas package's `BaseExtractionSchema` and `PayStubExtraction`, which only test_schemas.py imports through the package; the providers package's `BaseOCRProvider`, which nothing imports;
    - the affairs records' class aliases (intake-2 to intake-4);
    - `L25_ROW` (test_form_107_prints.py:121);
    - `D = Decimal` in test_means_cells.py (`D(` on 7 lines), test_means_case_files.py (6) and test_means_lines.py (247). Each `D(` becomes `Decimal(`, and pre-commit's black rewraps the lines that grow too long;
    - four test shorthands the rerun left for the coordinator: `LIMITS` and `LABELS` (test_schedule_i_gaps.py:78–79, for `ScheduleIAnswers.TEXT_LIMITS` and `TEXT_LABELS`), `LIST_CELLS` (test_affairs_part_2_gaps.py:38, for `PropertyAffairsAnswers.LIST_CELLS`) and `DEDUCTION_FIELDS` (test_seed_demo_data.py:89, for `IncomeInfo.DEDUCTION_FIELDS`). None of the three files is protected (8.3).
  - **These stay, because live code reads them (pass 2):** `LINE_WIDTH` (apps/forms/services/sheets.py:53, read by `fits_line_column` and `sheet_spec`), `GATE` (apps/intake/completion.py:55, read in that file and by fee_gaps.py), `_CHOSEN_INTENTIONS` (apps/intake/intentions.py:51), `DETAIL_LANDLORD` and `CELL_LABELS` (apps/intake/petition.py) and `ExecutoryContract.LEASE_KINDS` (read by serializers.py).
  - **These stay, because their test file is protected (8.1's exception for a protected-purpose file's own aliases):** `db_test = pytest.mark.django_db` (test_polish_checks.py, which checks that the filer's identifiers never go out) and `ROOT = settings.BASE_DIR` (test_step_12_counsel_marks.py, which pins the counsel marks on drafted wording).
  - **`filer_session` stays** (apps/intake/tests/conftest.py:28). It is a fixture, which pytest finds by parameter name, a framework route (section 6), and three test files define their own `filer_session` in its place. Pass 3 decides whether the tests take `filer` directly.
  - Cost if wrong: if the owner reads 8.1's alias clause as covering live readers too, `LINE_WIDTH`, `GATE` and `_CHOSEN_INTENTIONS` join a later PR; no expected set changes either way, since no test disappears.
- **The providers' non-JSON branches stay, for pass 2.** `classify` was the only caller that passed `json_mode=False`. With it gone, the branches for that case in openai_provider.py and gemini.py can't run. They are not a dead name under 8.1, though: `extract` still passes `json_mode`, so taking them out simplifies a live function (8.2).
  - One line loses its only test: gemini.py's `return None` in `_config` (line 48 at f404b849, line 43 after the deletions). It is the one line expected-cov.txt lists. openai_provider.py's false path of `if json_mode:` has no statement of its own, so line coverage can't see it.
  - Pass 2's documents work takes the parameter. Cost if wrong: none; pass 2 removes them.
- **`meansTestResult` stays, as a pin** (section 6). Only IntakeContext.test.tsx reads it, and that test uses it to pin the live `calculateMeansTest`.
- **The copy tests' generated tests go with their constants** (8.1, R3).
  - reading-level.test.ts makes one test per export of copy.ts and upl.ts that it scores. So 14 of its tests go, one for each deleted constant it scored: `AUTH_LOGIN_SUBTITLE`, `AUTH_REGISTER_SUBTITLE`, `DASHBOARD_EMPTY`, `ERROR_NETWORK`, `ERROR_SESSION_EXPIRED`, the six `LANDING_*` sentences, `WIZARD_HELP_TEXT`, `WIZARD_SUBTITLE` and upl.ts's `UPL_GENERAL_DISCLAIMER`.
  - upl-means-test-copy.test.ts names `MEANS_PAGE_LOADING` and `MEANS_TEST_CALCULATING` in its lists. Their entries, and the tests those entries generate, go. That test is protected (8.3), and answer 2 allows exactly this.
  - frame.test.tsx loses `FramingLine`'s and `SectionIntro`'s tests, and its accessibility test keeps rendering the two live components.
  - expected-removed-frontend.txt names every test that goes.
- **Dependencies** (8.1, 9.10 P4).
  - factory-boy leaves requirements/test.txt. P4 says "A unit that changes the requirements gets its own" interpreter, "since 8.1 drops a dependency only after a fresh install without it passes." The backend unit's own interpreter is the one the coordinator builds from the unit's requirements file in Task 3 Step 7, after the push and before the PR is marked ready; CI's fresh install is the second. The agent's gates use the shared one, which still holds factory-boy, so they can't show that nothing needs it; the fresh run and CI's install are what show it, and the PR is not marked ready until both pass. This reads P4 as satisfied by an interpreter built after the push rather than one the agent works in, which the design's text does not say; the owner may overturn it. Cost if wrong: a test that imports factory-boy reaches a pushed draft PR, and the fresh run or CI stops it before ready, costing a fix round.
  - axe-core leaves package.json's devDependencies. vitest-axe still installs it, so its package entry in the lockfile may stay. The agent's fresh `npm ci`, `npm run build` and the gates, then CI, prove the removal.
- **The scaffolds and urlconf includes change no route and no migration.**
  - The two apps have no models or migrations.
  - The eligibility and districts urlconfs hold no pattern, so removing their includes leaves the resolved URL list unchanged. The backend brief's gate 7 compares the list.
  - `makemigrations --check` stays clean (gate 6).
  - apps/audit/middleware.py's `/api/eligibility/` string stays (8.1).
- **The two units stay apart.** The cross-area check found no file both units edit.
  - 37 backend test files read frontend files by path (the frontend copies, `test_rule_fixes.py` and others). None reads a name the frontend unit deletes: they read by name, by prefix (`DEBT_GAP_`, `MEANS_GAP_`, `AFFAIRS_` and others), or by the line above a named constant.
  - The frontend brief's gate 7 runs those 37 files against the frontend unit's tree.
  - test_means_case_files.py is both one of the 37 and a backend row, `D = Decimal`. The backend unit changes it, and the frontend unit only runs it.
  - Five of the 37 are files the backend unit changes (test_means_case_files.py, test_form_103b_payment_lines.py, test_form_107_prints.py, test_affairs_frontend_copy.py and test_seed_demo_data.py), and two of those read a frontend file the frontend unit changes: test_affairs_frontend_copy.py (intake-4) reads copy.ts, and test_seed_demo_data.py (intake-18) reads e2e/pages/wizard.page.ts. So the two units are disjoint in what they edit, not in what they read. Task 3 Step 7 runs the 37 files on both units' changes together, before either PR is ready, and that run is what lets the second merge go without a new proof (9.7). On the dry run's two commits together it passed 1,411 of 1,411, as on the frontend unit alone. The design asks for a rebase and a new proof when what a PR reads has moved (9.7); this reads the combined run as that proof, and the owner may overturn it. Develop's run after the second merge checks them again.
- **The dry run** (at f404b849, in throwaway worktrees, nothing pushed). Two agents applied every row of Tables B and F, ran every gate and committed locally. The backend agent also ran the whole backend suite with coverage, at the base and on its candidate. Its diffs, stat files, reports and logs are in `$PROOF/dryrun/backend/` and `$PROOF/dryrun/frontend/`, and the real units must match them (Task 3 Step 6).
  - **Backend:** 63 files, +316/−1012. The coordinator then reverted sheets.py (`LINE_WIDTH` stays) and applied the four test shorthands, giving 65 files, +340/−1026, and reran the whole suite on that tree (below). The agent's gates passed, on its 15 touched test files before the shorthands joined:
    - those tests: 764 passed and 1 skipped, in 1,031 s at `-n 2` and a load near 158;
    - `manage.py check`, `makemigrations --check` and the URL list (114 lines, unchanged);
    - ruff check;
    - the generator, which left the tree unchanged;
    - a fresh interpreter without factory-boy, with the same 764 passed.
  - **The 18 touched test files of the final tables**, counted by file from the whole-suite runs' junit files: 1,011 passed and 1 skipped at the base, 991 passed and 1 skipped on the candidate. All 20 expected removals are in them. These are backend gate 1's expected summaries.
  - **The whole backend suite:**
    - The final candidate (65 files): 15,449 passed and 84 skipped, in 52 min at `-n 4` and loads from 6 to 40. The first candidate (63 files) gave the same.
    - The base: 15,468 passed, 84 skipped and 1 failed. The failure, `test_tesseract_reads_a_rendered_synthetic_bill`, came at a load of 158; the test passed when rerun alone, and passed in develop's CI run.
  - **CI's develop run 51175873760 against the final candidate:**
    - junit-compare with `--expect-removed` exits 0: 15,553 tests against 15,533, all 20 listed tests gone, and nothing else differs, skip reasons included.
    - coverage-diff-check with `--expect` exits 0, with its one expected line (gemini.py's `return None`, base line 48, new line 43).
    - So the local suite reproduces CI's tests and coverage (CI has Tesseract and a JRE, and so does this machine), and Task 4 needs no allowance for tests that skip only locally.
    - The local base and candidate differ in three more coverage lines. All three come from the base's Tesseract failure: the test's own lines 39–40, and one line of `documents/services/local_reader/__init__.py`. They are not expected against CI. `$PROOF/expected-cov-local-base.txt` keeps all four.
  - **Frontend:** 51 files, +14/−598; 54 files, +15/−604, with the three comment edits below, which the coordinator added to the dry run's commit afterwards (prettier and eslint pass on them).
    - vitest lists 6,763 tests against 6,789: 26 gone, none new, still 111 files.
    - Lint, `tsc -b`, the build, the E2E type gate and Playwright's list (9 tests in 8 files) passed.
    - The 37 backend files that read frontend files: 1,411 passed.
    - A fresh `npm ci` after uninstalling axe-core passed.
    - The whole `npm test` was red at a load near 260: 4 timeouts, all in FormDashboard.test.tsx, which the unit doesn't touch. That file alone passed 177 of 177 at a load of 7, and upl-means-test-copy.test.ts, reading-level.test.ts and PlansStep.test.tsx passed 2,377 tests after prettier's reflow.
  - **The agents' extra edits are rows of the tables:**
    - blank lines and emptied files the deletions left;
    - black's rewraps after `D(` became `Decimal(` and after the shorthands went (black 24.10.0 at line length 100, pre-commit's, accepts all 37 modified Python files as they stand);
    - prettier's reflow of one line in plans/index.ts and two in upl-means-test-copy.test.ts;
    - the coordinator's changes: sheets.py back as it was, the four test shorthands (intake-16 to intake-18) and the three comments (fe-39 to fe-41), each checked by pre-commit, `tsc -b` and the files' own tests.
  - **S2, previewed on the candidates:**
    - vulture on the backend candidate, before and after the coordinator's changes, finds the same three new names: `DocumentType`'s `BANK_STATEMENT`, `BALANCE_SHEET` and `PROFIT_LOSS` (documents/models.py), which the deleted schemas' map named. They are choices of `DocumentType`, which three model fields use, and deleting a choice needs a migration (R6), so they stay (Survivors).
    - knip's production report (6.57.0, the same version on both trees) finds nothing new on the candidate, and 108 findings gone.
    - Each of the 82 exports and types knip still lists is used in its own file, or read by a test or E2E, or is one of the `PETITION_DETAIL_*` and `SCHEDULE_I_DETAIL_*` sentences that backend tests read by prefix.
    - Its 16 unused files are test support, which `--production` doesn't follow.
  - **Time:** about 3.4 hours. The machine's load reached 285.
- **A comment outside the tests that names a deleted name loses the mention** (one rule for br-27 and the comments the agents flagged). If the comment exists only to explain that name, it goes.
  - br-27: means_inputs.py's counsel C-22 comment drops ", as count_exemptions does".
  - FilingFeeStep.tsx:116–117 and ExemptionsStep.tsx:114–115 explain only why the step doesn't use the deleted `filing-fee-page` class, so both comments go. MeansTestStep.tsx:63–64 becomes `// \`means-test-page\` keeps the 44px boxes.`, its one live sentence. These are Table F's rows fe-39 to fe-41.
  - Cost if wrong: three comments. Nothing runs differently.
- **What the agents flagged and this pass leaves.**
  - config/settings/base.py's `# Create logs directory` sits above `LOGS_DIR`, and nothing there creates the folder since br-7's commented-out `mkdir` goes. It names no deleted name, and R6 allows only the `INSTALLED_APPS` lines and commented-out code in settings, so it stays for pass 2.
  - ExemptionsStep.test.tsx:164 and FilingFeeStep.test.tsx:620 assert that no element carries `.filing-fee-page`. That stays true, and R1 keeps a code PR's hands off a live test, so pass 3 decides whether they still say anything.
  - Test titles that count the deleted things stay: "with the four together" in frame.test.tsx, "keeps the two sentences that were already there" in upl-means-test-copy.test.ts, and test_household_counts.py's "line 5" test name and docstring. So does reading-level.test.ts:87's comment naming `STEP_LABELS`. A renamed title is one test removed and another added, so pass 3 takes them.
  - Once their entries go, prettier collapses two `NAMES.filter(...)` calls in upl-means-test-copy.test.ts, a protected file (8.3). It changes line breaks only, in lines R3 changed, and no assertion, so answer 2 covers it.
  - The item list's text for br-21 and br-22 (which br-new-1 supersedes, so `schemas/__init__.py` keeps only its docstring) and for br-new-2 ("no edit by default", against its IN ruling) differs from these rulings. The tables follow the rulings and the dry run's diff.
  - Cost if wrong: each is a comment or a title. Nothing runs differently.
- **The proof's shape.** A dead-code PR removes tests, so the pilot's "the same tests and outcomes" can't hold. Each expected set comes from the dry run and is fixed before the agents run:
  - **Backend tests:** junit-compare's `--expect-removed` lets the PR's run differ from develop's only by losing exactly the listed cases.
  - **Backend coverage:** coverage-diff-check maps every line through the PR's diff. It allows a coverage change only on a line the diff removes or adds, or on a line in `--expect`. The dry run found one such line, the live line only deleted tests covered.
  - **Frontend:** CI uploads no frontend JUnit file, so the coordinator compares vitest's own test list before and after (Task 3 Step 7), and CI's counts must fall by exactly the expected number (Task 4 Step 6).
  - Cost if wrong: a wrong expected set stops a proof, which then gets read; it can't pass a real change.
- **The driver is one workflow with two agents** (9.10, P2; 9.4). The units share nothing, so their agents run at once, each from its own brief. A fix is a new one-agent workflow with a fix brief, in the same worktree.
- **Asked, not decided: files outside Appendix A and outside both units' lists.** The cross-area check found these, each referenced nowhere:
  - backend/manage_wrapper.py (a hand-run "makemigrations without a database" script);
  - scripts/setup-global-precommit.sh and scripts/setup-linting.sh;
  - the repository root's package-lock.json, a stub with an empty `packages`;
  - frontend/public/vite.svg (a served URL);
  - two file names in backend/conftest.py's `collect_ignore`, which no longer exist.
  - The handover asks the owner. Until he answers, they stay, and S2 counts them as asked, not new.
- **Left for pass 2.** The providers' `json_mode` branches; DIG-536's second item (narrowing a widened E2E type, which deletes no name); DIG-661 (`/simplify`'s cross-file findings from the pilot).
- **Stale lines for the docs PR** (9.8).
  - The CI batch's five, from PR #84:
    - CLAUDE.md's Quick Commands line for the full backend run, which CI now also runs with `-n auto --dist load`;
    - "Saves lock the session"'s "CI runs it in the backend job against its Postgres service", now the Backend Postgres Tests job;
    - "The reader chain"'s "CI's backend job install `tesseract-ocr`", now Backend Tests alone;
    - the Infra line for ci.yml, which now has Backend Postgres Tests and Frontend Type Check, with E2E waiting for both;
    - backend/config/settings/test_postgres.py's docstring, "against the backend job's Postgres service".
  - The pilot made none.
  - The backend unit makes five:
    - CLAUDE.md's `count_exemptions` sentence ("Each form counts the household list its own way");
    - the File Map's household.py line, "the relationship words and the four counts", which become three;
    - "`classify()` still takes bytes" ("`extract()` takes a list of page images");
    - "this record aliases six, `YES_NO_CELLS` among them; the lines 1–12 record aliases five" ("Form 107's answers (lines 13–28)");
    - the File Map's registry line, "imports the 14 sentences that refuse 103B lines 17–19".
  - The frontend unit makes none. CLAUDE.md names none of its items.
  - Each PR body lists its own, and its reviewers may find more.
- **Tickets.** The backend PR closes DIG-39 (9.9).
  - DIG-591 and DIG-46 name the unused `LANDING_*` sentences. Deleting them is one of DIG-591's two fixes, but the landing page's own words still go unscored, so the frontend PR comments on both and closes neither.
  - DIG-647 and DIG-648 name no item.

## Review Focus

1. **A deleted name was reached by a string.** The rerun's finder and skeptic both missed four constants that `test_completion.py` reads through `globals()["SPOUSE_" + name]`, so a string route can hide.
   - Expected: junit-compare with `--expect-removed` exits 0 for the backend PR, and the frontend's test-list diff equals `expected-removed-frontend.txt`. No other test changes its outcome.
   - Checked by Task 1 Step 3, Task 3 Step 7 and Task 4 Step 5.
2. **Removing the scaffold apps or the urlconf includes changes a route, a migration or a system check.**
   - Expected: the resolved URL list at `$BHEAD` equals the list at `$BASE`, `makemigrations --check --dry-run` prints "No changes detected", and `manage.py check` prints what it printed at `$BASE`.
   - Checked by the backend brief's gates 3, 6 and 7, and Task 2 Step 4.
3. **Live code loses its only test.** Deleting the classify tests leaves the providers' non-JSON branches untested (Rulings).
   - Expected: coverage-diff-check with `--expect "$PROOF/expected-cov.txt"` exits 0, so exactly the dry run's lines go uncovered, and nothing else.
   - Checked by Task 4 Step 5.
4. **An agent writes outside its worktree, or a PR carries more than its unit or targets main.**
   - Expected: after the agents run, the coordinator's HEAD and status, and the repository's branches, stash and worktree list, are as recorded before, apart from the two units' branches and worktrees.
   - Expected: each PR has base develop and one commit whose parent is `$BASE`, and its tree hash equals the dry run's for that unit (Task 3 Step 6).
   - Checked by Task 3 Steps 4 and 6.
5. **Something local reaches the public repository.**
   - Expected: the leak check prints nothing on every commit message, squash message, PR title and body, and published diff.
   - Checked by the brief's pre-push count, Task 3 Steps 1 and 6, Task 5 Steps 6 and 8, and Task 6 Steps 3 and 4.

---

### Task 1: Re-check both units at their base and write the evidence

**Files:** Create: `$PROOF/evidence-backend.md` and `$PROOF/evidence-frontend.md`.

**Interfaces:** Produces `$BASE` and the two evidence files. Task 3's PR bodies quote them.

- [ ] **Step 1: Find the base.** Run `cd "$COORD" && /opt/local/bin/git fetch origin`, then `cd "$COORD" && /opt/local/bin/git rev-parse origin/develop`, and record the SHA in the ledger as `$BASE`.
  - Expected: `f404b849…`.
  - If it differs:
    - Merge origin/develop into feat/step5-pass1 (no rebase: the branch is pushed) and push it, so Serena reads `$BASE`'s code.
    - Write `cd "$COORD" && /opt/local/bin/git diff --stat f404b849 "$BASE"` to the ledger.
    - For every file of either table that the diff names, rerun the finder and skeptic over that file at `$BASE`, and rule again on any change.
    - Then rerun the dry run (Rulings: The dry run) for every unit with such a file, so the expected sets fit `$BASE`.
- [ ] **Step 2: Word-match each name** at `$BASE`, across every tracked file. Each row of Tables B and F names the names it deletes. For each name, run `cd "$COORD" && /opt/local/bin/git grep -n -w -e <name> "$BASE" -- . ':!docs/superpowers'`.
  - Expected: hits only in the row's own files, in the tests the row names, in CLAUDE.md lines the PR's stale list names, and in the unrelated same-named symbols the row's evidence lists.
  - A class attribute is searched by its bare name and the hits read for the class.
  - For a deleted file, search its module path both ways (`apps.content.urls` and `apps/content/urls`).
  - Record the output in the unit's evidence file.
- [ ] **Step 3: Run the string-route checks** (8.1), each at `$BASE`. Write each result to the unit's evidence file. Any hit beyond the expected ones is read before going on.
  - **Python names looked up by string.** Run `cd "$COORD" && /opt/local/bin/git grep -n -E 'globals\(\)|getattr\(|vars\(|__dict__|import_string|import_module|autodiscover|__getattr__' "$BASE" -- backend data/forms/field_index/tools`.
    - Expected, as at f404b849:
      - `test_completion.py`'s two `globals()` lookups (lines 869 and 883), which read that file's own gap sentences, the four `SPOUSE_*` constants among them (Rulings: kept);
      - backend/conftest.py's `import_module` calls, which load districts data migrations;
      - `test_form_103b_payment_lines.py`'s `getattr(registry, name)` at lines 331 and 358, which reach the 14 `WAIVER_GAP_*` re-exports. Table B's forms-4 row moves both to `apps.intake.fee_gaps` (R2).
    - The search found 271 hits at f404b849, saved as `$PROOF/string-routes-f404b849.txt`. The coordinator read each one whose object is a module or class Table B changes, and none other than the three above reaches a table's name; for instance, test_property_affairs_answers.py's `getattr` reads the three ceilings, which stay. The dry run's whole suite is the backstop for a lookup with no default, which would have raised. So at `$BASE` only the hits the saved list lacks need reading: write the search's output to `$PROOF/string-routes-base.txt` and run `/usr/bin/diff` on the two after cutting each line's commit prefix and line number (`cut -d: -f2,4-`). Expected at f404b849: no difference.
  - **The admin modules and scaffold apps, by dotted name, path and import line.** For each of `case_management`, `credit_counseling`, `content.admin`, `content.models`, `content.views`, `content.urls`, `districts.admin`, `districts.views`, `districts.urls`, `eligibility.admin`, `eligibility.views`, `eligibility.urls`, `documents.admin` and `intake.admin`:
    - run `cd "$COORD" && /opt/local/bin/git grep -n -E 'apps[./]<name with the dot as [./]>' "$BASE" -- . ':!docs/superpowers'`;
    - then, with `<mods>` the app's deleted modules (content's `admin|models|views|urls`; districts' and eligibility's `admin|views|urls`; documents' and intake's `admin`), its relative imports, `cd "$COORD" && /opt/local/bin/git grep -n -P '^\s*from \.(<mods>) import|^\s*from \. import .*\b(<mods>)\b' "$BASE" -- backend/apps/<app>`, and its absolute imports anywhere, `cd "$COORD" && /opt/local/bin/git grep -n -P 'from apps\.<app> import .*\b(<mods>)\b|import apps\.<app>\.(<mods>)\b|from apps\.<app>\.(<mods>) import' "$BASE" -- backend`. Use `-P`: this git's `-E` doesn't know `\b`, so the pattern would match nothing.
    - Expected: the scaffold apps only in config/settings/base.py's two `INSTALLED_APPS` lines; the two urlconfs only in config/urls.py's two includes; the two import searches print nothing for every app (as at f404b849).
    - `credit_counseling` as an answer key (Form 101 line 15) shows up in many files. The search for the app is `apps[./]credit_counseling`, which matches none of them.
  - **The frontend names reached through a module object.** Run `cd "$COORD" && /opt/local/bin/git grep -n -E "import \* as|Object\.(entries|keys|values)\(|import\.meta\.glob|importOriginal" "$BASE" -- frontend/src frontend/e2e`.
    - Expected: the copy tests (reading-level.test.ts and the `upl-*-copy` tests) and LastFewYears2Step.test.tsx iterate copy.ts and upl.ts; no-dead-links.test.ts reads every source file as text; IntakeWizard.test.tsx's `importOriginal` of WizardLayout supplies no `default:` key.
    - reading-level.test.ts makes one test per export it scores, so its tests for the deleted constants go (expected-removed-frontend.txt names them, R3). The upl tests that filter exports by prefix still match their approved lists: in the dry run, upl-means-test-copy.test.ts, reading-level.test.ts and PlansStep.test.tsx passed all 2,377 of their tests after prettier's reflow.
  - **MSW handlers, Playwright selectors and CSS.** Step 2's search covers them, since every tracked file is read. A CSS class built from a string: run `cd "$COORD" && /opt/local/bin/git grep -n -E "wizard-help|error-boundary-d|filing-fee-p" "$BASE" -- frontend/src`. Expected: global.css's three rules and their comments; the comments in FilingFeeStep.tsx:116, ExemptionsStep.tsx:114 and MeansTestStep.tsx:63 that name `filing-fee-page`, which Table F's fe-39 to fe-41 edit; and the assertions in ExemptionsStep.test.tsx:164 and FilingFeeStep.test.tsx:620, which stay (Rulings).
- [ ] **Step 4: Check with Serena** (9.5).
  - Activate Serena's project at `$COORD/backend`; activation takes the session id from `initial_instructions`.
  - Run `find_referencing_symbols` for each Python name of Table B in its own file, except br-5's `_PAYMENT`, which sits outside backend/ and so outside Serena's project; Step 2's search covers it.
  - Expected, as at f404b849:
    - `count_exemptions` and `DischargeabilityClassifier`: tests only.
    - `FinancialAffairsAnswers/TICK_CELLS`: test_financial_affairs_answers.py's `_every_list` only.
    - The schemas' names: the schemas package and test_schemas.py only.
    - The rest: nothing, or only the test readers their rows name (R2). The three `classify` methods also show nothing, because Serena can't type the tests' provider objects; Step 2's search finds those test calls.
  - Record the results in the backend evidence file. Serena may leave backend/.serena in `$COORD`; Task 3 Step 2 records the status after this step.
- [ ] **Step 5: Find the open tickets the PRs touch** (9.9). In Plane, list the open work items whose text names any item.
  - Expected, as at f404b849:
    - DIG-39, the classify methods: the backend PR closes it.
    - DIG-591 and DIG-46, which name the unused `LANDING_*` constants. Deleting them is one of DIG-591's two fixes, but the landing page's inline words stay unscored, so the frontend PR comments on both and closes neither.
    - DIG-536's second item (a widened E2E prefix type): pass 2, since it narrows a type and deletes no name.
    - DIG-647 and DIG-648 name no item.
  - Any other ticket that names an item goes in the brief and the PR body.

### Task 2: Make the worktrees, the dependencies and the records at the base

**Files:**

- Create: the worktrees `$BUNIT` and `$FUNIT` on their branches, `$BUNIT/backend/logs/`, `$FUNIT/backend/logs/` and `$FUNIT/frontend/node_modules` (git-ignored).
- Create: `$PROOF/urls-base.txt`, `$PROOF/check-base.txt`, `$PROOF/gates-at-base.txt` and `$PROOF/vitest-list-base.json`.

**Interfaces:** Produces the worktrees and the base records, which the briefs' expected lines quote.

- [ ] **Step 1: Make the worktrees** (9.10, P1).
  - `cd "$COORD" && /opt/local/bin/git worktree add --no-track -b refactor/pass1-backend-dead-code "$BUNIT" "$BASE"`
  - `cd "$COORD" && /opt/local/bin/git worktree add --no-track -b refactor/pass1-frontend-dead-code "$FUNIT" "$BASE"`
  - `mkdir -p "$BUNIT/backend/logs" "$FUNIT/backend/logs"`.
  - Expected: `cd "$BUNIT" && /opt/local/bin/git log -1 --format=%H` and the same in `$FUNIT` each print `$BASE`.
- [ ] **Step 2: Check the shared backend interpreter.** Run `cd "$BUNIT/backend" && . "$PROOF/env.sh" && "$PY" -c "import apps, os; print(os.path.dirname(apps.__file__))"`.
  - Expected: `$BUNIT/backend/apps`, so each run imports its own worktree's code.
  - The backend unit drops factory-boy from requirements/test.txt. CI's fresh install is the proof that nothing needs it, and Task 3 Step 7 also checks it locally in a fresh interpreter.
- [ ] **Step 3: Install the frontend's packages.** Run `cd "$FUNIT/frontend" && npm ci > "$PROOF/npm-ci.log" 2>&1; echo "exit=$?"`. Expected: `exit=0`.
- [ ] **Step 4: Record what the gates print at the base,** with a 600000 ms timeout on each call and the load read first.
  - In `$BUNIT`, still at `$BASE`, run the backend brief's gates 1, 2, 3, 4, 6 and 7 as Template 1 words them, with gate 1 on Table B's 18 touched test files and gate 2 in the background with no time limit (`-n 2` above a load of 10).
  - The URL list (`cd "$BUNIT/backend" && . "$PROOF/env.sh" && "$PY" "$URLS" --settings config.settings.test`) goes to `$PROOF/urls-base.txt` and `manage.py check`'s output to `$PROOF/check-base.txt`.
  - In `$FUNIT`, run the frontend brief's gates 1 to 7 on Table F's existing test files.
  - The frontend's test list at the base: `rm -f "$PROOF/vitest-list-base.json"`, then `cd "$FUNIT/frontend" && nice -n 10 npx vitest list --json="$PROOF/vitest-list-base.json" > "$PROOF/vitest-list-base.log" 2>&1`, in the background; `jq length "$PROOF/vitest-list-base.json"` prints 6789 at f404b849.
  - Write each gate's command and summary line to `$PROOF/gates-at-base.txt`.
  - Expected at f404b849: backend gate 1, 1,011 passed and 1 skipped (from the dry run's base run, by file); frontend gate 7, 1,411 passed (its 37 files counted the same way); the rest pass. Any failure belongs to develop, not to pass 1: stop and look.
- [ ] **Step 5: Check the expected sets fit the base.** The dry run made them at f404b849 (Rulings: The dry run). If `$BASE` is f404b849, go on; otherwise Task 1 Step 1 has rerun the dry run.
  - `wc -l < "$PROOF/expected-removed-backend.txt"` prints 20.
  - `wc -l < "$PROOF/expected-removed-frontend.txt"` prints 26.
  - `wc -l < "$PROOF/expected-cov.txt"` prints 1.

### Task 3: Two agents delete the units and open the draft PRs

**Files:**

- Create: `$PROOF/brief-backend.md` and `$PROOF/brief-frontend.md` (Template 1).
- Create: `$PROOF/commit-msg-backend.txt`, `$PROOF/commit-msg-frontend.txt`, `$PROOF/pr-body-backend.md` and `$PROOF/pr-body-frontend.md` (Template 2).
- Create: `$PROOF/coord-status.txt`, `$PROOF/repo-before.txt`, `$PROOF/repo-after.txt` and `$PROOF/agent-reports.json`.
- The agents change their units' files in `$BUNIT` and `$FUNIT`.

**Interfaces:**

- Consumes `$BASE`, `$PY`, `$PROOF/env.sh`, the leak patterns, the base records and the evidence.
- Produces `$BPR`, `$FPR`, `$BHEAD` and `$FHEAD`.
- Each agent's report schema: `status` (DONE, BLOCKED or NEEDS_CONTEXT), `commit`, `gates` (each gate's command and summary line), `pr_url`, `refused` (the steps it was refused), `extra_edits` (what the table's changes stranded, which it removed) and `notes`.

- [ ] **Step 1: Write the six files.**
  - Each brief is Template 1 with its unit's variant: the paths, the table, the tickets, and each gate's expected summary from gates-at-base.txt and the dry run. It stays in `$PROOF`, never in a repository.
  - The commit messages' subjects are the PR titles:
    - "Step 5 refactor pass 1: delete the backend's dead code (DIG-662)";
    - "Step 5 refactor pass 1: delete the frontend's dead code (DIG-663)".
  - Each body lists the deletions by group and the R2 follows, says that only the expected tests go, and carries no trailer.
  - The PR bodies are Template 2, with the evidence filled in, and their Local gates, CI proof and Reviews sections marked pending.
  - Expected: the leak check on the four message and body files prints nothing.
- [ ] **Step 2: Record the state before the agents run.**
  - Write `cd "$COORD" && /opt/local/bin/git rev-parse HEAD` in the ledger.
  - `cd "$COORD" && /opt/local/bin/git status --porcelain > "$PROOF/coord-status.txt"`. Expected: empty, or only the line for backend/.serena.
  - `cd "$COORD" && /opt/local/bin/git for-each-ref --format='%(refname) %(objectname)' refs/heads refs/stash > "$PROOF/repo-before.txt"`.
  - `cd "$COORD" && /opt/local/bin/git worktree list >> "$PROOF/repo-before.txt"`.
- [ ] **Step 3: Run the agents.** One workflow runs two agents with `parallel()`:
  - model `sonnet`;
  - labels `pass1:backend` and `pass1:frontend`;
  - the report schema above;
  - prompts that open "Read `<brief path>` first; it is your requirements."
  - Expected for each: status DONE, a commit SHA, every gate passed (or gate 2 reported as not run, under its own rule) and a PR URL.
  - Save both reports to `$PROOF/agent-reports.json`, record the workflow's wall time, and set `$BHEAD` and `$FHEAD`.
- [ ] **Step 4: Compare the state** (Review Focus 4).
  - `cd "$COORD" && /opt/local/bin/git rev-parse HEAD` prints the SHA Step 2 recorded.
  - `cd "$COORD" && /opt/local/bin/git status --porcelain` prints what coord-status.txt holds.
  - Write Step 2's last two commands to `$PROOF/repo-after.txt`, then `/usr/bin/diff "$PROOF/repo-before.txt" "$PROOF/repo-after.txt"`. Expected: only the two unit branches' lines and the two unit worktrees' lines differ, now naming `$BHEAD` and `$FHEAD`.
  - Any other difference: stop and look. A branch or stash entry another session made is not an agent's.
- [ ] **Step 5: Take over a refused step, if any,** as approved, from that unit's worktree:

  - `cd <unit worktree> && /opt/local/bin/git push -u origin <branch>`;
  - `cd <unit worktree> && gh pr create --draft --base develop --head <branch> --title "<the title>" --body-file "$PROOF/pr-body-<unit>.md"`.

  Any other failure gets a fix round: a new one-agent workflow with a fix brief, in the same worktree, adding a commit. Set `$BPR` and `$FPR` from the PR URLs.

- [ ] **Step 6: Check each commit and PR** (Review Focus 4 and 5). For each unit:
  - `cd <unit worktree> && /opt/local/bin/git status --porcelain` prints nothing.
  - `cd <unit worktree> && /opt/local/bin/git log --format='%H %P' "$BASE"..HEAD` prints one line whose second field is `$BASE`.
  - Compare the unit's change with the dry run's, line for line, since `expected-cov.txt` names gemini.py's line by number and one blank line more or less would stop the coverage proof.
    - `cd <unit worktree> && /opt/local/bin/git rev-parse 'HEAD^{tree}'`. Both commits have parent `$BASE`, so equal trees mean byte-identical changes (a patch id ignores whitespace, which matters in Python).
    - Expected at f404b849: `4f6b94c12810d42910367a7fb5094fe181bec444` (backend) and `72c7d88eda7de0327938e4941d4c67bf2976af40` (frontend), the dry run's trees with the Rulings' changes.
    - `cd <unit worktree> && /opt/local/bin/git diff "$BASE" HEAD > "$PROOF/unit-<unit>.diff"`, and the leak check on that file prints only the known false matches (Global Constraints): it is the diff the push published. The brief's step 4 counted the same before the push; this reads the lines. Any other line: stop and ask the owner, as for the commit message below.
    - If the trees differ, `/usr/bin/diff "$PROOF/dryrun/<unit>/full.diff" "$PROOF/unit-<unit>.diff"` shows where. A line break that pre-commit's black or prettier placed differently, in a line the table changes, is acceptable once gate 5 (backend) or gate 8 (frontend) passes. If gemini.py's lines moved, make a new `expected-cov.txt` naming the same `return None` at its new number, and record the change in the ledger. Any other difference is a finding: read it before going on.
  - `cd <unit worktree> && /opt/local/bin/git log -1 --format=%B > "$PROOF/commit-as-pushed-<unit>.txt"`. Then:
    - `/usr/bin/grep -c -i -E '^(co-authored-by|claude-session|signed-off-by):' "$PROOF/commit-as-pushed-<unit>.txt"` prints 0;
    - the leak check on that file prints nothing.
    - If either fails, stop and ask the owner: the commit is pushed, so fixing it means a force-push.
  - `gh pr view <PR> --json baseRefName,headRefName,isDraft,commits --jq '"\(.baseRefName) \(.headRefName) \(.isDraft) \(.commits|length)"'` prints `develop <branch> true 1`.
  - `gh pr view <PR> --json title,body --jq '.title, .body' > "$PROOF/pr-as-published-<unit>.txt"`, and the leak check on that file prints nothing.
- [ ] **Step 7: The coordinator's local runs**, the load read first, each in the background.
  - **Backend gate 2**, if the agent reported it as not run: `cd "$BUNIT/backend" && . "$PROOF/env.sh" && nice -n 10 "$PY" -m pytest -m "not slow" -n 4 --dist load -q > "$PROOF/coord-gate2.log" 2>&1`, with `-n 2` above a load of 10.
    - Expected: the summary recorded at `$BASE`, less the not-slow cases of expected-removed-backend.txt; 0 failed, 0 errors.
    - It must pass before the PR is marked ready.
  - **The backend without factory-boy.**
    - `uv venv --python 3.11 "$DEPS/pass1-fresh-venv"`.
    - `uv pip install --python "$DEPS/pass1-fresh-venv/bin/python" -r "$BUNIT/backend/requirements/test.txt"`.
    - `"$DEPS/pass1-fresh-venv/bin/python" -c "import factory"` fails with ModuleNotFoundError.
    - The brief's gate 1, run in the background with that interpreter, passes as the agent's did: 991 passed and 1 skipped at f404b849 (the base's 1,011 less the 20 expected removals, all in those files).
    - Then `rm -rf "$DEPS/pass1-fresh-venv"`.
  - **The two units together** (Rulings: The two units stay apart). Run it again whenever a fix round changes either head.
    - `cd "$COORD" && /opt/local/bin/git worktree add --detach "$EXT/pass1-both" "$BHEAD"`, then `cd "$EXT/pass1-both" && /opt/local/bin/git cherry-pick --no-commit "$FHEAD"` (the units' files are disjoint, so it applies cleanly; `cd "$EXT/pass1-both" && /opt/local/bin/git diff --cached --stat | tail -1` gives the frontend unit's stat) and `mkdir -p "$EXT/pass1-both/backend/logs"`.
    - In the background: `cd "$EXT/pass1-both/backend" && . "$PROOF/env.sh" && nice -n 10 "$PY" -m pytest <the 37 files, written out without their leading backend/> -n 2 -q -p no:cacheprovider > "$PROOF/coord-both.log" 2>&1; echo "exit=$?" >> "$PROOF/coord-both.log"`.
    - Expected: `exit=0` and 1,411 passed, as frontend gate 7 (the backend unit removes no test from the five of the 37 it changes).
    - Then `cd "$EXT/pass1-both" && /opt/local/bin/git reset -q --hard HEAD` (it drops only the cherry-picked copy) and `cd "$COORD" && /opt/local/bin/git worktree remove "$EXT/pass1-both"`; `cd "$COORD" && /opt/local/bin/git worktree list` no longer shows it.
  - **The frontend's test list.** Under load, `vitest list` once exited 0 without writing its file, so the file is what is checked, never the exit status.
    - `rm -f "$PROOF/vitest-list-head.json"`, then `cd "$FUNIT/frontend" && nice -n 10 npx vitest list --json="$PROOF/vitest-list-head.json" > "$PROOF/vitest-list-head.log" 2>&1`, in the background: about 5 minutes.
    - `jq length "$PROOF/vitest-list-head.json"` prints 6763. If the file is missing or shorter, read the log's errors, wait for a lower load, and run it again.
    - `jq -r '.[] | (.file|sub("^.*/frontend/"; "")) + " :: " + .name' "$PROOF/vitest-list-base.json" | sort > "$PROOF/vitest-base.txt"`, the same for the head list into `vitest-head.txt`, then `comm -23 "$PROOF/vitest-base.txt" "$PROOF/vitest-head.txt" > "$PROOF/vitest-removed.txt"`.
    - Expected: `/usr/bin/diff "$PROOF/vitest-removed.txt" "$PROOF/expected-removed-frontend.txt"` prints nothing, and `comm -13 "$PROOF/vitest-base.txt" "$PROOF/vitest-head.txt"` prints nothing.
- [ ] **Step 8:** Comment on DIG-662 and DIG-663 with their PRs' links, on DIG-39 with the backend PR's, and on DIG-591 and DIG-46 with the frontend PR's, saying what it deletes and what stays open.

### Task 4: The CI proof

**Files:** Create: `$PROOF/runs/<run id>/` with a fresh folder per artifact, and per PR `$PROOF/compare-<unit>-main.txt`, `compare-<unit>-pg.txt` and `compare-<unit>-cov.txt`.

**Interfaces:** Consumes `$BPR`, `$FPR`, `$BHEAD` and `$FHEAD`. Produces the proof numbers for Template 2.

- [ ] **Step 1: Wait for each PR's run.** Find it with `gh run list --workflow ci.yml --branch <branch> --event pull_request --json databaseId,status,conclusion,headSha --limit 3`, and take the run whose `headSha` is the unit's head. Watch it with `gh run watch <id> --exit-status > "$PROOF/watch-<id>.out" 2>&1` in the background.
  - Expected: conclusion success, all 8 jobs: Backend Lint, Backend Tests, Backend Postgres Tests, Frontend Lint, Frontend Type Check, Frontend Tests, Security Scan and E2E Tests (Playwright).
  - On a red job, read its log before anything else.
- [ ] **Step 2: Find the commit each run merged into.**
  - `mkdir -p "$PROOF/runs/<id>"`.
  - Find the Backend Tests job's id: `gh run view <id> --json jobs --jq '.jobs[] | select(.name=="Backend Tests") | .databaseId'`.
  - `gh run view <id> --log --job <that job id> > "$PROOF/runs/<id>/backend-tests.log"`, then `/usr/bin/grep -m1 'HEAD is now at' "$PROOF/runs/<id>/backend-tests.log"`.
  - Expected: `HEAD is now at <merge> Merge <PR head> into <develop commit>`.
  - If the line is missing, stop and find out why; never pick the commit by time.
- [ ] **Step 3: Find develop's push run on that commit.** Run `gh run list --workflow ci.yml --branch develop --event push --json databaseId,headSha,conclusion --limit 20`, and take the run whose `headSha` is that commit.
  - Expected: success. At f404b849 it is run 51175873760, whose artifacts are already in `$PROOF/runs/51175873760/`.
- [ ] **Step 4: Download both runs' backend artifacts**, each into a fresh folder:
  - `backend-results-<attempt>` holds junit.xml and coverage.xml;
  - `backend-postgres-results-<attempt>` holds junit-postgres.xml.
  - Each run's attempt is `gh run view <id> --json attempt --jq .attempt`. For example: `gh run download <id> -n backend-results-<attempt> -D "$PROOF/runs/<id>/backend-results-<attempt>"`.
- [ ] **Step 5: Compare** (Review Focus 1 and 3).
  - **The backend PR:**
    - `"$JC" --expect-removed "$PROOF/expected-removed-backend.txt" <develop's junit.xml> <the PR's junit.xml> > "$PROOF/compare-backend-main.txt"`. Expected: exit 0, with 20 expected removals seen and nothing else different.
    - The postgres job: `"$JC" <develop's junit-postgres.xml> <the PR's> > "$PROOF/compare-backend-pg.txt"`. Expected: exit 0 and 84 passed; no postgres test is removed.
    - `cd "$BUNIT" && /opt/local/bin/git diff --no-color -M "$BASE" "$BHEAD" -- backend > "$PROOF/pr-backend.diff"`.
    - `"$CDC" --root backend/apps/ --root backend/config/ --base-rev "$BASE" --repo "$BUNIT" --expect "$PROOF/expected-cov.txt" --limit 30 --out "$PROOF/compare-backend-cov.full.txt" <develop's coverage.xml> <the PR's coverage.xml> "$PROOF/pr-backend.diff" > "$PROOF/compare-backend-cov.txt"`. Expected: exit 0.
  - **Why the local expected sets fit CI.** The dry run already ran this comparison against develop's run 51175873760, with the dry run's candidate in place of the PR's run: both tools exited 0 (Rulings: The dry run). So CI and the local suite run the same tests with the same skips, and any other difference here is a finding, read before going on, never a fix made here. A flaky test is the likeliest cause, as the dry run's own base run showed: rerun the failed job once (`gh run rerun <id> --failed`) and compare again before reading further.
  - **The frontend PR,** which changes no backend file:
    - `"$JC"` on the two junit.xml files and on the two junit-postgres.xml files, each exiting 0;
    - `"$JC" --coverage` on the two coverage.xml files, exiting 0 with no change.
- [ ] **Step 6: Check the frontend counts.** Each PR run's Frontend Tests log shows "Test Files" and "Tests" lines.
  - At f404b849 develop's run shows 111 files and 6,789 tests.
  - The backend PR's run shows the same.
  - The frontend PR's run shows 111 files and 6,789 − 26 tests, all passed.
  - Each run's E2E job shows 9 passed.
- [ ] **Step 7: Record the times.** Each PR run's wall time and each job's go in the ledger.

### Task 5: Reviews, the evidence and the merges

Each step runs for each PR. The PRs don't wait for each other, but 9.7's develop check runs before each merge.

**Files:** Modify: `$PROOF/pr-body-<unit>.md`. Create, per unit: `$PROOF/review-package-<unit>.diff`, `review-claude-<unit>.md`, `agy-prompt.txt`, `unit-<unit>.diff`, `review-agy-<unit>.md` and `squash-msg-<unit>.txt`.

- [ ] **Step 1: The fresh Claude reviewer** (9.1).
  - Make the review package from `$COORD` with the subagent-driven-development skill's `scripts/review-package`, by its absolute path, over `$BASE`..the unit's head.
  - Dispatch one reviewer on opus. It gets:
    - the package;
    - design sections 5, 6 and 8.1, and R1 to R3;
    - this plan's Rulings, Review Focus and the unit's table;
    - the evidence file;
    - the expected-removed list.
  - Its question: does any deletion change function, does any test change what it asserts beyond R2 and R3, and is any removed test not one the table names? It cites file and line for each finding.
- [ ] **Step 2: The cross-model review.** agy takes one prompt on stdin, and run headless it can't run commands, so the instruction and the diff go in together.
  - Write `$PROOF/agy-prompt.txt`: find any change in function or in what a test asserts; list each as `file:line — issue`; answer from this prompt alone and run no commands.
  - Pick the model: `agy models` lists those offered; take the strongest and name it with `--model`.
  - `cd <unit worktree> && /opt/local/bin/git diff "$BASE" HEAD > "$PROOF/unit-<unit>.diff"`.
  - `cat "$PROOF/agy-prompt.txt" "$PROOF/unit-<unit>.diff" | agy-delegate --read-only --model "<model>" --timeout 15m --dir <unit worktree> - > "$PROOF/review-agy-<unit>.md" 2>&1`.
  - Expected: its `AGY_USAGE` line says SUCCESS. Record the model that answered.
- [ ] **Step 3: Reconcile both reviews.** Check each finding against the code.
  - A Critical or Important finding gets a fix round (Task 3 Step 5), and its commit gets Steps 1 and 2 on its own diff; then Task 4 runs again on the new head.
  - A finding that an item should stay leaves the PR in the fix round. The item joins the survivors with its reason, and its tests return to the expected sets.
- [ ] **Step 4: Check the local runs.** Task 3 Step 7's runs have ended as expected. A failure is a finding, read before anything else.
- [ ] **Step 5: Check develop hasn't moved under the proof** (9.7).
  - `cd "$COORD" && /opt/local/bin/git fetch origin`, then `cd "$COORD" && /opt/local/bin/git rev-parse origin/develop`. If it is still the proof's develop commit, go on.
  - If not, check what moved:
    - `cd "$COORD" && /opt/local/bin/git diff --stat <the proof's develop commit> origin/develop`;
    - for each name of the unit's table, `cd "$COORD" && /opt/local/bin/git grep -n -w -e <name> origin/develop -- backend frontend data`.
  - The other pass 1 PR merging is such a move. It edits none of this unit's files or what they import, and the two backend test files that read its files passed on both units' changes together (Task 3 Step 7; Rulings: The two units stay apart), so 9.7 asks for no rebase and no new proof. Develop's own run after the second merge (Task 6 Step 1) checks the two together again.
  - Any other move: rebase if a moved file is one of the unit's, or one they import or read, or if a deleted name has a new use. A rebase rewrites a pushed branch, so ask the owner before force-pushing it, then run Task 4 again.
- [ ] **Step 6: Fill in the PR body.**
  - Local gates: from the agent's report and the coordinator's runs, each command as it runs from the repository (no `cd`, env file, interpreter or worktree path), with its summary line.
  - CI proof: from Task 4.
  - Reviews: the two verdicts so far.
  - Expected: the leak check on the body prints nothing. Then `gh pr edit <PR> --body-file "$PROOF/pr-body-<unit>.md"`.
- [ ] **Step 7: Mark it ready, once.**
  - `gh pr ready <PR>`. The repo's Claude review workflow runs; read its review and reconcile it as in Step 3.
  - Add its verdict to the body, run the leak check again, and `gh pr edit` the body.
  - A fix round after this point starts with `gh pr ready --undo <PR>` before its push. Marking it ready again needs the owner's yes.
  - Expected: no Critical or Important finding left.
- [ ] **Step 8: Prepare the squash message.**
  - Write `$PROOF/squash-msg-<unit>.txt`: the commit message's body, with no trailer or footer.
  - Expected: the leak check on it prints nothing, and `/usr/bin/grep -c -i -E 'co-authored-by|claude-session|generated with' "$PROOF/squash-msg-<unit>.txt"` prints 0.
- [ ] **Step 9: Ask the owner to merge, and merge on his word.**
  - Repeat Step 5 first.
  - Ask the owner to merge, naming the PR, and wait for the answer.
  - On his explicit word: `cd "$COORD" && gh pr merge <PR> --squash --subject "<the PR's title> (#<PR>)" --body-file "$PROOF/squash-msg-<unit>.txt"`. Leave out `--delete-branch`: the unit's worktree holds the local branch, and GitHub deletes the remote one.
  - Then develop's push run on the squash commit must be green before the other PR merges (9.7). If it is red, merging stops until it is fixed.

### Task 6: After both merge: S2 and the docs PR

**Files:**

- Modify on feat/step5-pass1: CLAUDE.md, `docs/superpowers/specs/2026-12-22-step5-refactor-design.md` and `backend/config/settings/test_postgres.py`'s docstring.
- Create: `$PROOF/s2-finder.json`, `$PROOF/squash-as-merged-<unit>.txt`, `$PROOF/docs-pr-body.md`, `$PROOF/docs-pr.diff` and `$PROOF/docs-squash-msg.txt`.

- [ ] **Step 1: Check develop.**
  - Develop's push run on the second squash commit is green.
  - `cd "$COORD" && /opt/local/bin/git fetch origin`. For each squash commit, write `cd "$COORD" && /opt/local/bin/git log -1 --format=%B <squash commit>` to `$PROOF/squash-as-merged-<unit>.txt`.
  - Expected: the subject and body from Task 5 Step 8, the leak check prints nothing, and no trailer or footer is there. A difference can't be rewritten on develop, so report it to the owner.
- [ ] **Step 2: The fresh finder run** (S2).
  - Make a detached worktree at origin/develop on the external drive.
  - Run one workflow there, read-only, as the rerun did:
    - one finder per area (intake, forms, the rest of the backend with config and the generator tools, the frontend with E2E), each starting from `uvx vulture <area> --min-confidence 60 --exclude '*/migrations/*'` or knip's production report;
    - each finder reads 8.1, section 6 and this plan's survivors list;
    - one skeptic per finder.
  - Save the result to `$PROOF/s2-finder.json`.
  - Expected: nothing confirmed dead outside section 6 and the survivors list. A new item is a finding for the owner, not a quiet third PR.
  - Remove the worktree afterwards with `git worktree remove`.
- [ ] **Step 3: Write the docs changes** on feat/step5-pass1.
  - `cd "$COORD" && /opt/local/bin/git fetch origin`, then merge origin/develop into the branch (no rebase: it is pushed).
  - CLAUDE.md: every stale line the two PR bodies list, and the CI batch's five (Rulings: Stale lines). Rewrite each to say what the code does now; delete a line only when its subject is gone.
  - test_postgres.py: the CI batch's stale docstring line.
  - The design:
    - Appendix A: each pass 1 deletion marked with its PR number, and the survivors with their reasons;
    - S2's result;
    - a short 9.11, "What pass 1 settled": the drivers' fixes, the times, and the proof shape (expected removals and expected coverage changes).
  - Pre-commit on the three files, then commit them by name with no trailer.
  - `cd "$COORD" && /opt/local/bin/git diff origin/develop...HEAD > "$PROOF/docs-pr.diff"`, and the leak check on it and on the commit message prints nothing. Then push.
- [ ] **Step 4: Open the docs PR, and merge it on the owner's word.**
  - Its body lists the files, says both pass 1 PRs are merged, gives S2's result, and names this plan's rulings for the owner to accept or correct. Expected: the leak check on `$PROOF/docs-pr-body.md` prints nothing.
  - `cd "$COORD" && gh pr create --draft --base develop --head feat/step5-pass1 --title "Step 5 refactor pass 1: the plan, the record and the stale lines (DIG-662, DIG-663)" --body-file "$PROOF/docs-pr-body.md"`.
  - Once CI is green, mark it ready, read the repo's review, and ask the owner to merge.
  - On his explicit word, merge it as Task 5 Steps 8 and 9 do, with `$PROOF/docs-squash-msg.txt`, without `--delete-branch`, since this session's worktree holds feat/step5-pass1. Then check develop's commit message as Step 1 does.
- [ ] **Step 5: Clean up.**
  - `cd "$COORD" && /opt/local/bin/git worktree remove "$BUNIT"` and the same for `$FUNIT`.
  - `cd "$COORD" && /opt/local/bin/git branch -D refactor/pass1-backend-dead-code` and the same for the frontend branch. GitHub deletes a merged PR's branch here, so `cd "$COORD" && /opt/local/bin/git ls-remote --heads origin refactor/pass1-backend-dead-code refactor/pass1-frontend-dead-code` prints nothing.
  - `cd "$COORD" && /opt/local/bin/git fetch --prune`.
  - Keep `$DEPS/backend-venv`: pass 2 uses it.
  - Comment on DIG-662 and DIG-663 with the PRs and the record. Their states, and DIG-39's, wait for the owner's word.

---

## The items

Line numbers at f404b849. "R2" marks a test that follows a deletion to the live name, with its assertions unchanged; "R3" marks a test, an entry or a sample value that goes or moves with a deleted name.

### Table B: the backend unit (DIG-662)

Paths are under backend/apps/ unless they start with backend/ or data/. "Goes" lists the lines deleted, blank lines included; every other line stays. The evidence is the rerun's search at f404b849 over the whole tree, docs/superpowers left out.

**Intake**

- **intake-1.** `_DEBT_AMOUNT_KEYS`, intake/means_page.py:73. Goes: line 73; `_LOAN_AMOUNT_KEYS` (line 72) stays. Evidence: its definition is its only hit. Tests: none.
- **intake-2.** `PropertyAffairsAnswers`' class aliases `TICK_CELLS`, `YES_NO_CELLS`, `STATUSES`, `AMOUNT_CELLS`, `DATE_CELLS` and `SHAPED_CELLS`, intake/models.py:1646–1651. Goes: lines 1646–1651; `TEXT_CEILING`, `SHAPED_CEILING` and `ROW_CEILING` (1652–1654) stay. Evidence: no reader (test_financial_affairs_answers.py:338 reads the other record's `TICK_CELLS`, intake-4; the frontend's `STATUSES`, `DATE_CELLS` and `AMOUNT_CELLS` in LastFewYears1Step.tsx, affairsGaps.ts and propertyGaps.ts are unrelated constants of the same names). Tests: none.
- **intake-3.** `FinancialAffairsAnswers.STATUSES` and `SHAPED_CELLS`, intake/models.py:1385 and 1388. Goes: with intake-4, lines 1383–1388, the comment on 1383 included. Evidence: no reader. Tests: none.
- **intake-4.** `FinancialAffairsAnswers.TICK_CELLS`, `AMOUNT_CELLS` and `DATE_CELLS`, intake/models.py:1384, 1386 and 1387. Goes: with intake-3. Evidence: only tests read them, and each test follows to the module set (R2). Tests (R2): intake/tests/test_affairs_frontend_copy.py:162–163 compare with `AFFAIRS_DATE_CELLS` and `AFFAIRS_AMOUNT_CELLS`, which the file already imports; intake/tests/test_financial_affairs_answers.py:18 imports `AFFAIRS_TICK_CELLS` beside its other two names, and :338 reads it.
- **intake-5.** `FilingFee.YES_NO_FIELDS`, intake/models.py:1963–1967. Goes: lines 1963–1967; `JSON_FIELDS` stays. Evidence: its definition is its only hit. Tests: none.
- **intake-6.** `SecuredDebtAnswers.ANSWER_FIELDS`, intake/models.py:2146. Goes: lines 2146–2147, and line 27, `from .means_test import PER_DEBT_KEYS`, which only line 2146 read; line 26 stays. Evidence: no reader (test_filing_fee.py's `ANSWER_FIELDS` is that file's own constant). Tests: none.
- **intake-7.** `SECRET`, intake/tests/test_intention_answers.py:173. Goes: lines 173–175. Evidence: a test helper nothing reads or imports (the documents tests' `SECRET`s are their own). Tests: none run differently.
- **intake-8.** `DETAIL`, intake/completion.py:56. Goes: line 56; `GATE` (line 55) stays, because live code reads it (Rulings). Evidence: every reader writes `Gap.DETAIL`. Tests: none.
- **intake-9.** `User = get_user_model()`, intake/serializers.py:83. Goes: lines 83–84 and line 12, its import. Evidence: in serializers.py, `User` hits only line 83 and `get_user_model` only lines 12 and 83; nothing imports `User` from the module. Tests: none.
- **intake-10.** `count_exemptions`, intake/household.py:38. Goes: lines 38–42. Evidence: owner-ruled dead (answer 2); only test_household_counts.py calls it, and means_inputs.py:55's comment names it (br-27). Tests (R3): intake/tests/test_household_counts.py line 11 (its import), lines 55 and 72 (its assert in each of two tests, whose other asserts stay) and lines 65–68 (`test_line_5_counts_everyone_claimed_or_supported` and the two blank lines after it).
- **intake-11.** intake/admin.py, whose only line is a comment. Goes: the file. Evidence: no import of it; Django's admin autodiscovery registers nothing from it. Tests: none.
- **intake-16.** `LIMITS` and `LABELS`, intake/tests/test_schedule_i_gaps.py:78–79. Goes: lines 78–79. Tests (R2): lines 83, 88 and 347 read `ScheduleIAnswers.TEXT_LABELS` and `ScheduleIAnswers.TEXT_LIMITS`; the file already imports `ScheduleIAnswers`.
- **intake-17.** `LIST_CELLS`, intake/tests/test_affairs_part_2_gaps.py:38. Goes: line 38. Tests (R2): its eight uses read `PropertyAffairsAnswers.LIST_CELLS`, and black (pre-commit) rewraps the three that pass 100 characters, at lines 238, 380 and 438.
- **intake-18.** `DEDUCTION_FIELDS`, intake/tests/test_seed_demo_data.py:89. Goes: line 89. Tests (R2): lines 91 and 124 read `IncomeInfo.DEDUCTION_FIELDS`, and black rewraps line 91.

**Forms**

- **forms-2.** `L25_ROW = L24_ROW`, forms/tests/test_form_107_prints.py:121. Goes: line 121; the comment on line 120 stays above `L26_ROW`. Tests (R2): line 151 reads `L24_ROW`.
- **forms-3.** `D = Decimal`, forms/tests/test_means_cells.py:23. Goes: lines 23–24. Tests (R2): each `D(` on lines 37, 43, 46, 54, 63, 127 and 143 becomes `Decimal(`, which the file already imports, and black rewraps the one line that grows too long.
- **forms-4.** The 14 `WAIVER_GAP_*` names forms/registry.py re-exports from apps.intake.fee_gaps under `# noqa: F401`. Goes: lines 37–55 become `from apps.intake.fee_gaps import FEE_CHOICE_GAP, installment_gaps, waiver_gaps`, with no noqa (registry.py reads all three). Evidence: registry.py reads none of the 14; only test_form_103b_payment_lines.py reads them through it, by name and through `getattr(registry, name)`. Tests (R2): forms/tests/test_form_103b_payment_lines.py drops line 19, `from apps.forms import registry`, gains `from apps.intake import fee_gaps` right after line 27 (`from apps.forms.tests.test_filing_fee_forms import WAIVER`), and reads `fee_gaps.` for `registry.` on lines 324, 331 and 358.

**The rest of the backend**

- **br-1 and br-2.** `User.agree_to_upl_disclaimer`, users/models.py:75–86, and `from django.utils import timezone` (line 11), which only the method read. Goes: lines 75–86 and line 11. Evidence: the method's definition is its only hit. Tests: none.
- **br-3.** `LEGAL_TERM_ALLOWLIST`, content/management/commands/check_reading_level.py:23. Goes: lines 19–42 (its header comment, the frozenset and two blank lines) and line 10, the docstring's sentence "Legal terms are allowlisted since they cannot be simplified further." Evidence: its definition is its only hit. Tests: none.
- **br-4.** `BEFORE_FEES`, districts/tests/test_amendment_fee.py:23. Goes: line 23. Evidence: a test helper nothing reads. Tests: none run differently.
- **br-5.** `_PAYMENT`, data/forms/field_index/tools/build_form_107.py:389. Goes: line 389. Evidence: its definition is its only hit. Tests: the generator's output stays byte-identical (backend gate 8, R5).
- **br-6.** The commented-out `EncryptedFileField` import, documents/models.py:4. Goes: line 4. Tests: none.
- **br-7.** The commented-out `LOGS_DIR.mkdir`, backend/config/settings/base.py:23. Goes: line 23 (R6 allows commented-out settings code). Tests: none.
- **br-8.** factory-boy, backend/requirements/test.txt:6. Goes: line 6. Evidence: no `import factory` or `from factory` anywhere; Faker has no hit either. Tests: the fresh interpreter in Task 3 Step 7, then CI's fresh install.
- **br-9.** The `case_management` scaffold app. Goes: the directory backend/apps/case_management/ (`__init__.py`, admin.py, apps.py, models.py, urls.py, views.py) and backend/config/settings/base.py:71, its `INSTALLED_APPS` line (R6). Evidence: owner-ruled dead (answer 2); no migrations, and nothing else names it. Tests: none.
- **br-10.** The `credit_counseling` scaffold app. Goes: the directory backend/apps/credit_counseling/ (the same six files) and base.py:72. Evidence: owner-ruled dead (answer 2); every other `credit_counseling` hit is Form 101 line 15's answer key or its words. Tests: none.
- **br-11.** content/urls.py, models.py, views.py and admin.py, each a single comment or `urlpatterns = []`. Goes: the four files. Evidence: owner-ruled (answer 2); no import of any of them. Tests: none.
- **br-12.** districts/admin.py and views.py, comments only. Goes: both files. Evidence: owner-ruled (answer 2); no import. Tests: none.
- **br-13.** eligibility/admin.py and views.py, comments only. Goes: both files. Evidence: owner-ruled (answer 2); the one hit is a design document's heading, not an import. Tests: none.
- **br-14.** documents/admin.py, comments only. Goes: the file. Evidence: owner-ruled (answer 2); no import. Tests: none.
- **br-15 and br-16.** The includes of the empty eligibility and districts urlconfs, backend/config/urls.py:41 and 43. Goes: both lines. Evidence: owner-ruled (answer 2); each urlconf is `urlpatterns = []`, so the resolved URL list is unchanged (backend gate 7). Tests: none.
- **br-17.** eligibility/urls.py and districts/urls.py, which br-15 and br-16 strand. Goes: both files. Tests: none.
- **br-18.** `BalanceSheetExtraction` and `ProfitLossExtraction`, documents/schemas/business.py. Goes: the file. Evidence: owner-ruled (answer 2); no app code reads either. Tests (R3): documents/tests/test_schemas.py's `TestBalanceSheetExtraction` and `TestProfitLossExtraction`.
- **br-19.** `CreditorBillExtraction`, `CREDITOR_TYPE_TO_DEBT_TYPE` and `to_debt_type`, documents/schemas/creditor_bill.py. Goes: the file. Evidence: owner-ruled (answer 2). Tests (R3): test_schemas.py's `TestCreditorBillExtraction`.
- **br-20.** `SCHEMA_MAP` and `get_schema_for_type`, documents/schemas/registry.py. Goes: the file, its commented-out entries with it. Evidence: owner-ruled (answer 2). Tests (R3): test_schemas.py's `TestSchemaRegistry`.
- **br-21 and br-22.** The schemas package's re-exports of the dead schemas and of `BaseExtractionSchema`. Done by br-new-1.
- **br-new-1.** The schemas package's re-exports, `documents/schemas/__init__.py`. Goes: lines 2–17, everything after the docstring. Evidence: the only importer of the package is test_schemas.py:10; app code imports the submodules (aggregator.py:43, views.py:28). Tests: test_schemas.py's lines 9–16 (the `DocumentType` import, which only the registry tests read, and the package import) become `from apps.documents.schemas.paystub import PayStubExtraction` (R2), and lines 103–274, the classes of br-18 to br-20, go (R3).
- **br-23.** `BaseOCRProvider`'s package re-export, `documents/services/providers/__init__.py`. Goes: lines 10–15 (a blank line, the import and `__all__`); the docstring stays. Evidence: nothing imports from the package; every importer names `.base`, `.gemini` or `.openai_provider`. Tests: none.
- **br-24.** `classify` (DIG-39): `BaseOCRProvider.classify`, documents/services/providers/base.py:45–58, and its two implementations, openai_provider.py:53–57 and gemini.py:34–38. Goes: those lines. Evidence: only tests call it; nothing in the reader chain or the views does. The `json_mode` parameter and the branches only `classify` reached stay for pass 2 (Rulings). Tests (R3): documents/tests/test_gemini_provider.py:24–39 (`TestGeminiProviderClassify`, two tests); documents/tests/test_openai_provider.py:73–77 (`test_classification_does_not_constrain_the_response`), and line 66, the class docstring, loses its clause about classification ("…to JSON; classification is free-text by design." becomes "…to JSON."); documents/tests/test_reader_chain.py:74–76 (the stub's `classify`).
- **br-26.** `DischargeabilityClassifier`, eligibility/services/dischargeability_classifier.py:22–40. Goes: lines 22–40 and lines 3–4 (its `IntakeSession` import and a blank line); `classify_debt` stays. Evidence: owner-ruled dead (answer 2); only its own tests name it. Tests (R3): eligibility/tests/test_dischargeability_classifier.py loses `TestDischargeabilityClassifier` (lines 77–92), the `session_with_debts` fixture and the imports only they used; its docstring becomes "Tests for classify_debt." and its import `from apps.eligibility.services.dischargeability_classifier import classify_debt`.
- **br-27.** The counsel C-22 comment, eligibility/means_inputs.py:55. Goes: the clause ", as count_exemptions does"; the line becomes `# DRAFT: counsel C-22 (line 5 counts the rows claimed or supported)` and keeps its mark (Rulings: comments). Tests: none pins the comment's words.
- **br-new-2.** `D = Decimal` in eligibility/tests/test_means_case_files.py:21 and test_means_lines.py:49. Goes: each alias line (21 and 49); no blank line goes. Tests (R2): each `D(` becomes `Decimal(` (on 6 lines in test_means_case_files.py and 247 in test_means_lines.py), and black rewraps the lines that grow too long.

### Table F: the frontend unit (DIG-663)

Paths are under frontend/. The evidence is the rerun's word search over frontend/ (src and e2e) and the backend, docs/superpowers left out, with knip's report beside it.

**The API client and its types**

- **fe-3 and fe-4.** `assetsAPI` and `debtsAPI` (`api.assets`, `api.debts`), src/api/client.ts. Goes: lines 570–621 (the section header and both objects), lines 813–814 (their entries in `api`) and lines 25–26 (the `AssetInfo` and `DebtInfo` type imports). Evidence: no `api.assets` or `api.debts` anywhere. Tests (R3): src/test/mocks/handlers.ts:333–342, their two MSW handlers.
- **fe-5.** `intakeAPI.getSessionSummary`, src/api/client.ts:423–430. Goes: lines 423–430 and line 24 (the `SessionSummaryResponse` import). Evidence: its definition is its only hit; the backend's summary endpoint stays (section 6). Tests (R3): handlers.ts:287–294, its handler.
- **fe-6.** `formsAPI.markDownloaded`, src/api/client.ts:683–688. Goes: lines 683–688. Evidence: its definition is its only hit; the backend's action stays (section 6). Tests (R3): handlers.ts:450–453, its handler.
- **fe-7.** `validateDocument`, src/api/client.ts:796. Goes: lines 796–805 (the function and the blank line after it) and line 43 (the `OCRResult` import); the `OCRResult` type stays (UploadQueue and rowMessage read it). Evidence: its definition is its only hit, and no handler serves its URL. Tests: none.
- **fe-8.** `api.auth`, src/api/client.ts:811. Goes: line 811. Evidence: no `api.auth` anywhere; AuthContext imports `authAPI` directly. Tests: none.
- **fe-9.** `District`, src/types/api.ts:12. Goes: lines 8–20 (the "District & Reference Data" header it alone filled, the interface and a blank line). Evidence: its declaration is its only use as a type. Tests: none.
- **fe-10.** `IncomeField`, src/types/api.ts:185. Goes: lines 185–186. `INCOME_FIELDS` stays. Evidence: its declaration is its only hit. Tests: none.
- **fe-11 and fe-12.** `GenerateFormRequest` (src/types/api.ts:1530–1534) and its deprecated aliases `GenerateForm101Request` and `GenerateForm101Response` (1546–1550). Goes: lines 1530–1534 and 1546–1550; `GenerateFormResponse` stays. Evidence: no reader; client.ts builds the request body inline. Tests: none.
- **fe-13.** `SessionSummaryResponse`, src/types/api.ts:1608–1623. Goes: lines 1608–1623. Evidence: only fe-5's lines read it. Tests: none.

**Default exports and barrels**

- **fe-14.** 26 `export default` statements nothing imports by default. Goes: each statement and the blank line above it: src/api/client.ts:817–818; src/components/auth/ProtectedRoute.tsx:35–36; src/components/common/AppHeader.tsx:37–38, Button.tsx:114–115, FormField.tsx:229–230, ProgressIndicator.tsx:96–97, SiteFooter.tsx:11–12, SkipNavigation.tsx:34–35; src/components/compliance/UPLDisclaimer.tsx:104–105; src/components/survey/PostTaskSurvey.tsx:115–116; src/components/wizard/MeansTestPreview.tsx:129–130, WizardLayout.tsx:318–319; src/components/wizard/steps/AssetsStep.tsx:281–282, DebtorInfoStep.tsx:378–379, DebtsStep.tsx:1096–1097, ExpenseInfoStep.tsx:421–422, HouseholdList.tsx:209–210, IncomeEntryList.tsx:320–321, IncomeInfoStep.tsx:939–940; src/components/wizard/steps/assets/AssetLine.tsx:161–162, AssetRowFields.tsx:469–470; src/pages/FormDashboard.tsx:869–870, LandingPage.tsx:156–157, LoginPage.tsx:112–113, RegisterPage.tsx:211–212, TermsPage.tsx:129–130. Evidence: the only default imports in src and e2e are App's (main.tsx, App.test.tsx), which stays, and IntakeWizard's (fe-15); each file also exports the name. Tests: none.
- **fe-15.** IntakeWizard's default export, src/pages/IntakeWizard.tsx:1891–1892. Goes: both lines. Evidence: only its test imports the default; App.tsx imports the name. Tests (R2): `src/pages/__tests__/IntakeWizard.test.tsx:16` becomes `import { IntakeWizard } from '../IntakeWizard';`.
- **fe-16.** The default exports of AuthContext and IntakeContext, src/context/AuthContext.tsx:188–189 and IntakeContext.tsx:270–271. Goes: those lines. Evidence: no file imports either default. Tests: none.
- **fe-17.** The forms barrel's `FormStatusBadge`, src/components/forms/index.ts:2. Goes: line 2. Evidence: the barrel's one importer (FormDashboard) takes four other names; FormCard and the tests import the badge from its own file. Tests: none.
- **fe-18.** Ten re-exports of the petition barrel, src/components/wizard/steps/petition/index.ts: `PetitionQuestions` and `PartyAddressFields` (lines 1–2), `firstPetitionGap` (11), `isBlankPetitionRow`, `isItin`, `isNineDigits` and `LANDLORD_KEYS` (14–17), `REVIEW_ANSWER_KEYS`, `reviewGate` and `supplementLineThreeReached` (21–23). Goes: those lines; the declarations stay in their own files. Evidence: the barrel's four importers take none of the ten. Tests: none.
- **fe-19.** The plans barrel's `intentionRowGap` and `leaseRowGap`, src/components/wizard/steps/plans/index.ts. Goes: both names from the export on lines 2–9, which prettier then joins into one line, `export { leasePlanRows, openPlanRows, plansBody, securedPlanRows } from './planRows';`. Evidence: neither importer (PlansStep, IntakeWizard) takes them; the tests import from planRows. Tests: none.

**CSS, E2E page objects, test fixtures and packages**

- **fe-20.** `.wizard-help-text`, src/styles/global.css:222–228. Goes: lines 222–228. Evidence: no element uses the class. Tests: none.
- **fe-21.** `.error-boundary-detail`, src/styles/global.css:1836–1842. Goes: lines 1836–1842. Evidence: no element uses it (App.tsx uses `.error-boundary`). Tests: none.
- **fe-22.** `.filing-fee-page`, src/styles/global.css:1847–1852. Goes: lines 1847–1852; the section's header comment (1843–1846) stays for the classes below it. Evidence: no element uses it; fe-39 to fe-41 edit the three comments that name it, and two tests assert its absence (Rulings: they stay). Tests: none.
- **fe-1.** The mock builders of src/test/fixtures/session.ts (`createMockUser`, `createMockDebtorInfo`, `createMockIncomeInfo`, `createMockExpenseInfo`, `createMockAsset`, `createMockDebt`, `createMockSession`, `createMockMeansTestResult`). Goes: the file. Evidence: each name's declaration is its only hit; nothing imports the file. Tests: none run differently.
- **fe-2.** The E2E page object e2e/pages/login.page.ts. Goes: the file. Evidence: nothing imports it (the journeys register through RegisterPage). Tests: playwright's test list is unchanged (frontend gate 6).
- **fe-23.** `getFormStatuses` and `skipSurvey`, e2e/pages/dashboard.page.ts. Goes: lines 35–46 and 70–73. Evidence: their definitions are their only hits. Tests: none.
- **fe-24.** `LandingPage.clickSignIn` and `LandingPage.disclaimer`, e2e/pages/landing.page.ts. Goes: lines 16–20 and 24–27. Evidence: no call of either. Tests: none.
- **fe-25.** `WizardPage.getCurrentStep`, e2e/pages/wizard.page.ts:54–58. Goes: lines 54–58. Evidence: its definition is its only hit. Tests: none.
- **fe-26.** The axe-core devDependency, package.json:39. Goes: package.json:39 and package-lock.json:29, the root package's entry for it, and no other line of the lock; `node_modules/axe-core` stays there through vitest-axe. Evidence: no import; a comment in accessibility.test.tsx names it. Tests: none.

**Components and copy the owner ruled dead (answer 2)**

- **fe-27.** `FramingLine`, src/components/wizard/FramingLine.tsx. Goes: the file. Evidence: only frame.test.tsx names it. Tests (R3): `src/components/wizard/__tests__/frame.test.tsx` loses its import (line 5), the test "FramingLine renders its child as help text" (29–34) and its render in "with the four together" (117), whose title stays (Rulings).
- **fe-28.** `SectionIntro`, src/components/wizard/SectionIntro.tsx. Goes: the file. `SECTION_INTRO_TIME` and `SECTION_INTRO_PAUSE` stay (LastFewYears1Step reads them), as does the `.section-intro` class (DebtorInfoStep uses it). Tests (R3): frame.test.tsx loses its import (line 4), line 13, the test "SectionIntro prints what the step asks, why, how long and that the filer can pause" (18–28) and its render in "with the four together" (112–116). With fe-27, frame.test.tsx's hunks are lines 4–5, 13, 18–34 and 112–117.
- **fe-29.** `UPL_GENERAL_DISCLAIMER`, src/constants/upl.ts:14–19. Goes: lines 14–19 (its doc comment, the constant and a blank line). Evidence: no component renders it; only two tests import it. Tests (R3, a sample value moved inline): `src/components/compliance/__tests__/UPLDisclaimer.test.tsx:4` and src/test/accessibility.test.tsx:35 each replace the import with a local four-line `const UPL_GENERAL_DISCLAIMER` holding the same three sentences: in UPLDisclaimer.test.tsx line 4 becomes a blank line and the constant; in accessibility.test.tsx line 35 goes, and the constant and a blank line follow line 47, the blank line after the last import; reading-level.test.ts scores every `UPL_` export through `import * as upl`, so its case `'upl.UPL_GENERAL_DISCLAIMER'` goes with no edit.
- **fe-30.** `WIZARD_TITLE`, `WIZARD_SUBTITLE`, `WIZARD_HELP_TEXT`, `WIZARD_LOADING` and `WIZARD_ERROR_TITLE`, src/constants/copy.ts:19–20 and 24–32. Goes: those lines; `LOADING_YOUR_INFORMATION` and its comment (21–23) stay. Tests (R3): reading-level.test.ts scores every export of copy.ts, so its cases for `WIZARD_SUBTITLE` and `WIZARD_HELP_TEXT` go with no edit.
- **fe-31.** `STEP_LABELS`, src/constants/copy.ts:33–45. Goes: lines 33–45 (its header, the object and a blank line). reading-level.test.ts:87's comment naming it stays (Rulings). Tests: none.
- **fe-32.** The landing page's nine sentences (`LANDING_TITLE`, `LANDING_SUBTITLE`, `LANDING_CARD_FREE_TITLE`, `LANDING_CARD_FREE_TEXT`, `LANDING_CARD_SECURE_TITLE`, `LANDING_CARD_SECURE_TEXT`, `LANDING_CARD_INFO_TITLE`, `LANDING_CARD_INFO_TEXT`, `LANDING_DISCLAIMER`), src/constants/copy.ts:46–72. Goes: lines 46–72, the whole section; with fe-30 and fe-31, copy.ts's hunk is lines 24–72. Tests (R3): reading-level.test.ts's six cases for `LANDING_TITLE`, `LANDING_SUBTITLE`, `LANDING_CARD_FREE_TEXT`, `LANDING_CARD_SECURE_TEXT`, `LANDING_CARD_INFO_TEXT` and `LANDING_DISCLAIMER` go with no edit.
- **fe-33.** `DASHBOARD_TITLE`, `DASHBOARD_UPL_TITLE` and `DASHBOARD_EMPTY`, src/constants/copy.ts:77–80 and 83–84. Goes: those lines; the header and `DASHBOARD_ERROR` stay. Tests (R3): reading-level.test.ts's case for `DASHBOARD_EMPTY` goes with no edit.
- **fe-34.** `MEANS_TEST_CALCULATING`, src/constants/copy.ts:116–117. Goes: lines 116–117. Tests (R3, an owner-ruled name in a protected file): src/test/upl-means-test-copy.test.ts drops it from `NAMES` (line 233) and its assertion (332), and the two filters that left it out (803–805 and 845–847) keep only `MEANS_TEST_INCOME_LABEL`, which prettier joins into one line each; its four generated cases go.
- **fe-35.** `MEANS_PAGE_LOADING`, src/constants/copy.ts:241–243. Goes: lines 241–243 (its counsel mark, the constant and a blank line). Tests (R3, an owner-ruled name in a protected file): upl-means-test-copy.test.ts drops it from `NAMES` (line 131) and from `EXACT_WORDS` (576); its six generated cases go.
- **fe-36.** `AUTH_LOGIN_TITLE`, `AUTH_LOGIN_SUBTITLE`, `AUTH_REGISTER_TITLE` and `AUTH_REGISTER_SUBTITLE`, src/constants/copy.ts:782–793. Goes: lines 782–793 (the header, the four constants and their blank lines). Tests (R3): reading-level.test.ts's cases for the two subtitles go with no edit.
- **fe-37.** `ERROR_NETWORK` and `ERROR_SESSION_EXPIRED`, src/constants/copy.ts:798–800 and 804–806. Goes: those lines; the header and `ERROR_GENERIC` (801–803) stay. Tests (R3): reading-level.test.ts's two cases for them go with no edit.

**Comments that name a deleted name (Rulings: comments)**

- **fe-39.** src/components/wizard/steps/FilingFeeStep.tsx:116–117, the comment that explains only why the step doesn't use `filing-fee-page`. Goes: both lines.
- **fe-40.** src/components/wizard/steps/ExemptionsStep.tsx:114–115, the same comment. Goes: both lines.
- **fe-41.** src/components/wizard/steps/MeansTestStep.tsx:63–64. Goes: the comment's first sentence; the two lines become `// \`means-test-page\` keeps the 44px boxes.`

The 37 backend test files the frontend unit runs (frontend gate 7) are listed in `$PROOF/dryrun/frontend/backend-readers.txt`: each reads a frontend file by path. test_means_case_files.py is one of them and also a backend row (br-new-2): the backend unit changes it, and the frontend unit only runs it.

## Kept, with the reason (the survivors S2 must not count as new)

A finder sees each of these as dead or unused. Each stays, for the reason given. Task 6 Step 2's finder run gets this list, and an item here is not new.

- **Live, read by a string:**
  - `test_completion.py`'s `SPOUSE_ENTRY_UNANSWERED`, `SPOUSE_CURRENT_NOT_GIVEN`, `SPOUSE_ASSISTANCE_UNANSWERED` and `SPOUSE_CASH_AMOUNT_MISSING`, read by `globals()["SPOUSE_" + name]`;
  - forms/constants.py's `_UPL_DISCLAIMER`, which content's `check_reading_level` imports and the audit's UPL tests read;
  - `JSONFormatter`, `RequestIDFilter`, `RequestIDMiddleware` and `upl_aware_exception_handler`, named by dotted strings in config/settings/base.py;
  - `PropertyAffairsAnswers.TEXT_CEILING`, `SHAPED_CEILING` and `ROW_CEILING`, read by `getattr` in test_property_affairs_answers.py and test_affairs_frontend_copy.py, and relied on by serializers.py;
  - `Codebtor.JSON_ANSWERS` and `DebtInfo.JSON_ANSWERS`, read by `getattr(type(row), "JSON_ANSWERS")` in serializers.py;
  - the CSS classes `button--lg` and `form-card--generated`, `--downloaded` and `--filed`, whose names Button.tsx and FormCard.tsx build from strings;
  - react.svg, the favicon index.html names.
- **Aliases live code reads, left for pass 2** (Rulings: aliases): `LINE_WIDTH` (forms/services/sheets.py), `GATE` (intake/completion.py), `_CHOSEN_INTENTIONS` (intake/intentions.py), `DETAIL_LANDLORD` and `CELL_LABELS` (intake/petition.py), `ExecutoryContract.LEASE_KINDS`.
- **Aliases in protected test files** (8.1): `db_test` (test_polish_checks.py) and `ROOT = settings.BASE_DIR` (test_step_12_counsel_marks.py).
- **Not aliases:** `ROOT = settings.BASE_DIR.parent` and `REPO = settings.BASE_DIR.parent` in the forms and seed tests, each a computed path its own file reads; `other_client`, the unused half of a tuple unpack.
- **Left for pass 2:** the providers' `json_mode` parameter and the branches only `classify` reached (openai_provider.py and gemini.py).
- **Left for pass 3:** the `filer_session` fixture (intake/tests/conftest.py), which three test files define again in its place.
- **Pins** (section 6, Appendix A):
  - backend: `PetitionAnswers.RADIO_KEYS`, `CLAIM_LISTS`, `ROW_KEYS`, `OUTCOMES`, `rebuttal_figure`, `qualified_name`;
  - frontend: IntakeContext's `meansTestResult`, `PETITION_ROW_NOUNS`, `firstBusinessDayFrom`, `FORM_108_TITLE`, `FORM_106I_LINE_13_NO`, `FORM_106J_LINE_24_NO`, the means sentences pinned to the server's or imported by E2E (`MEANS_LINE_MISSING`, `MEANS_PAIR_REFUSAL`, `MEANS_SUPP_PAIR_REFUSAL`, `MEANS_MILITARY_OPEN`, `MEANS_LINE_43_POINTER` and the rest Appendix A names), the `PETITION_DETAIL_*` and `SCHEDULE_I_DETAIL_*` sentences (test_petition_frontend_copy.py and test_schedule_i_frontend_copy.py read them by prefix, and upl-petition-copy.test.ts counts them), `SCHEDULE_I_TEXT_LABELS`, `AFFAIRS_DETAIL_L27_EIN_SAME`.
- **Used:**
  - `FieldSpec.required`, which every schema carries and `FieldSpec(**field_data)` takes;
  - the `MeansTestCalculator` re-export, which the views and tests import from the package;
  - means_lines' `line_21`, `line_23`, `line_26`, `line_28`, `line_29` and `line_30`, dataclass fields the form cells read, and `__reduce__`, a protocol method;
  - `h5_rows`, `LINE_10_SOURCE`, `LINE_BY_SOURCE`, `WIDGET_CASES`, `DEFECT_CLASSES` and the helpers of builders.py and polish_builders.py, which other test modules import;
  - the `district`, `user` and `session_with_debtor` fixture imports a few test modules carry, which an imported fixture such as `above` needs in the module's namespace;
  - App's default export, which main.tsx and App.test.tsx import;
  - every export knip's production mode lists that its own file reads, or that tests import (8.1: "An export used in its own file and imported by a test stays"), such as client.ts's `setAccessToken`, `setRefreshToken`, `clearTokens`, `intakeAPI` and `formsAPI`, personas.ts's `REVIEW_ANSWERS`, `LienKind` and its other types, and upl-claims-copy.test.ts's `OTHER_CLAIM_SENTENCES`;
  - the 16 files knip's production mode lists as unused, every one test support (E2E page objects and fixtures, MSW handlers, test harnesses) that the tests import.
- **Model field choices** (R6): `DocumentType` and `DocumentStatus`'s members, `BANK_STATEMENT`, `BALANCE_SHEET` and `PROFIT_LOSS` among them, which vulture reports once br-18 to br-20 go; three model fields take them as `choices=`.
- **Protected** (8.3): `User.has_valid_upl_agreement` and its test.
- **Section 6:**
  - the `regenerate` and `mark_downloaded` actions and the session summary endpoint;
  - `GeneratedForm.pdf_file_path` and the serializer's `form_type_display` and `status_display` (DIG-660);
  - the J1 legacy columns and their readers;
  - `DebtorInfo`'s columns, `AdversaryProceeding` and `IngestedAggregate.value`;
  - the settings DIG-652 lists;
  - the `ingested` source type, `fix_for`'s /documents branch and `PAGE_LINK_LABELS['/documents']`;
  - the provenance tools and `SOURCE_URL`;
  - migrations;
  - the browser's copies of server rules and their case files;
  - DIG-649's behavior.
- **Dependencies reached another way:**
  - django-phonenumber-field (users/models.py and users migration 0001 import it);
  - `ipython` and `django-extensions` (development tools);
  - psycopg2 (the database backend);
  - gunicorn (Dockerfile.heroku);
  - black, ruff and pre-commit (command-line tools);
  - `@types/node` (tsconfig.node.json);
  - `@vitest/coverage-v8` (vitest.config.ts's provider).
- **Framework entry points:** AppConfig classes, management command methods, pytest fixtures taken as parameters, autouse fixtures, model fields (R6) and DRF actions.
- **Asked** (Rulings): backend/manage_wrapper.py, scripts/setup-global-precommit.sh, scripts/setup-linting.sh, the repository root's package-lock.json, frontend/public/vite.svg and backend/conftest.py's two stale `collect_ignore` names, until the owner answers.

---

## Template 1: the unit brief

Copied from the pilot's plan, with pass 1's changes:

- one brief per unit;
- each unit has its own gates;
- the table replaces the pilot's file list;
- the frontend brief installs and removes packages in its own worktree.

The coordinator fills each `<…>` and keeps the filled brief outside the repository.

```text
# Unit brief: <unit> (<Plane id>)

You are one agent working one unit of the step 5 refactor's pass 1, dead code (design: docs/superpowers/specs/2026-12-22-step5-refactor-design.md, sections 5, 6 and 8.1, and R1 to R3). You change only the files below, and only in your worktree.

## Where you work

- Worktree: <UNIT>, on branch <branch>, cut from develop at <BASE>.
- Your shell starts somewhere else, and `cd` does not carry from one command to the next. Start EVERY command with `cd <UNIT> && ` (or `cd <UNIT>/backend && `, `cd <UNIT>/frontend && `), and give every file tool an absolute path under <UNIT>. Never read or write another worktree or checkout.
- Git: /opt/local/bin/git only, one git command per call, after the `cd`.
- `sed` here is GNU sed: edit in place with `sed -i`, with nothing after the `-i`.
- Compare files with `/usr/bin/diff` or `/usr/bin/cmp`: a command hook rewrites a bare `diff`, and the rewritten one has reported two different files as identical.
- Write no helper scripts; a one-line shell command is fine.
- First: `mkdir -p <UNIT>/backend/logs`.

## The changes

<the unit's table from the plan, each row with its file, its lines at <BASE> and what replaces them>

When a change leaves something unused that the table doesn't name (an import, a blank line, an emptied `__all__`), remove it too and list it in your report under extra_edits. Nothing else changes: don't reformat, reorder or tidy anything near them, apart from what pre-commit rewraps (backend gate 5, frontend gate 8).

A test changes only as its row says: it follows a deleted name to the live name with its assertions unchanged (R2), or it loses a deleted name's test, list entry or count, or keeps a deleted name's sample value inline (R3). Never weaken or delete any other assertion.

<frontend only:>
After the code changes, remove the axe-core devDependency:

- `cd <UNIT>/frontend && npm uninstall axe-core`;
- `cd <UNIT> && /opt/local/bin/git diff --stat -- frontend/package.json frontend/package-lock.json`: 2 files changed, 2 deletions(-);
- `cd <UNIT> && /opt/local/bin/git diff -- frontend/package-lock.json`: only line 29, the root package's `"axe-core": "^4.11.1",`, goes; `node_modules/axe-core` stays, since vitest-axe installs it;
- then `cd <UNIT>/frontend && rm -rf node_modules && npm ci > <PROOF>/agent-npm-ci.log 2>&1; echo "exit=$?"`: `exit=0`.

Run every gate on that fresh install.
</frontend only>

## Tickets this unit closes

<the Plane ids, or "none">

## Gates

Give each gate's shell call a 600000 ms timeout: the default stops a call after 2 minutes. Every gate must pass before you commit, except backend gate 2 under its own rule below. Each expected line below is what the coordinator recorded at <BASE> before you started, less the tests the table deletes.

A run's tail can end with a library warning, so its summary line could be lost: each test gate writes its output to a file and prints only the exit status and the summary line. Report those two lines for each.

A gate marked "in the background" can outlast one shell call: the dry run's backend gate 1 took 17 minutes at a high load. Start it with the Bash tool's `run_in_background` set; its command appends an `exit=` line to its log. Then check it with calls like `sleep 240; tail -c 300 <its log>` until the `exit=` line appears, and take the summary line from the log. Run one test gate at a time.

<backend:>
1. In the background: `cd <UNIT>/backend && . <PROOF>/env.sh && nice -n 10 <PY> -m pytest <each touched test file that still exists, written out> -n 2 -q -p no:cacheprovider > <PROOF>/agent-gate1-backend.log 2>&1; echo "exit=$?" >> <PROOF>/agent-gate1-backend.log`. Then `tail -1 <PROOF>/agent-gate1-backend.log` and `/usr/bin/grep -E '[0-9]+ (passed|failed|error)' <PROOF>/agent-gate1-backend.log | tail -1`: `exit=0` and <the expected summary>. Write the paths out: zsh doesn't split one variable holding several.
2. First read the 1-minute load (`sysctl -n vm.loadavg`). If it is above 10, don't run gate 2: report it as not run, with the load, and go on to gate 3. Otherwise run `cd <UNIT>/backend && . <PROOF>/env.sh && /opt/local/bin/gtimeout 540 nice -n 10 <PY> -m pytest -m "not slow" -n 4 --dist load -q > <PROOF>/agent-gate2.log 2>&1; echo "exit=$?"; /usr/bin/grep -E '[0-9]+ (passed|failed|error)' <PROOF>/agent-gate2.log | tail -1`: `exit=0` and <the expected summary>, 0 failed, 0 errors. `exit=124` means it ran out of time: don't run it again; report it as not run, with the time it ran, and go on. Gate 2 not run never stops the commit, the push or the draft PR: the coordinator runs it, and it must pass before the PR is marked ready.
3. `cd <UNIT>/backend && . <PROOF>/env.sh && <PY> manage.py check --settings=config.settings.test`: <the output recorded at BASE>.
4. `cd <UNIT> && uvx ruff@0.8.5 check backend/`: "All checks passed!". Run no formatter by hand: pre-commit's black (gate 5) formats backend/ only, and the generator tools under data/ are not formatted in this repository, so formatting one would rewrite the whole file.
5. `cd <UNIT> && PRE_COMMIT_HOME=<PROOF>/pre-commit uvx pre-commit run --files <each changed file that still exists>`: every hook Passed or Skipped, and no file changed. If black or ruff rewrites a file (a long line after `D(` became `Decimal(`, say), check with `cd <UNIT> && /opt/local/bin/git diff <that file>` that the rewrite only moves whitespace and line breaks in lines you changed, list it under extra_edits, and run gate 5 again: the second run must change nothing.
6. `cd <UNIT>/backend && . <PROOF>/env.sh && <PY> manage.py makemigrations --check --dry-run --settings=config.settings.test`: "No changes detected".
7. `cd <UNIT>/backend && . <PROOF>/env.sh && "<PY>" "<URLS>" --settings config.settings.test > <PROOF>/urls-head.txt`, then `/usr/bin/diff <PROOF>/urls-base.txt <PROOF>/urls-head.txt`: no output. The scaffolds' includes held no route.
8. `cd <UNIT> && /opt/local/bin/git status --porcelain > <PROOF>/agent-status-before-gen.txt`, then `cd <UNIT>/backend && . <PROOF>/env.sh && nice -n 10 <PY> ../data/forms/field_index/tools/build_form_107.py`: it prints `bindings for form_107: 495; addendum rows: 492`. Then `cd <UNIT> && /opt/local/bin/git status --porcelain > <PROOF>/agent-status-after-gen.txt` and `/usr/bin/diff <PROOF>/agent-status-before-gen.txt <PROOF>/agent-status-after-gen.txt`: no output. The tool rewrote its files byte for byte (R5).
</backend>

<frontend:>
1. In the background: `cd <UNIT>/frontend && nice -n 10 npx vitest run <each touched test file that still exists, written out> --maxWorkers=2 > <PROOF>/agent-gate1-frontend.log 2>&1; echo "exit=$?" >> <PROOF>/agent-gate1-frontend.log`. Then `tail -1 <PROOF>/agent-gate1-frontend.log` and `/usr/bin/grep -E 'Tests +[0-9]+' <PROOF>/agent-gate1-frontend.log | tail -1`: `exit=0` and <the expected summary>.
2. `cd <UNIT>/frontend && npm run lint`: exit 0, no errors.
3. `cd <UNIT>/frontend && nice -n 10 npx tsc -b`: exit 0.
4. `cd <UNIT>/frontend && npm run build`: exit 0.
5. `cd <UNIT>/frontend && npx tsc --noEmit --skipLibCheck --strict --target es2022 --module esnext --moduleResolution bundler --esModuleInterop --resolveJsonModule --types node e2e/playwright.config.ts e2e/journeys/*.ts e2e/pages/*.ts e2e/fixtures/*.ts`: no output, exit 0. Nothing else type-checks E2E.
6. `cd <UNIT>/frontend && npx playwright test --list -c e2e/playwright.config.ts`: "Total: 9 tests in 8 files". It lists the journeys without starting the app.
7. The backend tests that read frontend files, in the background: `cd <UNIT>/backend && . <PROOF>/env.sh && nice -n 10 <PY> -m pytest <each file of the plan's list, written out without its leading backend/> -n 2 -q -p no:cacheprovider > <PROOF>/agent-gate7.log 2>&1; echo "exit=$?" >> <PROOF>/agent-gate7.log`. Then `tail -1 <PROOF>/agent-gate7.log` and `/usr/bin/grep -E '[0-9]+ (passed|failed|error)' <PROOF>/agent-gate7.log | tail -1`: `exit=0` and <the expected summary> (the dry run: 1,411 passed, in 298 s).
8. `cd <UNIT> && PRE_COMMIT_HOME=<PROOF>/pre-commit uvx pre-commit run --files <each changed file that still exists>`: every hook Passed or Skipped, and no file changed. If prettier or eslint rewrites a file, check with `cd <UNIT> && /opt/local/bin/git diff <that file>` that the rewrite touches only lines you changed, list it under extra_edits, and run gate 8 again: the second run must change nothing.
</frontend>

Don't run the whole suite: the coordinator and CI run it.

## Commit, push and PR

1. `cd <UNIT> && /opt/local/bin/git add -A -- <each of the unit's paths, written out>`, then `cd <UNIT> && /opt/local/bin/git status --porcelain`: exactly the table's files (D for a deleted file, M for the rest), and nothing else.
2. `cd <UNIT> && /opt/local/bin/git commit --no-verify -F <PROOF>/commit-msg-<unit>.txt`. Add no Co-Authored-By or other trailer.
3. `cd <UNIT> && /opt/local/bin/git log -1 --format=%B`: the message file's text, with no trailer. If a trailer is there, the commit isn't pushed yet, so `cd <UNIT> && /opt/local/bin/git commit --amend --no-verify -F <PROOF>/commit-msg-<unit>.txt` once and check again.
4. Before the push, the check that keeps a leak off GitHub: `cd <UNIT> && /opt/local/bin/git diff <BASE> HEAD | /usr/bin/grep -c -i -F -f <PROOF>/leak-patterns.txt` prints <4 (backend: the `users` app's path and its route, which a pattern matches by accident) or 0 (frontend)>. It prints a count only: never print the patterns file or the lines it matches. If the count differs, don't push: stop and report it. Also report `cd <UNIT> && /opt/local/bin/git rev-parse 'HEAD^{tree}'`; a tree that differs from <the dry run's tree hash> doesn't stop the push.
5. `cd <UNIT> && /opt/local/bin/git push -u origin <branch>`.
6. `cd <UNIT> && gh pr create --draft --base develop --head <branch> --title "<title>" --body-file <PROOF>/pr-body-<unit>.md`.

If a push or `gh pr create` is refused, stop there and say so in your report: the coordinator takes it over.

## Never

- Edit CLAUDE.md or any file the table doesn't list (beyond what its changes strand), or delete a test the table doesn't name.
- Call Serena, run docker compose or any E2E journey, or install anything into <PY>'s environment. The frontend brief's npm commands run in your worktree only.
- Use git stash or `git -C`, amend a pushed commit, force-push, or push to develop, main or prod.
- Switch branches or add worktrees, or touch another worktree.
- Mark the PR ready, or merge.

## Report

Status (DONE, BLOCKED or NEEDS_CONTEXT), the commit SHA, each gate's summary line, the PR URL, extra_edits, and anything refused or unexpected.
```

## Template 2: the PR body

```markdown
## What changed

<one paragraph: what the PR deletes, from which side, which of the owner's four groups it takes, and that no function changes>

## Each deletion and its evidence (design 8.1)

<for each row of the table: where it was; the word-match search across every tracked file, with any hits outside docs/superpowers; the string routes checked and what each found; the coordinator's Serena check (backend)>

## How the tests meet the rules

- R2: <each test that follows a deleted name, the live name it now uses, and that its assertions are unchanged; or "none">.
- R3: <each test, entry or sample value that goes or moves with a deleted name>. The tests that go: <n>, listed under "Tests removed".
- Dead test helpers deleted: <list; or "none">. No assertion changes.

## Tests removed

<the expected-removed list, grouped by file>

## Kept, with the reason

<the plan's survivors on this side: pins, live names reached by string, branches left to pass 2, API surface, and the files asked about>

## Local gates

<each gate as it runs from the repository, with no cd, env file, interpreter or worktree path, and its summary line; and the coordinator's runs>

## CI proof

Baseline: develop's push run <id> on <sha>, the commit this PR's run <id> merged into.

- Tests: junit-compare matches the baseline less exactly the <n> expected removals for the main run (<cases> cases), and matches the postgres job unchanged (<m>).
- Coverage: coverage-diff-check exits 0. Lines-valid <a> → <b> and lines-covered <c> → <d>: the removed and added lines of the diff, plus exactly the <k> expected live lines that only deleted tests covered, <list>.
- Frontend: <files> files, <tests> tests, all passed; E2E 9 passed.
- Wall time: <minutes>, <per job>.

## Reviews

- Fresh Claude reviewer: <verdict>.
- Cross-model review (agy, <model>): <verdict>.
- The repo's Claude review: <verdict>.

## CLAUDE.md lines this makes stale

<list; or "None.">

## Plane

<ticket ids>

<the harness's attribution footer for pull requests; the commit message carries none>
```
