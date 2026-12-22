# Step 5 Refactor, the Pilot: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Take one small dead-code unit, the forms app's, through the refactor's real machinery to one merged PR, and record what that settles about worktrees, the driver, `/simplify`, dependencies and the PR path (P1 to P5).

**Architecture:** The coordinator re-checks the unit at its base commit, cuts the unit's branch and worktree on the external drive, and runs one agent through a one-agent workflow. The agent deletes the unit, runs the quick local gates, commits, pushes and opens a draft PR against develop. While CI runs, the coordinator runs the area's full tests, the `/simplify` trial and the frontend dependency trial. The proof compares the PR's CI run with develop's own run on the commit the PR's run merged into: the same tests with the same outcomes, and coverage lower by exactly the deleted statements. Three reviews follow, the owner merges, and a docs PR records what the pilot settled.

**Tech Stack:** Claude Code workflows; git worktrees; uv with Python 3.11; pytest 8.3.3 with pytest-django 4.9.0, pytest-xdist 3.9.0 and pytest-cov 4.1.0; ruff 0.8.5 and pre-commit through uvx; npm, vitest 4.0.18 and TypeScript 5.9.3; gh; agy; Serena; the shared tools repo's `junit-compare`.

**Spec:** `docs/superpowers/specs/2026-12-22-step5-refactor-design.md`: section 7.2, with sections 5, 6, 8.1 and 9, and R1 to R3.

## Global Constraints

**The unit.** The pilot PR changes exactly these six files under backend/apps/forms/, with line numbers at 28221d76:

- `admin.py`: deleted. It holds one comment.
- `services/explain_split.py`: `_fits_explain_1` (lines 32 to 34) and the two blank lines after it go.
- `tests/test_explain_split.py`: follows `_fits_explain_1` to `_fits` (R2). In the import list, `_fits_explain_1,` becomes the three lines `EXPLAIN_1,`, `TEMPLATE,` and `_fits,`, in that order, before `split_at_box,`. Lines 59, 63 and 68 call `_fits(<the same argument>, TEMPLATE, EXPLAIN_1)`. Nothing else in the file changes.
- `tests/test_form_101_schema.py`: `_boxes` (lines 613 and 614) and the two blank lines after it go.
- `tests/test_guide_layout_facts.py`: line 24, the unused import `_record_body`, goes.
- `tests/test_schedule_i_schema.py`: `YOUR_EMPLOYER_BOXES` (line 551) and `SPOUSE_EMPLOYER_BOXES` (line 572) go.

`git diff --stat` reads "6 files changed, 6 insertions(+), 17 deletions(-)". These edits were tried on copies of the six files when this plan was written: the count matched, and ruff 0.8.5 and black 24.10.0 passed with the backend's settings. No other file changes. That includes every shared file 7.2 names (CLAUDE.md, copy.ts, formText.ts, types/api.ts, api/client.ts, backend/conftest.py, apps/intake/tests/builders.py), migrations and settings.

**Function stays the same** (section 5). Every test keeps its ID, its outcome and its assertions. The R2 follow changes only the name test_explain_split.py calls; the arguments are the ones the deleted function passed.

**Placeholders.** The repository is public, so this plan, commits, PR bodies and comments name no drive, local path, machine or person. The coordinator fills these in at run time, as absolute paths, outside the repository:

- `$COORD`: the coordinator's worktree, .claude/worktrees/step5-pilot.
- `$EXT`: the folder that holds agent worktrees on the external drive the owner chose (design 9.2). Never use the owner's other external drive; if it is unclear which drive is which, ask before creating anything.
- `$UNIT`: `$EXT/pilot-forms-dead-code`, the unit's worktree. `$DEPS`: `$EXT/.deps`, shared dependency copies.
- `$TRIAL`: .claude/worktrees/simplify-trial, the `/simplify` trial's throwaway worktree (Task 5).
- `$PY`: the backend interpreter Task 2 picks.
- `$PROOF`: `$HOME/.cache/dignifi-step5-pilot-proof`. It holds the evidence, the briefs, reports, CI downloads and compare reports.
- `$JC`: the path to `junit-compare`.
- `$BASE`: the commit the unit's branch is cut from (Task 1; 28221d76 when this plan was written). `$HEAD`: the unit's head commit, and `$PR`: its PR number (Task 3).

**The leak check.** Run it on everything before it is published: a commit message, a PR title or body, the diff a push publishes. `/usr/bin/grep -n -i -F -f "$PROOF/leak-patterns.txt" <files>` must print nothing. Task 2 Step 3 writes the patterns file at run time; this plan never holds its values.

**Local runs.** Local runs are native: never compose and never a local E2E.

- Read the 1-minute load first (`sysctl -n vm.loadavg`). Above 10, use `-n 2` for pytest and `--maxWorkers=2` for vitest. Run tests under `nice -n 10`. An agent's gate 2 has its own rule (Template 1).
- The area's full run takes about 10 minutes at `-n 4`, longer than a foreground shell call may last. So the coordinator runs it in the background, and the agent runs only the quick gates.

**Git and pre-commit.**

- Git goes through `/opt/local/bin/git`, one git command per call, each prefixed by `cd <worktree> &&`. Never `git -C` on the shared checkout.
- Stage files by name. Serena keeps an untracked, unignored backend/.serena folder in `$COORD`, so a broad `git add` there would commit it.
- Before each commit: `PRE_COMMIT_HOME="$PROOF/pre-commit" uvx pre-commit run --files <each changed file that still exists>`, then `git commit --no-verify`.
- No agent attribution trailer or footer in a commit message, a squash commit's included (9.6). Never force-push or amend a pushed commit. Never push to develop, main or prod. Merge only on the owner's explicit word for that PR (9.7).

**The PR and Plane.**

- The pilot PR's head is `refactor/pilot-forms-dead-code` and its base is develop. It opens as a draft, so the paid review workflow skips it until Task 8 marks it ready. That happens once, after the last push and Task 8's develop check. Before any later push, run `gh pr ready --undo`.
- In Plane the pilot is DIG-659, a child of DIG-655. Comments are fine; a state change waits for the owner's word.

**What the owner approves with this plan.**

- The coordinator creates worktrees on the external drive and one under .claude/worktrees (Task 5), and removes them when done.
- If the agent is refused a push or `gh pr create`, the coordinator runs them from the unit's worktree.
- The coordinator marks the PR ready once and runs the reviews. Marking it ready a second time, after a fix round, needs the owner's yes, since each ready starts a paid review run.
- The docs PR (Task 9). It also names the two readings of the design the pilot relies on (Rulings), for the owner to accept or correct when he merges it.

Not approved here, so the coordinator stops and asks first: a WorktreeCreate hook or any other settings change (P1's second try), a force-push (a rebase, Task 8), each merge, and the `/batch` trial, which the owner starts by typing it (Task 4).

**Precondition.** The owner approved this plan. It is committed and pushed on feat/step5-pilot. Develop's latest push run is green (R8's spirit: the pilot starts from a green develop).

## Rulings

