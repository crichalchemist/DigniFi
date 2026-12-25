# Step 5 Refactor, Pass 2 (Simpler Code), Plan 2b: The Forms App — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Simplify the forms app's nine source functions over C901's 10 and four duplications (Rulings: The rows), behind a test-only PR that first pins every order and choice the change could move. Two PRs, in order: PR A (tests only), then one code PR for the area, in three commits, one for each file group (D1).

**Architecture:**

- Pass 2's plan 2 runs as four plans, by area, each written when the one before it has merged (the owner's split, Rulings: The plan's place). This is plan 2b: the forms app (engine, services, management commands and views), with views.py left as it is (Rulings: The rows).
- PR A (tests only) adds the dry run's tests beside the code they pin. Each test was shown to pass on today's code and to fail under the wrong refactor it guards against, each mutation a real `git diff` the coordinator ran again. The coordinator applies the reviewed dry-run diffs, checks them the same way again, and opens the PR.
- The code PR is cut from develop after PR A merges. It applies the code trial's three diffs, one commit each: three agents made Table C's changes from briefs in three throwaway worktrees, one per file group, with PR A's tests in place, and measured them, and the coordinator read every line and ran the three together (Rulings: The code comes from the trial). The proof: the same tests with the same outcomes, coverage unchanged on every line the diff leaves alone, every added line covered or explained, the same parts documents byte for byte for six personas, the same startup-check errors for every schema under a set of breakages, the same string literals but those Table C merges, the same registry keys, and C901 scores before and after.
- Each PR gets a fresh Claude review, a cross-model review and the repository's own review (the code PR's first two once for each file group), and merges once its CI is green and its proof and reviews are clean (Rulings: Merging).

**Tech Stack:**

- Claude Code workflows; git worktrees; Python 3.11 with the shared interpreter.
- pytest 8.3.3 with pytest-django 4.9.0, pytest-xdist 3.9.0 and pytest-cov 4.1.0.
- ruff 0.8.5 (C901 through `--select C901`, from the command line with no config change) and pre-commit through uvx.
- gh; agy.
- From the shared tools repo: `junit-compare` (with `--expect-added`) and `coverage-diff-check` (with `--allow-gain`, and `--expect-added-uncovered` for added lines no test covers), `py-func-spans` for line counts, and `py-string-literals` (`--compare --no-docstrings`: two sets of files' string literals and f-strings as multisets, ignoring line moves and how a literal is split), made for this plan.

**Spec:** `docs/superpowers/specs/2026-12-22-step5-refactor-design.md`: sections 5 (R1 to R8), 7.4, 8.2, 9 and 10 (S3). Plans 1 and 2a (`docs/superpowers/plans/2026-12-23-step5-refactor-pass2-intake-core.md`, `docs/superpowers/plans/2026-12-24-step5-refactor-pass2-rules-and-seed.md`) set the rulings this plan carries; each is restated here where it applies.

## Global Constraints

**The area** (7.4). The forms app: backend/apps/forms, its engine (schema.py, registry.py, field_index.py, checks.py), services/, management/commands/ and views.py. Its tests are the tests of that code. Line numbers below are at 4be429e1, and are the same at e945af6a and 369e5fd1, where the recon and its reconciliation read them: no file under backend/apps/forms or data/forms changed between them.

- PR A, DIG-<new, Task 1>: branch `refactor/pass2-forms-tests`; it adds tests to the files Table T names, all under backend/apps/forms/tests/.
- The code PR, DIG-<new, Task 1>: branch `refactor/pass2-forms-code`; the eleven files Table C names, in three commits (group A: schema.py; group B: fill_resolver.py, pdf_filler.py, petition_fit.py, intention_fit.py, affairs_fit.py; group C: text_fit.py, exemption_items.py, answer_records.py, derivations.py, time_packet.py); no test.
- No PR edits CLAUDE.md, docs/, .github/, frontend/, data/, a migration, a settings file, a generated file, views.py or another area's file (intake's modules included, though intake imports from the files Table C changes).

**Function stays the same** (section 5, 8.2).

- R1: PR A changes tests only; the code PR changes code only. No alias goes, so R2 has nothing to follow.
- PR A adds tests and removes none. Each added test passes on today's code.
- The code PR leaves every test's ID, outcome and assertions as they are, PR A's included.
- No parts document changes by a byte: the same parts, in the same order, with the same keys in the same order and the same values, for every form of every seeded persona's packet (Rulings: The dumps). No startup-check error changes or moves. No refusal changes its class, sentence, step or page. No sentence changes (R7). No query is added or dropped. No new library, and no pattern the codebase doesn't already use (8.2, project rule 12).
- No rename or move of a name another module or a test imports (8.2). Before any rename, grep the whole tree for the old name. Among them: `fill_resolver.resolve`, `resolve_parts`, `binding_fix`, `fix_for`, `_key`; `pdf_filler.PDFFormFiller`, `ValueTooLong`, `UnprintableLetter`, `_as_printed`, `_refused_letter`; `text_fit.fit`, `font_for`, `printable`, `MIN_SIZE`, `_width`, `_leading`, `reverse_cmap_for` (the generator tools import the last five); `schema.load_schema`, `validate_schema`; `derivations.DERIVATIONS`, `PREDICATES`, `RULE_FIXES`, `ANSWER_BOX_RULES` and `_total_assets` (test_petition_derivations.py patches it); `answer_records.record_value`, `PETITION_STEP_OF_KEY`, `AFFAIRS_CELLS`; `exemption_items.exemption_items`; `explain_split.split_at_box`; the module `petition_fit`, whose `PDFFormFiller` name test_petition_fit.py patches; and `affairs_fit.too_long`, `intention_fit.too_long_texts` and `petition_fit.too_long`, which intake's gap modules import.
- Four tests read these files' source, so what they read stays in place:
  - test_rule_fixes.py walks the syntax tree of every non-test module under apps/: every `step` and `page` a fix or a `PreconditionMissing` names stays a plain string literal (no f-string, no variable).
  - test_answer_records.py (around lines 503–528): only `record_value` and `affairs_fit._printed` name `AFFAIRS_CELLS`.
  - test_derivations.py (around lines 89–91) reads derivations.py for two "(combined)" strings that must stay absent.
  - `test_every_registered_rule_and_predicate_is_read_by_a_form` (test_derivations.py): every `DERIVATIONS` and `PREDICATES` key stays, read by a schema.
- No file is added (Rulings: A new file).

**Placeholders.** The repository is public, so this plan, commits, PR bodies and comments name no drive, local path, machine or person. The coordinator fills these in at run time, as absolute paths, outside the repository:

