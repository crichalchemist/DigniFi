# Step 5 Refactor, Pass 2 (Simpler Code), Plan 2a: Intake's Gap and Rule Modules and the Seed — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Simplify seven of the nine functions over C901's 10 in intake's gap and rule modules and the seed command (Rulings: The rows), behind a test-only PR that first pins every order and choice the change could move. Two PRs, in this order: the tests, then the code.

**Architecture:**

- Pass 2's plan 2 runs as four plans, by area, each written when the one before it has merged (Rulings: Slicing). This is plan 2a: intake's gap and rule modules, and the seed command.
- PR A (tests only) adds the dry run's tests beside the code they pin. Each test was shown to pass on today's code and to fail under the wrong refactor it guards against. The coordinator applies the reviewed dry-run diff, checks it the same way again, and opens the PR.
- PR B (code only) is cut from develop after PR A merges. It applies the code trial's diff: one agent made Table C's changes from a brief in a throwaway worktree, with PR A's tests in place, and measured them (Rulings: PR B comes from the code trial). Its proof: the same tests with the same outcomes, coverage unchanged on every line the diff leaves alone, every added line covered or explained, the same query counts, and C901 scores before and after.
- Each PR gets three reviews, and the owner merges each.

**Tech Stack:**

- Claude Code workflows; git worktrees; Python 3.11 with the shared interpreter.
- pytest 8.3.3 with pytest-django 4.9.0, pytest-xdist 3.9.0 and pytest-cov 4.1.0.
- ruff 0.8.5 (C901 through `--select C901`, from the command line with no config change) and pre-commit through uvx.
- gh; agy.
- From the shared tools repo: `junit-compare` (with `--expect-added`) and `coverage-diff-check` (with `--allow-gain`, and `--expect-added-uncovered` for added lines no test covers), and `py-func-spans` for line counts.

**Spec:** `docs/superpowers/specs/2026-12-22-step5-refactor-design.md`: sections 5 (R1 to R8), 7.4, 8.2, 9 and 10 (S3). Plan 1 (`docs/superpowers/plans/2026-12-23-step5-refactor-pass2-intake-core.md`) set the rulings this plan carries; each is restated here where it applies.

## Global Constraints

**The area** (7.4). Intake's gap and rule modules are petition, claims, claim_rows, affairs, schedule_i, intentions, fee_gaps, means_gaps, review, exemptions, asset_lines, household, income, installments, business_days, filing_fee and filing_guide; the seed command is apps/intake/management/commands/seed_demo_data.py. The owner joined the two areas in this plan (Rulings: Slicing). Their tests are the tests of that code. Line numbers below are at 369e5fd1, and are the same at e945af6a, where the recon read them: no file of Tables T and C changed between the two.

- PR A, DIG-<new, Task 1>: branch `refactor/pass2-rules-tests`; it adds tests to seven files under backend/apps/intake/tests/ only (Table T).
- PR B, DIG-<new, Task 1>: branch `refactor/pass2-rules-code`; it changes the seven files Table C names, and no test.
- Neither edits CLAUDE.md, docs/, .github/, frontend/, a migration, a settings file, a generated file or another area's file (intake core's modules included).

**Function stays the same** (section 5, 8.2).

- R1: PR A changes tests only; PR B changes code only. No alias goes, so R2 has nothing to follow.
- PR A adds tests and removes none. Each added test passes on today's code.
- PR B leaves every test's ID, outcome and assertions as they are, PR A's included.
- No gap list loses, gains or reorders an entry; no sentence changes (R7); no query is added or dropped (Rulings: Query counts). No new library, and no pattern the codebase doesn't already use (8.2, project rule 12).
- No rename or move of a name another area or a test imports (8.2): `claims._letters` (intake core's polish_checks.py), `claims._community_gaps`, `affairs._read_affairs_limits` and `claim_rows._read` (tests) stay, as does every public name of the seven files.
- Three tests read these files' source, so what they read stays in place:
  - `test_fee_sentences.py`: every `WAIVER_GAP_` constant in `fee_gaps.py` stays a `NAME =` line directly under its own `# DRAFT: counsel C-38` line.
  - test_step_12_counsel_marks.py: in petition.py, the C-43 comment line directly above `("form_106dec",): "Form 106Dec",`; in the seed, the persona data lines it finds by pattern (`"funds_available": "no",` six times under C-45, and the Review answers under C-40 and C-43).
  - test_exemption_items.py: the seed's three `short="..."` strings.
- test_petition_frontend_copy.py, test_schedule_i_frontend_copy.py and test_intention_frontend_copy.py import these modules' sentence constants, so every constant keeps its name and its words.
- No persona data changes: only `Command._create_persona`'s body moves.
- No file is added (Rulings: A new file).

**Placeholders.** The repository is public, so this plan, commits, PR bodies and comments name no drive, local path, machine or person. The coordinator fills these in at run time, as absolute paths, outside the repository:

- `$COORD`: the coordinator's worktree, .claude/worktrees/step5-pass2, on feat/step5-pass2.
- `$EXT`: the folder that holds agent worktrees on the external drive the owner chose (9.2). Never the owner's other external drive.
- `$TUNIT`: `$EXT/pass2-rules-tests`. `$CUNIT`: `$EXT/pass2-rules-code`. `$SIMP`: `$EXT/pass2-rules-simplify`, a throwaway worktree for `/simplify`. `$DEPS`: `$EXT/.deps`. `$PY`: `$DEPS/backend-venv/bin/python`.
- `$PROOF`: `$HOME/.cache/dignifi-step5-pass2-proof`. `$PROOF/env.sh` sets the test settings and the synthetic Fernet key; never print it. `$P2`: `$PROOF/2a`, which holds this plan's evidence, so plan 1's files keep their names.
- The dry run's files in `$P2`, all made at 369e5fd1: `dry-rules.diff` and `dry-seed.diff` (PR A's tests); `mutations/` (one diff per mutation, named as Table T names them), `mutation-pairs.txt` (each mutation, its worktree and its tests) and `mutation-runs.txt`; `dry-code.diff` (PR B's trial), `c901-before.txt`, `c901-after.txt`, `spans-before.txt`, `spans-after.txt`, `query-count-test.py` (the trial's throwaway query-count test) and `query-count-seed-test.py` (the coordinator's, each persona's seed statements), both kept here and never committed, `queries-before.txt`, `queries-after.txt`, `seed-queries-before.txt`, `seed-queries-after.txt`, `seed-sequence.txt` and `mutations-r4e-check.diff`; `dryrun-workflow.js`, whose `CODE_PROMPT` is the trial's brief.
- `$JC`, `$CDC` and `$SPANS`: the paths to `junit-compare`, `coverage-diff-check` and `py-func-spans`.
- `$BASE`: the commit PR A's branch is cut from (Task 1; 369e5fd1 when this plan was written). `$BASE2`: the develop commit PR B's branch is cut from, after PR A merges.
- `$TPR`, `$CPR`, `$THEAD` and `$CHEAD`: the PR numbers and head commits. `DIG-<PR A>` and `DIG-<PR B>`: the two tickets Task 1 opens.

**The leak check.** Run it on everything before it is published: a commit message, a PR title or body, the diff a push publishes, a squash message. `/usr/bin/grep -n -i -F -f "$PROOF/leak-patterns.txt" <files>` must print nothing. The patterns file is outside the repository, and this plan never holds its values. The seed's persona data is synthetic and already public; if a pattern matches a line PR B only moves, the line is read and recorded, not changed.

**Local runs.** Native only: never compose and never a local E2E. SQLite only: nothing in this plan's area calls `lock_session`, so no test of it runs on Postgres and the throwaway cluster stays stopped (Rulings: No lock tests). Read the 1-minute load first (`sysctl -n vm.loadavg`). Above 10, use `-n 2`. Run tests under `nice -n 10`. A shell call ends at 10 minutes; anything longer runs in the background, writing to a log that ends with an `exit=` line.

**Git and pre-commit.**

- Git goes through `/opt/local/bin/git`, one git command per call, each prefixed by `cd <worktree> &&`. Never `git -C` on the shared checkout.
- Stage files by name.
- Before each commit: `PRE_COMMIT_HOME="$PROOF/pre-commit" uvx pre-commit run --files <each changed file>`, then `git commit --no-verify`.
- No agent attribution trailer or footer in a commit message, a squash commit's included (9.6).
- Never force-push or amend a pushed commit. Never push to develop, main or prod. Merge only on the owner's explicit word for that PR (9.7).
- Compare files with `/usr/bin/diff` or `/usr/bin/cmp` (9.10, P5).

