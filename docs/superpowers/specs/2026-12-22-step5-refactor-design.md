# Step 5's refactor: faster CI, dead code, simpler code and tests

**Status:** draft, for the owner's approval; the owner's answers to the builder check are folded in (section 12). **Date:** 2026-12-22. **Base:** develop at d2ca6cf8.

## 1. Why

Step 5 is the last step before DigniFi's first full production deploy, and it runs in batches (owner, 2026-12-21). This refactor comes first: faster CI as its own small batch, then a pilot and three passes. The identity and data-at-rest encryption work comes after it, then an adversarial security audit and its fixes. Each of those gets its own design.

The refactor goes first so the later batches, the audit above all, work on less code with a clearer structure, and on a test suite that answers faster. Today a pull request waits 48 to 70 minutes for CI, most of it the backend tests, and every later batch pays that on every PR.

In the owner's words: "simplify the full stack + testing and eliminate dead code without changing function + reducing the timing constraints in CI."

## 2. Goals, non-goals, anti-goals

**Goals**

- G1. CI finishes sooner on every PR, running the same tests with the same results and coverage.
- G2. No dead code in the backend, the frontend, the generator tools or the tests, except what section 6 keeps on purpose.
- G3. Simpler code across the stack: less duplication, flatter functions, existing helpers reused, with tests added first wherever a change would touch behavior no test pins (answer 1).
- G4. Simpler and faster tests that still prove everything they prove today.
- G5. No change in function (section 5).

**Non-goals**