- **The unit, after the rerun at 28221d76.** A finder and a skeptic reran over apps/forms at the plan's base (8.1). One finder read the app; the other triaged `uvx vulture backend/apps/forms --min-confidence 60`. The skeptic confirmed four of Appendix A's forms items dead: `YOUR_EMPLOYER_BOXES`, `SPOUSE_EMPLOYER_BOXES`, `_boxes` and admin.py. It also confirmed one item Appendix A missed: the import of `_record_body` in test_guide_layout_facts.py. That import stayed under a `noqa` only because an earlier plan's import list named it (forms step 4i-iii, R-27), and no test reads that file's imports. Task 1 Step 3 runs 8.1's string-route checks again; when this plan was written they found no route to any of the six items.
- **`qualified_name` stays, as a pin** (section 6). Appendix A lists it as used only by tests. Its one use, test_widgets.py:64, checks every widget that `widget_for` matched by rectangle against the name the PDF's own /Parent chain gives. That is the only per-widget proof that the match found the right row, so the test pins live code. The docs PR moves it to Appendix A's kept pins. Cost if wrong: nothing breaks, and the function stays a while longer.
- **`_fits_explain_1` goes, as an alias** (8.1). It is a one-line wrapper that calls `_fits` with Explain1's two constants, the same call `split_explain` makes, so it is no independent oracle; the skeptic called it a weak pin. Under 8.1 an alias's test follows to the live name. test_explain_split.py therefore calls `_fits(text, TEMPLATE, EXPLAIN_1)`, with every assertion unchanged (R2). This is the pilot's one R2 follow, and it reads 8.1's alias clause to cover a one-line wrapper that only fixes its arguments. After review, the design records this reading more narrowly (8.1): a one-line wrapper that only tests call, so a production wrapper such as `fits_description` stays. Cost if wrong: if the owner reads "alias" as only a second name bound to the same object, the two hunks leave the PR and the function stays.
- **Three aliases stay out of the pilot.** The rerun also named `LINE_WIDTH` (services/sheets.py:53, an alias of `SheetSpec.line_width` that two functions in the same file read), `L25_ROW` (test_form_107_prints.py:121, read by its own file) and `D = Decimal` (test_means_cells.py:23, read by its own file). None is in Appendix A's forms list, and each needs its readers changed to the live name. Pass 1 judges them under 8.1 as written, and the docs PR adds them to Appendix A for it. Cost if wrong: none for the pilot.
- **API reply fields stay.** `GeneratedForm.pdf_file_path` is never written. The serializer's `form_type_display` and `status_display` are read by no screen. All three are in every reply, so removing them changes function (section 5), and the first is a model field (R6). Filed for a later batch as DIG-660.
- **A dead-code PR deletes dead test helpers too.** R3 names the tests of deleted code, and 8.1 also counts a test helper no test uses as dead. Deleting one changes no assertion, which is what R1 protects. This is the pilot's second reading of the design, and the docs PR adds it to R3. After review, the design keeps this reading out of a file whose purpose is a protected kind of test (8.3), whose own dead names stay as 8.1 says.
- **The driver is a workflow, with a `/batch` trial if the owner wants one.** The workflow takes the unit's brief directly and works in the worktree the coordinator made on the external drive. `/batch` differs in six ways:

  - the owner must type it;
  - its worktrees reach the external drive only through a WorktreeCreate hook, which is a settings change;
  - its workers branch from the session's local HEAD, because `worktree.baseRef` is `head` here;
  - its workers open PRs against main unless told otherwise;
  - its workers run the code-review skill unless told otherwise;
  - its planner splits work into 5 to 30 units.

  Task 4 is the optional trial, on the same unit, as a draft PR closed unmerged; Template 3 tells its worker to run no review of its own, as the workflow's agent runs none. Without the trial, section 9 records `/batch` as not tried, with these reasons, so P2 is settled on them and not on a count of fixes.

- **A fix is a new agent run.** A workflow's agent ends with its workflow, so a fix the reviews call for runs as a new one-agent workflow, with a fix brief, in the same worktree. It adds a commit, which the squash merge folds into one. P2 counts each such run as one fix. It also counts each step the coordinator takes over and each brief correction after dispatch.
- **The agent works by absolute path.** A workflow agent's shell starts in the coordinator's worktree, and `cd` doesn't carry from one command to the next (probe, 2026-12-22). So every command in the brief starts with `cd <unit worktree> &&`, and every file tool call takes an absolute path. Before and after every agent run, the coordinator records its own worktree's HEAD and status, and the repository's branches, stash and worktree list, and compares them.
- **Backend dependencies: one shared venv, if it passes.** A Django project run from its source folder needs no install of its own. So one venv on the external drive, built from develop's requirements, can serve every worktree. Task 2 checks that it imports each worktree's own code, and times a fresh venv against it; the one not picked is removed. A unit that changes the requirements gets its own venv.
- **Frontend dependencies: `npm ci` in each worktree.** tsconfig.app.json and tsconfig.node.json keep tsc's build info in node_modules/.tmp, and vitest keeps its cache in node_modules. A shared node_modules would share both between worktrees running at once. Task 6 times `npm ci` on the external drive and checks that vitest, eslint and `tsc -b` run there.
- **The proof's baseline is develop's run on the commit the PR's run merged into.** A pull request's run tests a merge of the PR into develop's tip at that time, and the run's checkout log names that tip: run 51029794176 printed `HEAD is now at <merge> Merge <PR head> into <develop commit>`. The baseline is develop's push run on that commit. If a log lacks the line, the coordinator stops rather than pick a commit by time.
- **Coverage falls by exactly the deleted statements.** Coverage measures test files too (`--cov=apps`, no omit). Develop's coverage report counts six statements in the deleted lines, and five of them run: `_boxes`'s return never runs, and admin.py and the docstring hold none. So lines-valid falls by 6 and lines-covered by 5. The exact line rate rises slightly, so junit-compare's coverage mode exits 0.
- **This plan and the pilot's record reach develop in a docs PR after the pilot merges** (Task 9). The pilot PR stays a pure deletion, shaped like a pass 1 PR. 7.2 ends the pilot when section 9 says what it settled, and pass 1 starts from develop, so the record lands before pass 1. Of 9.1's three reviews, the docs PR gets only the repo's review workflow, since it changes no code; CI runs on it as on every PR. The pilot makes no CLAUDE.md line stale, since CLAUDE.md names none of the six items.

## Review Focus

1. **The agent writes outside its worktree.** Its shell starts in the coordinator's worktree, so a command without its `cd` lands on feat/step5-pilot. Expected: after every agent run, the coordinator's HEAD and status, and the repository's branches, stash and worktree list, are as recorded before it, apart from the unit's branch and worktree moving to the agent's commit. Task 3 Steps 2 and 4 and Task 4 Step 3 check it.
2. **The PR carries more than the unit, or targets main.** A branch cut from the session's HEAD would carry this plan's commit. Expected: base develop, one commit whose parent is `$BASE`, and the six files only. Task 3 Step 6 and Task 4 Step 3 check it.
3. **Deleting admin.py breaks Django's admin autodiscovery or a system check.** Expected: nothing imports the module by name, `autodiscover_modules` re-raises only when the app has the module, and `manage.py check` prints after the deletion what it printed before. Task 1 Step 3, Task 2 Steps 5 and 7, and the brief's gate 3 check it.
4. **A deletion changes a test's ID or outcome, or coverage moves by more than the deleted statements.** Expected: junit-compare matches develop's run for the main run and the postgres job, and coverage moves by lines-valid −6 and lines-covered −5, exactly. Task 7 Step 5 checks it.
5. **Something local reaches the public repository.** Expected: the leak check prints nothing on every commit message, squash message, PR title and body, and published diff. Task 3 Steps 1 and 6, Task 4 Steps 1 and 3, Task 8 Steps 6 to 8, and Task 9 Steps 1 to 3 run it.