**The PRs and Plane.**

- Each PR opens as a draft against develop, so the paid review workflow skips it until it is marked ready, once, after its last push.
- In Plane, plan 2a is two new children of DIG-655 (Task 1). Comments are fine; a state change waits for the owner's word.

**What the owner approves with this plan.**

- The coordinator creates the two unit worktrees and branches on the external drive, the throwaway `/simplify` worktree, and the two Plane tickets, and removes the worktrees when done.
- The coordinator applies PR A's reviewed dry-run diff and PR B's reviewed trial diff itself (Rulings), and fix rounds go to one-agent workflows.
- The owner's decisions D1 to D5 under Rulings, as written.
- The coordinator marks each PR ready once and runs the reviews. A second ready, after a fix round, needs the owner's yes.

Not approved here, so the coordinator stops and asks first: a force-push; each merge; a second ready; a Plane state change; any change outside Tables T and C.

**Precondition.**

- The owner approved this plan, and it is committed and pushed on feat/step5-pass2.
- Develop's latest push run is green (R8): run 51624319292 on 369e5fd1 was, with all 8 jobs.

## Rulings

- **Slicing** (the owner's answer, 2026-12-24). Plan 1 left the rest of the backend, with the generator tools, to one plan 2. It holds about three times plan 1's worthwhile rows, so the owner split it by area, each plan written, approved and merged before the next is written:

  - 2a (this plan): intake's gap and rule modules, and the seed command;
  - 2b: the forms app (engine, services and views);
  - 2c: eligibility and districts, and documents, audit, users, content and config;
  - 2d: the generator tools.

  Plans 3 (the frontend) and 4 (the cross-area PR, then the docs PR) are unchanged. Spec 7.4 lets a plan merge or split areas, so 2a's two areas share one test PR and one code PR (D1).

- **The recon and its verification**, filed for every area in `$PROOF/recon/` and `$PROOF/verify/` at e945af6a, are not run again (plan 1, Rulings: Slicing). This plan re-checked its rows at 369e5fd1: none of its files changed between the two commits, and ruff 0.8.5 lists the same nine functions over 10, each at the recon's score.
- **What "worthwhile" means here** (plan 1's ruling, carried). A row stays when it brings a function under C901's 10, or removes about 15 net lines or more of duplication, and the tests it needs first are few. Every weak row was given a test in PR A or dropped.
- **The rows.**
  - In (Table C): rules-1 `waiver_gaps`, rules-2 `schedule_i_step_gaps`, rules-3 `linked_payments` (narrowed), rules-5 `asset_step_gaps`, rules-6 `_debtor_info_details`, rules-7 `claim_text_gaps` and seed-1 `Command._create_persona`.
  - Narrowed:
    - rules-3 extracts only the Schedule J 17a–17d allocation. The recon's optional second helper, one bucketing of debts and leases, would merge two rules that differ on purpose: a line 1 row not lived in sends a debt to J 20a and a lease to 17c or 17d. Only linkedPaymentCases.json pins that difference, and its test skips where the frontend's files are absent.
    - rules-7's helper returns a list, not a generator: no module in apps/intake has a plain generator function, so a generator would be a new pattern there.
  - Out:
    - rules-4, the vehicle-lease predicate spelled three times in claims.py: it removes about one net line and lowers no score, so it misses the test. Its fourth copy is eligibility's means_inputs.py:143, and one helper for all four is a cross-area change, so it goes to plan 4's list.
    - rules-8, `means_test_step_gaps` reading the tables and inputs `means_route` already read (DIG-648's item): MeansRoute would have to carry them, a change in eligibility's means_route.py. Plan 4's list.
    - rules-9 `review_answer_gaps` and rules-10 `_line_details`, each at 11: one point over, and each is a short list of ordered checks that a split would scatter.
    - rules-11 to rules-14 and seed-2: duplication that differs on purpose, or too small to be worth a change (the recon's reasons, which the verification kept).
- **No lock tests.** No module in this plan's area calls `lock_session`, so no change here can move a read across a lock (8.2), and PR A adds no Postgres test. CI's Postgres job runs as always; junit-compare shows it unchanged.
- **A new file only where the folder already has that kind of module** (plan 1's ruling, carried). Plan 2a adds none: every helper sits in its caller's module, and the seed's helpers sit in the seed's module, which already holds module-level helpers (`asset_at`, `claim_links`, `debts_by_name`).
- **PR A's tests come from the dry run.** Two sonnet agents, in two throwaway worktrees at 369e5fd1, wrote Table T's tests and ran each against the wrong refactors it guards against. The seed agent's four mutation diffs applied as written; the rules agent's did not (hunk headers that counted lines they didn't hold, as in plan 1's dry run), so the coordinator rebuilt the sixteen Table T keeps as real diffs at 369e5fd1 (eight by `git apply --recount` and a fresh diff, eight by hand) and dropped two that repeated others. The coordinator read every test, and ran all twenty mutations against their tests (each failed on the test's own assertion) and the seven files on unchanged code (222 and 129 passed, after the duplicate sixth asset case was taken out). PR A applies `$P2/dry-rules.diff` and `$P2/dry-seed.diff`, and Task 2 runs every mutation again on PR A's tree.
- **PR B comes from the code trial.** A third sonnet agent, in a throwaway worktree at 369e5fd1 with PR A's tests applied, made Table C's changes from a brief: the same rows, the same never-list, the same gates as Template 1. Its gates passed, and it measured C901, line counts and query counts before and after (Table C). The coordinator read the whole diff. PR B applies `$P2/dry-code.diff` at `$BASE2`, runs Template 1's gates again, and goes through the same reviews and `/simplify` as plan 1's PR B. Why: the trial is an agent's work from a brief, as plan 1's PR B was, and it is already measured; writing it a second time would give a second diff to compare and nothing more. Cost if wrong: a finding a fresh writer might have avoided reaches the reviewers instead.
- **Query counts.** Neither coverage nor junit-compare sees an added query, and four rows restructure loops over a session's relations. The code trial counted the queries of each changed function and of `completion_gaps` for each of the six seeded personas, before and after its change, and every count and every result matched (`$P2/query-count-test.py`). The coordinator then listed each persona's seed statements in order, by verb and table and without values, so a moved write shows, before and after the trial's diff: all 1224 matched (`$P2/query-count-seed-test.py`; Table C). Both tests are throwaway files, kept in `$P2` and never committed. Task 5 runs them again, copied into the tree and deleted after, only if a fix round changes PR B's code or the trial runs again.
- **The proof's shape** (plan 1's, without Postgres).
  - **PR A** adds tests, so its run differs from develop's by exactly the added cases: `junit-compare --expect-added "$P2/expected-added.txt"` exits 0 on the main job, and plain `junit-compare` on the Postgres job. Coverage (R4): `coverage-diff-check --allow-gain`, the same or higher on every line and branch. CI's reports carry lines only, so the branch half is the local `--cov-branch` runs at `$BASE` and on PR A's tree (Task 2 Step 2).
  - **PR B** changes no test, so `junit-compare` exits 0 on both jobs against develop's run on the commit PR B's run merged into, and `coverage-diff-check` exits 0, every unchanged line keeping its status, with `--expect-added-uncovered` holding only lines already uncovered at the base that moved into a helper, each named by its base line.
  - **The local runs' scope.** The seed's tests and most of the gap modules' tests are in apps/intake/tests, but forms tests read these modules too, and 13 of the 21 forms files that do hold slow-marked tests (the printed-page and oracle reads among them), so every local coverage run is the whole suite, slow included, at the base and on each PR's tree, in the background. A fast-suite run would report lines that only those tests cover as uncovered, and its branch half would be blind on the tests Review Focus 4 relies on.
  - **Complexity and size** (8.2's evidence): `uvx ruff@0.8.5 check --no-cache --select C901 --config 'lint.mccabe.max-complexity=0' --output-format concise <the seven files>` and `"$SPANS" <the seven files> --all`, at the base and at the head. Every function Table C names, the new helpers included, ends at or below 10, or the PR body says why not.
- **`/simplify`, as 9.10 P3 says, with plan 1's departure.** After PR B's commit, the coordinator runs `/simplify <file>` on each of PR B's seven files in `$SIMP`. Its edits there are findings, each ruled before it reaches PR B: applied by a fix round only when it is inside a function Table C names, keeps every order and sentence, changes no test, and moves no name another area imports; any other is listed in the ledger for a later plan, and one that needs another area's file goes to plan 4's cross-area PR.
- **Tickets** (9.9: the open cleanup tickets in the area).
  - DIG-647's server item (AG1: review.py lists the acknowledgment gate only while it is absent, the browser for any value but "yes") would change behavior for a value the API can't store; a refactor can't take it, and it stays on DIG-647.
  - DIG-648's two items here: means_gaps.py's second read of the tables goes to plan 4 (rules-8), and tests/builders.py's docstring that still says "the Form 122A-2 page" is a shared test helper's, for pass 3.
  - DIG-468's 3f-13 mixes a test file's long lines with the seed's repeated persona comments, outside Table C; DIG-471's 3c4-32 (claims.py reads each vehicle lease's asset by its own query) saves at most ten reads and misses the "worthwhile" test. Both rollups stay open.
  - DIG-543 (the seed's unread "business" classification) was done in 4j: intake 0057 dropped the column, and nothing outside the migrations names it. A comment there says so; the state waits for the owner.
  - Neither PR closes a ticket.
- **The owner's decisions with this plan.**
  - D1: one test PR and one code PR for both areas, not a separate pair for the seed. The seed's change is a pure move inside one method, and one pair keeps the proof to two CI runs and two merges. Cost if wrong: one larger review.
  - D2: rules-4 and rules-8 wait for plan 4 (above).
  - D3: PR B applies the code trial's diff (above).
  - D4: rules-5 keeps five test-first cases, more than any other row, because its function ties for the area's third-worst score and every case is one short list assertion.
  - D5: no Postgres runs in this plan, though the owner chose a throwaway Postgres cluster for pass 2's mutation runs on 2026-12-23: that choice served plan 1's lock tests, and nothing here calls `lock_session` (Rulings: No lock tests). CI's Postgres job still runs on both PRs. Cost if wrong: a Postgres-only difference shows first in CI rather than locally.

## Review Focus

1. **A gap list drops or reorders an entry.** A shared helper that stops after its first open group, or walks its rows in another order, still passes every test that reads only a list's first entry or compares sets.
   - Expected: Table T's rules-1 tests (Form 103B lines 18 and 19), rules-5 tests (the Assets step), rules-6 test (Form 101's pending cases) and rules-7 test (the too-long claims texts) pass unchanged on PR B's tree, each an exact list.
   - Checked by Task 6 Step 3.
2. **A detail names the wrong form.** A shared Schedule I gap builder that gives every detail under the fee waiver Form 103B, when only line 11's amount prints there, sends a filer's "Go to" link to the wrong card.
   - Expected: Table T's rules-2 test passes unchanged.
   - Checked by Task 6 Step 3.
3. **Schedule J line 17d prints the wrong words.** An allocation helper that writes "Other secured payments" whenever there are more than two entries, instead of only when the entries after the second add up to more than $0.
   - Expected: Table T's rules-3 test passes unchanged, and so do test_linked_payments.py's slot cases and its shared-case test (linkedPaymentCases.json), which also holds the debt-versus-lease difference rules-3 leaves alone.
   - Checked by Task 6 Step 3.
4. **A persona is half seeded.** A seed helper called outside the transaction, or one that drops an argument while moving, leaves a user without a session or a record without its date.
   - Expected: Table T's two seed-1 tests pass unchanged, and so do test_seed_demo_data.py's stored-answer tests and the forms tests that print the seeded personas.
   - Checked by Task 6 Step 3.
5. **A moved line breaks a test that reads the source.** A constant moved away from its counsel mark, or a persona line edited while the method around it moves.
   - Expected: test_fee_sentences.py, test_step_12_counsel_marks.py and test_exemption_items.py pass unchanged, and `git diff "$BASE2" HEAD` on the seed touches only `_create_persona` and the helpers above `class Command`.
   - Checked by Task 5 Step 4.

---

### Task 1: Re-check the base, open the tickets, make PR A's worktree

**Files:** Create `$TUNIT` on `refactor/pass2-rules-tests` and `$TUNIT/backend/logs/`.

**Interfaces:** Produces `$BASE`, the two ticket ids and `$TUNIT`.

- [ ] **Step 1: Find the base.** `cd "$COORD" && /opt/local/bin/git fetch origin`, then `cd "$COORD" && /opt/local/bin/git rev-parse origin/develop`, and record it in the ledger as `$BASE`.
  - Expected: `369e5fd1…`.
  - If it differs: write `cd "$COORD" && /opt/local/bin/git diff --stat 369e5fd1 "$BASE"` to the ledger. For every file of Tables T and C it names, apply the dry-run diffs at `$BASE` in a throwaway worktree and run Task 2's Steps 2 and 3 there; fix any test that no longer passes or no longer fails under its mutation, and record the change before going on. If a Table C file moved, the code trial runs again at `$BASE` (Task 5 Step 1).
- [ ] **Step 2: Check develop is green** (R8): `gh run list --workflow ci.yml --branch develop --event push --limit 1 --json headSha,conclusion`. Expected: `$BASE` and `success`.
- [ ] **Step 3: Open the two tickets** in Plane, children of DIG-655, low priority: "Step 5 pass 2, gap and rule modules and seed: tests first" (PR A) and "Step 5 pass 2, gap and rule modules and seed: simpler code" (PR B). Each description names this plan and its table. Record the ids.
- [ ] **Step 4: Make the worktree.** `cd "$COORD" && /opt/local/bin/git worktree add --no-track -b refactor/pass2-rules-tests "$TUNIT" "$BASE"`, then `mkdir -p "$TUNIT/backend/logs"`.
  - Expected: `cd "$TUNIT" && /opt/local/bin/git log -1 --format=%H` prints `$BASE`.
- [ ] **Step 5: The base run**, on `$TUNIT` before Task 2 applies anything, in the background: `cd "$TUNIT/backend" && . "$PROOF/env.sh" && nice -n 10 "$PY" -m pytest -n 4 --dist load -q -p no:cacheprovider --cov=apps --cov=config --cov-branch --cov-report=xml:"$P2/base-br-cov.xml" --junitxml="$P2/base-junit.xml" > "$P2/base.log" 2>&1; echo "exit=$?" >> "$P2/base.log"`. Expected: `exit=0`; its passed and skipped counts are recorded in the ledger.

### Task 2: PR A, the tests first

**Files:** Modify the seven test files Table T names, in `$TUNIT`. Create `$P2/expected-added.txt`, `$P2/mutation-runs.txt`, `$P2/protected-tests.txt`, `$P2/commit-msg-tests.txt` and `$P2/pr-body-tests.md`.

**Interfaces:** Consumes `$BASE` and Task 1's base run. Produces `$THEAD` and `$TPR`.

- [ ] **Step 1: Apply the dry run's diffs.** `cd "$TUNIT" && /opt/local/bin/git apply --check "$P2/dry-rules.diff"`, then without `--check`; the same for `dry-seed.diff`.
  - Expected: `cd "$TUNIT" && /opt/local/bin/git status --porcelain` lists exactly Table T's seven files, each `M`, all under backend/apps/intake/tests/.
- [ ] **Step 2: Run the new tests on unchanged code**, in the background: Task 1 Step 5's command, writing `tests-br-cov.xml`, `tests-junit.xml` and `tests.log`.
  - Expected: `exit=0`, and the base's passed count plus Table T's 20 cases, the skipped count the same.
  - `"$JC" --print-only-candidate "$P2/base-junit.xml" "$P2/tests-junit.xml" > "$P2/expected-added.txt"`: exactly Table T's cases, as junit-compare names them; `wc -l` prints 20. Then `"$JC" --expect-added "$P2/expected-added.txt" "$P2/base-junit.xml" "$P2/tests-junit.xml"` exits 0.
  - `cd "$TUNIT" && /opt/local/bin/git diff --no-color "$BASE" -- backend > "$P2/pr-a.diff"`, then `"$CDC" --root backend/apps/ --root backend/config/ --allow-gain --base-rev "$BASE" --repo "$TUNIT" "$P2/base-br-cov.xml" "$P2/tests-br-cov.xml" "$P2/pr-a.diff"` exits 0, lines and branches the same or higher; record its gains.
- [ ] **Step 3: Run each mutation again.** For each line of `$P2/mutation-pairs.txt` (a mutation, the dry-run worktree it ran in, its tests): `cd "$TUNIT" && /opt/local/bin/git apply "$P2/mutations/<name>.diff"`, run its tests, record the failure lines, then `cd "$TUNIT" && /opt/local/bin/git checkout -- <the source file the diff names>`. Run the loop under `bash -c`.
  - Expected: each paired test fails, as Table T says, and never with an import, fixture or collection error. After the last revert, `cd "$TUNIT" && /opt/local/bin/git status --porcelain` lists Table T's test files only.
  - Write each file's command and failure lines to `$P2/mutation-runs.txt`. A test that passes under its mutation stops the task: it pins nothing, so it is fixed or taken out (with the owner told) before going on.
- [ ] **Step 4: List the protected tests** (8.3) in each file Table T touches: every test that checks access control, encryption at rest, UPL wording or the advice bans, or that a reply, message or log leaks nothing it shouldn't. Write them to `$P2/protected-tests.txt` with path and line. Expected: `cd "$TUNIT" && /opt/local/bin/git diff --numstat "$BASE"` shows 0 removed lines in every file (the imports Table T names are added lines too), so none of the listed tests changed.
- [ ] **Step 5: Lint.** `cd "$TUNIT" && uvx ruff@0.8.5 check backend/`: "All checks passed!". Then the pre-commit run on Table T's files: every hook Passed or Skipped, and no file changed (if black rewraps a line, check the change is whitespace in an added line and run it again).
- [ ] **Step 6: Commit, push, open the draft PR.**
  - Commit message: subject "Step 5 refactor pass 2: pin the gap lists' order and the seed's persona records before simplifying them (DIG-<PR A>)"; the body lists the tests by file, says each passes on today's code and failed under the wrong refactor it names, and carries no trailer.
  - `cd "$TUNIT" && /opt/local/bin/git add <each Table T file>`, commit with `--no-verify -F "$P2/commit-msg-tests.txt"`, and check `git log -1 --format=%B` has no trailer.
  - The leak check on `cd "$TUNIT" && /opt/local/bin/git diff "$BASE" HEAD`, the message and the PR body: nothing.
  - `cd "$TUNIT" && /opt/local/bin/git push -u origin refactor/pass2-rules-tests`, then `cd "$TUNIT" && gh pr create --draft --base develop --head refactor/pass2-rules-tests --title "<the subject>" --body-file "$P2/pr-body-tests.md"` (Template 2, with its pending sections marked). Record the number as `$TPR`.
  - Expected: `gh pr view "$TPR" --json baseRefName,isDraft,commits --jq '"\(.baseRefName) \(.isDraft) \(.commits|length)"'` prints `develop true 1`.

### Task 3: PR A's CI proof

**Files:** Create `$P2/runs/<run id>/` with a fresh folder per artifact, and `$P2/compare-tests-main.txt`, `compare-tests-pg.txt` and `compare-tests-cov.txt`.

- [ ] **Step 1: Wait for the run** on `$THEAD`: `gh run list --workflow ci.yml --branch refactor/pass2-rules-tests --event pull_request --json databaseId,headSha,status,conclusion --limit 3`, then `gh run watch <id> --exit-status > "$P2/watch-<id>.out" 2>&1` in the background. Expected: success, all 8 jobs. On a red job, read its log first.
- [ ] **Step 2: Find the develop commit it merged into**: the Backend Tests job log's `HEAD is now at <merge> Merge <head> into <develop commit>` line, and develop's push run on that commit (success). Never pick the commit by time.
- [ ] **Step 3: Download both runs' backend artifacts**, `backend-results-<attempt>` and `backend-postgres-results-<attempt>`, each into a fresh folder.
- [ ] **Step 4: Compare** (Rulings: The proof's shape).
  - `"$JC" --expect-added "$P2/expected-added.txt" <develop's junit.xml> <PR A's junit.xml> > "$P2/compare-tests-main.txt"`: exit 0, every listed case seen and passed, and nothing else different.
  - `"$JC" <develop's junit-postgres.xml> <PR A's> > "$P2/compare-tests-pg.txt"`: exit 0 (PR A adds no Postgres test).
  - `cd "$TUNIT" && /opt/local/bin/git diff --no-color -M "$BASE" "$THEAD" -- backend > "$P2/pr-tests.diff"`, then `"$CDC" --root backend/apps/ --root backend/config/ --allow-gain --base-rev "$BASE" --repo "$TUNIT" --limit 30 --out "$P2/compare-tests-cov.full.txt" <develop's coverage.xml> <PR A's coverage.xml> "$P2/pr-tests.diff" > "$P2/compare-tests-cov.txt"`: exit 0. Record the gains.
  - A difference beyond these is a finding, read before anything else. A flaky test is the likeliest cause: rerun the failed job once (`gh run rerun <id> --failed`) and compare again.
- [ ] **Step 5: Frontend and E2E counts**: the run's Frontend Tests counts equal develop's run's, and E2E shows 9 passed.

### Task 4: PR A's reviews and merge

**Files:** Modify `$P2/pr-body-tests.md`. Create `$P2/review-claude-tests.md`, `$P2/agy-prompt-tests.txt`, `$P2/review-agy-tests.md` and `$P2/squash-msg-tests.txt`.

- [ ] **Step 1: The fresh Claude reviewer** (opus). It gets the review package over `$BASE`..`$THEAD` (made with the subagent-driven-development skill's `scripts/review-package`), design 5, 8.2 and 8.3, this plan's Rulings, Review Focus and Table T, and `$P2/mutation-runs.txt`. Its questions:
  - Does each test pin what its name and Table T say, and would it fail under the wrong refactor it names?
  - Is each named for a business outcome, and does it mock no logic (project rule 10)? The second seed-1 test stands in for the means test to make the seed fail part way: is that a boundary, as the rule allows?
  - Does any test duplicate an existing one?
  - It cites file and line for each finding.
- [ ] **Step 2: The cross-model review.** Write the instruction (find a test that pins nothing, pins the wrong thing, or duplicates another; list each as `file:line — issue`; answer from this prompt alone and run no commands) to `$P2/agy-prompt-tests.txt`, then `cat "$P2/agy-prompt-tests.txt" "$P2/pr-tests.diff" | agy-delegate --read-only --model "<the strongest model agy models lists>" --timeout 15m - > "$P2/review-agy-tests.md" 2>&1`, with no `--dir`. Expected: its `AGY_USAGE` line says SUCCESS. Record the model that answered.
- [ ] **Step 3: Reconcile both reviews.** Check each finding against the code. A Critical or Important finding gets a fix commit in `$TUNIT` (Steps 2 to 5 of Task 2 again on the changed tests), and Task 3 runs again on the new head.
- [ ] **Step 4: Fill in the PR body** (local gates, mutation runs, CI proof, reviews), run the leak check, and `gh pr edit "$TPR" --body-file "$P2/pr-body-tests.md"`. Every count and name in the body is checked against `git diff "$BASE" "$THEAD"` and the run files, never written from memory.
- [ ] **Step 5: Mark it ready, once.** `gh pr ready "$TPR"`, then read and reconcile the repo's Claude review as in Step 3, add its verdict to the body, run the leak check again and edit the body. A fix after this starts with `gh pr ready --undo "$TPR"`, and marking it ready again needs the owner's yes.
- [ ] **Step 6: Merge on the owner's word.**
  - Write `$P2/squash-msg-tests.txt` (the commit body, no trailer or footer). Check every count and every name in it against `git diff --stat "$BASE" "$THEAD"` and the test names in the diff: a squash message can't be corrected once merged. Expected: the leak check prints nothing, and `/usr/bin/grep -c -i -E 'co-authored-by|claude-session|generated with'` on it prints 0.
  - Check develop hasn't moved under the proof (`git fetch`, `rev-parse origin/develop`). If it has, read what moved, and rebase only if a moved file is one of Table T's or one they import or read; a rebase means a force-push, so ask the owner first, then run Task 3 again.
  - Ask the owner to merge, naming the PR. On his word: `cd "$COORD" && gh pr merge "$TPR" --squash --match-head-commit "$THEAD" --subject "<title> (#$TPR)" --body-file "$P2/squash-msg-tests.txt"`, without `--delete-branch`.
  - Develop's push run on the squash commit must be green before Task 5 starts. Record it as `$BASE2`'s run.

### Task 5: PR B, the simpler code

**Files:** Create `$CUNIT` on `refactor/pass2-rules-code` from `$BASE2`, `$P2/commit-msg-code.txt`, `$P2/pr-body-code.md` (Template 2), `$P2/c901-pr-before.txt`, `$P2/c901-pr-after.txt`, `$P2/spans-pr-before.txt`, `$P2/spans-pr-after.txt`, `$P2/expected-added-uncovered.txt` (empty) and `$P2/simplify-findings.md`. Modify Table C's seven files.

**Interfaces:** Consumes `$BASE2`, PR A's local runs (`tests-junit.xml`, `tests-br-cov.xml`). Produces `$CHEAD` and `$CPR`.

- [ ] **Step 1: Set up.** `cd "$COORD" && /opt/local/bin/git fetch origin`, record `rev-parse origin/develop` as `$BASE2` (PR A's squash commit, or later), then `cd "$COORD" && /opt/local/bin/git worktree add --no-track -b refactor/pass2-rules-code "$CUNIT" "$BASE2"` and `mkdir -p "$CUNIT/backend/logs"`.
  - If `$BASE2` holds more than PR A since `$BASE`: `cd "$CUNIT" && /opt/local/bin/git diff --stat "$BASE" "$BASE2"` to the ledger. If it names a Table C file, the code trial runs again at `$BASE2`: one sonnet agent in a throwaway worktree, briefed with `CODE_PROMPT` from `$P2/dryrun-workflow.js` with its base, worktree and output names changed, and its new diff and numbers replace the trial's after the coordinator reads them as Table C's were read. If it names any other backend file, PR A's local runs are made again at `$BASE2` (Task 1 Step 5's command, writing `pr-base-junit.xml` and `pr-base-br-cov.xml`), and Steps 3 and 6 compare against those.
- [ ] **Step 2: Apply the trial's diff.** `cd "$CUNIT" && /opt/local/bin/git apply --check "$P2/dry-code.diff"`, then without `--check`.
  - Expected: `cd "$CUNIT" && /opt/local/bin/git status --porcelain` lists exactly Table C's seven files, each `M`.
- [ ] **Step 3: The gates**, the load read first.
  - `cd "$CUNIT" && uvx ruff@0.8.5 check backend/`: "All checks passed!". The project formats with black, through pre-commit (below); CI runs `ruff check` only, and `ruff format --check backend/apps/intake` already fails on 26 files no plan touched, so it is no gate.
  - `cd "$CUNIT/backend" && . "$PROOF/env.sh" && "$PY" manage.py check --settings=config.settings.test`: "System check identified no issues (0 silenced)." `"$PY" manage.py makemigrations --check --dry-run --settings=config.settings.test`: "No changes detected".
  - The pre-commit run on the seven files: every hook Passed or Skipped, and no file changed.
  - C901 and spans of the seven files at `$BASE2` (each copied out with `cd "$CUNIT" && /opt/local/bin/git show "$BASE2":<path> > "$P2/base2/<path>"` and measured there) and on the tree: the commands under Rulings (Complexity and size), writing `c901-pr-before.txt`, `c901-pr-after.txt`, `spans-pr-before.txt` and `spans-pr-after.txt`. Expected: every function's score is the one the trial's `c901-before.txt` and `c901-after.txt` give (a trial run again at another base compares with its own files).
  - In the background, the whole fast suite with branch coverage: Task 1 Step 5's command on `$CUNIT`, writing `code-br-cov.xml`, `code-junit.xml` and `code.log`. Expected: `exit=0`, and `"$JC" "$P2/tests-junit.xml" "$P2/code-junit.xml"` exits 0 (PR A's tree, every test unchanged). Then `cd "$CUNIT" && /opt/local/bin/git diff --no-color -M "$BASE2" -- backend > "$P2/pr-code.diff"` and `"$CDC" --root backend/apps/ --root backend/config/ --base-rev "$BASE2" --repo "$CUNIT" --print-added-uncovered "$P2/tests-br-cov.xml" "$P2/code-br-cov.xml" "$P2/pr-code.diff" > "$P2/compare-code-cov-local.txt"`: exit 0, and each listed added line read as Task 6 Step 3 says. These reports carry branches, so a partly covered line shows here, spelled with its branch count; it goes in the PR body's coverage line, never in `expected-added-uncovered.txt`, which is CI's (lines only).
- [ ] **Step 4: Check the change** (Review Focus 5 and Global Constraints).
  - `cd "$CUNIT/backend" && . "$PROOF/env.sh" && "$PY" -m pytest apps/intake/tests/test_fee_sentences.py apps/intake/tests/test_step_12_counsel_marks.py apps/forms/tests/test_exemption_items.py apps/intake/tests/test_petition_frontend_copy.py apps/intake/tests/test_schedule_i_frontend_copy.py apps/intake/tests/test_intention_frontend_copy.py -q -p no:cacheprovider`: exit 0 (these read the source or its constants; the fast suite ran them too, and this names them).
  - The seed's hunks: `cd "$CUNIT" && /opt/local/bin/git diff -U0 "$BASE2" -- backend/apps/intake/management/commands/seed_demo_data.py` touches only `Command._create_persona` and the new helpers directly above `class Command`, and the helpers' lines, with their indent, blank lines, `def` lines and one-line docstrings taken out, equal the old method's lines between the session's creation and the means test, taken out the same way, line for line and in order (`$P2/seed-sequence.txt` holds the trial's).
  - `/usr/bin/grep -c -E '^# DRAFT: counsel C-38$' "$CUNIT/backend/apps/intake/fee_gaps.py"` prints the same count as at `$BASE2`, and each `WAIVER_GAP_` line still follows one.
  - The query counts, only after a fix round changes PR B's code or the trial runs again: copy `$P2/query-count-test.py` and `$P2/query-count-seed-test.py` into apps/intake/tests/ of a throwaway worktree at `$BASE2` and of `$CUNIT`, run both with `-s` in each, delete every copy (and the throwaway worktree, without `--force`), and compare their COUNT and STMT lines. Expected: the same lines, in the same order.
- [ ] **Step 5: Commit, push, open the draft PR.**
  - `$P2/commit-msg-code.txt`: subject "Step 5 refactor pass 2: simplify the gap lists and split the seed's persona builder (DIG-<PR B>)", a body listing Table C's rows with each function's C901 score before and after (from Step 3's files), no trailer.
  - `$P2/pr-body-code.md` from Template 2, its pending sections marked.
  - The leak check on the message, the body, the title and `cd "$CUNIT" && /opt/local/bin/git diff "$BASE2"`: nothing. `$P2/expected-added-uncovered.txt` is made empty.
  - `cd "$CUNIT" && /opt/local/bin/git add <each Table C file>`, commit with `--no-verify -F "$P2/commit-msg-code.txt"`, check `git log -1 --format=%B` has no trailer, push with `-u origin refactor/pass2-rules-code`, then `cd "$CUNIT" && gh pr create --draft --base develop --head refactor/pass2-rules-code --title "<the subject>" --body-file "$P2/pr-body-code.md"`. Record `$CHEAD` and `$CPR`.
- [ ] **Step 6: `/simplify` on PR B's files** (Rulings).
  - `cd "$COORD" && /opt/local/bin/git worktree add --detach "$SIMP" "$CHEAD"`.
  - For each of the seven files: run `/simplify "$SIMP/<file>"`. Then `cd "$SIMP" && /opt/local/bin/git diff > "$P2/simplify.diff"`.
  - Rule each hunk into `$P2/simplify-findings.md`: apply (inside a function Table C names, keeps every order and sentence, changes no test, moves no name another area imports), later plan (with which), or not taken (why). Expected: no hunk applied unruled.
  - The hunks ruled "apply" go to PR B by a fix round (Template 1), adding a commit; then Steps 3 and 4 run again on the new head, the query counts included.
  - `cd "$SIMP" && /opt/local/bin/git status --porcelain --untracked-files=all` first: any untracked file the skill made is read, recorded in `simplify-findings.md` and deleted. Then `cd "$SIMP" && /opt/local/bin/git checkout -- .`, then `cd "$COORD" && /opt/local/bin/git worktree remove "$SIMP"`, without `--force`. Expected: `git worktree list` no longer shows it.

### Task 6: PR B's CI proof

**Files:** Create `$P2/runs/<run id>/`, `$P2/compare-code-main.txt`, `compare-code-pg.txt` and `compare-code-cov.txt`. Modify `$P2/expected-added-uncovered.txt`.

- [ ] **Step 1: Wait for the run** on `$CHEAD` and find the develop commit it merged into, as Task 3 Steps 1 and 2 do.
- [ ] **Step 2: Download both runs' backend artifacts**, each into a fresh folder.
- [ ] **Step 3: Compare.**
  - `"$JC" <develop's junit.xml> <PR B's junit.xml> > "$P2/compare-code-main.txt"`: exit 0, the same tests and outcomes.
  - `"$JC" <develop's junit-postgres.xml> <PR B's> > "$P2/compare-code-pg.txt"`: exit 0.
  - `cd "$CUNIT" && /opt/local/bin/git diff --no-color -M "$BASE2" "$CHEAD" -- backend > "$P2/pr-code.diff"` (again, on the final head), then `"$CDC" --root backend/apps/ --root backend/config/ --base-rev "$BASE2" --repo "$CUNIT" --expect-added-uncovered "$P2/expected-added-uncovered.txt" --limit 30 --out "$P2/compare-code-cov.full.txt" <develop's coverage.xml> <PR B's coverage.xml> "$P2/pr-code.diff" > "$P2/compare-code-cov.txt"`.
  - Expected: exit 0 with an empty expected file. If the tool lists added lines uncovered, read each: an added line that today's code also had uncovered (moved into a helper) is explained by naming its base line, and goes in the expected file with that reason in a `#` comment. Any other is a path the refactor added that no test runs; it is a finding, read before anything else.
- [ ] **Step 4: Frontend and E2E counts** equal develop's run's.

### Task 7: PR B's reviews and merge

**Files:** Modify `$P2/pr-body-code.md`. Create `$P2/review-claude-code.md`, `$P2/agy-prompt-code.txt`, `$P2/review-agy-code.md` and `$P2/squash-msg-code.txt`.

- [ ] **Step 1: The fresh Claude reviewer** (opus), with the review package over `$BASE2`..`$CHEAD`, design 5 and 8.2, this plan's Rulings, Review Focus and Table C, and the C901 and spans files. Its questions:
  - Does any change reorder a gap list, change a sentence or a returned value, add or drop a query, or change what the seed stores or the order it stores it in?
  - Does any shared helper merge two conditions that differ today (Table C's "Keeps" names each)?
  - Does any change touch a test, or a line a source-reading test reads (Global Constraints)?
  - Through `/simplify`'s four lenses (reuse an existing helper instead of a copy; flatten and split tangled functions; remove needless work; put logic at the right level), what does the diff miss or overdo? These are findings only.
  - It cites file and line for each finding.
- [ ] **Step 2: The cross-model review**, as Task 4 Step 2, on `$P2/pr-code.diff`, asking for any change in behavior or order.
- [ ] **Step 3: Reconcile.** A Critical or Important finding gets a fix round (Template 1), adding a commit, whose diff gets Steps 1 and 2 scoped to it; then Task 5 Steps 3 and 4 and Task 6 run again on the new head. A lens finding is applied only on a ruling recorded in the ledger.
- [ ] **Step 4: Fill in the PR body, mark it ready once, and merge on the owner's word**, as Task 4 Steps 4 to 6 do, with `"$CPR"`, `"$CHEAD"` and `$P2/squash-msg-code.txt`. Every count and name in the body and the squash message is checked against `git diff "$BASE2" "$CHEAD"` and the run files before the merge ask. For PR B, a moved file under the proof is one of Table C's, or one they import or read; a rebase (asked first) runs Task 5 Steps 3 and 4 and Task 6 again.

### Task 8: After both merge

- [ ] **Step 1: Check develop.** Its push run on PR B's squash commit is green. For each squash commit, `git log -1 --format=%B` shows the subject and body prepared, no trailer, and the leak check prints nothing.
- [ ] **Step 2: Record S3 for the two areas**: the lines of code of their files and the count and worst score of their C901 functions, at `$BASE` and after PR B. Write them in the ledger for plan 4's docs PR, with both PR bodies' "CLAUDE.md lines this makes stale", `simplify-findings.md`'s later-plan rows, and plan 4's two rows from this plan (rules-4, rules-8).
- [ ] **Step 3: Clean up.** `cd "$COORD" && /opt/local/bin/git worktree remove "$TUNIT"` and the same for `$CUNIT`, each after `git status --porcelain` prints nothing; `git branch -D` both branches (GitHub deletes the merged remote ones, so `ls-remote --heads origin <both>` prints nothing); `git fetch --prune`. Remove the dry-run and recon worktrees the same way (`$EXT/pass2-recon2`, `$EXT/pass2-dry-2a-rules`, `$EXT/pass2-dry-2a-seed`, `$EXT/pass2-dry-2a-code`), discarding their trial edits first, since they are saved in `$P2`.
- [ ] **Step 4: Comment on both tickets** with their PRs and the record. Their states wait for the owner's word. Then write plan 2b from the filed recon rows of the forms area, re-checked at its base.

---

## Table T: PR A's tests

Seven files under backend/apps/intake/tests/, 15 test functions, 20 cases. Each passed at 369e5fd1. Each mutation, applied at 369e5fd1, failed its test or tests on the test's own assertion, never an import or setup error (`$P2/mutation-runs.txt`; Task 2 Step 3 runs them again). The mutation files are `$P2/mutations/<name>.diff`. The rules-1, rules-5, rules-6 and rules-7 tests assert a whole list, or a whole slice to the list's end, so an entry added or dropped fails them as surely as one moved; the rules-2 test asserts the whole list of details, the rules-3 test two whole dicts, and the seed-1 tests the stored values and the absence they name.

**rules-1, test_fee_gaps.py** (imports eight more `WAIVER_GAP_*` constants):

- `test_a_yes_on_line_18_lists_whom_and_how_much_together`: under Form 103B line 18's Yes with nothing else answered, the list goes on with whom, then the amount, then line 19's question, so the filer sees every open answer under the Yes at once. Mutation `r1a-1`: skip the amount while whom is missing.
- `test_line_18_asks_for_the_someone_elses_name_before_the_amount`: Someone else ticked with no name gives the name's sentence, then the amount's. Mutation `r1b-2`: the amount checked before the name.
- `test_a_yes_on_line_19_lists_who_was_paid_who_paid_and_how_much` and `test_line_19_asks_for_both_someone_else_names_in_the_forms_order`: line 19's groups in the form's order (who was paid, who paid, the amount; or the two Someone-else names, then the amount), an open group never hiding the next. Mutations `r1c-1` (skip who paid once who was paid has a gap) and `r1c-2` (the two tick groups swapped), each failing both tests.

**rules-2, test_schedule_i_gaps.py** (imports `FilingFee`):

- `test_a_fee_waiver_filer_is_sent_to_form_103b_only_for_the_line_11_amount`: under the waiver, line 11's amount detail names Schedule I and Form 103B, while the employment and line 13 details name Schedule I alone, so each "Go to" reaches the card that prints the blank. Mutation `r2-1`: every detail names Form 103B under the waiver.

**rules-3, test_linked_payments.py:**

- `test_a_fifth_vehicle_that_pays_nothing_leaves_line_17d_named_for_vehicle_four`: five vehicles paying 10, 20, 30, 40 and 0 put 40 on 17d, named "Vehicle 4", because what follows vehicle 4 adds $0. Mutation `r3-1`: "Other secured payments" whenever there are more than two entries.

**rules-5, test_asset_gaps.py** (imports `json`, for the stored answers R4f edits):

- `test_a_gate_line_with_a_stray_item_is_told_to_remove_it_first`: a gate answered Yes, every line under it No, and a row on the gate: "takes no items", then "every line under it says No". Mutation `r4a-1`: the gate's two checks swapped.
- `test_a_no_with_two_items_is_told_so_once`: a No with two rows is one sentence. Mutation `r4b-1`: one sentence a row.
- `test_each_unfinished_item_is_named_in_the_order_the_filer_added_it`: two unfinished rows of one line, named in id order, which here differs from alphabetical order. Mutation `r4c-1`: the rows walked in reverse.
- `test_an_item_hidden_by_a_gate_is_named_where_its_line_falls_in_the_form`: a row on line 38, under a gate not answered Yes, is named between lines 35 and 53. Mutation `r4d-1`: the hidden lines' sentences collected and listed last.
- `test_an_unanswered_gate_line_asks_for_its_answer_before_anything_else`: an unanswered gate holding a row gets only the Yes-or-No sentence. Mutation `r4f-1`: "takes no items" checked before the answer.
- Left out: the dry run's sixth case, a gate answered No that holds a row. Its mutation ("takes no items" only under a Yes) already fails `test_continue_and_complete_give_the_same_sentence[_a_row_on_a_gate]`, by an IndexError on an empty list rather than a readable difference (`$P2/mutations-r4e-check.diff`); `test_a_row_on_a_gate_is_refused_in_the_gates_own_words` answers its gate Yes and passes under it. Cost: a refactor that breaks this case fails one test, less readably.

**rules-6, test_petition_gaps.py:**

- `test_a_pending_case_missing_who_filed_it_is_listed_before_its_bad_date`: Form 101 line 10's "who filed it" detail comes before its date detail, though the bad date is on the first row, so neither a swap nor a row-by-row walk keeps it. Mutation `r5-1`: the two checks swapped.

**rules-7, test_intention_gaps.py:**

- `test_too_long_claim_texts_are_listed_in_the_order_the_filer_entered_their_steps`: each secured row's name, then its property; then the unsecured creditor's name; then the lessor's name and the leased property; then the plan's words, each as (step, sentence, forms). Mutations `r6-1` (every name before every property), `r6-2` (the leases first), `r6-3` (the plan's words before the leases) and `r6-4` (one walk over every confirmed debt in `ordered_debts` order, the creditor's name, instead of the secured list, then the priority, then the unsecured).
- Not pinned: the two secured rows give equal entries, and a priority creditor's sentence equals an unsecured one's, so neither order shows in the list. Table C's rules-7 keeps both loops' order as it stands, which the reviewers check by reading.

**seed-1, test_seed_demo_data.py** (imports `DEMO_PASSWORD`):

- `test_every_seeded_persona_is_a_finished_intake_the_demo_can_sign_in_to[maria|james|priya|deshawn|sarah|andres]`: each persona's session is completed at step 7, its user has the persona's email, first and last names and the demo password, and its Form 101 answers are dated the fill date. Mutations `s1-1` (no `answered_on`), `s1-2` (step 1) and `s1-3` (no first name), each run on the `[maria]` case.
- `test_a_persona_that_fails_part_way_leaves_no_half_made_account`: a means test that raises after the session exists leaves no user and no session, so a rerun, which skips an existing username, never leaves a persona half seeded. It stands in for the seed's call into eligibility (the seed module's `MeansTestCalculator` name), a boundary, not logic (project rule 10), and records that the session existed when the stand-in ran, so the test can't pass by failing early. Mutation `s2-1`: `@transaction.atomic` removed from `_create_persona`.

## Table C: PR B's changes

Seven files: backend/apps/intake/fee_gaps.py, schedule_i.py, claims.py, asset_lines.py, petition.py, intentions.py and management/commands/seed_demo_data.py. The code trial's diff (`$P2/dry-code.diff`) makes every change below, and the coordinator read all of it: each helper's body is the original code moved, with only the closure-to-argument changes named here, and the seed's helpers hold the old method's lines in their old order (`$P2/seed-sequence.txt`: the helpers' non-blank lines, equal to the old method's lines 16 to 151 without their indent).

The trial's gates, at 369e5fd1 with the dry run's tests applied: apps/intake/tests, 2649 passed and 78 skipped (with the final `dry-rules.diff`); the seven test files before the change, 351 passed; the 22 files outside intake that reach these modules, 7246 passed (apps/eligibility/tests/test_means_inputs.py and apps/forms/tests/ test_api_readback, test_checks, test_coverage, test_exemption_items, test_form_101_schema, test_form_103b_payment_lines, test_form_122a1_supp_schema, test_form_views, test_means_hold, test_means_line_41a, test_oracle_tier1, test_oracle_tier3, test_part_fixes, test_petition_fit, test_printed_page, test_priority_split, test_registry, test_schedule_a_b_schema, test_schedule_j_payments, test_signing_lines and test_time_packet); `ruff check` clean, and black 24.10.0 (the pre-commit hook's, line length 100) leaves the seven files unchanged.

Query counts (Rulings): for each of the six personas, `completion_gaps` and the six public functions this plan changes or reaches (`waiver_gaps`, `schedule_i_step_gaps`, `linked_payments`, `asset_step_gaps`, `petition_step_gaps` for rules-6 and `claim_text_gaps`), before and after, 42 counts, each the same with the same result (`$P2/queries-before.txt`, `queries-after.txt`); and each persona's seed statements in order, by verb and table, from Sarah's 145 to Priya's 296, 1224 in all, each the same (`$P2/seed-queries-before.txt`, `seed-queries-after.txt`).

The seven files grow by 144 lines (484 added, 340 removed): each row is in for its score, and a helper's signature and docstring cost lines.

- **rules-1** `fee_gaps.waiver_gaps` (:56), C901 28 → 8, 74 lines → 72.
  - Change: the closures `answer`, `blank` and `ticked` become module functions `_answer(fee, name)`, `_blank(text)` and `_ticked(fee, name)`, and lines 17, 18 and 19 each become one call of `_payment_line_gaps(fee, answer_name, unanswered, tick_groups, amount_name, amount_gap)` (C901 7, 23 lines), which returns the unanswered sentence, or under a Yes each tick group's two checks in order, then the amount. Lines 4, 5, 7 and 9 keep their checks, rewrapped.
  - Keeps: every sentence and its order, line 19's two tick groups in the form's order, and every `WAIVER_GAP_*` constant under its counsel mark (no constant moves).
  - Pinned by: Table T's rules-1 tests and test_fee_gaps.py, test_fee_sentences.py and test_form_103b_payment_lines.py.
- **rules-2** `schedule_i.schedule_i_step_gaps` (:91), 18 → 3, 77 → 28.
  - Change: the closures `gap` and `too_long` become `_gap(sentence, key, waiver)` (4) and `_too_long(answers, keys, together, waiver)` (3); line 1's block becomes `_employment_gaps(answers, together, waiver)` (5) and lines 11 and 13's `_line_11_and_13_gaps(answers, waiver)` (5). `Gap` is imported inside `_gap`, and the module docstring says so.
  - Keeps: the order (line 1, lines 11 and 13, the Income step's too-long texts, line 24, its too-long text), each gap's step and kind, and Form 103B only on line 11's amount under the waiver.
  - Pinned by: Table T's rules-2 test, test_schedule_i_gaps.py and test_schedule_i_frontend_copy.py.
  - CLAUDE.md lines it makes stale, for PR B's body and plan 4's docs PR: "Schedule I's answers" says the gaps module "imports `Gap` inside its function", and the file map's schedule_i.py line "`Gap` only inside its function"; `Gap` is then imported inside `_gap`. (The intentions.py and fee_gaps.py lines, "inside its functions", stay true.)
- **rules-3** `claims.linked_payments` (:584), 14 → 9, 89 → 71.
  - Change: the 17a–17d allocation moves, unchanged, into `_vehicle_lines(vehicle_pays, others) -> tuple[dict, dict]` (6, 23 lines).
  - Keeps: the slots, the spill rule and the words; the debt and lease loops are untouched (Rulings: The rows).
  - Pinned by: Table T's rules-3 test and test_linked_payments.py, whose shared-case test reads linkedPaymentCases.json, and test_schedule_j_payments.py.
- **rules-5** `asset_lines.asset_step_gaps` (:296), 15 → 8, 61 → 36.
  - Change: the gate branch moves into `_gate_line_gaps(key, answer, on_line, answers)` (3) and the item branch into `_item_line_gaps(line, answer, on_line)` (6), both unchanged; the walk over `LINES` and its unanswered check stay in place.
  - Keeps: the catalog order, the order inside each branch, one No sentence a line and each row in id order.
  - Pinned by: Table T's rules-5 tests and test_asset_gaps.py.
- **rules-6** `petition._debtor_info_details` (:221), 15 → 9, 49 → 51.
  - Change: the prior-case and pending-case blocks become two calls of `_case_gaps(answers, step, answer_key, rows_key, required, incomplete, bad_date)` (4): the missing-cell detail when no row or any row lacks a required cell, then the date detail.
  - Keeps: prior before pending, each block's two details in that order, and the key each detail carries (so `Gap.forms` is unchanged).
  - Pinned by: Table T's rules-6 test and test_petition_gaps.py.
- **rules-7** `intentions.claim_text_gaps` (:185), 13 → 5, 57 → 33.
  - Change: the loops that call the closure `check` become `_claim_texts(rows, secured_entries) -> list` (9, 32 lines), which lists each text as (kind, pk, text, list name, value, step) in the same order, and `claim_text_gaps` walks that list with the closure's body inline, `return` becoming `continue`.
  - Keeps: secured, then priority, then unsecured, each name before its property, then the leases, then the plan's words; the claims read stays inside `one_read_of_claims`.
  - Pinned by: Table T's rules-7 test and test_intention_gaps.py.
- **seed-1** `Command._create_persona` (seed_demo_data.py:1935), 15 → 3, 174 → 36.
  - Change: the body between the session's creation and the means test moves into nine module functions above `class Command`, each `(session, data) -> None` with a one-line docstring, called in this order: `_seed_income_and_household`, `_seed_assets`, `_seed_claims`, `_seed_petition_and_schedule_i`, `_seed_intentions`, `_seed_financial_affairs`, `_seed_filing_fee`, `_seed_exemptions`, `_seed_means_test` (C901 1 to 6). The user, the session, the means test and the packet loop stay in the method, under `@transaction.atomic`.
  - Keeps: every line and comment of the old body (it holds no counsel mark), unchanged and in its old order (only the indent changes); no persona data line moves; the helpers call `MeansTestCalculator` nowhere, so S2's stand-in still meets the method's own call.
  - Pinned by: Table T's seed-1 tests, test_seed_demo_data.py, test_step_12_counsel_marks.py and test_exemption_items.py, and the forms tests that print the seeded personas.

## Template 1: a fix round's brief

PR B's first commit is the trial's diff, which the coordinator applies (Rulings). Any later change to PR B, a review's finding or a ruled `/simplify` hunk, goes to one sonnet agent with this brief, written to `$P2/brief-code-fix<n>.md`. The trial's own brief is `CODE_PROMPT` in `$P2/dryrun-workflow.js`.

```text
# Fix brief <n>: plan 2a's code PR (DIG-<PR B>)

You make one round of fixes to the step 5 refactor's pass 2 code PR for intake's gap and rule modules and the seed (design: docs/superpowers/specs/2026-12-22-step5-refactor-design.md, sections 5 and 8.2). Behavior must not change at all: the same tests, the same outcomes, the same gap lists in the same order, the same sentences, the same queries, the same seeded records.

## Where you work

- Worktree: <CUNIT>, on branch refactor/pass2-rules-code, at <CHEAD>.
- Start EVERY command with `cd <CUNIT> && ` (or `cd <CUNIT>/backend && `), and give every file tool an absolute path under <CUNIT>. Never read or write another worktree or checkout.
- Git: /opt/local/bin/git only, one git command per call, after the `cd`.
- `sed` is GNU sed. Write no helper scripts; a one-line shell command is fine.

## The fixes

<each finding: file and line, what is wrong, the change to make, and what it must keep>

## Gates

Give each gate's shell call a 600000 ms timeout. Each test gate writes its output to a file and prints only the exit status and the summary line. A gate marked "in the background" runs with the Bash tool's run_in_background set and appends an `exit=` line to its log; check it with `sleep 240; tail -c 300 <its log>` until that line appears. Read the load first (`sysctl -n vm.loadavg`); above 10, use -n 2.

1. In the background: `cd <CUNIT>/backend && . <PROOF>/env.sh && nice -n 10 <PY> -m pytest apps/intake/tests -n 4 -q -p no:cacheprovider > <P2>/fix<n>-gate1.log 2>&1; echo "exit=$?" >> <P2>/fix<n>-gate1.log`: exit=0 and <the passed and skipped counts at CHEAD>.
2. In the background: the forms and eligibility tests that reach these modules (<the list in Table C's header>), log <P2>/fix<n>-gate2.log: exit=0 and <the counts at CHEAD>.
3. `cd <CUNIT>/backend && . <PROOF>/env.sh && <PY> manage.py check --settings=config.settings.test`: System check identified no issues (0 silenced).
4. `cd <CUNIT> && uvx ruff@0.8.5 check backend/`: All checks passed! (No `ruff format`: the project formats with black, in gate 6.)
5. `cd <CUNIT> && uvx ruff@0.8.5 check --no-cache --select C901 --config 'lint.mccabe.max-complexity=0' --output-format concise <the seven files>`: no function you touch above 10, unless Table C says so.
6. `cd <CUNIT> && PRE_COMMIT_HOME=<PROOF>/pre-commit uvx pre-commit run --files <each changed file>`: every hook Passed or Skipped and no file changed.

## Commit and push

1. `cd <CUNIT> && /opt/local/bin/git add <each changed file, written out>`, then `git status --porcelain`: only Table C's files, each M.
2. `cd <CUNIT> && /opt/local/bin/git commit --no-verify -F <P2>/commit-msg-code-fix<n>.txt`, with no trailer; check `git log -1 --format=%B`.
3. `cd <CUNIT> && /opt/local/bin/git diff <CHEAD> HEAD | /usr/bin/grep -c -i -F -f <PROOF>/leak-patterns.txt` prints 0. It prints a count only: never print the patterns file or the lines it matches. If not 0, don't push: report it.
4. `cd <CUNIT> && /opt/local/bin/git push`.

## Never

- Reorder a gap list, change a sentence, a constant, a counsel mark or a returned value, add or drop a query, or change a name another module or a test imports.
- Edit a test, CLAUDE.md, or any file Table C doesn't list; change persona data in the seed.
- Call Serena, run docker compose or any E2E journey, or install anything.
- Use git stash or git -C, amend a commit, force-push, push to develop, main or prod, switch branches, add worktrees, mark the PR ready or merge.

## Report

Status, the commit SHA, each gate's summary line, the C901 score after of each function you touched, and anything refused or unexpected.
```

## Template 2: the PR body

```markdown
## What changed

<PR A: the tests it adds and what each pins; that it changes no code. PR B: the functions it simplifies; that no gap list, sentence, query or seeded record changes.>

## How it meets the rules

- R1: <tests only / code only>.
- <PR A> Each test passes on the unchanged code and failed under the wrong refactor it guards against: <the mutation runs, one line each>.
- <PR B> Each order a change touches, and the test that pins it: <Table C's "Keeps" and "Pinned by", per row>. The lines four tests read from the source stay where they are: <the four, from Global Constraints>.
- <PR A> Protected tests (8.3) in the files it touches, unchanged: <each, with path and line>.
- <PR B> C901 and line counts before and after, per function and new helper: <the table>. Query counts before and after, per persona and call: <equal, with the file>.
- <PR B> `/simplify` (9.10 P3) on each file: <applied, left for a later plan, not taken: a count each, and the applied ones named>.

## Local gates

<each gate as it runs from the repository, with no cd, env file, interpreter or worktree path, and its summary line>

## CI proof

Baseline: develop's push run <id> on <sha>, the commit this PR's run <id> merged into.

- Tests: <PR A: junit-compare matches the baseline plus exactly the <n> added cases, and the Postgres job matches exactly. PR B: junit-compare matches the baseline exactly, both jobs.>
- Coverage: <PR A: coverage-diff-check --allow-gain exits 0 on CI's line reports, with <k> gains, and on the local `--cov-branch` runs at the base and on this tree, lines and branches the same or higher (R4). PR B: coverage-diff-check exits 0; added lines uncovered or partly covered: <none, or each with its base line>.>
- Frontend: <files> files, <tests> tests, all passed; E2E 9 passed.
- Wall time: <minutes>.

## Reviews

- Fresh Claude reviewer: <verdict>.
- Cross-model review (agy, <model>): <verdict>.
- The repo's Claude review: <verdict>.

## CLAUDE.md lines this makes stale

<each line, for the pass's docs PR; or "none", with the names grepped>

## Plane

<ticket ids; the tickets Rulings: Tickets names, each with what this PR does or leaves>

<the harness's attribution footer for pull requests; the commit message carries none>
```
