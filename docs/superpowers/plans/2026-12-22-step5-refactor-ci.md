# Step 5 Refactor, the CI Change: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Cut CI's wall time without changing what CI checks:

- run the backend suite in parallel;
- run the postgres leg as its own job;
- cancel a pull request's superseded runs;
- add the `tsc -b` check that the Heroku build runs;
- add the frontend coverage provider.

**Architecture:** Only CI configuration and two dev dependencies change. A first commit makes today's serial run keep its results as files (JUnit XML and an XML coverage report); that run is the baseline. The parallel configuration is accepted only when three runs of one commit each report the same tests with the same outcomes as the baseline, and coverage no lower. If any run differs, matrix shards replace xdist (Task 3B).

**Tech Stack:** GitHub Actions; pytest 8.3.3, pytest-django 4.9.0, pytest-cov 4.1.0 and pytest-xdist 3.9.0; vitest 4.0.18 with @vitest/coverage-v8 4.0.18; TypeScript 5.9.3; actionlint through uvx; the shared tools repo's `junit-compare`.

**Spec:** `docs/superpowers/specs/2026-12-22-step5-refactor-design.md`: section 7.1, with R1, R6, 9.1, 9.3, 9.6 to 9.9 and S1.

## Global Constraints

**What may change.**

- Files (7.1): `.github/workflows/ci.yml`, `backend/requirements/test.txt`, `frontend/package.json` and `frontend/package-lock.json` (dev dependencies only), this plan, and the design.
- No app code, no test file, no settings file and no migration (R1, R6). `backend/pyproject.toml` stays as it is: nothing here needs it.
- At most two new dev dependencies:

  - `pytest-xdist==3.9.0`, pinned like the other lines of test.txt;
  - `@vitest/coverage-v8`, locked at 4.0.18 to match vitest 4.0.18. package.json gets `^4.0.18`, as npm writes it.

  Task 3B adds none and removes xdist.

- Function stays the same (section 5): nothing a filer sees, no API reply, no printed or stored value. The 90% floor, E2E, the security scan and both lints stay as they are. The frontend test job doesn't start running coverage (7.1).

**How the tests run in CI.**

- xdist runs with `--dist load`, never with `loadfile`, `loadscope` or `worksteal`. Under `load`, each worker gets its tests in collection order, so each worker keeps pytest-django's order: plain db tests first, then transactional tests, then tests with no database.
- The postgres job runs `-m postgres` over the whole suite. That runs the same 84 tests as today and picks up a postgres-marked test added in any file. It stays one serial process, because `test_session_lock.py` waits on threads with 5-second timeouts.
- Concurrency: a pull request's newer run cancels its older one. A push to develop, main or prod is never cancelled, and never held behind another run.

**Acceptance (7.1).**

- Three consecutive attempts of one run, on one commit, each report the same test IDs and outcomes as the baseline, for the main run and the postgres job alike: passed, failed, skipped with the same reasons, and xfailed.
- Covered lines are no fewer.
- If any attempt differs at all, xdist is out and Task 3B goes in.
- The baseline and the parallel runs must be tested against the same develop. The coordinator asks the owner to hold merges into develop from Task 1's push until this PR merges. That is the owner's call, since design 9.7 keeps develop open; if develop moves, Task 4's re-baseline applies.
- A baseline or an attempt is usable when its backend jobs passed. A red job elsewhere is recorded in the ledger, and its frontend counts are left out of Task 4 Step 2's check.

**Precondition.** The coordinator has committed this plan and the design's edits before Task 1, so the worktree starts clean.

**Every shell starts with these lines.** Local runs are native: never compose and never a local E2E (section 3).

```bash
PROOF="${PROOF:-$HOME/.cache/dignifi-step5-ci-proof}"; mkdir -p "$PROOF"; R="$PROOF/runs"
JC="<the path to junit-compare the coordinator gives>"
export DJANGO_SECRET_KEY=ci-test-secret-key-not-for-production FIELD_ENCRYPTION_KEY=U9HKckkKBeT8wag2jMcOx2Cez2M2jtvNG4qxSHuYcAo= DEBUG=True
```