---

### Task 1: Re-check the unit at its base and write the evidence

**Files:** Create: `$PROOF/evidence.md`.

**Interfaces:** Produces `$BASE` and the evidence file. Task 3's PR body quotes the evidence.

- [ ] **Step 1: Find the base.** Run `mkdir -p "$PROOF"` and `cd "$COORD" && /opt/local/bin/git fetch origin`, then `cd "$COORD" && /opt/local/bin/git rev-parse origin/develop`, and record the SHA in the ledger as `$BASE`.
  - Expected: `28221d76…`.
  - If it differs, merge origin/develop into feat/step5-pilot (no rebase: the branch is pushed) and push it, so Serena reads `$BASE`'s code. Then rerun the finder and skeptic over apps/forms at `$BASE`, as the Rulings describe (8.1), and rule again on any change before going on.
- [ ] **Step 2: Word-match each name** at `$BASE`, across every tracked file, which covers 8.1's folders and more. For each of `YOUR_EMPLOYER_BOXES`, `SPOUSE_EMPLOYER_BOXES`, `_boxes`, `_record_body`, `_fits_explain_1` and `qualified_name`, run `cd "$COORD" && /opt/local/bin/git grep -n -w -e <name> "$BASE" -- . ':!docs/superpowers'`. Expected, as at 28221d76:
  - `YOUR_EMPLOYER_BOXES`: test_schedule_i_schema.py:551 only.
  - `SPOUSE_EMPLOYER_BOXES`: test_schedule_i_schema.py:572 only.
  - `_boxes`: test_form_101_schema.py:613, plus test_form_122a1_supp_schema.py and test_consumer_debts_and_paid_help.py, which define and use their own `_boxes`.
  - `_record_body`: test_guide_layout_facts.py:24, plus its live definition and uses in apps/intake/tests (test_petition_frontend_copy.py, test_affairs_frontend_copy.py, test_schedule_i_frontend_copy.py).
  - `_fits_explain_1`: explain_split.py:32, and test_explain_split.py:13, 59, 63 and 68.
  - `qualified_name`: widgets.py:84, and test_widgets.py:26 and 64.
- [ ] **Step 3: Run the string-route checks** (8.1), each at `$BASE`:
  - The search in Step 2 reads every tracked file. So it also covers the registries and tables, schema JSON, migrations, generator tools, templates, settings, urls, MSW handlers, Playwright selectors and CSS. A name built from a string could still hide, so:
  - Names looked up on a module: `cd "$COORD" && /opt/local/bin/git grep -n -E 'globals\(\)|getattr\((explain_split|module|mod|sys\.modules|importlib)|import_string|import_module|autodiscover' "$BASE" -- backend`. Expected, as at 28221d76: two `globals()` lookups in apps/intake/tests/test_completion.py (lines 869 and 883), each reading that file's own income gap sentences, and five `import_module` calls in backend/conftest.py, each loading a districts data migration. None reaches one of the six names.
  - How explain_split is reached: `cd "$COORD" && /opt/local/bin/git grep -n -w -e explain_split "$BASE" -- backend`. Expected, as at 28221d76: ten imports, each `from apps.forms.services.explain_split import` followed by the functions it uses, only test_explain_split.py's naming `_fits_explain_1`, and one comment in answer_records.py. Nothing imports the module whole, so nothing can look the function up on it.
  - The forms admin module, by path or import: `cd "$COORD" && /opt/local/bin/git grep -n -E 'apps[./]forms[./]admin|forms\.admin' "$BASE" -- . ':!docs/superpowers'`, then `cd "$COORD" && /opt/local/bin/git grep -n -E '^\s*(from \S+ )?import .*\badmin\b' "$BASE" -- backend/apps/forms`. Expected: no hit from either.
  - `cd "$COORD" && /opt/local/bin/git show "$BASE":backend/apps/forms/apps.py`. Expected: `ready()` imports only `apps.forms.checks`. `django.contrib.admin` and `apps.forms` are in base.py's `INSTALLED_APPS`, so the admin's autodiscovery is the only route to the module, and Task 2 Step 5 checks how it treats a missing one.
  - Fixtures used as parameters: the deleted names are two module constants and a plain function with no decorator, and Step 2 found no other use, so no test takes one as a parameter.
  - DRF actions, serializer fields and the copy tests' `import * as` concern names these are not.
- [ ] **Step 4: Check with Serena** (9.5).
  - Activate Serena's project at `$COORD/backend`; an earlier session may have rooted it elsewhere. Activation takes the session id from `initial_instructions`.
  - Run `find_referencing_symbols` for each of the five Python names in its own file.
  - Expected: `_fits_explain_1` in test_explain_split.py only; `qualified_name` in test_widgets.py only, which Serena reports as lines 25 and 63, since it counts from 0; the other three nowhere.
  - Serena may leave an untracked backend/.serena folder in `$COORD`. Task 3 Step 2 records the status after this step, and later checks compare against it.
- [ ] **Step 5: Find the open tickets the PR closes** (9.9).
  - In Plane, list the open work items whose text contains any of `YOUR_EMPLOYER_BOXES`, `SPOUSE_EMPLOYER_BOXES`, `_boxes`, `_record_body`, `_fits_explain_1`, `explain_split`, "forms admin" or "forms/admin". The 4j sweep's tickets are in Plane, so the search covers them.
  - Read the rollups DIG-647 and DIG-648 for any of the six items.
  - Expected: only DIG-659. When this plan was written, DIG-469 and DIG-391 also matched the search words but name no item of the unit, and neither rollup names one.
  - Any other ticket that names an item goes in the brief and the PR body.
- [ ] **Step 6: Write the evidence file**, one section per item:

  - the word-match output (Step 2);
  - the string routes checked and what each found (Step 3);
  - the Serena result (Step 4).

  For `qualified_name` and the three aliases, write the reason each stays. The file feeds Template 2's evidence section.

### Task 2: Make the unit's worktree and its backend dependencies (P1, P4)

**Files:** Create: the worktree `$UNIT` on branch `refactor/pilot-forms-dead-code`, `$DEPS/backend-venv`, `$UNIT/backend/logs/`, `$PROOF/env.sh`, `$PROOF/leak-patterns.txt`, `$PROOF/p4-backend.md` and `$PROOF/gates-at-base.txt`. Create and remove: `$UNIT/backend/.venv`.

**Interfaces:** Produces `$PY`, `$PROOF/env.sh`, the leak patterns and the gates' output at `$BASE`, which the brief, the leak check and Task 3 use.

- [ ] **Step 1: Create the worktree** from inside `$COORD`: `cd "$COORD" && /opt/local/bin/git worktree add --no-track -b refactor/pilot-forms-dead-code "$UNIT" "$BASE"`.
  - Expected: "Preparing worktree (new branch 'refactor/pilot-forms-dead-code')". Then `cd "$UNIT" && /opt/local/bin/git log -1 --format=%H` prints `$BASE`.
  - If the harness refuses it, stop and ask: P1's next try is a WorktreeCreate hook.
