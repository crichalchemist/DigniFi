<!-- prettier-ignore-start -->

# Forms step 4g-i: Form 107's second record and the shared fixes Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Lay the groundwork under Form 107 lines 13–28, and fix two 4f-ii defects for lines 1–12 before any new line can copy them. No screen changes. No binding is added, and no filer-facing sentence is added. The six personas' Form 107 prints exactly as it does at `af42acb`.

- **Dates read ASCII digits only (DIG-561, Task 1).** `is_mm_dd_yyyy` matches `[0-9]`, as the browser already does. A Form 107, Form 101 or Form 122A-1Supp date written with another script's digits now prints blank and is listed as a detail. Only an API client can store such a date: the step masks keep `[0-9]`.
- **One predicate decides a counted row (DIG-560, Task 2).** `is_counted_row` is read by the printer (so slots, sheets and `check29`), by step 10's gaps and by both too-long numberings. A blank row stored through the API no longer takes a slot, makes a sheet or ticks `check29`'s Yes. A leading blank row no longer shifts a row's number in a gap sentence.
- **The record (Task 3).** `PropertyAffairsAnswers` (intake `0052`) holds lines 13–28 by line. It sits beside `FinancialAffairsAnswers`, and the two share one set of cell classes (`AFFAIRS_*_CELLS` in `models.py`).
- **The session PATCH key (Task 4).** A new session PATCH key and read, `property_affairs`, saves and reads the record. A save locks the session, reopens a completed intake, and refuses a bad body by naming its key.
- **Printing for two records (Task 5).** The `affairs.` namespace learns the 16 new lists, their computed cells and their printers: a yes/no cell, an EIN, prefixed party blocks, per-list split boxes, and line 26's status boxes. The `line <= 12` guard goes, so an unknown cell on lines 13–28 raises as it does on lines 1–12. No live schema binds any of it yet.
- **Checks and rules for two records (Task 6).** E007 checks each key against the record its line names. Lines 13–28 get their row predicates and the `affairs_line_26_no` rule. `_AFFAIRS_FIXES` takes each rule's step from the line in its name.
- **Docs (Task 7).** CLAUDE.md, the spec's "4g-i (as built)" block, the Plane items and the PR gate.

**Produces for 4g-ii** (each exact in its task's Interfaces block; 4g-ii's plan consumes these names and no others):