- `PROOF` is a fixed scratch directory outside the repository, and every result file goes there. A CI download goes to `$R/<run id>/<artifact name>/`; a folder is never reused, because `gh run download` won't overwrite a file.
- The ledger is `$PROOF/ledger.md`. It records the PR number, Task 2's commit SHA, and, for each baseline and parallel run, its id, its head SHA and develop's SHA when it was pushed.
- The exported values are the synthetic ones in ci.yml's backend test job. The worktree has no `.env`, and the settings default everything else, `config.settings.test` (SQLite) included.
- Before each local test run, read the 1-minute load (`sysctl -n vm.loadavg`). Above 10, use `-n 2` instead of `-n 4`, and vitest's `--maxWorkers=2` (9.3). Run tests under `nice -n 10`.

**Git and pre-commit.**

- Git goes through `/opt/local/bin/git`, one plain command per call.
- Each commit runs `PRE_COMMIT_HOME="$PROOF/pre-commit" uvx pre-commit run --files <its files>` first, then `git commit --no-verify`.
- No agent attribution trailer (9.6). Never force-push, never push to develop, main or prod, and never merge: the owner merges (9.7).

**The PR and Plane.**

- The PR's head is `feat/step5-refactor` and its base is `develop`. Task 1 opens it as a draft, so CI runs on every push while the paid review workflow skips it; Task 4 marks it ready.
- While the PR is ready, every push runs the paid review again (about $4 to $6 a run, design section 12). Before any push after `gh pr ready`, put the PR back to draft with `gh pr ready --undo`, and mark it ready again once, after the last push.
- In Plane, this PR is DIG-656, a child of DIG-655, and it closes DIG-651. Comments are fine; a state change waits for the owner's word.
- The repository is public: no local paths outside the repository, machine names or personal details in commits, the PR body or comments. The result files hold synthetic test data only.

## Rulings

These settle the design's section 11 calls for this batch, and the edits this plan's commit makes to the design.

- **xdist comes first.** Shards come in only as the design's fallback.
- **The postgres leg becomes its own job and keeps collecting the whole suite.** In run 50943619762 its pytest took 306.8 s: collecting and deselecting the other 15,469 tests took under 5 s, setting up the Postgres test database about 14 s, and the 84 tests the rest. Cutting the collection would save seconds; a job of its own takes all of it off the critical path. So there is no hand-kept file list and no marker-list test. The design's section 3 said the leg was "mostly spent collecting". This commit corrects that line, renames 7.1's bullet "Take the postgres leg off the critical path" and records the call in section 11.
- **The proof compares JUnit files from two commits.** `--collect-only` turns xdist off, so sorted collect-only output would compare a serial collection with itself. The JUnit files hold what each run actually ran, as its workers collected it.
  - The baseline runs on Task 1's commit, or on Task 2's or a re-baseline commit if develop moved (Task 3 Step 8, Task 4 Step 3). The parallel runs are on Task 3's commit. The two commits differ only in ci.yml, test.txt and the frontend package files.
  - Task 4 shows that the app and test code are identical and that develop didn't move between the runs.
  - This commit rewrites 7.1's proof paragraph to say so and records the call in section 11.
- **The uploads of result files stay after this PR.** The three accepted runs ran with them, and every later refactor PR can compare its outcomes with develop's from the same files.
- **The type check is a job of its own,** "Frontend Type Check", on Node 20 like the other frontend jobs. E2E doesn't wait for it.
- **E2E waits for both backend jobs and the frontend tests.**
- **This PR is built in the coordinator's worktree,** `.claude/worktrees/step5-refactor`. The external drive for agent worktrees starts with the pilot (7.2, 9.2).

## Review Focus

