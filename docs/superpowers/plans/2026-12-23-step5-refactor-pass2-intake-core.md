# Step 5 Refactor, Pass 2 (Simpler Code), Plan 1: Intake Core — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Simplify intake core's three locked saves and its clear duplication, behind a test-only PR that first pins every read, write and order the change could move. Two PRs, in this order: the tests, then the code.

**Architecture:**

- Pass 2 runs as four plans, one after another, each written when the one before it has merged (Rulings: Slicing). This is plan 1, intake core.
- PR A (tests only) adds the dry run's tests: Postgres lock tests in test_session_lock.py and SQLite tests beside the code they pin. Each test was shown to pass on today's code and to fail under the wrong refactor it guards against. The coordinator applies the reviewed dry-run diff, checks it the same way again, and opens the PR.
- PR B (code only) is cut from develop after PR A merges. One agent makes Table C's changes from a brief. Its proof: the same tests with the same outcomes, coverage unchanged on every line the diff leaves alone, every added line covered or explained, and C901 scores before and after.
- Each PR gets three reviews, and the owner merges each.

**Tech Stack:**

- Claude Code workflows; git worktrees; Python 3.11 with the shared interpreter.
- pytest 8.3.3 with pytest-django 4.9.0, pytest-xdist 3.9.0 and pytest-cov 4.1.0.
- ruff 0.8.5 (C901 through `--select C901`, from the command line with no config change) and pre-commit through uvx.
- gh; agy.
- From the shared tools repo: `junit-compare` (with `--expect-added` and `--allow-added-skip`) and `coverage-diff-check` (with `--allow-gain`, and `--expect-added-uncovered` for added lines no test covers).
- A private throwaway Postgres cluster for local runs (Rulings: Local Postgres).

**Spec:** `docs/superpowers/specs/2026-12-22-step5-refactor-design.md`: sections 5 (R1 to R8), 7.4, 8.2, 9 and 10 (S3).

## Global Constraints

**The area** (7.4). Intake core is every apps/intake module outside the gap and rule modules and the seed command: models, serializers, views, locking, completion, fields, means_page, means_test, polish and polish_checks among them. Its tests are the tests of that code. Line numbers below are at e945af6a.

- PR A, DIG-<new, Task 1>: branch `refactor/pass2-core-tests`; it changes test files under backend/apps/intake/tests/ only (Table T).
- PR B, DIG-<new, Task 1>: branch `refactor/pass2-core-code`; it changes the intake core files Table C names, and one test file, test_claims_frontend_copy.py, which follows a deleted alias to the live name (R2).
- Neither edits CLAUDE.md, docs/, .github/, frontend/, a migration, a settings file, a generated file or another area's file.

**Function stays the same** (section 5, 8.2).

- R1: PR A changes tests only; PR B changes code only, apart from R2's one follow.
- PR A adds tests and removes none. Each added test passes on today's code.
- PR B leaves every test's ID, outcome and assertions as they are, PR A's included.
- No read, write, lock or reopen moves across another in a locked save (8.2), and no filer-facing sentence changes (R7). No new library, and no pattern the codebase doesn't already use (8.2, project rule 12).
- No rename or move of a name another area imports (8.2).
- The DIG-667 lines stay byte for byte: the claim save at views.py:617–641, from `if claims is not None:` to the `_save_rows_by_id` call. That behavior is a filed finding, not pass 2's to change or to pin.

**Placeholders.** The repository is public, so this plan, commits, PR bodies and comments name no drive, local path, machine or person. The coordinator fills these in at run time, as absolute paths, outside the repository:

- `$COORD`: the coordinator's worktree, .claude/worktrees/step5-pass2, on feat/step5-pass2.
- `$EXT`: the folder that holds agent worktrees on the external drive the owner chose (9.2). Never the owner's other external drive.
- `$TUNIT`: `$EXT/pass2-core-tests`. `$CUNIT`: `$EXT/pass2-core-code`. `$SIMP`: `$EXT/pass2-core-simplify`, a throwaway worktree for `/simplify` (Rulings). `$DEPS`: `$EXT/.deps`. `$PY`: `$DEPS/backend-venv/bin/python`.
- `$PROOF`: `$HOME/.cache/dignifi-step5-pass2-proof`, which holds the evidence, the briefs, the dry run, the expected sets, reports and CI downloads. `$PROOF/env.sh` sets the test settings and the synthetic Fernet key; never print it. `$PROOF/pg.env` points a run at the throwaway cluster (`DATABASE_URL` and `DJANGO_SETTINGS_MODULE=config.settings.test_postgres`).
- The dry run's files in `$PROOF`, all made at e945af6a: `pr-a-pg.diff`, `pr-a-sqlite.diff` and `pr-a.diff` (the two joined); `mutations/` (16 diffs); `expected-added-main.txt` and `expected-added-pg.txt`; the base runs `proofshape/base-junit.xml` and `proofshape/base-cov.xml` (Task 2 Step 3's SQLite command without Table T, lines only), `base-br-cov.xml` (the same with `--cov-branch`) and `pg-base-local.xml` (Step 3's Postgres command without Table T). If `$BASE` isn't e945af6a, Task 1 Step 6 makes the base runs again at `$BASE`, and Task 2 Step 2 writes the expected sets again.
- `$JC` and `$CDC`: the paths to `junit-compare` and `coverage-diff-check`.
- `$BASE`: the commit PR A's branch is cut from (Task 1; e945af6a when this plan was written). `$BASE2`: the develop commit PR B's branch is cut from, after PR A merges.
- `$TPR`, `$CPR`, `$THEAD` and `$CHEAD`: the PR numbers and head commits. `DIG-<PR A>` and `DIG-<PR B>`: the two tickets Task 1 opens.

**The leak check.** Run it on everything before it is published: a commit message, a PR title or body, the diff a push publishes, a squash message. `/usr/bin/grep -n -i -F -f "$PROOF/leak-patterns.txt" <files>` must print nothing. The patterns file is outside the repository, and this plan never holds its values. The known false match on the backend's `users` app path doesn't arise here: neither PR touches it.

**Local runs.** Native only: never compose and never a local E2E. Read the 1-minute load first (`sysctl -n vm.loadavg`). Above 10, use `-n 2`. Run tests under `nice -n 10`. A shell call ends at 10 minutes; anything longer runs in the background, writing to a log that ends with an `exit=` line.

**Git and pre-commit.**

- Git goes through `/opt/local/bin/git`, one git command per call, each prefixed by `cd <worktree> &&`. Never `git -C` on the shared checkout.
- Stage files by name.
- Before each commit: `PRE_COMMIT_HOME="$PROOF/pre-commit" uvx pre-commit run --files <each changed file>`, then `git commit --no-verify`.
- No agent attribution trailer or footer in a commit message, a squash commit's included (9.6).
- Never force-push or amend a pushed commit. Never push to develop, main or prod. Merge only on the owner's explicit word for that PR (9.7).
- Compare files with `/usr/bin/diff` or `/usr/bin/cmp` (9.10, P5).

**The PRs and Plane.**

- Each PR opens as a draft against develop, so the paid review workflow skips it until it is marked ready, once, after its last push.
- In Plane, plan 1 is two new children of DIG-655 (Task 1). Comments are fine; a state change waits for the owner's word.

**What the owner approves with this plan.**

- The coordinator creates the two unit worktrees and branches on the external drive, the throwaway `/simplify` worktree, and the two Plane tickets, and removes the worktrees when done.
- The coordinator applies PR A's reviewed diff itself (Rulings: PR A's tests come from the dry run), and one agent writes PR B.
- The coordinator runs the local suites on the throwaway cluster and in SQLite, and PR B's agent runs its gate 2 on that cluster (Rulings: Local Postgres).
- core-2 stays in although it doesn't meet the "worthwhile" test; dig-648, a row the coordinator added from DIG-648 (not a recon row), is in; and `/simplify`'s in-file edits are ruled before any is applied (Rulings). The owner may drop core-2 or dig-648, or let the skill's edits stand.
- The coordinator marks each PR ready once and runs the reviews. A second ready, after a fix round, needs the owner's yes.

Not approved here, so the coordinator stops and asks first: a force-push; each merge; a second ready; a Plane state change; any change outside Tables T and C.

**Precondition.**

- The owner approved this plan, and it is committed and pushed on feat/step5-pass2.
- Develop's latest push run is green (R8): run 51373746614 on e945af6a was, with all 8 jobs.

## Rulings

- **Slicing.** Pass 2 runs as four plans, each written after the one before has merged, since each area's base moves as the earlier ones land:

  1. intake core (this plan): the test-first PR, which also holds every lock test (8.2), then intake core's code PR;
  2. the rest of the backend, with the generator tools: intake's gap and rule modules, the seed, forms, eligibility and districts, and documents with the other apps;
  3. the frontend: the wizard, the steps, pages and components, and the shared modules;
  4. the cross-area PR alone (the DIG-571 fold, `withoutKey`, `laterIsoDate`, `GATE`, and the cross-file findings `/simplify` leaves), then a docs PR with every CLAUDE.md line the pass's PRs listed as stale (9.6, 9.8) and DIG-666's items 3 and 4.

  Plans 2 to 4 each re-measure their areas at their own base. The recon and verification of all areas (below) are already filed in `$PROOF/recon/` and `$PROOF/verify/`, so they don't run again, but each later plan re-checks its rows at its base. The owner may change the slicing.