- [ ] **Step 2: Make the logs folder.** The test settings log to backend/logs, which a fresh checkout lacks: `mkdir -p "$UNIT/backend/logs"`.
- [ ] **Step 3: Write the env file and the leak patterns.** Both read their secret values at run time, so no plan, brief or PR body repeats them.

  - The env file:

    ```bash
    KEY=$(sed -n 's/^ *FIELD_ENCRYPTION_KEY: *//p' "$COORD/.github/workflows/ci.yml" | head -1)
    [ ${#KEY} -eq 44 ] && printf 'export DJANGO_SECRET_KEY=ci-test-secret-key-not-for-production DEBUG=True\nexport FIELD_ENCRYPTION_KEY=%s\n' "$KEY" > "$PROOF/env.sh"
    ```

  - Expected: `wc -l < "$PROOF/env.sh"` prints 2. A key that isn't 44 characters writes no file: ci.yml changed shape, so read it before going on.
  - The leak patterns, written by hand to `$PROOF/leak-patterns.txt`, one fixed string a line: the macOS volumes folder and the home folders' parent, each with its slashes; the names of both external drives; the machine's two names (`hostname -s` and the computer name); the owner's first and last names; and the synthetic key's value, read with the `sed` above.
  - Expected: `wc -l < "$PROOF/leak-patterns.txt"` prints 9.

- [ ] **Step 4: Build the shared venv and time it.** uv's cache and the venv sit on different volumes, so each uv command takes `UV_LINK_MODE=copy` on its own line.
  - `mkdir -p "$DEPS"`.
  - `cd "$COORD" && UV_LINK_MODE=copy /usr/bin/time -p uv venv --python 3.11 "$DEPS/backend-venv"`.
  - `cd "$COORD" && UV_LINK_MODE=copy /usr/bin/time -p uv pip install --python "$DEPS/backend-venv/bin/python" -r backend/requirements/test.txt`.
  - `du -sh "$DEPS/backend-venv"`.
  - Record both times and the size in `$PROOF/p4-backend.md`. Expected: Python 3.11, and the install ends without an error.
- [ ] **Step 5: Check that it runs each worktree's own code, and how admin autodiscovery treats a missing module.**
  - `cd "$UNIT/backend" && "$DEPS/backend-venv/bin/python" -c "import apps.forms; print(apps.forms.__file__)"`. Expected: a path under `$UNIT`.
  - `cd "$UNIT/backend" && "$DEPS/backend-venv/bin/python" -c "import inspect, django.utils.module_loading as m; print(inspect.getsource(m.autodiscover_modules))"`. Expected: the import error is raised again only `if module_has_submodule(app_config.module, module_to_search)`.
- [ ] **Step 6: Time a fresh venv, pick one and remove the other.**
  - Run Step 4's two uv commands with `"$UNIT/backend/.venv"` as the venv, and record the time and size.
  - Run the same smoke test with each interpreter: `cd "$UNIT/backend" && . "$PROOF/env.sh" && <interpreter> -m pytest apps/forms/tests/test_explain_split.py -q`. Expected: "64 passed" from both.
  - Pick the shared venv if Step 5 passed, since one build serves every worktree; otherwise pick the fresh one. Record the pick and the numbers, and set `$PY`.
  - Remove the one not picked: `rm -rf "$UNIT/backend/.venv"` or `rm -rf "$DEPS/backend-venv"`. Expected: `cd "$UNIT" && /opt/local/bin/git status --porcelain` prints nothing.
- [ ] **Step 7: Run the brief's gates at `$BASE`, before the agent.** No gate's output has been seen natively at this commit, and the agent should meet no surprise that isn't its driver's doing.
  - In `$UNIT`, still at `$BASE`, run Template 1's gates 1 to 5 as the brief will word them, with `$PY`, the six files for gate 5, and a 600000 ms timeout on each call. Gate 5 also builds the hook environments in `$PROOF/pre-commit`, so the agent's first run is warm.
  - Write each gate's command and summary line to `$PROOF/gates-at-base.txt`.
  - Expected: every gate passes. Gates 1 and 2 show the counts the agent's run must match, since the unit deletes no test. Gate 3 shows whether the check prints any warning today, with admin.py still there.
  - Any failure: stop and look. It belongs to develop, not to the pilot.

### Task 3: The agent deletes the unit and opens the draft PR (P1, P2, P5)

**Files:** Create: `$PROOF/brief.md` (Template 1), `$PROOF/commit-msg.txt`, `$PROOF/pr-body.md` (Template 2), `$PROOF/coord-status.txt`, `$PROOF/repo-before.txt`, `$PROOF/repo-after.txt` and `$PROOF/agent-report.json`. The agent changes the six files in `$UNIT`.

**Interfaces:**

- Consumes `$BASE`, `$PY`, `$PROOF/env.sh`, the leak patterns, the gates' output at `$BASE` and the evidence.
- Produces `$PR` and `$HEAD`.
- The agent's report schema: `status` (DONE, BLOCKED or NEEDS_CONTEXT), `commit`, `gates` (each gate's command and summary line), `pr_url`, `refused` (the steps it was refused) and `notes`.

- [ ] **Step 1: Write the three files.**
  - The brief is Template 1, with the paths, the unit, the tickets and each gate's expected summary from gates-at-base.txt filled in. It stays in `$PROOF`, never in a repository.
  - The commit message's subject is the PR's title, "Step 5 refactor pilot: delete the forms app's dead code (DIG-659)". Its body lists the deletions and says no test changes its ID, outcome or assertions. It carries no trailer.
  - The PR body is Template 2, with the evidence filled in, and its Local gates, CI proof and Reviews sections marked pending.
  - Expected: the leak check on `$PROOF/pr-body.md` and `$PROOF/commit-msg.txt` prints nothing.
- [ ] **Step 2: Record the state before the agent runs.**
  - Write `cd "$COORD" && /opt/local/bin/git rev-parse HEAD` in the ledger.
  - `cd "$COORD" && /opt/local/bin/git status --porcelain > "$PROOF/coord-status.txt"`. Expected: empty, or only the line for backend/.serena.
  - `cd "$COORD" && /opt/local/bin/git for-each-ref --format='%(refname) %(objectname)' refs/heads refs/stash > "$PROOF/repo-before.txt"`.
  - `cd "$COORD" && /opt/local/bin/git worktree list >> "$PROOF/repo-before.txt"`.
- [ ] **Step 3: Run the agent.** Run one agent through a one-agent workflow: model `sonnet`, label `pilot:forms-dead-code`, the report schema above, and a prompt that opens "Read `<brief path>` first; it is your requirements."
  - Expected: status DONE, a commit SHA, every gate passed (or gate 2 reported as not run, under its own rule) and a PR URL.
  - Save the report to `$PROOF/agent-report.json`, record the workflow's wall time, and set `$HEAD` to the commit.
- [ ] **Step 4: Compare the state** (Review Focus 1).
  - `cd "$COORD" && /opt/local/bin/git rev-parse HEAD` prints the SHA Step 2 recorded, and `cd "$COORD" && /opt/local/bin/git status --porcelain` prints what coord-status.txt holds.
  - Write the two commands of Step 2's last bullets to `$PROOF/repo-after.txt`, then `/usr/bin/diff "$PROOF/repo-before.txt" "$PROOF/repo-after.txt"`. Expected: only the unit's branch line and the unit's worktree line differ, both now naming `$HEAD`.
  - Any other difference: stop and look before anything else. A branch or stash entry another session made is not the agent's.