- `$COORD`: the coordinator's worktree, .claude/worktrees/step5-pass2, on feat/step5-pass2.
- `$EXT`: the folder that holds agent worktrees on the external drive the owner chose (9.2). Never the owner's other external drive.
- `$TUNIT`: `$EXT/pass2-forms-tests`. `$CUNIT`: `$EXT/pass2-forms-code`. `$SIMP`: `$EXT/pass2-forms-simplify`, a throwaway worktree for `/simplify`. `$DEPS`: `$EXT/.deps`. `$PY`: `$DEPS/backend-venv/bin/python`.
- `$PROOF`: `$HOME/.cache/dignifi-step5-pass2-proof`. `$PROOF/env.sh` sets the test settings and the synthetic Fernet key; never print it. `$P2B`: `$PROOF/2b`, which holds this plan's evidence.
- The dry run's files in `$P2B`, all made at 4be429e1:
  - PR A: `dry-tests-a.diff`, `dry-tests-b.diff`, `dry-tests-c.diff` (test files only, no line removed); `mutations/` (26 diffs: the 25 of `mutation-pairs.txt` and `B4-3`, which pins nothing, Table T); `mutation-runs.txt`.
  - The code PR: `dry-code-a.diff`, `dry-code-b.diff`, `dry-code-c.diff`; `dryrun-code-workflow.js`, the trial's briefs; `c901-base.txt`, `c901-all.txt`, `spans-base.txt`, `spans-all.txt`, `table-c-raw.txt`; `registry-keys-before.txt`; `literals-expected.txt`.
  - The proof's base: `$PROOF/2a/code-fix2-junit.xml` and `code-fix2-br-cov.xml`, plan 2a's last local whole-suite run under branch coverage, made on 344a56d6, whose tree 4be429e1 equals (Rulings: The proof's shape).
  - The dumps: `parts-dump-test.py`, `parts-before.txt`; `schema-error-dump-test.py`, `schema-errors-before.txt`.
- `$JC`, `$CDC`, `$SPANS` and `$LITS`: the paths to `junit-compare`, `coverage-diff-check`, `py-func-spans` and `py-string-literals`.
- `$BASE`: the commit PR A's branch is cut from (Task 1; 4be429e1 when this plan was written). `$BASE2`: the develop commit the code PR's branch is cut from, after PR A merges.
- `$TPR`, `$THEAD`, `$CPR`, `$CHEAD`: each PR's number and head. `DIG-<PR A>` and `DIG-<code PR>`: the tickets Task 1 opens.

**The leak check.** Run it on everything before it is published: a commit message, a PR title or body, the diff a push publishes, a squash message. `/usr/bin/grep -n -i -F -f "$PROOF/leak-patterns.txt" <files>` must print nothing; to find a match, print line numbers only, never the line. The patterns file is outside the repository, and this plan never holds its values.

**Local runs.** Native only: never compose and never a local E2E. SQLite only: no row touches views.py, the forms app's only caller of `lock_session`, so no test of a lock runs on Postgres and the throwaway cluster stays stopped (Rulings: No lock tests). Read the 1-minute load first (`sysctl -n vm.loadavg`). Above 10, use `-n 2`. Run tests under `nice -n 10`. A shell call ends at 10 minutes; anything longer runs in the background, writing to a log that ends with an `exit=` line. Every local coverage run is the whole suite, slow tests included: most of the forms app's tests that read a printed page or an oracle are slow-marked.

**Git and pre-commit.**

- Git goes through `/opt/local/bin/git`, one git command per call, each prefixed by `cd <worktree> &&`. Never `git -C` on the shared checkout.
- Stage files by name.
- Before each commit: `PRE_COMMIT_HOME="$PROOF/pre-commit" uvx pre-commit run --files <each changed file>`, then `git commit --no-verify`.
- No agent attribution trailer or footer in a commit message, a squash commit's included (9.6).
- Never force-push or amend a pushed commit. Never push to develop, main or prod. Merge only as Rulings: Merging says.
- Compare files with `/usr/bin/diff` or `/usr/bin/cmp` (9.10, P5).

**The PRs and Plane.**

- Each PR opens as a draft against develop, so the paid review workflow skips it until it is marked ready, once, after its last push.
- In Plane, plan 2b is two new children of DIG-655 (Task 1). Comments are fine; a state change waits for the owner's word.

**What the owner approves with this plan.**

- The coordinator creates the unit worktrees and branches on the external drive, the throwaway `/simplify` worktree, and the Plane tickets, and removes the worktrees when done.
- The coordinator applies PR A's reviewed dry-run diffs and the code PR's reviewed trial diffs itself (Rulings), and fix rounds go to one-agent workflows.
- The owner's decisions D1 to D5 under Rulings, as written.
- The coordinator marks each PR ready once, runs the reviews, and merges each PR as Rulings: Merging says, under the owner's standing word of 2026-12-25 ("until the goal is met, merge every PR once the CI goes green"). A second ready, after a fix round, needs the owner's yes.

Not approved here, so the coordinator stops and asks first: a force-push; a second ready; a Plane state change; any change outside Tables T and C; a merge Rulings: Merging holds back.

**Precondition.**

- The owner approved this plan, and it is committed and pushed on feat/step5-pass2.
- Develop's latest push run is green (R8): run 51759667593 on 4be429e1 was, with all 8 jobs.

## Rulings

- **The plan's place.** Plan 2a merged (#94 2a878609, #95 4be429e1), so the owner's order (each of 2a to 2d written, approved and merged before the next is written) lets plan 2b be written. Plans 2c (eligibility and districts, documents, audit, users, content and config) and 2d (the generator tools) follow; plans 3 (the frontend) and 4 (the cross-area PR, then the docs PR) are unchanged.
- **The recon, its verification and the reconciliation.** The forms recon (`$PROOF/recon/forms.json`, at e945af6a), its verification (`$PROOF/verify/forms.json`) and a second survey made during plan 2a were reconciled into one table at 369e5fd1 (`$PROOF/2b-input/reconciled-forms.md`, 27 rows). They are not run again: no file under backend/apps/forms changed from e945af6a to 4be429e1. Ruff 0.8.5 lists twelve functions over 10 in the app; nine are source functions, each with a row, and three are tests (`test_every_claims_slot_binds_the_row_and_column_its_box_is_on` 13, `test_every_petition_rule_has_a_fix_on_the_step_that_asks_it` 12, `_named_steps_and_pages` 28), which are pass 3's (8.3).
- **What "worthwhile" means here** (plan 1's ruling, carried). A row stays when it brings a function under C901's 10, or removes about 15 net lines or more of duplication, and the tests it needs first are few. Every weak row was given a test in PR A or dropped.
- **The rows.**
  - In (Table C): forms-1 `validate_schema` (with forms-2 folded in), forms-3 `_resolve_parts`, forms-5 (one sheet-part builder for five copies), forms-6 (one `_refused` for three copies), forms-12 `PDFFormFiller._plan`, forms-13 `resolve_binding`, forms-14 `fit`, forms-15 `binding_fix`, forms-16 `_groups`, forms-17 `time_packet`'s `Command.handle`, forms-18 `record_value`, cloud-11 (seven Form 122A-1 Column A rules to one factory) and cloud-12 (nine A/B totals over one factory).
  - Narrowed:
    - forms-2 (DIG-536 item 1, `validate_schema`'s three binding-prefix loops) has no row of its own: inside forms-1 the three loops become one, in the order petition., schedule_i., affairs., each sorted as today.
    - forms-14 takes both extractions (`_candidate_sizes` and `_wrapped_at`): one alone leaves `fit` at 13.
    - forms-18 moves only `record_value`'s tail; the branch that names `AFFAIRS_CELLS` stays, for test_answer_records.py.
  - Out:
    - forms-4 (no net lines, no score; the claims rows are already read once a call), forms-8 and forms-9 (no lines saved, and a cache would hold filer text), forms-19 (one short function, under 15 lines), forms-20 (two wrap loops that measure with different fonts; a shared packer adds what it removes), forms-21 and forms-22 (views.py: nothing proposed, and the four conditional writes differ on purpose), cloud-13, cloud-16 and cloud-17 (under the line test, or they hide rule names from word searches).
    - forms-7, the duplicate `_fits` in three modules and the import cycle behind it (DIG-661): it nets about five lines and lowers no score, so it misses the test; it stays DIG-661's.
    - forms-11, `sheets.LINE_WIDTH`, a live alias: it goes with the alias `GATE` in the pass's last PR (plan 1's ruling), which also takes forms-10, the module name `explain_split`, whose rename needs three intake test files (cross-area).
- **No lock tests.** views.py is the only forms module that calls `lock_session`, and no row touches it, so no change here can move a read across a lock (8.2), and PR A adds no Postgres test. CI's Postgres job runs as always; junit-compare shows it unchanged.
- **A new file only where the folder already has that kind of module** (plan 1's ruling, carried). Plan 2b adds none: every helper sits in its caller's module, except forms-5's builder, which sits in fill_resolver.py beside `_line_width` (sheets.py and the three fit modules import from fill_resolver already), and forms-6's `_refused`, which sits in pdf_filler.py beside `check`.
- **PR A's tests come from the dry run.** Three sonnet agents, in three throwaway worktrees at 4be429e1 (one per file group: schema.py; the engine; the other services and the command), wrote Table T's tests and ran each against the wrong refactors it guards against. Each mutation was a real edit, saved by `git diff` before it was undone, so every mutation file is git's own output. The result: 11 tests, 25 cases, each passing at 4be429e1; 26 mutations, 25 of which failed their tests on an assertion, and one (`B4-3`, `match` against `fullmatch`) that no real binding can tell apart, which Table T lists as not pinned. A fourth agent added the `time_packet` test that judges the two budgets apart; it also pins the two printed budgets (mutation `C2-3`), which nothing pinned before. The coordinator checked each diff (one agent's edit had dropped a space from an existing line, `_TORONTO` in test_claims_bindings.py; restored, and every diff now removes no line), applied all three in each worktree, and ran all 25 paired mutations again with every test in place: each failed on its assertion. PR A applies the three test diffs, and Task 2 runs every mutation again on PR A's tree.
- **The code comes from the trial.** Three sonnet agents, one per file group, each in its own throwaway worktree at 4be429e1 with all of PR A's tests applied, made Table C's changes from the briefs in `$P2B/dryrun-code-workflow.js` and ran their gates (Table C's header). The coordinator then read all three diffs line by line, checked the claims behind each merge (the one reader of `line_width`, the stand-in in test_petition_fit.py, the precedent for cloud-12's assignments), composed the three in one worktree and ran every gate on the whole: the dumps, the string literals, the registry keys, C901 and the whole suite under branch coverage. One finding changed the brief: forms-6's premise was wrong, since an intake test calls `affairs_fit._refused` with one argument, so that function stays as a one-line delegate (Table C). One change is the coordinator's: the two adjacent literals left in one message are joined, in `dry-code-a.diff` (Table C, forms-1). The code PR applies the three diffs, one commit each.
- **The dumps** (the forms analogue of plan 2a's query counts). Tier 3's oracle asserts chosen boxes, not whole documents, and a test's `==` can't see a dictionary's key order. So the dry run wrote two throwaway tests, kept in `$P2B` and never committed:
  - `parts-dump-test.py`: for each of the six seeded personas, each form of its packet in order (16, 16, 17, 17, 16 and 17 forms: 99 form parts, one copy and one sheet), `json.dumps` of `build_parts` with no `sort_keys` (or the refusal's class and sentence), each call on a freshly read session with the number of queries it made, one line each. Then one synthetic line: Form 107 on the last persona's session with line 13's rows past its boxes and a line 12 statement (Table T's forms-3 setup), so the dump holds an overflow sheet (`f107_l13`, from `_sheet`) and a statement sheet (`f107_l12`), each with Form 107's 42-point line column, which no persona's packet reaches (the personas' one sheet is a statement sheet, Schedule I's line 8a, with the 36-point default). Runs on unchanged code were byte-identical, the 105 persona lines before and after the synthetic case was added (`$P2B/parts-before.txt`, 106 lines; the first version is `parts-dump-test-v1.py` and `parts-before-v1.txt`). Its dates come from the pinned fill date.
  - `schema-error-dump-test.py`: for every real schema, `validate_schema` as the startup check calls it, on the schema unchanged and broken in each of three ways (a field dropped, a field's box renamed, a group's declaration dropped), for every slot field and an even sample of the rest (at most 60 a form), one line each: 4112 cases, 1769 of them giving no error (`$P2B/schema-errors-before.txt`, 4134 lines with a count a form at its top). It caches two pure reads (pypdf's `get_fields` by the template's bytes, and `sheets.prints_whole` by its arguments), without which it takes over 9 minutes; cached and uncached runs matched on the 7 forms compared uncached (Form 107 and Schedule A/B were not).
  - What they reach. The parts dump runs the resolver and every rule a persona's packet reads, but none of the fit modules (forms-5's three copies, forms-6), `_plan`'s refusals, `binding_fix` or `time_packet`, which Table T's tests and the files Table C names pin instead. The schema-error dump runs about 60 lines of `validate_schema` fewer than the whole suite: the error lines for breakages it doesn't make. The whole suite ran every line of `validate_schema` but one at 4be429e1 (line 381, which Table T's forms-1 capacity test now runs), and `py-string-literals` shows no message changed (Task 5 Step 4).
  - The code PR's tree must give the same bytes from both (Task 5).
- **The proof's shape** (plan 2a's, with the dumps in place of the query counts).
  - **PR A** adds tests, so its run differs from develop's by exactly the added cases: `junit-compare --expect-added "$P2B/expected-added.txt"` exits 0 on the main job, and plain `junit-compare` on the Postgres job. Coverage (R4): `coverage-diff-check --allow-gain`, the same or higher on every line and branch. CI's reports carry lines only, so the branch half is the local `--cov-branch` runs at `$BASE` and on PR A's tree (Task 2 Step 2).
  - **The code PR** changes no test, so `junit-compare` exits 0 on both jobs against develop's run on the commit its run merged into, and `coverage-diff-check` exits 0, every unchanged line keeping its status, with `--expect-added-uncovered` holding only lines already uncovered at the base that moved into a helper, each named by its base line. The two dumps match byte for byte, and `manage.py check` passes (pytest runs no system check).
  - **Complexity and size** (8.2's evidence): `uvx ruff@0.8.5 check --no-cache --select C901 --config 'lint.mccabe.max-complexity=0' --output-format concise <the PR's files>` and `"$SPANS" <the PR's files> --all`, at the base and at the head. Every function Table C names, the new helpers included, ends at or below 10, or the PR body says why not.
- **`/simplify`, as 9.10 P3 says, with plan 1's departure.** After the code PR's commits, the coordinator runs `/simplify <file>` on each of its files in `$SIMP`. Its edits there are findings, each ruled before it reaches the PR: applied by a fix round only when it is inside a function Table C names, keeps every order, byte and sentence, changes no test, and moves no name another module imports; any other is listed in the ledger for a later plan, and one that needs another area's file goes to plan 4's cross-area PR.
- **Merging** (the owner's standing word, 2026-12-25 03:01: "until the goal is met, merge every PR once the CI goes green"). The coordinator merges a PR without asking when all of these hold, and records each in the ledger:
  - every CI job on its head is a success (all 8), and the run merged into develop's head as it stands at the merge (`git fetch`, `rev-parse origin/develop`);
  - its proof is clean: junit-compare and coverage-diff-check exit as Task 3 or Task 6 says, and, for the code PR, both dumps match, `manage.py check` passes, and the string literals and registry keys compare as Task 5 Step 4 says;
  - every review finding of Critical or Important is fixed, or refuted with the file and line that refute it, written in the PR body. A Critical the coordinator refutes alone, with no reviewer agreeing, holds the merge for the owner; a refuted Important does not, and the end-of-plan report lists it;
  - the squash message is checked (no trailer, the leak check prints nothing, every count and name checked against the diff).
  - Any other case is a stop: the coordinator asks the owner first.
- **Tickets** (9.9: the open cleanup tickets in the area).
  - DIG-536 item 1 (schema.py's `petition_bindings` also holds `schedule_i.` bindings) is done by forms-1's single prefix loop; its frontend item (fillPartyAddress's widened prefix) is plan 3's. A comment says so; the state waits for the owner.
  - DIG-681 (Form 107's line 12 statement prints after lines 13–28's sheets) stays open: PR A pins today's order on the owner's word (D2), so fixing the defect later changes that one test on purpose.
  - DIG-661 (forms-7's import cycle) stays open (Rulings: The rows).
  - `time_packet`'s six open tickets (DIG-335, DIG-385, DIG-405, DIG-412, DIG-424, DIG-593) change what the command reports or how it is tested: a refactor takes none of them. Table T's `time_packet` tests pin the report's order and judge the two budgets apart, which DIG-412 asks for; a comment says so, and DIG-412 stays open for its unpinned defaults.
  - DIG-427 (a docstring of `check()` and `plan_sheet`) is documentation, for plan 4's docs PR.
  - No PR closes a ticket.
- **The owner's decisions with this plan.**
  - D1: one code PR for the area, as 7.3 says ("one code PR per area"), in three commits, one for each file group, in the order A, B, C: the trial's three diffs compose with no overlap (17 files, PR A's six test files and Table C's eleven, +1339 −731 with the tests). Its reviews go group by group: three fresh Claude reviewers, one for each commit, each with the whole diff for context, and the cross-model review given each group's diff on its own (Task 7). Cost: one Critical or Important finding in any group holds the whole PR, and a fix after it is marked ready needs a second ready, which needs the owner's yes. Two or three code PRs would be a departure from 7.3, so that is the owner's choice, not the coordinator's.
  - D2: PR A pins Form 107's current sheet order, line 13's sheet before line 12's statement, with a comment naming DIG-681 (the owner's answer, 2026-12-25).
  - D3: the code PR applies the trial's three diffs (above), with the one joined message.
  - D4: no Postgres runs in this plan (Rulings: No lock tests). CI's Postgres job still runs on every PR. Cost if wrong: a Postgres-only difference shows first in CI rather than locally.
  - D5: merging as Rulings: Merging says, under the standing word, with a refuted Critical held for the owner.

## Review Focus

1. **A form prints differently by a byte.** A reordered key, a sheet part built with another name or line column, or a statement sheet built before the slot sheets, still passes every test that reads one value or compares dictionaries with `==`.
   - Expected: the parts dump, its synthetic Form 107 line included (an overflow sheet and a statement sheet, each with a 42-point line column), matches byte for byte on the code PR's tree, and Table T's forms-3 test (Form 107's sheet order) passes unchanged. The fit modules' sheet parts, which the dump never builds, go only to `check()` and `plan_sheet`, whose one reader of `line_width` is `sheet_spec` (sheets.py:183, default 36), so the `line_width` they now leave out at 36 measures the same; their too-long tests measure through it.
   - Checked by Task 5's gates.
2. **The startup check reports the wrong error, or in another order.** A split of `validate_schema` that runs a block early, regroups the per-group checks, or interpolates the wrong name, still passes every test that asserts only an error's code.
   - Expected: Table T's forms-1 tests (exact messages, one ordered list across the blocks, the repeat-capacity sentence, a sheet with no columns) pass unchanged, and the schema-error dump matches byte for byte.
   - Checked by Task 5's gates.
3. **A refusal sends the filer to the wrong step.** A moved claims block in `binding_fix` that sends Form 108's choices, its exempt box or a lease's name to Amounts Owed passes every existing test, which names no such binding.
   - Expected: Table T's forms-15 cases pass unchanged.
   - Checked by Task 6.
4. **The checker raises a different error first.** A `_plan` that checks a box's state inside the loop that resolves keys, or plans text before every state is checked, changes which refusal a filer reads when two things are wrong.
   - Expected: Table T's forms-12 precedence cases pass unchanged.
   - Checked by Task 6.
5. **The timing report swaps its budgets or its order.** A moved summary tail that compares Generate All with the download budget, or lists forms out of packet order, still passes a test whose budgets are equal.
   - Expected: Table T's forms-17 tests, which set the budgets apart, pass unchanged.
   - Checked by Task 6.

---

### Task 1: Re-check the base, open the tickets, make PR A's worktree

**Files:** Create `$TUNIT` on `refactor/pass2-forms-tests` and `$TUNIT/backend/logs/`.

**Interfaces:** Produces `$BASE`, the ticket ids and `$TUNIT`.

- [ ] **Step 1: Find the base.** `cd "$COORD" && /opt/local/bin/git fetch origin`, then `cd "$COORD" && /opt/local/bin/git rev-parse origin/develop`, and record it in the ledger as `$BASE`.
  - Expected: `4be429e1…`.
  - If it differs: write `cd "$COORD" && /opt/local/bin/git diff --stat 4be429e1 "$BASE"` to the ledger. For every file of Tables T and C it names, apply the dry-run diffs at `$BASE` in a throwaway worktree and run Task 2's Steps 2 and 3 there; fix any test that no longer passes or no longer fails under its mutation, and record the change before going on. If a Table C file moved, that group's code trial runs again at `$BASE` (Task 5 Step 1).
- [ ] **Step 2: Check develop is green** (R8): `gh run list --workflow ci.yml --branch develop --event push --limit 1 --json headSha,conclusion`. Expected: `$BASE` and `success`.
- [ ] **Step 3: Open the tickets** in Plane, children of DIG-655, low priority: "Step 5 pass 2, forms: tests first" (PR A) and "Step 5 pass 2, forms: simpler code" (the code PR). Each description names this plan and its table. Record the ids.
- [ ] **Step 4: Make the worktree.** `cd "$COORD" && /opt/local/bin/git worktree add --no-track -b refactor/pass2-forms-tests "$TUNIT" "$BASE"`, then `mkdir -p "$TUNIT/backend/logs"`.
  - Expected: `cd "$TUNIT" && /opt/local/bin/git log -1 --format=%H` prints `$BASE`.
- [ ] **Step 5: The base run.** If `$BASE` is 4be429e1, plan 2a's last local run is the base, since its tree is 4be429e1's (Placeholders): `cp "$PROOF/2a/code-fix2-junit.xml" "$P2B/base-junit.xml"` and `cp "$PROOF/2a/code-fix2-br-cov.xml" "$P2B/base-br-cov.xml"`, and the ledger records 15485 passed and 90 skipped. Otherwise, on `$TUNIT` before Task 2 applies anything, in the background: `cd "$TUNIT/backend" && . "$PROOF/env.sh" && nice -n 10 "$PY" -m pytest -n 4 --dist load -q -p no:cacheprovider --cov=apps --cov=config --cov-branch --cov-report=xml:"$P2B/base-br-cov.xml" --junitxml="$P2B/base-junit.xml" > "$P2B/base.log" 2>&1; echo "exit=$?" >> "$P2B/base.log"` (Task 1 Step 5's command, which later steps reuse). Expected: `exit=0`; its passed and skipped counts are recorded in the ledger.

### Task 2: PR A, the tests first

**Files:** Modify the test files Table T names, in `$TUNIT`. Create `$P2B/expected-added.txt`, `$P2B/mutation-runs.txt`, `$P2B/protected-tests.txt`, `$P2B/commit-msg-tests.txt` and `$P2B/pr-body-tests.md`.

**Interfaces:** Consumes `$BASE` and Task 1's base run. Produces `$THEAD` and `$TPR`.

- [ ] **Step 1: Apply the dry run's diffs.** For each test diff Rulings names: `cd "$TUNIT" && /opt/local/bin/git apply --check "$P2B/<diff>"`, then without `--check`.
  - Expected: `cd "$TUNIT" && /opt/local/bin/git status --porcelain` lists exactly Table T's files, each `M`, all under backend/apps/forms/tests/.
- [ ] **Step 2: Run the new tests on unchanged code**, in the background: Task 1 Step 5's command, writing `tests-br-cov.xml`, `tests-junit.xml` and `tests.log`.
  - Expected: `exit=0`, and the base's passed count plus Table T's cases, the skipped count the same.
  - `"$JC" --print-only-candidate "$P2B/base-junit.xml" "$P2B/tests-junit.xml" > "$P2B/expected-added.txt"`: exactly Table T's cases, as junit-compare names them; `wc -l` prints Table T's count. Then `"$JC" --expect-added "$P2B/expected-added.txt" "$P2B/base-junit.xml" "$P2B/tests-junit.xml"` exits 0.
  - `cd "$TUNIT" && /opt/local/bin/git diff --no-color "$BASE" -- backend > "$P2B/pr-a.diff"`, then `"$CDC" --root backend/apps/ --root backend/config/ --allow-gain --base-rev "$BASE" --repo "$TUNIT" "$P2B/base-br-cov.xml" "$P2B/tests-br-cov.xml" "$P2B/pr-a.diff"` exits 0, lines and branches the same or higher; record its gains.
- [ ] **Step 3: Run each mutation again.** For each line of `$P2B/mutation-pairs.txt` (a mutation and its tests): `cd "$TUNIT" && /opt/local/bin/git apply "$P2B/mutations/<id>.diff"`, run its tests, record the failure lines, then `cd "$TUNIT" && /opt/local/bin/git checkout -- <the source file the diff names>`. Run the loop under `bash -c`.
  - Expected: each paired test fails, as Table T says, and never with an import, fixture or collection error. After the last revert, `cd "$TUNIT" && /opt/local/bin/git status --porcelain` lists Table T's test files only.
  - Write each file's command and failure lines to `$P2B/mutation-runs.txt`. A test that passes under its mutation stops the task: it pins nothing, so it is fixed or taken out (with the owner told) before going on.
- [ ] **Step 4: List the protected tests** (8.3) in each file Table T touches: every test that checks access control, encryption at rest, UPL wording or the advice bans, or that a reply, message or log leaks nothing it shouldn't. Write them to `$P2B/protected-tests.txt` with path and line. Expected: `cd "$TUNIT" && /opt/local/bin/git diff --numstat "$BASE"` shows 0 removed lines in every file, so none of the listed tests changed.
- [ ] **Step 5: Lint.** `cd "$TUNIT" && uvx ruff@0.8.5 check backend/`: "All checks passed!". Then the pre-commit run on Table T's files: every hook Passed or Skipped, and no file changed (if black rewraps a line, check the change is whitespace in an added line and run it again).
- [ ] **Step 6: Commit, push, open the draft PR.**
  - Commit message: subject "Step 5 refactor pass 2: pin the forms engine's orders and refusals before simplifying it (DIG-<PR A>)"; the body lists the tests by file, says each passes on today's code and failed under the wrong refactor it names, and carries no trailer.
  - `cd "$TUNIT" && /opt/local/bin/git add <each Table T file>`, commit with `--no-verify -F "$P2B/commit-msg-tests.txt"`, and check `git log -1 --format=%B` has no trailer.
  - The leak check on `cd "$TUNIT" && /opt/local/bin/git diff "$BASE" HEAD`, the message and the PR body: nothing.
  - `cd "$TUNIT" && /opt/local/bin/git push -u origin refactor/pass2-forms-tests`, then `cd "$TUNIT" && gh pr create --draft --base develop --head refactor/pass2-forms-tests --title "<the subject>" --body-file "$P2B/pr-body-tests.md"` (Template 2, with its pending sections marked). Record the number as `$TPR`.
  - Expected: `gh pr view "$TPR" --json baseRefName,isDraft,commits --jq '"\(.baseRefName) \(.isDraft) \(.commits|length)"'` prints `develop true 1`.

### Task 3: PR A's CI proof

**Files:** Create `$P2B/runs/<run id>/` with a fresh folder per artifact, and `$P2B/compare-tests-main.txt`, `compare-tests-pg.txt` and `compare-tests-cov.txt`.

- [ ] **Step 1: Wait for the run** on `$THEAD`: `gh run list --workflow ci.yml --branch refactor/pass2-forms-tests --event pull_request --json databaseId,headSha,status,conclusion --limit 3`, then `gh run watch <id> --exit-status > "$P2B/watch-<id>.out" 2>&1` in the background. Expected: success, all 8 jobs. On a red job, read its log first.
- [ ] **Step 2: Find the develop commit it merged into**: the Backend Tests job log's `HEAD is now at <merge> Merge <head> into <develop commit>` line, and develop's push run on that commit (success). Never pick the commit by time.
- [ ] **Step 3: Download both runs' backend artifacts**, `backend-results-<attempt>` and `backend-postgres-results-<attempt>`, each into a fresh folder.
- [ ] **Step 4: Compare** (Rulings: The proof's shape).
  - `"$JC" --expect-added "$P2B/expected-added.txt" <develop's junit.xml> <PR A's junit.xml> > "$P2B/compare-tests-main.txt"`: exit 0, every listed case seen and passed, and nothing else different. Also print the `tests=`, `skipped=` and `failures=` of each file's `<testsuite>` element, for the PR body.
  - `"$JC" <develop's junit-postgres.xml> <PR A's> > "$P2B/compare-tests-pg.txt"`: exit 0 (PR A adds no Postgres test).
  - `cd "$TUNIT" && /opt/local/bin/git diff --no-color -M "$BASE" "$THEAD" -- backend > "$P2B/pr-tests.diff"`, then `"$CDC" --root backend/apps/ --root backend/config/ --allow-gain --base-rev "$BASE" --repo "$TUNIT" --limit 30 --out "$P2B/compare-tests-cov.full.txt" <develop's coverage.xml> <PR A's coverage.xml> "$P2B/pr-tests.diff" > "$P2B/compare-tests-cov.txt"`: exit 0. Record the gains.
  - A difference beyond these is a finding, read before anything else. A flaky test is the likeliest cause: rerun the failed job once (`gh run rerun <id> --failed`) and compare again.
- [ ] **Step 5: Frontend and E2E counts**: the run's Frontend Tests counts equal develop's run's, and E2E shows 9 passed.

### Task 4: PR A's reviews and merge

**Files:** Modify `$P2B/pr-body-tests.md`. Create `$P2B/review-claude-tests.md`, `$P2B/agy-prompt-tests.txt`, `$P2B/review-agy-tests.md` and `$P2B/squash-msg-tests.txt`.

- [ ] **Step 1: The fresh Claude reviewer** (opus). It gets the review package over `$BASE`..`$THEAD` (made with the subagent-driven-development skill's `scripts/review-package`), design 5, 8.2 and 8.3, this plan's Rulings, Review Focus and Table T, and `$P2B/mutation-runs.txt`. Its questions:
  - Does each test pin what its name and Table T say, and would it fail under the wrong refactor it names?
  - Is each named for a business outcome, and does it mock no logic (project rule 10)?
  - Does any test duplicate an existing one?
  - It cites file and line for each finding.
- [ ] **Step 2: The cross-model review.** Write the instruction (find a test that pins nothing, pins the wrong thing, or duplicates another; list each as `file:line — issue`; answer from this prompt alone and run no commands) to `$P2B/agy-prompt-tests.txt`, then `cat "$P2B/agy-prompt-tests.txt" "$P2B/pr-tests.diff" | agy-delegate --read-only --model "<the strongest model agy models lists>" --timeout 15m - > "$P2B/review-agy-tests.md" 2>&1`, with no `--dir`. Expected: its `AGY_USAGE` line says SUCCESS. Record the model that answered.
- [ ] **Step 3: Reconcile both reviews.** Check each finding against the code. A Critical or Important finding gets a fix commit in `$TUNIT` (Steps 2 to 5 of Task 2 again on the changed tests), and Task 3 runs again on the new head. A refuted finding is written in the PR body with the file and line that refute it.
- [ ] **Step 4: Fill in the PR body** (local gates, mutation runs, CI proof, reviews), run the leak check, and `gh pr edit "$TPR" --body-file "$P2B/pr-body-tests.md"`. Every count and name in the body is checked against `git diff "$BASE" "$THEAD"` and the run files, never written from memory.
- [ ] **Step 5: Mark it ready, once.** `gh pr ready "$TPR"`, then read and reconcile the repo's Claude review as in Step 3, add its verdict to the body, run the leak check again and edit the body. A fix after this starts with `gh pr ready --undo "$TPR"`, and marking it ready again needs the owner's yes.
- [ ] **Step 6: Merge** (Rulings: Merging).
  - Write `$P2B/squash-msg-tests.txt` (the commit body, no trailer or footer). Check every count and every name in it against `git diff --stat "$BASE" "$THEAD"`, the test names in the diff and the junit files' `<testsuite>` counts: a squash message can't be corrected once merged. Expected: the leak check prints nothing, and `/usr/bin/grep -c -i -E 'co-authored-by|claude-session|generated with'` on it prints 0.
  - Check develop hasn't moved under the proof (`git fetch`, `rev-parse origin/develop`). If it has, read what moved, and rebase only if a moved file is one of Table T's or one they import or read; a rebase means a force-push, so ask the owner first, then run Task 3 again.
  - When every condition of Rulings: Merging holds: `cd "$COORD" && gh pr merge "$TPR" --squash --match-head-commit "$THEAD" --subject "<title> (#$TPR)" --body-file "$P2B/squash-msg-tests.txt"`, without `--delete-branch`. Record the merge and the conditions in the ledger.
  - Develop's push run on the squash commit must be green before Task 5 starts. Record it as `$BASE2`'s run.

### Task 5: The code PR

**Files:** Create `$CUNIT` on `refactor/pass2-forms-code` from `$BASE2`, and, in `$P2B/code/`, `commit-msg-a.txt`, `commit-msg-b.txt`, `commit-msg-c.txt`, `pr-body-code.md` (Template 2), `c901-pr-before.txt`, `c901-pr-after.txt`, `spans-pr-before.txt`, `spans-pr-after.txt`, `expected-added-uncovered.txt` (empty), `parts-after.txt`, `schema-errors-after.txt`, `registry-keys-after.txt`, `literals-compare.txt` and `simplify-findings.md`. Modify Table C's eleven files.

**Interfaces:** Consumes `$BASE2` and PR A's local runs (`tests-junit.xml`, `tests-br-cov.xml`). Produces `$CHEAD` and `$CPR`.

- [ ] **Step 1: Set up.** `cd "$COORD" && /opt/local/bin/git fetch origin`, record `rev-parse origin/develop` as `$BASE2`, then `cd "$COORD" && /opt/local/bin/git worktree add --no-track -b refactor/pass2-forms-code "$CUNIT" "$BASE2"` and `mkdir -p "$CUNIT/backend/logs"`.
  - If `$BASE2` holds more than PR A since `$BASE`: `cd "$CUNIT" && /opt/local/bin/git diff --stat "$BASE" "$BASE2"` to the ledger. If it names a Table C file, that file's group's code trial runs again at `$BASE2`: one sonnet agent in a throwaway worktree, briefed with the group's trial brief (`$P2B/dryrun-code-workflow.js`) with its base, worktree and output names changed, and its new diff and numbers replace the trial's after the coordinator reads them as Table C's were read. If it names any other backend file, the local runs are made again at `$BASE2` (Task 1 Step 5's command, writing `pr-base-junit.xml` and `pr-base-br-cov.xml`), and Steps 3 and 6 compare against those.
- [ ] **Step 2: Apply the trial's diffs.** For each of `dry-code-a.diff`, `dry-code-b.diff` and `dry-code-c.diff`, in that order: `cd "$CUNIT" && /opt/local/bin/git apply --check "$P2B/<diff>"`, then without `--check`. (`dry-code-a.diff` already holds the joined message, Table C's forms-1.)
  - Expected: `cd "$CUNIT" && /opt/local/bin/git status --porcelain` lists exactly Table C's eleven files, each `M`; `cd "$CUNIT" && /opt/local/bin/git diff --numstat` gives schema.py 638 added and 393 removed and the other ten files the three diffs' own counts (Table C's diffs, `git apply --numstat` on each); and `/usr/bin/grep -c -F '" "' backend/apps/forms/schema.py` prints 0, as at `$BASE2` (no split literal left).
- [ ] **Step 3: The gates**, the load read first.
  - `cd "$CUNIT" && uvx ruff@0.8.5 check backend/`: "All checks passed!". The project formats with black, through pre-commit (below); CI runs `ruff check` only, so `ruff format --check` is no gate.
  - `cd "$CUNIT/backend" && . "$PROOF/env.sh" && "$PY" manage.py check --settings=config.settings.test`: "System check identified no issues (0 silenced)." `"$PY" manage.py makemigrations --check --dry-run --settings=config.settings.test`: "No changes detected".
  - The pre-commit run on the PR's files: every hook Passed or Skipped, and no file changed.
  - C901 and spans of the PR's files at `$BASE2` (each copied out with `cd "$CUNIT" && /opt/local/bin/git show "$BASE2":<path> > "$P2B/code/base2/<path>"` and measured there) and on the tree: the commands under Rulings (The proof's shape), writing `c901-pr-before.txt`, `c901-pr-after.txt`, `spans-pr-before.txt` and `spans-pr-after.txt`. Expected: every function's score is the one Table C gives.
  - The dumps: copy `$P2B/parts-dump-test.py` and `$P2B/schema-error-dump-test.py` into `$CUNIT/backend/apps/forms/tests/` as `test_zz_parts_dump.py` and `test_zz_schema_error_dump.py`, run each with `DUMP_OUT` set to `$P2B/code/parts-after.txt` and `schema-errors-after.txt`, then delete both copies. Expected: `/usr/bin/cmp` of each with `$P2B/parts-before.txt` and `$P2B/schema-errors-before.txt` prints nothing, and `cd "$CUNIT" && /opt/local/bin/git status --porcelain` lists the PR's files only.
  - In the background, the whole suite with branch coverage: Task 1 Step 5's command on `$CUNIT`, writing `code-br-cov.xml`, `code-junit.xml` and `code.log` in `$P2B/code/`. Expected: `exit=0`, and `"$JC" "$P2B/tests-junit.xml" "$P2B/code/code-junit.xml"` exits 0 (every test unchanged). Then `cd "$CUNIT" && /opt/local/bin/git diff --no-color -M "$BASE2" -- backend > "$P2B/code/pr-code.diff"` and `"$CDC" --root backend/apps/ --root backend/config/ --base-rev "$BASE2" --repo "$CUNIT" --print-added-uncovered "$P2B/tests-br-cov.xml" "$P2B/code/code-br-cov.xml" "$P2B/code/pr-code.diff" > "$P2B/code/compare-code-cov-local.txt"`: exit 0, listing exactly the two partly covered lines Table C's header names (at their new line numbers), each read as Task 6 Step 3 says. These reports carry branches, so a partly covered line shows here, spelled with its branch count; it goes in the PR body's coverage line, never in `expected-added-uncovered.txt`, which is CI's (lines only).
- [ ] **Step 4: Check the change** (Global Constraints).
  - `cd "$CUNIT/backend" && . "$PROOF/env.sh" && "$PY" -m pytest apps/forms/tests/test_rule_fixes.py apps/forms/tests/test_answer_records.py apps/forms/tests/test_derivations.py -q -p no:cacheprovider`: exit 0 (these read the source or its registries; the whole suite ran them too, and this names them).
  - No registry key moves: `cd "$CUNIT/backend" && . "$PROOF/env.sh" && "$PY" manage.py shell -c "import json; from apps.forms.services.derivations import DERIVATIONS as D, PREDICATES as P, RULE_FIXES as R, ANSWER_BOX_RULES as A; print(json.dumps([list(D), list(P), list(R), sorted(A)]))" > "$P2B/code/registry-keys-after.txt"`, then `/usr/bin/cmp "$P2B/registry-keys-before.txt" "$P2B/code/registry-keys-after.txt"` prints nothing.
  - No message changes: `"$LITS" --compare --no-docstrings --before <each of the PR's files at $BASE2, copied out as Step 3 does> --after <the same files on the tree> > "$P2B/code/literals-compare.txt"` exits 1, and `/usr/bin/cmp` of its output with `$P2B/literals-expected.txt` prints nothing: the trial's own result, 43 literals removed and none added, which are forms-2's two folded copies (`'E007'` and `f"{binding!r}: {problem}"`, two of each) and the key literals of the four sheet-part dictionaries forms-5 merges (`'kind'`, `'sheet'`, `'group'`, `'title'`, `'columns'`, `'label'`, `'width'`, `'name'`, `'rows'`, four of each, and `'line_width'`, three, which only the fit modules' copies wrote as a literal). The tool ignores docstrings and how a literal is split, so the joined message (Table C, forms-1) compares equal.
- [ ] **Step 5: Commit three times, push, open the draft PR.**
  - The three messages, each with no trailer and a body listing its group's Table C rows with each function's C901 score before and after (from Step 3's files): `commit-msg-a.txt`, "Step 5 refactor pass 2: the forms startup check in one helper a block (DIG-<code PR>)"; `commit-msg-b.txt`, "Step 5 refactor pass 2: the forms engine's sheet parts, refusals and resolver in helpers (DIG-<code PR>)"; `commit-msg-c.txt`, "Step 5 refactor pass 2: the forms services' and timing command's long functions in helpers (DIG-<code PR>)".
  - `pr-body-code.md` from Template 2, its pending sections marked. The PR's title: "Step 5 refactor pass 2: simpler forms code (DIG-<code PR>)".
  - The leak check on the three messages, the body, the title and `cd "$CUNIT" && /opt/local/bin/git diff "$BASE2"`: nothing. `expected-added-uncovered.txt` is made empty.
  - For each group in the order A, B, C: `cd "$CUNIT" && /opt/local/bin/git add <the group's files>`, then `cd "$CUNIT" && /opt/local/bin/git commit --no-verify -F "$P2B/code/commit-msg-<group>.txt"`. Expected: `cd "$CUNIT" && /opt/local/bin/git status --porcelain` prints nothing after the third; `git log --format=%B "$BASE2"..HEAD` has no trailer; `git diff --stat` of each commit names only its group's files.
  - `cd "$CUNIT" && /opt/local/bin/git push -u origin refactor/pass2-forms-code`, then `cd "$CUNIT" && gh pr create --draft --base develop --head refactor/pass2-forms-code --title "<the title>" --body-file "$P2B/code/pr-body-code.md"`. Record `$CHEAD` and `$CPR`. The squash merge (Task 7) makes the three one commit on develop; they are three only for review.
- [ ] **Step 6: `/simplify` on Table C's files** (Rulings).
  - `cd "$COORD" && /opt/local/bin/git worktree add --detach "$SIMP" "$CHEAD"`.
  - For each of the PR's files: run `/simplify "$SIMP/<file>"`. Then `cd "$SIMP" && /opt/local/bin/git diff > "$P2B/code/simplify.diff"`.
  - Rule each hunk into `simplify-findings.md`: apply (inside a function Table C names, keeps every order, byte and sentence, changes no test, moves no name another module imports), later plan (with which), or not taken (why). Expected: no hunk applied unruled.
  - The hunks ruled "apply" go to the PR by a fix round (Template 1), adding a commit; then Steps 3 and 4 run again on the new head, the dumps included.
  - `cd "$SIMP" && /opt/local/bin/git status --porcelain --untracked-files=all` first: any untracked file the skill made is read, recorded in `simplify-findings.md` and deleted. Then `cd "$SIMP" && /opt/local/bin/git checkout -- .`, then `cd "$COORD" && /opt/local/bin/git worktree remove "$SIMP"`, without `--force`. Expected: `git worktree list` no longer shows it.

### Task 6: The code PR's CI proof

**Files:** Create `$P2B/runs/<run id>/`, and in `$P2B/code/` `compare-code-main.txt`, `compare-code-pg.txt` and `compare-code-cov.txt`. Modify `expected-added-uncovered.txt`.

- [ ] **Step 1: Wait for the run** on `$CHEAD` and find the develop commit it merged into, as Task 3 Steps 1 and 2 do.
- [ ] **Step 2: Download both runs' backend artifacts**, each into a fresh folder.
- [ ] **Step 3: Compare.**
  - `"$JC" <develop's junit.xml> <the PR's junit.xml> > "$P2B/code/compare-code-main.txt"`: exit 0, the same tests and outcomes. Print both files' `<testsuite>` counts for the PR body.
  - `"$JC" <develop's junit-postgres.xml> <the PR's> > "$P2B/code/compare-code-pg.txt"`: exit 0.
  - `cd "$CUNIT" && /opt/local/bin/git diff --no-color -M "$BASE2" "$CHEAD" -- backend > "$P2B/code/pr-code.diff"` (again, on the final head), then `"$CDC" --root backend/apps/ --root backend/config/ --base-rev "$BASE2" --repo "$CUNIT" --expect-added-uncovered "$P2B/code/expected-added-uncovered.txt" --limit 30 --out "$P2B/code/compare-code-cov.full.txt" <develop's coverage.xml> <the PR's coverage.xml> "$P2B/code/pr-code.diff" > "$P2B/code/compare-code-cov.txt"`.
  - Expected: exit 0 with an empty expected file. If the tool lists added lines uncovered, read each: an added line that today's code also had uncovered (moved into a helper) is explained by naming its base line, and goes in the expected file with that reason in a `#` comment. Any other is a path the refactor added that no test runs; it is a finding, read before anything else.
- [ ] **Step 4: Frontend and E2E counts** equal develop's run's.

### Task 7: The code PR's reviews and merge

**Files:** Modify `$P2B/code/pr-body-code.md`. Create, in `$P2B/code/`, `review-claude-a.md`, `review-claude-b.md`, `review-claude-c.md`, `agy-prompt-code.txt`, `pr-code-a.diff`, `pr-code-b.diff`, `pr-code-c.diff`, `review-agy-a.md`, `review-agy-b.md`, `review-agy-c.md` and `squash-msg-code.txt`.

- [ ] **Step 1: Three fresh Claude reviewers** (opus), one for each commit's file group (D1), dispatched together. Each gets the review package over `$BASE2`..`$CHEAD` (all three commits, for context), design 5 and 8.2, this plan's Rulings, Review Focus and Table C, and the C901 and spans files, and is told its scope is its group's commit and Table C rows; a finding outside its group is still reported, marked as such. Each writes `review-claude-<group>.md`. Their questions:
  - Does any change reorder a list, a part, an error or a dictionary's keys, change a sentence, a refusal or a returned value, or add or drop a query?
  - Does any shared helper merge two cases that differ today (Table C's "Keeps" names each)?
  - Does any change touch a test, a registry key, or a line a source-reading test reads (Global Constraints)?
  - Through `/simplify`'s four lenses (reuse an existing helper instead of a copy; flatten and split tangled functions; remove needless work; put logic at the right level), what does the diff miss or overdo? These are findings only.
  - It cites file and line for each finding.
- [ ] **Step 2: The cross-model review**, as Task 4 Step 2, asking for any change in behavior or order, once a group: `cd "$CUNIT" && /opt/local/bin/git diff --no-color -M "$BASE2" "$CHEAD" -- <the group's files> > "$P2B/code/pr-code-<group>.diff"`, then the same prompt with that diff, writing `review-agy-<group>.md`. Three calls, since one diff of about 1800 changed lines is more than one 15-minute call reads well.
- [ ] **Step 3: Reconcile.** A Critical or Important finding gets a fix round (Template 1), adding a commit, whose diff gets Steps 1 and 2 scoped to it; then Task 5 Steps 3 and 4 and Task 6 run again on the new head. A lens finding is applied only on a ruling recorded in the ledger. A refuted finding is written in the PR body with the file and line that refute it.
- [ ] **Step 4: Fill in the PR body, mark it ready once, and merge** as Task 4 Steps 4 to 6 do, with `"$CPR"`, `"$CHEAD"` and `$P2B/code/squash-msg-code.txt`. Every count and name in the body and the squash message is checked against `git diff "$BASE2" "$CHEAD"` and the run files before the merge. A moved file under the proof is one of Table C's files, or one they import or read; a rebase (asked first) runs Task 5 Steps 3 and 4 and Task 6 again.

### Task 8: After every PR merges

- [ ] **Step 1: Check develop.** Its push run on the code PR's squash commit is green. For each of the two squash commits, `git log -1 --format=%B` shows the subject and body prepared, no trailer, and the leak check prints nothing.
- [ ] **Step 2: Record S3 for the area**: the lines of code of the forms app's non-test files, and the count and worst score of their C901 functions, at `$BASE` and after the code PR. Write them in the ledger for plan 4's docs PR, with every PR body's "CLAUDE.md lines this makes stale" and each `simplify-findings.md`'s later-plan rows.
- [ ] **Step 3: Clean up.** `cd "$COORD" && /opt/local/bin/git worktree remove "$TUNIT"` and the same for `$CUNIT`, each after `git status --porcelain` prints nothing; `git branch -D` both branches (GitHub deletes the merged remote ones, so `ls-remote --heads origin <each>` prints nothing); `git fetch --prune`. Remove the dry-run worktrees the same way (`$EXT/pass2-dry-2b-a`, `-b` and `-c`), discarding their trial edits first, once `git diff` of each equals its saved diffs.
- [ ] **Step 4: Comment on each ticket** with its PR and the record, and on DIG-536 and DIG-412 (Rulings: Tickets). Their states wait for the owner's word. Then write plan 2c from `$PROOF/2c-input/reconciled-2c.md`, re-checked at its base.

---

## Table T: PR A's tests

Six files under backend/apps/forms/tests/, 11 test functions, 25 cases (Task 2 Step 2 checks the count against the junit files). Each passed at 4be429e1. Each mutation, applied at 4be429e1 with all of PR A's tests in place, failed its test on the test's own assertion (forms-12's three, by the other refusal's class escaping `pytest.raises`: `InvalidFieldValue` under B2-1, `ValueTooLong` under B2-2 and B2-3), never an import or setup error (`$P2B/mutation-runs.txt`, run again by the coordinator; Task 2 Step 3 runs them once more). The mutation files are `$P2B/mutations/<name>.diff`, each git's own output of a real edit, and `$P2B/mutation-pairs.txt` pairs each with its test. Every new test asserts a whole list, a whole refusal or a whole report, so an entry added, dropped or moved fails it.

With the tests applied at 4be429e1, the whole suite under branch coverage passed 15510 and skipped 90: plan 2a's base run (Placeholders) plus exactly these 25 cases (`junit-compare --expect-added`, exit 0, `$P2B/expected-added.txt`). `coverage-diff-check --allow-gain` over the test diffs exits 0 (`$P2B/compare-cov-base-vs-tests.txt`): all 86 added lines run, and four gains, schema.py:380 (now both branches) and :381 (the repeat-capacity sentence, run by forms-1's capacity test) and fill_resolver.py:544 (both branches) and :545 (forms-13's refusal of an unknown statement column).

**forms-1, test_checks.py** (four tests):

- `test_a_refused_schema_names_the_box_and_what_is_wrong_with_it[a changed template|a short name|a state the box lacks|an option the box lacks|a source still TBD|an unknown rule|an unknown predicate]`: each of seven breakages of a real schema gives exactly one error, its code and its whole message, which names the box or key to fix, because a failed release shows only that message. Mutations `A1-1` (the unknown-rule message names the field's source, not its rule) and `A1-2` to `A1-6` (each other message names another of the field's attributes); the changed-template case has none, since its message names no variable.
- `test_a_repeat_group_with_no_capacity_is_refused_for_each_of_its_slots`: two slots with no capacity give "has no repeat_capacity" twice, once a slot, naming the group. Mutation `A2-1`: the check deleted. Its line (schema.py:381) is the one line of `validate_schema` no test ran at 4be429e1 (the whole suite under branch coverage).
- `test_the_startup_check_lists_its_refusals_in_one_fixed_order`: one fault in each block of the check, on Schedule D with both Parts declared, gives eleven errors in one order: the template, the fields, a double writer, the slot groups, the pages, each declared group (d_part_1's fault from the last of its checks before d_part_2's from an earlier one, so the per-group checks run group by group), then the answer keys, petition., schedule_i., affairs. Mutations `A3-1` (E006 before the field loop), `A3-2` (the group loop split, every group's totals, sheet and number checks before any group's boxes), `A3-3` (affairs. before petition.) and `A3-4` (the slot-group loop split, every group's capacity before any group's other checks).
  - Not pinned: the order of the page-number boxes' E003s against the attached-pages E003, and the order inside the template block (E002, a name with "@", a template that no longer matches its index). Table C keeps both, which the reviewers check by reading and `py-string-literals` (Rulings: The proof's shape) leaves untouched.
- `test_a_sheet_with_no_columns_is_reported_once_not_once_per_slot`: a sheet with no columns and a derived slot gives only "its sheet has no columns for its rows". Mutations `A4-1` (the `if columns else ()` guard dropped) and `A4-2` (the `if columns else set()` guard dropped).

**forms-3, test_form_107_prints.py:**

- `test_line_12s_statement_sheet_follows_every_lines_own_sheet`: Form 107 with line 13's rows past its boxes and a line 12 statement attaches line 13's sheet, then line 12's statement. It carries the comment naming DIG-681 (D2). Mutation `B1-1`: the statement loop moved above the slot-group loop.

**forms-12, test_check.py** (two tests):

- `test_a_key_no_box_has_is_reported_before_a_box_state_the_template_lacks`: a key that names no box and a box state the template lacks, the bad state first in the values, give `UnknownField` naming the key. Mutation `B2-1`: each key's state checked inside the loop that resolves keys.
- `test_a_box_state_the_template_lacks_is_reported_before_a_text_too_long`: a too-long first name and a bad box state give `InvalidFieldValue` naming the box; each alone gives its own refusal first, so the pair can't pass by accident. Mutations `B2-2` (each text planned in the loop that checks states) and `B2-3` (the state check moved into the planning loop, which runs in page and tag order).

**forms-13, test_fill_resolver.py:**

- `test_a_statement_column_the_statement_lacks_is_refused_never_printed_blank`: `income.statement[].name` raises "unrecognized binding". Mutation `B3-1`: the branch returns `""` for an unknown attribute.

**forms-15, test_claims_bindings.py:**

- `test_a_form_108_box_sends_the_filer_to_the_step_that_asks_it[...]`, eight cases: a secured debt's `intention`, `explain`, `explain_1` and `explain_2` link to `plans`, its `exempt` to `exemptions`, a lease's `assumed` to `plans` and its `name` and `purpose` to `contracts`. Mutations `B4-1` (the leases line dropped, so a lease falls to `debts`) and `B4-2` (`exempt` added to the plans cells).
  - Not pinned: `_CLAIM_BINDING.match` against `fullmatch`. Mutation `B4-3` passes, since no binding in the 26 schema files has text after its attribute; Table C keeps `match`, which the reviewers check by reading.

**forms-17, test_time_packet.py** (two tests, slow-marked like the file's other full runs):

- `test_timing_report_reads_in_filing_order_and_names_each_missed_budget_in_turn`: with both budgets 0, the table lists the packet's forms in filing order (the test first asserts that order isn't sorted, so a sorted table can't pass), then the two totals, and the refusal names Generate All, then each download in packet order. Mutations `C1-1` (the rows sorted) and `C1-2` (the download sentences before Generate All's).
- `test_timing_run_judges_generate_all_and_downloads_each_against_its_own_budget[generate_all|download]`: one budget 0 and the other 600 s; only that budget is named missed, and each total line prints its own budget. Mutations `C2-1` (Generate All judged against the download budget), `C2-2` (the downloads against Generate All's) and `C2-3` (the two printed budgets swapped), each failing both cases. This is what DIG-412 asks for.

## Table C: the code PR's changes

Eleven files: backend/apps/forms/schema.py; services/fill_resolver.py, pdf_filler.py, petition_fit.py, intention_fit.py and affairs_fit.py; services/text_fit.py, exemption_items.py, answer_records.py and derivations.py; and management/commands/time_packet.py. The code trial's three diffs (`$P2B/dry-code-a.diff`, `dry-code-b.diff`, `dry-code-c.diff`, one a file group) make every change below, and the coordinator read all three: each helper's body is the original code moved, with only the rewrites named here.

The trial's gates, each group alone at 4be429e1 with PR A's tests applied: group A, test_checks.py 214 passed and the forms tests without the slow ones 6048 passed, 1 skipped; groups B and C, apps/forms, apps/intake and apps/eligibility, slow tests included, 14953 passed and 85 skipped each. Then the three together, in one worktree: `ruff check` clean; black 24.10.0 (the pre-commit hook's, line length 100) leaves the eleven files unchanged; `manage.py check` clean; both dumps byte for byte the same as before (Rulings: The dumps); and the whole suite under branch coverage, run on PR A's tests alone (worktree b, `tests-*.xml`) and on the three groups with them (worktree a, `all-*.xml`), 15510 passed and 90 skipped each. The code PR's own proof, tests alone to the three groups: `junit-compare` exits 0 with every test the same (`$P2B/compare-tests-vs-all.txt`), and `coverage-diff-check` without `--allow-gain`, over the three code diffs alone, exits 0 (`$P2B/compare-cov-tests-vs-all.txt`): every unchanged line and branch the same, every added line run, and two added lines partly covered, each a moved line that was partly covered at 4be429e1 on the same branch: schema.py's `if statement or capacity:` (at 4be429e1 line 717, 1 of 2 branches, the false one never taken) and `_claim_fix`'s `if match:` (fill_resolver.py, at 4be429e1 line 655, 1 of 2, no binding ever fails to match).

C901 (ruff 0.8.5) over the forms app's source, tests left out: nine functions over 10 at 4be429e1 (worst 124), none after. The eleven files grow from 6932 to 7286 lines (5924 to 6204 not blank): the change adds 56 helpers (30 in schema.py), each at C901 8 or below, deletes 18 functions (16 in derivations.py, two `_refused` copies) and changes 14. Every figure below is from `$P2B/c901-base.txt`, `c901-all.txt`, `spans-base.txt` and `spans-all.txt` (`$P2B/table-c-raw.txt` joins them).

**Group A, schema.py:**

- **forms-1 and forms-2** `validate_schema` (:288), C901 124 → 8, 517 lines → 40.
  - Change: each block of checks becomes a module helper, called in the old order: `_widget_map`, `_field_errors` (with `_placement_errors`, `_type_errors`, `_choice_errors`, `_source_errors`), `_writers` (with `_add_group_writers`) and `_writer_errors`, `_slots` and `_slot_group_errors` (with `_capacity_errors`, `_twinned_errors`, `_row_page_errors`, `_declaration_errors`, `_sheet_slot_errors`, `_covering_column_errors`, `_bound_column_errors`), `_continuation_errors`, `_page_box_errors` (with `_page_number_errors`), `_group_errors` (with `_covers_errors`, `_statement_errors`, `_number_errors`, `_line_column_errors`, `_group_box_errors`, `_twinned_box_errors`, `_text_box_errors`), and `_record_binding_errors`, whose one loop over (prefix, checker) pairs, petition., schedule_i., affairs., each sorted, replaces the three prefix loops (forms-2; the local `petition_bindings` becomes `bindings`). Two rewrites: `_number_errors` and `_line_column_errors` return early where the old `elif`/`else` chain and its `break` ran, each giving at most the one error the old branch gave. The lazy `fill_resolver` import, which ran once a call, moves into the four helpers that need it, each with its comment. The trial's agent left one message, the one that says a number "prints the same for every row", as two adjacent literals on one line (at 4be429e1 they sit on two lines, deeper in `validate_schema`); the coordinator joined them into one f-string in the trial worktree, with no line moving, and saved `dry-code-a.diff` again, after which test_checks.py passed (214), the schema-error dump matched, black left the file unchanged and `py-string-literals` gave the same result.
  - Keeps: every error, its code and its message (`py-string-literals` over schema.py finds, docstrings aside, only the two copies forms-2 folds, `'E007'` and `f"{binding!r}: {problem}"`, two of each; Task 5 Step 4); the block order; the per-group checks interleaved group by group in one loop over `schema.groups`; the sheet-column checks nested in their loops; both `if columns else` guards; every check skipped while the widget map is missing. `validate_schema`, `load_schema` and `_affairs_binding_error` keep their names and signatures.
  - Pinned by: Table T's forms-1 tests, test_checks.py's 214 tests (after PR A every line of `validate_schema` runs in one of them), `manage.py check`, and the schema-error dump.

**Group B, the engine:**

- **forms-5** one sheet-part builder, `fill_resolver._sheet_part(group, name, rows)` (C901 1, 11 lines), beside `_line_width`, replacing five copies: `_sheet` (:949), `_resolve_parts`' statement sheets (:1148), `petition_fit._sheet_refusals` (:78), `intention_fit._sheet_refusals` (:143) and `affairs_fit._sheet_refused` (:105). `_sheet` 6 → 6 (54 → 45 lines), the two `_sheet_refusals` 7 → 7 and 8 → 8 (39 → 35, 40 → 34), `_sheet_refused` 4 → 4 (30 → 22).
  - Keeps: the key order (kind, group, title, columns, name, rows, then `line_width`); the name each copy gave (the filer's, or the fit modules' `_SHEET_NAME`); the resolver's two sheets byte for byte. The one difference merged: the fit modules wrote `line_width` always, the resolver only when it isn't 36. Their parts go only to `check()` and `plan_sheet`, and the one reader of the key is `sheet_spec` (sheets.py:183, `part.get("line_width", LINE_WIDTH)`, 36), so no reader sees it.
  - Pinned by: the parts dump for the resolver's two builders (the personas' statement sheet, and the synthetic Form 107's overflow and statement sheets, which carry `line_width` 42: byte-identical on the combined tree); for the fit modules, their too-long tests (apps/forms/tests/test_petition_fit.py, and apps/intake/tests/test_intention_gaps.py, test_affairs_gaps.py, test_affairs_part_2_gaps.py and test_petition_gaps.py, which call them), which measure through `sheet_spec`.
- **forms-6** one `pdf_filler._refused(form_type, values)` (C901 4, 12 lines), beside `check`, replacing `petition_fit._refused` (:54) and `intention_fit._refused` (:66); each now imports it by name. `affairs_fit._refused(values)` (:58) stays, one line calling `pdf_filler._refused(FORM_TYPE, values)` through the module, because apps/intake/tests/test_affairs_gaps.py:425–426 calls it with one argument (C901 3 → 1, 10 → 3 lines).
  - Keeps: the same True and False for every input. The copies differed in one way: intention_fit's returned False at once for `{}`, which `check({})` gives anyway, since it plans no widget. petition_fit keeps its own `PDFFormFiller` import for `_sheet_refusals`, which test_petition_fit.py:369 replaces with a stand-in that refuses only sheet parts, so the slot measures moving to the real filler change nothing it asserts.
  - Pinned by: test_petition_fit.py and the same intake gap tests.
- **forms-3** `fill_resolver._resolve_parts` (:1034), 30 → 5, 143 → 29.
  - Change: its blocks become `_scalar_fields`, `_grouped_fields`, `_fill_groups` (with `_fill_slots`), `_group_copies`, `_group_totals` and `_statement_sheets`, called in the old order, each writing into the one `out` dictionary; the local `_ingested_cache` becomes `ingested_cache`.
  - Keeps: the ingested aggregates read first, once; the scalars; the groups' slots and their sheets; the copies, sorted by page; the page numbers; the totals; the statement sheets; then `attached_pages`; so every key's place in `out` and every part's place in the document. `_resolve_parts(schema, session)` keeps its name (test_claims_bindings.py patches it).
  - Pinned by: Table T's forms-3 test and the parts dump (every persona's packet, with each call's query count).
- **forms-12** `PDFFormFiller._plan` (:464), 18 → 7, 73 → 38.
  - Change: the key resolution and box-state checks become `_reached(form_type, values, by_name)` (7), and one text or combo widget's plan `_planned_text(...)` (6).
  - Keeps: every unknown key, then every box state, judged before any text is planned; every refusal's class and arguments; `total_box_keys` tested in the text path and again in `_group_box`.
  - Pinned by: Table T's forms-12 tests and test_check.py, test_pdf_filler.py and the oracle tiers.
- **forms-13** `fill_resolver.resolve_binding` (:504), 16 → 8, 88 → 51.
  - Change: the household, statement, assets, claims and exemptions branches become `_household_values`, `_statement_values`, `_asset_values`, `_claim_values` and `_exemption_values`, each called from its old place in the `if` chain.
  - Keeps: the branch order, every `ValueError` message, the lazy `exemption_items` import inside its function, and the refusal of an unknown statement column.
  - Pinned by: Table T's forms-13 test, test_fill_resolver.py and the parts dump.
- **forms-15** `fill_resolver.binding_fix` (:640), 15 → 9, 44 → 30.
  - Change: the claims block becomes `_claim_fix(binding)` (7).
  - Keeps: `_CLAIM_BINDING.match`, not `fullmatch`; every dictionary literal, which test_rule_fixes.py still finds in the module; every return value.
  - Pinned by: Table T's forms-15 cases, test_claims_bindings.py and test_rule_fixes.py.

**Group C, the other services and the command:**

- **forms-14** `text_fit.fit` (:114), 15 → 10, 73 → 56.
  - Change: `_candidate_sizes(...)` (4, the sizes to try, largest first, with owner R3's own-size rule) and `_wrapped_at(...)` (3, a multi-line box's lines at a size, or None when a word is too wide). One rewrite: the old `if None in wrapped: continue` becomes the height test's `lines is not None and …`, which falls through to the next size as `continue` did, since nothing follows that test in the loop.
  - Keeps: the size order, the comb check, the number-box branch; `fit`, `font_for`, `printable`, `MIN_SIZE`, `_width`, `_leading` and `reverse_cmap_for` keep their names and signatures (the generator tools import the last five).
  - Pinned by: test_pdf_filler.py, test_check.py, test_number_boxes.py, test_attached_sheets.py, test_printed_page.py, the oracle tiers and the parts dump.
- **forms-16** `exemption_items._groups` (:60), 14 → 8, 36 → 26.
  - Change: `_labels_by_widget(index)` (3) and `_slot_labels(slots, lines)` (5); `FieldSpec` joins the existing schema import for the annotation.
  - Keeps: `@cache`, both `ValueError`s and their messages in `_groups`, and the labels' order (`setdefault` in slot order).
  - Pinned by: test_exemption_items.py (which imports `_groups`) and Schedule C's tests.
- **forms-17** `time_packet` `Command.handle` (:48), 13 → 7, 85 → 42.
  - Change: the download loop becomes `_time_downloads(session, form_types, filed)` (4) and the summary `_report(form_types, checks, downloads, generate_all, options)` (4).
  - Keeps: the downloads timed inside `transaction.atomic()`, before `set_rollback(True)`; every `raise CommandError(...) from None`, its f-string and the comment above the first; the last `CommandError` with no `from None`; `options` passed whole, so both budgets' f-strings are unchanged.
  - Pinned by: Table T's forms-17 tests and test_time_packet.py.
- **forms-18** `answer_records.record_value` (:834), 12 → 8, 53 → 40.
  - Change: the tail (:873–886) becomes `_stored_value(answers, namespace, key, is_list, attr)` (5), verbatim.
  - Keeps: the branch that names `AFFAIRS_CELLS` in `record_value`, so test_answer_records.py's reader test still finds it only there and in `affairs_fit._printed`.
  - Pinned by: test_answer_records.py and the parts dump.
- **cloud-11** derivations.py's seven Form 122A-1 Column A rules, under its "Form 122A-1 means test derivations" heading (`_line1_wages` … `_line7_interest_and_dividends`, :490–515, 2 lines each) become `_filer_rule(*fields)` (1, 3 lines), the twin of `_spouse_rule` (:200), used in their `DERIVATIONS` entries.
  - Keeps: all seven keys, in the same order, with the same source fields. No module, test or tool names a wrapper (only old plans under docs/ do, as history), and nothing reads a rule's `__name__` or `__doc__` (only exception classes' `__name__` is read in apps/forms).
  - Pinned by: test_derivations.py's `test_each_switched_income_rule_returns_its_own_sources_figure` and `test_an_asked_line_left_blank_prints_0_00_on_schedule_i_and_122a1`, parametrized over these keys. The coordinator swapped two entries' fields on the trial (line 3's and line 5a's, `$P2B/mutations/cloud11-swap.diff`): those two tests failed for both keys (4 cases), while the parts dump did not change, since no persona has alimony or pension income. The registry check (Task 5 Step 4) sees only the keys and their order.
- **cloud-12** derivations.py's nine A/B totals (`_total_real_property` … `_total_farm_property`, :216–299) become module-level assignments over `_parts_rule(first, last)` (1, 3 lines), the shape answer_records.py already uses (`_name_and_address = _party(...)` at :688, `_paid_for` and `_kinds` at :731–732). The five line-number docstrings become comments.
  - Keeps: the nine module names (other rules call them by name at call time, and test_petition_derivations.py patches `_total_assets`, which still reaches its callers) and their part ranges.
  - Pinned by: test_petition_derivations.py, test_derivations.py, the oracle tiers and the parts dump. The four registries (`DERIVATIONS`, `PREDICATES`, `RULE_FIXES`, `ANSWER_BOX_RULES`) list the same keys in the same order before and after (`$P2B/registry-keys-before.txt` and `registry-keys-all.txt`, equal under `cmp`; Task 5 Step 4).

## Template 1: a fix round's brief

The code PR's three commits are the trial's diffs, which the coordinator applies (Rulings). Any later change to it, a review's finding or a ruled `/simplify` hunk, goes to one sonnet agent with this brief, written to `$P2B/code/brief-code-fix<n>.md`. The trial's own briefs are in `$P2B/dryrun-code-workflow.js`.

```text
# Fix brief <n>: plan 2b's code PR (DIG-<code PR>)

You make one round of fixes to a step 5 refactor pass 2 code PR for the forms app (design: docs/superpowers/specs/2026-12-22-step5-refactor-design.md, sections 5 and 8.2). Behavior must not change at all: the same tests, the same outcomes, the same parts documents byte for byte, the same startup-check errors in the same order, the same refusals, the same sentences, the same queries.

## Where you work

- Worktree: <CUNIT>, on branch refactor/pass2-forms-code, at <CHEAD>.
- Start EVERY command with `cd <CUNIT> && ` (or `cd <CUNIT>/backend && `), and give every file tool an absolute path under <CUNIT>. Never read or write another worktree or checkout.
- Git: /opt/local/bin/git only, one git command per call, after the `cd`.
- `sed` is GNU sed. Write no helper scripts; a one-line shell command is fine.

## The fixes

<each finding: file and line, what is wrong, the change to make, and what it must keep>

## Gates

Give each gate's shell call a 600000 ms timeout. Each test gate writes its output to a file and prints only the exit status and the summary line. A gate marked "in the background" runs with the Bash tool's run_in_background set and appends an `exit=` line to its log; check it with `sleep 240; tail -c 300 <its log>` until that line appears. Read the load first (`sysctl -n vm.loadavg`); above 10, use -n 2. Never print the env file.

1. In the background: `cd <CUNIT>/backend && . <PROOF>/env.sh && nice -n 10 <PY> -m pytest apps/forms/tests -n 4 -q -p no:cacheprovider > <P2B>/code/fix<n>-gate1.log 2>&1; echo "exit=$?" >> <P2B>/code/fix<n>-gate1.log`: exit=0 and <the passed and skipped counts at CHEAD>.
2. In the background: the same command on `apps/intake/tests apps/eligibility/tests`, log <P2B>/code/fix<n>-gate2.log: exit=0 and <the counts at CHEAD>.
3. The dumps: copy <P2B>/parts-dump-test.py and <P2B>/schema-error-dump-test.py into <CUNIT>/backend/apps/forms/tests/ as test_zz_parts_dump.py and test_zz_schema_error_dump.py, run each with DUMP_OUT set to <P2B>/code/fix<n>-parts.txt and fix<n>-schema-errors.txt, delete both copies, and `/usr/bin/cmp` each with <P2B>/parts-before.txt and <P2B>/schema-errors-before.txt: no output.
4. `cd <CUNIT>/backend && . <PROOF>/env.sh && <PY> manage.py check --settings=config.settings.test`: System check identified no issues (0 silenced).
5. `cd <CUNIT> && uvx ruff@0.8.5 check backend/`: All checks passed! (No `ruff format`: the project formats with black, in gate 7.)
6. `cd <CUNIT> && uvx ruff@0.8.5 check --no-cache --select C901 --config 'lint.mccabe.max-complexity=0' --output-format concise <Table C's eleven files>`: no function you touch above 10, unless Table C says so.
7. `cd <CUNIT> && PRE_COMMIT_HOME=<PROOF>/pre-commit uvx pre-commit run --files <each changed file>`: every hook Passed or Skipped and no file changed.
8. No message changes: `<LITS> --compare --no-docstrings --before <P2B>/code/base2/<each of Table C's eleven files> --after <CUNIT>/<the same files, in the same order> > <P2B>/code/fix<n>-literals.txt`, then `/usr/bin/cmp <P2B>/code/fix<n>-literals.txt <P2B>/literals-expected.txt`: no output.
9. No registry key moves: `cd <CUNIT>/backend && . <PROOF>/env.sh && <PY> manage.py shell -c "<the one-liner of Task 5 Step 4>" > <P2B>/code/fix<n>-registry-keys.txt`, then `/usr/bin/cmp` it with <P2B>/registry-keys-before.txt: no output.

## Commit and push

1. `cd <CUNIT> && /opt/local/bin/git add <each changed file, written out>`, then `git status --porcelain`: only the PR's Table C files, each M.
2. `cd <CUNIT> && /opt/local/bin/git commit --no-verify -F <P2B>/code/commit-msg-code-fix<n>.txt`, with no trailer; check `git log -1 --format=%B`.
3. `cd <CUNIT> && /opt/local/bin/git diff <CHEAD> HEAD | /usr/bin/grep -c -i -F -f <PROOF>/leak-patterns.txt` prints 0. It prints a count only: never print the patterns file or the lines it matches. If not 0, don't push: report it.
4. `cd <CUNIT> && /opt/local/bin/git push`.

## Never

- Reorder a list, a part, an error or a dictionary's keys; change a sentence, a constant, a refusal, a step or page literal or a returned value; add or drop a query; change a name another module or a test imports, or a registry key.
- Edit a test, CLAUDE.md, views.py, or any file Table C doesn't list.
- Call Serena, run docker compose or any E2E journey, or install anything.
- Use git stash or git -C, amend a commit, force-push, push to develop, main or prod, switch branches, add worktrees, mark the PR ready or merge.

## Report

Status, the commit SHA, each gate's summary line, the C901 score after of each function you touched, and anything refused or unexpected.
```

## Template 2: the PR body

```markdown
## What changed

<PR A: the tests it adds and what each pins; that it changes no code. The code PR: the functions it simplifies; that no parts document, startup-check error, refusal, sentence or query changes.>

## How it meets the rules

- R1: <tests only / code only>.
- <PR A> Each test passes on the unchanged code and failed under the wrong refactor it guards against: <the mutation runs, one line each>.
- <code PR> Each order a change touches, and the test that pins it: <Table C's "Keeps" and "Pinned by", per row>. The lines the source-reading tests read stay where they are: <from Global Constraints>.
- <PR A> Protected tests (8.3) in the files it touches, unchanged: <each, with path and line>.
- <code PR> C901 and line counts before and after, per function and new helper: <the table>. The dumps: <parts and schema errors, byte for byte, with line counts>. The string literals: <py-string-literals' result: the literals removed, by kind, and none added>. The registry keys: <equal, in order>.
- <code PR> `/simplify` (9.10 P3) on each file: <applied, left for a later plan, not taken: a count each, and the applied ones named>.

## Local gates

<each gate as it runs from the repository, with no cd, env file, interpreter or worktree path, and its summary line>

## CI proof

Baseline: develop's push run <id> on <sha>, the commit this PR's run <id> merged into.

- Tests: <PR A: junit-compare matches the baseline plus exactly the <n> added cases, and the Postgres job matches exactly. The code PR: junit-compare matches the baseline exactly, both jobs (<tests>, <skipped> skipped, 0 failures, from the junit files).>
- Coverage: <PR A: coverage-diff-check --allow-gain exits 0 on CI's line reports, with <k> gains, and on the local `--cov-branch` runs at the base and on this tree, lines and branches the same or higher (R4). The code PR: coverage-diff-check exits 0; added lines uncovered or partly covered: <none, or each with its base line>.>
- Frontend: <files> files, <tests> tests, all passed; E2E 9 passed.
- Wall time: <minutes>.

## Reviews

- Fresh Claude reviewer: <verdict; for the code PR, one verdict for each file group>.
- Cross-model review (agy, <model>): <verdict; for the code PR, one verdict for each file group>.
- The repo's Claude review: <verdict>.
- Findings refuted: <each, with the file and line that refute it; or none>.

## CLAUDE.md lines this makes stale

<each line, for the pass's docs PR; or "none", with the names grepped>

## Plane

<ticket ids; the tickets Rulings: Tickets names, each with what this PR does or leaves>

<the harness's attribution footer for pull requests; the commit message carries none>
```