1. **A test silently stops running.** For example, the postgres job selects 0 tests under the wrong settings, or a shard misses a folder. Expected: every attempt's JUnit totals equal the baseline's, job by job. Task 4 Step 2 pins it.
2. **The new concurrency group cancels or queues a push to develop, main or prod.** Expected: never. Task 2 Step 5 checks the group for both events, and Task 4 Step 8 checks develop's first push run after the merge.
3. **A transactional test passes serially but fails when another test runs first on its worker.** The first transactional test on each worker meets a freshly migrated database instead of an emptied one. Expected: identical outcomes. Task 3 Steps 2 and 3 pin it locally, and Task 4's three attempts pin it in CI.
4. **Coverage is measured differently under xdist.** For example, fewer covered lines, or the 90% floor no longer checked on the combined data. Expected: lines-covered no lower, and the log line "Required test coverage of 90% reached". Task 4 Step 2 pins it.
5. **A test fails under load, or a worker runs out of memory.** `test_ocr_respects_its_budget` asserts it finishes in under 1 s around a 0.5 s budget, which four busy workers can break; a worker can also be killed for memory. Expected: identical outcomes. If not, Task 3B, and the test that changed gets its own Plane ticket. Task 4 Step 2 pins it.

---

### Task 1: The baseline (today's serial run keeps its results) and the draft PR

**Files:**