- [ ] **Step 5: Take over a refused step, if any.** If the report lists a refused push or `gh pr create`, the coordinator runs it from `$UNIT`, as approved:

  - `cd "$UNIT" && /opt/local/bin/git push -u origin refactor/pilot-forms-dead-code`;
  - `cd "$UNIT" && gh pr create --draft --base develop --head refactor/pilot-forms-dead-code --title "<the title>" --body-file "$PROOF/pr-body.md"`.

  Each takeover counts as a fix for P2. Any other failure gets a fix round (Rulings). Set `$PR` from the PR's URL.

- [ ] **Step 6: Check the commit and the PR** (Review Focus 2 and 5).
  - `cd "$UNIT" && /opt/local/bin/git status --porcelain` prints nothing.
  - `cd "$UNIT" && /opt/local/bin/git log --format='%H %P' "$BASE"..HEAD` prints one line whose second field is `$BASE`.
  - `cd "$UNIT" && /opt/local/bin/git diff --stat "$BASE" HEAD` reads "6 files changed, 6 insertions(+), 17 deletions(-)", over the six files.
  - `cd "$UNIT" && /opt/local/bin/git log -1 --format=%B > "$PROOF/commit-as-pushed.txt"`, then `/usr/bin/grep -c -i -E '^(co-authored-by|claude-session|signed-off-by):' "$PROOF/commit-as-pushed.txt"` prints 0, and the leak check on that file prints nothing. If either fails, stop and ask the owner: the commit is pushed, so fixing it means a force-push.
  - `gh pr view "$PR" --json baseRefName,headRefName,isDraft,commits --jq '"\(.baseRefName) \(.headRefName) \(.isDraft) \(.commits|length)"'` prints `develop refactor/pilot-forms-dead-code true 1`.
  - `gh pr view "$PR" --json title,body --jq '.title, .body' > "$PROOF/pr-as-published.txt"`, then the leak check on that file prints nothing.
- [ ] **Step 7: Start the area's full tests in the background.** Read the load first; above 10, use `-n 2`. Run `cd "$UNIT/backend" && . "$PROOF/env.sh" && nice -n 10 "$PY" -m pytest apps/forms -n 4 --dist load -q > "$PROOF/forms-area.log" 2>&1` with `run_in_background`, and record the start time.
  - Expected when it ends: 0 failed and 0 errors, and its passed and skipped counts add up to the number of apps.forms cases in develop's CI junit.xml (11,876 at 28221d76).
  - Record the summary line and the wall time in the ledger. Task 8 Step 4 waits for it.
  - If the agent reported gate 2 as not run, run gate 2 after the area's tests, in the background and with no `gtimeout`: `cd "$UNIT/backend" && . "$PROOF/env.sh" && nice -n 10 "$PY" -m pytest -m "not slow" -n 4 --dist load -q > "$PROOF/coord-gate2.log" 2>&1` with `run_in_background`, and `-n 2` above a load of 10. Expected: the summary recorded at `$BASE`. It must pass before the PR is marked ready.
- [ ] **Step 8:** Comment on DIG-659 with the PR's link.

### Task 4 (optional): The `/batch` trial (P2)

Only if the owner chose it at handover.

**Files:** Create: `$PROOF/batch-trial/brief.md`, `commit-msg.txt`, `pr-body.md`, `workflow.diff` and `trial.diff`. `/batch` creates its own worktree.

- [ ] **Step 1: Write the trial's files and hand over the instruction.**
  - The brief is Template 1 filled as for Task 3, with these differences: `<UNIT>` reads "the worktree your session started in: run `pwd` first and use that absolute path"; `<branch>` is `refactor/pilot-batch-trial`; the commit message and PR body are the two files below.
  - The commit message's subject and the PR's title start "TRIAL, will be closed:". The body says the PR is a trial of the `/batch` driver that will be closed unmerged.
  - Expected: the leak check on `commit-msg.txt` and `pr-body.md` prints nothing.
  - Record the state as Task 3 Step 2 does, then give the owner Template 3 in chat, with the paths filled in. The owner types it. If its planner asks how to verify, the answer is the brief's gates, with no E2E.
- [ ] **Step 2: Count the fixes.** While it runs, record each time the coordinator or the owner had to step in: a question, a correction or a refused step. Each one is a fix.
- [ ] **Step 3: Check its result.**
  - Compare the state as Task 3 Step 4 does, allowing the trial's branch and worktree as new lines.
  - `gh pr view <n> --json baseRefName,isDraft,commits` shows base develop, a draft and one commit; `cd "$COORD" && /opt/local/bin/git diff --stat <trial head>^ <trial head>` lists the six files.
  - The same change as the workflow's: `cd "$COORD" && /opt/local/bin/git diff "$BASE" "$HEAD" > "$PROOF/batch-trial/workflow.diff"` and `cd "$COORD" && /opt/local/bin/git diff <trial head>^ <trial head> > "$PROOF/batch-trial/trial.diff"`. Then `cd "$COORD" && /opt/local/bin/git patch-id --stable < "$PROOF/batch-trial/workflow.diff"` and the same for trial.diff print the same first field. This holds even if develop moved meanwhile. Each difference is a fix.
  - The trial's live title and body, and its commit message, pass the leak check, as Task 3 Step 6 checks the pilot's.
- [ ] **Step 4: Close it.**
  - Note the branch `/batch` made for its worktree before the worker switched away from it, from Task 4 Step 3's state comparison.
  - Remove the worktree first, since gh can't delete a branch a worktree holds: `cd "$COORD" && /opt/local/bin/git worktree remove <its path>`.
  - `cd "$COORD" && gh pr close <n> --delete-branch --comment "Trial of the /batch driver for DIG-659, closed unmerged as planned."`, which deletes the local and the remote trial branch.
  - `cd "$COORD" && /opt/local/bin/git branch -D <the branch /batch made>`.
  - Expected: `cd "$COORD" && /opt/local/bin/git worktree list` no longer shows it, `cd "$COORD" && /opt/local/bin/git ls-remote --heads origin refactor/pilot-batch-trial` prints nothing, and neither branch is listed by `cd "$COORD" && /opt/local/bin/git branch --list`.
- [ ] **Step 5: Record the comparison in the ledger:**
  - the fixes each driver needed;
  - the wall time of each;
  - where `/batch` put its worktree;
  - anything only one driver needed.

### Task 5: The `/simplify` trial (P3)

Runs while Task 3's CI run is going.

**Files:** Create, then remove: the detached worktree `$TRIAL`. Create: `$PROOF/simplify-trial.md`.

- [ ] **Step 1: Make the throwaway worktree and record what `/simplify` would diff against.**
  - `cd "$COORD" && /opt/local/bin/git worktree add --detach "$TRIAL" origin/develop`.
  - This plan assumed `/simplify` diffs against origin/HEAD. The trial found that it diffs against the branch's upstream, else local `main`, else `HEAD~1` (design 9.10, P3). Record `cd "$COORD" && /opt/local/bin/git symbolic-ref refs/remotes/origin/HEAD` (expected `refs/remotes/origin/main`) and `cd "$COORD" && /opt/local/bin/git diff --stat origin/main origin/develop`.
  - When this plan was written, main lacked six of develop's files, and explain_split.py was not one of them. So a finding about explain_split.py shows that `/simplify` read the path itself, not a diff. Record the list as it stands at run time.
- [ ] **Step 2: Switch the session into it** with EnterWorktree (path `$TRIAL`), so `/simplify` and its own agents run there.
  - Expected: `pwd` prints `$TRIAL`. If not, stop without invoking `/simplify`.
  - While the session is there, `$COORD` isn't writable, so ledger lines wait for Step 4.