- **The recon and its verification, at e945af6a.** Two read-only workflows, eight sonnet agents each.
  - The recon gave 204 candidate rows across eight areas, each with its tests and the order it keeps.
  - The verification read each row's tests against its proposal. Most claimed pins were weak: a plausible wrong refactor would pass them. For intake core: 3 strong, 9 weak, none absent.
  - Eight findings, filed in Plane: DIG-667 to DIG-673, and DIG-674 (dead code pass 1's S2 missed).
- **What "worthwhile" means here** (8.2 and 11 leave it to the plan). A row stays when it brings a function under C901's 10, or removes about 15 net lines or more of duplication, and the tests it needs first are few. Every weak row was either narrowed to leave the unpinned behavior alone, given a test in PR A, or dropped. Cost if wrong: a row that might have been worth doing waits for a later pass.
  - core-2 meets neither test, and stays as a stated exception. Its two extractions take the `exemptions` action from 23 to 16 (ruff on the changed function), and the DIG-667 lines, which stay byte for byte, hold the rest above 10. It stays because 8.2 names the exemptions action among the locked saves to simplify first, and PR A pins its lock either way. The owner may drop it.
  - cross-9 removes one line and lowers no score. It stays because pass 1 left it for pass 2, live code reading it (pass 1's plan, Rulings: aliases), and a second name for one constant is the duplication 8.2 removes: its two readers follow it to the one name.
- **Intake core's rows.**
  - In (Table C): core-1 `save_means_answers`, core-2 the `exemptions` action (narrowed), core-3 and core-4 `IntakeSessionSerializer.update` and `create`, core-5 `means_test_gaps`, core-8 `identifier_in` (narrowed), core-10 the answer records' merges, core-11 the nested savers, core-12 the text checks, core-13 the answer fields, cross-9 `ExecutoryContract.LEASE_KINDS`, and dig-648, the intake-core lines of DIG-648 (Rulings: Tickets).
  - Narrowed:
    - core-2 extracts the merged-claim check and the reply, and leaves the claim save (the DIG-667 lines) and its two stored-claims reads where they are. Merging the two reads (lines 577 and 619) would change which rows the save judges.
    - core-8 keeps the `debtor and debtor.street_address.strip()` guard in `identifier_in` and moves only the body, so the blank-address case no test pins can't move. That alone leaves it at 11, so the account-number loop moves too, which three tests pin; it ends at 10 (ruff on a changed copy).
  - Out:
    - `_debt_gaps`, `_spouse_loan_gaps`, `rewrite` and core-16: splitting a flat check list only scatters the page's order.
    - core-17: one literal.
    - core-14 and core-15, the contracts' and codebtors' POST and DELETE, and the asset and debt viewsets' writes: each saves 10 to 20 lines, and each would first need DIG-670's access tests and new lock tests.
    - cross-18: three lines inside the locked save, in an order no test pins.
- **No forms or documents lock tests.** 8.2 puts any lock test for forms' and documents' `lock_session` callers in this plan's PR A. The recon found no worthwhile change to either: `mark_pair_filed` (forms-21) changes nothing, and the documents' owned-document helper (be-8) saves about 8 lines. Plan 2 must not change either function unless a new test-only PR in this area pins it first. Cost if wrong: a later change to either waits for that PR.
- **A new file only where the folder already has that kind of module.** The design forbids file splits and new patterns (8.2). It doesn't forbid new files, and 8.2 itself folds DIG-571 "into one module". So a new file is allowed where the codebase already has that kind of module in that folder, and refused where it starts a new pattern. Plan 1 adds no file. Plan 2's tools rows tools-7 to tools-12 propose a module that other generator tools import; no tool imports another today, and the generator tests load each tool by path, so that is a new pattern and stays out. The owner may overturn this.
- **PR A's tests come from the dry run.** Two sonnet agents, in two throwaway worktrees at e945af6a, wrote Table T's tests, one agent on the throwaway Postgres cluster and one on SQLite. For each test the agent ran it on unchanged code (pass), applied the mutation Table T names (fail, for the reason given), reverted it, and ran it again (pass). The coordinator read every test and mutation.
  - The dry run also wrote core-3c, a test that a debt saved while its property is removed keeps no link. It goes: core-3's change runs wholly under the view's lock and touches neither the view's `update` nor `_save_rows_by_id`, so it can't move that read; turning the test red took two coordinated edits outside Table C, and it then failed by a crash, not its assertion. Cost if wrong: a lock path stays unpinned until a change reaches it.
  - So PR A adds no Postgres test for `IntakeSessionSerializer.update`, the third locked save 8.2 names. Its lock is pinned by test_session_lock.py's existing `test_an_edit_made_while_complete_runs_reopens_the_intake` (line 325) and `test_a_save_keeps_the_step_a_continue_stored_while_it_waited` (line 415), and the order core-3 could move by S1 and S2.
  - The SQLite agent's mutations were sketches, not patches. The coordinator rebuilt each as a real diff against e945af6a, and ran each against its test (Table T).
  - So PR A applies `$PROOF/pr-a-pg.diff` (the Postgres agent's diff less core-3c) and `$PROOF/pr-a-sqlite.diff` (the SQLite agent's, unchanged), and there is no second writing to compare. Task 2 runs every mutation again on PR A's tree.
  - The dry run also corrected three designs: an empty `expense_info` on create makes its row (S3); a first save replies correctly even without the cached relation, so S5 saves twice; and S2's mutation fails by an exception in the reply, not a stale id.
- **Local Postgres** (the owner's answer at 11:28 on 2026-12-23). Design 9.3 runs the Postgres leg only in CI. The owner approved a private throwaway cluster in the coordinator's job temp folder, on a free port, for mutation runs; the coordinator also runs the whole Postgres suite on it, for the same purpose: an early look, with CI still the proof. It runs apart from any other local stack, and the coordinator stops it when done. At e945af6a, `pytest -m postgres` against it gave 84 passed in 11 minutes, the same 84 as CI's run 51352355528 (junit-compare exit 0; that run was on a6f20738, whose backend/ is e945af6a's). The local server is PostgreSQL 14 and CI's is 15. Neither suite depends on the difference, but only CI's run counts as proof.
- **The proof's shape.**
  - **PR A** adds tests, so its run differs from develop's by exactly the added cases. In the main job, `junit-compare --expect-added "$PROOF/expected-added-main.txt" --allow-added-skip` passes when the Postgres tests show as skipped under SQLite. In the Postgres job, `junit-compare --expect-added "$PROOF/expected-added-pg.txt"` passes when they show as passed. Coverage (R4): `coverage-diff-check --allow-gain`, the same or higher on every line and branch. CI's reports carry lines only, so the branch half is the local runs with `--cov-branch`, at `$BASE` and on PR A's tree (Task 2 Step 3), and PR A's body gives both.
  - **PR B** changes no test (apart from R2's one follow), so `junit-compare` exits 0 on both jobs against develop's run on the commit PR B's run merged into. Coverage: `coverage-diff-check` exits 0, every unchanged line keeping its status.
  - **Added lines.** A refactor's new lines can carry a path no test runs, and coverage-diff-check's line check alone doesn't flag one. The tool also lists every added line that NEW reports uncovered or only partly covered, and with `--expect-added-uncovered` that list must equal an expected file exactly. The file starts empty and holds only lines Task 6 explains one by one: a line already uncovered at the base that moved into a helper, named by its base line. Any other listed line is a path the refactor added that no test runs, and stops the proof. CI's coverage carries no branch data, so in CI the list holds only uncovered lines. Task 5's local runs add `--cov-branch` (a command-line flag, no config change), so a partly covered new line shows there.
  - **Tried on a rewrite** before this plan was written: core-12, applied in a throwaway worktree at e945af6a (11 lines added, 33 removed). The intake tests gave 2,589 passed and 72 skipped on both trees, junit-compare exited 0, and coverage-diff-check exited 0: 26 removed and 8 added lines, all covered, with an empty `--expect-added-uncovered` file. With a deliberately uncovered `raise` added, the same check exited 1 and listed exactly that line.
  - **Complexity and size** (8.2's evidence): `uvx ruff@0.8.5 check --no-cache --select C901 --config 'lint.mccabe.max-complexity=0' --output-format json backend/apps/intake` at `$BASE2` and at `$CHEAD`, which lists every function's score (with the default limit ruff lists only those above 10), and each touched function's line count. Every function Table C names, the new helpers included, ends at or below 10, or the PR body says why not (core-2 ends at 16).
  - Cost if wrong: a wrong expected set stops a proof, which then gets read; it can't pass a real change.
- **`/simplify`, as 9.10 P3 says, with one departure.** P3: pass 2 runs `/simplify` with a file path, collects its skipped cross-file findings for the area's PR or the cross-area PR, and runs the brief's gates after its edits.
  - After PR B's commit, the coordinator runs `/simplify <file>` on each file PR B touches, in the throwaway worktree `$SIMP` at `$CHEAD`, as P3's own trial did (Task 5 Step 6).
  - The departure: its edits there are findings, each ruled before it reaches PR B. One is applied, by a fix round with the gates after it, only when it is inside a function Table C names, keeps every read, write and order (8.2), changes no test and touches no DIG-667 line. Any other in-file edit is listed in the ledger for a later plan. A finding that needs another intake-core file is ruled the same way, since P3's "area's PR" is PR B; one that needs another area's file goes to plan 4's cross-area PR (7.4).
  - Why: serializers.py and models.py are large, and the skill's own edits would reach well past Table C, which is what the owner approves. Cost if wrong: a simplification the skill found waits for a later plan. The owner may let its in-file edits stand instead.
  - The fresh reviewer also applies the four lenses to PR B's diff (Task 7).
- **Tickets.**
  - PR B cites DIG-667 by number only, as the lines it leaves alone. DIG-670's access tests belong to the security batch, or to a later test-only PR before core-14 or core-15 changes.
  - 9.9's cleanup tickets were checked. DIG-647 holds nothing in intake core's code: its server item is in review.py, a gap module, and the rest are tests, frontend and a CLAUDE.md line. DIG-648's three intake-core lines go in PR B as row dig-648: the docstrings that still call the Means test step "the Form 122A-2 page" (models.py:2057; serializers.py:2282, at 2075 and 2285 in DIG-648's numbering), and the 104-character comment at completion.py:184, with one false sentence in the same docstring. The two `KeyError` texts DIG-648 names (models.py:2089 and 2103) stay, since core-10 keeps `MeansTestAnswers.merge` as it is and the brief changes no message. DIG-648 stays open for them and its other items, and PR B comments there.
  - Neither PR closes a ticket.

## Review Focus

1. **A read moves across the lock in a locked save.** A helper that takes the view's session, or reads the record before `lock_session`, still passes every SQLite test.
   - Expected: PR A's Postgres tests (Table T, core-1a to core-2c) pass on PR B's tree, locally and in CI's Postgres job, which junit-compare shows unchanged. Each was shown to fail under that move (Task 2).
   - Checked by Task 5 Step 4 and Task 6 Step 3.
2. **A create and an update stop agreeing about an empty object.** One shared saver can carry update's `is not None` into create, or create's truthiness into update.
   - Expected: S1 and S3 (Table T) pass unchanged on PR B's tree.
   - Checked by Task 6 Step 3.
3. **The reply shows the copy read before the save.** A shared `_merge_record` that forgets to set the session's cached relation makes a later save reply with the earlier answers (a first save replies correctly either way).
   - Expected: S5 passes unchanged.
   - Checked by Task 6 Step 3.
4. **An unknown key is half applied.** A shared merge loop that sets each key as it checks it stores the known ones before raising.
   - Expected: S4 passes unchanged, and so do the existing merge-level tests for Form 107 part 2's record (test_property_affairs_answers.py:35) and the means test's (test_means_test_records.py:112).
   - Checked by Task 6 Step 3.
5. **A filed finding is changed or pinned by accident.** The DIG-667 lines, or the blank-address guard core-8 leaves in place, end up in the diff.
   - Expected: views.py:617–641's text at `$BASE2` appears unchanged, character for character, in PR B's views.py. The guard line `if debtor and debtor.street_address.strip():` is still in `identifier_in`.
   - Checked by Task 5 Step 5.

---

### Task 1: Re-check the base, open the tickets, make PR A's worktree

**Files:** Create `$TUNIT` on `refactor/pass2-core-tests`, `$TUNIT/backend/logs/`, `$PROOF/pg.env`, `$PROOF/leak-patterns.txt` and `$PROOF/env.sh` (copied from pass 1's proof folder, never printed).

**Interfaces:** Produces `$BASE`, the two ticket ids and `$TUNIT`.

- [ ] **Step 1: Find the base.** `cd "$COORD" && /opt/local/bin/git fetch origin`, then `cd "$COORD" && /opt/local/bin/git rev-parse origin/develop`, and record it in the ledger as `$BASE`.
  - Expected: `e945af6a…`.
  - If it differs: write `cd "$COORD" && /opt/local/bin/git diff --stat e945af6a "$BASE"` to the ledger. Task 1 Step 6 makes the base runs again. After it, for every file of Tables T and C that the diff names, apply the dry-run diffs at `$BASE` in a throwaway worktree and run Task 2's Steps 3 and 4 there. Fix any test that no longer passes or no longer fails under its mutation, and record the change before going on.
- [ ] **Step 2: Check develop is green** (R8): `gh run list --workflow ci.yml --branch develop --event push --limit 1 --json headSha,conclusion`. Expected: `$BASE` and `success`.
- [ ] **Step 3: Open the two tickets** in Plane, children of DIG-655, low priority: "Step 5 pass 2, intake core: tests first" (PR A) and "Step 5 pass 2, intake core: simpler code" (PR B). Each description names this plan and its table. Record the ids.
- [ ] **Step 4: Make the worktree.** `cd "$COORD" && /opt/local/bin/git worktree add --no-track -b refactor/pass2-core-tests "$TUNIT" "$BASE"`, then `mkdir -p "$TUNIT/backend/logs"`.
  - Expected: `cd "$TUNIT" && /opt/local/bin/git log -1 --format=%H` prints `$BASE`.
- [ ] **Step 5: Start the throwaway cluster** if it isn't running (a cluster made in an earlier job's temp folder is gone with that job), write its connection to `$PROOF/pg.env`, and check it with one Postgres test.
  - Make it with PostgreSQL 14 or later: `initdb -D <job temp>/pg/data -U dignifi --auth=trust`, then `pg_ctl -D <job temp>/pg/data -l <job temp>/pg/server.log -o "-p <a free port> -c listen_addresses=127.0.0.1 -c fsync=off" start`, then `createdb -h 127.0.0.1 -p <port> -U dignifi dignifi`. The user owns the cluster, so it can create the test database, as `config.settings.test_postgres` needs.
  - `$PROOF/pg.env` exports `DATABASE_URL=postgres://dignifi@127.0.0.1:<port>/dignifi` and `DJANGO_SETTINGS_MODULE=config.settings.test_postgres`.
  - The check: `cd "$TUNIT/backend" && . "$PROOF/env.sh" && . "$PROOF/pg.env" && "$PY" -m pytest apps/intake/tests/test_session_lock.py::test_an_edit_made_while_complete_runs_reopens_the_intake -q -p no:cacheprovider`. Expected: 1 passed.
- [ ] **Step 6: Only if `$BASE` isn't e945af6a, make the base runs again**, on `$TUNIT` before Task 2 applies anything, each in the background: Task 2 Step 3's SQLite command without `--cov-branch`, writing `proofshape/base-junit.xml`, `proofshape/base-cov.xml` and `proofshape/base.log`; the same with `--cov-branch`, writing `base-br-cov.xml`, `base-br-junit.xml` and `base-br.log`; and its Postgres command, writing `pg-base-local.xml` and `pg-base-local.log`. Expected: each `exit=0`; the old files move to `$PROOF/e945af6a/` first.

### Task 2: PR A, the tests first

**Files:** Modify the test files Table T names, in `$TUNIT`. Create `$PROOF/mutation-runs.txt`, `$PROOF/protected-tests.txt`, `$PROOF/commit-msg-tests.txt` and `$PROOF/pr-body-tests.md`. Read the dry run's files (Placeholders).

**Interfaces:** Produces `$THEAD` and `$TPR`.

- [ ] **Step 1: Apply the dry run's diffs.** `cd "$TUNIT" && /opt/local/bin/git apply --check "$PROOF/pr-a-pg.diff"`, then without `--check`; the same for `pr-a-sqlite.diff`.
  - Expected: `cd "$TUNIT" && /opt/local/bin/git status --porcelain` lists exactly Table T's files, each `M`, all under backend/apps/intake/tests/.
- [ ] **Step 2: Check the expected sets.** The dry run wrote them from its own runs, with junit-compare's `--print-only-candidate`: `$PROOF/expected-added-main.txt` holds all 18 cases as junit-compare names them (the 6 Postgres ones skip under SQLite), and `$PROOF/expected-added-pg.txt` the 6 Postgres ones.
  - Expected: `wc -l` prints 18 and 6. If `$BASE` isn't e945af6a, write them again from Step 3's runs and compare.
- [ ] **Step 3: Run the new tests on unchanged code**, both in the background.
  - SQLite: `cd "$TUNIT/backend" && . "$PROOF/env.sh" && nice -n 10 "$PY" -m pytest apps/intake/tests -m "not slow" -n 3 --dist load -q -p no:cacheprovider --cov=apps --cov=config --cov-branch --cov-report=xml:"$PROOF/tests-cov.xml" --junitxml="$PROOF/tests-junit.xml" > "$PROOF/tests-sqlite.log" 2>&1; echo "exit=$?" >> "$PROOF/tests-sqlite.log"`.
    - Expected: `exit=0`, and at e945af6a 2,601 passed and 78 skipped (the base's 2,589 and 72, plus 12 and 6), in about 9 minutes at `-n 2` with `--cov-branch` (6 at `-n 3` without).
    - `"$JC" --expect-added "$PROOF/expected-added-main.txt" --allow-added-skip "$PROOF/proofshape/base-junit.xml" "$PROOF/tests-junit.xml"` exits 0.
    - `"$CDC" --root backend/apps/ --root backend/config/ --allow-gain --base-rev "$BASE" --repo "$TUNIT" "$PROOF/base-br-cov.xml" "$PROOF/tests-cov.xml" "$PROOF/pr-a.diff"` exits 0 with lines and branches the same or higher. At e945af6a it gave 12 gains and no loss: the unknown-key raise in three merges (models.py:1128, 1212 and 1414) and three branches of `create` (serializers.py:1656, 1665 and 1668), each newly covered, and the `if` above each (1127, 1211, 1413, 1655, 1664, 1667) newly taking both branches. Its list of added lines uncovered holds the Postgres tests' bodies, which skip under SQLite; PR A doesn't check that list.
  - Postgres: `cd "$TUNIT/backend" && . "$PROOF/env.sh" && . "$PROOF/pg.env" && nice -n 10 "$PY" -m pytest -m postgres -q -p no:cacheprovider --junitxml="$PROOF/tests-pg.xml" > "$PROOF/tests-pg.log" 2>&1; echo "exit=$?" >> "$PROOF/tests-pg.log"`.
    - Expected: `exit=0` and 90 passed (84 and 6), in about 10 minutes.
    - `"$JC" --expect-added "$PROOF/expected-added-pg.txt" "$PROOF/pg-base-local.xml" "$PROOF/tests-pg.xml"` exits 0.
- [ ] **Step 4: Run each mutation again.** For each of the 16 files in `$PROOF/mutations/`: `cd "$TUNIT" && /opt/local/bin/git apply "$PROOF/mutations/<name>.diff"`, run the test or tests Table T pairs with it (with `$PROOF/pg.env` for a core- file), record the failure lines, then `cd "$TUNIT" && /opt/local/bin/git checkout -- <the source file the diff names>`. Run the loop under `bash -c`: zsh splits neither a variable of paths nor a `|` inside `${var%%|*}`.
  - Expected: each paired test fails, as Table T says, and never with an import, fixture or collection error. After the last revert, `cd "$TUNIT" && /opt/local/bin/git status --porcelain` lists Table T's test files only.
  - Write each file's command and failure lines to `$PROOF/mutation-runs.txt`. A test that passes under its mutation stops the task: it pins nothing, so it is fixed or taken out (with the owner told) before going on.
- [ ] **Step 4b: List the protected tests** (8.3) in each file Table T touches: every test that checks access control, encryption at rest, UPL wording or the advice bans, or that a reply, message or log leaks nothing it shouldn't. Write them to `$PROOF/protected-tests.txt` with path and line. Expected: `cd "$TUNIT" && /opt/local/bin/git diff --numstat "$BASE" -- <each file>` shows only added lines, apart from test_session_nested_save.py's one widened import (1 line removed), and none of the listed tests changed.
- [ ] **Step 5: Lint.** `cd "$TUNIT" && uvx ruff@0.8.5 check backend/`: "All checks passed!". Then the pre-commit run on Table T's files: every hook Passed or Skipped, and no file changed (if black rewraps a line, check the change is whitespace in an added line and run it again).
- [ ] **Step 5b: The whole suite's fast run** (9.3's local gate), in the background: `cd "$TUNIT/backend" && . "$PROOF/env.sh" && nice -n 10 "$PY" -m pytest -m "not slow" -n 4 --dist load -q -p no:cacheprovider > "$PROOF/tests-all.log" 2>&1; echo "exit=$?" >> "$PROOF/tests-all.log"` (`-n 2` above load 10). Expected: `exit=0`; its summary line goes under Local gates in the PR body, and the PR is not marked ready without it.
- [ ] **Step 6: Commit, push, open the draft PR.**
  - Commit message: subject "Step 5 refactor pass 2: pin intake core's locked saves and nested saves before simplifying them (DIG-<PR A>)"; the body lists the tests by file, says each passes on today's code and failed under the wrong refactor it names, and carries no trailer.
  - `cd "$TUNIT" && /opt/local/bin/git add <each Table T file>`, commit with `--no-verify -F "$PROOF/commit-msg-tests.txt"`, and check `git log -1 --format=%B` has no trailer.
  - The leak check on `cd "$TUNIT" && /opt/local/bin/git diff "$BASE" HEAD`, the message and the PR body: nothing.
  - `cd "$TUNIT" && /opt/local/bin/git push -u origin refactor/pass2-core-tests`, then `cd "$TUNIT" && gh pr create --draft --base develop --head refactor/pass2-core-tests --title "<the subject>" --body-file "$PROOF/pr-body-tests.md"` (Template 2, with its pending sections marked). Record the number as `$TPR`.
  - Expected: `gh pr view "$TPR" --json baseRefName,isDraft,commits --jq '"\(.baseRefName) \(.isDraft) \(.commits|length)"'` prints `develop true 1`.

### Task 3: PR A's CI proof

**Files:** Create `$PROOF/runs/<run id>/` with a fresh folder per artifact, and `$PROOF/compare-tests-main.txt`, `compare-tests-pg.txt` and `compare-tests-cov.txt`.

- [ ] **Step 1: Wait for the run** on `$THEAD`: `gh run list --workflow ci.yml --branch refactor/pass2-core-tests --event pull_request --json databaseId,headSha,status,conclusion --limit 3`, then `gh run watch <id> --exit-status > "$PROOF/watch-<id>.out" 2>&1` in the background. Expected: success, all 8 jobs. On a red job, read its log first.
- [ ] **Step 2: Find the develop commit it merged into**: the Backend Tests job log's `HEAD is now at <merge> Merge <head> into <develop commit>` line, and develop's push run on that commit (success). Never pick the commit by time.
- [ ] **Step 3: Download both runs' backend artifacts**, `backend-results-<attempt>` and `backend-postgres-results-<attempt>`, each into a fresh folder.
- [ ] **Step 4: Compare** (Rulings: The proof's shape).
  - `"$JC" --expect-added "$PROOF/expected-added-main.txt" --allow-added-skip <develop's junit.xml> <PR A's junit.xml> > "$PROOF/compare-tests-main.txt"`: exit 0, every listed case seen, the Postgres ones skipped and the SQLite ones passed, and nothing else different.
  - `"$JC" --expect-added "$PROOF/expected-added-pg.txt" <develop's junit-postgres.xml> <PR A's> > "$PROOF/compare-tests-pg.txt"`: exit 0, with 90 passed (84 and 6).
  - `cd "$TUNIT" && /opt/local/bin/git diff --no-color -M "$BASE" "$THEAD" -- backend > "$PROOF/pr-tests.diff"`, then `"$CDC" --root backend/apps/ --root backend/config/ --allow-gain --base-rev "$BASE" --repo "$TUNIT" --limit 30 --out "$PROOF/compare-tests-cov.full.txt" <develop's coverage.xml> <PR A's coverage.xml> "$PROOF/pr-tests.diff" > "$PROOF/compare-tests-cov.txt"`: exit 0. Record the gains.
  - A difference beyond these is a finding, read before anything else. A flaky test is the likeliest cause: rerun the failed job once (`gh run rerun <id> --failed`) and compare again.
- [ ] **Step 5: Frontend and E2E counts**: the run's Frontend Tests counts equal develop's run's, and E2E shows 9 passed.

### Task 4: PR A's reviews and merge

**Files:** Modify `$PROOF/pr-body-tests.md`. Create `$PROOF/review-claude-tests.md`, `$PROOF/review-agy-tests.md` and `$PROOF/squash-msg-tests.txt`.

- [ ] **Step 1: The fresh Claude reviewer** (opus). It gets the review package over `$BASE`..`$THEAD` (made with the subagent-driven-development skill's `scripts/review-package`), design 5, 8.2 and 8.3, this plan's Rulings, Review Focus and Table T, and `$PROOF/mutation-runs.txt`. Its questions:
  - Does each test pin what its name and Table T say, and would it fail under the wrong refactor it names?
  - Is each named for a business outcome, and does it mock no logic (project rule 10)?
  - Does any test duplicate an existing one, or pin behavior Rulings say not to pin (the DIG-667 lines, the blank-address guard)?
  - It cites file and line for each finding.
- [ ] **Step 2: The cross-model review.** Write the instruction (find a test that pins nothing, pins the wrong thing, or duplicates another; list each as `file:line — issue`; answer from this prompt alone and run no commands) to `$PROOF/agy-prompt.txt`, then `cat "$PROOF/agy-prompt.txt" "$PROOF/pr-tests.diff" | agy-delegate --read-only --model "<the strongest model agy models lists>" --timeout 15m - > "$PROOF/review-agy-tests.md" 2>&1`, with no `--dir`. Expected: its `AGY_USAGE` line says SUCCESS. Record the model that answered.
- [ ] **Step 3: Reconcile both reviews.** Check each finding against the code. A Critical or Important finding gets a fix commit in `$TUNIT` (Steps 3 to 5 of Task 2 again on the changed tests), and Task 3 runs again on the new head.
- [ ] **Step 4: Fill in the PR body** (local gates, mutation runs, CI proof, reviews), run the leak check, and `gh pr edit "$TPR" --body-file "$PROOF/pr-body-tests.md"`.
- [ ] **Step 5: Mark it ready, once.** `gh pr ready "$TPR"`, then read and reconcile the repo's Claude review as in Step 3, add its verdict to the body, run the leak check again and edit the body. A fix after this starts with `gh pr ready --undo "$TPR"`, and marking it ready again needs the owner's yes.
- [ ] **Step 6: Merge on the owner's word.**
  - Write `$PROOF/squash-msg-tests.txt` (the commit body, no trailer or footer). Expected: the leak check prints nothing, and `/usr/bin/grep -c -i -E 'co-authored-by|claude-session|generated with'` on it prints 0.
  - Check develop hasn't moved under the proof (`git fetch`, `rev-parse origin/develop`). If it has, read what moved, and rebase only if a moved file is one of Table T's or one they import or read; a rebase means a force-push, so ask the owner first, then run Task 3 again.
  - Ask the owner to merge, naming the PR. On his word: `cd "$COORD" && gh pr merge "$TPR" --squash --subject "<title> (#$TPR)" --body-file "$PROOF/squash-msg-tests.txt"`, without `--delete-branch`.
  - Develop's push run on the squash commit must be green before Task 5 starts. Record it as `$BASE2`'s run.

### Task 5: PR B, the simpler code

**Files:** Create `$CUNIT` on `refactor/pass2-core-code` from `$BASE2`, `$PROOF/brief-code.md` (Template 1), `$PROOF/commit-msg-code.txt`, `$PROOF/pr-body-code.md` (Template 2), `$PROOF/c901-before.json`, `$PROOF/c901-after.json`, `$PROOF/repo-before.txt`, `$PROOF/expected-added-uncovered.txt` (empty), `$PROOF/simplify-findings.md` and `$PROOF/agent-report-code.json`. The agent modifies Table C's files.

**Interfaces:** Consumes `$BASE2`. Produces `$CHEAD` and `$CPR`. The agent's report: `status` (DONE, BLOCKED or NEEDS_CONTEXT), `commit`, `gates` (each gate's command and summary line), `c901` (each Table C function's and new helper's score after), `pr_url`, `refused`, `not_under_10` (any Table C function left above 10, with why) and `notes`.

- [ ] **Step 1: Set up.** `cd "$COORD" && /opt/local/bin/git fetch origin`, record `rev-parse origin/develop` as `$BASE2` (PR A's squash commit, or later), then `cd "$COORD" && /opt/local/bin/git worktree add --no-track -b refactor/pass2-core-code "$CUNIT" "$BASE2"` and `mkdir -p "$CUNIT/backend/logs"`.
  - If `$BASE2` holds more than PR A since `$BASE`, check Table C's files and spans with `git diff --stat "$BASE" "$BASE2"`, and update the line numbers in the brief.
- [ ] **Step 2: Record at the base**, before the agent runs, so the brief carries the numbers.
  - `cd "$CUNIT" && uvx ruff@0.8.5 check --no-cache --select C901 --config 'lint.mccabe.max-complexity=0' --output-format json backend/apps/intake > "$PROOF/c901-before.json"`, and the line count of each Table C function.
  - views.py's DIG-667 lines (617–641 at e945af6a) at `$BASE2`, copied to `$PROOF/dig667-lines.txt`.
  - In the background, the brief's gate 1 with coverage: `cd "$CUNIT/backend" && . "$PROOF/env.sh" && nice -n 10 "$PY" -m pytest apps/intake/tests -m "not slow" -n 3 --dist load -q -p no:cacheprovider --cov=apps --cov=config --cov-branch --cov-report=xml:"$PROOF/core-base-cov.xml" --junitxml="$PROOF/core-base-junit.xml" > "$PROOF/core-base.log" 2>&1; echo "exit=$?" >> "$PROOF/core-base.log"`. Expected: `exit=0`; its passed and skipped counts are gate 1's expected line (warnings and seconds vary). At e945af6a with Table T: 2,601 passed and 78 skipped.
  - The cluster is up: `pg_isready -h 127.0.0.1 -p <port>` prints "accepting connections" (Task 1 Step 5 makes it again if not). The brief's gate 2 at `$BASE2`, with `$PROOF/pg.env`; its passed count is gate 2's expected line (at e945af6a with Table T, 58 passed and none skipped: 52 and the 6 new ones).
  - Gate 3 at `$BASE2`: `cd "$CUNIT/backend" && . "$PROOF/env.sh" && "$PY" manage.py check --settings=config.settings.test`; its output is gate 3's expected line.
- [ ] **Step 2b: Write what the agent publishes, and check it first.**
  - `$PROOF/commit-msg-code.txt`: subject "Step 5 refactor pass 2: simplify intake core's locked saves and nested saves (DIG-<PR B>)", a body listing Table C's rows, no trailer. The subject is the brief's `<title>`.
  - `$PROOF/pr-body-code.md` from Template 2, its pending sections marked.
  - `$PROOF/brief-code.md` from Template 1, with every number from Step 2.
  - The leak check on the message, the body and the title prints nothing. An empty `$PROOF/expected-added-uncovered.txt` is made.
  - The repo before (pass 1's record): `cd "$COORD" && /opt/local/bin/git for-each-ref --format='%(refname) %(objectname)' refs/heads refs/remotes/origin`, `git stash list` and `git worktree list`, and `cd "$COORD" && /opt/local/bin/git status --porcelain`, written to `$PROOF/repo-before.txt`.
- [ ] **Step 3: Run the agent.** One workflow, one agent: model `sonnet`, label `pass2:core-code`, the report schema above, and a prompt that opens "Read `$PROOF/brief-code.md` first; it is your requirements." Expected: status DONE, a commit SHA, every gate passed and a PR URL. Save the report, and record the PR's number as `$CPR`.
  - The repo after: the same four commands again. Expected: against `repo-before.txt`, only `refs/heads/refactor/pass2-core-code` and its remote moved or appeared; the stash list and the coordinator's status are the same; the worktree list has the same worktrees and branches, with only `$CUNIT`'s hash moved.
- [ ] **Step 4: The coordinator's local runs**, the load read first, each in the background:
  - The whole Postgres suite on `$CHEAD`: `cd "$CUNIT/backend" && . "$PROOF/env.sh" && . "$PROOF/pg.env" && nice -n 10 "$PY" -m pytest -m postgres -q -p no:cacheprovider --junitxml="$PROOF/code-pg.xml" > "$PROOF/code-pg.log" 2>&1; echo "exit=$?" >> "$PROOF/code-pg.log"`. Expected: `exit=0`, and `"$JC" "$PROOF/tests-pg.xml" "$PROOF/code-pg.xml"` exits 0 (PR A's tree, every test unchanged).
  - Step 2's gate 1 run again on `$CHEAD`, writing `core-head-cov.xml`, `core-head-junit.xml` and `core-head.log`. Expected: `"$JC" "$PROOF/core-base-junit.xml" "$PROOF/core-head-junit.xml"` exits 0. Then `cd "$CUNIT" && /opt/local/bin/git diff --no-color -M "$BASE2" HEAD -- backend > "$PROOF/pr-code.diff"` and Task 6 Step 3's coverage-diff-check on `core-base-cov.xml`, `core-head-cov.xml` and that diff, with `--print-added-uncovered` in place of `--expect-added-uncovered`, writing `compare-code-cov-local.txt`: exit 0, and each listed added line read as Task 6 Step 3 says. These reports carry branches, so a partly covered line shows here, spelled with its branch count; it goes in the PR body's coverage line, never in `expected-added-uncovered.txt`, which is CI's (lines only). This is the early look; Task 6 is the proof.
  - The whole suite's fast run on `$CHEAD`, as Task 2 Step 5b, writing `code-all.log`. Expected: `exit=0`, under Local gates in the body before the PR is marked ready.
- [ ] **Step 5: Check the commit** (Review Focus 5 and Global Constraints).
  - `cd "$CUNIT" && /opt/local/bin/git status --porcelain` prints nothing, and `git log --format='%H %P' "$BASE2"..HEAD` prints one line per commit (the agent's, then each fix round's), the oldest one's parent `$BASE2`.
  - `cd "$CUNIT" && /opt/local/bin/git diff --stat "$BASE2" HEAD` lists Table C's files and test_claims_frontend_copy.py, and nothing else.
  - The DIG-667 lines: `"$PY" -c 'import sys; print(open(sys.argv[1]).read() in open(sys.argv[2]).read())' "$PROOF/dig667-lines.txt" "$CUNIT/backend/apps/intake/views.py"`. Expected: True.
  - `/usr/bin/grep -n "if debtor and debtor.street_address.strip():" "$CUNIT/backend/apps/intake/polish_checks.py"` prints one line, inside `identifier_in`.
  - dig-648: `cd "$CUNIT" && /opt/local/bin/git diff "$BASE2" HEAD -- backend/apps/intake/completion.py` changes comment lines only, and the hunks at models.py's and serializers.py's two docstrings change docstring lines only.
  - `cd "$CUNIT" && uvx ruff@0.8.5 check --no-cache --select C901 --config 'lint.mccabe.max-complexity=0' --output-format json backend/apps/intake > "$PROOF/c901-after.json"`: each Table C function and each new helper at or below 10, or named in the report's `not_under_10` (core-2's `exemptions` at 16).
  - The commit message as pushed has no trailer, and the leak check on it and on the diff prints nothing.
- [ ] **Step 6: `/simplify` on PR B's files** (Rulings: `/simplify`, as 9.10 P3 says).
  - `cd "$COORD" && /opt/local/bin/git worktree add --detach "$SIMP" "$CHEAD"`.
  - For each file `git diff --name-only "$BASE2" "$CHEAD"` lists, test_claims_frontend_copy.py aside: run `/simplify "$SIMP/<file>"`. Then `cd "$SIMP" && /opt/local/bin/git diff > "$PROOF/simplify.diff"`.
  - Rule each hunk into `$PROOF/simplify-findings.md`: apply (inside a function Table C names, keeps every read, write and order, changes no test, touches no DIG-667 line), later plan (with which), or not taken (why). Expected: no hunk applied unruled.
  - The hunks ruled "apply" go to PR B by a one-agent fix brief in `$CUNIT`, adding a commit, with the brief's gates after; then Step 4 and Step 5 run again on the new head.
  - `cd "$SIMP" && /opt/local/bin/git status --porcelain --untracked-files=all` first: any untracked file the skill made is read, recorded in `simplify-findings.md` and deleted. Then `cd "$SIMP" && /opt/local/bin/git checkout -- .` (its edits are in `simplify.diff`), then `cd "$COORD" && /opt/local/bin/git worktree remove "$SIMP"`, without `--force`. Expected: `git worktree list` no longer shows it.

### Task 6: PR B's CI proof

**Files:** Create `$PROOF/runs/<run id>/`, `$PROOF/compare-code-main.txt`, `compare-code-pg.txt` and `compare-code-cov.txt`. Modify `$PROOF/expected-added-uncovered.txt`.

- [ ] **Step 1: Wait for the run** and find the develop commit it merged into, as Task 3 Steps 1 and 2 do.
- [ ] **Step 2: Download both runs' backend artifacts**, each into a fresh folder.
- [ ] **Step 3: Compare.**
  - `"$JC" <develop's junit.xml> <PR B's junit.xml> > "$PROOF/compare-code-main.txt"`: exit 0, the same tests and outcomes.
  - `"$JC" <develop's junit-postgres.xml> <PR B's> > "$PROOF/compare-code-pg.txt"`: exit 0.
  - `cd "$CUNIT" && /opt/local/bin/git diff --no-color -M "$BASE2" "$CHEAD" -- backend > "$PROOF/pr-code.diff"` (again, on the final head), then `"$CDC" --root backend/apps/ --root backend/config/ --base-rev "$BASE2" --repo "$CUNIT" --expect-added-uncovered "$PROOF/expected-added-uncovered.txt" --limit 30 --out "$PROOF/compare-code-cov.full.txt" <develop's coverage.xml> <PR B's coverage.xml> "$PROOF/pr-code.diff" > "$PROOF/compare-code-cov.txt"`.
  - Expected: exit 0 with an empty expected file. If the tool lists added lines uncovered or partly covered, read each: an added line that today's code also had uncovered (moved into a helper) is explained by naming its base line, and goes in the expected file with that reason in a `#` comment. Any other is a path the refactor added that no test runs; it is a finding, read before anything else.
- [ ] **Step 4: Frontend and E2E counts** equal develop's run's.

### Task 7: PR B's reviews and merge

**Files:** Modify `$PROOF/pr-body-code.md`. Create `$PROOF/review-claude-code.md`, `$PROOF/review-agy-code.md` and `$PROOF/squash-msg-code.txt`.

- [ ] **Step 1: The fresh Claude reviewer** (opus), with the review package over `$BASE2`..`$CHEAD`, design 5 and 8.2, this plan's Rulings, Review Focus and Table C, and the C901 files. Its questions:
  - Does any change move a read, write, lock or reopen across another, or change what a reply carries?
  - Does any shared helper merge two conditions that differ today (Table C's notes name each)?
  - Does any test change beyond R2's one follow?
  - Through `/simplify`'s four lenses (reuse an existing helper instead of a copy; flatten and split tangled functions; remove needless work; put logic at the right level), what does the diff miss or overdo? These are findings only.
  - It cites file and line for each finding.
- [ ] **Step 2: The cross-model review**, as Task 4 Step 2, on `$PROOF/pr-code.diff`, asking for any change in behavior or order.
- [ ] **Step 3: Reconcile.** A Critical or Important finding gets a fix round: a new one-agent workflow with a fix brief in `$CUNIT`, adding a commit, whose diff gets Steps 1 and 2; then Tasks 5 Step 5 and 6 run again on the new head. A lens finding is applied only on a ruling recorded in the ledger, and never one that touches a locked save's order.
- [ ] **Step 4: Fill in the PR body, mark it ready once, and merge on the owner's word**, as Task 4 Steps 4 to 6 do, with `"$CPR"` and `$PROOF/squash-msg-code.txt`. For PR B, a moved file under the proof is one of Table C's, test_claims_frontend_copy.py, or one they import or read; a rebase (asked first) runs Task 5 Steps 4 and 5 and Task 6 again.
- [ ] **Step 5: Comment on DIG-648** with PR B and the lines it changed, leaving the ticket open for its other items.

### Task 8: After both merge

- [ ] **Step 1: Check develop.** Its push run on PR B's squash commit is green. For each squash commit, `git log -1 --format=%B` shows the subject and body prepared, no trailer, and the leak check prints nothing.
- [ ] **Step 2: Record S3 for intake core**: the lines of code of its files and the count and worst score of its C901 functions, at `$BASE` and after PR B. Write them in the ledger for plan 4's docs PR, with both PR bodies' "CLAUDE.md lines this makes stale" and `simplify-findings.md`'s later-plan rows.
- [ ] **Step 3: Clean up.** `cd "$COORD" && /opt/local/bin/git worktree remove "$TUNIT"` and the same for `$CUNIT`; `git branch -D` both branches (GitHub deletes the merged remote ones, so `ls-remote --heads origin <both>` prints nothing); `git fetch --prune`. Remove the dry-run and recon worktrees the same way. Stop the throwaway cluster unless plan 2 starts at once.
- [ ] **Step 4: Comment on both tickets** with their PRs and the record. Their states wait for the owner's word. Then write plan 2 from the filed recon rows of its areas, re-checked at its base.

---

## Table T: PR A's tests (the dry run)

Paths are under backend/apps/intake/tests/. Each row gives the test, what it pins, its mutation (the wrong refactor, `$PROOF/mutations/<name>.diff`, 16 files) and how the test failed under it in the dry run. 18 cases in all: 6 Postgres and 12 SQLite (S1 is parametrized over five keys). A core- row's file has the row's name.

**Postgres, in test_session_lock.py** (each uses the file's lock-holder pattern: the save waits on the lock, the holder writes, then the save runs and its result must reflect that write):

- **core-1a.** `test_a_means_test_save_that_waited_keeps_what_the_save_before_it_stored`. Pins: the means-test record, and its spouse-vehicle id counter, are read after the lock. Mutation: the record is read before `lock_session`. Failed: the line 16 answer the earlier save stored was lost (`assert None == '10.00'`).
- **core-1b.** `test_a_spouse_loan_naming_a_debt_the_save_before_it_made_secured_is_refused`. Pins: the open debts a spouse loan may name are read after the lock. Mutation: `open_ids` computed before `lock_session`. Failed: `assert 200 == 400`.
- **core-1c.** `test_a_means_test_save_measures_its_boxes_under_the_marriage_answer_stored_before_it`. Pins: the boxes are measured under the marriage answer read after the lock. Mutation: the marriage answer read from the view's pre-lock session. Failed: `assert 200 == 400`.
- **core-1d.** `test_a_save_of_the_same_debt_answer_stored_while_it_waited_stamps_no_new_day`. Pins: each debt's stored answers, which decide whether `debts_answered_on` moves, are read after the lock. Mutation: those answers read before `lock_session`. Failed: `assert '2026-10-16' is None`.
- **core-2b.** `test_a_partial_claim_is_checked_against_what_the_save_before_it_stored`. Pins: a claim sent by id is checked against the claim stored when the save gets the lock. Mutation: the stored claims for the merged check read before `lock_session`. Failed: `assert 200 == 400`.
- **core-2c.** `test_an_exemptions_save_that_waited_keeps_the_answers_stored_before_it`. Pins: the exemption answers are read after the lock. Mutation: `ExemptionAnswers.objects.get_or_create` moved before `lock_session`. Failed: `assert ('federal', 'no') == ('federal', 'yes')`.

**SQLite:**

- **S1.** test_session_nested_save.py, `test_an_empty_object_in_a_session_save_changes_only_what_it_changes_today`, over `asset_lines`, `claim_answers`, `household`, `spouse_income` and `income_info`. Pins: on a completed intake, `{key: {}}` creates the asset-lines and claim-answers records, creates no household, spouse or income row, and reopens the intake in every case. Mutations: S1, `update` also drops an empty `asset_lines` (the `asset_lines` case failed: `False is True`); S1-2, `if household_data:` became `if household_data is not None:` (the `household` case failed: `True is False`); S1-3, the income and spouse conditions became `is not None` and the claim-answers one plain truthiness (exactly the `claim_answers`, `spouse_income` and `income_info` cases failed).
- **S2.** test_session_nested_save.py, `test_one_save_that_removes_a_property_and_keeps_its_debt_replies_with_no_link`. Pins: assets are saved before debts, so one save that removes a property replies with the debt unlinked. Mutation: debts saved before assets. Failed: the reply raised `AssetInfo.DoesNotExist` while reading the removed link.
- **S3.** test_session_nested_save.py, `test_a_new_session_saves_empty_objects_as_it_does_today`. Pins: on create, empty `expense_info`, `asset_lines` and `claim_answers` objects make their records, and the five answer records' empty objects make none. Mutation: `create` saves Form 101's answers when `is not None`. Failed: `petition_answers` appeared in the set.
- **S4.** test_schedule_i_answers.py `test_an_answer_the_record_doesnt_ask_changes_nothing`; test_intention_answers.py `test_a_top_key_form_108_doesnt_ask_changes_nothing`; test_financial_affairs_answers.py `test_an_answer_form_107_lines_1_to_12_dont_ask_changes_nothing`. Pins: each record's `merge` checks every key before it sets any. Mutations S4 (Schedule I's), S4-2 (Form 108's) and S4-3 (Form 107's), in the order the tests are named: each merge stores each key as it checks it. Failed: the known key was stored (for example `{'line_13_answer': 'no'} == {}`).
- **S5.** test_schedule_i_answers.py `test_a_save_replies_with_the_schedule_i_answers_it_just_stored`; test_intention_answers.py `test_a_save_replies_with_the_plan_choice_it_just_stored`. Pins: a later save replies with what it just stored. Mutations S5 (Schedule I's saver) and S5-2 (Form 108's): the saver no longer sets the session's cached relation. Failed: the second reply showed the first save's answer (`'no' == 'yes'`). A first save alone replies correctly even under the mutation, so each test saves twice.

## Table C: PR B's changes

Line numbers are at e945af6a; Task 5 Step 1 updates them if `$BASE2` moved them. Each row names the tests that pin it, Table T's first. "Keeps" lists what no helper may change. Paths are under backend/apps/intake/.

- **core-1.** `save_means_answers`, means_page.py:360–488 (C901 31).
  - Change: split into same-module helpers, called in today's order inside the same `atomic` block. `sent_debts` (line 381) and `sent_loans` (407) are worked out in `save_means_answers` just before the first call and passed in; they read only `data`, so no database read moves. `_reference_errors(data, stored, counted, vehicles, open_ids, sent_debts, sent_loans) -> dict` (lines 380–429, less those two); `_debt_answers_changed(sent_debts, counted, data, stored, sent_loans) -> bool` (445–458); `_page_to_merge(record, data, stored, sent_loans) -> dict` (460–475); `_save_debt_answers(sent_debts, counted) -> None` (482–488). `_reference_errors` would itself score 13, so its spouse-loan loop (408–426) becomes `_spouse_loan_errors(sent_loans, open_ids, nameable) -> dict`, called at the same place. The scores after are expected, not measured; the report's `not_under_10` catches a miss. `_page_to_merge` works out `stored_vehicles` from `stored` and `choice` from `data` again, with the same expressions as lines 394 and 427.
  - Keeps: `session = lock_session(session.pk)` first; then the record, `stored`, `counted`, `vehicles`, `open_ids` and the marriage read, in that order, all after the lock; every check before `reopen()`; `reopen()` before the change comparison; the comparison before any write; every message.
  - Pinned by: core-1a to core-1d; test_session_lock.py:838 and :861; test_means_test_api.py.
- **core-2.** The `exemptions` action, views.py:538–699 (C901 23).
  - Change: extract the merged-claim check (the loop in 572–606) as `_merged_claim_errors(claims, stored_rows) -> dict`, pure, and the reply (644–699) as `_exemptions_reply(session, catalog, sent_claims) -> Response`.
  - Keeps: the stored-claims read at 577, inside the lock and only under `if claims:`; the merged check before `ExemptionAnswers.get_or_create`, since a 400 inside the block commits whatever was already written; the DIG-667 lines (617–641) byte for byte, the read at 619 included; `lock_session`'s result still discarded.
  - Ends at 16, not 10: the DIG-667 lines hold the rest (Rulings: What "worthwhile" means here).
  - Pinned by: core-2b, core-2c; test_session_lock.py:353 and :434; test_exemptions_api.py:369, :436 and :563.
- **core-3.** `IntakeSessionSerializer.update`, serializers.py:1696–1804 (C901 22).
  - Change:
    - Replace the five `== {}` blocks (1707–1721) with one loop over a module tuple `_ECHO_ONLY_KEYS = ("petition_answers", "schedule_i_answers", "intention_answers", "financial_affairs", "property_affairs")`, keeping their comment once.
    - Pop the fourteen sections into one dict over a module tuple `_NESTED_KEYS`, in today's pop order.
    - Move the shared saves into `_save_answers_before_rows(session, sections) -> None` (household, spouse, asset lines, claim answers, petition, Schedule I) and `_save_answers_after_rows(session, sections) -> None` (intention, financial affairs, property affairs).
  - Keeps: the reopen check before the pops; `instance.save()` before every nested save; debtor's and expense's `update_or_create` and their cached-relation assignments; expense's `is not None` (its `{}` creates the row, DIG-153); household's and spouse's truthiness; asset lines' and claim answers' `is not None`; assets before debts; `sent_rows`; the three after-rows saves after the debts. In the two shared savers, Form 101's, Schedule I's, Form 108's and both Form 107 records' answers save on truthiness (`if sections[key]:`), never `is not None`: create drops no empty object (S3 pins it), and update has already dropped its own. Household and spouse stay truthy, asset lines and claim answers `is not None`.
  - Pinned by: S1, S2; test_session_lock.py:325 and :415; test_completion.py:1155; test_expense_encryption.py:81.
- **core-4.** `IntakeSessionSerializer.create`, serializers.py:1623–1694 (C901 14).
  - Change: use core-3's `_NESTED_KEYS` pop and its two shared savers.
  - Keeps: `DebtorInfo.objects.create`; expense's `if expense_data:` (an empty object still makes the row today, S3); `AssetInfo.objects.create` for each asset; `_save_rows_by_id` for the debts even with none sent; no `sent_rows`. The pops' defaults differ: create's assets and debts default to `[]` (`sections["assets"] or []`), and update's stay `None`, which means not sent. The shared savers' truthiness (core-3) is create's today.
  - Pinned by: S3; test_debt_answers.py:265; test_household_storage.py:218.
- **core-5.** `means_test_gaps`, means_test.py:405 (C901 14).
  - Change: move the married-together line 3 block into `_line_3_gaps(inputs, answers) -> list[str]`, beside `_line_25_gaps` and `_line_43_gaps`.
  - Keeps: each sentence and the gaps' order.
  - Pinned by: test_means_test_gaps.py:123, :135, :353, :386 and :535.
- **core-8.** `identifier_in`, polish_checks.py:227 (C901 13).
  - Change: move the address block's body (lines 269–284) into `_address_in(folded, street_address) -> bool`, and the account-number loop (239–243) into `_account_in(session, joined) -> bool`, both beside `_phone_in`, each called where its block is today. `identifier_in` ends at 10 (ruff on a changed copy; 11 with the address body alone).
  - Keeps: the guard `if debtor and debtor.street_address.strip():` in `identifier_in`; the order of the checks; the accounts read from the debts, then the assets.
  - Pinned by: test_polish_checks.py:137, :150 and :158 (accounts); :221, :230, :239 and :249 (the address).
- **core-10.** The answer records' merges, models.py:770, 829, 981, 1119, 1203, 1404 and 1660.
  - Change: two module functions in models.py, `_refuse_unknown(sent, keys) -> None` (raises `KeyError(key)` for the first unknown key, before anything is set) and `_set_or_drop(stored, sent) -> dict` (a copy with each null popped and each other value set). Each merge calls them and keeps its own extra steps (the prune, the year label) and its stamp.
  - Keeps: each merge's name and signature; `MeansTestAnswers.merge` as it is (its own KeyError message, and it stores a null); `AssetLineAnswers` and `ClaimAnswers` check no keys and stamp nothing.
  - Pinned by: S4; test_property_affairs_answers.py:35; test_petition_answers.py:63 (through the API, where the serializer refuses the key before `merge` runs), :264 and :280; test_schedule_i_answers.py:53 and :140; test_intention_answers.py:105 and :282; test_financial_affairs_answers.py:385; test_property_affairs_answers.py:55; test_means_test_records.py:96.
- **core-11.** The seven record savers, serializers.py:1057–1237.
  - Change: one `_merge_record(session, model, attr, data, *merge_args) -> None` that runs `get_or_create`, `merge`, `save` and `setattr(session, attr, record)`. Six savers become a call; the intention saver still computes its ids just before it, as it does today. The financial-affairs saver stays as it is: it reads its debt ids after `get_or_create`, and passing them in would move that read before a write.
  - Keeps: each saver's name; the ids read after the debts are written; the cached relation set on every save.
  - Pinned by: S5; test_intention_answers.py:142 and :158; test_financial_affairs_answers.py:131.
- **core-12.** The text checks, serializers.py:1110, 1245–1260, 1283 and 1345–1365.
  - Change: one `_text_ok(value, ceiling) -> bool` (the string, length and UTF-8 check, renamed from `_affairs_text_ok`); `_petition_text_ok`, `_intention_value_ok`'s text branch and `_schedule_i_value_ok`'s text branch call it with their own ceilings.
  - Keeps: each ceiling: Form 101's 500, the intention's 500, Form 107's three, Schedule I's `max(TEXT_CEILING, limit)`.
  - Pinned by: test_petition_answers.py:212–216; test_schedule_i_answers.py:116; test_intention_answers.py:194; test_financial_affairs_answers.py:276–278; test_property_affairs_answers.py:307.
- **core-13.** Five answer fields, serializers.py:1049, 1065, 1154, 1165 and 1189.
  - Change: two private bases in serializers.py, one whose `get_attribute` returns the record's answers or `{}` (asset lines, claim answers), and one that adds `answered_on`, or returns `{"answered_on": None}` with no record (Schedule I, intention, property affairs). Each class keeps its name and docstring and names its record's attribute.
  - Keeps: `PetitionAnswersField` and `FinancialAffairsField` as they are.
  - Pinned by: test_schedule_i_answers.py:211; test_property_affairs_answers.py:123 and :210; test_claim_answers.py:44; test_asset_lines_api.py:177; test_intention_answers.py:303.
- **cross-9.** `ExecutoryContract.LEASE_KINDS`, models.py:2182.
  - Change: delete the class alias. Its two readers read models' module constant `LEASE_KINDS`: serializers.py:2466 (`ContractSerializer`'s `lease_kind` choices; import it from `.models`), and test_claims_frontend_copy.py:58, with its import at line 16 (R2).
  - Keeps: the module constant, its order, and the field's choices.
  - Pinned by: test_claims_frontend_copy.py:58; test_contract_codebtor_answers.py:178 (its `unknown-kind` case, a 400 from `lease_kind`'s choices).
- **dig-648.** DIG-648's three intake-core comment lines (Rulings: Tickets).
  - Change: the docstrings at models.py:2057 ("the Form 122A-2 page") and serializers.py:2282 ("The Form 122A-2 page's answers") name the Means test step instead; the comment at completion.py:184 is rewrapped to 100 characters or fewer. models.py's docstring also says "Not intake data: a save never reopens a completed intake" (2058–2059), false since DIG-623 (means_page.py:443 reopens it); that sentence goes.
  - Keeps: every other word, and both `KeyError` texts (models.py:2089 and 2103). The other docstrings that still say "the page" (serializers.py, views.py, means_page.py, means_test.py, models.py:2085) stay for the docs pass.
  - Pinned by: nothing, since they are comments. Task 5 Step 5 reads the row's hunks.

## Template 1: PR B's brief

Copied from pass 1's unit brief, with plan 1's changes: one unit; Table C replaces the table; the gates add Postgres and C901.

```text
# Unit brief: intake core's simpler code (DIG-<PR B>)

You are one agent making the step 5 refactor's pass 2 changes to intake core (design: docs/superpowers/specs/2026-12-22-step5-refactor-design.md, sections 5 and 8.2). You change only Table C's files, and only in your worktree. Behavior must not change at all: the same tests, the same outcomes, the same replies, the same reads and writes in the same order.

## Where you work

- Worktree: <CUNIT>, on branch refactor/pass2-core-code, cut from develop at <BASE2>.
- Start EVERY command with `cd <CUNIT> && ` (or `cd <CUNIT>/backend && `), and give every file tool an absolute path under <CUNIT>. Never read or write another worktree or checkout.
- Git: /opt/local/bin/git only, one git command per call, after the `cd`.
- `sed` is GNU sed. Compare files with /usr/bin/diff or /usr/bin/cmp. Write no helper scripts; a one-line shell command is fine.

## The changes

<Table C, each row with its file, its lines at <BASE2>, the change and what it keeps>

C901 at <BASE2>, from `uvx ruff@0.8.5 check --no-cache --select C901 --config 'lint.mccabe.max-complexity=0' --output-format concise backend/apps/intake`: <each Table C function's score>.

Each new helper sits in the same module as its caller, just above it. Keep every comment that explains an order or a rule, moving it with its code. Don't reformat, reorder or tidy anything else. Change no test, except test_claims_frontend_copy.py:58 and its import at line 16, which read models' LEASE_KINDS once the alias goes (R2). If a function can't reach C901 10 without scattering its order, stop at the change Table C names and report it under not_under_10.

## Gates

Give each gate's shell call a 600000 ms timeout. Each test gate writes its output to a file and prints only the exit status and the summary line. A gate marked "in the background" runs with the Bash tool's run_in_background set and appends an `exit=` line to its log; check it with `sleep 240; tail -c 300 <its log>` until that line appears. Run one test gate at a time. Read the load first (`sysctl -n vm.loadavg`); above 10, use -n 2.

1. In the background: `cd <CUNIT>/backend && . <PROOF>/env.sh && nice -n 10 <PY> -m pytest apps/intake/tests -m "not slow" -n 3 -q -p no:cacheprovider > <PROOF>/agent-gate1.log 2>&1; echo "exit=$?" >> <PROOF>/agent-gate1.log`: exit=0 and <the passed and skipped counts at BASE2> (warnings and seconds vary).
2. In the background: `cd <CUNIT>/backend && . <PROOF>/env.sh && . <PROOF>/pg.env && nice -n 10 <PY> -m pytest apps/intake/tests/test_session_lock.py -m postgres -q -p no:cacheprovider > <PROOF>/agent-gate2.log 2>&1; echo "exit=$?" >> <PROOF>/agent-gate2.log`: exit=0 and <the passed count at BASE2>.
3. `cd <CUNIT>/backend && . <PROOF>/env.sh && <PY> manage.py check --settings=config.settings.test`: <its output at BASE2>.
4. `cd <CUNIT> && uvx ruff@0.8.5 check backend/`: "All checks passed!".
5. `cd <CUNIT> && uvx ruff@0.8.5 check --select C901 backend/apps/intake`: none of Table C's functions or your new helpers listed, except `exemptions` at 16 (expected), or each one named under not_under_10.
6. `cd <CUNIT> && PRE_COMMIT_HOME=<PROOF>/pre-commit uvx pre-commit run --files <each changed file>`: every hook Passed or Skipped and no file changed; if black rewraps, check it moves only whitespace in lines you changed, and run it again.
7. `cd <CUNIT>/backend && . <PROOF>/env.sh && <PY> manage.py makemigrations --check --dry-run --settings=config.settings.test`: "No changes detected".

Don't run the whole suite: the coordinator and CI run it.

## Commit, push and PR

1. `cd <CUNIT> && /opt/local/bin/git add <each changed file, written out>`, then `git status --porcelain`: exactly Table C's files and test_claims_frontend_copy.py, each M.
2. `cd <CUNIT> && /opt/local/bin/git commit --no-verify -F <PROOF>/commit-msg-code.txt`, with no trailer; check `git log -1 --format=%B`.
3. `cd <CUNIT> && /opt/local/bin/git diff <BASE2> HEAD | /usr/bin/grep -c -i -F -f <PROOF>/leak-patterns.txt` prints 0. It prints a count only: never print the patterns file or the lines it matches. If not 0, don't push: report it.
4. `cd <CUNIT> && /opt/local/bin/git push -u origin refactor/pass2-core-code`, then `cd <CUNIT> && gh pr create --draft --base develop --head refactor/pass2-core-code --title "<title>" --body-file <PROOF>/pr-body-code.md`.

If a push or gh pr create is refused, stop and say so: the coordinator takes it over.

## Never

- Move a read, write, lock or reopen across another; merge two conditions that differ today; change a message, a reply or a name another module imports. The only exceptions are the ones a Table C row names: core-3's shared savers (truthiness, equal to update's `is not None` once update has dropped an empty object) and cross-9's alias (its two readers follow it).
- Touch views.py lines <the DIG-667 span at BASE2>, or the blank-address guard in identifier_in.
- Edit CLAUDE.md or any file Table C doesn't list; change a test beyond the one R2 follow.
- Call Serena, run docker compose or any E2E journey, or install anything.
- Use git stash or git -C, amend a pushed commit, force-push, push to develop, main or prod, switch branches, add worktrees, mark the PR ready or merge.

## Report

Status, the commit SHA, each gate's summary line, each Table C function's and new helper's C901 score after (from `cd <CUNIT> && uvx ruff@0.8.5 check --no-cache --select C901 --config 'lint.mccabe.max-complexity=0' --output-format concise backend/apps/intake`; the scores before are under The changes), the PR URL, not_under_10, and anything refused or unexpected.
```

## Template 2: the PR body

```markdown
## What changed

<PR A: the tests it adds and what each pins; that it changes no code. PR B: the functions it simplifies and the duplication it removes; that no behavior, reply, message or order changes.>

## How it meets the rules

- R1: <tests only / code only, with the one R2 follow named>.
- <PR A> Each test passes on the unchanged code and failed under the wrong refactor it guards against: <the mutation runs, one line each>.
- <PR B> Each order a change touches, and the test that pins it: <Table C's "Keeps" and "Pinned by", per row>. Left alone on purpose: views.py's claim save (DIG-667) and identifier_in's blank-address guard.
- <PR A> Protected tests (8.3) in the files it touches, unchanged: <each, with path and line>.
- <PR B> C901 and line counts before and after, per function and new helper: <the table>.
- <PR B> `/simplify` (9.10 P3) on each file: <applied, left for a later plan, not taken: a count each, and the applied ones named>.

## Local gates

<each gate as it runs from the repository, with no cd, env file, interpreter or worktree path, and its summary line; the coordinator's local Postgres run>

## CI proof

Baseline: develop's push run <id> on <sha>, the commit this PR's run <id> merged into.

- Tests: <PR A: junit-compare matches the baseline plus exactly the <n> added cases, the <m> Postgres ones skipped in the main job and passed in the Postgres job. PR B: junit-compare matches the baseline exactly, both jobs.>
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

<ticket ids; PR B: DIG-648, partly (its intake-core lines)>

<the harness's attribution footer for pull requests; the commit message carries none>
```