| Name | Where | Task |
|---|---|---|
| `is_mm_dd_yyyy(value: object) -> bool` (ASCII digits only) | `apps/forms/services/answer_records.py` | 1 |
| `is_counted_row(row: object) -> bool` | `answer_records.py` | 2 |
| `_answer_rows(session, group, count, answer="yes", tail=())` (test helper; 4g-ii's record-aware rewrite keeps `tail`) | `backend/apps/forms/tests/test_form_107_prints.py` | 2 |
| `AFFAIRS_TICK_CELLS`, `AFFAIRS_YES_NO_CELLS`, `AFFAIRS_AMOUNT_CELLS`, `AFFAIRS_DATE_CELLS`, `AFFAIRS_SHAPED_CELLS` (`frozenset[str]`), `AFFAIRS_STATUSES` (`tuple[str, ...]`) | `apps/intake/models.py`, module level | 3 |
| `PropertyAffairsAnswers` (`KEYS`, `YES_NO_KEYS`, `TICK_KEYS`, `LIST_CELLS`, the six class aliases, `TEXT_CEILING`, `SHAPED_CEILING`, `ROW_CEILING`, `get_answers()`, `merge(sent)`) | `models.py` | 3 |
| session PATCH key and read `property_affairs`; `PropertyAffairsField`; `_save_property_affairs`; `PROPERTY_AFFAIRS_READ_ONLY`; `validate_property_affairs`; `_affairs_rows(record, key, rows)`; `_affairs_cell_ok(cell, value)` | `apps/intake/serializers.py` | 4 |
| `answer_property_affairs(session, **answers) -> PropertyAffairsAnswers` | `apps/intake/tests/builders.py` | 3 |
| `AFFAIRS_LIST_CELLS` (both records' lists), `AFFAIRS_COMPUTED_CELLS`, `AFFAIRS_MONEY_CELLS`, `_TICK_CELLS`, `_YES_NO_CELLS`, `_EIN_CELLS`, `is_ein_shaped(value: object) -> bool`, `KIND_WORDS`, `_SPLIT_BOX`, `AFFAIRS_CELLS` | `answer_records.py` | 3, 5 |
| `affairs_l13_rows` … `affairs_l28_rows` (predicates), `affairs_line_26_no` (rule), `_AFFAIRS_FIXES` by line | `apps/forms/services/derivations.py` | 6 |
| `_affairs_binding_error(binding: str) -> str \| None`, checked per record | `apps/forms/schema.py` | 6 |
| `NEW_STEP_KEYS = ("last_few_years_2",)`, kept (R-38) | `answer_records.py` | unchanged |

**4g-ii follows** (`feat/forms-step4g-ii`, stacked on this branch's head once this PR's gate is green, then rebased `--onto develop` after the owner squashes this PR; G13, H10). It adds the words, `build_form_107.py` for lines 13–28, step 11's gaps, the step itself, the 11 → 12 shift (intake `0053`), the builders' default, the seed, and the splice. 4g-i leaves it:
- a record with no step, no default, no seeded row and no gap, so nothing refuses a session for want of step 11;
- lines 13–28 still printing through their carried `answer:form_107.*` bindings, which print blank (`form_107.json` and `form_107_carried.json` are untouched);
- `NEW_STEP_KEYS` still holding `last_few_years_2`, which Task 6's fixes split already emits;
- `affairs_fit` and `affairs.py` reading lines 1–12 only (`PART_1` is [ii.4a]'s);
- no `PropertyAffairs` TypeScript type (it lands in [ii.4b]; no test pins the session read's keys to `types/api.ts`, checked by grep).

**Architecture:**

- **Two records, one namespace (R-3, R-7).** `record_value` already picks the record from the line in the key (`related = "financial_affairs" if line <= 12 else "property_affairs"`). That stays. There is no merged dict. The two key sets are disjoint by line, and a test pins them disjoint.
- **One cell name, one class (R-6).** The class sets live once, at module level in `models.py`. Both records alias them as `ClassVar`s, with no mixin (a mixin would be named by `0052`'s `CreateModel` forever). The serializer's `_affairs_cell_ok` reads the shared sets. `answer_records.py` stays a leaf (no model import) and keeps its own copies, which `test_affairs_cells.py` pins equal. A twin widens in the same commit as its source (R-51).
- **The record (R-4, R-5).** It is a sibling of 4f's, not a shared path. It has its own `merge` (no debt prune, no year label), PATCH key, validator, read-only list, place in `_INTAKE_DATA` and the empty-body drop, `select_related`, lock-test row and ciphertext test. `_affairs_rows` takes the record, since it was the serializer's one single-record assumption.
- **Counted rows (R-28).** `is_counted_row` is the server's single rule. The browser's `counted()` already applies the same rule through `!isBlankPetitionRow(row)`, so no new browser predicate is written (R2-15).

**Tech Stack:** No new dependency.
- Backend: Django 5.0 + DRF, pytest-django (sqlite, plus the throwaway Postgres for the `postgres`-marked lock test).
- PDFs: pypdf 6.13 and PyMuPDF (only through the existing `split_at_box` measure).
- Frontend: React 19 + Vite + TypeScript, vitest + MSW.

**Spec:** `docs/superpowers/specs/2026-11-18-forms-step4-design.md` (cited `S:line`), as amended by its 4f-i and 4f-ii blocks (S:1214-1261). §7.4's record (S:428) and the namespace's per-line read (S:519) are the parts 4g-i builds on.

**Design:** `.superpowers/plan-4g/plan-design.md` (cited `D§n`), round 2, with breakdown B (§10, tasks [i.1]–[i.5]) as the owner chose it. The rulings `R-n` are D§7.0's. The rounds' changes `R1-n`/`R2-n` are in `.superpowers/plan-4g/plan-design-dispositions.md`. Authorities, highest first:
1. `.superpowers/plan-4g/owner-decisions.md` (`OD`, G1–G16);
2. `.superpowers/plan-4g/owner-copy.md` (`OC`, approved by G12; 4g-i ships none of its strings);
3. D's top block, "The owner's answers to §13.1": G13 (two PRs, breakdown B), G14 (outcome (1), all of it 4g-ii's), G15 (4g-ii's), and G16 (outcome (a): legends number the rows on screen, and gap sentences, Review, the forms, sheets and `check29` number counted rows; Task 2 leaves `AffairsRows.tsx` alone);
4. D and its dispositions;
5. the spec;
6. CLAUDE.md.

Every `path:line` below was re-read at `feat/forms-step4g` = develop `af42acb`. A task that lands earlier moves the lines after it, so each task re-greps its targets. The symbol named beside each cite is authoritative; a line number is "(at af42acb)" only.

**Owner words.** 4g-i ships no `OC` string and no sentence a filer reads. Two serializer 400 messages are new: `"Not a Form 107 line 13-28 answer: {key}."` and the existing `"Check the answer for {key}."`. They are API messages following 4f-i's pattern (`validate_financial_affairs`), as D§3.4 spells them, not `OC` rows. E007's new `"not a key PropertyAffairsAnswers asks"` is a startup-check message (R-8).

**Before Task 1.** The controller does three things, in this worktree (`.claude/worktrees/forms-step4b-ii`, which the job scripts default to):
1. It confirms G16's answer, (a) (D§10: Q-4 shapes Task 2).
2. It renames the branch. The worktree sits on `feat/forms-step4g` at develop `af42acb`, which holds no commit of its own. The controller runs `/opt/local/bin/git branch -m feat/forms-step4g-i`, which retires `feat/forms-step4g`.
3. It commits the two plans as the branch's first commit, as 4f did (plan commit `9365e0c`, carried by the 4f-i squash):
   - record `shasum -a 256` of both plan files;
   - `/opt/local/bin/git add docs/superpowers/plans/2026-11-29-forms-step4g-i.md docs/superpowers/plans/2026-11-29-forms-step4g-ii.md`;
   - `/opt/local/bin/git commit -m "Plan Forms 4g-i and 4g-ii"`;
   - check each `/opt/local/bin/git show HEAD:<path> | shasum -a 256` against the recorded sum. Prettier must leave the wrapped plans byte for byte. Nothing under `.superpowers/` is staged.

No task pushes, merges or switches branches.

## Global Constraints

These are verbatim. Each is expanded in the bullets after it.

- vitest runs with --maxWorkers=2
- never tsc -b
- ruff==0.8.5
- backend tests with --ds=config.settings.test
- each task's commit stages by explicit path, never .serena/, DESIGN.md, assets/, .impeccable, .claude/, .superpowers/
- no model or agent co-author trailer in commits
- 4g-i ships no new filer-facing sentence and no live binding
- every printed box blank, never 0.00 or a No the filer didn't give
- every new filer column encrypted with a ciphertext test
- known_defects.json stays []
- ASSERTED_CASES stays 2079
- intake migration 0052_property_affairs_answers, depending on 0051_shift_current_step_for_last_few_years
- E2E never runs while a gate runs
- DIG-523 (Priya's 42px target, macOS only) is a known local failure

The constraints in full:

- **The PR boundary.** 4g-i changes:
  - one new intake model, `PropertyAffairsAnswers`, and one intake migration, `0052_property_affairs_answers` (one `CreateModel`, encrypted from creation). There is no forms or districts migration;
  - `answer_records.py`, `derivations.py`, `schema.py`, `affairs_fit.py` and `apps/intake/affairs.py` for the fixes and the plumbing. No schema JSON changes: `form_107.json`, `form_107.limits.json`, `form_107_carried.json` and `step2_verification.json` are not touched;
  - in the frontend, only `affairsGaps.ts`, `affairsGapCases.json` and two test files. `AffairsRows.tsx` is untouched (G16 (a)), and so are `types/api.ts`, `copy.ts` and `formText.ts`.
- **No live binding (R1-22).** No binding or `covers` entry in `form_107.json` names an `affairs.l13_` … `affairs.l28_` key. Task 5's `test_no_form_107_binding_reads_lines_13_to_28_yet` pins this, and [ii.2b] deletes it in the commit that adds the first part 2 binding.
- **Commands** (the 4f-ii job scripts, unchanged; `J=/Users/controlroom/.claude/jobs/bb720722/tmp/4b-sdd`):
  - Backend tests with `--ds=config.settings.test`: `zsh $J/pt.sh <paths relative to backend/> --ds=config.settings.test -q` ("`pt.sh`" below). It passes no `-m`, so `slow` cases run. Name files; never run the whole suite from a task (the task gate does that). Take counts from pytest's last line through a one-line `printf` (Rule 16).
  - `zsh $J/ppt.sh <paths>` for `postgres`-marked cases.
  - `zsh $J/py.sh manage.py check --settings=config.settings.test` ("`check`") and `zsh $J/py.sh manage.py makemigrations --check --dry-run --settings=config.settings.test` ("`makemigrations --check`").
  - Frontend: `zsh $J/fe.sh npx vitest run --maxWorkers=2 <files>` (vitest runs with --maxWorkers=2); `zsh $J/fe.sh npx tsc -p tsconfig.app.json --noEmit` (never tsc -b); `zsh $J/fe.sh npx eslint <files>`; `zsh $J/fe.sh ./node_modules/.bin/prettier --write <files>`, then `--check`.
  - Lint: ruff==0.8.5. CI runs `ruff check` only. Run `ruff format --check` only on the files a task creates (the pre-existing "would be reformatted" count stays as it is). Lines are 100 columns at most.
  - **The task gate (D§11.1):** `zsh $J/gate_task.sh <full commit sha> <label> [nofe]`. It snapshots the commit with `git archive` and runs `gate.sh` on the snapshot: the backend suite with the slow tests, ruff, `check`, `makemigrations --check`, and the frontend vitest, lint and typecheck (`nofe` skips the frontend). Then it runs `gate_pg.sh`, the Postgres lock test. `nofe` is used only for Tasks 5 and 6 ([i.4a], [i.4b]). Task 4 touches no frontend file either, but it runs the full gate, because D§11.1 names only [i.4a], [i.4b] and [ii.2a] for `nofe` (Ruling 4gi-12). Labels: `4gi-t1`, `4gi-t2`, `4gi-t3a`, `4gi-t3b`, `4gi-t4a`, `4gi-t4b`, `4gi-pr`.
  - E2E: `zsh $J/e2e-one.sh <spec|all> <label>`, only in Task 7, and **never while a gate runs**. The two share the machine, and 4f-i's every red came from running them together.
- **Git.**
  - `/opt/local/bin/git`: one plain command per call, from the worktree root, on `feat/forms-step4g-i`. No push, merge or branch change.
  - Each task's commit stages by explicit path, never `.serena/`, `DESIGN.md`, `assets/`, `.impeccable`, `.claude/` or `.superpowers/`.
  - No model or agent co-author trailer in commits (Rule 14 overrides the harness's attribution reminder). A message ends with its last line about the change.
  - Never a bare `sed -i`.
  - Pre-commit runs `black`, `ruff`, `prettier`, `eslint --max-warnings=0` and `check-json`. If it reformats a file, re-stage the same paths and commit again.
- **Every commit leaves the gate green (R-51).** A set or table pinned across two copies changes with its twin in the same commit. 4g-i's pins:
  - `test_affairs_cells.py::test_the_printed_cell_table_is_the_records` (`AFFAIRS_LIST_CELLS`) and `::test_each_kind_of_cell_prints_as_the_record_stores_it` (`AFFAIRS_MONEY_CELLS`, `_TICK_CELLS`, `_DATE_CELLS`, `_STATUSES`);
  - `test_affairs_frontend_copy.py::test_the_boxes_each_detail_reads_are_the_servers` (the browser's `DATE_CELLS` and `AMOUNT_CELLS`, read by `_quoted_strings`'s `^const NAME = ` regex: they stay unexported in 4g-i);
  - `::test_the_case_file_is_what_the_server_says` and `affairsGaps.test.ts` (`affairsGapCases.json`, run on both sides);
  - `test_checks.py`'s E007 cases (`affairs.l13_answer` changes meaning in Task 6).
- **Blank, not 0.00.** No box changes for a persona. The printers Task 5 adds print a malformed amount, date, last 4 or EIN as `""`, an absent tick or yes/no as `""`, and a `"0"` amount as `"0.00"` only because the filer typed it.
- **Encryption.** `PropertyAffairsAnswers.answers` and `answered_on` are encrypted from `0052`. A ciphertext test reads the raw row (`gAAAAA…`, no plaintext name or year).
- **Tier 2 and the known defects.** No binding changes, so `ASSERTED_CASES` (`backend/apps/forms/tests/test_oracle_tier2.py:37`) stays **2079** and `known_defects.json` stays `[]`. Tier 1 and tier 3 run in every gate, and tier 3 holds the six personas' Form 107 values, so Task 2's gate proves their forms unchanged (R1-33).
- **Known local failure.** DIG-523's test fails locally and passes in CI (4c2). It is recorded in each gate's count, never fixed or skipped here (Rule 13).
- **Tests encode intent (Rule 10).** Names say the outcome. Data is synthetic only, with "Demo" names. Each test is written first and run red. A step that says a half "is a guard and passes" means that half passes on today's tree by design: it pins the twin's behavior and is not a missed failure. Any other unexpected green stops the task for the controller.
- **Root conftest.** `_today` is pinned to 2026-10-16 for every backend test. A test that needs another day patches `apps.districts.dated_tables._today`, as `test_financial_affairs_answers.py`'s `_on` does.

## Rulings carried

From D§7.0 (each is "Ruling: what — why — cost if wrong" there), by task:

- **Task 1:** R-27 (DIG-561: ASCII digits only, in its own commit, since Form 101's and the Supp's dates share the function; R2-6 adds the petition gap pins).
- **Task 2:** R-28 (DIG-560: one predicate; with G16 (a), legends number the rows on screen and gap sentences number counted rows); T3-R34 carried to `check29` (a blank row past capacity is no row: no sheet and `/no`).
- **Task 3:** R-4 (sibling record), R-6 (shared classes, no mixin, prefixed `*_state`/`*_zip` stay text cells), R-17 (line 17 has no `email` and no `payer`), R-19 (line 27's five scalar boxes, each `"yes"` or absent), R-23 (`still_have`: `"yes"`/`"no"`, absent while unanswered), R-40 (`0052`, re-numbered if 4h landed an intake migration first), R-51 (twins widen together). Carried 4f rulings: B47, 4f-R12, 4f-R13 (store as typed; hard ceilings only; 100 rows a list), which Task 3 sets as the record's ceilings.
- **Task 4:** R-4 (its own PATCH key, validator, read-only list and empty-body drop), R-5 (`_affairs_rows` takes the record), R-6 (the serializer's check reads the shared classes), R-17, R-19 and R-23 (enforced as 400s), B47, 4f-R12 and 4f-R13 (enforced).
- **Task 5:** R-3 (union pin, disjoint keys), R-9 (every list through `AFFAIRS_CELLS`; the guard goes), R-10 (new printers), R-11 (`_SPLIT_BOX`; the line 26 literal is measured, below), R-12 (`_party`), R-21 (`is_ein_shaped`), R-22 (each kind word from its own box's state), R-47 (the `:116` cleanup). Carried: 4f-R48 (an unknown cell raises, now on lines 13–28 too).
- **Task 6:** R-8 (E007 per record), R-14 (fixes by line), R-15 (the line 26 No rule), R-38 (`NEW_STEP_KEYS` kept), R-47 (`test_checks.py:1104` repointed in this commit).
- **Task 7:** D§11.3's 4g-i rows, D§11.4's 4g-i items, D§12's corrections as Ruling 4gi-8 below assigns them.

Plan rulings (new in this plan; each is also reported to the controller):

- **Ruling 4gi-1. `is_counted_row` takes `row: object`.** Signature `is_counted_row(row: object) -> bool`: True only for a `Mapping` in which some key not starting with `_` holds a `str` that is non-blank after `strip()`. D§10 wrote `row: Mapping[str, object]`. The printer sees the raw stored list, where an API-era non-object row printed as `""` until now. Taking `object` lets every caller filter with one call — why. Cost if wrong: none (it only widens what the function accepts).
- **Ruling 4gi-2. `answer_property_affairs` uses the sibling builders' pattern.** It is `getattr(session, "property_affairs", None) or PropertyAffairsAnswers(session=session)`, then `merge`, `save`, and return. D§10 said "get_or_create through session.property_affairs". The sibling pattern keeps the session a test holds pointing at the saved record, with no fresh query (`builders.py`'s note on `answer_financial_affairs`) — why. Cost if wrong: none (same row either way).
- **Ruling 4gi-3. E007 reports a key with no line, or a line outside 1–28, against `FinancialAffairsAnswers`.** `_affairs_binding_error` takes `PropertyAffairsAnswers` only for lines 13–28. Any other key keeps today's `"not a key FinancialAffairsAnswers asks"`, so existing cases such as `affairs.l6_nmae` read as they do now — why. Cost if wrong: a startup message naming the other record for a malformed key.
- **Ruling 4gi-4. The line 26 test title is "Northside Demo Community Credit Union v. Demo Filer"** (R1-11, measured by the plan writer with `split_at_box` at `af42acb`). At `Case title1 9a` it splits as `('Northside Demo Community Credit', 'Union v. Demo Filer')`. At `Case title1 26` it splits as `('Northside Demo Community Credit Union', 'v. Demo Filer')`. The two differ, so the test can't pass vacuously. Line 19's trust is "Demo Family Irrevocable Living Trust of Demo Filer, dated 2019", which splits at `Name of trust1 19` as `('Demo Family Irrevocable Living Trust', 'of Demo Filer, dated 2019')`. Each test asserts its precondition first — why. Cost if wrong: the test fails at its precondition (loud), never passes on a wrong split.
- **Ruling 4gi-5. Task 2's too-long name is "Demo Kettleby Family Holdings Limited Liability Company"** (55 characters, over `l7_rows.name`'s cap of 50). Line 7 asks about insiders, and a business the filer's family controls is one; a credit union is not — why. Cost if wrong: none (any name over the cap works).
- **Ruling 4gi-6. `_kinds` and `_paid_for` share one composer.** `_ticked_words(words: dict[str, str]) -> Callable[[dict], str]` is extracted from `_paid_for`'s body. `_paid_for = _ticked_words(PAID_FOR_WORDS)` and `_kinds = _ticked_words(KIND_WORDS)`. The behavior is preserved, and the existing paid-for tests are its guard. D§4.2 says line 20's kinds compose "as `_paid_for` does". A copy of its seven lines would be a second place to drift (Rule 3) — why. Cost if wrong: one function to inline again.
- **Ruling 4gi-7. The derived-rule and predicate tests go in `test_affairs_cells.py`.** D§10 names "test_derivations (the affairs rules module's test)". `test_affairs_cells.py` is where the affairs predicates are tested today (`test_a_lines_rows_print_only_under_its_yes`); `test_derivations.py` holds none of them — why. Cost if wrong: a file move.
- **Ruling 4gi-8. 4g-i's spec block records R-7 (S:519) and S:428, and goes under its own heading.** D§7.0's R-7 names [ii.8] for the S:519 correction, but D§10 [i.5] lists it in 4g-i's block. §10 is the binding breakdown (G13), and 4g-i is the PR that builds the record, so the block records S:519 and S:428's key list. 4g-ii's block doesn't repeat them. D§10 [i.5] says "after the 4f-ii block (S:1257), before '### Counsel'", but that would split 4f-ii's block from its own Counsel subsection (S:1259-1261). So the block goes under its own `## Spec amendment, 4g-i (as built)` heading, after S:1261 and before the closing marker, as the 4f-i block did — why. Cost if wrong: a moved paragraph.
- **Ruling 4gi-9. `FinancialAffairsAnswers` aliases five class sets, `PropertyAffairsAnswers` six.** D§3.2 lists five for the 4f record (`TICK_CELLS`, `STATUSES`, `AMOUNT_CELLS`, `DATE_CELLS`, `SHAPED_CELLS`). No line 1–12 list holds `still_have`, so the 4f record gains no `YES_NO_CELLS` (Rule 5) — why. Cost if wrong: one alias to add when a part 1 list gains a yes/no cell.
- **Ruling 4gi-10. `AFFAIRS_STATUSES` stays a tuple.** `test_affairs_cells.py` compares `_STATUSES == …STATUSES`, and both are tuples today. A frozenset on one side would fail the pin — why. Cost if wrong: none.
- **Ruling 4gi-11. Task 6 proves E007's change with a unit test, not with `test_checks.py:958`.** `:958`'s parametrize already lists `affairs.l13_answer`, but that test only asserts that no "unknown binding namespace" error is raised, so it proves nothing about E007. Task 6 adds `test_a_part_2_key_its_record_holds_passes_the_affairs_check`, which calls `_affairs_binding_error` directly and fails today (it returns "not a key FinancialAffairsAnswers asks" for `affairs.l13_answer`). `:958` stays as it is — why. Cost if wrong: none.
- **Ruling 4gi-12. D§10's [i.3] is built as two tasks, each with its own commit and gate** (round 1 review, R1-i-1: the single [i.3] brief came to 30 KB, the largest in either plan).
  - **Task 3, the record:** the shared sets and their three twins, `PropertyAffairsAnswers`, `0052`, the builder, the record's own tests and its ciphertext test.
  - **Task 4, the session PATCH key:** the serializer, the view, the lock row, and every PATCH and read test.
  - **The cut.** It falls at the model/API seam, not between a read path and a write path. `merge` belongs to the model, and the builder needs it. Every cross-copy pin the shared sets touch changes inside Task 3, so neither commit opens a red window (R-51).
  - **Task 3 touches no serializer.** Today's `_affairs_cell_ok` and `_AFFAIRS_CHOICE_CELLS` read the 4f record's class sets. Those sets widen through Task 3's aliases, and no line 1–12 list holds a new name, so no 400 changes (R2-17).
  - **Two tests move to Task 3.** D§10 names `test_a_null_removes_an_answer` and `test_answered_on_moves_only_when_answers_change` among the PATCH tests. They move to Task 3 and go through the builder, because their rule is `merge`'s. Task 4 still pins a null removal through the PATCH (`test_a_connection_box_takes_only_yes`) and a stamp through the PATCH (`test_a_part_2_answer_saves_and_reads_back`, `test_each_record_stamps_only_its_own_answered_on`).
  - **Task 4 runs the full gate**, though it touches no frontend file, because D§11.1 names only [i.4a], [i.4b] and [ii.2a] for `nofe`.
  - **Labels.** The labels `4gi-t3a`/`4gi-t3b` and the headings' "(i.3, the record)"/"(i.3, the session PATCH)" keep D§10's id. No name or signature changes.
  - Cost if wrong: one more commit and gate.

## Review Focus

D§8's five input classes, the parts 4g-i owns. Each has its test in the owning task, written first and red on today's tree, except where a step names a guard.

1. **Rows that hold nothing, stored by an API client** (DIG-560, R-28). Inputs: `{"name": "   "}` past a group's capacity; a leading blank row above a real one; a row holding only a tick or only a picked `debt_id`; a row holding only `_key`.
   - Task 2: `test_form_107_prints.py::test_a_blank_row_stored_past_the_boxes_makes_no_sheet` (every Part 1 group, capacity read from the schema; no `sheet` part and `check29` `/no`; R1-7), `::test_a_leading_blank_row_shifts_no_sheet_number` (R2-20), `test_answer_records.py::test_a_leading_blank_row_never_takes_a_slot`, `::test_a_tick_only_row_and_a_picked_only_row_count`, three cases in `affairsGapCases.json`, run on both sides (a leading whitespace-only row, a `_key`-only row and a tick-only row; a picked-only row only in the paired unit tests, since the server's case runner prunes its id), and `LastFewYears1Step.test.tsx` "numbers a gap by counted rows and a legend by the rows on screen".
2. **Values stored as typed that the form can't print** (B47, R-9, R-21, R-27). Inputs: `"13/40/2026"`, `"01/02/٢٠٢٦"`, `"12.345"`, `"١٢٫٥"`, an EIN `"12-345678"`, `"ab123456789"`, `"123-45-6789"`, `"12 3456789"`, `"١٢-٣٤٥٦٧٨٩"`.
   - Task 1: `test_answer_records.py::test_a_date_written_in_another_scripts_digits_prints_blank`, `::test_a_petition_case_date_in_another_scripts_digits_prints_blank`, `test_petition_gaps.py::test_a_case_or_service_date_in_another_scripts_digits_is_a_detail`, and the case-file case.
   - Task 5: `test_answer_records.py::test_every_malformed_part_2_date_or_amount_prints_blank` (every date and amount cell of `PropertyAffairsAnswers.LIST_CELLS`, each with an ASCII-malformed and a non-ASCII-digit value; R1-12), `::test_an_ein_prints_only_when_ein_shaped`.
3. **Choices a box can't take** (R-15, R-19, R-23). Inputs: `still_have` `"maybe"`, `l27_llc` `"no"`, a status `"open"`.
   - Task 4: `test_property_affairs_answers.py::test_still_have_takes_only_yes_or_no`, `::test_a_connection_box_takes_only_yes` (each a 400 naming the key, never the value).
   - Task 5: `test_answer_records.py::test_line_26_status_ticks_only_its_own_box`, `::test_still_have_prints_only_a_given_answer`; `test_line_20_kinds_print_in_the_forms_words`, and `test_line_20s_kind_words_are_the_forms_own` (each kind word read from its own box's export state, Savings' and Brokerage's `no` included; R-22).
4. **Text split across two boxes** (R-11). Inputs: a line 26 title whose split differs between line 9's box and line 26's; line 19's trust, longer than its first box.
   - Task 5: `test_answer_records.py::test_line_26_title_splits_at_line_26s_box_not_line_9s`, `::test_line_19_trust_splits_at_its_own_first_box` (each asserting its precondition first).
5. **Saves across the two records** (R-4). Inputs: a part 1 key in a part 2 body and the reverse; an echo-only body; a session with no part 2 record; a part 2 save after line 4's year label is stamped.
   - Task 4: `test_property_affairs_answers.py::test_a_part_1_key_sent_with_part_2_is_refused`, `::test_an_echoed_answered_on_alone_saves_nothing_and_reopens_nothing`, `::test_a_session_with_no_part_2_record_reads_unanswered`, `::test_each_record_stamps_only_its_own_answered_on` (R1-13, with `l4_year` left alone by a part 2 save, R2-21).

---

### Task 1: Dates read ASCII digits only (i.1)

DIG-561. Python's `\d` matches every script's digits, and `strptime`'s `%Y` takes them, so `is_mm_dd_yyyy("01/02/٢٠٢٦")` is True today. The browser's `/^(\d{2})\/(\d{2})\/(\d{4})$/` (`affairsGaps.ts` `isMmDdYyyy`, no `u` flag) is ASCII only, so the two sides disagree. After this task, the server reads `[0-9]` only. The commit is its own, because Form 101's case dates and the Supp's service dates share the function (R-27, R2-6).

Rulings carried: R-27, R2-6. No `OC` string ships.

**Files:**
- Modify:
  - `backend/apps/forms/services/answer_records.py`: `is_mm_dd_yyyy` (`:152-159` at af42acb), its pattern and docstring;
  - `frontend/src/components/wizard/steps/affairs/affairsGapCases.json`: one case appended;
  - `backend/apps/forms/tests/test_answer_records.py`: two tests;
  - `backend/apps/intake/tests/test_petition_gaps.py`: one test, after `test_a_date_that_isnt_mm_dd_yyyy_is_a_detail_under_its_category_only` (its helpers `_debts` and `CALLED` are defined above it).
- Read, not changed: `backend/apps/intake/petition.py` (`_bad_date` `:203-204`, `DETAIL_PRIOR_DATE` `:247`, `DETAIL_PENDING_DATE` `:255`, the duty dates `:376-382` at af42acb, all calling `is_mm_dd_yyyy`); `frontend/src/components/wizard/steps/petition/masks.ts` (`mmDdYyyy` keeps `[0-9]`); `affairsGaps.ts` (`isMmDdYyyy`, already ASCII: no change).

**Interfaces:**
- Consumes: nothing new.
- Produces (signature unchanged, acceptance narrower): `is_mm_dd_yyyy(value: object) -> bool` in `apps.forms.services.answer_records`. It is True only for a `str` that matches `[0-9]{2}/[0-9]{2}/[0-9]{4}` whole and is a real date by `datetime.strptime(value, "%m/%d/%Y")`. Every caller keeps its behavior for ASCII dates: Form 107's printers and gaps, Form 101's `prior_cases`/`pending_cases` dates and the Supp's `duty_released_on`/`duty_ended_on` (printing and gaps). 4g-ii's part 2 printers and gaps read it as it is.
- Pin: `is_mm_dd_yyyy` (server) == `isMmDdYyyy` (browser) by `affairsGapCases.json`, run by `test_affairs_frontend_copy.py::test_the_case_file_is_what_the_server_says` and `affairsGaps.test.ts`.

- [ ] **Step 0: Check for drift.** Run `makemigrations --check` on the untouched tree. Expected: "No changes detected". Run `/usr/bin/grep -n "def is_mm_dd_yyyy" -A8 backend/apps/forms/services/answer_records.py`. Expected: the pattern `r"\d{2}/\d{2}/\d{4}"`. Otherwise stop and report.
- [ ] **Step 1: Write the failing tests.**
  - In `test_answer_records.py`, import `is_mm_dd_yyyy` beside `record_value`, and use the file's `_stub(record, answers)`:

    ```python
    def test_a_date_written_in_another_scripts_digits_prints_blank():
        # DIG-561: the sworn form prints a date only as the browser accepts it, MM/DD/YYYY in
        # ASCII digits; the typed value stays stored, and the gaps name it.
        assert is_mm_dd_yyyy("01/02/2026") is True
        assert is_mm_dd_yyyy("01/02/٢٠٢٦") is False
        stub = _stub(
            "financial_affairs", {"l2_rows": [{"street": "1 Demo Way", "from": "01/02/٢٠٢٦"}]}
        )
        assert record_value(stub, "affairs.l2_rows[].from") == [""]


    def test_a_petition_case_date_in_another_scripts_digits_prints_blank():
        # Form 101 shares the function: an earlier case's date and a Supp service date
        # written so print blank too, as a date the form can't read does today (PF2-2, 4d-R9).
        rows = _stub(
            "petition_answers", {"prior_cases": [{"district": "Demo", "filed_on": "01/02/٢٠٢٦"}]}
        )
        assert record_value(rows, "petition.prior_cases[].filed_on") == [""]
        dated = _stub("petition_answers", {"duty_released_on": "01/02/٢٠٢٦"})
        assert record_value(dated, "petition.duty_released_on") == ""
    ```
  - In `test_petition_gaps.py`, import nothing new (`DETAIL_PRIOR_DATE`, `DETAIL_PENDING_DATE`, `DETAIL_DUTY_RELEASED` and `DETAIL_DUTY_ENDED` are imported there today; re-grep, and add any that is missing to the existing import). The duty dates show only under their own category's whole chain (`text_shows`: line 16 consumer, line 2 settled, Reservist Yes, called to duty Yes, then category `"2"` for the released date and `"4"` for the ended date), which `CALLED` and `_debts` already set up:

    ```python
    @pytest.mark.parametrize("typed,shown", [("01/02/٢٠٢٦", True), ("01/02/2026", False)])
    def test_a_case_or_service_date_in_another_scripts_digits_is_a_detail(filer, typed, shown):
        # DIG-561 (R2-6): a date the forms now print blank is named, never a 422 or a 500.
        _, session = filer
        base = {**NO, "venue_choice": "lived_here"}
        prior = {**base, "prior_bankruptcy_answer": "yes",
                 "prior_cases": [{"district": "Demo", "filed_on": typed}]}
        pending = {**base, "pending_case_answer": "yes",
                   "pending_cases": [{"debtor": "Demo Partner", "filed_on": typed}]}
        assert [(k, t) for _, k, t in _gaps(session, prior)] == (
            [("detail", DETAIL_PRIOR_DATE)] if shown else []
        )
        assert [(k, t) for _, k, t in _gaps(session, pending)] == (
            [("detail", DETAIL_PENDING_DATE)] if shown else []
        )
        assert _debts(session, **CALLED, duty_category="2", duty_released_on=typed) == (
            [("detail", DETAIL_DUTY_RELEASED)] if shown else []
        )
        assert _debts(session, **CALLED, duty_category="4", duty_ended_on=typed) == (
            [("detail", DETAIL_DUTY_ENDED)] if shown else []
        )
    ```

    (Black reflows the two dict literals; that is fine.)
  - In `affairsGapCases.json`, append this case (the six other lines No, line 6 with its branch, as the file's "every line answered No" cases write them):

    ```json
    {
      "name": "a date written with another script's digits is a date detail (DIG-561: ASCII digits only, on both sides)",
      "debt_nature": "consumer",
      "answers": {
        "l2_answer": "yes",
        "l2_rows": [
          {
            "street": "1 Demo Way",
            "city": "Chicago",
            "state": "IL",
            "zip": "60601",
            "from": "01/02/٢٠٢٦",
            "to": "03/04/2026"
          }
        ],
        "l4_answer": "no",
        "l5_answer": "no",
        "l6_answer": "no",
        "l6_branch": "consumer",
        "l7_answer": "no",
        "l8_answer": "no",
        "l9_answer": "no",
        "l10_answer": "no",
        "l11_answer": "no",
        "l12_answer": "no"
      },
      "gaps": [
        {
          "message": "A date is written as MM/DD/YYYY. Check the dates on line 2.",
          "kind": "detail"
        }
      ]
    }
    ```
- [ ] **Step 2: Run them red.**
  - `pt.sh apps/forms/tests/test_answer_records.py apps/intake/tests/test_petition_gaps.py apps/intake/tests/test_affairs_frontend_copy.py --ds=config.settings.test -q`. Expected failures:
    - `test_a_date_written_in_another_scripts_digits_prints_blank` (`is_mm_dd_yyyy` returns True);
    - `test_a_petition_case_date_in_another_scripts_digits_prints_blank`;
    - `test_a_case_or_service_date_in_another_scripts_digits_is_a_detail[01/02/٢٠٢٦-True]` (no detail is listed). The `[01/02/2026-False]` half is a guard and passes;
    - `test_the_case_file_is_what_the_server_says` (the new case: the server lists no gap).
  - `fe.sh npx vitest run --maxWorkers=2 src/components/wizard/steps/affairs/__tests__/affairsGaps.test.ts`. Expected: **passes**. The browser half of the case is a guard: JavaScript's `\d` is ASCII already, and the case pins the server to it.
- [ ] **Step 3: Implement.** In `is_mm_dd_yyyy`, replace `r"\d{2}/\d{2}/\d{4}"` with `r"[0-9]{2}/[0-9]{2}/[0-9]{4}"`. Add one docstring sentence: "ASCII digits only, as the browser reads a date: Python's `\d` and `strptime`'s `%Y` also take other scripts' digits, which the form would print (DIG-561)." Nothing else changes.
- [ ] **Step 4: Run them green.** Run the same three backend files and the vitest file; all pass. Then run `pt.sh apps/forms/tests/test_affairs_cells.py apps/intake/tests/test_affairs_gaps.py apps/intake/tests/test_petition_answers.py --ds=config.settings.test -q` (the other readers of the function), with no failure.
- [ ] **Step 5: Format and lint.** Run `ruff check` on the two Python test files and `answer_records.py`, and prettier `--write` then `--check` on `affairsGapCases.json`.
- [ ] **Step 6: Commit.**
  - `/opt/local/bin/git add backend/apps/forms/services/answer_records.py backend/apps/forms/tests/test_answer_records.py backend/apps/intake/tests/test_petition_gaps.py frontend/src/components/wizard/steps/affairs/affairsGapCases.json`
  - `/opt/local/bin/git commit -m "Read only ASCII digits in an MM/DD/YYYY date (DIG-561)"`
- [ ] **Step 7: Gate.** `zsh $J/gate_task.sh <the commit's full sha> 4gi-t1`. Report passed, failed, skipped and xfail for backend and frontend through a one-line `printf`, and name DIG-523 as the known local failure.

---

### Task 2: One predicate decides a counted row (i.2)

DIG-560 (4f-ii's T4-BLANK-ROW residual, S:1255). Today the printer prints every stored row, blank ones included (`record_value`, `answer_records.py:530-534`). So an API-stored all-blank row past a group's capacity prints a sheet of empty numbered rows and ticks `check29` Yes. The server numbers too-long rows by stored place (`affairs.py:408`, `affairs_fit.py:128`), and the browser by held index (`affairsGaps.ts` `tooLongDetails`). So a leading blank row shifts every row number in a gap sentence. After this task, one rule decides a counted row everywhere: printing, sheets, `check29`, step 10's details, and both too-long numberings. With G16 (a), the step's row legends keep numbering the rows on screen, and `AffairsRows.tsx` is untouched.

Rulings carried: R-28, G10, G16 (a), T3-R34 → `check29`. No `OC` string ships.

**Files:**
- Modify:
  - `backend/apps/forms/services/answer_records.py`: `is_counted_row` beside `is_last_4` (`:182-183`); `record_value`'s printed-rows branch (`:527-534`) keeps only counted rows; `from collections.abc import Callable, Mapping` (Mapping is new);
  - `backend/apps/intake/affairs.py`: `_counted` (`:266-270`) reads `is_counted_row` (import it with the module's other `answer_records` names, `:29-35`); `affairs_step_gaps`' too-long loop (`:405-422`) enumerates counted rows. The swap changes no API-stored row: today's `_counted` differs only on a `_`-prefixed cell, which the session PATCH's `_affairs_rows` drops (`_key`) or refuses. Only the test builder (`merge` keeps every cell) stores a `_key`-only row, which is how the shared case below reaches it;
  - `backend/apps/forms/services/affairs_fit.py`: `too_long` (`:126-128`) enumerates counted rows (import `is_counted_row` beside `AFFAIRS_CELLS`, `:22`);
  - `frontend/src/components/wizard/steps/affairs/affairsGaps.ts`: `tooLongDetails` (`:414-439`) enumerates `counted(answers[list])`;
  - `frontend/src/components/wizard/steps/affairs/affairsGapCases.json`: three cases appended, each a leading row above a real row with an over-cap name: whitespace only, `_key` only, a tick only;
  - tests: `backend/apps/forms/tests/test_form_107_prints.py` (its `_answer_rows` gains `tail`, below), `backend/apps/forms/tests/test_answer_records.py`, `frontend/src/components/wizard/steps/affairs/__tests__/affairsGaps.test.ts`, `frontend/src/components/wizard/steps/__tests__/LastFewYears1Step.test.tsx`.
- Frozen: `frontend/src/components/wizard/steps/affairs/AffairsRows.tsx` (G16 (a)); `frontend/src/components/wizard/steps/petition/petitionGaps.ts` (`isBlankPetitionRow` already is the rule: a row whose every entry has a `_` key, a non-string value, or a value blank after `trim()`).

**Interfaces:**
- Consumes: `isBlankPetitionRow(row: object): boolean` (`petitionGaps.ts`), through the existing `counted()`.
- Produces, in `apps.forms.services.answer_records`:
  - `is_counted_row(row: object) -> bool` (Ruling 4gi-1): True exactly when `row` is a `Mapping` and some key not starting with `"_"` holds a `str` that is non-blank after `strip()`. A row holding only a tick (`{"car": "yes"}`) or only a picked id (`{"debt_id": "5"}`) counts. A row holding only `{"_key": "new-1"}` doesn't count, nor does one holding only whitespace (`{"name": "\t "}`), nor a non-`Mapping`. Pure, with no import beyond `collections.abc`. 4g-ii's `property_affairs_step_gaps` and its part-aware `affairs_fit` read it ([ii.4a]).
  - `record_value(session, "affairs.<list>[].<cell>")` returns one printed value per counted row, in stored order. Every cell of one list sees the same rows in the same places, so slots, sheets and `check29` agree. In this task the filter applies to lines 1–12 only (the `line <= 12` guard is Task 5's to drop).
- Produces in the browser: no new name. `tooLongDetails` numbers each row by its place among `counted()` rows, as the server does. (`counted` is exported in [ii.4b], not here.)
- Produces, in `test_form_107_prints.py` (a test helper 4g-ii's Task 3 makes record-aware): `_answer_rows(session, group, count, answer="yes", tail=())` stores `count` copies of the group's `GROUPS` row, then a copy of each row in `tail`. The new parametrized test writes through it, so when 4g-ii routes `_answer_rows` by record, the test reaches the part 2 groups with no edit of its own.
- Pin: `is_counted_row` == `!isBlankPetitionRow` by `affairsGapCases.json` on both sides, for a leading whitespace-only, `_key`-only and tick-only row (each above a real row with an over-cap name, so the gap's number shows whether it counted). A picked-only row is pinned only by the paired literals (`test_a_tick_only_row_and_a_picked_only_row_count`, "counts a row only when it holds something"): the server's case runner stores through `merge`, which drops a `debt_id` naming no confirmed debt (R-9), and `_built` creates none, so the case would pin the prune, not the predicate. Both predicates read a cell's name only for its `_` prefix, so the tick-only case takes the branch a picked id takes.

- [ ] **Step 0: Check for drift.** Re-grep `def _counted`, `def too_long` and `function tooLongDetails`, and the stored-place `enumerate` in each of `affairs.py`, `affairs_fit.py` and `affairsGaps.ts`. Read `record_value`'s printed-rows branch. Expected: as cited. Otherwise stop and report.
- [ ] **Step 1: Write the failing tests.**
  - `test_answer_records.py` (import `is_counted_row` at the top, beside the file's other `answer_records` names):

    ```python
    def test_a_leading_blank_row_never_takes_a_slot():
        # DIG-560: a row the filer gave nothing in prints nowhere, so the first real row takes
        # slot 1 and every cell of the list sees the same rows.
        stub = _stub(
            "financial_affairs",
            {"l7_rows": [{"name": " "}, {"name": "Northside Credit Union"}]},
        )
        assert record_value(stub, "affairs.l7_rows[].name") == ["Northside Credit Union"]


    def test_a_tick_only_row_and_a_picked_only_row_count():
        # A row is counted when any cell the filer gave holds something; the browser's own
        # `_` keys and whitespace are not something (G10).
        assert is_counted_row({"car": "yes"}) is True
        assert is_counted_row({"debt_id": "5"}) is True
        assert is_counted_row({"_key": "new-1"}) is False
        assert is_counted_row({"name": "\t "}) is False
        assert is_counted_row("not a row") is False
    ```
  - `test_form_107_prints.py` (the new tests `@pytest.mark.slow`; the file's `session` fixture, `GROUPS`, `_answer_rows`, `_sheets` and `answer_financial_affairs`). `_answer_rows` gains its `tail` (Interfaces), its existing callers unchanged:

    ```python
    def _answer_rows(session, group, count, answer="yes", tail=()):
        key, rows, _, row, _ = GROUPS[group]
        stored = [dict(row) for _ in range(count)] + [dict(extra) for extra in tail]
        answer_financial_affairs(session, **{key: answer, rows: stored})


    def _capacity(group):
        """The group's slot capacity, read from the schema (R1-7), not from GROUPS."""
        return next(
            f.repeat_capacity for f in load_schema("form_107").fields if f.repeat == group
        )


    @pytest.mark.slow
    @pytest.mark.parametrize("group", list(GROUPS))
    def test_a_blank_row_stored_past_the_boxes_makes_no_sheet(session, group):
        # DIG-560: an API client's all-blank row past the boxes is no row: no sheet of empty
        # numbered rows, and check29 says no page is attached (T3-R34).
        blank = {next(iter(GROUPS[group][3])): "   "}  # each GROUPS row's first cell is text
        _answer_rows(session, group, _capacity(group), tail=[blank])
        document = build_parts("form_107", session)
        PDFFormFiller().check("form_107", document)
        assert _sheets(document, group) == []
        assert document["parts"][0]["values"]["check29"] == "/no"


    @pytest.mark.slow
    def test_a_blank_statement_row_prints_no_sheet_row(session):
        answer_financial_affairs(
            session, l12_answer="yes", l12_statement=[{"text": "Demo words"}, {"text": "  "}]
        )
        (sheet,) = _sheets(build_parts("form_107", session), "f107_l12")
        assert [r["line"] for r in sheet["rows"]] == ["12.1"]


    @pytest.mark.slow
    def test_a_leading_blank_row_shifts_no_sheet_number(session):
        # R2-20: a blank row stored first shifts nothing: the one sheet row is the third real
        # row, numbered 7.3, and no real row is lost from the slots or the sheet.
        real = [dict(L7_ROW, name=f"Demo Insider {n}") for n in (1, 2, 3)]
        answer_financial_affairs(session, l7_answer="yes", l7_rows=[{"name": "   "}, *real])
        document = build_parts("form_107", session)
        PDFFormFiller().check("form_107", document)
        (sheet,) = _sheets(document, "f107_l7")
        assert [r["line"] for r in sheet["rows"]] == ["7.3"]
        assert any("Demo Insider 3" in cell for cell in sheet["rows"][0]["cells"])
        assert record_value(session, "affairs.l7_rows[].name") == [
            "Demo Insider 1", "Demo Insider 2", "Demo Insider 3"
        ]
        assert document["parts"][0]["values"]["check29"] == "/yes"
        answer_financial_affairs(
            session,
            l7_answer=None,
            l7_rows=None,
            l12_answer="yes",
            l12_statement=[{"text": "  "}, {"text": "First"}, {"text": "Second"}],
        )
        (statement,) = _sheets(build_parts("form_107", session), "f107_l12")
        assert [(r["line"], r["cells"]) for r in statement["rows"]] == [
            ("12.1", ["First"]), ("12.2", ["Second"])
        ]
    ```

    `test_a_blank_statement_row_prints_no_sheet_row` is the `f107_l12` half of D§10's past-capacity test. It is written as its own test because the statement group has no slots and no `GROUPS` entry. Import `record_value` from `apps.forms.services.answer_records` in this file. Black reflows the list literals.
  - `affairsGapCases.json`, three cases appended in this order, the first in full (Ruling 4gi-5's name: 55 characters, over `l7_rows.name`'s cap of 50):

    ```json
    {
      "name": "a leading blank row takes no number: a too-long name in the second stored row is insider payment 1 (DIG-560)",
      "debt_nature": "consumer",
      "answers": {
        "l2_answer": "no",
        "l4_answer": "no",
        "l5_answer": "no",
        "l6_answer": "no",
        "l6_branch": "consumer",
        "l7_answer": "yes",
        "l7_rows": [
          { "name": "\t " },
          {
            "name": "Demo Kettleby Family Holdings Limited Liability Company",
            "date_1": "09/01/2026",
            "paid": "700"
          }
        ],
        "l8_answer": "no",
        "l9_answer": "no",
        "l10_answer": "no",
        "l11_answer": "no",
        "l12_answer": "no"
      },
      "gaps": [
        {
          "message": "Your answer for line 7's insider's name, in insider payment 1, is too long to fit on Form 107.",
          "kind": "detail"
        }
      ]
    }
    ```

    The other two cases use the same `answers` with these differences:
    - **`_key` only.** Name: `"a row holding only the browser's _key takes no number and needs nothing: the too-long name is insider payment 1 (DIG-560)"`. `l7_rows`' first row is `{ "_key": "new-1" }`, and `gaps` is the first case's. The server holds such a row only through the builder (Files, above).
    - **A tick only.** Name: `"a row holding only a tick counts: it needs its boxes, and the too-long name is creditor 2 (DIG-560)"`. Set `"l6_answer": "yes"`, `"l7_answer": "no"` and no `l7_rows`. Set `"l6_rows": [{ "car": "yes" }, { "name": "Demo Northside Community Credit Union of Chicago", "date_1": "09/01/2026", "paid": "700" }]`. The name is 48 characters, over `l6_rows.name`'s cap of 41. `gaps`, both `"kind": "detail"`, in this order:
      - `"Each creditor on line 6 needs its name, a date of payment and the total amount paid."`
      - `"Your answer for line 6's creditor's name, in creditor 2, is too long to fit on Form 107."`

    These three `gaps` lists were produced by running `affairs_step_gaps` at af42acb, using inputs equivalent to what the server holds after this task.
  - `affairsGaps.test.ts` (import `isBlankPetitionRow` from `../../petition/petitionGaps`):

    ```ts
    it('counts a row only when it holds something', () => {
      // The browser's twin of test_a_tick_only_row_and_a_picked_only_row_count (DIG-560): blank
      // exactly where the server's is_counted_row is False. The case file pins the other three
      // rows on both sides; a picked id lives only here, since the server's case runner prunes
      // an id naming no debt
      expect(isBlankPetitionRow({ car: 'yes' })).toBe(false);
      expect(isBlankPetitionRow({ debt_id: '5' })).toBe(false);
      expect(isBlankPetitionRow({ _key: 'new-1' })).toBe(true);
      expect(isBlankPetitionRow({ name: '\t ' })).toBe(true);
    });
    ```
  - `LastFewYears1Step.test.tsx` (its `Harness`, `row`, `fill`, `copy` and `AFFAIRS_TEXT_LIMITS` as imported there):

    ```tsx
    it('numbers a gap by counted rows and a legend by the rows on screen', () => {
      // G16 (a): a legend numbers the rows the filer holds, so it never jumps while they type;
      // the gap sentence numbers counted rows, as Review and the printed form do (DIG-560)
      const name = 'Demo Kettleby Family Holdings Limited Liability Company';
      expect(name.length).toBeGreaterThan(AFFAIRS_TEXT_LIMITS['l7_rows.name']);
      render(
        <Harness
          initial={{
            l7_answer: 'yes',
            l7_rows: [
              { _key: 'a', name: '  ' },
              { _key: 'b', name, date_1: '09/01/2026', paid: '700' },
            ],
          }}
        />
      );
      expect(within(row('Insider payment 2')).getByDisplayValue(name)).toBeInTheDocument();
      const sentence = fill(copy.PETITION_DETAIL_TOO_LONG_ROW, {
        label: "line 7's insider's name",
        noun: 'insider payment',
        n: '1',
        forms: 'Form 107',
      });
      expect(screen.getByRole('status')).toHaveTextContent(sentence);
    });
    ```
- [ ] **Step 2: Run them red.**
  - `pt.sh apps/forms/tests/test_answer_records.py apps/forms/tests/test_form_107_prints.py apps/intake/tests/test_affairs_frontend_copy.py --ds=config.settings.test -q`. Expected:
    - `test_answer_records.py` errors at collection, `ImportError while importing test module` (`cannot import name 'is_counted_row'`; every import there sits at the top). That is the file's whole red; its new tests' own reasons show only at Step 4, and the printing half of the defect fails visibly below;
    - `test_a_blank_row_stored_past_the_boxes_makes_no_sheet` fails for every group (a sheet part, and `check29` `/yes`);
    - `test_a_leading_blank_row_shifts_no_sheet_number` fails on its `f107_l7` half (two sheet rows, "7.3" and "7.4");
    - `test_a_blank_statement_row_prints_no_sheet_row` and the statement half of `test_a_leading_blank_row_shifts_no_sheet_number` are guards and pass: `affairs_statement` already drops blank texts;
    - `test_the_case_file_is_what_the_server_says` fails on the first new case ("in insider payment 2") and stops there. The `_key` case's server red differs from the browser's, as expected: today's `_counted` counts a `_key`-only row, so the server also adds the line 7 row detail.
  - `fe.sh npx vitest run --maxWorkers=2 src/components/wizard/steps/affairs/__tests__/affairsGaps.test.ts src/components/wizard/steps/__tests__/LastFewYears1Step.test.tsx`. Expected:
    - the whitespace and `_key` cases fail in `affairsGaps.test.ts`, each on "insider payment 2" alone, since the browser's `counted()` already skips both rows for the row detail;
    - the tick-only case is a guard and passes. The server would pass it too: today's `_counted` and the browser's `counted()` both count a tick-only row, and both number the next row 2. It pins that a later change can't stop counting a row with no text;
    - "counts a row only when it holds something" is a guard and passes (`isBlankPetitionRow` already applies the rule; its server twin is what fails);
    - "numbers a gap by counted rows…" fails on the status sentence. Its legend assertion (`Insider payment 2`) is a guard and passes: G16 (a) keeps today's legends.
- [ ] **Step 3: Implement.**
  - `answer_records.py`:

    ```python
    def is_counted_row(row: object) -> bool:
        """A row the filer gave something in: some cell other than the browser's own `_` keys
        holds a string with more than spaces (DIG-560). A row holding only a tick or only a
        picked debt id counts; one that isn't an object never does. Printing, sheets, check29,
        the gaps and both too-long numberings read only these rows."""
        return isinstance(row, Mapping) and any(
            not cell.startswith("_") and isinstance(value, str) and bool(value.strip())
            for cell, value in row.items()
        )
    ```

    In `record_value`'s printed-rows branch, replace `return [printer(row) if isinstance(row, dict) else "" for row in rows]` with `return [printer(row) for row in rows if is_counted_row(row)]`. Update the branch's comment to say that a blank row prints nowhere (DIG-560).
  - `affairs.py`: `_counted(rows)` returns `[row for row in rows if is_counted_row(row)]` when `rows` is a list, else `[]` (its docstring: "The rows of a list that count (`is_counted_row`)"). In `affairs_step_gaps`, the too-long loop becomes `for n, row in enumerate(_counted(answers.get(list_name)), start=1):`, and the `if not isinstance(row, dict): continue` guard goes, since counted rows are mappings. Add to the docstring: "each row numbered by its place among the counted rows, as the form prints it (DIG-560)".
  - `affairs_fit.py`: in `too_long`, `rows = answers.get(list_name)` is followed by `counted = [r for r in rows if is_counted_row(r)] if isinstance(rows, list) else []`, and the loop enumerates `counted` (the `isinstance(cells, dict)` guard goes). A counted row's place is then its printed place: slot `n` while `n <= capacity`, and sheet row `n` after.
  - `affairsGaps.ts`: in `tooLongDetails`, `(answers[list] ?? []).forEach((row, index) => …)` becomes `counted(answers[list]).forEach((row, index) => …)`. Update the doc comment's "each row numbered by its place in its list" to "each row numbered by its place among the counted rows, as the server numbers it (DIG-560)".
- [ ] **Step 4: Run them green.** Run the same backend and frontend files; all pass. Then run the affairs neighbours: `pt.sh apps/intake/tests/test_affairs_gaps.py apps/forms/tests/test_affairs_cells.py apps/forms/tests/test_attached_sheets.py --ds=config.settings.test -q` (`test_affairs_gaps.py` is the one test file importing `affairs_fit` at af42acb; the attached-sheet tests print `affairs.l6_rows[]` engine fixtures). Nothing fails. If an existing test relied on a blank stored row printing, stop and report it (Rule 13); don't change it to pass.
- [ ] **Step 5: Format and lint.** Run `ruff check` on the changed Python files; run prettier `--write`, then `--check`, and eslint on the changed TypeScript and JSON files; run tsc.
- [ ] **Step 6: Commit.**
  - `/opt/local/bin/git add backend/apps/forms/services/answer_records.py backend/apps/intake/affairs.py backend/apps/forms/services/affairs_fit.py backend/apps/forms/tests/test_answer_records.py backend/apps/forms/tests/test_form_107_prints.py frontend/src/components/wizard/steps/affairs/affairsGaps.ts frontend/src/components/wizard/steps/affairs/affairsGapCases.json frontend/src/components/wizard/steps/affairs/__tests__/affairsGaps.test.ts frontend/src/components/wizard/steps/__tests__/LastFewYears1Step.test.tsx`
  - `/opt/local/bin/git commit -m "Count a Form 107 row only when it holds something, everywhere (DIG-560)"`
- [ ] **Step 7: Gate.** `zsh $J/gate_task.sh <the commit's full sha> 4gi-t2`. Tier 3 holds the six personas' Form 107, so a green gate proves their printed forms unchanged (R1-33). Report the counts through `printf`.

---

### Task 3: The record and its shared cell classes (i.3, the record)

Form 107 lines 13–28 get their own encrypted record, a sibling of 4f's `FinancialAffairsAnswers` (R-4). It stamps its own `answered_on` when its answers change. It has no debt prune and no year label.

The cell classes move to module-level sets that both records alias (R-6). Their print-side and browser twins widen in this same commit, so no pin goes red between tasks (R-51, R1-14). Today's serializer check reads the 4f record's class sets, so it sees the widened aliases with no change of its own. No line 1–12 list holds a new name, so no 400 changes (R2-17).

Task 4 gives the record its session PATCH key. Until then only the test builder writes the record. No step asks it, nothing prints from it, and nothing refuses a session for want of it (Ruling 4gi-12).

Rulings carried: R-4, R-6, R-17, R-19, R-23, R-40, R-51; B47, 4f-R12, 4f-R13; Rulings 4gi-2, 4gi-9, 4gi-10, 4gi-12. No `OC` string ships.

**Files:**
- Create:
  - `backend/apps/intake/migrations/0052_property_affairs_answers.py` (generated, then read; below);
  - `backend/apps/intake/tests/test_property_affairs_answers.py` (the record's own tests; Task 4 adds the PATCH tests);
  - `backend/apps/intake/tests/test_property_affairs_encryption.py`.
- Modify:
  - `backend/apps/intake/models.py`:
    - the shared sets go just above `class FinancialAffairsAnswers` (`:1230`);
    - `FinancialAffairsAnswers`' `TICK_CELLS`, `STATUSES`, `AMOUNT_CELLS`, `DATE_CELLS` and `SHAPED_CELLS` (`:1352-1372`) become aliases of them;
    - `class PropertyAffairsAnswers` goes right after `FinancialAffairsAnswers`, which ends at `:1444`, before `class DebtInfoQuerySet`;
  - `backend/apps/intake/tests/builders.py`: `answer_property_affairs` after `answer_financial_affairs` (`:317-342`), and the import of `PropertyAffairsAnswers` beside `FinancialAffairsAnswers`;
  - `backend/apps/forms/services/answer_records.py`: `AFFAIRS_MONEY_CELLS` (`:271`) and `_TICK_CELLS` (`:272-285`) widen (the model's twins);
  - `frontend/src/components/wizard/steps/affairs/affairsGaps.ts`: `AMOUNT_CELLS` (`:281`) widens (the model's twin), still unexported.
- Frozen:
  - `backend/apps/intake/migrations/0050_financial_affairs_answers.py` and `0051_shift_current_step_for_last_few_years.py`;
  - `backend/apps/intake/serializers.py` and `views.py`, which are Task 4's.

**Interfaces:**
- Consumes: `fill_date()` (`apps/districts/dated_tables.py`).
- Produces, at module level in `apps/intake/models.py`, just above `FinancialAffairsAnswers` (one cell name, one class, on both of Form 107's records):

  ```python
  AFFAIRS_TICK_CELLS: frozenset[str] = frozenset(
      {
          "mortgage", "car", "credit_card", "loan", "vendors", "other",
          "repossessed", "foreclosed", "garnished", "attached",
          "checking", "savings", "money_market", "brokerage",
      }
  )  # each "yes" or absent
  AFFAIRS_YES_NO_CELLS: frozenset[str] = frozenset({"still_have"})  # "yes"/"no" or absent
  AFFAIRS_STATUSES: tuple[str, ...] = ("pending", "on_appeal", "concluded")
  AFFAIRS_AMOUNT_CELLS: frozenset[str] = frozenset(
      {"paid", "owed", "amount", "value", "value_1", "value_2", "amount_1", "amount_2", "balance"}
  )
  AFFAIRS_DATE_CELLS: frozenset[str] = frozenset(
      {"from", "to", "date_1", "date_2", "date_3", "date"}
  )
  AFFAIRS_SHAPED_CELLS: frozenset[str] = frozenset({"state", "zip", "last_4", "ein"})
  ```

  (Black puts one member a line; that is fine.) Every other cell is text. The prefixed `access_`, `where_`, `site_`, `unit_` and `court_` state and ZIP cells are text cells, as line 9's `court_state`/`court_zip` are (R-6).
- `FinancialAffairsAnswers` (unchanged otherwise; Ruling 4gi-9): `TICK_CELLS: ClassVar[frozenset[str]] = AFFAIRS_TICK_CELLS`, `STATUSES: ClassVar[tuple[str, ...]] = AFFAIRS_STATUSES`, `AMOUNT_CELLS = AFFAIRS_AMOUNT_CELLS`, `DATE_CELLS = AFFAIRS_DATE_CELLS`, `SHAPED_CELLS = AFFAIRS_SHAPED_CELLS` (each a `ClassVar`). Their members widen, but no line 1–12 list holds a new name, so no line 1–12 cell changes class (R2-17).
- `class PropertyAffairsAnswers(models.Model)` (D§3.1):
  - `session = models.OneToOneField(IntakeSession, on_delete=models.CASCADE, related_name="property_affairs")`; `answers = EncryptedTextField(default="{}")`; `answered_on = EncryptedCharField(max_length=10, null=True, blank=True)`; `created_at = models.DateTimeField(auto_now_add=True)`; `updated_at = models.DateTimeField(auto_now=True)`; `Meta.db_table = "property_affairs_answers"`; `__str__` returns `f"PropertyAffairsAnswers (Session: {self.session_id})"`; `get_answers() -> dict` is `json.loads(self.answers)`.
  - `KEYS: ClassVar[tuple[str, ...]]`, 37, in this order: `l13_answer`, `l13_rows`, `l14_answer`, `l14_rows`, `l15_answer`, `l15_rows`, `l16_answer`, `l16_rows`, `l17_answer`, `l17_rows`, `l18_answer`, `l18_rows`, `l19_answer`, `l19_rows`, `l20_answer`, `l20_rows`, `l21_answer`, `l21_rows`, `l22_answer`, `l22_rows`, `l23_answer`, `l23_rows`, `l24_answer`, `l24_rows`, `l25_answer`, `l25_rows`, `l26_answer`, `l26_rows`, `l27_answer`, `l27_sole_proprietor`, `l27_llc`, `l27_partner`, `l27_officer`, `l27_owner`, `l27_rows`, `l28_answer`, `l28_rows`.
  - `YES_NO_KEYS: ClassVar[tuple[str, ...]] = tuple(k for k in KEYS if k.endswith("_answer"))` (16).
  - `TICK_KEYS: ClassVar[tuple[str, ...]] = ("l27_sole_proprietor", "l27_llc", "l27_partner", "l27_officer", "l27_owner")`: line 27's form-wide connection boxes, each `"yes"` or absent (R-19). The widget each one ticks is 4g-ii's ([ii.2d]): `l27_sole_proprietor` → `check Sole Proprietor 27`, `l27_llc` → `check LLC 27`, `l27_partner` → `check Partner 27`, `l27_officer` → `check Executive 27`, `l27_owner` → `check CorpOwner 27`.
  - `LIST_CELLS: ClassVar[dict[str, tuple[str, ...]]]`, exactly D§3.3, in this order (the order is the record's and the measure's):
    - `l13_rows`: `description`, `name`, `street`, `street_2`, `city`, `state`, `zip`, `relationship`, `date_1`, `value_1`, `date_2`, `value_2`;
    - `l14_rows`: `description`, `name`, `street`, `street_2`, `city`, `state`, `zip`, `date_1`, `value_1`, `date_2`, `value_2`;
    - `l15_rows`: `description`, `insurance`, `date`, `value`;
    - `l16_rows`: `name`, `street`, `street_2`, `city`, `state`, `zip`, `email`, `description`, `date_1`, `amount_1`, `date_2`, `amount_2`, `payer`;
    - `l17_rows`: `name`, `street`, `street_2`, `city`, `state`, `zip`, `description`, `date_1`, `amount_1`, `date_2`, `amount_2` (no `email`, no `payer`; R-17);
    - `l18_rows`: `name`, `street`, `street_2`, `city`, `state`, `zip`, `relationship`, `description`, `exchange`, `date`;
    - `l19_rows`: `trust`, `description`, `date`;
    - `l20_rows`: `name`, `street`, `street_2`, `city`, `state`, `zip`, `last_4`, `checking`, `savings`, `money_market`, `brokerage`, `other`, `other_text`, `date`, `balance`;
    - `l21_rows` and `l22_rows`, each: `name`, `street`, `street_2`, `city`, `state`, `zip`, `access_name`, `access_street`, `access_city`, `access_state`, `access_zip`, `contents`, `still_have`;
    - `l23_rows`: `name`, `street`, `street_2`, `city`, `state`, `zip`, `where_street`, `where_street_2`, `where_city`, `where_state`, `where_zip`, `description`, `value`;
    - `l24_rows` and `l25_rows`, each: `site_name`, `site_street`, `site_street_2`, `site_city`, `site_state`, `site_zip`, `unit_name`, `unit_street`, `unit_city`, `unit_state`, `unit_zip`, `law`, `date`;
    - `l26_rows`: `case_title`, `case_number`, `nature`, `court_name`, `court_street`, `court_city`, `court_state`, `court_zip`, `status`;
    - `l27_rows`: `name`, `street`, `street_2`, `city`, `state`, `zip`, `nature`, `ein`, `accountant`, `from`, `to`;
    - `l28_rows`: `name`, `street`, `street_2`, `city`, `state`, `zip`, `date`.
  - The aliases (`ClassVar`): `TICK_CELLS = AFFAIRS_TICK_CELLS`, `YES_NO_CELLS = AFFAIRS_YES_NO_CELLS`, `STATUSES = AFFAIRS_STATUSES`, `AMOUNT_CELLS = AFFAIRS_AMOUNT_CELLS`, `DATE_CELLS = AFFAIRS_DATE_CELLS`, `SHAPED_CELLS = AFFAIRS_SHAPED_CELLS`.
  - `TEXT_CEILING: ClassVar[int] = 500`, `SHAPED_CEILING: ClassVar[int] = 32`, `ROW_CEILING: ClassVar[int] = 100`. There is no `STATEMENT_CEILING`: no part 2 cell is named `text`, and none is named `debt_id`.
  - `merge(self, sent: Mapping[str, Any]) -> None`: every key is checked before any is set (a key outside `KEYS` raises `KeyError(key)`); each sent key replaces its value whole, and `None` removes it; `self.answers = json.dumps(answers)` and `self.answered_on = fill_date().isoformat()` only when the merged object differs from the stored one. There is no debt prune (no `debt_id` cell) and no year label. It doesn't save.
- Produces, in `apps/intake/tests/builders.py` (Ruling 4gi-2; no default: [ii.7] adds `PROPERTY_AFFAIRS_DEFAULTS`):

  ```python
  def answer_property_affairs(session, **answers) -> PropertyAffairsAnswers:
      """Store Form 107 lines 13-28's answers (4g-i) through the session's own relation, as a
      session save would: each key given replaces its value, and None removes it. There is no
      default."""
      record = getattr(session, "property_affairs", None) or PropertyAffairsAnswers(session=session)
      record.merge(answers)
      record.save()
      return record
  ```
- Produces, in `answer_records.py` (the model's twins; nothing prints differently, since no list a binding reads holds a new name): `AFFAIRS_MONEY_CELLS = frozenset({"paid", "owed", "amount", "value", "value_1", "value_2", "amount_1", "amount_2", "balance"})` (this also widens `fill_resolver.is_money_binding`; no schema totals an `affairs.` column); `_TICK_CELLS` gains `"checking"`, `"savings"`, `"money_market"`, `"brokerage"`.
- Produces, in `affairsGaps.ts`: `const AMOUNT_CELLS = new Set(['paid', 'owed', 'amount', 'value', 'value_1', 'value_2', 'amount_1', 'amount_2', 'balance']);`. It stays unexported: `_quoted_strings`' `^const NAME = (.*?);$` regex reads it wrapped. Prettier wraps it to one member a line, and the lazy match stops at the `]);` line. No line 1–12 list holds a new name, so no step 10 gap changes.
- Pins kept green in this commit:
  - `test_affairs_cells.py::test_each_kind_of_cell_prints_as_the_record_stores_it` (`AFFAIRS_MONEY_CELLS == FinancialAffairsAnswers.AMOUNT_CELLS`, `_TICK_CELLS == FinancialAffairsAnswers.TICK_CELLS`): both sides widen here;
  - `test_affairs_frontend_copy.py::test_the_boxes_each_detail_reads_are_the_servers` (`AMOUNT_CELLS` widens with the model).
  - `test_affairs_cells.py::test_the_printed_cell_table_is_the_records` is untouched: `AFFAIRS_LIST_CELLS` still equals the 4f record's lists until Task 5.

- [ ] **Step 0: Check for drift.** `ls backend/apps/intake/migrations | tail -2`. Expected: `0051_shift_current_step_for_last_few_years.py` is the newest. If 4h has landed an intake migration, number the new one after it and depend on it (R-40), and report. Run `makemigrations --check`. Expected: "No changes detected".
- [ ] **Step 1: Write the failing tests.** `test_property_affairs_answers.py` opens with the module docstring, which states the business intent for the whole file (Task 4 adds the PATCH tests under it):
  - lines 13–28 are stored as the filer typed them, in their own record, never as a boolean or a value they didn't send;
  - a bad body names its key, never what was typed;
  - a change reopens a completed intake;
  - each record dates only its own answers.

  It takes its session from the `filer` fixture (`apps/intake/tests/conftest.py`; `_, session = filer`). It copies `_on` from `test_financial_affairs_answers.py`, since the siblings' helpers are file-local, and adds:

  ```python
  def _stored(session):
      return PropertyAffairsAnswers.objects.get(session=session).get_answers()
  ```

  The tests, each with its outcome name:
  - `test_a_key_the_record_doesnt_ask_changes_nothing`: `record = PropertyAffairsAnswers(session=session)`. `record.merge({"l13_answer": "no", "l2_answer": "yes"})` raises `KeyError` matching `"l2_answer"`. Afterwards `record.get_answers() == {}` and `record.answered_on is None`, because every key is checked before any is set. `{"l4_year": "2026"}` raises the same way, since this record has no year label.
  - `test_a_null_removes_an_answer` (through the builder, since the rule is `merge`'s; Ruling 4gi-12):
    - `answer_property_affairs(session, l13_answer="yes", l13_rows=[{"name": "Jordan Lee"}])`;
    - then `answer_property_affairs(session, l13_rows=[{"name": "Demo"}])` → `_stored(session) == {"l13_answer": "yes", "l13_rows": [{"name": "Demo"}]}` (a given key replaces its value whole);
    - then `answer_property_affairs(session, l13_answer=None)` → `_stored(session) == {"l13_rows": [{"name": "Demo"}]}`.
  - `test_answered_on_moves_only_when_answers_change` (through the builder; Ruling 4gi-12):
    - `answer_property_affairs(session, l13_answer="no")` on the pinned 2026-10-16;
    - the same call on 2026-10-20 (`_on`) leaves `PropertyAffairsAnswers.objects.get(session=session).answered_on == "2026-10-16"`;
    - `l13_answer="yes"` on 2026-10-20 → `"2026-10-20"`.
  - `test_the_two_records_share_their_ceilings`: `PropertyAffairsAnswers.TEXT_CEILING == FinancialAffairsAnswers.TEXT_CEILING`, and the same for `SHAPED_CEILING` and `ROW_CEILING`. Task 4's `_affairs_cell_ok` reads one record's ceilings, so they must be equal.
  - `test_property_affairs_encryption.py::test_part_2_answers_are_ciphertext_at_rest(filer)`:
    - the module docstring: "The filer's Form 107 line 13-28 answers name the people they paid, their accounts and their businesses: they are stored as ciphertext from the first write (4g-i).";
    - `answer_property_affairs(session, l13_answer="yes", l13_rows=[{"name": "Jordan Lee", "date_1": "03/04/2026"}])`, then a raw `SELECT answers, answered_on FROM property_affairs_answers`;
    - both columns start with `gAAAAA`, and neither contains `"Jordan Lee"` or `"2026-"` (the 4f file's pattern). The builder writes through the same `merge` and `save` that Task 4's `_save_property_affairs` calls.
- [ ] **Step 2: Run them red.** `pt.sh apps/intake/tests/test_property_affairs_answers.py apps/intake/tests/test_property_affairs_encryption.py --ds=config.settings.test -q`. Expected: both files fail on import (`PropertyAffairsAnswers`, `answer_property_affairs`).
- [ ] **Step 3: Implement the model.** Add the shared sets, the five aliases on `FinancialAffairsAnswers`, and `PropertyAffairsAnswers`, exactly as in Interfaces. The docstring names the record (Form 107 lines 13–28, 4g-i), the store-then-flag rule (B47), and that the class sets are shared with lines 1–12's record. `merge`'s body is `FinancialAffairsAnswers.merge`'s key check, its replace-or-remove loop and its final `answers != stored` stamp, with the debt prune and the year label left out.
- [ ] **Step 4: Generate and read the migration.** `zsh $J/py.sh manage.py makemigrations intake --name property_affairs_answers --settings=config.settings.test`. Read the file:
  - one `CreateModel` named `PropertyAffairsAnswers`;
  - `dependencies` is `[("intake", "0051_shift_current_step_for_last_few_years")]`;
  - the fields: `id` as `0050`'s is, `answers` an `EncryptedTextField(default="{}")`, `answered_on` an `EncryptedCharField(max_length=10, null=True, blank=True)`, `created_at`, `updated_at`, and `session` a `OneToOneField(on_delete=CASCADE, related_name="property_affairs", to="intake.intakesession")`;
  - `options={"db_table": "property_affairs_answers"}`;
  - no `bases` other than the default `models.Model`.

  If any of these differs, stop and report. `makemigrations --check` now reports no changes.
- [ ] **Step 5: Implement the builder and the twins**, exactly as in Interfaces.
- [ ] **Step 6: Run them green.**
  - Run the two files of Step 2.
  - Run the 4f record and every pin the widened sets touch: `pt.sh apps/intake/tests/test_financial_affairs_answers.py apps/intake/tests/test_financial_affairs_encryption.py apps/intake/tests/test_affairs_frontend_copy.py apps/intake/tests/test_affairs_gaps.py apps/forms/tests/test_affairs_cells.py --ds=config.settings.test -q`.
  - Run `fe.sh npx vitest run --maxWorkers=2 src/components/wizard/steps/affairs`.
  - Run `check` and `makemigrations --check`.

  All pass.
- [ ] **Step 7: Format and lint.** Run `ruff check` on every changed Python file, and `ruff format --check` on the three created files. Run prettier `--write`, then `--check`, and eslint on `affairsGaps.ts`. Run tsc.
- [ ] **Step 8: Commit.**
  - `/opt/local/bin/git add backend/apps/intake/models.py backend/apps/intake/migrations/0052_property_affairs_answers.py backend/apps/intake/tests/builders.py backend/apps/intake/tests/test_property_affairs_answers.py backend/apps/intake/tests/test_property_affairs_encryption.py backend/apps/forms/services/answer_records.py frontend/src/components/wizard/steps/affairs/affairsGaps.ts`
  - `/opt/local/bin/git commit -m "Add Form 107 lines 13-28's own record (PropertyAffairsAnswers) and share the cell classes"`
- [ ] **Step 9: Gate.** `zsh $J/gate_task.sh <the commit's full sha> 4gi-t3a`. This is the full gate, since `affairsGaps.ts` changed. Report the counts through `printf`.

---

### Task 4: The session PATCH key `property_affairs` (i.3, the session PATCH)

The record gets its session PATCH key and its read, `property_affairs`. A save locks the session, because the view's `update` takes the lock for every session PATCH. It also reopens a completed intake, and the body is checked whole before any write. A 400 names the key, never the value.

The serializer's cell check reads the shared classes, so a cell name means one thing on both records (R-6). `_affairs_rows` takes the record, which removes its one single-record assumption (R-5).

This task touches no frontend file, but it runs the full gate (Ruling 4gi-12).

Rulings carried: R-4, R-5, R-6, R-17, R-19, R-23, R-51; B47, 4f-R12, 4f-R13; Ruling 4gi-12. No `OC` string ships.

**Files:**
- Modify:
  - `backend/apps/intake/serializers.py`:
    - the import of `FinancialAffairsAnswers` (`:62`) gains `PropertyAffairsAnswers` and the six shared sets;
    - `_INTAKE_DATA` (`:1024-1038`) gains `"property_affairs"` after `"financial_affairs"` (`:1034`);
    - `PropertyAffairsField` after `FinancialAffairsField` (`:1166-1176`);
    - `_save_property_affairs` after `_save_financial_affairs` (`:1200-1207`);
    - `_AFFAIRS_CHOICE_CELLS` (`:1250`), `_affairs_cell_ok` (`:1265-1277`) and `_affairs_rows` (`:1280-1303`), below;
    - `property_affairs = PropertyAffairsField(required=False)` after the `financial_affairs` field (`:1368`), and `"property_affairs"` after `"financial_affairs"` in `Meta.fields` (`:1397`);
    - `PROPERTY_AFFAIRS_READ_ONLY` and `validate_property_affairs` after `validate_financial_affairs` (`:1506-1531`); `validate_financial_affairs` calls `_affairs_rows(FinancialAffairsAnswers, key, value)`;
    - in `create()`: the pop after `financial_affairs`' (`:1573`), and the save after `_save_financial_affairs` (`:1618-1619`);
    - in `update()`: the empty-body drop after `financial_affairs`' (`:1643-1645`), before `_INTAKE_DATA.intersection` (`:1646`); the pop after `financial_affairs_data` (`:1661`); the save after `_save_financial_affairs` (`:1721-1722`), before `return instance`;
  - `backend/apps/intake/views.py`: `select_related` (`:149-163`) gains `"property_affairs"` after `"financial_affairs"`;
  - `backend/apps/intake/tests/test_session_lock.py`: `WRITES` gains a `property_affairs PATCH` row after `financial_affairs PATCH` (`:619-624`);
  - `backend/apps/intake/tests/test_property_affairs_answers.py`: the PATCH and read tests and their helpers, after Task 3's;
  - `backend/apps/forms/tests/test_affairs_cells.py`: `test_every_cell_name_means_one_thing_on_both_records` (model and serializer half), and its imports.
- Frozen: `backend/apps/intake/models.py` and `0052_property_affairs_answers.py` (Task 3's).

**Interfaces:**
- Consumes:
  - from Task 3, `PropertyAffairsAnswers` (`KEYS`, `YES_NO_KEYS`, `TICK_KEYS`, `LIST_CELLS`, `ROW_CEILING`, `get_answers()`, `merge(sent)`) and the six shared sets;
  - `IntakeSession.reopen()`, through `_INTAKE_DATA`;
  - `lock_session`, through `IntakeSessionViewSet.update` (`views.py:197-202`), which locks every session PATCH;
  - `_affairs_text_ok(value, ceiling)` (`serializers.py:1253-1262`, unchanged).
- Produces, in `apps/intake/serializers.py`:
  - `class PropertyAffairsField(serializers.DictField)`. `get_attribute(instance)` returns `{**record.get_answers(), "answered_on": record.answered_on}`, or `{"answered_on": None}` with no record (`getattr(instance, "property_affairs", None)`), on every read and every PATCH reply. There is no `fill_year`. Each record stamps only its own `answered_on`.
  - `IntakeSessionSerializer.property_affairs = PropertyAffairsField(required=False)`, listed in `Meta.fields`.
  - `_save_property_affairs(session: IntakeSession, data: dict) -> None`: `record, _ = PropertyAffairsAnswers.objects.get_or_create(session=session)`; `record.merge(data)`; `record.save()`; `session.property_affairs = record`. It is called after `_save_financial_affairs` in `create()` and `update()`. The order is free, since nothing reads debts, and is kept last for one reading order.
  - `IntakeSessionSerializer.PROPERTY_AFFAIRS_READ_ONLY = ("answered_on",)`. A part 2 body's `l4_year` or `fill_year` is an unknown key, so a 400.
  - `IntakeSessionSerializer.validate_property_affairs(self, sent) -> dict`. It checks everything, all or nothing, before any write, and no message contains a sent value:
    - drop the read-only key;
    - a key outside `PropertyAffairsAnswers.KEYS` → `serializers.ValidationError(f"Not a Form 107 line 13-28 answer: {key}.")`;
    - then, for each key whose value isn't `None`: a list key → `_affairs_rows(PropertyAffairsAnswers, key, value)`, refused when it returns `None`; a `YES_NO_KEYS` value → only `"yes"` or `"no"` (a `str`); a `TICK_KEYS` value → only `"yes"`; any refusal → `serializers.ValidationError(f"Check the answer for {key}.")`;
    - `None` is kept (it removes the key on merge). There is no pair rule (no branch).
  - `_affairs_rows(record: type[FinancialAffairsAnswers] | type[PropertyAffairsAnswers], key: str, rows) -> list | None`: today's body, reading `record.ROW_CEILING` and `record.LIST_CELLS[key]` in place of `FinancialAffairsAnswers`'. Behavior is unchanged for lines 1–12 (R-5).
  - `_AFFAIRS_CHOICE_CELLS = AFFAIRS_TICK_CELLS | AFFAIRS_YES_NO_CELLS | {"status", "debt_id"}`: the cells whose `""` is a blank choice, stored as absent.
  - `_affairs_cell_ok(cell: str, value: str) -> bool` (signature unchanged, reading the shared sets; a cell name means one thing on both records):

    ```python
    def _affairs_cell_ok(cell: str, value: str) -> bool:
        """One cell's value, by the one class its name has on both of Form 107's records (R-6).
        The two records' ceilings are equal, pinned by test_property_affairs_answers.py."""
        if cell in AFFAIRS_TICK_CELLS:
            return value == "yes"
        if cell in AFFAIRS_YES_NO_CELLS:
            return value in ("yes", "no")
        if cell == "status":
            return value in AFFAIRS_STATUSES
        if cell == "debt_id":
            return _AFFAIRS_DEBT_ID.fullmatch(value) is not None
        if cell in AFFAIRS_AMOUNT_CELLS | AFFAIRS_DATE_CELLS | AFFAIRS_SHAPED_CELLS:
            return _affairs_text_ok(value, FinancialAffairsAnswers.SHAPED_CEILING)
        if cell == "text":
            return _affairs_text_ok(value, FinancialAffairsAnswers.STATEMENT_CEILING)
        return _affairs_text_ok(value, FinancialAffairsAnswers.TEXT_CEILING)
    ```
  - `_INTAKE_DATA` holds `"property_affairs"`, so a write reopens a completed intake. The empty-body drop in `update()` is `if validated_data.get("property_affairs") == {}: del validated_data["property_affairs"]` (comment: "Only an echoed answered_on, or nothing: no answer to save, so nothing reopens."). So an echoed `answered_on` alone saves nothing and reopens nothing.
- Produces, in `apps/intake/views.py`: `select_related(..., "financial_affairs", "property_affairs")`, so the read takes no query of its own.
- Produces, in `test_session_lock.py`'s `WRITES`: `"property_affairs PATCH": lambda s, r: ("patch", _session_url(s), {"property_affairs": {"l13_answer": "no"}}, 200)`. Like every session-PATCH row, it doesn't fail without `lock_session` (the view's `update` takes the lock), so it registers the key's coverage (R2-16).
- Pins: `test_affairs_cells.py::test_every_cell_name_means_one_thing_on_both_records` (model and serializer half, below) holds `_affairs_cell_ok` to the shared sets. No pinned twin changes in this task.

- [ ] **Step 0: Check for drift.** Re-grep each serializer seam by its symbol (`_INTAKE_DATA`, `FinancialAffairsField`, `_save_financial_affairs`, `_AFFAIRS_CHOICE_CELLS`, `_affairs_cell_ok`, `_affairs_rows`, `validate_financial_affairs`, and the `financial_affairs` pops and saves in `create()` and `update()`), and `select_related` in `views.py`. Expected: as cited, and `PropertyAffairsAnswers` importable from `apps.intake.models` (Task 3). Otherwise stop and report.
- [ ] **Step 1: Write the failing tests.** The PATCH tests go in `test_property_affairs_answers.py`, under Task 3's tests and docstring. They use the authenticated `filer` fixture (`client, session = filer`). The file gains its own helpers, copying `_url`, `_status` and `_complete` from `test_financial_affairs_answers.py` (`_on` and `_stored` are Task 3's), and adding:

  ```python
  def _patch(client, session, body):
      return client.patch(_url(session), {"property_affairs": body}, format="json")
  ```

  The tests (D§10 [i.3], less the two Task 3 holds), each with its outcome name:
  - `test_a_part_2_answer_saves_and_reads_back`: body `{"l13_answer": "yes", "l13_rows": [{"_key": "new-1", "description": "Watch", "name": "Jordan Lee", "date_1": "03/04/2026", "value_1": "700"}]}` → 200. The reply's `property_affairs` holds `l13_answer` `"yes"`, `l13_rows` `[{"description": "Watch", "name": "Jordan Lee", "date_1": "03/04/2026", "value_1": "700"}]` (`_key` dropped), and `answered_on == "2026-10-16"`.
  - `test_a_part_1_key_sent_with_part_2_is_refused`: `{"l2_answer": "yes"}` → 400, and `refused.json()["property_affairs"][0] == "Not a Form 107 line 13-28 answer: l2_answer."`; no row stored. The same for `{"l4_year": 2026}` and `{"fill_year": 2026}` (each an unknown key here). `test_financial_affairs_answers.py`'s `unknown_key` case (part 1 refuses `l13_answer`) stays and now pins the reverse (R-47).
  - `test_an_echoed_answered_on_alone_saves_nothing_and_reopens_nothing`: a completed session; `{"answered_on": "2026-01-01"}` → 200, and the reply's `property_affairs == {"answered_on": None}`; status stays `"completed"`; no `PropertyAffairsAnswers` row. The reply assertion is the half that fails first: until this task's field exists, DRF drops the unknown key silently, so the status and row halves hold today.
  - `test_any_answer_reopens_a_completed_intake`: a completed session; `{"l13_answer": "no"}` → status `"in_progress"`.
  - `test_still_have_takes_only_yes_or_no`: `l21_rows` `[{"name": "Demo Bank", "still_have": "maybe"}]` → 400 naming `l21_rows`, with `"maybe"` nowhere in the response body; `"still_have": ""` → 200, stored as `[{"name": "Demo Bank"}]`; `"no"` → stored as typed.
  - `test_a_connection_box_takes_only_yes`: `{"l27_llc": "no"}` → 400, message `"Check the answer for l27_llc."`; `{"l27_llc": True}` → 400; `{"l27_llc": "yes"}` saves; `{"l27_llc": None}` removes it.
  - `test_an_ein_equal_to_your_ssn_is_stored_as_typed`: the session gets a `DebtorInfo` whose `ssn` is `"900-12-3456"` (IRS-reserved, synthetic; build it as `test_form_107_prints.py`'s `session` fixture does). `l27_rows` `[{"name": "Demo Rides", "ein": "90-0123456"}]` → 200, stored as typed. Whatever G14 prints, the store is never refused (R2-8); the print filter is [ii.2d]'s.
  - `test_shaped_cells_are_stored_as_typed`: `ein` `"12-345678"` (`l27_rows`), `date_1` `"13/40/2026"` and `value_1` `"12.345"` (`l13_rows`) save as typed. Then, parametrized over every `(list, cell)` of `PropertyAffairsAnswers.LIST_CELLS` whose cell is in `AFFAIRS_DATE_CELLS | AFFAIRS_AMOUNT_CELLS | AFFAIRS_SHAPED_CELLS`: `"1" * 32` saves and `"1" * 33` → 400 naming its list (R1-12).
  - `test_a_session_with_no_part_2_record_reads_unanswered`: `GET /api/intake/sessions/{id}/` → `property_affairs == {"answered_on": None}`; no row is created by the read (R1-13).
  - `test_the_record_rides_on_the_session_read` (the pin on `views.py`'s `select_related`, modelled on `test_petition_answers.py`'s test of that name): after `{"l13_answer": "no"}`, a `GET` inside `CaptureQueriesContext(connection)` replies with `property_affairs["l13_answer"] == "no"`, and no captured query's SQL holds `'FROM "property_affairs_answers"'`. It fails without the `select_related` entry (one query of its own per session read).
  - `test_each_record_stamps_only_its_own_answered_on` (R1-13, R2-21):
    - a `financial_affairs` PATCH `{"l2_answer": "no"}` on 2026-10-16, then `property_affairs` `{"l13_answer": "no"}` on 2026-10-20 → the read shows `financial_affairs.answered_on == "2026-10-16"` and `property_affairs.answered_on == "2026-10-20"`;
    - then a step 10 save that changes an answer on 2026-10-22 moves only `financial_affairs`' stamp;
    - then the year label: `financial_affairs` `{"l4_answer": "yes", "l4_current_wages": "1200"}` (so `l4_year` is stamped); a part 2 save that changes an answer on a later date (2027-01-05) leaves `financial_affairs`' `l4_year` and `answered_on` as they were; and a part 1 save on 2027-01-06 with `{"l4_current_wages": None}` (no line 4 or line 5 amount left, so `l4_year` goes) leaves `property_affairs`' answers and `answered_on` untouched.
  - `test_a_text_cell_stops_at_500`: `l13_rows` `description` of 500 characters saves; 501 → 400.
  - `test_a_list_stops_at_100_rows`: `l28_rows` of 100 `{"name": "Demo"}` rows saves; 101 → 400.
  - `test_line_17_has_no_email_or_payer`: `l17_rows` `[{"email": "a@example.org"}]` → 400, and `[{"payer": "Demo"}]` → 400; `l16_rows` `[{"email": "a@example.org", "payer": "Demo"}]` → 200 (R-17).
  - `test_only_the_browser_key_is_dropped`: `l28_rows` `[{"_key": "new-1", "name": "Demo"}]` → stored `[{"name": "Demo"}]`; `[{"_picked": "x", "name": "Demo"}]` → 400.
  - `test_a_bad_part_2_body_is_a_400_naming_the_key_not_the_value`, parametrized like the 4f file's refused-body test, sending JSON text (`json.dumps`, so the lone surrogate travels), with the ids: `yes_no_outside_its_set` (`{"l13_answer": "maybe"}`), `yes_no_boolean` (`{"l13_answer": True}`), `list_not_a_list` (`{"l13_rows": {}}`), `row_not_an_object` (`{"l13_rows": ["x"]}`), `unknown_cell` (`{"l13_rows": [{"nmae": "Demo"}]}`), `a_part_1_cell` (`{"l13_rows": [{"paid": "5"}]}`), `tick_not_yes` (`{"l20_rows": [{"savings": "no"}]}`), `status_outside_its_set` (`{"l26_rows": [{"status": "open"}]}`), `lone_surrogate` (`{"l28_rows": [{"name": "\ud800"}]}`). Each: 400; the key is named in `refused.json()["property_affairs"][0]`; a typed string of four characters or more (`maybe`, `nmae`, `open`) is absent from the response body; no row stored.
  - `test_affairs_cells.py::test_every_cell_name_means_one_thing_on_both_records` (the model and serializer half; Task 5 adds the printer half). Import `_affairs_cell_ok` from `apps.intake.serializers`. The shared sets and `PropertyAffairsAnswers` join the `FinancialAffairsAnswers` import from `apps.intake.models`. The expectation by class:

    ```python
    # Each class's answer for "yes", "no", 33 characters and 501 characters (R-6).
    ACCEPTS = {
        "tick": (True, False, False, False),
        "yes_no": (True, True, False, False),
        "status": (False, False, False, False),
        "debt_id": (False, False, False, False),
        "shaped": (True, True, False, False),  # amounts, dates and shaped cells: 32 at most
        "statement": (True, True, True, True),  # 2000 at most
        "text": (True, True, True, False),
    }


    def _class_of(cell):
        if cell in AFFAIRS_TICK_CELLS:
            return "tick"
        if cell in AFFAIRS_YES_NO_CELLS:
            return "yes_no"
        if cell in ("status", "debt_id"):
            return cell
        if cell == "text":
            return "statement"
        if cell in AFFAIRS_AMOUNT_CELLS | AFFAIRS_DATE_CELLS | AFFAIRS_SHAPED_CELLS:
            return "shaped"
        return "text"


    @pytest.mark.parametrize(
        "cell",
        sorted(
            {c for r in (FinancialAffairsAnswers, PropertyAffairsAnswers)
             for cells in r.LIST_CELLS.values() for c in cells}
        ),
    )
    def test_every_cell_name_means_one_thing_on_both_records(cell):
        # A cell name is one class on every line of both records: the model's sets, the
        # serializer's check and (Task 5) the printer agree, so a date can't print raw on a
        # line that forgot to class it.
        values = ("yes", "no", "x" * 33, "x" * 501)
        assert tuple(_affairs_cell_ok(cell, v) for v in values) == ACCEPTS[_class_of(cell)]
    ```

    After Task 3 it passes for every cell but `still_have`. Today's check reads the 4f record's sets, which Task 3's aliases widened, so the new tick, amount and shaped cells are already classed. Today's check reads `still_have` as text, so 33 characters pass.
  - `test_session_lock.py`: the `WRITES` row above. It runs only under `gate_pg.sh` (marker `postgres`), which the task gate runs. It is a guard and passes before the serializer change too (R2-16).
- [ ] **Step 2: Run them red.** `pt.sh apps/intake/tests/test_property_affairs_answers.py apps/forms/tests/test_affairs_cells.py --ds=config.settings.test -q`. Expected:
  - Task 3's four tests pass;
  - every new PATCH and read test fails. `property_affairs` isn't a serializer field yet, and DRF drops an unknown key silently, so a save replies 200 with no record, a refusal sees 200, and a read has no `property_affairs` key;
  - the cell test fails for `still_have` alone.
- [ ] **Step 3: Implement the serializer, the view and the lock row**, exactly as in Interfaces. `validate_property_affairs` follows `validate_financial_affairs`' shape (the comment "Set by the server or echoed by a read; never written from a body." above its read-only tuple, the key loop, then the value loop) with the three value checks Interfaces lists, and no pair rule. Its docstring says a message names the key, never the value; shapes, the EIN included, are stored as typed (B47); and line 27's five boxes take only `"yes"` (R-19). `PropertyAffairsField`'s docstring: "The filer's Form 107 line 13-28 answers, read from the session's record, with the date of the last change (read-only)."
- [ ] **Step 4: Run them green.**
  - Run the two files of Step 2.
  - Run `pt.sh apps/intake/tests/test_financial_affairs_answers.py apps/intake/tests/test_financial_affairs_encryption.py apps/intake/tests/test_petition_answers.py --ds=config.settings.test -q`. That covers the 4f record through `_affairs_rows(FinancialAffairsAnswers, …)`, and the session read beside the new field.
  - Run `zsh $J/ppt.sh apps/intake/tests/test_session_lock.py`.
  - Run `check` and `makemigrations --check` ("No changes detected": no model changes here).

  All pass.
- [ ] **Step 5: Lint.** Run `ruff check` on the five changed files. This task creates no file, so it runs no `ruff format --check`.
- [ ] **Step 6: Commit.**
  - `/opt/local/bin/git add backend/apps/intake/serializers.py backend/apps/intake/views.py backend/apps/intake/tests/test_session_lock.py backend/apps/intake/tests/test_property_affairs_answers.py backend/apps/forms/tests/test_affairs_cells.py`
  - `/opt/local/bin/git commit -m "Save and read Form 107 lines 13-28 through the session PATCH key property_affairs"`
- [ ] **Step 7: Gate.** `zsh $J/gate_task.sh <the commit's full sha> 4gi-t3b`. It is the full gate, with no `nofe` (Ruling 4gi-12), and its `gate_pg.sh` runs the lock test with the new `WRITES` row. Report the counts through `printf`.

---

### Task 5: The `affairs.` print table for two records (i.4a)

The printers learn lines 13–28: the 16 lists, their computed cells (D§4.2), and their new printers. The `line <= 12` guard in `record_value` goes, so every affairs row list prints through `AFFAIRS_CELLS`, counted rows only (Task 2). An unknown list or cell raises on every line (4f-R48), and a malformed date, amount or EIN prints blank (B47). No schema binds a line 13–28 key yet, so nothing a filer sees changes. Tier 1 and tier 3 stay green, and a test pins that no binding reads those lines (R1-22). This task touches no frontend file.

Rulings carried: R-3, R-9, R-10, R-11, R-12, R-21, R-22, R-47; 4f-R48; Rulings 4gi-4, 4gi-6, 4gi-10. No `OC` string ships.

**Files:**
- Modify:
  - `backend/apps/forms/services/answer_records.py`: `AFFAIRS_LIST_CELLS` (`:203-259`) gains the 16 lists; `AFFAIRS_COMPUTED_CELLS` (`:261-269`) gains theirs; `_YES_NO_CELLS` and `_EIN_CELLS` beside `_TICK_CELLS` (`:272-287`); `is_ein_shaped` beside `is_nine_digits` (`:142-144`); `KIND_WORDS` after `WHAT_HAPPENED_WORDS` (`:298-303`); `_CASE_TITLE_BOX` (`:305`) becomes `_SPLIT_BOX`; `_printer` (`:384-396`) gains two branches; the composers (`:399-470`) gain `_yes_no`, `_ein`, `_party`, `_values`, `_amounts`, `_ticked_words`, `_dates_existed`, `_status_is` and `_split_half`, while `_case_title_half` goes; `_COMPUTED_PRINTERS` and `AFFAIRS_CELLS` (`:472-490`) are built per list through `_computed`; `record_value` (`:511-534`) drops the guard;
  - `backend/apps/forms/tests/test_affairs_cells.py`: `test_the_printed_cell_table_is_the_records` and `test_each_kind_of_cell_prints_as_the_record_stores_it` (`:63-74`) become the two-record pins; `test_every_cell_name_means_one_thing_on_both_records` gains its printer half;
  - `backend/apps/forms/tests/test_answer_records.py`: the new tests; the `binding_fix` case `("affairs.l28_rows[].amount", "last_few_years_2")` (`:116`) becomes `("affairs.l28_rows[].date", "last_few_years_2")`. That is a cleanup: `binding_fix` reads only the line, so the old key stays green, but it names a cell line 28 won't have (R1-26, R-47). `test_a_form_107_line_reads_the_record_that_asks_it` (`:175-201`) is unchanged: `street` is a real cell on lines 13 and 28, and it now prints through `AFFAIRS_CELLS`.
- Frozen: `data/forms/schemas/form_107.json` (no binding), `apps/forms/services/affairs_fit.py` (its `_slot_refused` keeps the literal `"case_title"`; the per-list measure is [ii.4a]'s).

**Interfaces:**
- Consumes: `is_counted_row` (Task 2); `PropertyAffairsAnswers.LIST_CELLS` and the shared sets in `apps.intake.models` (Task 3, read by tests only: this module still imports no model); `split_at_box(text, template, box)` (`apps/forms/services/explain_split.py`, through `PDFFormFiller().check`).
- Produces, in `apps.forms.services.answer_records` (4g-ii's [ii.2b]–[ii.2d] bind these cells and [ii.4a] measures them):
  - `AFFAIRS_LIST_CELLS: dict[str, tuple[str, ...]]`: the 11 line 1–12 lists as today, then the 16 lists of Task 3's `PropertyAffairsAnswers.LIST_CELLS`, copied literally, in the same order and with the same cells.
  - `AFFAIRS_COMPUTED_CELLS: dict[str, tuple[str, ...]]`: today's entries, with `l9_rows` unchanged (`court`, `case_title_1`, `case_title_2`), plus:
    - `l13_rows`, `l14_rows`: `name_and_address`, `dates`, `values`;
    - `l16_rows`, `l17_rows`: `name_and_address`, `dates`, `amounts`;
    - `l18_rows`, `l28_rows`: `name_and_address`;
    - `l19_rows`: `trust_1`, `trust_2`;
    - `l20_rows`: `name_and_address`, `kinds`, `other_words`;
    - `l21_rows`, `l22_rows`: `name_and_address`, `access_name_and_address`;
    - `l23_rows`: `name_and_address`, `where_address`;
    - `l24_rows`, `l25_rows`: `site_name_and_address`, `unit_name_and_address`;
    - `l26_rows`: `court`, `case_title_1`, `case_title_2`, `status_pending`, `status_on_appeal`, `status_concluded`;
    - `l27_rows`: `name_and_address`, `dates_existed`.

    (`l15_rows` has none.) No computed cell shares a name with a stored cell of its list.
  - `_YES_NO_CELLS = frozenset({"still_have"})` and `_EIN_CELLS = frozenset({"ein"})`, the leaf copies of `AFFAIRS_YES_NO_CELLS` and of the shaped cell that prints as an EIN.
  - `is_ein_shaped(value: object) -> bool` (R-21): `isinstance(value, str) and re.fullmatch(r"[0-9]{2}-?[0-9]{7}", value) is not None`. It accepts the step mask's `NN-NNNNNNN` and nine bare ASCII digits. `is_nine_digits` stays Form 101's rule, unchanged. 4g-ii's [ii.4a] reads `is_ein_shaped` for `AFFAIRS_DETAIL_L27_EIN`, and [ii.4b]'s `isEinShaped` copies its pattern.
  - `KIND_WORDS: dict[str, str] = {"checking": "Checking", "savings": "Savings", "money_market": "Money market", "brokerage": "Brokerage", "other": "Other"}`: the words Form 107 prints beside line 20's boxes, in the form's order (4g-ii's `FORM_107_L20_KINDS` is pinned to it in [ii.1]).
  - `_SPLIT_BOX: dict[str, tuple[str, str]] = {"l9_rows": ("case_title", "Case title1 9a"), "l19_rows": ("trust", "Name of trust1 19"), "l26_rows": ("case_title", "Case title1 26")}`: each list's split cell and the first box it splits at (R-11). [ii.4a]'s `affairs_fit._SPLIT` reads it.
  - The printers, each `Callable[[dict], str]` over one row:
    - `_printer(cell)` gains `if cell in _YES_NO_CELLS: return _yes_no(cell)` (prints `"yes"` or `"no"` as stored, else `""`) and `if cell in _EIN_CELLS: return _ein(cell)` (prints the value with its dash removed when `is_ein_shaped`, else `""`). They go before the `last_4` branch; the other branches are unchanged.
    - `_party(name_cell: str | None, prefix: str)`: `_joined(_part(row, name_cell) if name_cell else "", _part(row, f"{prefix}street"), _part(row, f"{prefix}street_2"), _city_line(row, f"{prefix}city", f"{prefix}state", f"{prefix}zip"))`. So `access_name_and_address = _party("access_name", "access_")`, `where_address = _party(None, "where_")`, `site_name_and_address = _party("site_name", "site_")` and `unit_name_and_address = _party("unit_name", "unit_")` (R-12). `_name_and_address` and `_court` stay as they are (Rule 5).
    - `_values(row)` is `_joined(*(_amount(c)(row) for c in ("value_1", "value_2")))`, and `_amounts(row)` is the same over `("amount_1", "amount_2")`.
    - `_ticked_words(words: dict[str, str])` (Ruling 4gi-6) is `_paid_for`'s body over `words`: the form's word for each ticked cell, in the table's order, with `f"{word}: {other}"` beside a ticked Other whose `_other_words(row)` isn't blank. `_paid_for = _ticked_words(PAID_FOR_WORDS)` (unchanged output) and `_kinds = _ticked_words(KIND_WORDS)`.
    - `_dates_existed(row)`: `"From {from}"` and `"To {to}"` (the form's words, page 11), each only when its date prints through `_date`, joined by `", "`.
    - `_status_is(status: str)`: `lambda row: "true" if row.get("status") == status else ""`, so `status_pending = _status_is("pending")`, `status_on_appeal = _status_is("on_appeal")` and `status_concluded = _status_is("concluded")`.
    - `_split_half(list_name: str, index: int)`: `_case_title_half`'s body, reading `cell, box = _SPLIT_BOX[list_name]`: `split_at_box(_text(row.get(cell)), _FORM_107, box)[index]` when the text isn't empty, else `""`, with the import kept inside the printer (the module stays a leaf).
    - `_computed(list_name: str, cell: str)`: `_split_half(list_name, int(cell[-1]) - 1)` when `list_name` is in `_SPLIT_BOX` and `cell` is that list's `f"{split}_1"` or `f"{split}_2"`, else `_COMPUTED_PRINTERS[cell]`. `_COMPUTED_PRINTERS` loses `case_title_1`/`case_title_2` and gains every other new computed cell above.
  - `AFFAIRS_CELLS = {key: {**{c: _printer(c) for c in cells}, **{c: _computed(key, c) for c in AFFAIRS_COMPUTED_CELLS.get(key, ())}} for key, cells in AFFAIRS_LIST_CELLS.items()}`.
  - `record_value(session, binding)`: for every `affairs.<list>[].<cell>`, the list and cell must be in `AFFAIRS_CELLS` or it raises `ValueError("unrecognized binding: …")`, with or without a record (the guard `line <= 12` goes from `:518`). The record is still chosen by line (`:515`, kept; R-7). The rows printed are the counted rows (Task 2). A scalar `affairs.` key on any line still reads as stored (`_text`).
- Pins: `AFFAIRS_LIST_CELLS == {**FinancialAffairsAnswers.LIST_CELLS, **PropertyAffairsAnswers.LIST_CELLS}`, and the two `KEYS` sets are disjoint (R-3). `AFFAIRS_MONEY_CELLS == AFFAIRS_AMOUNT_CELLS`, `_TICK_CELLS == AFFAIRS_TICK_CELLS`, `_DATE_CELLS == AFFAIRS_DATE_CELLS`, `_STATUSES == AFFAIRS_STATUSES`, `_YES_NO_CELLS == AFFAIRS_YES_NO_CELLS`, and `_EIN_CELLS == AFFAIRS_SHAPED_CELLS - {"state", "zip", "last_4"}`, all by `test_affairs_cells.py`. `KIND_WORDS` is pinned to the form by `test_line_20s_kind_words_are_the_forms_own`.

- [ ] **Step 0: Check for drift.** Re-grep `_CASE_TITLE_BOX`, `_case_title_half` and `_COMPUTED_PRINTERS` across `backend/apps` and `data/forms/field_index/tools`. Expected: only in `answer_records.py`. Read `record_value`. Expected: Task 2's filter, and the `printed_rows = bool(is_list) and line <= 12` guard. Otherwise stop and report.
- [ ] **Step 1: Write the failing tests.**
  - `test_affairs_cells.py`:
    - `test_the_printed_cell_table_is_the_records` becomes `assert AFFAIRS_LIST_CELLS == {**FinancialAffairsAnswers.LIST_CELLS, **PropertyAffairsAnswers.LIST_CELLS}`, plus `assert not set(FinancialAffairsAnswers.KEYS) & set(PropertyAffairsAnswers.KEYS)`, plus, for each list, `set(AFFAIRS_COMPUTED_CELLS.get(key, ())) & set(cells) == set()`.
    - `test_each_kind_of_cell_prints_as_the_record_stores_it` compares each leaf copy with the shared module set, as the Pins line above lists (importing `_YES_NO_CELLS` and `_EIN_CELLS`). Its comment says the copies follow the one class table both records share.
    - `test_every_cell_name_means_one_thing_on_both_records` gains the printer half, after the serializer assertion:

      ```python
      # What the class prints for a well-formed and a malformed value (R-6, R-10).
      PRINTS = {
          "tick": (("yes", "true"), ("no", "")),
          "yes_no": (("no", "no"), ("maybe", "")),
          "status": (("on_appeal", "on_appeal"), ("open", "")),
          "amount": (("12.5", "12.50"), ("12.345", "")),
          "date": (("01/02/2026", "01/02/2026"), ("13/40/2026", "")),
          "last_4": (("1234", "1234"), ("12a4", "")),
          "ein": (("12-3456789", "123456789"), ("ab123456789", "")),
          "as_typed": (("Illinois", "Illinois"), ("6060A", "6060A")),  # state, zip, text
      }
      ```

      Each cell's print class is `tick` (`AFFAIRS_TICK_CELLS`), `yes_no`, `status`, `amount` (`AFFAIRS_AMOUNT_CELLS`), `date` (`AFFAIRS_DATE_CELLS`), `last_4`, `ein`, or else `as_typed`. For every list of `AFFAIRS_LIST_CELLS` holding the cell, `AFFAIRS_CELLS[list][cell]({cell: typed}) == printed` for both pairs.
  - `test_answer_records.py` (at the top of the file, import `AFFAIRS_CELLS`, `KIND_WORDS`, `is_ein_shaped`; `PropertyAffairsAnswers`, `AFFAIRS_DATE_CELLS` and `AFFAIRS_AMOUNT_CELLS` from `apps.intake.models`; `split_at_box` from `apps.forms.services.explain_split`; `export_state`, `load_index` and `option_text` from `apps.forms.field_index`; `FORM_107 = "b_107_0425-form.pdf"`):
    - `test_every_malformed_part_2_date_or_amount_prints_blank`, parametrized over every `(list, cell)` of `PropertyAffairsAnswers.LIST_CELLS` whose cell is in `AFFAIRS_DATE_CELLS` or `AFFAIRS_AMOUNT_CELLS`. A date cell holding `"13/40/2026"`, and then `"01/02/٢٠٢٦"`, prints `""`. An amount cell holding `"12.345"`, and then `"١٢٫٥"`, prints `""`. A second, unparametrized test, `test_a_joined_cell_leaves_out_what_prints_blank`: on `l13_rows`, `{"date_1": "13/40/2026", "date_2": "03/04/2026"}` gives `dates == "03/04/2026"`, and `{"value_1": "12.345", "value_2": "700"}` gives `values == "700.00"`; on `l16_rows`, `{"amount_1": "١٢٫٥", "amount_2": "25"}` gives `amounts == "25.00"`; on `l27_rows`, `{"from": "13/40/2026", "to": "03/04/2026"}` gives `dates_existed == "To 03/04/2026"` (R1-12).
    - `test_an_unknown_part_2_cell_raises`: `record_value(SimpleNamespace(), "affairs.l13_rows[].amount")` raises `ValueError` matching `"unrecognized binding"`, and so does `"affairs.l13_nmae[].street"` (4f-R48).
    - `test_no_form_107_binding_reads_lines_13_to_28_yet` (R1-22): the text of `data/forms/schemas/form_107.json` (`settings.BASE_DIR.parent / "data" / "forms" / "schemas" / "form_107.json"`) has no match for `r"affairs\.l(?:1[3-9]|2[0-8])_"`, so no field, sheet column or `covers` entry reads lines 13–28, and the new raise is unreachable from a filer in 4g-i. Its comment says that [ii.2b] deletes this test in the commit that adds the first part 2 binding.
    - `test_line_26_status_ticks_only_its_own_box`: with `{"status": "on_appeal"}`, `status_on_appeal` is `"true"` and `status_pending` and `status_concluded` are `""`. With `{"status": "open"}`, all three are `""`.
    - `test_line_19_trust_splits_at_its_own_first_box` (Ruling 4gi-4): `name = "Demo Family Irrevocable Living Trust of Demo Filer, dated 2019"`. First `assert split_at_box(name, FORM_107, "Name of trust1 19")[1]` (the precondition: it overflows its first box). Then `trust_1 == split_at_box(name, FORM_107, "Name of trust1 19")[0]`, and `trust_1 + " " + trust_2 == name`.
    - `test_line_26_title_splits_at_line_26s_box_not_line_9s` (Ruling 4gi-4, R1-11): `title = "Northside Demo Community Credit Union v. Demo Filer"`. First `assert split_at_box(title, FORM_107, "Case title1 9a") != split_at_box(title, FORM_107, "Case title1 26")`, so the test can't pass vacuously. Then `case_title_1 == split_at_box(title, FORM_107, "Case title1 26")[0]`, and `case_title_1 + " " + case_title_2 == title`. And line 9's own `case_title_1` for the same title still equals the `"Case title1 9a"` split.
    - `test_an_ein_prints_only_when_ein_shaped` (R-21, R1-4): through `AFFAIRS_CELLS["l27_rows"]["ein"]`, `"12-3456789"` and `"123456789"` print `"123456789"`. `"12-345678"`, `"ab123456789"`, `"123-45-6789"`, `"12 3456789"` and `"١٢-٣٤٥٦٧٨٩"` print `""`. `is_ein_shaped` agrees on each.
    - `test_still_have_prints_only_a_given_answer`: `AFFAIRS_CELLS["l21_rows"]["still_have"]` prints `""` for `{}`, `"no"` for `"no"`, `"yes"` for `"yes"`, and `""` for `"maybe"`.
    - `test_line_20_kinds_print_in_the_forms_words`: `{"savings": "yes", "other": "yes", "other_text": "Crypto wallet"}` gives `kinds == "Savings, Other: Crypto wallet"` and `other_words == "Crypto wallet"`. With `other` absent, `other_words == ""` and `kinds == "Savings"`.
    - `test_line_20s_kind_words_are_the_forms_own`, parametrized over `("checking", "check Checking 20a")`, `("savings", "check Savings 20a")`, `("money_market", "check Money market 20a")`, `("brokerage", "check brokerage 20a")` and `("other", "check other 20a")`. Each reads its own box's state (`state = next(w for w in load_index(FORM_107)[box]).on_state`) and asserts `KIND_WORDS[cell] == option_text(FORM_107, box, export_state(state))`. Savings' and Brokerage's on-state is `no` and the others' is `yes`, so a "checked means yes" reading fails (R-22). Then `list(KIND_WORDS) == ["checking", "savings", "money_market", "brokerage", "other"]`.
    - `test_a_prefixed_party_block_composes_like_a_name_and_address` (R-12): `{"access_name": "Pat Lee", "access_street": "2 Demo Plaza", "access_city": "Chicago", "access_state": "IL", "access_zip": "60601"}` gives `access_name_and_address == "Pat Lee, 2 Demo Plaza, Chicago, IL 60601"`. That equals `AFFAIRS_CELLS["l28_rows"]["name_and_address"]` of the same parts named `name`, `street`, `city`, `state`, `zip`, so the two composers agree. `where_address`, `site_name_and_address` and `unit_name_and_address` compose their own prefix's parts the same way (one assertion each).
    - `test_dates_existed_prints_only_the_parts_given`: `{"from": "10/17/2023"}` gives `"From 10/17/2023"`; `{"from": "10/17/2023", "to": "10/16/2026"}` gives `"From 10/17/2023, To 10/16/2026"`. "From" and "To" are the form's own words: page 11's text (`fitz.open(PDFS / "b_107_0425-form.pdf")`, `PDFS` imported from `apps.intake.tests.test_petition_frontend_copy`, as `test_form_107_words.py` reads it) matches `r"Dates business existed\s+From\b.*?\bTo\b"`.
- [ ] **Step 2: Run them red.** `pt.sh apps/forms/tests/test_affairs_cells.py apps/forms/tests/test_answer_records.py --ds=config.settings.test -q`. Expected:
  - both files error at collection: `ImportError while importing test module`, `cannot import name '_YES_NO_CELLS'` in `test_affairs_cells.py` and `cannot import name 'KIND_WORDS'` (or `is_ein_shaped`) in `test_answer_records.py`. Every new name is imported at the top of its file, as every import in both files is (Rule 12; 4f-i's Task 2 red was the same `ImportError` on `AFFAIRS_CELLS`). The collection error is the whole red, and no test of either file runs;
  - each new test's own reason shows only in Step 4's green run. These are the reasons the implementation must remove: the cell pins (`AFFAIRS_LIST_CELLS` lacks the 16 lists); `test_an_unknown_part_2_cell_raises` (line 13 still reads plain, so it returns `[]`); and the printer half of `test_every_cell_name_means_one_thing_on_both_records` (`KeyError` on `AFFAIRS_CELLS[list]` for every part 2 cell);
  - `test_no_form_107_binding_reads_lines_13_to_28_yet` is a guard. It would pass on today's tree, since it pins the state this PR keeps until [ii.2b], and it passes at Step 4.
- [ ] **Step 3: Implement**, exactly as in Interfaces. In `record_value`, the affairs branch becomes:

  ```python
  if namespace == "affairs.":
      line = _affairs_line(binding)
      related = "financial_affairs" if line <= 12 else "property_affairs"
      # Every affairs row list prints through AFFAIRS_CELLS; a list or cell it doesn't know is
      # a defect, refused with or without a record (R-48, now on lines 13 to 28 too).
      printed_rows = bool(is_list)
      if printed_rows and attr not in AFFAIRS_CELLS.get(key, {}):
          raise _unrecognized(binding)
  ```

  The module docstring's last sentence and the comment above `RECORD_OF_NAMESPACE` stay true; reword nothing else.
- [ ] **Step 4: Run them green.** Run the same two files. Then run `pt.sh apps/forms/tests/test_form_107_prints.py apps/forms/tests/test_fill_resolver.py apps/forms/tests/test_rule_fixes.py apps/intake/tests/test_affairs_gaps.py --ds=config.settings.test -q` (line 9's split, now through `_split_half`, and every affairs printer reader). Then run `check`. All pass.
- [ ] **Step 5: Lint.** Run `ruff check` on the three changed files.
- [ ] **Step 6: Commit.**
  - `/opt/local/bin/git add backend/apps/forms/services/answer_records.py backend/apps/forms/tests/test_affairs_cells.py backend/apps/forms/tests/test_answer_records.py`
  - `/opt/local/bin/git commit -m "Print Form 107 lines 13-28 through the affairs. namespace from their own record"`
- [ ] **Step 7: Gate.** `zsh $J/gate_task.sh <the commit's full sha> 4gi-t4a nofe` (no frontend file). Tier 1 and tier 3 judge the printing this task changed. Report the counts through `printf`.

---

### Task 6: The checks and rules for two records (i.4b)

E007 checks an `affairs.` key against the record its line names, so a misspelt part 2 cell fails `manage.py check` before 4g-ii binds anything (R-8). Lines 13–28 get their row predicates. Line 26's No gets its rule, which feeds a derived row in [ii.2d] (R-15). `_AFFAIRS_FIXES` takes each rule's step from the line in its name, so line 26's refusal links to step 11, not step 10 (R-14). `NEW_STEP_KEYS` keeps `last_few_years_2`, since this fixes split already emits it (R-38). This task touches no frontend file.

Rulings carried: R-8, R-14, R-15, R-38, R-47; Rulings 4gi-3, 4gi-7, 4gi-11. No `OC` string ships.

**Files:**
- Modify:
  - `backend/apps/forms/services/derivations.py`: `_affairs_answer`'s docstring (`:1431-1433`); `_AFFAIRS_PREDICATES` (`:1454-1457`); `_AFFAIRS_RULES` (`:1532-1548`) gains `affairs_line_26_no`; `_AFFAIRS_FIXES` (`:1550-1553`) by line; `record_step` joins the module's `answer_records` import (`:34-40`). The splices `**_AFFAIRS_RULES` (`:1757`), `**_AFFAIRS_FIXES` (`:1972`) and `**_AFFAIRS_PREDICATES` (`:2036`) are unchanged, and carry the new names into `DERIVATIONS`, `RULE_FIXES` and `PREDICATES`;
  - `backend/apps/forms/schema.py`: `_affairs_binding_error` (`:853-868`); the import of `AFFAIRS_COMPUTED_CELLS` (`:22`) gains `_AFFAIRS_LINE` (a private name, as `affairs_fit.py` imports `fill_resolver._key`);
  - tests: `backend/apps/forms/tests/test_checks.py` (`:1104` repointed, plus a new unit test), `backend/apps/forms/tests/test_rule_fixes.py` (one test), `backend/apps/forms/tests/test_affairs_cells.py`. Under Ruling 4gi-7 it gains three tests, and its imports widen: `DERIVATIONS` and `RULE_FIXES` join `PREDICATES` (`from apps.forms.services.derivations import …`), and `answer_property_affairs` joins `answer_financial_affairs` (`from apps.intake.tests.builders import …`). The `session` fixture and `_reread` it already has are reused.
- Unchanged on purpose: `NEW_STEP_KEYS` (`answer_records.py:26`) and its readers (`test_rule_fixes.py:19`, `:125`; `test_answer_records.py:20`, `:217-218`), which [ii.6a] deletes; `test_checks.py:958`'s parametrize (Ruling 4gi-11); `test_rule_fixes.py:268` (`affairs.l13_answer` → `last_few_years_2`, a field fix, true before and after).

**Interfaces:**
- Consumes: `PropertyAffairsAnswers.KEYS`/`LIST_CELLS` (Task 3); `AFFAIRS_COMPUTED_CELLS` (Task 5: E007 accepts a cell the record stores or composes); `record_step(binding) -> str` (`answer_records.py:551-562`); `_AFFAIRS_LINE = re.compile(r"l([1-9]\d*)_")` (`answer_records.py:29`).
- Produces, in `apps.forms.services.derivations` (4g-ii's [ii.2b]–[ii.2d] gate each row box with its line's predicate, and bind line 26's No to the rule):
  - `_AFFAIRS_PREDICATES = {**{f"affairs_l{n}_rows": _affairs_rows_under_yes(n) for n in (2, 5, 7, 8, 9, 10, 11, *range(13, 29))}, "affairs_l6_rows": _affairs_l6_rows}`. So `PREDICATES["affairs_l13_rows"]` … `PREDICATES["affairs_l28_rows"]` are each `(session, answer_cache=None) -> bool`, True exactly when that line's `l<n>_answer` is `"yes"`. `_affairs_answer` reads either record by line, through `record_value`, and its docstring says so: "A Form 107 answer key, read from the record its line names, as text; "" when unanswered or with no record (4f-i, 4g-i)."
  - `_AFFAIRS_RULES["affairs_line_26_no"] = lambda s: "true" if _affairs_answer(s, "l26_answer") == "no" else ""`. It is the rule of a derived single box (`check26@11:T18`, [ii.2d]): `"true"` ticks it, and `""` prints nothing, never a No the filer didn't give.
  - `_AFFAIRS_FIXES: dict[str, dict[str, str]] = {name: _affairs_fix(name) for name in _AFFAIRS_RULES}`, with:

    ```python
    # A Form 107 rule's line, from its name: affairs_l<n>_… or affairs_line_<n>_… (R-14).
    _AFFAIRS_RULE_LINE = re.compile(r"affairs_(?:line_|l)(\d+)_")


    def _affairs_fix(name: str) -> dict[str, str]:
        """The step that asks a Form 107 rule's line: line 3's answers are Schedule H line 2's,
        asked on the Codebtors step; every other is step 10's up to line 12 and step 11's above
        (record_step's split). A name with no line is a defect, refused at import."""
        if name.startswith("form_107_line_3_"):
            return {"step": "codebtors"}
        match = _AFFAIRS_RULE_LINE.match(name)
        if match is None:
            raise ValueError(f"no Form 107 line in the rule name {name!r}")
        return {"step": record_step(f"affairs.l{match[1]}_answer")}
    ```

    Every 4f-ii rule name matches (`affairs_l4_…`, `affairs_l5_…_year`, `affairs_line_5_no`, `affairs_l6_…_answer`, and `form_107_line_3_no`/`_yes`), so no 4f fix changes.
- Produces, in `apps.forms.schema` (4g-ii's generator test runs E007 over every part 2 binding):
  - `_affairs_binding_error(binding: str) -> str | None`:

    ```python
    def _affairs_binding_error(binding: str) -> str | None:
        """Why an affairs. binding names no value its line's record stores or composes, or None
        when it does: lines 1 to 12 are FinancialAffairsAnswers', 13 to 28 PropertyAffairsAnswers'
        (4g-i, R-8). A key with no line, or another line, is checked against lines 1 to 12's."""
        from apps.intake.models import (  # here, as the two checks above
            FinancialAffairsAnswers,
            PropertyAffairsAnswers,
        )

        key, is_list, attr = binding.removeprefix("affairs.").partition("[].")
        line = _AFFAIRS_LINE.match(key)
        part_2 = line is not None and 13 <= int(line[1]) <= 28
        record = PropertyAffairsAnswers if part_2 else FinancialAffairsAnswers
        if key not in record.KEYS:
            return f"not a key {record.__name__} asks"
        cells = record.LIST_CELLS.get(key)
        # … the three checks below are today's, unchanged
    ```

    The three remaining messages are unchanged: `"{key!r} is a row list, so its binding names a cell"`, `"{key!r} is not a row list"`, and `"{attr!r} is not a cell of the {key!r} rows"` (the stored cells plus `AFFAIRS_COMPUTED_CELLS.get(key, ())`). Ruling 4gi-3: a key with no line, or a line outside 1–28, keeps `"not a key FinancialAffairsAnswers asks"`.

- [ ] **Step 0: Check for drift.** Read `_AFFAIRS_PREDICATES`, `_AFFAIRS_RULES`, `_AFFAIRS_FIXES` and the three splices in `derivations.py`, and `_affairs_binding_error` in `schema.py`. Expected: as cited, with `_AFFAIRS_FIXES` sending every non-`form_107_` name to `last_few_years_1`. Otherwise stop and report.
- [ ] **Step 1: Write the failing tests.**
  - `test_checks.py`: in `test_an_affairs_binding_naming_no_stored_or_computed_cell_is_a_startup_error`'s parametrize, the case `("affairs.l13_answer", "'affairs.l13_answer': not a key FinancialAffairsAnswers asks")` is replaced by two cases:
    - `("affairs.l13_rows[].amount", "'affairs.l13_rows[].amount': 'amount' is not a cell of the 'l13_rows' rows")` (a 4f cell name, so an either-record check would pass it; R-8);
    - `("affairs.l13_nmae", "'affairs.l13_nmae': not a key PropertyAffairsAnswers asks")`.

    The case moves in this commit because the E007 change makes the old case pass (R-47). Add beside it (Ruling 4gi-11):

    ```python
    @pytest.mark.parametrize(
        "binding",
        [
            "affairs.l13_answer",
            "affairs.l27_llc",
            "affairs.l13_rows[].description",
            "affairs.l26_rows[].status_pending",
            "affairs.l19_rows[].trust_2",
        ],
    )
    def test_a_part_2_key_its_record_holds_passes_the_affairs_check(binding):
        # Lines 13 to 28 are PropertyAffairsAnswers' (R-8): a stored or composed cell of theirs
        # passes E007, so 4g-ii's bindings meet the check the record actually holds.
        assert _affairs_binding_error(binding) is None
    ```

    Import `_affairs_binding_error` from `apps.forms.schema`.
  - `test_rule_fixes.py` (import `record_step` from `apps.forms.services.answer_records`, and `_AFFAIRS_RULES` from `apps.forms.services.derivations`):

    ```python
    def test_each_form_107_rule_links_to_the_step_that_asks_its_line():
        # R-14: a refusal from a line 13-28 rule must open step 11, where the line is asked;
        # sending it to step 10 strands the filer on the wrong step.
        assert RULE_FIXES["affairs_line_26_no"] == {"step": "last_few_years_2"}
        assert RULE_FIXES["affairs_line_5_no"] == {"step": "last_few_years_1"}
        assert RULE_FIXES["form_107_line_3_no"] == {"step": "codebtors"}
        for name in _AFFAIRS_RULES:
            match = re.match(r"affairs_(?:line_|l)(\d+)_", name)
            if match:
                assert RULE_FIXES[name] == {
                    "step": record_step(f"affairs.l{match[1]}_answer")
                }, name
    ```
  - `test_affairs_cells.py` (Ruling 4gi-7; import `DERIVATIONS` and `RULE_FIXES` beside `PREDICATES`, and `answer_property_affairs` beside `answer_financial_affairs`):

    ```python
    @pytest.mark.parametrize("line", range(13, 29))
    def test_a_part_2_rows_predicate_is_its_lines_yes(line, session):
        # A line 13-28 row prints only under its own line's Yes (D§4.3).
        name = f"affairs_l{line}_rows"
        assert PREDICATES[name](session) is False  # no record
        answer_property_affairs(session, **{f"l{line}_answer": "no"})
        assert PREDICATES[name](_reread(session)) is False
        answer_property_affairs(session, **{f"l{line}_answer": "yes"})
        assert PREDICATES[name](_reread(session)) is True


    def test_line_26s_no_ticks_only_under_no(session):
        # R-15: the form's own No box, ticked only by the filer's No; never by absence.
        rule = DERIVATIONS["affairs_line_26_no"]
        assert rule(session) == ""
        answer_property_affairs(session, l26_answer="yes")
        assert rule(_reread(session)) == ""
        answer_property_affairs(session, l26_answer="no")
        assert rule(_reread(session)) == "true"


    def test_line_26s_no_rule_is_registered_for_a_derived_row():
        # R1-3: a derived row's rule reaches DERIVATIONS and RULE_FIXES through the splices.
        assert "affairs_line_26_no" in DERIVATIONS
        assert RULE_FIXES["affairs_line_26_no"] == {"step": "last_few_years_2"}
    ```
- [ ] **Step 2: Run them red.** `pt.sh apps/forms/tests/test_checks.py apps/forms/tests/test_rule_fixes.py apps/forms/tests/test_affairs_cells.py --ds=config.settings.test -q`. Expected failures:
  - the two repointed E007 cases (today `affairs.l13_rows[].amount` and `affairs.l13_nmae` are refused as "not a key FinancialAffairsAnswers asks");
  - `test_a_part_2_key_its_record_holds_passes_the_affairs_check` for every binding (same reason);
  - `test_each_form_107_rule_links_to_the_step_that_asks_its_line` (`KeyError: 'affairs_line_26_no'`);
  - `test_a_part_2_rows_predicate_is_its_lines_yes` for every line (`KeyError`);
  - both line 26 rule tests.
- [ ] **Step 3: Implement**, exactly as in Interfaces. The comment above `_AFFAIRS_PREDICATES` becomes "Form 107 lines 2, 5, 7-11 and 13-28's rows print only under their own Yes (4f-i, 4g-i, D§4.3), and line 6's only for the question they were given under." The comment above `_AFFAIRS_FIXES` becomes "Line 3's answers are Schedule H line 2's, asked on the Codebtors step; every other rule's step is the one that asks its line (R-14)." Replace "Lines 13 to 28 have no record until 4g" in `_affairs_binding_error`'s docstring as shown. Change nothing else in either file.
- [ ] **Step 4: Run them green.** Run the same three files, then `pt.sh apps/forms/tests/test_answer_records.py apps/forms/tests/test_form_107_prints.py apps/forms/tests/test_form_107_schema.py --ds=config.settings.test -q`, then `check` (E007 runs over every live schema; `form_107.json` names no part 2 key, so nothing new is refused). All pass.
- [ ] **Step 5: Lint.** Run `ruff check` on the five changed files.
- [ ] **Step 6: Commit.**
  - `/opt/local/bin/git add backend/apps/forms/services/derivations.py backend/apps/forms/schema.py backend/apps/forms/tests/test_checks.py backend/apps/forms/tests/test_rule_fixes.py backend/apps/forms/tests/test_affairs_cells.py`
  - `/opt/local/bin/git commit -m "Check Form 107 lines 13-28's keys against their own record, and link their rules to step 11"`
- [ ] **Step 7: Gate.** `zsh $J/gate_task.sh <the commit's full sha> 4gi-t4b nofe` (no frontend file). Report the counts through `printf`.

---

### Task 7: 4g-i docs, Plane, the PR gate (i.5)

Rulings carried: D§11.3 (4g-i rows), D§11.4 (4g-i items), Ruling 4gi-8. No `OC` string ships.

**Files:**
- Modify:
  - `CLAUDE.md` (re-grep each anchor by its gotcha's bold title; the line numbers are af42acb's):
    - "**Saves lock the session**" (`:28`): the session PATCH's lock covers `property_affairs` beside `financial_affairs`, and the lock test's `WRITES` holds the `property_affairs` PATCH;
    - "**Forms need a completed intake**" (`:34`): `property_affairs` joins the session PATCH keys that reopen a completed intake, after `financial_affairs`, under the same echoed-`answered_on` rule;
    - "**Schemas are checked at startup**" (`:40`): `is_money_binding`'s `affairs.` money cells are `AFFAIRS_MONEY_CELLS`, now `paid`, `owed`, `amount`, `value`, `value_1`, `value_2`, `amount_1`, `amount_2` and `balance`; `_affairs_binding_error` checks a key against the record its line names (`FinancialAffairsAnswers` for lines 1–12, `PropertyAffairsAnswers` for 13–28, and lines 1–12's for a key with no line);
    - "**Blank, not 0.00, on the forms**" (`:43`, the Form 107 paragraph): a row prints only when it counts (`is_counted_row`), so a blank row takes no slot, makes no sheet and ticks no `check29`, and row numbers count printed rows; an EIN prints only when EIN-shaped (two digits, an optional dash and seven, `is_ein_shaped`), as nine digits; a date only in ASCII digits;
    - "**Form 107's answers (lines 1–12)**" (`:83`): the cell classes are the shared `AFFAIRS_*_CELLS` sets in `models.py`, one class per name on both records; the sentence "lines 13–28 have no record until 4g, so their keys fail it and stay `answer:` bindings" becomes "lines 13–28's keys are checked against `PropertyAffairsAnswers` (4g-i) and stay `answer:` bindings until 4g-ii binds them"; dates read ASCII digits only (DIG-561); `is_counted_row` decides a counted row (DIG-560);
    - a new gotcha after it, "**Form 107's answers (lines 13–28)**": `PropertyAffairsAnswers` (intake `0052`, one-to-one, `related_name="property_affairs"`, table `property_affairs_answers`, one encrypted JSON column and `answered_on`), its 37 keys by line, the five line 27 boxes (`l27_sole_proprietor`, `l27_llc`, `l27_partner`, `l27_officer`, `l27_owner`, each `"yes"` or absent), `still_have` (`"yes"`/`"no"`, absent while unanswered), line 17's 11 cells (no `email`, no `payer`), store-then-flag with the hard ceilings (500, 32, 100 rows), `merge` with no prune and no year label, the PATCH key `property_affairs` with `"Not a Form 107 line 13-28 answer: {key}."`, the read-only `answered_on` (each record stamps only its own; no `fill_year`), reopen and lock, `answer_property_affairs`, and that no step asks it, no binding reads it and no gap names it yet (4g-ii);
    - "**Form 107's step 10**" (`:84`): "a text too long for its box named by its row's place in its list" becomes "a text too long for its box named by its row's place among the rows that count (`is_counted_row`, DIG-560; under G16 (a) a row's legend on screen still numbers every row held)". Task 2 changes that numbering;
    - the File Map: `apps/intake/models.py`'s list gains `PropertyAffairsAnswers`; the `answer_records.py` line names `is_counted_row`, `is_ein_shaped`, `KIND_WORDS` and `_SPLIT_BOX`; the `builders.py` line gains `answer_property_affairs` (Form 107 lines 13–28's answers, through the record's own `merge`; no default yet).

    These sentences stay unchanged (grepped at af42acb for "T4-BLANK-ROW", "all-blank row" and "prints a sheet of empty"):
    - `:72` ("**Autosave sends only real edits**", step 1's `petition_answers`: "each list without its all-blank rows");
    - `:84` (step 10's `affairsBody`: "each list without its all-blank rows … and a list with no non-blank row left as null").

    Both describe request bodies, which still drop all-blank rows. No CLAUDE.md sentence names T4-BLANK-ROW or says a blank row prints.
  - `docs/superpowers/specs/2026-11-18-forms-step4-design.md`: a block headed `## Spec amendment, 4g-i (as built)`, after the 4f-ii block's `### Counsel` (S:1259-1261) and before the closing `<!-- prettier-ignore-end -->` (only the marker moves down; no line above changes; Ruling 4gi-8). It opens with the split (G13: 4g-i is the record, the plumbing and the fold-ins; 4g-ii is step 11 and Form 107 lines 13–28; 4g-ii is stacked on 4g-i and rebased after the squash, H10). Then it lists each item of "Corrections to the spec" group A below, with its authority.
- [ ] **Step 1: Edit** CLAUDE.md. Then run `pt.sh apps/intake/tests/test_claude_md_asset_order.py --ds=config.settings.test -q`, and prettier `--check` on CLAUDE.md.
- [ ] **Step 2: Append** the spec block, then run prettier `--check` on the spec (the file is wrapped in prettier-ignore).
- [ ] **Step 3: Commit.**
  - `/opt/local/bin/git add CLAUDE.md docs/superpowers/specs/2026-11-18-forms-step4-design.md`
  - `/opt/local/bin/git commit -m "Document Form 107's second record (4g-i)"`
- [ ] **Step 4: The PR gate.** It runs here, and again, unchanged, after the final review's fix wave:
  - `zsh $J/gate_task.sh <head sha> 4gi-pr`: the full backend run with the slow tests, ruff, `check`, `makemigrations --check`, the full vitest run, lint and typecheck, then `gate_pg.sh` (the lock test, with the `property_affairs PATCH` row);
  - then, with no gate running, `zsh $J/e2e-one.sh all 4gi-pr` (all 8 specs: every journey still reaches Review, and Maria downloads Form 107, whose blank-row printing Task 2 changed);
  - `known_defects.json` is `[]`; `ASSERTED_CASES` is 2079; `/opt/local/bin/git log develop..HEAD` shows no trailer naming an agent.

  Report each count through a one-line `printf`. DIG-523 is reported as the known local failure. Skips are named (`TestRealJvmContract` skips without `java` on PATH).

  **The fix wave's branch.** The controller commits the fix wave on `feat/forms-step4g-i`. If 4g-ii has branched in this worktree (its Pre-flight 1), it does so between two 4g-ii tasks, on a clean tree (anything uncommitted goes in a WIP commit on `feat/forms-step4g-ii`, never a stash, since the stash stack is shared): `/opt/local/bin/git switch feat/forms-step4g-i`, the fixes committed by explicit path, this step re-run, then `/opt/local/bin/git switch feat/forms-step4g-ii`. 4g-ii's `I_HEAD` stays the head it branched from, not this branch's final head: the fixes reach 4g-ii only through the squash and its `rebase --onto develop <I_HEAD>`, which replays 4g-ii's own commits alone.
- [ ] **Step 5: List the Plane items for the controller**, who files them (D§11.4):
  - a comment on DIG-561 and on DIG-560 closing each with its commit (Task 1's; Task 2's);
  - DIG-563 gains R-28's residual under G16 (a): on steps 10 and 11, a row's legend and its gap sentence's number can differ while a blank row sits above a typed one, until the blank row is removed or the step reloads (the body drops all-blank rows);
  - a new item, "Form 101's EIN, ITIN and other-SSN checks accept any nine digits around any separators": `is_nine_digits` reads digits through any non-digit, so `"ab123456789"` and `"123-45-6789"` pass as an EIN on Form 101 line 4. 4g's `is_ein_shaped` is Form 107's alone and leaves Form 101 unchanged (R-21, R1-4).
- [ ] **Step 6: The PR body** (for the controller, who opens the PR into develop after the final review; the owner squash-merges it). It states:
  - what a filer could see: a blank row an API client stored on lines 1–12 no longer prints a slot, a sheet row or `check29`'s Yes; a date written with another script's digits (Form 107, Form 101's earlier and pending cases, Form 122A-1Supp's service dates) prints blank with a detail, and such a Supp date refuses Form 122A-1Supp at Generate until it is fixed (R2-6);
  - the six personas' Form 107 is unchanged (tier 3);
  - 4g-i prints nothing new on any form a filer can reach: no binding reads lines 13–28 (`test_no_form_107_binding_reads_lines_13_to_28_yet`), so the new raise on an unknown line 13–28 cell is unreachable (R1-22, R1-33);
  - the owner-visible cost under G16 (a): the legend-versus-gap-number difference while a blank row sits above a typed one;
  - H10: 4g-ii is built on this branch's head and rebased onto develop after the squash, so its PR opens after this one merges.

## Self-review

Run against D§10 [i.1]–[i.5], D§8, D§11.3 and §11.4, and the owner's G10, G13 and G16, after writing.

**Coverage.** Every bullet of D§10's 4g-i tasks maps to a step:
- [i.1]: Task 1 (the pattern, the case-file case, and the three named tests with R2-6's petition pins).
- [i.2]: Task 2 (`is_counted_row`, the printer, `_counted`, both numberings, the browser numbering, the three cases, and the six named tests). G16 (a) is applied: no `AffairsRows.tsx` change, and the step test's legend half is a guard.
- [i.3]: Tasks 3 and 4 (Ruling 4gi-12).
  - Task 3: the shared sets with all three twins in one commit, the record, `0052`, the builder, the ciphertext test, and the record's own tests. Those are D§10's `test_a_null_removes_an_answer` and `test_answered_on_moves_only_when_answers_change` (through the builder), plus `test_a_key_the_record_doesnt_ask_changes_nothing` and `test_the_two_records_share_their_ceilings`.
  - Task 4: the serializer's whole §3.4, the view, the lock row, and every other named test, plus `test_a_bad_part_2_body_is_a_400_naming_the_key_not_the_value` and `test_the_record_rides_on_the_session_read`. So every production change in the two tasks, `select_related` included, has a test that fails without it.
- [i.4a]: Task 5 (the 16 lists, the computed cells, every new printer, `_SPLIT_BOX`, the guard dropped, the union pins, the `:116` cleanup, and every named test).
- [i.4b]: Task 6 (the predicates, `affairs_line_26_no`, the fixes by line, E007 per record, the repointed `:1104`, and Ruling 4gi-11's unit test).
- [i.5]: Task 7 (D§11.3's rows plus the lock and reopen lists, the step 10 numbering sentence, the spec block, the Plane items, the gates, and the PR body).

D§8's classes 1–5, the parts 4g-i owns, are each pinned (Review Focus).

**Red windows (R-51).** Each pinned pair changes together:
- Task 3 widens the model's sets, `answer_records`' `_TICK_CELLS` and `AFFAIRS_MONEY_CELLS`, and the browser's `AMOUNT_CELLS` in one commit. `test_affairs_cells.py`'s two cell pins and `test_affairs_frontend_copy.py::test_the_boxes_each_detail_reads_are_the_servers` stay green.
- Task 4 changes no pinned twin. Its cell test holds `_affairs_cell_ok` to the sets Task 3 laid down.
- Task 5 changes `AFFAIRS_LIST_CELLS` and its pin together.
- Task 6 changes E007 and `test_checks.py:1104` together.
- `NEW_STEP_KEYS` survives 4g-i (R-38), since Task 6's fixes emit `last_few_years_2`.
- No commit touches `form_107.json`, so tier 2's 2079 holds.
- `AMOUNT_CELLS` stays unexported (`_quoted_strings` reads `^const`). The `^(?:export )?const` widening is [ii.4b]'s.

**Expected-failure honesty.** These halves pass on today's tree by design (or would, where a collection error or an earlier failing case stops the red run), and each step says so:
- Task 1: the browser half of the date case;
- Task 2: the `f107_l12` halves, the browser's `isBlankPetitionRow` test, the tick-only case, and the step test's legend assertion;
- Task 4: the `WRITES` row (R2-16), and the status and row halves of `test_an_echoed_answered_on_alone_saves_nothing_and_reopens_nothing` (its reply half fails first);
- Task 5: `test_no_form_107_binding_reads_lines_13_to_28_yet`.

Every other new test fails first.

**Names across tasks.**
- `is_counted_row` (Task 2) is read by Task 5's `record_value` without the guard.
- `AFFAIRS_*` (Task 3) is read by Task 5's pins and Task 4's serializer.
- `PropertyAffairsAnswers` (Task 3) is read by Task 4's validator and save. Its `LIST_CELLS` is copied literally into Task 5's `AFFAIRS_LIST_CELLS`, and the union pin holds them equal.
- `answer_property_affairs` (Task 3) is used by Task 3's own tests and by Task 6's predicate tests.
- `AFFAIRS_COMPUTED_CELLS` (Task 5) is read by Task 6's E007 (`status_pending`, `trust_2` in its passing test). `_SPLIT_BOX`'s keys are the `AFFAIRS_COMPUTED_CELLS` lists with split halves (`l9_rows`, `l19_rows`, `l26_rows`).

**Placeholders.** None. The line 26 and line 19 literals are measured (Ruling 4gi-4). The 4g-ii signatures are written out in each task's Interfaces block.

**Residuals left as they are** (named, not fixed here):
- JavaScript's `trim()` also strips U+FEFF, which Python's `strip()` keeps. So a row holding only a byte-order mark counts on the server and not in the browser. Only an API client can store one; no case pins it.
- `affairs_fit._slot_refused`'s literal `"case_title"` and `_sheet_refused`'s `next()` stay until [ii.4a] (R-13). No part 2 list is measured in 4g-i, so neither is reachable with a part 2 row.

## Corrections to the spec (the spec is amended only by Task 7's appended block)

**Group A: recorded in Task 7's 4g-i block** (D§10 [i.5]'s list, with S:428 added for the record 4g-i builds; Ruling 4gi-8):

- **S:519** ("`resolve_binding` reads the two records as one merged dict") → per-line routing: `record_value` takes the record from the line in the key (`financial_affairs` for 1–12, `property_affairs` for 13–28), and E007 checks a key against its own line's record. Authority: CR C3; R-7, R-8. Recorded here, not in [ii.8] as D§7.0's R-7 says, since D§10 [i.5] puts it in 4g-i's block.
- **S:428** (the second record's keys) → `l13_answer`, `l13_rows` … `l26_answer`, `l26_rows`; `l27_answer`, the five connection boxes `l27_sole_proprietor`, `l27_llc`, `l27_partner`, `l27_officer`, `l27_owner` (each `"yes"` or absent), `l27_rows`; `l28_answer`, `l28_rows`; and the cells by line as D§3.3 fixes them (line 17 has 11: no `email`, no `payer`). Amounts, dates, last 4 and EIN are strings stored as typed up to 32 characters, and print blank when malformed (B47, as 4f-i amended for lines 1–12). Only hard ceilings refuse (500, 32, 100 rows). Each record stamps only its own `answered_on`. Part 2 has no year label, no debt prune and no `fill_year`. Authority: CR P10, P12; R-17, R-19; 4f-ii as built.
- **The cell classes** (S:428's "amounts as decimal strings, dates as `MM/DD/YYYY`", as 4f-i amended it) → one class per cell name on both records: module-level `AFFAIRS_TICK_CELLS`, `AFFAIRS_YES_NO_CELLS`, `AFFAIRS_STATUSES`, `AFFAIRS_AMOUNT_CELLS`, `AFFAIRS_DATE_CELLS` and `AFFAIRS_SHAPED_CELLS`, aliased by both records, with no mixin; the prefixed `*_state`/`*_zip` cells are text cells. Authority: CR P4; R-6.
- **The 4f-ii block's "An all-blank row past a group's capacity (T4-BLANK-ROW …) The fix, left for later"** (S:1255) → fixed: `is_counted_row` decides a counted row for printing, sheets, `check29`, step 10's details and both too-long numberings. Under G16 (a), the step's row legends number the rows on screen, and gap sentences, Review, the forms, sheets and `check29` number counted rows. Authority: G10, G16; R-28 (DIG-560).
- **Dates** (every MM/DD/YYYY rule in S and its blocks) → ASCII digits only, on Form 107, Form 101 and Form 122A-1Supp alike. A stored date written with another script's digits prints blank with its detail, and a Supp service date so written refuses Form 122A-1Supp at Generate until it is fixed. Authority: G10; R-27, R2-6 (DIG-561).
- **The fixes split** → a Form 107 rule's step comes from the line in its name (`affairs_l<n>_…`, `affairs_line_<n>_…`): `last_few_years_1` up to line 12, `last_few_years_2` above; line 3's `form_107_line_3_*` → `codebtors`. S:519's `binding_fix` clause holds as written. `NEW_STEP_KEYS` keeps `last_few_years_2` until 4g-ii adds the step (spec M9 is met there). Authority: CR P8; R-14, R-38.
- **Counts:** intake migration `0052_property_affairs_answers`; `ASSERTED_CASES` unchanged at 2079.

**Group B: recorded by 4g-ii's block, not 4g-i's** (listed so the controller sees none is lost): S:209 (one module, two gap functions), S:237 (the progress row's breakpoint), S:367 (line 17's words), S:377 (line 27's note, G5), S:648 (the carried bindings' count), S:754 (the personas' step 11 rows), S:813 (`check29` and 4g's groups), and S:160/S:259 (`LINE_12_FEEDS_107` reworded, G15).

## Out of scope

- **4g-ii** (`feat/forms-step4g-ii`, its own plan): every `OC` string (the words, [ii.1]); `build_form_107.py` for lines 13–28 and page 12, the sidecar's deletion, the eight `FormAnswer` predicates' removal, the image check, `form_107.limits.json`'s 95 new caps and `affairsLimits.ts`, `ASSERTED_CASES` re-derived ([ii.2a]–[ii.2d]); the EIN match filter under G14 (`_secret_numbers`, [ii.2d]'s first commit) and `AFFAIRS_DETAIL_L27_EIN_SAME` (R-49 calls it `…_MATCHES`; G14's name wins, [ii.4a]); `PART_1`/`PART_2`, `property_affairs_step_gaps`, the part-aware `affairs_fit` with `_SPLIT` reading `_SPLIT_BOX`, and `propertyGapCases.json` ([ii.4a]); `propertyGaps.ts`, the exported helpers, `isEinShaped` and the `PropertyAffairs` types ([ii.4b]); `LastFewYears2Step.tsx`, `propertyBody`, `laterIsoDate` and the pending card ([ii.5]); the 11 → 12 shift with intake `0053`, `WIZARD_STEPS`, `NEW_STEP_KEYS`' deletion ([ii.6a]); the journeys and briefs ([ii.6b]); the twelve-column progress row ([ii.6c]); `PROPERTY_AFFAIRS_DEFAULTS`, the seed, tier 3, the readback and the splice ([ii.7]); 4g-ii's docs ([ii.8]).
- **4i:** `/ask/form_107` and the old plaintext Form 107 `FormAnswer` rows; the paid-help pair from `PetitionAnswers`; Form 101 line 15's certificate answer; SOFA's three tables dropped.
- **4j:** `has_insider_payments` (G10).
- **Left in Plane:** DIG-564 (the untrimmed length rule, and `_sheet_refused`'s alone-measure; G10).
- Nothing in 4g-i deploys a new screen. H9 (every completed session refused until step 11 is answered) arrives with 4g-ii's splice.

<!-- prettier-ignore-end -->