- [ ] **Step 3: Invoke the simplify skill** with the target `backend/apps/forms/services/explain_split.py`. Record:
  - whether it read the whole file, reviewed only the diff from main, or reported no change to review;
  - which files it read;
  - what it changed: `cd "$TRIAL" && /opt/local/bin/git status --porcelain` and `cd "$TRIAL" && /opt/local/bin/git diff --stat`;
  - its findings, one line each.
- [ ] **Step 4: Switch back** with EnterWorktree (path `$COORD`).
  - Expected: `pwd` prints `$COORD`, and `cd "$COORD" && /opt/local/bin/git status --porcelain` prints what coord-status.txt holds.
  - Only then go on to Step 5.
- [ ] **Step 5: Remove the trial and its edits.** Run `cd "$COORD" && /opt/local/bin/git worktree remove --force "$TRIAL"`.
  - Expected: `cd "$COORD" && /opt/local/bin/git worktree list` no longer shows it. The worktree is detached, so no branch holds its edits.
- [ ] **Step 6: Write P3's answer** in `$PROOF/simplify-trial.md`:
  - "whole file" or "diff only";
  - if diff only, what 7.2 says pass 2 does instead: read whole files itself and run `/simplify` on its own diff;
  - what it diffs against when given no target.

### Task 6: Frontend dependencies on the external drive (P4)

Runs while Task 3's CI run is going, after the agent has finished.

**Files:** Create: `$UNIT/frontend/node_modules` (git-ignored, outside the PR) and `$PROOF/p4-frontend.md`.

- [ ] **Step 1: Install and measure.**
  - `cd "$UNIT/frontend" && /usr/bin/time -p npm ci`. Expected: exit 0.
  - `cd "$UNIT/frontend" && du -sh node_modules`, and `node --version`. Record all three. CI runs Node 20; a different local version is recorded, not changed, since CI's run is the proof.
- [ ] **Step 2: Check the frontend gates run there** (9.3), the load read first.
  - `cd "$UNIT/frontend" && nice -n 10 npx vitest run --maxWorkers=2 src/components/guide/`. Expected: every test passes.
  - `cd "$UNIT/frontend" && npx eslint src/components/guide/`. Expected: exit 0, no errors.
  - `cd "$UNIT/frontend" && nice -n 10 npx tsc -b`, CI's type check. Expected: exit 0.
  - `cd "$UNIT" && /opt/local/bin/git status --porcelain`. Expected: nothing; node_modules and tsc's build info are ignored.
- [ ] **Step 3: Record P4's frontend answer** in `$PROOF/p4-frontend.md`: the time, the size, the Node version, and the reason for one copy per worktree (the build info and the cache in node_modules).

### Task 7: The CI proof (P5)

**Files:** Create: `$PROOF/runs/<run id>/` with a fresh folder per artifact, and `$PROOF/compare-main.txt`, `compare-pg.txt` and `compare-cov.txt`.

**Interfaces:** Consumes `$PR` and `$HEAD`. Produces the proof numbers for Template 2.

- [ ] **Step 1: Wait for the PR's run.** Find it with `gh run list --workflow ci.yml --branch refactor/pilot-forms-dead-code --event pull_request --json databaseId,status,conclusion,headSha --limit 3`, and take the run whose `headSha` is `$HEAD`. Watch it with `gh run watch <id> --exit-status > "$PROOF/watch-<id>.out" 2>&1` in the background.
  - Expected: conclusion success, all 8 jobs: Backend Lint, Backend Tests, Backend Postgres Tests, Frontend Lint, Frontend Type Check, Frontend Tests, Security Scan and E2E Tests (Playwright).
  - On a red job, read its log before anything else.
- [ ] **Step 2: Find the commit the run merged into.**
  - `mkdir -p "$PROOF/runs/<id>"`.
  - The Backend Tests job's id: `gh run view <id> --json jobs --jq '.jobs[] | select(.name=="Backend Tests") | .databaseId'`.
  - `gh run view <id> --log --job <that job id> > "$PROOF/runs/<id>/backend-tests.log"`, then `/usr/bin/grep -m1 'HEAD is now at' "$PROOF/runs/<id>/backend-tests.log"`.
  - Expected: `HEAD is now at <merge> Merge <PR head> into <develop commit>`, where the develop commit is `$BASE` while develop hasn't moved. If the line is missing, stop and find out why; never pick the commit by time.
- [ ] **Step 3: Find develop's push run on that commit.** Run `gh run list --workflow ci.yml --branch develop --event push --json databaseId,headSha,conclusion --limit 20`, and take the run whose `headSha` is that commit. Expected: success. At 28221d76 it is run 51089474972.
- [ ] **Step 4: Download both runs' backend artifacts**, each into a fresh folder. `backend-results-<attempt>` holds junit.xml and coverage.xml; `backend-postgres-results-<attempt>` holds junit-postgres.xml. Each run's attempt is `gh run view <id> --json attempt --jq .attempt`. For example: `gh run download <id> -n backend-results-<attempt> -D "$PROOF/runs/<id>/backend-results-<attempt>"`.
- [ ] **Step 5: Compare** (Review Focus 4).
  - `"$JC" <develop's junit.xml> <the PR's junit.xml> > "$PROOF/compare-main.txt"`. Expected: exit 0, "matches the baseline".
  - The postgres job the same way, into `compare-pg.txt`. Expected: exit 0, 84 passed.
  - `"$JC" --coverage <develop's coverage.xml> <the PR's coverage.xml> > "$PROOF/compare-cov.txt"`. Expected: exit 0, lines-valid −6 and lines-covered −5. At 28221d76 that is 50,693 → 50,687 and 49,886 → 49,881.
  - Any other result is a finding, not a fix to make here.
- [ ] **Step 6: Check the frontend.** The PR run's Frontend Tests log shows the same counts as develop's run on that commit. At 28221d76: "Test Files 111 passed (111)" and "Tests 6789 passed (6789)".
- [ ] **Step 7: Record the times.** The PR run's wall time and each job's go in the ledger.

### Task 8: Three reviews, the evidence and the merge (P5)

**Files:** Modify: `$PROOF/pr-body.md`. Create: `$PROOF/review-package.diff`, `$PROOF/review-claude.md`, `$PROOF/agy-prompt.txt`, `$PROOF/unit.diff`, `$PROOF/review-agy.md` and `$PROOF/squash-msg.txt`.

- [ ] **Step 1: The fresh Claude reviewer** (9.1).
  - Make the review package from `$COORD` with the subagent-driven-development skill's `scripts/review-package`, by its absolute path: `review-package docs/superpowers/plans/2026-12-22-step5-refactor-pilot.md "$BASE" "$HEAD" "$PROOF/review-package.diff"`.
  - Dispatch one reviewer on opus. It gets the package, design sections 5, 6 and 8.1, this plan's Rulings and Review Focus, and the evidence file.
  - Its question: does any deletion change function, or does any test change what it asserts beyond R2? It cites file and line for each finding.
  - Save its answer to `$PROOF/review-claude.md`.