- Modify: `.github/workflows/ci.yml:77-91` (the backend test job's two pytest steps); add one step after line 91.
- Not committed: `backend/.venv`, `frontend/node_modules` and `backend/logs/` (all git-ignored).

**Interfaces:**

- Produces:

  - the CI artifact `backend-results-<run attempt>`, holding `junit.xml`, `junit-postgres.xml` and `coverage.xml`;
  - the draft PR's number and run B's id, recorded in the ledger.

- [ ] **Step 1: Install the worktree's dependencies**

```bash
uv venv backend/.venv --python 3.11
uv pip install --python backend/.venv/bin/python -r backend/requirements/test.txt
mkdir -p backend/logs
(cd frontend && npm ci)
```

`backend/logs` must exist before Django starts, because the settings open `logs/audit.log` at startup (ci.yml creates it the same way).
Expected: `backend/.venv/bin/python -m pytest --version` prints `pytest 8.3.3`, and `git status --short` prints nothing.

- [ ] **Step 2: Make both pytest steps write result files, keeping every flag they have**

The two `run:` lines become:

```
pytest --cov=apps --cov=config --cov-fail-under=90 --cov-report=term --cov-report=xml:coverage.xml --junitxml=junit.xml --tb=short -q -rs
pytest -m postgres --junitxml=junit-postgres.xml --tb=short -q -rs
```

`--cov-report=term` keeps the coverage table the log prints today: naming any other report turns the default one off. Add one comment line to the first step, in the style of its others, saying the files are kept so that runs can be compared. Then add this step after the postgres step:

<!-- prettier-ignore -->
```yaml
      - name: Upload test results
        if: always()
        uses: actions/upload-artifact@v4
        with:
          # The attempt number gives a re-run's results a name of their own.
          name: backend-results-${{ github.run_attempt }}
          path: |
            backend/junit.xml
            backend/junit-postgres.xml
            backend/coverage.xml
```

- [ ] **Step 3: Lint the workflow**

Run: `uvx --from actionlint-py actionlint .github/workflows/ci.yml`
Expected: no output, exit 0.

- [ ] **Step 4: Commit**

```bash
PRE_COMMIT_HOME="$PROOF/pre-commit" uvx pre-commit run --files .github/workflows/ci.yml
/opt/local/bin/git add .github/workflows/ci.yml
/opt/local/bin/git commit --no-verify -m "CI: keep each backend run's test results and coverage as files (DIG-656)"
```

- [ ] **Step 5: Push and open the draft PR**

```bash
/opt/local/bin/git push origin feat/step5-refactor
gh pr create --draft --base develop --head feat/step5-refactor --title "CI: run the backend tests in parallel, cancel superseded PR runs, type-check the frontend (DIG-656)" --body "Draft. The CI change of the step 5 refactor (design section 7.1, plan in docs/superpowers/plans/). The proof follows before review."
gh run list --workflow ci.yml --branch feat/step5-refactor --event pull_request --limit 1 --json databaseId,headSha
/opt/local/bin/git ls-remote origin develop
```

Record in the ledger: the PR number, run B's id and head SHA, and develop's SHA. Run B takes about 50 minutes. Task 2 runs meanwhile; Task 3 pushes only after B ends.

---

### Task 2: Concurrency, the type check and the frontend coverage provider

**Files:**

- Modify: `.github/workflows/ci.yml`: add a top-level `concurrency:` block after `on:`, and a new job after `frontend-test`.
- Modify: `frontend/package.json` and `frontend/package-lock.json`, through npm only.

**Interfaces:**

- Consumes: Task 1's ci.yml.
- Produces: the job `frontend-typecheck`, named "Frontend Type Check".

- [ ] **Step 1: Record vitest's file list before the change**

Run, in `frontend/`: `npx vitest list --filesOnly | sort > "$PROOF/vitest-files-before.txt"`
Expected: one line per test file. The design counted 111.

- [ ] **Step 2: Install the provider at vitest's exact version**

Run, in `frontend/`: `npm install --save-dev @vitest/coverage-v8@4.0.18`
Expected:

- package.json's devDependencies gain `"@vitest/coverage-v8": "^4.0.18"`;
- `npm ls vitest @vitest/coverage-v8` shows both at 4.0.18, with no `invalid` or `UNMET`;
- `git status --short` lists only the two package files.

- [ ] **Step 3: Prove the provider runs, writing its report outside the repository**

Run, in `frontend/`: `npx vitest run --coverage --coverage.reportsDirectory="$PROOF/vitest-coverage" src/utils/__tests__/formatPhone.test.ts`
Expected: exit 0, and the output includes the line `Coverage report from v8`. `git status --short` still lists only the two package files. `frontend/coverage/` isn't git-ignored, so nothing may be written there.

- [ ] **Step 4: Check that vitest's file list hasn't changed**

Run, in `frontend/`: `npx vitest list --filesOnly | sort > "$PROOF/vitest-files-after.txt"`, then `diff "$PROOF/vitest-files-before.txt" "$PROOF/vitest-files-after.txt"`
Expected: no output.

- [ ] **Step 5: Add the concurrency group after `on:` and before `env:`**

```yaml
# A pull request's newer run cancels its older one. A push gets a group of its own,
# so a push to develop, main or prod is never cancelled or held behind another run.
concurrency:
  group: ${{ github.workflow }}-${{ github.event_name == 'pull_request' && github.event.pull_request.number || github.run_id }}
  cancel-in-progress: ${{ github.event_name == 'pull_request' }}
```

Check the expression by hand for both events:

- For a `pull_request`, the group ends in the PR's number, which is never 0, and cancelling is on.
- For a `push`, it ends in `github.run_id`, which no other run has, and cancelling is off. A group no other run shares can't cancel a run or queue behind one.

- [ ] **Step 6: Add the type-check job after `frontend-test`**

Copy `frontend-lint`'s job unchanged (`runs-on`, checkout, setup-node with its npm cache, and `npm ci`), with these changes:

- the job id is `frontend-typecheck` and its name is `Frontend Type Check`;
- the last step is named `Type-check, as the Heroku build does`, with `working-directory: frontend` and `run: npx tsc -b`.

- [ ] **Step 7: The check passes, and fails on a type error**

Run, in `frontend/`: `npx tsc -b`
Expected: exit 0, no output. If it fails, stop: 7.1 puts the fixes in their own PR before the check is switched on.

Then write a probe file, `src/typecheck-probe.ts`, holding `export const probe: number = 'text';`, and run `npx tsc -b` again. Expected: a non-zero exit, naming that file. Delete the probe and run `npx tsc -b` once more. Expected: exit 0, and `git status --short` doesn't list the probe.

- [ ] **Step 8: Lint the workflow**

Run: `uvx --from actionlint-py actionlint .github/workflows/ci.yml`
Expected: no output, exit 0.

- [ ] **Step 9: Commit, without pushing**

```bash
PRE_COMMIT_HOME="$PROOF/pre-commit" uvx pre-commit run --files .github/workflows/ci.yml frontend/package.json frontend/package-lock.json
/opt/local/bin/git add .github/workflows/ci.yml frontend/package.json frontend/package-lock.json
/opt/local/bin/git commit --no-verify -m "CI: cancel a pull request's older runs, type-check the frontend, add the frontend coverage provider (DIG-651, DIG-656)"
```

Prettier leaves both package files as they are. Record this commit's SHA in the ledger: Task 3 Step 8 and Task 4 Step 3 may need it.

---

### Task 3: The backend tests in parallel, and the postgres leg as its own job

**Files:**

- Modify: `backend/requirements/test.txt` (one line).
- Modify: `.github/workflows/ci.yml`:
  - backend-test's main pytest step and its upload step;
  - its `services:` block and postgres step, which move into a new job;
  - e2e-test's `needs`.

**Interfaces:**

- Consumes: run B finished green, with its artifact `backend-results-1` (Task 1).
- Produces:

  - the artifact `backend-results-<attempt>` (junit.xml, coverage.xml) from backend-test;
  - the artifact `backend-postgres-results-<attempt>` (junit-postgres.xml) from the new job `backend-postgres`, named "Backend Postgres Tests";
  - run X1's id, recorded in the ledger.

- [ ] **Step 1: Add xdist**

Add `pytest-xdist==3.9.0` to test.txt, after the pytest-cov line. Then run `uv pip install --python backend/.venv/bin/python -r backend/requirements/test.txt`.
Expected: `uv pip show --python backend/.venv/bin/python pytest-xdist` reports version 3.9.0.

- [ ] **Step 2: Local check A: the whole suite without its slow tests, serial against parallel**

In `backend/`, after the shell's opening lines and the load check:

```bash
nice -n 10 .venv/bin/python -m pytest -m "not slow" -q --junitxml="$PROOF/local-serial.xml"
nice -n 10 .venv/bin/python -m pytest -m "not slow" -q -n 4 --dist load --junitxml="$PROOF/local-par-1.xml"
nice -n 10 .venv/bin/python -m pytest -m "not slow" -q -n 4 --dist load --junitxml="$PROOF/local-par-2.xml"
"$JC" "$PROOF/local-serial.xml" "$PROOF/local-par-1.xml" "$PROOF/local-par-2.xml"
```

Expected: `"$JC"` exits 0. In each parallel run, every worker collects the whole suite, and xdist stops the run if any two of them collect different tests.

- [ ] **Step 3: Local check B: every file with transactional tests, slow ones included, serial against parallel**

Run the same three runs and comparison as Step 2, without `-m "not slow"`, over exactly these files. Name the results `local-tx-*.xml`.

```
apps/districts/tests/test_amendment_fee.py apps/districts/tests/test_dated_tables.py
apps/districts/tests/test_district_fee_column.py apps/districts/tests/test_exemption_catalog.py
apps/districts/tests/test_fee_schedule.py apps/districts/tests/test_means_standards.py
apps/districts/tests/test_poverty.py apps/documents/tests/test_processing_outcomes.py
apps/documents/tests/test_reader_endpoints.py apps/eligibility/tests/test_migrations.py
apps/forms/tests/test_filed_before_means_test_migration.py apps/forms/tests/test_filed_on_0624_migration.py
apps/forms/tests/test_form_data_drop_migration.py apps/intake/tests/test_data_migrations.py
apps/intake/tests/test_session_lock.py
```

These files hold every test that uses a transactional database. Under xdist, a different one of them runs first on each worker and meets a freshly migrated database. Step 2's selection leaves out their slow migration walks.

Expected: exit 0.

If Step 2 or Step 3 differs, stop. Push nothing, and report the tests and their outcomes to the coordinator. A difference counts against xdist (7.1), and so leads to Task 3B, unless the coordinator shows that it comes from this machine and not from the parallel run: for example, a test that fails the same way when the serial run is repeated.

- [ ] **Step 4: Run the main step in parallel**

The step's `run:` line becomes:

```
pytest -n auto --dist load --cov=apps --cov=config --cov-fail-under=90 --cov-report=term --cov-report=xml:coverage.xml --junitxml=junit.xml --tb=short -q -rs
```

Keep its comments, and add lines saying three things:

- `-n auto` starts one worker per vCPU;
- `--dist load` hands each worker its tests in collection order, so each worker keeps pytest-django's order of plain db tests before transactional ones, whose teardown empties the migrated rows;
- the step never uses `loadfile`, `loadscope` or `worksteal`.

- [ ] **Step 5: Move the postgres leg out of backend-test**

Change backend-test first:

- Remove its `services:` block and its "Run the Postgres-only tests" step.
- Take `backend/junit-postgres.xml` out of its upload paths.
- Leave its `env:` block unchanged.

Then add the job `backend-postgres` after backend-test, named `Backend Postgres Tests`, on `ubuntu-latest`. It has:

- backend-test's `services:` and `env:` blocks, as they are today;
- the steps checkout, setup-python (with backend-test's `with:`), "Install dependencies" (`pip install -r backend/requirements/test.txt`) and "Create logs directory";
- the postgres step, moved unchanged except that its comment's "skip above" becomes "skip in Backend Tests";
- an upload step like Task 1's, with the artifact name `backend-postgres-results-${{ github.run_attempt }}` and the path `backend/junit-postgres.xml`.

The job doesn't install Tesseract: none of the 84 tests reads an image, and Task 4's comparison confirms it. It stays serial, as Global Constraints say.

Finally, change e2e-test's `needs` to `[backend-test, backend-postgres, frontend-test]`.

- [ ] **Step 6: Lint the workflow**

Run: `uvx --from actionlint-py actionlint .github/workflows/ci.yml`
Expected: no output, exit 0.

- [ ] **Step 7: Commit**

```bash
PRE_COMMIT_HOME="$PROOF/pre-commit" uvx pre-commit run --files backend/requirements/test.txt .github/workflows/ci.yml
/opt/local/bin/git add backend/requirements/test.txt .github/workflows/ci.yml
/opt/local/bin/git commit --no-verify -m "CI: run the backend tests in parallel and the postgres leg as its own job (DIG-656)"
```

- [ ] **Step 8: Push once run B has ended**

1. Run `gh run watch <B> --exit-status`. A non-zero exit means some job failed:
   - If B's backend test job failed, the baseline itself is red: stop and report.
   - If only a job outside the backend failed, record it in the ledger and go on (Global Constraints).
2. Run `/opt/local/bin/git ls-remote origin develop`.
   - If develop's SHA is the one recorded in Task 1, continue.
   - If it has moved, B is stale. Push Task 2's commit alone first, with `/opt/local/bin/git push origin <Task 2's SHA>:feat/step5-refactor`, and wait for its run to end, with its backend test job green. That run is still serial, with the postgres leg inside backend-test. So it is the new baseline B, and its three files are in `backend-results-1`, as in Task 1. Record its id, head SHA and develop's SHA.
3. Push: `/opt/local/bin/git push origin feat/step5-refactor`. Record run X1's id, its head SHA and develop's SHA, found as in Task 1 Step 5.

---

### Task 3B (only on the coordinator's word, after Task 3 or Task 4 finds a difference): shards instead of xdist

This is the design's fallback. It needs a short plan of its own, written by the coordinator, before it runs. That plan carries these decisions:

- Remove `pytest-xdist` from test.txt.
- backend-test becomes a matrix whose shards are complete by construction. Each shard names its folders. The last shard runs everything else, with one `--ignore=` for each folder the other shards name, so a new test file always lands in exactly one shard. Start with `apps/forms`, `apps/intake` and the rest, then rebalance from the baseline JUnit file's per-test times, keeping the construction.
- Each shard runs `pytest <its paths> --cov=apps --cov=config --cov-report= --junitxml=junit-<shard>.xml --tb=short -q -rs`. There is no `--cov-fail-under`, since a shard covers only part of the code.
  - The step sets `COVERAGE_FILE=coverage-<shard>.data`, with no leading dot, because upload-artifact v4 leaves out hidden files.
  - It uploads both files as `backend-<shard>-results-${{ github.run_attempt }}`.
- A job "Backend Coverage" needs the matrix. It:

  1. checks out the repository and sets up Python as backend-test does;
  2. installs test.txt and downloads the data files;
  3. runs `coverage combine` over them, then `coverage report --fail-under=90` and `coverage xml -o coverage.xml`;
  4. uploads coverage.xml as `backend-coverage-${{ github.run_attempt }}`.

  E2E's `needs` gain it.

- Task 4 then changes in three places:

  - the download names;
  - there is no xdist line to find in the log;
  - each attempt's shard JUnit files are compared as one run, which needs the toolsmith to extend `junit-compare`.

  The acceptance rule is unchanged.

---

### Task 4: The proof, the reviews and ready for review

**Interfaces:**

- Consumes: run B (Task 1, Task 3 Step 8's replacement or Step 3's re-baseline) and run X1 (Task 3, or the re-baseline's), with the artifact names above.

- [ ] **Step 1: Three attempts of run X1, each downloaded as soon as it ends**

GitHub may drop an earlier attempt's artifacts when a run is re-run, so download each attempt's files before starting the next. Repeat the following for each attempt `<n>` until three consecutive attempts count:

1. Wait: `gh run watch <X1> --exit-status`.
2. Download:

   ```bash
   gh run download <X1> -n backend-results-<n> -D "$R/<X1>/backend-results-<n>"
   gh run download <X1> -n backend-postgres-results-<n> -D "$R/<X1>/backend-postgres-results-<n>"
   ```

3. Unless three consecutive attempts now count, start the next one with `gh run rerun <X1>`. It re-runs every job; never use `--failed`, which would skip the backend jobs. Before waiting, check that `gh run view <X1> --json attempt,status` shows the new attempt number.

Download the baseline once per baseline run:

```bash
gh run download <B> -n backend-results-1 -D "$R/<B>/backend-results-1"
```

Push nothing while the attempts run: a push cancels a run in progress (Task 2).

How the attempts count:

- An attempt counts when both backend jobs pass.
- A red job outside the backend is recorded in the ledger and doesn't reset the count. If it's a flake, it gets a Plane ticket.
- A red backend job is a difference: stop, as in Step 2.
- The proof uses three consecutive counting attempts, by the numbers they actually got: `<a>`, `<b>` and `<c>` below.

- [ ] **Step 2: Compare: each command must exit 0**

With `B="$R/<B>/backend-results-1"` and `X="$R/<X1>"`:

```bash
"$JC" "$B/junit.xml" "$X/backend-results-<a>/junit.xml" "$X/backend-results-<b>/junit.xml" "$X/backend-results-<c>/junit.xml"
"$JC" "$B/junit-postgres.xml" "$X/backend-postgres-results-<a>/junit-postgres.xml" "$X/backend-postgres-results-<b>/junit-postgres.xml" "$X/backend-postgres-results-<c>/junit-postgres.xml"
"$JC" --coverage "$B/coverage.xml" "$X/backend-results-<a>/coverage.xml"
"$JC" --coverage "$B/coverage.xml" "$X/backend-results-<b>/coverage.xml"
"$JC" --coverage "$B/coverage.xml" "$X/backend-results-<c>/coverage.xml"
```

Expected:

- Every file shows the baseline's totals. At d2ca6cf8 those were 15,469 passed and 84 skipped in the main run, and 84 passed in the postgres job (run 50943619762).
- Each coverage comparison prints lines-covered no lower than the baseline's, and lines-valid equal, since the code is the same.

Then read the logs with `gh run view <id> --attempt <n> --log | grep -E 'created: [0-9]+/[0-9]+ workers|Required test coverage|Test Files +[0-9]|Tests +[0-9]+ passed'`, never as a full dump:

- each counting attempt shows xdist's `created: 4/4 workers` and `Required test coverage of 90% reached`;
- run B and each counting attempt whose Frontend Tests job passed show the same `Test Files` and `Tests` counts.

If a comparison exits 1, stop:

- save its report;
- file a Plane ticket for each test whose outcome changed;
- xdist is out (7.1), and Task 3B goes in on the coordinator's word.

- [ ] **Step 3: Show that both runs tested the same code**

Run: `/opt/local/bin/git diff --stat <B's head SHA> <X1's head SHA> -- backend/apps backend/config backend/conftest.py backend/pyproject.toml frontend/src data`
Expected: no output, and the develop SHAs recorded for B and X1 are equal.

**Re-baseline**, when develop moved after B (here, or at any point before the merge). If the PR is ready for review, put it back to draft first (Global Constraints).

1. Run `/opt/local/bin/git checkout <Task 2's SHA> -- .github/workflows/ci.yml backend/requirements/test.txt`. Commit it as "CI: the serial configuration again, for a new baseline (DIG-656)" and push.
2. Wait for its run to end, with its backend test job green. It is the new B: its three files are in `backend-results-1`, as in Task 1. Record its id, head SHA and develop's SHA, and download it as in Step 1.
3. Only after that run has ended (a push cancels a run in progress), run `/opt/local/bin/git checkout <the SHA before step 1's commit> -- .github/workflows/ci.yml backend/requirements/test.txt`. Commit it as "CI: the parallel configuration again (DIG-656)" and push. Its run is the new X1.
4. Repeat Steps 1 to 3 with the new run ids. Their downloads go to new folders, so nothing collides.

- [ ] **Step 4: Wall times**

For run B and each counting attempt of X1:

- the start and end times: `run_started_at` to `updated_at`, from `gh api repos/{owner}/{repo}/actions/runs/<id>/attempts/<n>`;
- each job's duration, from `.../attempts/<n>/jobs`.

For context, add the design's figure for the last 12 runs: 47.9 to 70.3 minutes, median 49.7 (section 3).

- [ ] **Step 5: The PR body**

Replace the draft body with `gh pr edit <n> --body-file <file>`. The new body gives:

- what changed: the five items in the Goal;
- the proof:
  - each attempt's outcome counts, job by job;
  - each coverage file's lines-covered and lines-valid;
  - the same-code check;
  - the frontend test counts;
  - vitest's unchanged file list (Task 2 Steps 1 and 4);
- the wall-time table;
- this plan's rulings, including the design's three edits;
- the CLAUDE.md lines this PR makes stale, for pass 1's docs PR (9.8). At least these, plus any other line `grep -n "CI" CLAUDE.md` finds about those jobs:
  - Quick Commands' "Full backend run, as CI runs it";
  - in "Saves lock the session", the sentence "CI runs it in the backend job against its Postgres service";
  - Infra's ci.yml line about which jobs run and what E2E waits for;
- Plane: it closes DIG-651 and DIG-656 (a child of DIG-655).

The body names no local path.

- [ ] **Step 6: The reviews (9.1)**

- A fresh Claude reviewer reads the whole diff and judges whether CI still checks everything it checked before.
- agy reviews the diff from a second model: `/opt/local/bin/git diff origin/develop...HEAD | agy-delegate --read-only --tier pro -`. The diff holds only code and synthetic data.

Fix what the reviews confirm, in new commits. A fix that changes a backend job's commands, its dependencies or the concurrency block repeats Steps 1 to 3 on the new commit.

- [ ] **Step 7: Ready for review, then hand over**

1. Run `gh pr ready <n>`, and the repo's Claude review workflow runs. Wait for it to end, then fix or answer each finding; a fix follows Step 6's rule. Before pushing a fix, put the PR back to draft, and mark it ready again after the last push (Global Constraints).
2. Confirm that every CI job is green on the PR's head SHA.
3. Compare `git ls-remote origin develop` with the ledger. If develop moved, re-baseline (Step 3) before handing over.
4. Hand over to the owner, who merges.

- [ ] **Step 8: After the merge**

- Check develop's push run: it isn't cancelled, every job is green, and "Backend Postgres Tests" and "Frontend Type Check" appear in it.
- Post the result on DIG-656.
- Ask the owner before moving DIG-651 or DIG-656 to Done.