- New features, behavior changes or bug fixes. A bug found along the way is filed in Plane, never fixed in a refactor PR.
- Migrations, model field changes, settings changes (except CI's own, and taking the two scaffold apps out of `INSTALLED_APPS`, answer 2), and removing API endpoints, even unused ones.
- Any change to the words a filer reads or to what a form prints.
- Anything from step 5's later batches: encryption, authentication, the audit.
- Folding the browser's deliberate copies of server rules, which Continue needs. Step 11's copies of step 10's modules are a different case: pass 2 folds them (answer 3).

**Anti-goals.** A PR that does any of these fails, even with green CI:

- It changes what a filer sees, what the API accepts or returns, what a form prints or what is stored, or the order or wording of any of them.
- It makes CI faster by running fewer tests: skipping or deselecting any, lowering the 90% coverage floor, or dropping the postgres leg or E2E.
- It removes or weakens a test that is the only proof of a behavior.
- It merges or removes a protected test (section 8.3: security, IDOR, encryption, UPL, log leaks), except a case or entry that pins only a name the owner ruled dead (8.1).
- It touches the owner's own compose stack (project forms-step4b-ii) or the forms-step3e1 worktree.

## 3. What exists today

**Code at d2ca6cf8.** 82,027 lines of code in 369 files: backend 30,668, frontend 39,831, generator tools (data/forms/field_index/tools) 11,528. Tests are 140,246 lines: backend 85,362, frontend 52,929, plus test data. E2E is 4,556 lines and migrations 8,277. JSON data (schemas, field indexes, audit rows, case files) is 159,344 lines.

**Largest files.** Backend: intake/serializers.py 2,586 lines, intake/models.py 2,268, forms/services/derivations.py 2,152, intake/management/commands/seed_demo_data.py 2,108. Frontend: constants/copy.ts 3,159, constants/formText.ts 1,969, styles/global.css 1,919, pages/IntakeWizard.tsx 1,892, types/api.ts 1,704. Generator: build_form_107.py 3,061.

**Complexity.** Ruff's C901 flags a function above 10; 29 non-test backend functions are above it. The worst: `validate_schema` (forms/schema.py) at 124, `save_means_answers` (intake/means_page.py) 31, `_resolve_parts` (forms/services/fill_resolver.py) 30, `waiver_gaps` (intake/fee_gaps.py) 28, `IntakeSessionViewSet.exemptions` 23, `IntakeSessionSerializer.update` 22. No complexity check runs on the frontend. ESLint's built-in `complexity` rule, run once from the command line at 10 with no config change, flags 83 non-test functions in 59 files, 27 of them above 20; the worst are `saveCurrentStepData` in IntakeWizard.tsx (82), the debt rows' render in DebtsStep.tsx (62) and the `IntakeWizard` and `FormDashboard` components (47 each). ESLint also counts `&&`, `||`, `??` and `?:`, which JSX uses heavily, so its scores run higher than C901's and the two aren't compared.

**Dead code is small.** A read-only recon on 2026-12-22 listed candidates in four areas, and a skeptic per area tried to prove each one still used. Confirmed dead: intake 7 items, forms 4, the rest of the backend with config and the generator tools 21, the frontend with E2E 18. Used only by tests: 4, 3, 8 and 3. The skeptics found 13 more that the finders missed, mostly comment-only scaffold files, settings nothing reads and MSW handlers that serve only dead client methods. By the finders' estimates everything removable comes to about 700 lines, under 1% of the code. Appendix A lists every item with its verdict.

**CI** (.github/workflows/ci.yml). The last 12 runs took 47.9 to 70.3 minutes, median 49.7. The critical path is Backend Tests (42.0 to 64.7 minutes, median 44.6), then E2E (4.4 to 6.2), which starts only when the backend tests end. Inside Backend Tests:

- one pytest process with `--cov` (floor 90%) on SQLite runs 15,469 tests in 35.7 to 55.8 minutes, on a runner documented at 4 vCPUs;
- a second process runs the 84 postgres-marked tests against Postgres in 5.1 to 8.3 minutes. Collecting and deselecting the other 15,469 takes under 5 seconds of that and setting up the test database about 14; the 84 tests take the rest (run 50943619762, read while planning the CI batch);
- all setup together (containers, apt, pip with its cache) takes about a minute.

Run times are bimodal: about 36 or about 55 minutes of pytest for the same tests, which points at the runner's hardware rather than the code. Frontend Tests (4.2 to 7.1 minutes), both lints and the security scan run in parallel and never set the wall time. There is no concurrency group, so a superseded push still runs to the end, and every merge to develop runs CI again. Promoting develop to main reruns the whole CI on a commit that already passed on develop. No CI step runs the TypeScript compiler: `tsc -b` runs only in the Heroku build (Dockerfile.heroku), so a type error first shows up at deploy (DIG-651). It passes today: `tsc -b --force` at d2ca6cf8 exits 0 with no errors. The ruleset blocks only deletion and force-push; no status check is required.

**Tests.** Backend: 15,553 collected tests (3,449 test functions in 253 files, 624 parametrize lines); 41 files are marked slow. Frontend: 111 test files. E2E: 8 journeys. Some backend tests depend on order. A transactional test's teardown empties every table, migrated rows included, and pytest-django 4.9.0 sorts the collected tests so plain db tests run first, then transactional ones, then tests with no database (its plugin's `pytest_collection_modifyitems`). Fixtures in the root conftest.py put rows back (`poverty_2026`, `filing_fee_2023`, `amendment_fees`, `exemption_catalog_2026`, `means_standards_2026`, `section_104_2025`), and an autouse fixture there pins the fill date to 2026-10-16. Backend coverage is measured by lines only; the frontend has no coverage run (vitest.config.ts names the v8 provider, which isn't installed).

**What holds code in place.** A refactor must keep each of these true:

- Tools write 14 of the 21 form schemas, 5 limits files, 6 field indexes, the audit rows in step2_verification.json and known_defects.json. Some tests compare their output byte for byte.
- 14 shared case files (`*Cases.json`, `*Case.json`) run in both the backend and the frontend. 11 backend `*frontend_copy*` tests read frontend files. 16 frontend copy tests pin words, several through `import * as copy`, and reading-level.test.ts scores every export of copy.ts and upl.ts.
- Some tests find code by reading source: `test_only_calculate_routes` checks which files call `route_outcome`, `test_answer_records.py` checks by AST which functions read `AFFAIRS_CELLS`, and `test_rule_fixes.py` reads source and named frontend files.
- 1,310 lines carry a "DRAFT: counsel" mark, and some tests count the marks.
- The browser keeps deliberate copies of server rules: the gap checks, business days, the installment checks and linked payments. (Step 11's gap, body and Delete modules also copy step 10's on purpose, rulings PF-84 and T8-PF84, while the server already runs both steps through one function. These are not kept: pass 2 folds them, answer 3.)
- The root CLAUDE.md (48,235 words) documents nearly every module.

**The machine.** One Mac with 4 cores, 8 threads and 64 GB, shared with other work. Its load is often 10 to 15 and has reached 117; during this design's read-only recon, nine agents and their searches drove it to 73. Colima's VM runs another compose stack, which holds ports 8000 and 5432, so nothing in this refactor runs compose or a local E2E, and the machine's Postgres servers aren't used for tests. The worktree virtualenvs use Python 3.11, as CI does. Free disk: the repository's volume 29 GB, the system disk 26 GB, the external drive the owner chose for worktrees 1.9 TB.

## 4. Approaches

1. **By kind of change, then by area** (picked). CI first, then a one-unit pilot, then three passes in order: dead code, simpler code, simpler tests. A PR changes code or tests, never both, so the unchanged tests prove a code PR kept behavior, and coverage proves a test PR kept its proof. It makes the most PRs, so it spends the most CI time, which is why CI goes first.
2. **By area.** One PR per area doing all three at once: about a third as many PRs. But code and tests change in the same diff, so the tests can't vouch for the code, and a weakened test could hide a changed behavior that only a careful reviewer would catch.
3. **Hotspots only.** CI, the four worst functions, the biggest files, the unused exports and the open cleanup tickets. The quickest route to the security work, but not the full stack the owner asked for.

The owner picked 1 on 2026-12-22.

## 5. "No change in function": the rules

Function is what a filer or an API client can observe: each screen and word, each API endpoint, reply and status code, each printed form value, what is stored, what errors and logs say, the order things come in, and what is locked and when.

- R1. A PR changes code or tests, never both, except as R2 and R3 allow.
- R2. A code PR may touch a test only to follow a rename, a move or a deletion of the code the test names: an import, a symbol, a patch target such as `"apps.districts.dated_tables._today"`, or the expected location in a test that finds code by reading source (section 3). It never changes what a test asserts about the code or the data it asserts on. A source-reading test must still find the same number of uses after the move, so it can't pass by finding nothing. The unchanged assertions are the proof.
- R3. A dead-code PR deletes the tests of the code it deletes, and only those. That includes taking a deleted name out of a test that pins a list or a count of names. Where a test also asserts on live code, only the lines that use the deleted code go, and its other assertions stay unchanged. Where a test uses a deleted name only as sample input for live code, the PR moves the value into the test unchanged, so the test still renders and asserts the same thing. A protected test (8.3) is never deleted this way: if it is the only user of dead code, the code stays, unless the owner ruled that code dead (answer 2); then only the protected test's entries for that name go. Outside a file whose purpose is a protected kind of test (8.3), a test file's own dead code, a helper or constant no test uses or an import nothing reads (8.1), goes in a dead-code PR too, though it tests no deleted code: deleting it changes no assertion, which is what R1 protects (the pilot's reading, PR #85).
- R4. A test PR changes no code. Its proof has three parts. First, every line and branch the area's tests covered is still covered: the same set or more, not just the same percentage. It is measured by running the area's tests on one commit before and after, with coverage taken over the whole backend (`--cov=apps --cov=config`) or the whole of frontend/src, not only the area's own code, so a removed test's coverage of another area can't vanish unseen. Second, each test it removes or merges is mapped to the test that still covers that case, with the line. Third, a merged test keeps every assertion of the tests merged into it. Backend branch coverage is measured with `--cov-branch` on the command line. The frontend uses the v8 provider vitest.config.ts already names, added as a dev dependency in the CI batch. E2E and the generator tests have no code coverage: an E2E change keeps every journey and maps each removed assertion to one that remains, and every generator's byte-for-byte comparison must still run.
- R5. A generated file changes only by running its generator, and refactoring a generator must leave its output byte-identical.
- R6. No migrations, no model field changes, and no settings changes except CI's own (the CI batch) and taking the two scaffold apps out of `INSTALLED_APPS` (pass 1, answer 2). Deleting commented-out code in a settings file changes no setting, so pass 1 may.
- R7. No change to copy.ts, formText.ts or any other text a filer reads, except deleting the constants no screen uses (pass 1, answer 2).
- R8. A pass starts from a green develop: every PR of the pass before it merged and develop's CI green.

## 6. Kept on purpose

These look unused and stay:

- The legacy columns kept until after the first production deploy (owner ruling J1): `IncomeInfo.monthly_income`, `monthly_rental_income`, `ExpenseInfo.vehicle_payment` and `other_property_mortgages`, and the code that reads them.
- What step 5's later batches change: `DebtorInfo`'s columns (DIG-653), with `household_size` and `filing_type`, which they drop; the `AdversaryProceeding` model (DIG-654); `IngestedAggregate.value` (DIG-278).
- API endpoints, including the ones the frontend never calls (`regenerate`, `mark_downloaded`, the session summary): an API client can call them, so removing one changes function. The security batch may remove them.
- Settings, including the ones nothing reads (R6). DIG-652 lists them for the security batch.
- Names only tests read, when those tests use them to pin something live: a schema's radios (`RADIO_KEYS`), the claims lists (`CLAIM_LISTS`), the means calculator's row keys (`ROW_KEYS`) and outcomes (`OUTCOMES`), the server half of a pinned browser copy (`rebuttal_figure`), the browser half of a server pin (`PETITION_ROW_NOUNS`). An alias of a live name doesn't count: its test follows to the live name (8.1).
- `User.has_valid_upl_agreement`: only a test uses it, but that test is protected (8.3), so both stay. The security batch may decide.
- The "supported and unused" ingested source type: the fill engine's `ingested` source, `fix_for`'s /documents branch and `PAGE_LINK_LABELS['/documents']`.
- The hand-run tools the field index's README cites as how its data was built (convert_schemas.py, form_ocr.py, ocr_crosscheck.py, tools/field_index.py) and each index tool's `SOURCE_URL`.
- Migrations.
- The browser's deliberate copies of server rules and their case files.
- The behavior left by ruling on the Filing fee and Exempt property steps (DIG-649's items).

## 7. The work, in order

### 7.1 The CI batch

One PR. It changes ci.yml, backend/requirements/test.txt, frontend/package.json's scripts and dev dependencies with frontend/package-lock.json, and pytest's settings in backend/pyproject.toml: no app code, and no test changes except the marker-list test below, if a hand-kept list is used. It also carries this design and its own plan, since it branches from feat/step5-refactor.

- **Run the backend tests in parallel** on the runner's 4 vCPUs. This is the one large lever: the coverage step is 36 to 56 of Backend Tests' 42 to 65 minutes. The parallel run must keep pytest-django's order in every process: plain db tests before transactional ones, because a transactional test's teardown empties the migrated rows (section 3). Two ways, the builder's choice:

  - pytest-xdist, which pytest-cov supports. Its documentation promises no order under `--dist load`; the current scheduler hands each worker its tests in collection order, which keeps the guarantee, but only as current behavior. `--dist loadfile` sends a file's tests to one worker together, which can break it, since pytest-django spreads a file's tests through the order. If xdist is used: `--dist load`, the version pinned like the other test dependencies, and accepted only after three consecutive CI runs give identical outcomes.
  - Shards across matrix jobs, each its own pytest process, so pytest-django's documented order holds inside it; a final job combines coverage and checks the floor. More YAML, a stronger guarantee.

  Use the second if xdist's runs differ at all.

- **Take the postgres leg off the critical path.** Run it as its own job beside the main one, or cut its collection another way, as long as the same 84 tests run and a postgres-marked test added in any file later is still picked up. Its collection takes under 5 seconds (section 3), so a job of its own is the change that counts. A hand-kept file list is allowed only with a test that checks it against the markers.
- **Cancel superseded runs on pull requests:** a concurrency group per PR with cancel-in-progress. Pushes to develop, main and prod are never cancelled.
- **Add the type check the Heroku build runs** (`tsc -b`) as a CI job, so a type error fails CI instead of the deploy (DIG-651). It passes at d2ca6cf8; if a later develop fails it, the fixes go in their own PR before the check is switched on, and each fix must leave the built JavaScript's behavior unchanged.
- **Add the frontend coverage provider** (`@vitest/coverage-v8`, which vitest.config.ts already names) as a dev dependency, so test PRs can measure frontend coverage (R4). CI's frontend job doesn't start running coverage.

The CI batch adds at most two dev dependencies, pytest-xdist if chosen and `@vitest/coverage-v8`, which the owner's request covers.

Considered and left out: more caching, since setup takes about a minute in total; dropping coverage on PRs, which would weaken the gate; skipping the rerun when main is fast-forwarded to a commit that passed on develop, since promotions are rare and main's own run is what people running DigniFi themselves look at; type-checking the E2E files, which no tsconfig includes and which may need fixes first (DIG-132).

Proof, in the PR body: the old run and the new run test the same code, on two commits of the PR that differ only in CI and dependency files, with develop unchanged between them. They report identical test IDs (in their JUnit files, and vitest's file list) and identical outcomes (passed, failed, skipped with the same reasons, xfailed), and coverage is equal or higher. The JUnit files stand in for sorted `pytest --collect-only -q` output, since `--collect-only` turns xdist off. Report the wall times of the CI runs before and after. No target is promised.

### 7.2 The pilot

One small dead-code unit goes through the real machinery before any fan-out. Pick one the skeptic confirmed dead, under about 200 lines, in one area, touching no shared file (CLAUDE.md, copy.ts, formText.ts, types/api.ts, api/client.ts, backend/conftest.py, apps/intake/tests/builders.py). The default candidate is the forms area's dead code (Appendix A): three unused test helpers, an admin.py holding one comment, and two functions only their own tests call (`qualified_name`, `_fits_explain_1`), about 40 lines with their tests.

The pilot settles:

- P1. **Worktrees on the external drive.** The coordinator creates the worktree with `git worktree add <external drive>/dignifi-worktrees/<unit> -b refactor/<unit> origin/develop`, and the agent edits, tests, commits, pushes and opens the PR from there. If the harness refuses edits outside .claude/worktrees, the next try is a WorktreeCreate hook, with the owner's OK since it changes Claude Code's settings. If neither works, the fallback is worktrees in .claude/worktrees on the repository's volume, a few at a time: 29 GB free, about 620 MB each with dependencies.
- P2. **The driver.** Either `/batch`, which the owner types, or a workflow the coordinator runs. `/batch`'s workers run a bare `gh pr create`, which would target main, and they run the code-review skill rather than `/simplify`, so its instruction must name `--base develop` and the review to run. A workflow takes the unit's brief directly, with no default to override. Pick the one that got the pilot through with fewer fixes, and record why.
- P3. **What `/simplify` reviews.** Whether it reviews whole files when given a path, or only a diff. If only a diff, the simpler-code pass finds its work by reading whole files and uses `/simplify` on its own diff.
- P4. **Dependencies in a worktree.** Either a fresh backend/.venv (Python 3.11) and `npm ci` in each worktree, or links to one prepared copy. Pick the one that runs the area's tests correctly, and record it.
- P5. **The whole PR path.** Local gates, the PR, green CI, the repo's Claude review workflow, the cross-model review through agy, and the evidence in the PR body.

The pilot ends when its PR is merged and section 9 says what it settled.

### 7.3 The passes

- **Pass 1, dead code** (section 8.1). It is small, so it takes two PRs after the pilot rather than one per area: the backend with the generator tools, and the frontend with E2E. Each also removes its side's share of the four groups the owner ruled dead (answer 2).
- **Pass 2, simpler code** (section 8.2): one code PR per area (7.4), each preceded by a test-only PR wherever a worthwhile change touches behavior no test pins, the locked saves first; then one cross-area PR alone, which also folds step 11's modules into step 10's (answer 3).
- **Pass 3, simpler tests** (section 8.3), one PR per area, with the shared test helpers as a unit of their own.

About 35 to 40 PRs in all, plus a docs PR after each pass (answer 1).

### 7.4 Areas

In passes 2 and 3, each file belongs to exactly one area, and a test belongs to the area of the code it tests. The working list, which each pass's plan may merge or split:

- Backend:
  - intake core: every apps/intake module not named in the next two groups, among them models, serializers, views, locking, completion, fields, means_page, means_test, polish and polish_checks, so all three locked saves sit in one area;
  - intake's gap and rule modules: petition, claims, claim_rows, affairs, schedule_i, intentions, fee_gaps, means_gaps, review, exemptions, asset_lines, household, income, installments, business_days, filing_fee, filing_guide;
  - intake's seed command;
  - the forms app (engine, services and views);
  - eligibility and districts;
  - documents, audit, users, content and config.
- The generator tools (data/forms/field_index/tools).
- Frontend:
  - the wizard: pages/IntakeWizard.tsx, src/hooks, and components/wizard outside steps/;
  - the wizard's steps: components/wizard/steps/;
  - the pages and their components: every other page and component (dashboard, upload, guide, filingFee, exemptions, meansTest and the rest);
  - the shared modules: api, types, utils, context, constants, styles.
- E2E (pass 3 only).

A file the list misses goes to the area of its nearest named folder; the pass's plan settles any doubt. A change that crosses areas, such as renaming or moving a name another area imports, or a deletion that needs another area's files, goes to the pass's cross-area PR, which runs alone after the area PRs merge.

## 8. Pass rules

### 8.1 Dead code

- What counts: a name nothing references; a name only tests reference, which goes with those tests unless they use it to pin something live (section 6) or one of them is protected (8.3), though a name the owner ruled dead goes in either case (answer 2, R3); an alias of a live name, even one a test reads, since that test can follow to the live name (R2), including a one-line wrapper that only tests call and whose body only calls a live function with its own arguments and some fixed ones (the pilot's reading, PR #85); a name only comments or docs mention; a file nothing imports; a dependency nothing imports; a test helper no test uses. In a file whose purpose is a protected kind of test (8.3), the file's own unused helpers, constants and imports stay, and so do the aliases it defines, except an import of a name the owner ruled dead, which goes with that name's entries (answer 2).
- The owner ruled four more groups dead (answer 2), and pass 1 removes them; Appendix A marks each item:
  - the copy constants no screen uses, `MEANS_PAGE_LOADING` (counsel mark C-24) and `MEANS_TEST_CALCULATING` among them, and `UPL_GENERAL_DISCLAIMER`;
  - `FramingLine` and `SectionIntro`;
  - the scaffold apps apps/case_management/ and apps/credit_counseling/ (an AppConfig and comments each; no models, no migrations, no routes) with their two `INSTALLED_APPS` lines, and the comment-only urls, views and admin files, including the includes of the empty eligibility and districts urlconfs;
  - the documents app's unused extraction schemas (schemas/registry.py, business.py, creditor_bill.py, with their re-exports in `schemas/__init__.py` and their tests), the `DischargeabilityClassifier` class, and `count_exemptions`.
- How those meet the tests and marks around them:
  - In protected tests, each entry that pins only one of these names goes (a list entry, a pinned sentence, a filter) and nothing else in the test changes. Known today: upl-means-test-copy.test.ts names `MEANS_PAGE_LOADING` (lines 131 and 576) and `MEANS_TEST_CALCULATING` (lines 233, 332, 804 and 846); reading-level.test.ts scores every export of copy.ts and upl.ts through `import * as`, so it simply scores fewer strings. Pass 1 searches every name for more.
  - `UPL_GENERAL_DISCLAIMER`'s text moves unchanged into UPLDisclaimer.test.tsx and accessibility.test.tsx, which render it only as sample text for the live `UPLDisclaimer` component (R3).
  - frame.test.tsx also tests the live `PublicRecordNotice` and `WhatDoesThisMean`: only `FramingLine`'s and `SectionIntro`'s tests go, and its accessibility test, which renders all four together, keeps rendering the two live ones (R3).
  - The `DischargeabilityClassifier` class goes with its two tests (`TestDischargeabilityClassifier`) and their fixture `session_with_debts`; the module's live `classify_debt` and its four tests stay.
  - `count_exemptions` goes with its own assertions in test_household_counts.py; the tests there that also assert `count_family_size` or `dependents` keep those assertions (R3). Its removal rewords the counsel-marked comment at apps/eligibility/means_inputs.py:55 that names it, keeping the C-22 mark.
  - The scaffold app credit_counseling is not Form 101 line 15's live `credit_counseling` answer key, which several modules read: only apps/credit_counseling/ and its `INSTALLED_APPS` line go.
  - Removing the empty eligibility urlconf's include changes no route; apps/audit/middleware.py's `/api/eligibility/` path string stays.
  - Older plans and specs under docs/superpowers keep their mentions as the record; CLAUDE.md's mentions go in the pass's docs PR.
- Each deletion carries its evidence in the PR: the word-match search across backend, frontend, data, e2e, .github and docs, and the skeptic's checks for a name reached by string. Those checks cover: registries and tables keyed by name (`DERIVATIONS`, `PREDICATES`, `RULE_FIXES`, `ANSWER_BOX_RULES`, the CELLS tables, `FORMS_OF_KEY`); schema JSON naming a rule; `getattr`, `globals()` and `import_string`; `import * as` in the copy tests; settings, urls, `INSTALLED_APPS`, admin (an admin module is searched for across the whole tree, by its dotted and path names, `apps.<app>.admin` and `apps/<app>/admin`, and in every import line that can load it, relative ones included, such as `from apps.<app> import admin`, `from . import admin` and `from .admin import`), apps.py, signals, system checks and management commands; DRF actions, serializer `source=` and `get_<field>`; templates; migrations and generator tools that import the name; pytest fixtures used as parameters; MSW handlers, dynamic imports, CSS classes built from strings and Playwright selectors.
- Backend references are also checked with Serena from the coordinator's session (section 9.5). Frontend candidates start from knip's report.
- An export used in its own file and imported by a test stays, export included: tests may import internals.
- API endpoints, settings and migrations stay (sections 5 and 6).
- A dependency goes only after the tests, `npm run build` and a fresh install without it all pass.
- Start from Appendix A, then rerun the finder and the skeptic at the pass's base commit, since the list ages.

### 8.2 Simpler code

- How far it goes (answer 1): the C901 list and clear duplication, with tests added first wherever a worthwhile change touches behavior no test pins. No file splits. The Python code, the backend and the generator tools, takes ruff's C901 list; the frontend takes ESLint's built-in `complexity` rule at 10, run from the command line with no config change (section 3). Neither list is a quota: a function is flattened where that is worthwhile, and the save-ordering code only as the bullets below allow.
- The lenses, as `/simplify` names them: reuse an existing helper instead of a copy; flatten and split tangled functions; remove needless work; put logic at the right level.
- Within an area: its complexity list first, then duplication.
- No new libraries and no pattern the codebase doesn't already use (project rule 12). No rename or move of a name another area imports, except in the cross-area PR.
- **Tests first.** Where a worthwhile change touches behavior no test pins, a test-only PR comes before the area's code PR. Its tests pass on the unchanged code and pin what the change could move; the code PR then leaves them unchanged (R1, R2). Its proof is R4's, with coverage the same or higher, and it removes nothing. The locked saves go first: `save_means_answers`, the `exemptions` action and `IntakeSessionSerializer.update`, each with Postgres tests in apps/intake/tests/test_session_lock.py (marker `postgres`) for every read and write the change could move across the lock. That file belongs to intake core, so lock tests for the forms and documents callers of `lock_session` also go in intake core's test-first PR, which merges before those areas' code PRs.
- **Code that keeps an order.** Two kinds of code keep an order the local gates can't fully check:

  - the server's locked saves: everything from `get_object()` to the end of a `lock_session` block, in `lock_session`'s callers (intake/views.py, intake/means_page.py, forms/views.py, documents/views.py), `AssetViewSet.update` included. SQLite ignores the lock, so only the Postgres tests in test_session_lock.py, which run in CI alone, can show a read moved across it;
  - the browser's save ordering: `useEndpointStep`, `useAutoSave`, the wizard's save tickets (`listSavesRef`) and `saveCurrentStepData`, pinned in part by six test files (the tests of useEndpointStep, useAutoSave and useMeansTestStep, IntakeWizard.test.tsx, FilingFeeStep.test.tsx and ExemptionsStep.test.tsx).

  A change there moves no read, write, lock or ticket across another, and its PR names the test that pins each order it touches. Where no test pins it, a test-first PR pins it before the change.

- **Form 107's two steps (DIG-571, answer 3).** Pass 2's cross-area PR folds step 11's gap, body and Delete modules (propertyGaps.ts, propertyBody.ts, and LastFewYears2Step.tsx's hidden-line and Delete handling) into one module with step 10's that takes the part's lists. Each step's exported names and signatures stay, as thin per-step exports, so the tests and IntakeWizard.tsx change at most their imports. It is cross-area because it touches the wizard's steps, IntakeWizard.tsx (which imports the step 11 modules) and two backend tests that read constants from the step files by path (test_affairs_frontend_copy.py reads affairsGaps.ts and propertyGaps.ts, test_form_107_words.py reads LastFewYears2Step.tsx), which follow the move under R2; test_form_107_prints.py reads only propertyBodyCase.json, which stays. propertyGapCases.json, propertyBodyCase.json and affairsGapCases.json stay unchanged as the proof. Deleted lists go as null from both steps today, but a deleted Other's words go as `""` from step 10 and are left out by step 11; the folded module keeps each step's request body exactly as it is, its Delete values being per-step parameters. DIG-571's other code duplicates go in the same PR: the three copies of the record-list `withoutKey` mapping in IntakeWizard.tsx (for `petition_answers`, `financial_affairs` and `property_affairs`), and `laterIsoDate`'s import from the ReviewStep module beside the steps barrel. Its test duplicate, `pressContinue` defined three times in IntakeWizard.test.tsx, goes to pass 3.
- Evidence: the diff changes no test beyond R2; C901 scores and line counts before and after for the touched functions.

### 8.3 Simpler tests

- How far it goes (answer 1): merge true duplicates and speed up the slowest tests. The tests the test-first PRs added are judged like any other test. No file splits.
- Merge only true duplicates: the same code path, the same inputs, the same assertion. Parametrize near-identical tests where every case survives. Share builders where setup repeats. DIG-571's `pressContinue` duplicate is one: the wizard area's test PR merges it and closes DIG-571.
- Make slow tests faster without changing what they check, for example by reusing one expensive rendered PDF within a module whose tests only read it. Set expectations by DIG-459's audit (2026-11-03): merging duplicates saved no time, because the duplicates were cheap, so pass 3's time savings, if any, come from slow tests.
- **Protected tests.** The DIG-459 ruling exempts from merging and removal any test that checks access control (authentication, another user's data, IDOR), encryption at rest, UPL wording and the advice bans, or that a reply, message or log leaks nothing it shouldn't. The ruling named categories, not files, so the builder classifies each test. In pass 3, a file whose purpose is one of these is frozen whole, as the audit restored seven such files; pass 1 edits one only as R3 and 8.1 say, and pass 2 only to follow a move (R2) or to add tests (8.2). Each test PR lists the protected tests in every file it touched, unchanged.
- Never merge or remove a test that is the only proof of a behavior.
- Pinned copies are tests too: a merge keeps every pinned sentence and every case-file case.
- Evidence per R4, plus an audit record a later reviewer can check: each removed or merged test with its covering test at path:line, and the collected test list before and after. DIG-459's records settled a mistaken review a week later.

## 9. Machinery

**9.1 Roles.** The coordinator (this session, or a later one) writes each unit's brief, creates the worktrees, dispatches the agents, runs the Serena checks, checks each PR's evidence, updates CLAUDE.md, files Plane tickets and asks the owner to merge (9.7). Each agent works one unit in its own worktree and opens one PR against develop. Each PR gets three reviews: a fresh Claude reviewer judging behavior preservation, a cross-model review through agy (code and synthetic data only), and the repo's claude-code-review workflow.

**9.2 Worktrees.** On the external drive the owner chose, or the pilot's fallback (P1). The owner's other external drive is never used.

**9.3 Local gates per PR,** run natively and never through compose:

- Backend: the area's tests with `config.settings.test` (SQLite), then `-m "not slow"` across the suite, then ruff 0.8.5.
- Frontend: the area's vitest files, with `--maxWorkers=2` when the 1-minute load is above 10, then eslint and `tsc -b`.
- Generators: their comparison tests.

CI is the full gate: the whole backend suite with coverage, the postgres leg, the frontend tests and E2E. The postgres leg and E2E run only in CI (section 3), so a PR that touches a locked save (8.2), or adds a Postgres test for one, is proven by CI's postgres leg alone.

**9.4 How many at once.** Start with three agents, and raise the number only while CI and the machine keep up. GitHub's free plan allows 20 concurrent jobs (the account's plan is unknown); one CI run starts about six today, more if the CI batch shards the tests. Local runs check the load first, as section 3 explains.

**9.5 Serena** is the coordinator's tool for reference checks and mapping, with its project rooted at backend/ so `apps.*` imports resolve; it found `lock_session`'s callers across three apps on the first try. Agents never call it: one server serves every agent in a session, worktree agents can resolve paths against the wrong checkout (oraios/serena#1496), and its `read_only` setting left the edit tools enabled when tested.

**9.6 Commits and PRs.** Git through /opt/local/bin/git. Pre-commit through uvx with a private PRE_COMMIT_HOME, then `git commit --no-verify`. No agent attribution trailer. Base develop, squash merge. The PR body gives what changed, the evidence its pass asks for, the CLAUDE.md lines it makes stale, and the Plane tickets it closes.

**9.7 Merging.** The owner merges each PR, as today, once its CI, its reviews and its evidence are in. PRs of one pass own disjoint files, so one isn't rebased just because another merged first. develop isn't frozen: other work may land during a pass, so a PR whose files, or what they import, changed on develop since its proof rebases and runs its proof again before it merges. After each merge, develop's CI must stay green; if it goes red, merging stops until it is fixed.

**9.8 Docs.** Agents never edit CLAUDE.md. After a pass merges, the coordinator applies every stale line its PRs listed, in one docs PR; the CI batch's and the pilot's stale lines go in pass 1's docs PR.

**9.9 Plane.** One ticket for the refactor, with a child for each PR. A bug found along the way becomes its own ticket. Each unit's brief lists the open cleanup tickets in its area that fit these rules, from the 4j sweep, the cleanup searches and the rollups DIG-647 and DIG-648, so the PR can close them. Known now: the CI batch closes DIG-651; pass 1 closes DIG-39 (the providers' `classify` methods); DIG-571 closes with pass 3's wizard test PR, after pass 2's cross-area PR does its code.

**9.10 What the pilot settled** (PR #85, DIG-659, merged 2026-12-22). The pilot deleted the forms area's dead code through the machinery above: six pieces across six files, 6 lines added and 17 removed.

- P1, worktrees on the external drive. The coordinator created the unit's worktree there with `git worktree add --no-track -b refactor/<unit> <external drive>/dignifi-worktrees/<unit> <develop commit>`: naming the commit fixes the base the proof compares against, and `--no-track` keeps the branch from tracking develop where origin/develop is named instead. Nothing was refused: the agent edited, tested, committed, pushed and opened the draft PR from that worktree, and no WorktreeCreate hook was needed. The passes use the external drive.
- P2, the driver. Both drivers ran the same brief with the same model (sonnet), and their commits made exactly the same change (equal `git patch-id`).
  - The workflow: one agent took the brief (Template 1 of the pilot's plan) and finished in 4 minutes with 35 tool uses. It made the change, ran every gate but gate 2, which it left to the coordinator under the load rule, committed, pushed and opened the draft PR, with no fix and nothing refused.
  - `/batch` (trial PR #86, closed unmerged): its worker finished in 2.5 minutes with 29 tool uses, after `/batch`'s own planning (plan mode, a research agent and the owner's approval of the plan), about 3 minutes. It needed one fix: `/batch` runs only when the owner types it, and a pasted command arrives as plain text, so the owner typed it again.
  - `/batch` also needed its worker template overridden (no code-review skill, the brief's gates instead of the whole suite, no E2E, and a draft PR with `--base develop`). It put its worktree in .claude/worktrees on the repository's volume, branched from the coordinator's HEAD (`worktree.baseRef` is `head` here), with an extra branch to delete afterwards.
  - Both agents made the same two slips, neither needing a step-in: BSD `sed -i ''` on a machine whose `sed` is GNU's, which each corrected, and two read-only git commands in one call. Template 1 now says which `sed` the machine has.
  - The passes drive units with workflows: the workflow needed no fix where `/batch` needed one, it takes no owner step per unit, and the coordinator chooses where each worktree goes.
- P3, what `/simplify` reviews. Given a file path, it reviews the whole file. It gathers a diff only when given no target, and then diffs against the branch's upstream, else local `main`, else `HEAD~1`; the passes branch from develop, so every pass names its target. Run on explain_split.py in a throwaway worktree, three of its four reviewers found the pilot's own deletion. It applied only the fixes inside the file, with the one test change that follows them, skipped the fixes that needed other code files (filed as DIG-661), and ran no tests itself. Pass 2 runs `/simplify` with a file path, collects its skipped cross-file findings for the area's PR, or for the pass's cross-area PR where they cross areas (7.4), and runs the brief's gates after its edits.
- P4, dependencies. Backend: one shared Python 3.11 environment on the external drive serves every worktree, since the project runs from its source folder and each run imports its own worktree's code. It installs in about 6 seconds with uv's cache warm and takes 240 MB; a fresh one per worktree costs the same time and another 240 MB. A unit that changes the requirements gets its own, since 8.1 drops a dependency only after a fresh install without it passes. Frontend: `npm ci` in each frontend unit's worktree, about a minute and 196 MB, because tsc's build info and vitest's cache live in node_modules and a shared copy would share them between units running at once. Backend-only units need none.
- P5, the PR path. The local gates passed natively, and the forms area's full tests (11,875 passed, 1 skipped) gave the count of develop's CI run, 11,876 cases.
  - Under load the fast backend run took 8 minutes, near the 10-minute limit of one shell call. Template 1 now stops it at 9 minutes, and an agent skips it above a load of 10 without holding its commit or draft PR: the coordinator runs it, and it must pass before the PR is marked ready. Both drivers' agents skipped it under that rule; for #85 the coordinator's run passed (9,581 passed, 84 skipped) before the PR was marked ready.
  - CI took 31 minutes 40 seconds, all eight jobs green. junit-compare matched develop's run for every case (15,553 in the main run, 84 in the postgres leg), and coverage fell by exactly the deleted statements: 6 valid, 5 covered.
  - The fresh Claude reviewer approved with one Minor: the admin search would miss `from apps.forms import admin`, so 8.1's evidence checks now name the wider search. agy's two findings were refuted against the whole tree. The repo's review found no issues. No fix round was needed, so the PR was marked ready once.
  - The squash message is the commit's body, so no footer reaches develop.
  - Two tool traps went into Template 1: a command hook's rewritten `diff` reported two different files as identical, so Template 1 and the plan's own checks name `/usr/bin/diff`; and zsh does not split an unquoted variable, so the brief writes paths out.

**9.11 What pass 1 settled** (#89, DIG-662, and #88, DIG-663, merged 2026-12-23). Pass 1 deleted the dead code Appendix A and the pass's rerun found. The backend PR changed 65 files, with 340 lines added and 1,026 removed. The frontend PR changed 54 files, with 15 added and 604 removed.

- The driver. One workflow ran two sonnet agents at once, one per unit, each working from its brief (Template 1).
  - Both finished in 19 minutes. Each edited, ran its gates, committed, pushed and opened its draft PR. Nothing was refused and no fix round was needed.
  - Each commit's tree equals the tree of the dry run the plan was written from, so the briefs left nothing to guess.
  - Black rewrapped five test files on pre-commit's first run, as the plan's tables expected.
- The record. The fresh opus reviewers found two wrong sentences in the frontend PR's own record, both written from a summary rather than read from the file. The PR body and the squash message were corrected before merging. Every factual sentence in a PR body is checked against the file it names before it is published. The two sentences:
  - a test mock said to have no `default:` key has one;
  - "four" E2E methods are five.
- What the proof can't see. A deleted test can be the only assertion on a live behaviour. Line coverage can't show the loss, because the same lines still run under other tests. The backend reviewer found two such losses: Gemini's text mode and `classify_debt`'s `taxes` entry (DIG-664). Passes 2 and 3 check each expected removal for this before the list is fixed.
- The proof shape held. CI matched develop's own run on the same merge base, less exactly the expected removals (junit-compare `--expect-removed`, coverage-diff-check `--expect`), and the local vitest list matched to the title. Three sets were fixed before the agents ran:
  - the expected removed tests, by junit case and by vitest title;
  - the expected coverage changes;
  - the dry run's tree hashes.
- 9.7 without a rebase. The second PR merged onto the first without a rebase. Before either merged, the 37 backend test files that read frontend files (1,411 tests) passed on both units together. Develop's run after each merge passed.
- Times.
  - Re-checking the units and recording the gates at the base took about 40 minutes, before any agent ran.
  - The agents took 19 minutes.
  - Each PR's CI took 33 and 40 minutes, Backend Tests 27 and 34 of them.
  - Gemini's review took about 4 minutes a PR, beside CI.
  - Develop's run after the first merge took 32 minutes, and after the second, 26 minutes. So two PRs that merge one after the other need about an hour of CI after the owner's word, beyond each PR's own run.
- S2. A fresh search of develop after both merges found nothing new outside section 6 and the survivors list (the pass 1 plan's "Kept, with the reason"). It used four sonnet finders, one per area, starting from vulture and knip's production report. Each found nothing, so no skeptic ran. Two more searches covered what those runs can't see, the names only tests read: vulture without the tests, and knip's default report. Every name they added was live (a framework entry point, a setting, or a name something reads by a string), a model field under R6, a pin, or a survivor, and knip's default report lists no unused file or dependency.

## 10. Success criteria

- S1. CI: wall times before and after the CI batch, from the CI runs themselves, with identical collected tests and outcomes, and coverage no lower.
- S2. Dead code: every item the skeptic confirmed dead, and every item of the four groups the owner ruled dead, is deleted or ruled kept, with evidence, and a fresh finder run at the end of pass 1 finds nothing new outside section 6.
- S3. Simpler code: lines of code by area, and the count and worst score of functions above complexity 10 (C901 for Python, ESLint's rule for the frontend), before and after each pass.
- S4. Simpler tests: test lines and the backend suite's run time before and after, with coverage no lower.
- S5. No change in function: code PRs leave assertions unchanged, except those R3 and 8.1 delete; generator outputs stay byte-identical, the 8 E2E journeys pass, and known_defects.json stays `[]`.
- S6. CLAUDE.md matches the code after each pass.

## 11. Left to the builder

The coordinator's calls, open to the owner's correction:

- pytest-xdist or matrix shards, within 7.1's rules.
- The pilot unit, by 7.2's criteria.
- The final area split and the order of areas within a pass (7.4).
- Which changes count as worthwhile enough for a test-first PR, the locked saves aside (8.2).
- Dependencies per worktree (P4).
- How many agents run at once, starting at three (9.4).
- The wording of the PR template (9.6).

Settled by the coordinator while writing this design, each open to the owner's correction:

- The frontend's complexity list comes from ESLint's built-in `complexity` rule at 10, run from the command line with no config change; answer 1 named the C901 list, which covers only Python (section 3, 8.2, S3).
- This design and the CI batch's plan reach develop with the CI batch's PR, which branches from feat/step5-refactor, as step 5-0b's design did with its first PR (7.1).
- Unused settings stay (R6); DIG-652 lists them for the security batch.
- Unused API endpoints stay, since an API client can call them (section 6).
- Source-reading tests may follow a move, as long as they still find the same number of uses (R2).
- A test that also asserts on live code keeps those assertions, and a test that uses a deleted name only as sample input keeps the value inline (R3).
- What "coverage held" means, the frontend coverage provider, and the proof for E2E and generator tests (R4, 7.1).
- How protected tests are recognized, and that a protected test outranks deleting the dead code it covers unless the owner ruled that code dead (R3, 8.3).
- Locked saves and the browser's save ordering change only under a test that pins the order (8.2), and intake core's test-first PR takes every area's lock tests, since test_session_lock.py is its file (8.2).
- An alias of a live name is dead even when a test reads it: the test follows to the live name (8.1).
- The DIG-571 fold goes in pass 2's cross-area PR, keeps each step's request body exactly and keeps each step's exported names and signatures (8.2).
- Removing `count_exemptions` rewords the counsel-marked comment naming it, keeping the mark (8.1).
- The providers' unused `classify` methods go in pass 1: the owner's own cleanup ticket DIG-39 asks for it.
- develop stays open to other work during the refactor, with re-proof after a rebase (9.7).
- Settled while planning the CI batch: the postgres leg runs as its own job and keeps its whole collection, which takes under 5 seconds (section 3, 7.1); the CI batch's proof compares JUnit files from two commits that differ only in CI and dependency files (7.1).

## 12. The owner's answers (2026-12-22)

- **1. How far passes 2 and 3 go: (b).** The tight scope (flatten the functions above complexity 10 and remove clear duplication where tests pin the behavior; merge true duplicates and speed up the slowest tests), plus a test-only PR first wherever a worthwhile change touches behavior no test pins, the locked saves `save_means_answers`, the `exemptions` action and `IntakeSessionSerializer.update` first, so they can be simplified safely. No file splits. About 35 to 40 PRs in all, each with at least one run of the repo's Claude review workflow at about $4 to $6 a run on a large diff. Test lines grow before pass 3 trims them.
- **2. What counts as dead: all four groups.** The copy constants no screen uses and `UPL_GENERAL_DISCLAIMER`; `FramingLine` and `SectionIntro`; the scaffold apps and comment-only files; the documents app's unused extraction schemas, the `DischargeabilityClassifier` class and `count_exemptions`. Pass 1 removes them (8.1).
- **3. Form 107's two steps (DIG-571): fold.** The browser copies become one module in pass 2's cross-area PR, proven by the unchanged case files (8.2).
- **Merging:** unchanged; the owner merges each PR.

## 13. After this refactor

Step 5's later batches, each with its own design: identity and data-at-rest encryption (DIG-653, DIG-654, DIG-278 and DIG-271, dropping `household_size` and `filing_type`, and the ITIN-only filer in DIG-613); then the adversarial security audit and its fixes, starting from the security tickets in Plane (among them DIG-112, DIG-117, DIG-244, DIG-245, DIG-248, DIG-255, DIG-256, DIG-263, DIG-266, DIG-272 and DIG-652) and the unused endpoints and `has_valid_upl_agreement`, which section 6 keeps; then the deploy.

## Appendix A. Dead-code candidates after the skeptic pass

Read-only recon at d2ca6cf8, 2026-12-22. Paths are relative to backend/ unless they start with frontend/ or data/. Pass 1 starts from this list and reruns the checks (8.1). "Answer 2" marks an item the owner ruled dead. Each area's last bullet, "Pass 1", says what pass 1 deleted (#89, DIG-662, and #88, DIG-663, both merged 2026-12-23) and what stays, with the reason. The pass 1 plan's Tables B and F list each deletion with its evidence and its tests.

**Intake (apps/intake)**

- Dead: `_DEBT_AMOUNT_KEYS` (means_page.py:73); the `PropertyAffairsAnswers` class aliases `YES_NO_CELLS`, `TICK_CELLS`, `STATUSES`, `AMOUNT_CELLS`, `DATE_CELLS`, `SHAPED_CELLS` (models.py:1646 to 1651); `FinancialAffairsAnswers.STATUSES` and `SHAPED_CELLS` (models.py:1385, 1388); `FilingFee.YES_NO_FIELDS` (models.py:1963); `SecuredDebtAnswers.ANSWER_FIELDS` (models.py:2146); `SECRET` (tests/test_intention_answers.py:173); and, found by the skeptic, `DETAIL = Gap.DETAIL` (completion.py:56) and `User = get_user_model()` (serializers.py:83). CLAUDE.md and plan ruling 4gi-9 describe the class aliases, so removing them stales those lines.
- Used only by tests: `FinancialAffairsAnswers.TICK_CELLS`, `AMOUNT_CELLS` and `DATE_CELLS` (models.py:1384, 1386, 1387; a frontend-copy test reads them and would follow the deletion to the module sets under R2); `count_exemptions` (household.py:38, with its assertions in tests/test_household_counts.py; answer 2; the counsel-marked comment at apps/eligibility/means_inputs.py:55 names it).
- Kept as pins: `PetitionAnswers.RADIO_KEYS`, `CLAIM_LISTS`.
- Pass 1 (#89) deleted every dead item above. It also deleted the three test-only `FinancialAffairsAnswers` aliases, whose tests now read the module sets (R2), and `count_exemptions` with its asserts and its one test. Beyond the list, it deleted intake/admin.py, which held only a comment, and four aliases in three test files that the rerun found: `LIMITS` and `LABELS` (test_schedule_i_gaps.py), `LIST_CELLS` (test_affairs_part_2_gaps.py) and `DEDUCTION_FIELDS` (test_seed_demo_data.py). Kept, because live code reads them: `GATE` (completion.py), `_CHOSEN_INTENTIONS`, `DETAIL_LANDLORD`, `CELL_LABELS` and `ExecutoryContract.LEASE_KINDS`, aliases left for pass 2. Also kept: the `filer_session` fixture, which three test files define again, left for pass 3.

**Forms (apps/forms)**

- Dead: `YOUR_EMPLOYER_BOXES` and `SPOUSE_EMPLOYER_BOXES` (tests/test_schedule_i_schema.py:551, 572); `_boxes` (tests/test_form_101_schema.py:613); admin.py (one comment); and, found by the pilot's rerun, the unused `_record_body` import (tests/test_guide_layout_facts.py:24). All five were deleted in #85.
- Used only by tests: `_fits_explain_1` (services/explain_split.py:32), deleted in #85 as an alias (8.1), its test following to `_fits` (R2); `FieldSpec.required` (schema.py:44), which stays because every schema, hand-kept ones included, carries "required" and `FieldSpec(**field_data)` takes it.
- Aliases for pass 1 to judge under 8.1, found by the pilot's rerun: `LINE_WIDTH` (services/sheets.py:53, which two functions in the same file read), `L25_ROW` (tests/test_form_107_prints.py:121) and `D = Decimal` (tests/test_means_cells.py:23), each read only in its own file.
- Kept as pins: `qualified_name` (services/widgets.py:84). Its one use, in test_widgets.py, checks each widget that `widget_for` matched by rectangle against the name the PDF's own /Parent chain gives: the only per-widget proof that the match found the right row.
- Kept: the `regenerate` and `mark_downloaded` API actions.
- Pass 1 (#89) deleted `L25_ROW` and `D = Decimal`, aliases read only in their own test files. It also deleted registry.py's re-export of the 14 `WAIVER_GAP_*` sentences, which only a test read through it; the test now reads them from `apps.intake.fee_gaps`. Kept: `LINE_WIDTH`, which live code reads, an alias left for pass 2.

**The rest of the backend, config and the generator tools**

- Dead: `User.agree_to_upl_disclaimer` (apps/users/models.py:75); `LEGAL_TERM_ALLOWLIST` (apps/content/management/commands/check_reading_level.py:23); `BEFORE_FEES` (apps/districts/tests/test_amendment_fee.py:23); `_PAYMENT` (data/forms/field_index/tools/build_form_107.py:389); commented-out code at apps/documents/models.py:4 and config/settings/base.py:23; `factory-boy` (requirements/test.txt).
- Used only by tests: the providers' `classify` methods (services/providers/base.py:45 and both providers; DIG-39 asks to remove them); `User.has_valid_upl_agreement` (apps/users/models.py:88; its test is protected, so both stay); and, answer 2, the `DischargeabilityClassifier` class (apps/eligibility/services/dischargeability_classifier.py; its two tests are `TestDischargeabilityClassifier`, with their fixture `session_with_debts`, while the module's `classify_debt` and its four tests stay) and the documents app's unused extraction schemas, apps/documents/schemas/registry.py, business.py and creditor_bill.py, about 395 lines with their re-exports in `schemas/__init__.py` and their tests in apps/documents/tests/test_schemas.py.
- Scaffolds (answer 2): the case_management and credit_counseling apps (each an AppConfig and comments; no models, no migrations; named only in `INSTALLED_APPS`, config/settings/base.py:71 and 72); apps/content/urls.py; the includes of the empty eligibility and districts urlconfs (config/urls.py:41, 43); the comment-only views.py and admin.py of eligibility, the admin, models and views of content, the admin and views of districts, and documents' admin.
- Settings nothing reads: listed in DIG-652; they stay under R6.
- Kept: `rebuttal_figure`, `OUTCOMES` and `ROW_KEYS` (pins); the provenance tools and `SOURCE_URL` (section 6); `ipython` (requirements/development.txt; Django's shell uses it when present).
- Pass 1 (#89) deleted:
  - every dead item above; for factory-boy, a fresh install without it passed, then CI's;
  - the providers' `classify` methods with their tests (DIG-39);
  - `DischargeabilityClassifier` with its tests and fixture;
  - the three unused schema files with their tests, the schemas package's re-exports, and the providers package's re-export of `BaseOCRProvider`;
  - both scaffold apps with their `INSTALLED_APPS` lines, and every scaffold file listed above;
  - the two empty urlconfs and their includes, which leaves the resolved URL list unchanged;
  - the counsel C-22 comment's clause naming `count_exemptions`, the mark kept;
  - `D = Decimal` in two eligibility test files.
- Pass 1 kept:
  - `has_valid_upl_agreement` and its protected test;
  - the providers' `json_mode` parameter and the branches only `classify` reached, left for pass 2;
  - the `DocumentType` members the deleted schemas used, model field choices under R6.

**Frontend and E2E**

- Dead: frontend/src/test/fixtures/session.ts (eight unused mock builders); frontend/e2e/pages/login.page.ts; in frontend/src/api/client.ts `assetsAPI` and `debtsAPI` (`api.assets`, `api.debts`), `intakeAPI.getSessionSummary`, `formsAPI.markDownloaded` and `validateDocument`, with the MSW handlers that serve only them (frontend/src/test/mocks/handlers.ts:287, 335, 339, 450); in frontend/src/types/api.ts `GenerateForm101Request`, `GenerateForm101Response`, `IncomeField`, `District` and `SessionSummaryResponse`; 27 unused `export default` statements; 13 unused barrel re-exports (the petition, plans and forms index files); the CSS classes `.wizard-help-text`, `.error-boundary-detail` and `.filing-fee-page`; the E2E page-object methods `getFormStatuses`, `skipSurvey`, `clickSignIn`, `disclaimer()` and `getCurrentStep`; the `axe-core` devDependency, which vitest-axe still installs.
- Used only by tests (answer 2): `FramingLine` and `SectionIntro` (frontend/src/components/wizard/, tested in frame.test.tsx beside the live `PublicRecordNotice` and `WhatDoesThisMean`); `UPL_GENERAL_DISCLAIMER` (frontend/src/constants/upl.ts:15), which UPLDisclaimer.test.tsx and accessibility.test.tsx render only as sample text.
- Copy no screen uses (answer 2): 25 unmarked constants in copy.ts (`WIZARD_*`, `STEP_LABELS`, `LANDING_*`, `DASHBOARD_*`, `MEANS_TEST_CALCULATING`, `AUTH_*`, `ERROR_NETWORK`, `ERROR_SESSION_EXPIRED`) and `MEANS_PAGE_LOADING` (counsel mark C-24). upl-means-test-copy.test.ts pins `MEANS_PAGE_LOADING` and `MEANS_TEST_CALCULATING`.
- Kept as pins: `PETITION_ROW_NOUNS`; `firstBusinessDayFrom` (E2E imports it); `FORM_108_TITLE`, `FORM_106I_LINE_13_NO` and `FORM_106J_LINE_24_NO`; the means sentences pinned to the server's; the `PETITION_DETAIL_*` and `SCHEDULE_I_DETAIL_*` sentences and `SCHEDULE_I_TEXT_LABELS`; `AFFAIRS_DETAIL_L27_EIN_SAME`.
- Pass 1 (#88) deleted:
  - every dead item above; the unused `export default` statements numbered 29 at pass 1's rerun, where this list counted 27 (Table F's fe-14 to fe-16), and IntakeWizard's test now imports the name;
  - `FramingLine` and `SectionIntro` with their tests;
  - `UPL_GENERAL_DISCLAIMER`, whose two tests now hold its three sentences as local sample text;
  - the 26 unused copy constants, with the test cases generated from them;
  - beyond the list: `api.auth`, `GenerateFormRequest`, and three comments that named `.filing-fee-page`.
- Pass 1 kept: the pins above; App's default export; and the 16 test-support files knip's production report lists, each imported by a test.