- [ ] **Step 2: The cross-model review.** agy takes one prompt on stdin, and run headless it can't run commands, so the instruction and the diff go in together.
  - Write `$PROOF/agy-prompt.txt`: find any change in function or in what a test asserts; list each as `file:line — issue`; answer from this prompt alone and run no commands.
  - Pick the model: `agy models` lists those offered; take the strongest and name it with `--model`, since a tier may name a model that isn't offered.
  - `cd "$UNIT" && /opt/local/bin/git diff "$BASE" "$HEAD" > "$PROOF/unit.diff"`.
  - `cat "$PROOF/agy-prompt.txt" "$PROOF/unit.diff" | agy-delegate --read-only --model "<model>" --timeout 15m --dir "$UNIT" - > "$PROOF/review-agy.md" 2>&1`.
  - Expected: its `AGY_USAGE` line says SUCCESS. Record the model that answered.
- [ ] **Step 3: Reconcile both reviews.** Check each finding against the code.
  - A Critical or Important finding gets a fix round (Rulings), which P2 counts.
  - The fix's commit gets Steps 1 and 2 on its own diff, then Task 7 runs again on the new head.
- [ ] **Step 4: Check the area's full run.** Wait for Task 3 Step 7's notification if it hasn't ended. Expected: as Task 3 Step 7 says. A failure is a finding, read before anything else.
- [ ] **Step 5: Check develop hasn't moved under the proof** (9.7).
  - `cd "$COORD" && /opt/local/bin/git fetch origin`, then `cd "$COORD" && /opt/local/bin/git rev-parse origin/develop`. If it is still the proof's develop commit, go on.
  - If not, `cd "$COORD" && /opt/local/bin/git diff --stat <the proof's develop commit> origin/develop -- backend data/forms frontend/src .github/workflows/ci.yml`, and for each of the five Python names `cd "$COORD" && /opt/local/bin/git grep -n -w -e <name> origin/develop -- backend`.
  - Rebase if any listed file is one the six files import or read, or a deleted name has a new use. Their imports reach apps/forms, apps/intake, apps/districts and apps/documents, and the tests read data/forms and frontend/src.
  - A rebase rewrites a pushed branch, so ask the owner before force-pushing it. Then run Task 7 again.
- [ ] **Step 6: Fill in the PR body.**
  - Local gates: from agent-report.json and forms-area.log, each command as it runs from the repository, with no `cd`, env file, interpreter or worktree path, and its summary line.
  - CI proof: from Task 7.
  - Reviews: the two verdicts so far.
  - Expected: the leak check on `$PROOF/pr-body.md` prints nothing. Then `gh pr edit "$PR" --body-file "$PROOF/pr-body.md"`.
- [ ] **Step 7: Mark it ready, once.**
  - `gh pr ready "$PR"`. The repo's Claude review workflow runs; read its review and reconcile it as in Step 3.
  - Add its verdict to the body, run the leak check again, and `gh pr edit "$PR" --body-file "$PROOF/pr-body.md"`.
  - A fix round after this point: `gh pr ready --undo "$PR"` before its push. Marking it ready again needs the owner's yes.
  - Expected: no Critical or Important finding left.
- [ ] **Step 8: Prepare the squash message.** GitHub's default squash text would copy the PR body, and with it the harness's footer, into develop's history.
  - Write `$PROOF/squash-msg.txt`: the commit message's body (the deletions, the R2 follow, and that no test changes its ID, outcome or assertions), with no trailer or footer.
  - Expected: the leak check on it prints nothing, and `/usr/bin/grep -c -i -E 'co-authored-by|claude-session|generated with' "$PROOF/squash-msg.txt"` prints 0.
- [ ] **Step 9: Ask the owner to merge, and merge on his word.**
  - Repeat Step 5's fetch and compare first, since develop may have moved during the reviews.
  - Ask the owner to merge, naming the PR, and wait for the answer.
  - On his explicit word: `cd "$COORD" && gh pr merge "$PR" --squash --subject "<the PR's title> (#<PR>)" --body-file "$PROOF/squash-msg.txt"`. Leave out `--delete-branch`: the unit's worktree holds the local branch, and GitHub deletes the remote one.

### Task 9: After the merge: the record (7.2)

**Files:** Modify: `docs/superpowers/specs/2026-12-22-step5-refactor-design.md` on feat/step5-pilot. Create: `$PROOF/squash-as-merged.txt`, `$PROOF/docs-pr-body.md`, `$PROOF/docs-pr.diff` and `$PROOF/docs-squash-msg.txt`.

- [ ] **Step 1: Check develop.**
  - Develop's push run on the squash commit is green (9.7). If it is red, merging stops until it is fixed.
  - `cd "$COORD" && /opt/local/bin/git fetch origin`, then `cd "$COORD" && /opt/local/bin/git log -1 --format=%B origin/develop > "$PROOF/squash-as-merged.txt"`. Expected: the subject from Task 8 Step 9 and the body from squash-msg.txt; the leak check prints nothing, and no trailer or footer is there. A difference can't be rewritten on develop, so report it to the owner.
- [ ] **Step 2: Write the record in the design** on feat/step5-pilot.
  - A new 9.10, "What the pilot settled": P1 to P5, each with what was tried, the numbers (times, sizes, fixes per driver) and the choice for the passes, naming the drive only as "the external drive".
  - R3 gains the dead-test-helper reading, and 8.1's alias clause the one-line-wrapper reading.
  - In Appendix A's forms list, the pilot's deletions are marked with the PR number, `qualified_name` moves to the kept pins, and the three aliases are added for pass 1.
  - `cd "$COORD" && /opt/local/bin/git fetch origin`. If develop has changed the design since `$BASE`, merge origin/develop into the branch; never rebase, since the branch is pushed.
  - Commit the design file by name, after pre-commit, with no trailer.
  - `cd "$COORD" && /opt/local/bin/git diff origin/develop...HEAD > "$PROOF/docs-pr.diff"`, and the leak check on it and on the commit message prints nothing. Then push; it is a fast-forward.
- [ ] **Step 3: Open the docs PR.**
  - Its body lists both files, says the pilot PR is merged, and names the two readings for the owner to accept or correct. Expected: the leak check on `$PROOF/docs-pr-body.md` prints nothing.
  - `cd "$COORD" && gh pr create --draft --base develop --head feat/step5-pilot --title "Step 5 refactor pilot: the plan and what it settled (DIG-659)" --body-file "$PROOF/docs-pr-body.md"`.
  - Once CI is green, mark it ready, read the repo's review, and ask the owner to merge.
  - On his explicit word, merge it as Task 8 Steps 8 and 9 do: a squash message in `$PROOF/docs-squash-msg.txt`, leak-checked and with no footer, and `cd "$COORD" && gh pr merge <n> --squash --subject "<its title> (#<n>)" --body-file "$PROOF/docs-squash-msg.txt"`, without `--delete-branch`, since this session's worktree holds feat/step5-pilot. Then check develop's commit message as Step 1 does.
- [ ] **Step 4: Clean up.**

  - `cd "$COORD" && /opt/local/bin/git worktree remove "$UNIT"`.
  - `cd "$COORD" && /opt/local/bin/git branch -D refactor/pilot-forms-dead-code`. GitHub deletes a merged PR's branch in this repository, so `cd "$COORD" && /opt/local/bin/git ls-remote --heads origin refactor/pilot-forms-dead-code` prints nothing.
  - `cd "$COORD" && /opt/local/bin/git fetch --prune`.

  Keep `$DEPS/backend-venv` if Task 2 picked it: pass 1 uses it. The coordinator's own worktree and its local branch stay: a session can't remove the worktree it runs in, so that waits for a session started elsewhere. Comment on DIG-659 with both PRs and the record; its state waits for the owner's word.

---

## Template 1: the unit brief

The coordinator fills each `<…>` and keeps the filled brief outside the repository. Pass 1 copies this template.

```markdown
# Unit brief: <unit> (<Plane id>)

You are one agent working one unit of the step 5 refactor (design: docs/superpowers/specs/2026-12-22-step5-refactor-design.md, sections 5, 6 and 8.1). You change only the files below, and only in your worktree.

## Where you work

- Worktree: <UNIT>, on branch <branch>, cut from develop at <BASE>.
- Your shell starts somewhere else, and `cd` does not carry from one command to the next. Start EVERY command with `cd <UNIT> && ` (or `cd <UNIT>/backend && `), and give every file tool an absolute path under <UNIT>. Never read or write another worktree or checkout.
- Git: /opt/local/bin/git only, one git command per call, after the `cd`.
- `sed` here is GNU sed: edit in place with `sed -i`, with nothing after the `-i`.
- Compare files with `/usr/bin/diff` or `/usr/bin/cmp`: a command hook rewrites a bare `diff`, and the rewritten one has reported two different files as identical.
- First: `mkdir -p <UNIT>/backend/logs`.

## The changes

<the unit's file list, each with its lines at <BASE> and what replaces them>

Nothing else changes: don't reformat, reorder or tidy anything near them.

## Tickets this unit closes

<the Plane ids, or "none">

## Gates

Give each gate's shell call a 600000 ms timeout: the default stops a call after 2 minutes. Gates 1, 3, 4 and 5 must pass before you commit, and gate 2 too unless it is not run under its own rule below. Each expected line below is what the coordinator recorded at <BASE> before you started.

A pytest run's tail can end with a library warning, and gate 2 counts about 1,600 warnings, so the summary line could be lost: gates 1 and 2 each write their output to a file and print only the exit status and the summary line. Report those two lines for each.

1. `cd <UNIT>/backend && . <PROOF>/env.sh && nice -n 10 <PY> -m pytest <each touched test file, written out> -q > <PROOF>/agent-gate1.log 2>&1; echo "exit=$?"; /usr/bin/grep -E '[0-9]+ (passed|failed|error)' <PROOF>/agent-gate1.log | tail -1`: `exit=0` and <the summary recorded at BASE>. Write the paths out: zsh doesn't split one variable holding several.
2. First read the 1-minute load (`sysctl -n vm.loadavg`). If it is above 10, don't run gate 2: report it as not run, with the load, and go on to gate 3. Otherwise run `cd <UNIT>/backend && . <PROOF>/env.sh && /opt/local/bin/gtimeout 540 nice -n 10 <PY> -m pytest -m "not slow" -n 4 --dist load -q > <PROOF>/agent-gate2.log 2>&1; echo "exit=$?"; /usr/bin/grep -E '[0-9]+ (passed|failed|error)' <PROOF>/agent-gate2.log | tail -1`: `exit=0` and <the summary recorded at BASE>, 0 failed, 0 errors. `gtimeout 540` stops it at 9 minutes, inside the call's 10. `exit=124` means it ran out of time: don't run it again; report it as not run, with the time it ran, and go on to gate 3. Gate 2 not run never stops the commit, the push or the draft PR: the coordinator runs it, and it must pass before the PR is marked ready.
3. `cd <UNIT>/backend && . <PROOF>/env.sh && <PY> manage.py check --settings=config.settings.test`: <the output recorded at BASE>.
4. `cd <UNIT> && uvx ruff@0.8.5 check backend/`: "All checks passed!".
5. `cd <UNIT> && PRE_COMMIT_HOME=<PROOF>/pre-commit uvx pre-commit run --files <each changed file that still exists>`: every hook Passed or Skipped, and no file changed.

Don't run the whole area's tests: the coordinator runs them.

## Commit, push and PR

1. `cd <UNIT> && /opt/local/bin/git add -A -- <each of the unit's paths>`, then `cd <UNIT> && /opt/local/bin/git status --porcelain`: exactly the files above (D for a deleted file, M for the rest), and nothing else.
2. `cd <UNIT> && /opt/local/bin/git commit --no-verify -F <PROOF>/commit-msg.txt`. Add no Co-Authored-By or other trailer.
3. `cd <UNIT> && /opt/local/bin/git log -1 --format=%B`: the message file's text, with no trailer. If a trailer is there, the commit isn't pushed yet, so `cd <UNIT> && /opt/local/bin/git commit --amend --no-verify -F <PROOF>/commit-msg.txt` once and check again.
4. `cd <UNIT> && /opt/local/bin/git push -u origin <branch>`.
5. `cd <UNIT> && gh pr create --draft --base develop --head <branch> --title "<title>" --body-file <PROOF>/pr-body.md`.

If a push or `gh pr create` is refused, stop there and say so in your report: the coordinator takes it over.

## Never

- Edit CLAUDE.md or any file not listed, or delete a test the list doesn't name.
- Call Serena, run docker compose or any E2E, or install anything (pip, uv or npm) into <PY>'s environment.
- Use git stash or `git -C`, amend a pushed commit, force-push, or push to develop, main or prod.
- Switch branches or add worktrees beyond what your instructions say, or touch another worktree.
- Mark the PR ready, or merge.

## Report

Status (DONE, BLOCKED or NEEDS_CONTEXT), the commit SHA, each gate's summary line, the PR URL, and anything refused or unexpected.
```

## Template 2: the PR body

```markdown
## What changed

<one paragraph: what the PR deletes, from which area, and that no function changes>

## Each deletion and its evidence (design 8.1)

<for each item: where it was; the word-match search across every tracked file, with any hits outside docs/superpowers; the string routes checked and what each found; the coordinator's Serena check>

## How the tests meet the rules

- R2: <each test that follows a deleted name, the live name it now calls, and that its assertions are unchanged; or "none">.
- R3: <the tests deleted with their code; or "none">.
- Dead test helpers deleted: <list; or "none">. No assertion changes.

## Kept, with the reason

<each item the checks found that the rules keep: pins, aliases left to a later pass, API surface>

## Local gates

<each gate as it runs from the repository, with no cd, env file, interpreter or worktree path (for example `pytest -m "not slow" -n 4 --dist load`), and its summary line; and the area's full run>

## CI proof

Baseline: develop's push run <id> on <sha>, the commit this PR's run <id> merged into.

- Tests: junit-compare matches the baseline for the main run (<n> cases) and the postgres job (<m>).
- Coverage: lines-valid <a> → <b> and lines-covered <c> → <d>: exactly the deleted statements, <list>.
- Frontend: <counts>, as on develop.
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

## Template 3: the `/batch` trial's instruction

The owner types this, after the coordinator fills in the paths in chat (never in the repository):

```text
/batch Trial of the /batch driver for the step 5 refactor pilot (DIG-659). Make ONE unit with ONE worker. The worker:
1. In its own worktree, before any edit, runs `/opt/local/bin/git fetch origin develop`, then `/opt/local/bin/git switch --no-track -c refactor/pilot-batch-trial origin/develop`.
2. Reads <PROOF>/batch-trial/brief.md and follows it: it lists the changes, the gates, the commit, push and PR commands, and what never to do.
3. Runs no E2E, and no code-review or simplify step of its own: the coordinator reviews.
4. Opens its PR as a draft with --base develop, titled as the brief says.
5. Never marks the PR ready, never merges, and never touches another worktree or branch.
```
