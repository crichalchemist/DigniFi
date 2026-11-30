<!-- prettier-ignore-start -->

# Forms step 4g-ii: Step 11 and Form 107 lines 13–28 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

> **Stacked on 4g-i.** This plan starts from the head of `feat/forms-step4g-i` (PR 4g-i, `docs/superpowers/plans/2026-11-29-forms-step4g-i.md`) once that PR is open and its gate is green, and is rebased onto develop after the owner squash-merges 4g-i (H10, G13). "Pre-flight" says who does what. No task branches, rebases, pushes or merges.

**Goal:** A new wizard step 11, "The last few years, part 2" (`last_few_years_2`), asks Form 107 lines 13–28 in the form's words and saves them through 4g-i's encrypted `PropertyAffairsAnswers`. Form 107 lines 13–28 and page 12 print from those answers, on a schema `build_form_107.py` writes whole, with no carried sidecar; rows past the form's boxes print on 16 new attached sheets, which `check29` counts. The step's unanswered lines are 16 gates in Complete's list, after step 10's. Review moves to step 12, the progress row takes twelve columns, and every persona answers step 11 (G1).

**Architecture:**

- **Two records, one namespace (R-3, R-4, R-7):** `record_value` takes the record from the line; step 10 saves `financial_affairs`, step 11 `property_affairs`, neither body carrying the other's keys.
- **One tool writes the whole form (R-2, R-24):** `build_form_107.py` writes every binding, addendum row, crop-checked evidence and cap; the paid-help pair moves byte for byte into `PAGE_12_KEPT` for 4i.
- **One module, two gap functions (R-16):** `affairs.py` and `affairs_fit.too_long` read their tables through an `AffairsPart`; the browser's copy, `propertyGaps.ts`, is pinned by `propertyGapCases.json`.
- **No browser-only state beyond `_key` (R-37).**

**Tech Stack:** No new dependency (Django 5.0 + DRF, pytest-django, pypdf 6.13 and PyMuPDF, React 19 + Vite + TypeScript, vitest + MSW + vitest-axe, Playwright).

**Spec:** `docs/superpowers/specs/2026-11-18-forms-step4-design.md` (`S:line`), as amended by its 4f-i, 4f-ii and 4g-i blocks. **Design:** `.superpowers/plan-4g/plan-design.md` (`D§n`), round 2, breakdown B (§10, [ii.1]–[ii.8]); `R-n` are D§7.0's rulings, `R1-n`/`R2-n` the rounds' in `plan-design-dispositions.md`. Authorities, highest first: `owner-decisions.md` (`OD`, G1–G16); `owner-copy.md` (`OC`, G12, with §6's G14 and G15 words); D's "The owner's answers to §13.1"; D; the spec; CLAUDE.md.

**Line cites** are "(at af42acb)", read on develop `af42acb`. **Re-verify after the rebase**: 4g-i moves lines in `answer_records.py`, `affairs.py`, `affairs_fit.py`, `derivations.py`, `schema.py`, `models.py`, `serializers.py`, `builders.py` and `affairsGaps.ts`, and each task moves the lines after it. The symbol beside a cite rules; each task re-greps before editing.

### Consumes from 4g-i (each name from 4g-i's Interfaces "Produces" blocks, verbatim)

| Name | Where | 4g-i task |
|---|---|---|
| `is_mm_dd_yyyy(value: object) -> bool` (ASCII digits only) | `apps/forms/services/answer_records.py` | 1 |
| `is_counted_row(row: object) -> bool` | `answer_records.py` | 2 |
| `_answer_rows(session, group, count, answer="yes", tail=())` (test helper; Task 3's record-aware rewrite keeps `tail`) | `backend/apps/forms/tests/test_form_107_prints.py` | 2 |
| `AFFAIRS_TICK_CELLS`, `AFFAIRS_YES_NO_CELLS`, `AFFAIRS_AMOUNT_CELLS`, `AFFAIRS_DATE_CELLS`, `AFFAIRS_SHAPED_CELLS` (`frozenset[str]`), `AFFAIRS_STATUSES` (`tuple[str, ...]`) | `apps/intake/models.py`, module level | 3 |
| `PropertyAffairsAnswers` (`KEYS`, `YES_NO_KEYS`, `TICK_KEYS`, `LIST_CELLS`, the six class aliases, `TEXT_CEILING`, `SHAPED_CEILING`, `ROW_CEILING`, `get_answers()`, `merge(sent)`) | `models.py` | 3 |
| `answer_property_affairs(session, **answers) -> PropertyAffairsAnswers` | `apps/intake/tests/builders.py` | 3 |
| session PATCH key and read `property_affairs`; `PropertyAffairsField`; `_save_property_affairs`; `PROPERTY_AFFAIRS_READ_ONLY`; `validate_property_affairs`; `_affairs_rows(record, key, rows)`; `_affairs_cell_ok(cell, value)` | `apps/intake/serializers.py` | 4 |
| `select_related(..., "financial_affairs", "property_affairs")` | `apps/intake/views.py` | 4 |
| `"property_affairs PATCH"` row of `WRITES` | `apps/intake/tests/test_session_lock.py` | 4 |
| `AFFAIRS_LIST_CELLS` (both records' lists), `AFFAIRS_COMPUTED_CELLS`, `AFFAIRS_MONEY_CELLS`, `_TICK_CELLS`, `_YES_NO_CELLS`, `_EIN_CELLS`, `is_ein_shaped(value: object) -> bool`, `KIND_WORDS`, `_SPLIT_BOX`, `AFFAIRS_CELLS` | `answer_records.py` | 3, 5 |
| `affairs_l13_rows` … `affairs_l28_rows` (predicates), `affairs_line_26_no` (rule), `_AFFAIRS_FIXES` by line | `apps/forms/services/derivations.py` | 6 |
| `_affairs_binding_error(binding: str) -> str \| None`, checked per record | `apps/forms/schema.py` | 6 |
| `NEW_STEP_KEYS = ("last_few_years_2",)`, kept (R-38) | `answer_records.py` | unchanged |

Also from 4g-i's text: the test `test_answer_records.py::test_no_form_107_binding_reads_lines_13_to_28_yet` (Task 3 deletes it); `test_form_107_prints.py::test_a_blank_row_stored_past_the_boxes_makes_no_sheet` and its `_capacity(group)`, parametrized over `GROUPS`, which Tasks 3–5 grow; and 4g-i Task 5's computed cells, which Tasks 3–5 bind: l13, l14 `name_and_address`, `dates`, `values`; l16, l17 `name_and_address`, `dates`, `amounts`; l18, l28 `name_and_address`; l19 `trust_1`, `trust_2`; l20 `name_and_address`, `kinds`, `other_words`; l21, l22 `name_and_address`, `access_name_and_address`; l23 `name_and_address`, `where_address`; l24, l25 `site_name_and_address`, `unit_name_and_address`; l26 `court`, `case_title_1`, `case_title_2`, `status_pending`, `status_on_appeal`, `status_concluded`; l27 `name_and_address`, `dates_existed`. The `ein` printer is reached only through `AFFAIRS_CELLS["l27_rows"]["ein"]`. Every other name read here exists at `af42acb` or is built here.

**Built here:** `PAGE_12_KEPT` (Task 2); `ORDINARY_CELLS`, `_whole_word`, `PART_2_LINES`, `CASES_OUTSIDE_PART_2`, `_part_2_fields()` (Task 3); `_secret_numbers(session)` (Task 5); `AffairsPart`, `PART_1`, `PART_2`, `_LIST_CELLS`, `property_affairs_step_gaps(session)`, `PropertyList`, `Form107List`, `propertyGapCases.json` (Task 6); `propertyGate`, `openPropertyGaps`, `PROPERTY_AFFAIRS_KEYS`, `PROPERTY_LIST_CELLS`, `isEinShaped`, `PropertyAffairs`, `PropertyAffairsRead` (Task 7); `LastFewYears2Step`, `propertyBody`, `laterIsoDate` (Task 8); `WIZARD_STEP_COUNT = 12` (Task 9); `walkLastFewYears2`, `lastFewYears2` (Task 11); `PROPERTY_AFFAIRS_DEFAULTS`, `_property_affairs`, `COUNSELING_DAYS_BEFORE`, `BUSINESS_DAYS_BEFORE` (Task 12).

## Pre-flight (the controller's, before Task 1 and around the rebase; H10, R2-14)

1. **Branch.** Once 4g-i's PR is open and green, record its head as `I_HEAD` in the ledger (`/opt/local/bin/git rev-parse feat/forms-step4g-i`), then in this worktree `/opt/local/bin/git switch -c feat/forms-step4g-ii feat/forms-step4g-i`. Both plans came in with 4g-i's first commit ("Plan Forms 4g-i and 4g-ii"); a later edit to this plan is committed here by explicit path, never with anything under `.superpowers/`.
2. **Check the Consumes table**: `/usr/bin/grep -n` each name in its file, and each computed cell in `AFFAIRS_COMPUTED_CELLS`. A missing or misspelt name stops the plan.
3. **Migrations:** `0052_property_affairs_answers.py` is the newest intake migration; if 4h added one, Task 9's shift takes the next number (R-40).
4. **Owner answers:** G14 is outcome (1), G16 (a); a change amends the plan first.
5. **While 4g-i is in review,** tasks gate on the stacked head; 4g-i's review fixes arrive only through the rebase. The controller commits 4g-i's fix wave on `feat/forms-step4g-i` between two 4g-ii tasks, on a clean tree (anything uncommitted goes in a WIP commit, never a stash, undone with `/opt/local/bin/git reset --soft HEAD~1` once back): `/opt/local/bin/git switch feat/forms-step4g-i`, the fixes by explicit path and 4g-i's PR gate (4g-i Task 7 Step 4), `/opt/local/bin/git switch feat/forms-step4g-ii`. `I_HEAD` stays the head 4g-ii branched from, never updated: the fixes reach 4g-ii only through the squash, and step 6 replays 4g-ii's own commits alone.
6. **After the squash-merge,** between two tasks: fast-forward local `develop` to `origin/develop`; `/opt/local/bin/git rebase --onto develop <I_HEAD> feat/forms-step4g-ii` (on a conflict keep develop's 4g-i lines and re-apply the 4g-ii change, or stop); re-run step 2's Consumes grep against `develop` (a fix wave may have renamed a name; a missing one stops the plan); re-list migrations; gate the rebased head. Every task after the rebase re-greps its own cites in its Step 0 before editing (Tasks 3–7 carry the most), since 4g-i's squash and the earlier 4g-ii tasks moved them.
7. **The PR** opens only after the rebase (Task 13 step 7).

## Global Constraints

These are verbatim:

- vitest runs with --maxWorkers=2
- never tsc -b
- ruff==0.8.5
- backend tests with --ds=config.settings.test
- each task's commit stages by explicit path, never .serena/, DESIGN.md, assets/, .impeccable, .claude/, .superpowers/
- no model or agent co-author trailer in commits
- git through /opt/local/bin/git, one plain command per call, no push, merge, rebase or branch change in a task
- line cites are at af42acb: re-verify after the rebase; the symbol named beside a cite rules
- copy is grade <= 9 and information, never advice
- every new DigniFi sentence marked // DRAFT: counsel C-41 (Python: # DRAFT: counsel C-41); reused constants keep their own tags
- a DigniFi sentence not in owner-copy.md (with its §6 addenda) does not ship
- every printed box blank, never 0.00 or a No the filer didn't give
- every new placement with its step2_verification.json addendum row, written by build_form_107.py
- ASSERTED_CASES from each tool task's own tier 2 run: 2079 − 96 after Task 2, then + N1, + N2, + N3
- known_defects.json stays []
- intake migration 0053_shift_current_step_for_last_few_years_2, depending on 0052_property_affairs_answers
- WIZARD_STEP_COUNT = 12 from Task 9
- seven journeys walk step 11 from Task 11; E2E never runs while a gate runs, and none runs from Task 9 until Task 11
- step2_verification.json is byte-compared by eight generator tests
- DIG-523 (Priya's 42px target, macOS only) is a known local failure

In practice (`J=/Users/controlroom/.claude/jobs/bb720722/tmp/4b-sdd`):

- **Backend:** `zsh $J/pt.sh <paths under backend/> --ds=config.settings.test -q` ("`pt.sh`"; no `-m`, so `slow` runs). Name files: a task never runs the whole suite (the gate does), except Task 12's one trial splice. Counts from pytest's last line through a one-line `printf` (Rule 16). `zsh $J/ppt.sh <paths> -m postgres -q` for the lock test. `check` is `zsh $J/py.sh manage.py check --settings=config.settings.test`; `makemigrations --check` is `zsh $J/py.sh manage.py makemigrations --check --dry-run --settings=config.settings.test`.
- **The tool**, from `backend/`: `zsh $J/py.sh ../data/forms/field_index/tools/build_form_107.py` (schema, limits, addendum rows) and `… build_form_107.py render <out_dir> --unseen`, crops to `/Users/controlroom/.claude/jobs/bb720722/tmp/4gii-crops/<label>/`, never into the repo.
- **Frontend:** `zsh $J/fe.sh npx vitest run --maxWorkers=2 <files>`; `zsh $J/fe.sh npx tsc -p tsconfig.app.json --noEmit` ("`tsc`"); `zsh $J/fe.sh npx eslint <files>`; `zsh $J/fe.sh ./node_modules/.bin/prettier --write <files>`, then `--check`. `userEvent` with no fake timers.
- **Lint:** CI runs `ruff check`; `ruff format --check` only on files a task creates; lines ≤ 100 columns.
- **Task gate (D§11.1):** `zsh $J/gate_task.sh <full sha> <label> [nofe]` (a `git archive` snapshot through the whole backend, lint, checks, frontend and the Postgres lock test). `nofe` only for Task 2. A task with several commits gates its last.
- **E2E:** `zsh $J/e2e-one.sh <spec|all> <label>`, only in Tasks 11–13, never while a gate runs (4f-i's every red came from overlap).
- **Git:** from the worktree root on `feat/forms-step4g-ii`; Rule 14 overrides any harness trailer reminder; never a bare `sed -i`; if pre-commit reformats, re-stage the same paths and commit again.
- **Boundary:** only each task's files; no new model or forms/districts migration; nothing in `apps/eligibility`.
- **Every commit leaves the gate green (R-51):** a pinned value changes with its twin in one commit.
- **`ASSERTED_CASES` (P17, D§4.5):** from Task 3, `test_oracle_tier2.py` holds `CASES_OUTSIDE_PART_2 = 1983` and `PART_2_LINES`, and two tests tie the constant to the schema: every lines 13–28 binding is a tier 2 case, and `ASSERTED_CASES == CASES_OUTSIDE_PART_2 + <the schema's lines 13–28 binding count>`. So each N is the schema's count of the task's new bindings (107, 87 and 75 predicted, the addendum's own deltas), and tier 2's tripwire confirms it. Each Step 0 reads the current constant from the file, never from the ledger.
- **Byte-compared addendum:** `test_claims_generator.py`, `test_form_101_schema.py`, `test_form_101a_schema.py`, `test_form_122a2_generator.py`, `test_schedule_c_generator.py`, `test_form_122a1_supp_generator.py`, `test_form_108_generator.py`, `test_form_107_generator.py`; every task that runs the tool runs all eight.
- **Copy:** scored with OC's long values filled in; the form's words go in `formText.ts`, unscored, each pinned to its page by `test_form_107_words.py`.
- **Blank, not 0.00:** a malformed date, amount, last 4 or EIN prints blank (B47), and so does an EIN equal to the filer's own number (G14). An unanswered `still_have` prints neither box (R-23). Rows under a No or an unanswered line print nothing. Line 27's boxes print only under its Yes (R-19); line 26's No only through `affairs_line_26_no` (R-15). `Debtor 2`, `Case number`, `Signature of Debtor 2` and `Date signed Debtor 2` stay unbound.
- **UPL:** every new Form 107 binding is `legal_review: false`; no step 11 box is pre-selected, line 27's first box included (G5).
- **Tests encode intent (Rule 10):** names say the outcome; data is synthetic ("Demo"). Each test runs red first with the failure its step names; any other failure, or an unexpected green, stops the task. A guard green before its code gets a named mutation, run once and reverted. `_today` is 2026-10-16. DIG-523's local failure is recorded in each gate's count, never fixed or skipped (Rule 13).

## Rulings carried

D§7.0's rulings, D§7.4's 4f-ii carries and G1–G16 are named in each task's "Rulings carried" line. Plan rulings, each also reported to the controller:

- **4gii-1.** Tasks are numbered in run order, so [ii.6c] is Task 10 and [ii.6b] Task 11 (R2-25).
- **4gii-2.** G14 names `AFFAIRS_DETAIL_L27_EIN_SAME` (not D§10's `…_MATCHES`). It is in `copy.ts`, so the both-ways pin counts 86 (G14 supersedes D), `APPROVED` holds it and reading-level scores it; only the case-coverage loop skips it (`SERVER_ONLY_SENTENCES`), since no case holds the stored SSN, and `openPropertyGaps` never emits it.
- **4gii-3.** Task 12's leak test covers the gap message, `/gaps/`, a refused Complete, Generate All, Generate, Download (sheets included), the resolved parts and DEBUG logs. The session read, a PATCH reply and a successful Complete still echo the stored `ein` as typed (B47, R-37); the test asserts that echo so the scope is visible. Masking it is the owner report's open reading.
- **4gii-4.** D's two generator test names don't exist: `test_form_107_generator.py`'s three byte comparisons stand in, and the summed-cap and count checks go in a new test there.
- **4gii-5.** Task 1's grades run under `pt.sh`'s interpreter on OC's `all.json`: 156 entries, 57 new sentences (OC's 5 step and 52 gap), 4 reused (`AFFAIRS_COUNT_BACK`, `AFFAIRS_DETAIL_DATE`, `AFFAIRS_DETAIL_AMOUNT`, `AFFAIRS_FORM_SAYS`) and 95 labels. G14 and G15 postdate it and are scored from a two-entry file; `copy-4g/score.py` rebuilds `all.json` from OC §2 if it is gone. OC's "3 reused" leave out `AFFAIRS_FORM_SAYS` (under five words, unscored), and its "102 form strings" are the 90 exports, arrays item by item (100), plus `FORM_107_FROM` and `FORM_107_TO`.
- **4gii-6.** No `// DRAFT` line sits above `LINE_12_FEEDS_107` at `af42acb` (the C-40 above it is `VENUE_DIVISION_WESTERN`'s), so G15 changes words only.
- **4gii-7.** `AFFAIRS2_L27_SOLE`'s placeholder is `{step}`, filled with `debtor_info`'s label.
- **4gii-8.** Step 10's three shared helpers move to `affairs/stepHelpers.ts`, never forked (D§2.5; Task 8).
- **4gii-9.** Line 20's Other words are measured trimmed on both sides (R-26); other cells stay untrimmed (DIG-564).
- **4gii-10.** Line 27's details come BOXES, NONE or ROW, date, EIN, EIN_SAME, each at most once (D§5.2; Task 6).
- **4gii-11.** `_secret_numbers` keeps D's private name.
- **4gii-12.** `propertyBody` keeps `affairsBody`'s `{ property_affairs: … }` shape, not D's `: PropertyAffairs` (Task 8).
- **4gii-13.** Task 12's dashboard tests are guards with mutations (`GapsNotice` already counts these details).
- **4gii-14.** Each persona literal fits its box at 6 pt (R1-11; the website, the widest, 97.4 pt in `Email 16a`'s 143.8 pt).
- **4gii-15.** Task 12 expects no re-answer site and no moved query count; its trial splice confirms it.
- **4gii-16.** `test_every_form_107_quote_is_pinned` already pins `FORM_107_*` (R2-22).
- **4gii-17.** Step 11's too-long labels are scored from `AFFAIRS_CELL_LABELS` with their nouns, `{n}` = 100.
- **4gii-18.** Tasks 3–5's placement tables come from the field index by name and rect, not its unreliable labels (`Email 16a` reads "Persons relationship to you"); the crops check a written table; the addendum goes 223 → 330 → 417 → 492, the runs deciding.
- **4gii-19.** Column words match whole-word, an underscore a boundary (Task 3's `_whole_word`); every label passed on its own page at plan time.
- **4gii-20.** Sheets are measured on `ORDINARY_CELLS`; `f107_l16`'s email column, red on D's widths, is fixed by widths, never a shorter value (Task 3).
- **4gii-21.** `_line_details` and `measured_cells` keep their signatures, reading `_LIST_CELLS` and 4g-i's shared sets; line 27's extra details sit around `_line_details(27, …)` (Task 6).
- **4gii-22.** The EIN store guard is 4g-i Task 4's `test_an_ein_equal_to_your_ssn_is_stored_as_typed` (Task 5 adds none, F811).

## Review Focus

D§8's five input classes, 4g-ii's owning tests by task (written first; guards named in their steps). "D:" marks a name D spelt otherwise.

1. **Rows that hold nothing.** Tasks 3–5, `test_form_107_prints.py`: `test_check29_follows_each_part_2_group`, `test_a_yes_prints_only_its_own_lines_boxes`, `test_rows_under_an_unanswered_line_print_nothing` (D: the unanswered twin of `test_rows_under_a_no_print_nothing_on_the_page_or_any_sheet`), and 4g-i's `test_a_blank_row_stored_past_the_boxes_makes_no_sheet` through `_answer_rows`. Task 6: `test_a_too_long_part_2_text_names_its_row_as_it_prints`, `test_rows_under_a_no_are_judged_by_nothing`, the case file's leading blank row. Task 8: "numbers a gap by counted rows and a legend by the rows on screen"; `propertyBody`'s "an all-blank row stays out…".
2. **Values stored as typed that print blank.** Task 5: `test_an_ein_equal_to_the_filers_ssn_or_itin_prints_blank`, `test_a_session_with_no_debtor_row_matches_no_ein`, `test_an_ein_equal_to_the_filers_ssn_leaves_the_combs_blank`, `test_an_ein_equal_to_the_filers_ssn_prints_on_no_sheet`. Task 6: `test_every_malformed_part_2_date_or_amount_is_a_detail_on_its_own_line`, `test_line_20s_last_4_and_line_27s_ein_are_checked`, `test_an_ein_equal_to_your_ssn_is_named_without_its_digits`. Task 12: `test_no_reply_log_or_message_carries_the_filers_number`.
3. **Choices a box can't take.** Task 4: `test_line_20_savings_ticks_its_own_box`, `test_still_have_prints_neither_while_unanswered`. Task 5: `test_line_26s_boxes_tick_what_the_filer_gave`, `test_line_27s_boxes_print_only_under_yes`, `test_each_line_27_key_ticks_the_box_the_form_prints_its_words_beside`. Task 8: "each line 27 box sets its own key", "each line 26 status radio sets its own status".
4. **Text at its cap, composed or split.** Tasks 3–5: `test_each_sheet_prints_an_ordinary_row_whole`, `test_a_covered_row_at_every_cap_fits_its_sheet`, `test_each_address_block_reads_top_to_bottom` (D: `test_an_address_reads_top_to_bottom_on_lines_13_and_14`), `test_every_labelled_cell_has_a_slot_or_a_covering_column`, `test_the_caps_and_labels_are_one_key_set_and_split_cells_sum_their_boxes` (D: `test_form_107_limits`). Task 6: `test_a_labelled_cell_with_no_slot_never_breaks_complete`, `test_line_19s_trust_is_measured_across_both_boxes`, `test_line_20s_other_words_are_measured_as_printed`.
5. **Saves across the two records.** Task 2: `test_a_form_107_filed_before_step_11_keeps_what_it_was_filed_with`. Task 8: "renders and sends the same after a reload, for every list", "makes the body propertyBodyCase.json holds", `test_what_step_11_sends_prints_on_form_107`. Task 9: "step 11 saves only its own record", "every part 2 list reaches the server without _key", "an overtaken step 11 reply never moves Review's date", "Review shows the later of the two answered dates".

The placements' own coverage (P17): Tasks 3–5's `test_every_form_107_line_13_to_28_binding_is_asserted` and `test_part_2_coverage_is_counted_from_the_schema`.

---

### Task 1: The words (ii.1)

The words step 11 shows, from OC as approved (G12, §6's addenda): the five step sentences and the 48 row controls in `copy.ts`, and the form's words in `formText.ts`. The 53 gap sentences land with their server twins in Task 6, since `test_the_gap_sentences_are_the_browsers` pins every `AFFAIRS_GATE_`/`AFFAIRS_DETAIL_` constant to a twin (R-51, R1-15). `LINE_12_FEEDS_107` gets its new words (G15).

Rulings carried: R-39, R-41, R-42, R-45, R-15, R-21, G3, G4, G5, G11, G12, G15; FR-GARNISH; Rulings 4gii-5, 4gii-6, 4gii-7, 4gii-16.

**Files** (at af42acb; re-verify after the rebase):
- Modify: `frontend/src/constants/copy.ts` (a block after step 10's `AFFAIRS_*` block, which ends `AFFAIRS_DETAIL_L11_LAST_4`; `LINE_12_FEEDS_107`'s words, `:1787-1788`); `frontend/src/constants/formText.ts` (a block after step 10's `FORM_107_*` block); `backend/apps/forms/tests/test_form_107_words.py` (`PAGES` gains 90 names; one test); `frontend/src/test/upl-affairs-copy.test.ts` (`APPROVED` gains 53: 5 + 48; COV-5's filter widens; one test); `frontend/src/test/reading-level.test.ts` (one `describe`); `frontend/src/test/upl-petition-copy.test.ts` (one words pin).
- Read only: `frontend/src/constants/wizardSteps.ts`; `answer_records.py` (`KIND_WORDS`).

**Interfaces:**
- Consumes: `KIND_WORDS` (4g-i Task 5); `fill(template, values)` (`components/wizard/steps/assets/assetGaps.ts`, as step 10 imports it); `WIZARD_STEPS`.
- Produces in `copy.ts`, each with `// DRAFT: counsel C-41` directly above, word for word from OC §2.1:

  | Constant | Words |
  |---|---|
  | `AFFAIRS2_TITLE` | The last few years, part 2 |
  | `AFFAIRS2_INTRO` | These questions are for Form 107, the Statement of Financial Affairs. They continue the questions from the last step. The court asks them of everyone who files. DigniFi doesn't answer them for you. |
  | `AFFAIRS2_SHEET_INFO` | If you add more rows than the form has boxes, the extra rows print on a page attached to the form. |
  | `AFFAIRS2_L27_SOLE` | On the {step} step you said you are a sole proprietor. |
  | `AFFAIRS2_L15_FRAMING` | The form asks everyone this question. |

  And OC §2.6's 48 row controls, `AFFAIRS_L<n>_ROW`, `AFFAIRS_L<n>_ADD`, `AFFAIRS_L<n>_REMOVE` for n = 13 … 28 (`{n}` counts from 1):

  | n | `_ROW` | `_ADD` | `_REMOVE` |
  |---|---|---|---|
  | 13 | Gift {n} | Add a gift | Remove gift {n} |
  | 14 | Gift {n} | Add a gift or contribution | Remove gift {n} |
  | 15 | Loss {n} | Add a loss | Remove loss {n} |
  | 16 | Payment {n} | Add a payment | Remove payment {n} |
  | 17 | Payment {n} | Add a payment | Remove payment {n} |
  | 18 | Transfer {n} | Add a transfer | Remove transfer {n} |
  | 19 | Transfer {n} | Add a transfer | Remove transfer {n} |
  | 20 | Account {n} | Add an account | Remove account {n} |
  | 21 | Safe deposit box {n} | Add a safe deposit box | Remove safe deposit box {n} |
  | 22 | Storage unit {n} | Add a storage unit | Remove storage unit {n} |
  | 23 | Property {n} | Add property | Remove property {n} |
  | 24 | Site {n} | Add a site | Remove site {n} |
  | 25 | Site {n} | Add a site | Remove site {n} |
  | 26 | Case {n} | Add a case | Remove case {n} |
  | 27 | Business {n} | Add a business | Remove business {n} |
  | 28 | Financial statement {n} | Add a financial statement | Remove financial statement {n} |

  And `LINE_12_FEEDS_107 = 'Form 107 line 27 asks about this business again, on a later step.'` (G15; name and marking unchanged).
- Produces in `formText.ts`: OC §1.1–§1.4's 90 new `FORM_107_*` exports, each with `// Page N` and `// DRAFT: counsel C-41` above, the string OC's cell exactly (whitespace and U+2019 apostrophes as printed), in OC's order (pages 6–12, `FORM_107_PART_5` to `FORM_107_DATE_FORMAT`); Task 8 imports them by those names. The ones that decide logic:
  - `FORM_107_L20_KINDS = ['Checking', 'Savings', 'Money market', 'Brokerage', 'Other']`;
  - `FORM_107_L26_STATUSES = ['Pending', 'On appeal', 'Concluded']`;
  - `FORM_107_L27_CONNECTIONS = ['A sole proprietor or self-employed in a trade, profession, or other activity, either full-time or part-time', 'A member of a limited liability company (LLC) or limited liability partnership (LLP)', 'A partner in a partnership', 'An officer, director, or managing executive of a corporation', 'An owner of at least 5% of the voting or equity securities of a corporation']`;
  - `FORM_107_LINE_27_NO = 'None of the above applies.'` (a substring of the page's "None of the above applies. Go to Part 12.");
  - `FORM_107_LINE_16_INCLUDE = 'Include any attorneys, bankruptcy petition preparers, or credit counseling agencies for services required in your bankruptcy.'` (G4);
  - `FORM_107_EIN_WARNING = 'Do not include Social Security number or ITIN.'`.

  Reused, not re-declared: `FORM_107_FROM`, `FORM_107_TO`, `FORM_107_COL_PROPERTY`, `FORM_107_COL_CASE_TITLE`, `FORM_107_COL_CASE_NUMBER`, `FORM_107_COL_NATURE`, `FORM_107_COL_COURT`, `FORM_107_COURT_NAME`, `FORM_107_COL_STATUS`, `FORM_107_COL_LAST_4`.

- [ ] **Step 0: Check for drift.** `/usr/bin/grep -n "^KIND_WORDS" backend/apps/forms/services/answer_records.py` (4g-i's table); `/usr/bin/grep -rn "Your answer here will show there" frontend/src backend CLAUDE.md` (only `copy.ts`); `debtor_info`'s label in `wizardSteps.ts` is `'Your Information'`; `test -x /Users/controlroom/.local/share/toolsmith/tools/projects/DigniFi-84ee36/bin/dignifi-grade`, `test -x /Users/controlroom/.claude/jobs/bb720722/tmp/venv-mac/bin/python` and `test -f /Users/controlroom/.claude/jobs/bb720722/tmp/copy-4g/all.json` (if only `all.json` is gone, rebuild it with `copy-4g/score.py`, Ruling 4gii-5). Otherwise stop and report.
- [ ] **Step 1: Re-run every owner-copy grade under the gate's interpreter** (G12, Ruling 4gii-5). Write `/Users/controlroom/.claude/jobs/bb720722/tmp/4gii-grades/g14g15.json` with `{"key": "AFFAIRS_DETAIL_L27_EIN_SAME", "text": "The EIN on line 27 is the same as a Social Security number or ITIN you gave. Check the EIN on line 27."}` and `{"key": "LINE_12_FEEDS_107", "text": "Form 107 line 27 asks about this business again, on a later step."}`. From the worktree root run

  ```
  /Users/controlroom/.local/share/toolsmith/tools/projects/DigniFi-84ee36/bin/dignifi-grade --python /Users/controlroom/.claude/jobs/bb720722/tmp/venv-mac/bin/python --backend backend --sub n=100 --sub line=27 --sub "forms=Form 107" --json /Users/controlroom/.claude/jobs/bb720722/tmp/copy-4g/all.json
  ```

  and the same on `g14g15.json`. Expected: 156 then 2 entries, each grade ≤ 9 or under five words (G14 3.7, G15 5.9). Record entries and passes through `printf`. A score over 9 stops the task for the owner.
- [ ] **Step 2: Write the failing tests.**
  - `test_form_107_words.py`: `PAGES` gains the 90 names with their pages, and

    ```python
    def test_line_20s_kinds_on_the_step_are_the_ones_form_107_prints():
        # The step ticks a kind by its words; the sheet prints KIND_WORDS: one list, one order
        from apps.forms.services.answer_records import KIND_WORDS

        assert _form_text_strings("FORM_107_L20_KINDS") == list(KIND_WORDS.values())
    ```
  - `upl-affairs-copy.test.ts`: `APPROVED` gains the five `AFFAIRS2_` rows and the 48 controls word for word. COV-5's filter becomes `/^AFFAIRS2?_|^WHAT_DOES_(GARNISHED|CUSTODIAN)_MEAN$/` (R2-2). Add (importing `WIZARD_STEPS` and `fill`):

    ```ts
    it("builds the sole proprietor note from the step's own label (G5)", () => {
      const step = WIZARD_STEPS.find((s) => s.key === 'debtor_info')!.label;
      expect(fill(copy.AFFAIRS2_L27_SOLE, { step })).toBe(
        'On the Your Information step you said you are a sole proprietor.'
      );
    });
    ```
  - `reading-level.test.ts`: `describe('Step 11 sentences as the filer reads them, the step name filled in')` takes the `copy` exports matching `/^AFFAIRS2_/`, fills `{step}`, keeps those of five words or more; `it('finds the five step 11 sentences')` expects 5 and `it.each` scores each at `MAX_GRADE` or below. Step 10's `^AFFAIRS_` block already scores the long row controls.
  - `upl-petition-copy.test.ts`: `it("says LINE_12_FEEDS_107 in the owner's approved words (G15)", () => { expect(copy.LINE_12_FEEDS_107).toBe('Form 107 line 27 asks about this business again, on a later step.'); });`.
- [ ] **Step 3: Run them red.** `pt.sh apps/forms/tests/test_form_107_words.py --ds=config.settings.test -q`: `test_every_form_107_quote_is_pinned` and `test_each_form_107_constant_is_on_its_page` fail on the 90 missing names, and the kinds test fails. `fe.sh npx vitest run --maxWorkers=2 src/test/upl-affairs-copy.test.ts src/test/reading-level.test.ts src/test/upl-petition-copy.test.ts`: each new `APPROVED` row is `undefined`, the step 11 block finds 0, the G15 pin meets the old words.
- [ ] **Step 4: Implement** as in Interfaces, each constant copied from OC's cell, never retyped.
- [ ] **Step 5: Run them green**, plus `fe.sh npx vitest run --maxWorkers=2 src/components/wizard/steps/petition/__tests__/PetitionQuestions.test.tsx` (it reads `LINE_12_FEEDS_107`), `tsc`, `eslint` and prettier on the four frontend files, `ruff check` on the test file.
- [ ] **Step 6: Commit.** `/opt/local/bin/git add frontend/src/constants/copy.ts frontend/src/constants/formText.ts backend/apps/forms/tests/test_form_107_words.py frontend/src/test/upl-affairs-copy.test.ts frontend/src/test/reading-level.test.ts frontend/src/test/upl-petition-copy.test.ts`, then `/opt/local/bin/git commit -m "Add the words for Form 107 lines 13-28 (approved; counsel C-41)"`.
- [ ] **Step 7: Gate.** `zsh $J/gate_task.sh <full sha> 4gii-t1`; counts through `printf`.

---

### Task 2: Page 12 moves into the tool; the sidecar goes; the eight predicates go (ii.2a)

Three commits: a guard that a Form 107 filed before step 11 keeps what it was filed with (R2-5); the tool writes page 12 and the carried file goes, so lines 13–28 have no binding until Task 3 (H4, R-2); the eight unread `FormAnswer` predicates go (R-29). No frontend file.

Rulings carried: R-2, R-25, R-29, R2-5, R2-12; 4f-ii's H6; Ruling 4gii-4.

**Files** (at af42acb; re-verify after the rebase):
- Commit 1: create `backend/apps/forms/tests/form_107_filed_before_4g.json`; modify `backend/apps/forms/tests/test_form_views.py`.
- Commit 2: modify `data/forms/field_index/tools/build_form_107.py` (docstring `:19-34`, `CARRIED` `:60`, `build()`'s carried load, `schema(index, template_sha256, carried)` `:1194`, `addendum_rows(index, carried)` `:1397`, new `PAGE_12_KEPT`); its outputs `data/forms/schemas/form_107.json` and `data/forms/field_index/audit/step2_verification.json`; `backend/apps/forms/tests/test_form_107_prints.py` (`test_lines_13_to_28_are_carried_as_they_were`, `:667-677`); `test_form_107_generator.py` (the comment above `len(rows) == 223`); `test_oracle_tier2.py` (`ASSERTED_CASES`, `:37`). Delete `data/forms/field_index/tools/form_107_carried.json`.
- Commit 3: modify `backend/apps/forms/services/derivations.py` (`PREDICATES`, `:1995-2022`) and `backend/apps/forms/tests/test_form_107_schema.py`.
- Frozen: the paid-help pair's bindings and `KEPT_EVIDENCE` rows (moved byte for byte); `has_insider_payments` (G10); `form_107.audit.json` and `verification.json` (R1-27).

**Interfaces:**
- Consumes: nothing from 4g-i (the fixture is built at this task's start, on 4f-ii's schema).
- Produces: `PAGE_12_KEPT: list[dict]` in `build_form_107.py`, the two signature rows and the paid-help pair (`check30` → `answer:form_101.paid_non_attorney_preparer`, `Name of person agreed to pay` → `answer:form_101.preparer_name`), byte for byte as the carried file held them. `schema(index, template_sha256)` emits `[*placed, *PAGE_12_KEPT]`; `addendum_rows(index)` reads `PAGE_12_KEPT` where it read `carried`, so the loop at `:1419-1422` (at af42acb) still emits their `KEPT_EVIDENCE` rows; they stay out of `_placed`, `_crops` and `SEEN` (R2-12); `build()` reads no carried file. `form_107.json` holds no `answer:form_107.*` binding; `PREDICATES` loses eight entries; the addendum stays 223 rows.

- [ ] **Step 0: Check for drift.** `form_107_carried.json` exists; `CARRIED` heads the tool; `KEPT_EVIDENCE` holds `check30` and `Name of person agreed to pay`; `ASSERTED_CASES = 2079` with "lines 13-28 (96)"; the generator test asserts 223; `/usr/bin/grep -c "answer:form_107\." data/forms/schemas/form_107.json` gives 234; `Street address 1b Debtor 1` binds `affairs.l2_rows[].street`, row 1. Otherwise stop.
- [ ] **Step 1 (commit 1): Capture the filed document and guard it.** Build a completed session (`answer_household`, then `finish_intake`, as the file's completed sessions are built) with `answer_financial_affairs(session, l2_answer="yes", l2_rows=[{"street": "10 Demo Ct", "city": "Chicago", "state": "IL", "zip": "60601", "from": "01/01/2024", "to": "12/31/2024"}])`. Through a temporary test function, never committed, write `json.dumps(build_parts("form_107", session), indent=2, sort_keys=True) + "\n"` to `form_107_filed_before_4g.json`; run it once (`pt.sh … -k <name>`) and delete it. Then add the guard to `test_form_views.py` (`Path` from `pathlib` imported at the top if the file lacks it), on the file's own fixtures (`api_client`, `session_with_debtor`, `user`) and helper (`_filed_form`, which `json.dumps` the document); the API never returns `field_values`, so the stored copy is read from the row:

  ```python
  FILED_BEFORE_4G = Path(__file__).with_name("form_107_filed_before_4g.json")


  @pytest.mark.slow
  def test_a_form_107_filed_before_step_11_keeps_what_it_was_filed_with(
      api_client, session_with_debtor, user
  ):
      # R2-5: a filed form prints what was filed, whatever the schema says later (DIG-155)
      session = session_with_debtor
      stored = json.loads(FILED_BEFORE_4G.read_text())
      filed = _filed_form(session, user, "form_107", stored)

      download = api_client.get(f"/api/forms/{filed.id}/download/")
      everything = api_client.post(
          "/api/forms/generate_all/", {"session_id": session.id}, format="json"
      )
      marked = api_client.post(f"/api/forms/{filed.id}/mark_filed/")

      assert download.status_code == 200
      drawn = read_drawn("form_107", download.content, stored["parts"])
      street = [w.value for w in drawn if w.full_name == "Street address 1b Debtor 1"]
      assert street == ["10 Demo Ct"]  # line 2's first street slot
      ticked = [w.state for w in drawn if w.full_name == "check29" and w.state not in ("", "/Off")]
      assert ticked == ["/no"]
      returned = [f for f in everything.data["generated"] if f["form_type"] == "form_107"]
      assert [(f["id"], f["status"]) for f in returned] == [(filed.id, "filed")]
      assert (marked.status_code, marked.data["status"]) == (200, "filed")
      filed.refresh_from_db()
      assert (filed.status, json.loads(filed.field_values)) == ("filed", stored)
  ```

  It is a guard, green now: `pt.sh apps/forms/tests/test_form_views.py -k filed_before_step_11 --ds=config.settings.test -q`. Mutation, run once and reverted: `GeneratedForm.objects.filter(pk=filed.pk).update(status="generated")` right after `_filed_form` fails the street and status asserts (the row is resolved from today's intake).
  `/opt/local/bin/git add backend/apps/forms/tests/form_107_filed_before_4g.json backend/apps/forms/tests/test_form_views.py`; `/opt/local/bin/git commit -m "Guard a Form 107 filed before step 11: it keeps what it was filed with"`.
- [ ] **Step 2 (commit 2): Write the failing test.** `test_lines_13_to_28_are_carried_as_they_were` becomes `test_page_12_keeps_its_signature_lines_and_the_paid_help_pair`: `check30` binds `answer:form_101.paid_non_attorney_preparer`, "Name of person agreed to pay" binds `answer:form_101.preparer_name`, both signature rows are unbound with source `"signature"`, no field of `tool.PAGE_12_KEPT` is among `tool._crops(…)`'s widgets, and no binding starts `answer:form_107.`. Run `pt.sh apps/forms/tests/test_form_107_prints.py -k page_12 --ds=config.settings.test -q`: `AttributeError: … PAGE_12_KEPT`, nothing else.
- [ ] **Step 3: Implement** (Interfaces; the docstring says the tool writes lines 1–12 and page 12, and lines 13–28 as Tasks 3–5 add them). Run the tool; `/opt/local/bin/git rm data/forms/field_index/tools/form_107_carried.json`. The generator comment becomes "Lines 1-12's 218 bindings, the header's name, line 6's two check6 boxes (4d) and page 12's paid-help pair, which PAGE_12_KEPT holds."; the count stays 223, as the run confirms. Run tier 2 and set `ASSERTED_CASES` from it (1983 expected), its comment gaining "- 96 (4g-ii Task 2): lines 13-28's carried answer:form_107 cases go with their bindings; page 12's four rows move into PAGE_12_KEPT unchanged, 2079 - 96 = 1983."
- [ ] **Step 4: Run green.** `pt.sh apps/forms/tests/test_form_107_prints.py apps/forms/tests/test_form_107_generator.py apps/forms/tests/test_form_107_schema.py apps/forms/tests/test_oracle_tier1.py apps/forms/tests/test_oracle_tier2.py apps/forms/tests/test_signing_lines.py apps/forms/tests/test_consumer_debts_and_paid_help.py apps/forms/tests/test_form_views.py --ds=config.settings.test -q`, the eight generator tests, `check`.
- [ ] **Step 5: Commit 2.** `/opt/local/bin/git add data/forms/field_index/tools/build_form_107.py data/forms/schemas/form_107.json data/forms/field_index/audit/step2_verification.json backend/apps/forms/tests/test_form_107_prints.py backend/apps/forms/tests/test_form_107_generator.py backend/apps/forms/tests/test_oracle_tier2.py` (the deletion is staged by `git rm`); `/opt/local/bin/git commit -m "Write Form 107's page 12 from build_form_107.py and drop the carried lines 13-28"`.
- [ ] **Step 6 (commit 3): Guard first.** `test_form_107_schema.py::test_no_schema_names_a_retired_form_answer_predicate`: no `data/forms/schemas/*.json` contains any of the eight names or `has_insider_payments` (kept registered for 4j, G10). Green before the deletion; mutation: write `has_accountant` into one `conditional_on` of `form_107.json`, see it fail, `/opt/local/bin/git restore data/forms/schemas/form_107.json`. Then `/usr/bin/grep -rc` each name across `backend/apps`, `data/forms/schemas` and `data/` without the two audit files: every count 0 but `derivations.py`'s registrations, or stop.
- [ ] **Step 7: Delete** the eight `PREDICATES` entries (E007 refuses any schema still naming one, R1-34).
- [ ] **Step 8: Run green.** `pt.sh apps/forms/tests/test_form_107_schema.py apps/forms/tests/test_checks.py apps/forms/tests/test_derivations.py --ds=config.settings.test -q`, `check`, `ruff check` on both files.
- [ ] **Step 9: Commit 3.** `/opt/local/bin/git add backend/apps/forms/services/derivations.py backend/apps/forms/tests/test_form_107_schema.py`; `/opt/local/bin/git commit -m "Remove the eight Form 107 FormAnswer predicates no schema reads"`.
- [ ] **Step 10: Gate.** `zsh $J/gate_task.sh <commit 3's full sha> 4gii-t2a nofe`; counts and `ASSERTED_CASES` through `printf`.

---

### Task 3: Lines 13–19, each placement checked against its crop (ii.2b)

The tool places lines 13–19 from the table below, with their sheets, labels and caps, and every bound widget is cropped and viewed before the commit (R-24, R-25). The guard test saying no binding reads lines 13–28 goes, its premise ending here (R1-22).

Rulings carried: R-11, R-13, R-18, R-20, R-24, R-25, R-30, R-35, R2-3, R2-13; T2-DEV-a, FR-L9-WIDTH, DIG-562 #7, T3-R34, L-ii:55; Rulings 4gii-4, 4gii-18, 4gii-19, 4gii-20.

**Files** (at af42acb; re-verify after the rebase):
- Modify: `data/forms/field_index/tools/build_form_107.py` (a placement table per line beside the lines 1–12 tables `_placed` reads, `:928-1028`; `GROUPS` `:213`; `SLOT_GROUPS` `:338`; `CELL_LABELS` `:93`; `limits()` `:1499`; `SEEN` `:604`; `render(out_dir)` `:1540`; `main()` `:1583`) and its outputs (`form_107.json`, `form_107.limits.json`, `step2_verification.json`); `frontend/src/constants/affairsLimits.ts` (new caps and labels); `backend/apps/intake/tests/test_affairs_frontend_copy.py` (`len(caps) == 37`, `:145`, becomes 71); `backend/apps/forms/tests/test_form_107_prints.py` (`GROUPS` `:77`, `SHEET_PAGES` `:110`, `_answer_rows` `:196`, `test_every_sheet_column_word_is_the_forms_own_or_approved` `:465`, the title table of `test_the_printed_sheet_words_are_the_approved_ones` `:481`, new tests); `test_form_107_schema.py` (two tests); `test_form_107_generator.py` (223 → 330 and its comment; one test); `test_answer_records.py` (delete 4g-i's guard); `test_oracle_tier2.py`.
- Frozen: every lines 1–12 binding, row and cap; `PAGE_12_KEPT`.

**Interfaces:**
- Consumes: 4g-i's computed cells `name_and_address`, `dates`, `values`, `amounts`, `trust_1`, `trust_2`; the predicates `affairs_l13_rows` … `affairs_l19_rows` and E007's per-record check; the tool's `export_state` (`:914`), `_one_box`, `_single`, `_answer`, `_slot`, `_slots`, `_narrowest` (`:1474`), `AFFAIRS_SHEET_TITLE` (`:68`); Task 1's `FORM_107_*` words as column labels.
- Produces (Tasks 4–8 and 12 rely on these):
  - **Gates** `check13` … `check19`: one untagged binding `affairs.l<n>_answer` each, `{"no": <state>, "yes": <state>}` from `export_state` (CODE-5: never spelt).
  - **Row boxes:** slot bindings `affairs.l<n>_rows[].<cell>`, `conditional_on: affairs_l<n>_rows`, `source: "asked"`, `legal_review: false`; row a, b, c is slot 1, 2, 3, and a name with no row letter is slot 1. Placements, from `data/forms/field_index/b_107_0425-form.index.json` by `line`, name and rect (Ruling 4gii-18; `{r}` the row letter):
    - **13** (rows a, b; p6): `Describe 13{r}` description; `Name to who you gave gift 13{r}` name; `address 13{r}` street; `Address2 13{r}` street_2; `City 13{r}`, `State 13{r}`, `ZIP Code 13{r}` city, state, zip; `Relation 13{r}` relationship; `Date1 13{r}` date_1; `Date2 13{r}` date_2; `Amount1 13{r}` value_1; `Amount2 13{r}` value_2.
    - **14** (p7): `Describe 14` description; `Charitys Name 14` name; `address 14`, `Address2 14`, `City 14`, `State 14`, `ZIP Code 14` the address; `Date1 14`, `Date2 14` date_1, date_2; `Amount1 14`, `Amount2 14` value_1, value_2.
    - **15** (p7): `Describe1 15` description; `Describe2 15` insurance; `Date1 15` date; `Amount1 15` value.
    - **16** (row a p7, row b p8): `Name to who you was paid 16{r}` name; `address 16{r}`, `Address2 16{r}`, `City 16{r}`, `State 16{r}`, `ZIP Code 16{r}` the address; `Email 16{r}` email; `Describe 16{r}` description; `Date1 16{r}`, `Date2 16{r}` date_1, date_2; `Amount1 16{r}`, `Amount2 16{r}` amount_1, amount_2; `Person who paid 16{r}` payer.
    - **17** (p8): `Name to who you was paid 17` name; `address 17`, `Address2 17`, `City 17`, `State 17`, `ZIP Code 17` the address; `Describe 17` description; `Date1 17`, `Date2 17`; `Amount1 17`, `Amount2 17` amount_1, amount_2 (no email, no payer: S:367's correction).
    - **18** (rows a, b; p8): `Name to who you received transfer 18{r}` name; `address 18{r}`, `Address2 18{r}`, `City 18{r}`, `State 18{r}`, `ZIP Code 18{r}` the address; `Relation 18{r}` relationship; `Describe1 18{r}` description; `Describe2 18{r}` exchange; `Date1 18a` row a's date; `Date1 18b@8:T44` row b's date (tagged, R-18).
    - **19** (p9): `Name of trust1 19`, `Name of trust2 19` trust_1, trust_2 (R-11); `Describe 19` description; `Date1 18b@9:T6` date (tagged, R-18).

    Street over street 2 is by rect (R-20): every `address …` widget is the upper box and every `Address2 …` the lower at `af42acb`, so `street` reads the upper (on lines 13 and 14 a comment notes the page labels `Address2`'s box "Number Street"). Self-check: each line's index widgets are its gate pair plus its row widgets, 26 = 2 + 24, 13 = 2 + 11, 6 = 2 + 4, 28 = 2 + 26, 13 = 2 + 11, 22 = 2 + 20, 6 = 2 + 4 (114); the tool's run asserts no line 13–19 widget is left unplaced.
  - **Capacities:** lines 13, 16, 18 take 2 rows; 14, 15, 17, 19 take 1.
  - **Sheet groups** `f107_l13` … `f107_l19` (D§4.4): `line_width: 42`, columns summing to 462, title `AFFAIRS_SHEET_TITLE.format(n=<line>)`, number `"<line>.{n}"`, labels the form's words found whole-word on the line's page (Ruling 4gii-19). Columns are D§4.4's; `name_and_address` covers `name`, `street`, `street_2`, `city`, `state`, `zip`, and `dates`/`values`/`amounts` their two cells. Widths start at D's and move only where `ORDINARY_CELLS`' row doesn't print whole (Ruling 4gii-20: `f107_l16`'s `email` is expected, the website measuring about 162 pt at the sheet's 10 pt against D's 130 pt), the sum kept at 462 and no value shortened, final widths in the ledger.
  - **Labels and caps:** `CELL_LABELS` gains OC §2.7's 34 labels for lines 13–19 (13: 6, 14: 5, 15: 2, 16: 7, 17: 5, 18: 7, 19: 2), word for word; each cap is `_narrowest(built, binding)` at 6 pt, and `caps["l19_rows.trust"]` sums `trust_1`'s and `trust_2`'s (4f-ii-R10). 71 caps and 71 labels.
  - **`render <out_dir> --unseen`** writes only the crops whose (page, tag) has no `SEEN` entry (R2-13); `main()`'s usage names both forms.
  - **Addendum:** 107 new rows, 330 in all (the run decides).
  - **Tier 2 (P17):** `PART_2_LINES`, `CASES_OUTSIDE_PART_2` and `_part_2_fields()` in `test_oracle_tier2.py` (Step 1); Tasks 4 and 5 widen `PART_2_LINES`.

- [ ] **Step 0: Check for drift.** Re-grep this task's cites by symbol. 4g-i's guard test, `affairs_l13_rows` and `_answer_rows(session, group, count, answer="yes", tail=())` exist; `ASSERTED_CASES`, read from `test_oracle_tier2.py`, is 1983. `/usr/bin/grep -rn "CAPS\b\|CELL_LABELS" backend/apps/intake/tests/`: a test tying `affairs.CAPS`' or `CELL_LABELS`' keys to `FinancialAffairsAnswers.LIST_CELLS` alone is widened to `{**FinancialAffairsAnswers.LIST_CELLS, **PropertyAffairsAnswers.LIST_CELLS}` in this commit (R-51) and recorded; any other tie, or a count other than `:145`'s, stops the task.
- [ ] **Step 1: Write the failing tests.**
  - `test_form_107_prints.py`:
    - `GROUPS` gains `("l13_answer", "l13_rows", 2, L13_ROW, "13.3")`, `("l14_answer", "l14_rows", 1, L14_ROW, "14.2")`, `("l15_answer", "l15_rows", 1, L15_ROW, "15.2")`, `("l16_answer", "l16_rows", 2, L16_ROW, "16.3")`, `("l17_answer", "l17_rows", 1, L17_ROW, "17.2")`, `("l18_answer", "l18_rows", 2, L18_ROW, "18.3")`, `("l19_answer", "l19_rows", 1, L19_ROW, "19.2")`, each row filling every `REQUIRED_CELLS` group of its line (D§5.2): `L13_ROW = {"description": "Demo bicycle", "name": "Demo Friend", "relationship": "Friend", "date_1": "03/04/2025", "value_1": "700"}`; `L14_ROW = {"description": "Demo clothes", "name": "Demo Shelter", "date_1": "05/06/2025", "value_1": "650"}`; `L15_ROW = {"description": "Demo laptop stolen from car", "date": "02/03/2026", "value": "800"}`; `L16_ROW = {"name": "Demo Credit Counseling", "date_1": "09/25/2026", "amount_1": "25"}`; `L17_ROW = {"name": "Demo Debt Help", "date_1": "01/02/2026", "amount_1": "40"}`; `L18_ROW = {"name": "Demo Buyer", "description": "Demo truck, $2,000", "date": "04/05/2025"}`; `L19_ROW = {"trust": "Demo Family Trust", "description": "Demo cabin", "date": "06/07/2020"}`.
    - `ORDINARY_CELLS` (R-35's values) and `_ordinary(list_name)`, which fills every cell of `PropertyAffairsAnswers.LIST_CELLS[list_name]` from it (a prefixed cell such as `access_street` falls back to the name after its first `_`): `name` "Demo Credit Counseling"; `trust` "Demo Family Trust"; `street` "1418 Marquette Ave Apt 2"; `street_2` "Suite 200"; `city` "Aurora"; `state` "IL"; `zip` "60505"; `email` "www.democreditcounseling.example"; `description`, `insurance`, `exchange`, `contents` "Credit counseling course fee"; `relationship` "Friend"; `payer` "Demo Friend"; `nature` "Rideshare and delivery driving"; `law` "Clean Water Act"; `case_title` "Demo County v. Demo Filer"; `case_number` "2026-CH-012345"; `accountant` "Demo Bookkeeping"; `ein` "12-3456789"; `last_4` "1234"; `date`, `date_1`, `date_2`, `from`, `to` "09/25/2026"; `value`, `value_1`, `value_2`, `amount_1`, `amount_2`, `balance` "12345.67"; `checking`, `other` "yes" (the other three kinds absent); `other_text` "Demo trust account"; `still_have` "yes"; `status` "on_appeal".
    - `SHEET_PAGES` gains `f107_l13: 6`, `f107_l14: 7`, `f107_l15: 7`, `f107_l16: 7`, `f107_l17: 8`, `f107_l18: 8`, `f107_l19: 9`; the title table gains the seven.
    - `_answer_rows` keeps 4g-i Task 2's signature and its `count` copies plus `tail`, and writes through `answer_property_affairs` when the line in `key` (`int(key[1:].split("_")[0])`) is 13 or more, else `answer_financial_affairs` (R-3), so the past-capacity, No and 4g-i's blank-row tests reach the new groups with no edit of their own (R2-3). Each new `GROUPS` row puts a text cell first (4g-i's blank-row test blanks `next(iter(row))`): every `L<n>_ROW` below does.
    - `test_every_sheet_column_word_is_the_forms_own_or_approved`: `column.label in page` becomes `_whole_word(column.label, page)` (DIG-562 #7), a module-level `def _whole_word(label: str, text: str) -> bool` returning whether `re.search(r"(?<![^\W_])" + re.escape(label) + r"(?![^\W_])", " ".join(text.split()))` finds it, case-sensitive: no letter or digit on either side, an underscore counting as a boundary, since page 5 prints "Case title____" (Ruling 4gii-19). New `test_the_column_word_match_is_whole_word`: `_whole_word("To", "From To")` and `_whole_word("Case title", "Case title____")` are True; `_whole_word("To", "Total")`, `("Date", "Dates")` and `("Value", "Values")` are False.
    - New, each `@pytest.mark.slow` where it draws, parametrized over this task's groups and widened by Tasks 4 and 5:
      - `test_each_sheet_prints_an_ordinary_row_whole`: each `_ordinary` value is within its cap where it has one, then one sheet row from `_ordinary(list)` passes `sheets.plan_sheet` (R-35).
      - `test_a_covered_row_at_every_cap_fits_its_sheet`, per `covers` column: each value's length equals its cap, then `PDFFormFiller().check("form_107", …)` passes the resolved document (R-30, R1-11).
      - `test_check29_follows_each_part_2_group`: capacity rows give `/no`; one more gives `/yes` and a sheet part; one all-blank row past capacity gives `/no` (`is_counted_row`).
      - `test_a_yes_prints_only_its_own_lines_boxes`: line N Yes with `GROUPS`' row, every other line 13–28 unanswered; in the form part every field gated `affairs_l<m>_rows`, m ≠ N, is blank, every slot-1 field bound to a cell in the row is not blank, and there is no sheet part (R2-3).
      - `test_rows_under_an_unanswered_line_print_nothing`: the No test's body with the answer absent, over every `GROUPS` group: no slot value, no sheet part, `check29` `/no`.
      - `test_each_address_block_reads_top_to_bottom` (R-18, R-20), over a literal table typed into the test from the placement table, never read from the schema: (list, row, street widget, street_2 widget, city widget, zip widget) for line 13 rows a and b, 14, 16 rows a and b, 17, 18 rows a and b. Each case's rows carry distinct `street`, `street_2`, `city` and `zip` ("1 Upper St a", "Lower Unit a", …) and each widget's drawn text is its own row's value.
  - `test_form_107_schema.py`:
    - `test_every_labelled_cell_has_a_slot_or_a_covering_column`: every cap key of `form_107.limits.json` is bound by a slot box or covered by a sheet column of its list (R-13).
    - `test_every_part_2_box_is_gated_by_its_own_lines_yes` (spec §9.4, DIG-70): every field bound `affairs.l<n>_rows[].<cell>` or to one of line 27's five ticks, n ≥ 13, has `conditional_on == f"affairs_l{n}_rows"`; every `affairs.l<n>_answer` field and the derived `affairs_line_26_no` row have none; and the lines with a row binding are `set(range(13, 20))` (Tasks 4 and 5 widen it to 25 and 29).
  - `test_form_107_generator.py`: `len(rows) == 330`, its comment adding "and lines 13-19's 107 bindings (4g-ii Task 3)"; and `test_the_caps_and_labels_are_one_key_set_and_split_cells_sum_their_boxes`: the caps' keys equal the labels' keys, and `caps["l19_rows.trust"]` equals the tool's `_narrowest` of `affairs.l19_rows[].trust_1` plus that of `trust_2`.
  - `test_oracle_tier2.py` (P17: a placement with no addendum row, or a misspelt `producer`, drops out of `CASES` and would lower N unseen, so the expected set comes from the schema, never from `len(CASES)`). Below `ASSERTED_CASES`: `PART_2_LINES = frozenset(range(13, 20))` (Task 4: `range(13, 25)`; Task 5: `range(13, 29)`); `CASES_OUTSIDE_PART_2 = 1983` (every case but lines 13–28's); `_part_2_fields()`, yielding `(line, field)` for each `form_107` field whose `_binding_key(f)` matches `r":affairs(?:\.l(1[3-9]|2[0-8])_|_line_(26)_no$)"` (the line from either group). `test_every_form_107_line_13_to_28_binding_is_asserted`: the fields' lines equal `PART_2_LINES`, and the list of `(f.pdf_field, f.tag, _binding_key(f))` whose `_expected_target("form_107", f) == ""` is `[]`. `test_part_2_coverage_is_counted_from_the_schema`: `ASSERTED_CASES == CASES_OUTSIDE_PART_2 + len(list(_part_2_fields()))`; green now (1983 + 0) and red once the tool runs, until Step 4.
- [ ] **Step 2: Run them red.** `pt.sh apps/forms/tests/test_form_107_prints.py apps/forms/tests/test_form_107_schema.py apps/forms/tests/test_form_107_generator.py apps/forms/tests/test_oracle_tier2.py --ds=config.settings.test -q`. Expected, and nothing else: `KeyError: 'f107_l13'` (and each new group) from the tests reading `load_schema("form_107").groups[group]`; `StopIteration` from `_capacity` in 4g-i's `test_a_blank_row_stored_past_the_boxes_makes_no_sheet` for each new group; `ValueError: not enough values to unpack (expected 1, got 0)` from the past-capacity test; an `AssertionError` on `sorted(groups) == sorted(SHEET_PAGES)` and `NameError: _whole_word`; the gating test's `set() == set(range(13, 20))` and tier 2's `set() == PART_2_LINES`; `assert 223 == 330`; `KeyError: 'l19_rows.trust'`. Counts through `printf`.
- [ ] **Step 3: Implement the tool change, then render.** From `backend/`: `zsh $J/py.sh ../data/forms/field_index/tools/build_form_107.py render /Users/controlroom/.claude/jobs/bb720722/tmp/4gii-crops/t2b --unseen`. View every crop (114 expected): each box's printed label matches its table row; record it in `SEEN` with the label read, cited by the row's evidence (L-ii:55). A crop that contradicts its row (another line's box, street 2 above street, a twin on the wrong row) stops the task before any commit, with the crop's path. An unreadable crop is listed in the ledger with its path, for the owner (R-24), and doesn't stop the task. Record crops written, viewed and unreadable in the ledger; the reviewer spot-views 15.
- [ ] **Step 4: Write the outputs and twins.** Run the tool. Copy the 34 caps and labels into `affairsLimits.ts`; set the count to 71; delete `test_no_form_107_binding_reads_lines_13_to_28_yet`; set `ASSERTED_CASES` to 1983 + N1, N1 the schema's count of lines 13–19 bindings, which `test_part_2_coverage_is_counted_from_the_schema`'s red prints (107 predicted, the addendum's 330 − 223), with "+ N1 (4g-ii Task 3): lines 13-19's N1 bindings, each asserted through a row build_form_107.py writes (test_every_form_107_line_13_to_28_binding_is_asserted)." A disagreement among tier 2's tripwire, the coverage count and the addendum delta stops the task.
- [ ] **Step 5: Run them green.** `pt.sh apps/forms/tests/test_form_107_prints.py apps/forms/tests/test_form_107_schema.py apps/forms/tests/test_form_107_generator.py apps/forms/tests/test_answer_records.py apps/forms/tests/test_oracle_tier1.py apps/forms/tests/test_oracle_tier2.py apps/forms/tests/test_oracle_tier3.py apps/forms/tests/test_checks.py apps/intake/tests/test_affairs_frontend_copy.py apps/intake/tests/test_affairs_gaps.py --ds=config.settings.test -q`; the eight generator tests; `check`; `fe.sh npx vitest run --maxWorkers=2 src/components/wizard/steps/affairs` and prettier `--check` on `affairsLimits.ts`. Tier 1 holds a case per new binding, each tagged twin drawn alone; tier 3 is unchanged until Task 12. Green now as well: 4g-i's `test_a_blank_row_stored_past_the_boxes_makes_no_sheet` for each lines 13–19 group (a blank row past capacity: no sheet, `check29` `/no`), and both tier 2 part 2 tests.
- [ ] **Step 6: Commit.** `/opt/local/bin/git add data/forms/field_index/tools/build_form_107.py data/forms/schemas/form_107.json data/forms/schemas/form_107.limits.json data/forms/field_index/audit/step2_verification.json frontend/src/constants/affairsLimits.ts backend/apps/intake/tests/test_affairs_frontend_copy.py backend/apps/forms/tests/test_form_107_prints.py backend/apps/forms/tests/test_form_107_schema.py backend/apps/forms/tests/test_form_107_generator.py backend/apps/forms/tests/test_answer_records.py backend/apps/forms/tests/test_oracle_tier2.py`, plus any test Step 0 widened (named in the ledger at Step 0, so the list is fixed before any edit); `/opt/local/bin/git commit -m "Write Form 107 lines 13-19 from build_form_107.py, each placement checked against its crop"`.
- [ ] **Step 7: Gate.** `zsh $J/gate_task.sh <full sha> 4gii-t2b`; counts and `ASSERTED_CASES` through `printf`.

---

### Task 4: Lines 20–24, each placement checked against its crop (ii.2c)

Task 3's method for lines 20–24. No tagged twin straddles lines 24 and 25.

Rulings carried: as Task 3, plus R-22 (each kind box its own export state) and R-23 (`still_have` neither box while unanswered).

**Files** (at af42acb; re-verify after the rebase): `build_form_107.py` and its outputs, `affairsLimits.ts`, `test_affairs_frontend_copy.py` (count 108), `test_form_107_prints.py`, `test_form_107_schema.py` (the gating set), `test_form_107_generator.py` (count 417), `test_oracle_tier2.py`.

**Interfaces:**
- Consumes: Task 3's `GROUPS`, `ORDINARY_CELLS`, `SHEET_PAGES`, `_answer_rows`, `_whole_word`, `PART_2_LINES` and parametrized tests; 4g-i's computed cells `name_and_address`, `kinds`, `other_words`, `access_name_and_address`, `where_address`, and `site_name_and_address`, `unit_name_and_address` (line 24); the stored `still_have` and five kind ticks; `affairs_l20_rows` … `affairs_l24_rows`.
- Produces:
  - **Gates** `check20` … `check24`, as Task 3's.
  - **Placements** (Ruling 4gii-18):
    - **20** (rows a, b; p9): `Name of financial institution 20{r}` name; `address 20{r}` street; `Address2 20{r}` street_2; `City 20{r}`, `State 20{r}`; `ZIP Code 20a@9:T23` row a's zip, `ZIP Code 20a@9:T40` row b's (tagged, R-18); `account number 20{r}` last_4; `check Checking 20{r}`, `check Savings 20{r}`, `check Money market 20{r}`, `check brokerage 20{r}`, `check other 20{r}` checking, savings, money_market, brokerage, other; `Other 20{r}` the computed other_words; `Date closed 20{r}` date; `Balance 20{r}` balance.
    - **21** (p9): `Name of financial institution 21a` name; `address 21a` street; `Address2 21` street_2; `City 21a`, `State 21a`; `ZIP Code 21a@9:T56` zip; `Name of who else had access 21b` access_name; `address 21b` access_street; `City 21b`, `State 21b` access_city, access_state; `ZIP Code 21a@9:T53` access_zip; `Describe 21` contents; `check21a` still_have.
    - **22** (p10): `Name of financial institution 22a` name; `address 22a` street; `Address2 22a` street_2; `City 22a`, `State 22a`; `ZIP Code 22a@10:T18` zip; `Name of who else had access 22b` access_name; `address 22b` access_street; `City 22b`, `State 22b`; `ZIP Code 22a@10:T15` access_zip; `Describe 22` contents; `check22a` still_have.
    - **23** (p10): `Name of owner 23a` name; `address 23a`, `Address2 23a`, `City 23a`, `State 23a`, `ZIP Code 23a` the owner's address; `address 23b`, `Address2 23b`, `City 23b`, `State 23b`, `ZIP Code 23b` where_street, where_street_2, where_city, where_state, where_zip; `Describe 23` description; `Value 23b` value.
    - **24** (p10): `Name of site 24a` site_name; `address 24a`, `Address2 24a`, `City 24a`, `State 24a`, `ZIP Code 24a` site_street, site_street_2, site_city, site_state, site_zip; `Government unit 24b` unit_name; `Address2 24b` unit_street (the unit's one street box); `City 24b`, `State 24b`, `ZIP Code 24b` unit_city, unit_state, unit_zip; `Describe 24` law; `Date 24` date.

    The run asserts no line 20–24 widget (32, 16, 16, 15, 15) is left unplaced. The who-else blocks and line 24's unit have one street box each: no `access_street_2`, no `unit_street_2` (D§3.3).
  - **Kind boxes (R-22):** ten single boxes, each `{"true": <its own state>}` by `export_state` (Checking, Money market, Other export `yes`; Savings, Brokerage `no`). **Still have (R-23):** `check21a`, `check22a`, untagged, `{"no": <state>, "yes": <state>}`.
  - **Capacities:** line 20 takes 2 rows; 21–24 take 1.
  - **Sheet groups** `f107_l20` … `f107_l24`, D§4.4's columns, built and widths moved as Task 3's. Line 20's `kinds` covers the five ticks and `other_words`; lines 21 and 22's `access_name_and_address` covers the `access_*` cells and their `still_have` column prints the box's option text; line 23's `where_address` covers the five `where_*`; line 24's two composites cover their blocks.
  - **Labels and caps:** OC §2.7's 37 labels for lines 20–24 (20: 5, 21: 8, 22: 8, 23: 8, 24: 8); 108 caps and labels. Addendum: 87 new, 417 in all.

- [ ] **Step 0: Check for drift.** Re-grep this task's cites by symbol. `GROUPS` holds `f107_l19`; `ASSERTED_CASES`, read from `test_oracle_tier2.py`, equals `CASES_OUTSIDE_PART_2` plus the lines 13–19 binding count (Task 3's value, recorded here as this task's starting point); `PART_2_LINES` is `range(13, 20)`; 71 caps; generator count 330. Otherwise stop.
- [ ] **Step 1: Write the failing tests.** `GROUPS` gains `("l20_answer", "l20_rows", 2, L20_ROW, "20.3")`, `("l21_answer", "l21_rows", 1, L21_ROW, "21.2")`, `("l22_answer", "l22_rows", 1, L22_ROW, "22.2")`, `("l23_answer", "l23_rows", 1, L23_ROW, "23.2")`, `("l24_answer", "l24_rows", 1, L24_ROW, "24.2")`, with `L20_ROW = {"name": "Demo Savings Bank", "checking": "yes", "date": "07/08/2026", "balance": "12.50"}`, `L21_ROW = {"name": "Demo Bank", "contents": "Demo papers"}`, `L22_ROW = {"name": "Demo Storage", "contents": "Demo furniture"}`, `L23_ROW = {"name": "Demo Neighbor", "description": "Demo lawn mower", "value": "150"}`, `L24_ROW = {"site_name": "Demo Lot", "unit_name": "Demo County Health", "date": "08/09/2024"}`. `SHEET_PAGES` gains `f107_l20: 9`, `f107_l21: 9`, `f107_l22: 10`, `f107_l23: 10`, `f107_l24: 10`; the title table the five. Task 3's parametrized tests widen to lines 13–24; the address test gains line 20 rows a and b (zips `@9:T23`, `@9:T40`), line 21's two blocks (zip `@9:T56`, access_zip `@9:T53`), line 22's (`@10:T18`, `@10:T15`), line 23's two and line 24's two, both blocks filled at once with distinct values. The gating set and `PART_2_LINES` become `range(13, 25)`, the generator count 417. New, `@pytest.mark.slow`: `test_line_20_savings_ticks_its_own_box` (`savings` "yes" ticks row a's Savings widget in its own state from `export_state`; Checking stays off); `test_still_have_prints_neither_while_unanswered` (both boxes off with `still_have` absent; `"no"` ticks the No widget alone).
- [ ] **Step 2: Run them red.** The four files of Task 3 Step 2. Expected, and nothing else: `KeyError: 'f107_l20'` (and each group), `_capacity`'s `StopIteration` in the blank-row test for each new group, the past-capacity `ValueError`, the `SHEET_PAGES` equality, the gating set and tier 2's line set (`range(13, 20)` found), `assert 330 == 417`, and the two new tests on unbound widgets.
- [ ] **Step 3: Implement and render** into `…/4gii-crops/t2c --unseen` (94 crops), under Task 3 Step 3's rules.
- [ ] **Step 4: Outputs and twins.** Run the tool; copy the 37 caps and labels; count 108; `ASSERTED_CASES` = Step 0's value + N2, N2 the schema's count of lines 20–24 bindings from the coverage test's red (87 predicted, 417 − 330), "+ N2 (4g-ii Task 4): lines 20-24's N2 bindings, each asserted"; a disagreement among the three counts stops the task, as in Task 3.
- [ ] **Step 5: Run them green** with Task 3 Step 5's commands; tier 1 holds each ZIP twin as its own case; 4g-i's blank-row test and both tier 2 part 2 tests are green for lines 13–24.
- [ ] **Step 6: Commit.** `/opt/local/bin/git add data/forms/field_index/tools/build_form_107.py data/forms/schemas/form_107.json data/forms/schemas/form_107.limits.json data/forms/field_index/audit/step2_verification.json frontend/src/constants/affairsLimits.ts backend/apps/intake/tests/test_affairs_frontend_copy.py backend/apps/forms/tests/test_form_107_prints.py backend/apps/forms/tests/test_form_107_schema.py backend/apps/forms/tests/test_form_107_generator.py backend/apps/forms/tests/test_oracle_tier2.py`; `/opt/local/bin/git commit -m "Write Form 107 lines 20-24 from build_form_107.py, each placement checked against its crop"`.
- [ ] **Step 7: Gate.** `zsh $J/gate_task.sh <full sha> 4gii-t2c`.

---

### Task 5: Lines 25–28 and page 12's line 27–28 boxes; the EIN filter first (ii.2d)

Two commits. The first leaves line 27's EIN blank when its digits are the filer's own SSN, ITIN or other SSN (G14, R-49), before any box binds it. The second places lines 25–28 and page 12's line 27–28 boxes, completing Form 107.

Rulings carried: as Task 3, plus R-15, R-19, R-21, R-22, R-49 with G14, R2-4; Rulings 4gii-3, 4gii-14, 4gii-22.

**Files** (at af42acb; re-verify after the rebase):
- Commit 1: `backend/apps/forms/services/answer_records.py` (`_secret_numbers` beside `is_nine_digits`, `:142`; the filter in `record_value`'s printed-rows branch, `:505-548`); `backend/apps/forms/tests/test_answer_records.py`.
- Commit 2: Task 4's files (caps 132, gating set to 29, generator count 492) and `data/forms/field_index/README.md:30`.

**Interfaces:**
- Consumes: `is_nine_digits`, `record_value` (af42acb); 4g-i's `is_ein_shaped`, the `ein` printer through `AFFAIRS_CELLS`, the computed cells `site_name_and_address`, `unit_name_and_address` (line 25), `court`, `case_title_1`, `case_title_2`, `status_pending`, `status_on_appeal`, `status_concluded`, `status_words` (26), `name_and_address`, `dates_existed` (27), `name_and_address` (28); `affairs_line_26_no`, `affairs_l25_rows` … `affairs_l28_rows`; Task 3's tests.
- Produces:
  - `_secret_numbers(session) -> frozenset[str]` in `answer_records.py`: the nine ASCII digits of each of `DebtorInfo.ssn`, `PetitionAnswers`' `itin` and `other_ssn` that `is_nine_digits` accepts, read by attribute (`getattr(session, "debtor_info", None)`; the petition record through the module's reader and `get_answers()`). A missing record or other value adds nothing, nothing raises, and the set never leaves the forms' and gaps' checks. Task 6 imports it.
  - **The filter:** in `record_value`, an `affairs.l27_rows[].ein` value (nine digits from 4g-i's printer) in `_secret_numbers(session)` prints `""`, on slots and sheet alike, the set computed once a call.
  - **Gates** (commit 2): `check25`, `check27a`, `check28`, as Task 3's.
  - **Placements** (commit 2, Ruling 4gii-18):
    - **25** (p11): the tool's line 24 table (Task 4, in `build_form_107.py`) with 25 in each widget name.
    - **26** (p11): `Case title1 26`, `Case title2 26` case_title_1, case_title_2 (R-11); `Case number 26` case_number; `Case nature 26` nature; `Court Name 26` court_name; `Court address 26` court_street; `Court City 26`, `Court State 26`, `Court ZIP Code 26` court_city, court_state, court_zip. `check26`'s five widgets (R-15): `@11:T19` (Yes) binds `affairs.l26_answer` as `{"true": <state>}`, a single box, as line 5's Yes `check3@2:T26` binds `affairs.l5_answer` (4g-i's final-review fix: `_emit` blanks a single box on `"no"`, while a `{"yes": …}` map raises `UnmappedChoice` on it, which would refuse every filer's Form 107 under line 26's No); `@11:T18` (No) is a derived row, `source: "derived"`, `binding: null`, `rule: "affairs_line_26_no"`, its state from the index, producer `derived:affairs_line_26_no`; `@11:T23`, `@11:T25`, `@11:T27` bind `affairs.l26_rows[].status_pending`, `status_on_appeal`, `status_concluded`, each `{"true": <its state>}` (`/pending`, `/on appeal`, `/concluded` through `export_state`).
    - **27** (rows a, b p11, row c p12): `Business Name 27{r}` name; `address 27{r}`, `Address2 27{r}`, `City 27{r}`, `State 27{r}`, `ZIP Code 27{r}` the address; `Describe nature 27{r}` nature; `Debtor1.Employer Identification Number27{r}` ein (combs, MaxLen 9, R-21); `Accountant Name 27{r}` accountant; `Date from 27{r}` from; `Date to 27a`, `Date to 27b@11:T57`, `Date to 27b@12:T13` rows a, b, c's to (R-18). The five connection boxes are scalar single boxes, `conditional_on: affairs_l27_rows`, no sheet column, each key on the widget the form prints its words beside, in that widget's state (R-19, R2-4):

      | Key | Widget | State |
      |---|---|---|
      | `affairs.l27_sole_proprietor` | `check Sole Proprietor 27` | `/yes` |
      | `affairs.l27_llc` | `check LLC 27` | `/no` |
      | `affairs.l27_partner` | `check Partner 27` | `/yes` |
      | `affairs.l27_officer` | `check Executive 27` | `/no` |
      | `affairs.l27_owner` | `check CorpOwner 27` | `/yes` |

      States are read with `export_state` and checked against this table (p11 T32–T36); a difference stops the task.
    - **28** (p12): `Name 28` name; `address 28`, `Address2 28`, `City 28`, `State 28`, `ZIP Code 28` the address; `Date 28` date.

    The run asserts no line 25–28 widget (15, 14, 40, 9) is left unplaced; the docstring says the tool writes lines 1–28 and page 12.
  - **Capacities:** line 27 takes 3 rows; 25, 26, 28 take 1.
  - **Sheet groups** `f107_l25` … `f107_l28`, D§4.4's columns, built as Task 3's. Line 26's are line 9's at 462, its status column (the word) binding `affairs.l26_rows[].status_words` and covering the three status slots (4g-i's final-review fix: a `covers` column prints its list as it is, so `affairs.l26_rows[].status` would print the stored key, such as `on_appeal`; `status_words` prints `STATUS_WORDS`' word, pinned to `check26`'s page 11 boxes); line 27's `dates_existed` covers `from` and `to`.
  - **Labels and caps:** OC §2.7's last 24 labels (25: 8, 26: 6, 27: 6, 28: 4); `caps["l26_rows.case_title"]` sums its two boxes. 132 caps and labels. Addendum: 75 new (line 26's derived No among them), 492 in all.

- [ ] **Step 0: Check for drift.** Re-grep this task's cites by symbol (`is_nine_digits`, `record_value`'s printed-rows branch, `README.md`'s "Form 107 lines 1–12"). `GROUPS` holds `f107_l24`; `ASSERTED_CASES`, read from `test_oracle_tier2.py`, equals `CASES_OUTSIDE_PART_2` plus the lines 13–24 binding count (Task 4's value, recorded here); `PART_2_LINES` is `range(13, 25)`; 108 caps; generator count 417. Otherwise stop.
- [ ] **Step 1 (commit 1): Write the failing tests** in `test_answer_records.py`, `_secret_numbers` imported at the top beside the file's other `answer_records` names (the store guard is 4g-i's, Ruling 4gii-22):
  - `test_an_ein_equal_to_the_filers_ssn_or_itin_prints_blank`, over three sources: `DebtorInfo.ssn` "123-45-6789", or `answer_petition` with `itin` "912-70-1234" or `other_ssn` "234-56-7890"; plus `answer_property_affairs(session, l27_answer="yes", l27_rows=[{"name": "Demo Shop", "from": "01/02/2020", "ein": <the source's digits as "NN-NNNNNNN">}])`. `record_value(session, "affairs.l27_rows[].ein") == [""]`; a second row's "98-7654321" prints `"987654321"` in the same call.
  - `test_a_session_with_no_debtor_row_matches_no_ein`: no `DebtorInfo`, no `PetitionAnswers`: `_secret_numbers(session) == frozenset()`, nothing raises, "12-3456789" prints `"123456789"`.
- [ ] **Step 2: Run them red.** `pt.sh apps/forms/tests/test_answer_records.py --ds=config.settings.test -q`: `ImportError while importing test module` (`cannot import name '_secret_numbers'`), so no test of the file runs; nothing else (4g-i's import rule, R2-i-4).
- [ ] **Step 3: Implement** `_secret_numbers` and the filter.
- [ ] **Step 4: Run green**, then `pt.sh apps/forms/tests/test_answer_records.py apps/forms/tests/test_oracle_tier1.py --ds=config.settings.test -q`.
- [ ] **Step 5: Commit 1.** `/opt/local/bin/git add backend/apps/forms/services/answer_records.py backend/apps/forms/tests/test_answer_records.py`; `/opt/local/bin/git commit -m "Leave line 27's EIN blank when it is the filer's own SSN or ITIN"`.
- [ ] **Step 6 (commit 2): Write the failing tests.**
  - `GROUPS` gains `("l25_answer", "l25_rows", 1, L25_ROW, "25.2")`, `("l26_answer", "l26_rows", 1, L26_ROW, "26.2")`, `("l27_answer", "l27_rows", 3, L27_ROW, "27.4")`, `("l28_answer", "l28_rows", 1, L28_ROW, "28.2")`, with `L25_ROW = L24_ROW`, `L26_ROW = {"case_title": "Demo County v. Demo Filer", "status": "pending"}`, `L27_ROW = {"name": "Demo Shop", "from": "01/02/2020"}`, `L28_ROW = {"name": "Demo Bank", "date": "03/04/2025"}`. `SHEET_PAGES` gains `f107_l25: 11`, `f107_l26: 11`, `f107_l27: 11`, `f107_l28: 12`; the title table the four.
  - Task 3's parametrized tests widen to all 16 groups (line 27's five boxes count as `affairs_l27_rows` fields in the Yes test). The address test gains line 25's two blocks, line 26's court block, line 27 rows a, b and c, and line 28, and a case reading three distinct `to` dates from `Date to 27a`, `Date to 27b@11:T57` and `Date to 27b@12:T13`. Gating set and `PART_2_LINES` `range(13, 29)`; generator count 492; the caps test gains `len(caps) == len(labels) == 132` and the `l26_rows.case_title` sum.
  - New, `@pytest.mark.slow`:
    - `test_line_26s_boxes_tick_what_the_filer_gave`: Yes with a "pending" row ticks `@11:T19` and `@11:T23` only; No ticks `@11:T18` alone; unanswered ticks none.
    - `test_line_27s_boxes_print_only_under_yes`: `l27_llc` "yes" under `l27_answer` "no", or with it absent, ticks no connection box; under "yes", the LLC box alone.
    - `test_each_line_27_key_ticks_the_box_the_form_prints_its_words_beside`: line 27 Yes with one row, over the key → (widget, state) table above: that key alone ticks exactly that widget in that state (R2-4).
    - `test_an_ein_equal_to_the_filers_ssn_leaves_the_combs_blank`: `DebtorInfo.ssn` "123-45-6789", row `ein` "12-3456789": the drawn `Debtor1.Employer Identification Number27a` reads `""`; "98-7654321" reads "987654321".
    - `test_an_ein_equal_to_the_filers_ssn_prints_on_no_sheet` (G14): the same SSN, line 27 Yes with five rows, row 4's `ein` "12-3456789" and row 5's "98-7654321": the `f107_l27` sheet's EIN cell is `""` on "27.4" and "987654321" on "27.5".
- [ ] **Step 7: Run them red.** The four files of Task 3 Step 2. Expected, and nothing else: `KeyError: 'f107_l25'` (and each group), `_capacity`'s `StopIteration` in the blank-row test for each new group, the past-capacity `ValueError`, the `SHEET_PAGES` equality, the gating set and tier 2's line set (`range(13, 25)` found), `assert 417 == 492`, `108 == 132`, and the new tests on unbound widgets.
- [ ] **Step 8: Implement and render** into `…/4gii-crops/t2d --unseen` (78 crops), under Task 3's rules; line 26's derived row and line 27's five boxes are each viewed against the words beside them.
- [ ] **Step 9: Outputs and twins.** Run the tool; copy the 24 caps and labels (132); count 132; `README.md:30` "Form 107 lines 1–12" becomes "Form 107 lines 1–28" (it already names the crop method); `ASSERTED_CASES` = Step 0's value + N3, N3 the schema's count of lines 25–28 bindings from the coverage test's red (75 predicted, 492 − 417, line 26's derived No among them), "+ N3 (4g-ii Task 5): lines 25-28's N3 bindings and line 26's derived No (derived:affairs_line_26_no), each asserted = <total>."; a disagreement among the three counts stops the task, as in Task 3.
- [ ] **Step 10: Run them green**: Task 3 Step 5's commands plus `pt.sh apps/forms/tests/test_rule_fixes.py apps/forms/tests/test_derivations.py --ds=config.settings.test -q`. Tier 2 joins the derived row on `derived:affairs_line_26_no`; tier 1 draws `Date to 27b`'s two widgets each alone; 4g-i's blank-row test and both tier 2 part 2 tests are green for all 16 groups.
- [ ] **Step 11: Commit 2.** `/opt/local/bin/git add data/forms/field_index/tools/build_form_107.py data/forms/schemas/form_107.json data/forms/schemas/form_107.limits.json data/forms/field_index/audit/step2_verification.json data/forms/field_index/README.md frontend/src/constants/affairsLimits.ts backend/apps/intake/tests/test_affairs_frontend_copy.py backend/apps/forms/tests/test_form_107_prints.py backend/apps/forms/tests/test_form_107_schema.py backend/apps/forms/tests/test_form_107_generator.py backend/apps/forms/tests/test_oracle_tier2.py`; `/opt/local/bin/git commit -m "Write Form 107 lines 25-28 and page 12 from build_form_107.py, each placement checked against its crop"`.
- [ ] **Step 12: Gate.** `zsh $J/gate_task.sh <commit 2's full sha> 4gii-t2d`; counts, final `ASSERTED_CASES`, and Tasks 3–5's summed crops viewed and unreadable through `printf`.

---

### Task 6: The server's gaps for step 11, with every pinned twin (ii.4a)

Two commits. The first is behavior-preserving: `affairs.py` and `affairs_fit.py` read their tables through step 10's part, and no test changes. The second adds step 11's part, its 53 sentences on both sides, its tables, `property_affairs_step_gaps` and the case file. Nothing is spliced into Complete yet (Task 12).

Rulings carried: R-11, R-13, R-16, R-19, R-21, R-26, R-46, R-49 with G14, R-50, R2-1, R2-7; PF-2, FR-STATE, 4f-R22, 4f-ii-R9, 4f-ii-R10; Rulings 4gii-2, 4gii-9, 4gii-10, 4gii-11, 4gii-17, 4gii-21.

**Files** (at af42acb; re-verify after the rebase):
- Commit 1: `backend/apps/intake/affairs.py` (`STEP` `:38`, `_LINES` `:190`, `_LISTS_OF_LINE` `:203`, `rows_print` `:302`, `measured_cells` `:312` with its `FinancialAffairsAnswers.LIST_CELLS` read at `:318`, `_line_details` `:346` with its reads at `:362`, `:375`, `:377` and its line 6 and line 11 literals at `:371`, `:379`, `affairs_step_gaps` `:384-423`); `backend/apps/forms/services/affairs_fit.py` (`_slot_refused` `:60`, `_sheet_refused` `:78`, `too_long` `:106`).
- Commit 2: those two; `frontend/src/constants/copy.ts` (after step 10's gap block); `frontend/src/components/wizard/steps/affairs/affairsGaps.ts` (`AffairsList` `:83-93`, `AFFAIRS_ROW_NOUNS` `:195`, `AFFAIRS_REQUIRED_CELLS` `:209`); create `frontend/src/components/wizard/steps/affairs/propertyGapCases.json` and `backend/apps/intake/tests/test_affairs_part_2_gaps.py`; modify `backend/apps/intake/tests/test_affairs_frontend_copy.py`, `frontend/src/test/upl-affairs-copy.test.ts`, `frontend/src/test/reading-level.test.ts`.
- Frozen: step 10's 33 sentences, `affairsGapCases.json`, and `affairsGaps.ts`' line 6 and line 11 branches (`:349-404`).

**Interfaces:**
- Consumes: `is_counted_row`, `is_mm_dd_yyyy`, `is_ein_shaped`, `_SPLIT_BOX` (4g-i); `PropertyAffairsAnswers.LIST_CELLS`, `TICK_KEYS`, `AFFAIRS_DATE_CELLS`, `AFFAIRS_AMOUNT_CELLS` (4g-i Task 3); `_secret_numbers` (Task 5); the 95 caps and labels (Tasks 3–5); `is_plain_amount`, `is_last_4` (af42acb).
- Produces in `affairs.py` (Ruling 4gii-21):
  - `AffairsPart = namedtuple("AffairsPart", "record_attr step lines lists_of_line")`; `PART_1 = AffairsPart("financial_affairs", "last_few_years_1", _LINES, _LISTS_OF_LINE)` (commit 1); `PART_2 = AffairsPart("property_affairs", "last_few_years_2", tuple(range(13, 29)), {n: (f"l{n}_rows",) for n in range(13, 29)})` (commit 2).
  - `_LIST_CELLS`: `{**FinancialAffairsAnswers.LIST_CELLS}` in commit 1, `{**FinancialAffairsAnswers.LIST_CELLS, **PropertyAffairsAnswers.LIST_CELLS}` in commit 2 (disjoint lists).
  - `rows_print(answers, debt_nature, part=PART_1)`; `measured_cells(list_name, row)`, its cells from `_LIST_CELLS`; `_line_details(line, answers, part=PART_1)`, its lists from `part.lists_of_line[line]`, cells from `_LIST_CELLS`, date and amount sets `AFFAIRS_DATE_CELLS`/`AFFAIRS_AMOUNT_CELLS`. Defaults keep every 4f caller unchanged, and commit 1's swaps change nothing (4g-i pins the shared sets equal to `FinancialAffairsAnswers`' aliases).
  - `_OTHER_OF_LINE = {6: AFFAIRS_DETAIL_L6_OTHER}` and `_LAST_4_OF_LINE = {11: AFFAIRS_DETAIL_L11_LAST_4}` replace the literal checks (commit 1); commit 2 adds line 20 (`AFFAIRS_DETAIL_L20_OTHER`, `AFFAIRS_DETAIL_L20_LAST_4`) and `_TRIMMED = frozenset({("l20_rows", "other_text")})` (Ruling 4gii-9).
  - `property_affairs_step_gaps(session) -> list[Gap]`, step `"last_few_years_2"`, gates `forms=()`, details `forms=("form_107",)`, in order (D§5.1, §5.2, Ruling 4gii-10): (1) the 16 gates in line order; (2) each Yes line's details from `_line_details(n, answers, PART_2)`: `_NONE` when no row counts, else `_ROW` once when a counted row misses a `REQUIRED_CELLS` group, then line 20's Other, `AFFAIRS_DETAIL_DATE.format(line=n)`, `AFFAIRS_DETAIL_AMOUNT.format(line=n)`, line 20's last 4; for line 27, `AFFAIRS_DETAIL_L27_BOXES` first (no `TICK_KEYS` key `"yes"`), then `_line_details`' details, then `AFFAIRS_DETAIL_L27_EIN` (a given `ein` `is_ein_shaped` refuses), then `AFFAIRS_DETAIL_L27_EIN_SAME` (a shaped `ein` in `_secret_numbers(session)`), each at most once; (3) each too-long text in line, row, cell order, rows numbered as counted, in `PETITION_DETAIL_TOO_LONG_ROW`'s words with the list's noun. No stale-branch gate, no state, ZIP or `still_have` detail (PF-2, FR-STATE, G8). Rows under a No are judged by nothing. The record is read by attribute (`getattr(session, "property_affairs", None)`); no record lists the 16 gates.
- Produces in `affairs_fit.py`: `too_long(session, part=PART_1) -> list[Measured]`; `_SPLIT`, built from `_SPLIT_BOX`, replaces `_slot_refused`'s literal `"case_title"`, so line 26's case title and line 19's trust split at their own boxes (R-11); `capacity.get(list_name, 0)` and `next(…, None)` in `_sheet_refused` (R-13); `_PRINTED_AS` gains `("l20_rows", "other_text"): "other_words"`.
- Produces in `affairsGaps.ts` (R1-1, R2-1): `export type PropertyList = 'l13_rows' | … | 'l28_rows'`, beside `AffairsList` (step 10's alone; it keys `AFFAIRS_LIST_CELLS`); `export type Form107List = AffairsList | PropertyList`; `AFFAIRS_ROW_NOUNS: Record<Form107List, string>` and `AFFAIRS_REQUIRED_CELLS: Record<Form107List, readonly (readonly string[])[]>`, each gaining the 16 lists, each `= {` kept on its declaration's first line (`_record_body`).
- The 53 sentences, in `copy.ts` with `// DRAFT: counsel C-41` directly above and in `affairs.py` with `# DRAFT: counsel C-41`, word for word from OC §2.2–§2.5 and G14 (apostrophes copied, never retyped):

  | Line | `AFFAIRS_GATE_L<n>` |
  |---|---|
  | 13 | Say whether you gave gifts with a total value of more than $600 per person. Line 13 counts back 2 years from the day you file. |
  | 14 | Say whether you gave gifts or contributions with a total value of more than $600 to any charity. Line 14 counts back 2 years from the day you file. |
  | 15 | Say whether you lost anything because of theft, fire, other disaster or gambling. Line 15 counts back 1 year from the day you file. It also covers the time since you filed. |
  | 16 | Say whether you, or anyone acting for you, paid or transferred property to anyone you consulted. The form means anyone you consulted about seeking bankruptcy or preparing a bankruptcy petition. Line 16 counts back 1 year from the day you file. |
  | 17 | Say whether you, or anyone acting for you, paid or transferred property to anyone who promised to help you deal with your creditors or to make payments to your creditors. Line 17 counts back 1 year from the day you file. |
  | 18 | Say whether you sold, traded or transferred property to anyone. This does not include property transferred in the ordinary course of your business or financial affairs. Line 18 counts back 2 years from the day you file. |
  | 19 | Say whether you transferred property to a self-settled trust or similar device of which you are a beneficiary. Line 19 counts back 10 years from the day you file. |
  | 20 | Say whether any financial account or instrument held in your name or for your benefit was closed, sold, moved or transferred. Line 20 counts back 1 year from the day you file. |
  | 21 | Say whether you now have a safe deposit box or other depository. It covers securities, cash or other valuables. Also say whether you had one within 1 year before you file. |
  | 22 | Say whether you stored property in a storage unit or a place other than your home. Line 22 counts back 1 year from the day you file. |
  | 23 | Say whether you hold or control property that someone else owns. This includes property you borrowed, are storing or hold in trust for someone. |
  | 24 | Say whether a governmental unit has told you that you may be liable or potentially liable under an environmental law. This includes a notice that you are in violation of one. Line 24 covers a notice no matter when it happened. |
  | 25 | Say whether you have told a governmental unit about a release of hazardous material. Line 25 covers a release no matter when it happened. |
  | 26 | Say whether you have been a party in a judicial or administrative proceeding. It must be under an environmental law. This includes settlements and orders. Line 26 covers a proceeding no matter when it happened. |
  | 27 | Say whether you owned a business or had any of the connections to a business that line 27 lists. Line 27 counts back 4 years from the day you file. |
  | 28 | Say whether you gave a financial statement about your business to anyone. This includes financial institutions, creditors and other parties. Line 28 counts back 2 years from the day you file. |

  | Line | `AFFAIRS_DETAIL_L<n>_NONE` | `AFFAIRS_DETAIL_L<n>_ROW` |
  |---|---|---|
  | 13 | Add the gift. | Each gift on line 13 needs a description, the person's name, a date and a value. |
  | 14 | Add the gift or contribution. | Each gift on line 14 needs a description, the charity's name, a date and a value. |
  | 15 | Add the loss. | Each loss on line 15 needs a description, a date and a value. |
  | 16 | Add the payment or transfer to the person you consulted. | Each payment on line 16 needs the name of the person paid, a date and an amount. |
  | 17 | Add the payment or transfer. | Each payment on line 17 needs the name of the person paid, a date and an amount. |
  | 18 | Add the transfer. | Each transfer on line 18 needs the name of the person who received it, a description and a date. |
  | 19 | Add the transfer to the trust. | Each transfer on line 19 needs the trust's name, a description and a date. |
  | 20 | Add the account. | Each account on line 20 needs the institution's name, the date it was closed, sold, moved or transferred. It also needs the last balance. |
  | 21 | Add the safe deposit box. | Each safe deposit box on line 21 needs the institution's name and a description of the contents. |
  | 22 | Add the storage unit. | Each storage unit on line 22 needs the facility's name and a description of the contents. |
  | 23 | Add the property you hold for someone else. | Each property on line 23 needs the owner's name, a description and a value. |
  | 24 | Add the site you were notified about. | Each site on line 24 needs the site's name, the governmental unit's name and the date of notice. |
  | 25 | Add the site of the release. | Each site on line 25 needs the site's name, the governmental unit's name and the date of notice. |
  | 26 | Add the environmental case. | Each case on line 26 needs a case title and a status. |
  | 27 | Add the business. | Each business on line 27 needs a business name and a From date. |
  | 28 | Add the financial statement. | Each statement on line 28 needs the name of who received it and the date issued. |

  And: `AFFAIRS_DETAIL_L27_BOXES` "Check each kind of connection to a business that applies on line 27."; `AFFAIRS_DETAIL_L20_LAST_4` "Line 20 asks for only the last 4 digits of the account number. Check what you typed."; `AFFAIRS_DETAIL_L27_EIN` "An EIN has 9 digits. Check the EIN on line 27."; `AFFAIRS_DETAIL_L20_OTHER` "Say what each line 20 account marked Other was."; `AFFAIRS_DETAIL_L27_EIN_SAME` "The EIN on line 27 is the same as a Social Security number or ITIN you gave. Check the EIN on line 27." (G14).
- The tables (commit 2, both sides):
  - **`AFFAIRS_ROW_NOUNS`** gains `l13_rows` gift, `l14_rows` gift, `l15_rows` loss, `l16_rows` payment, `l17_rows` payment, `l18_rows` transfer, `l19_rows` transfer, `l20_rows` account, `l21_rows` safe deposit box, `l22_rows` storage unit, `l23_rows` property, `l24_rows` site, `l25_rows` site, `l26_rows` case, `l27_rows` business, `l28_rows` financial statement (26 in all).
  - **`REQUIRED_CELLS`** gains (G8; each inner tuple "any one of"; no address ever required): `l13_rows`, `l14_rows` (`description`,), (`name`,), (`date_1`, `date_2`), (`value_1`, `value_2`); `l15_rows` (`description`,), (`date`,), (`value`,); `l16_rows`, `l17_rows` (`name`,), (`date_1`, `date_2`), (`amount_1`, `amount_2`); `l18_rows` (`name`,), (`description`,), (`date`,); `l19_rows` (`trust`,), (`description`,), (`date`,); `l20_rows` (`name`,), (`date`,), (`balance`,); `l21_rows`, `l22_rows` (`name`,), (`contents`,); `l23_rows` (`name`,), (`description`,), (`value`,); `l24_rows`, `l25_rows` (`site_name`,), (`unit_name`,), (`date`,); `l26_rows` (`case_title`,), (`status`,); `l27_rows` (`name`,), (`from`,); `l28_rows` (`name`,), (`date`,).

- [ ] **Step 0: Check for drift.** `/usr/bin/grep -n "Object.keys\|Object.entries\|for (const .* in " frontend/src/components/wizard/steps/affairs/affairsGaps.ts`: nothing may iterate `AFFAIRS_ROW_NOUNS` or `AFFAIRS_REQUIRED_CELLS` (at af42acb `:379` and `:429` index them by `list`); a hit iterating either stops the task, any other is recorded. `_secret_numbers` and `is_ein_shaped` import from `answer_records`, the two shared sets from `apps.intake.models`.
- [ ] **Step 1 (commit 1): Refactor** as listed, nothing else.
- [ ] **Step 2: Run the guard.** `pt.sh apps/intake/tests/test_affairs_gaps.py apps/intake/tests/test_affairs_frontend_copy.py apps/intake/tests/test_completion_gaps.py apps/intake/tests/test_completion.py apps/forms/tests/test_form_107_prints.py --ds=config.settings.test -q`: every test green and unedited; `ruff check` on both files.
- [ ] **Step 3: Commit 1.** `/opt/local/bin/git add backend/apps/intake/affairs.py backend/apps/forms/services/affairs_fit.py`; `/opt/local/bin/git commit -m "Read Form 107's gap tables through one part, for step 10"`.
- [ ] **Step 4 (commit 2): Write the failing tests.**
  - `test_affairs_part_2_gaps.py` (sessions as `test_affairs_frontend_copy.py`'s `_built` builds them, `answer_household(..., financial_affairs=None)`, answers through `answer_property_affairs`, a `DebtorInfo` row where named):
    - `test_an_unanswered_step_11_lists_sixteen_gates_in_line_order`: `[AFFAIRS_GATE_L13 … AFFAIRS_GATE_L28]`, kind `"gate"`, step `"last_few_years_2"`, forms `()`.
    - `test_line_27_yes_with_no_box_ticked_is_its_first_detail`: every line answered, line 27 Yes with a full row and no ticks: `AFFAIRS_DETAIL_L27_BOXES` first, kind `"detail"`, forms `("form_107",)`.
    - `test_a_yes_with_no_row_asks_for_one` (13–28, `_NONE`); `test_a_row_missing_a_required_box_is_named_once` (13–28; two short rows give `_ROW` once; `date_2` alone meets (`date_1`, `date_2`) on lines 13, 14, 16, 17).
    - `test_line_27_with_a_blank_to_raises_nothing`; `test_no_address_box_is_ever_required`.
    - `test_line_20_other_without_words_is_a_detail` (`other` "yes", `other_text` "   "; none with `other` absent).
    - `test_every_malformed_part_2_date_or_amount_is_a_detail_on_its_own_line`: over every (list, cell) of `PropertyAffairsAnswers.LIST_CELLS` in `AFFAIRS_DATE_CELLS` or `AFFAIRS_AMOUNT_CELLS`, "13/40/2026" or "12.345", then "01/02/٢٠٢٦" or "١٢٫٥", in an otherwise complete row: `AFFAIRS_DETAIL_DATE.format(line=n)` or `AFFAIRS_DETAIL_AMOUNT.format(line=n)`, n its own line (R1-12).
    - `test_line_20s_last_4_and_line_27s_ein_are_checked`: `last_4` "12a4" gives `_L20_LAST_4`; `ein` "12-345678", "ab123456789", "123-45-6789", "12 3456789", "١٢-٣٤٥٦٧٨٩" each give `_L27_EIN`; "12-3456789" and "123456789" none (R-21).
    - `test_an_ein_equal_to_your_ssn_is_named_without_its_digits`: over `DebtorInfo.ssn`, `itin` and `other_ssn`: `AFFAIRS_DETAIL_L27_EIN_SAME`, kind `"detail"`, forms `("form_107",)`, its message the constant exactly, no message holding the digits or any four-digit run (`re.search(r"[0-9]{4}", message)` is None) (G14).
    - `test_a_session_with_no_debtor_row_lists_no_ein_match` (as `/gaps/` reads an unfinished intake: nothing raises); `test_rows_under_a_no_are_judged_by_nothing`.
    - `test_a_too_long_part_2_text_names_its_row_as_it_prints`: a leading all-blank row, then a row whose name is over `l13_rows.name`'s cap: "Your answer for line 13's name of the person who got the gift, in gift 1, is too long to fit on Form 107." (the label re-read from the limits file).
    - `test_a_labelled_cell_with_no_slot_never_breaks_complete`: `completion_gaps(session)` with every labelled cell at cap + 1, four rows a list: a list, no `KeyError`, no `StopIteration` (R-13).
    - `test_line_19s_trust_is_measured_across_both_boxes`: first assert 4g-i's trust "Demo Family Irrevocable Living Trust of Demo Filer, dated 2019" fits the summed cap and `split_at_box` leaves a non-empty second half; no detail; one word more than both boxes take gives one (R1-11).
    - `test_line_20s_other_words_are_measured_as_printed`: Other ticked, words at the cap padded with spaces: no detail (R-26).
  - `test_affairs_frontend_copy.py`: `test_the_gap_sentences_are_the_browsers` counts 86, both ways unchanged; module-level `SERVER_ONLY_SENTENCES = frozenset({"AFFAIRS_DETAIL_L27_EIN_SAME"})`, commented; `test_the_row_nouns_and_required_cells_are_the_browsers` counts 26; `test_the_case_file_is_what_the_server_says`' coverage loop takes `seen` from both case files, skips `SERVER_ONLY_SENTENCES` and runs `PER_LINE` over `range(2, 29)`; new `PROPERTY_CASES`, `_built_part_2(user, district, answers)` and `test_the_part_2_case_file_is_what_the_server_says` (each case's `[{"message", "kind"}]` equals its `gaps`; each `Gap` step `"last_few_years_2"`, forms `()` for a gate, `("form_107",)` for a detail (R2-7); at least 40 cases, some with no gap).
  - `propertyGapCases.json`, a list of `{name, answers, gaps}`, written whole in this step, before Step 6's implementation runs: every case's `gaps` comes by hand from this task's sentence tables and D§5.1–§5.2's order (a too-long sentence from `PETITION_DETAIL_TOO_LONG_ROW`, the noun table and the label in `form_107.limits.json`), never from the server's output. It holds: G7's boxes detail; each "any one of" pair with only its second cell; each EIN shape; the padded and the blank line 20 Other; the leading blank row; line 27 No with ticks and rows kept (no gap); line 27 unanswered with ticks (its gate alone); a blank line 27 To; a malformed last 4; `NN-NNNNNNN` (no detail); line 27 Yes with no box and no row (BOXES then NONE); all sixteen No; and one case for each remaining gate, `_NONE`, `_ROW` and line detail sentence. In Step 7 the server must match the file as written; a mismatch is settled against D§5.2: a wrong case is fixed by hand and logged with the D§ line that decides it, a wrong server is fixed. Task 7's browser run on the unedited file is the independent second side.
  - `upl-affairs-copy.test.ts`: `APPROVED` gains the 53 sentences (106 in this PR with Task 1's).
  - `reading-level.test.ts`: the step 10 block scores the new sentences with no edit; a new `it.each` scores each `AFFAIRS_CELL_LABELS` value keyed `l13_rows.` … `l28_rows.` in `PETITION_DETAIL_TOO_LONG_ROW` (its noun, n = 100, "Form 107"), and `it('finds the 95 step 11 labels')` expects 95.
- [ ] **Step 5: Run them red.** `pt.sh apps/intake/tests/test_affairs_part_2_gaps.py apps/intake/tests/test_affairs_frontend_copy.py --ds=config.settings.test -q`: `ImportError while importing test module` for the new file (`cannot import name 'property_affairs_step_gaps'`); in `test_affairs_frontend_copy.py`, which reads `affairs.<name>` as it does today, `assert 33 == 86`, `assert 10 == 26` and the part 2 case runner's `AttributeError: … 'property_affairs_step_gaps'`. vitest on the two frontend tests: new `APPROVED` rows `undefined`, the labels block finds 0. Nothing else.
- [ ] **Step 6: Implement** commit 2. The case file stays as Step 4 wrote it.
- [ ] **Step 7: Run them green.** `pt.sh apps/intake/tests/test_affairs_part_2_gaps.py apps/intake/tests/test_affairs_frontend_copy.py apps/intake/tests/test_affairs_gaps.py apps/intake/tests/test_completion_gaps.py apps/intake/tests/test_completion.py --ds=config.settings.test -q`; `fe.sh npx vitest run --maxWorkers=2 src/test/upl-affairs-copy.test.ts src/test/reading-level.test.ts src/components/wizard/steps/affairs src/components/wizard/steps/__tests__/LastFewYears1Step.test.tsx`; `tsc`; `eslint`, prettier, `ruff check`.
- [ ] **Step 8: Commit 2.** `/opt/local/bin/git add backend/apps/intake/affairs.py backend/apps/forms/services/affairs_fit.py frontend/src/constants/copy.ts frontend/src/components/wizard/steps/affairs/affairsGaps.ts frontend/src/components/wizard/steps/affairs/propertyGapCases.json backend/apps/intake/tests/test_affairs_part_2_gaps.py backend/apps/intake/tests/test_affairs_frontend_copy.py frontend/src/test/upl-affairs-copy.test.ts frontend/src/test/reading-level.test.ts`; `/opt/local/bin/git commit -m "List step 11's gaps for Form 107 lines 13-28 (not yet spliced)"`.
- [ ] **Step 9: Gate.** `zsh $J/gate_task.sh <commit 2's full sha> 4gii-t4a`.

---

### Task 7: The browser's copy of step 11's gaps (ii.4b)

The browser's functions, types and its own run of the case file: step 11's Continue waits for `propertyGate`, and its status region lists `openPropertyGaps`.

Rulings carried: R-16, R-21, R2-1, R2-15; FR-PICK-CAP; Ruling 4gii-9.

**Files** (at af42acb; re-verify after the rebase): create `frontend/src/components/wizard/steps/affairs/propertyGaps.ts` and `affairs/__tests__/propertyGaps.test.ts`; modify `affairsGaps.ts` (`export` added to `blank`, `isMmDdYyyy`, `isLast4`, `counted`, `misshapen`, `DATE_CELLS` and `AMOUNT_CELLS`, each record-free; no body or type changes, nothing else), `affairs/index.ts`, `frontend/src/types/api.ts` (beside `FinancialAffairs` `:850` and `IntakeSession.financial_affairs?` `:53`), `backend/apps/intake/tests/test_affairs_frontend_copy.py` (`_quoted_strings` `:108-111`; one test).

**Interfaces:**
- Consumes: Task 6's sentences, types, tables and case file; `AFFAIRS_TEXT_LIMITS`, `AFFAIRS_CELL_LABELS`; `isBlankPetitionRow`.
- Produces (Tasks 8, 9):
  - `export const PROPERTY_AFFAIRS_KEYS: readonly (keyof PropertyAffairs)[]` (`PropertyAffairsAnswers.KEYS` in order, 37) and `export const PROPERTY_LIST_CELLS: Record<PropertyList, readonly string[]>`;
  - module-private `OTHER_OF_LINE = { 20: AFFAIRS_DETAIL_L20_OTHER }`, `LAST_4_OF_LINE = { 20: AFFAIRS_DETAIL_L20_LAST_4 }`;
  - module-private, written here, not imported: a "given" test of its own, `!blank(row[cell])` (step 10's `given` is typed on `AffairsList` and holds line 2's state rule, PF-2, which part 2 never applies, FR-STATE), and `tooLongDetails(answers: PropertyAffairs)`, its own loop over lines 13–28's Yes lines and counted rows (G16 (a)) with step 10's per-cell test (a labelled cell, a string, `Array.from(value).length` over `AFFAIRS_TEXT_LIMITS[key]`) and line 20's Other words trimmed and only beside a ticked Other (Ruling 4gii-9). Step 10's `tooLongDetails` stays as it is (Task 6 froze it); `propertyGapCases.json`, run on both sides, pins the copy to the server;
  - `export function isEinShaped(value: unknown): boolean`, `/^[0-9]{2}-?[0-9]{7}$/`;
  - `export function propertyGate(answers: PropertyAffairs): string | null`: the first unanswered line's gate, never a detail or too-long sentence (FR-PICK-CAP, B47);
  - `export function openPropertyGaps(answers: PropertyAffairs): string[]`: gates, details, then too-long sentences by length alone, in the server's order and words; never `_EIN_SAME` (G14); line 20's Other words trimmed;
  - in `types/api.ts`: `export interface PropertyAffairs { l13_answer?: AffairsYesNo | null; l13_rows?: AffairsRow[] | null; … l27_answer?: AffairsYesNo | null; l27_sole_proprietor?: 'yes' | null; l27_llc?: 'yes' | null; l27_partner?: 'yes' | null; l27_officer?: 'yes' | null; l27_owner?: 'yes' | null; l27_rows?: AffairsRow[] | null; l28_answer?: AffairsYesNo | null; l28_rows?: AffairsRow[] | null }` (37 keys); `export type PropertyAffairsRead = PropertyAffairs & { answered_on?: string | null }`; `IntakeSession.property_affairs?: PropertyAffairsRead`, with a doc comment as `financial_affairs?` has.

- [ ] **Step 1: Write the failing tests.** `propertyGaps.test.ts`: `describe("the browser's gaps are the server's")` (each case: `openPropertyGaps(case.answers)` equals `case.gaps.map((g) => g.message)` and `propertyGate` the first gate or null); "names only gates, never a too-long sentence (FR-PICK-CAP)"; "checks an EIN's shape as the server does" (true for "12-3456789", "123456789"; false for "12-345678", "ab123456789", "123-45-6789", "12 3456789", "١٢-٣٤٥٦٧٨٩"); "lets Continue through once every line is answered, whatever a Yes leaves open"; "names each row's legend by its list's noun": for n = 13 … 28, `copy[\`AFFAIRS_L${n}_ROW\`].toLowerCase()` contains `AFFAIRS_ROW_NOUNS[\`l${n}_rows\`]`. `test_affairs_frontend_copy.py`: `_quoted_strings` matches `rf"^(?:export )?const {name} = (.*?);$"` (R2-1); `test_the_part_2_keys_and_cells_are_the_browsers`: `PROPERTY_AFFAIRS_KEYS` equals `list(PropertyAffairsAnswers.KEYS)` and `PROPERTY_LIST_CELLS` equals `LIST_CELLS`, list by list.
- [ ] **Step 2: Run them red.** vitest: the module isn't found. `pt.sh apps/intake/tests/test_affairs_frontend_copy.py --ds=config.settings.test -q`: the new test fails on the missing file. Nothing else.
- [ ] **Step 3: Implement**; the `_quoted_strings` change rides with the exports (an exported `DATE_CELLS` fails the old pattern).
- [ ] **Step 4: Run them green**, plus `fe.sh npx vitest run --maxWorkers=2 src/components/wizard/steps/affairs src/components/wizard/steps/__tests__/LastFewYears1Step.test.tsx`, `tsc`, `eslint` and prettier.
- [ ] **Step 5: Commit.** `/opt/local/bin/git add frontend/src/components/wizard/steps/affairs/propertyGaps.ts frontend/src/components/wizard/steps/affairs/__tests__/propertyGaps.test.ts frontend/src/components/wizard/steps/affairs/affairsGaps.ts frontend/src/components/wizard/steps/affairs/index.ts frontend/src/types/api.ts backend/apps/intake/tests/test_affairs_frontend_copy.py`; `/opt/local/bin/git commit -m "Copy step 11's gaps into the browser"`.
- [ ] **Step 6: Gate.** `zsh $J/gate_task.sh <full sha> 4gii-t4b`.

---

### Task 8: The step, its body, Review's date helper and the pending card (ii.5)

Four commits: the shared helpers, the body and the case file tying the body to the printed form, with no UI; step 11 as a controlled component (not yet in the wizard); `laterIsoDate` for Review; Form 107's pending card at step 10.

Rulings carried: R-19, R-22, R-23, R-28 with G16 (a), R-32, R-33, R-37, R-41–R-44, R2-9, R2-23, R2-26, G3, G4, G5, G9; T5-OTHER, T5-NAMES, K17, T5-EMPTY-LIST, T5-VISIT-TEST, FR-PICK-RELOAD, PF-1; Rulings 4gii-7, 4gii-8, 4gii-12.

**Files** (at af42acb; re-verify after the rebase):
- Commit 1: create `frontend/src/components/wizard/steps/affairs/stepHelpers.ts`, `steps/affairs/propertyBody.ts`, `steps/affairs/propertyBodyCase.json`, `steps/affairs/__tests__/propertyBody.test.ts`; modify `LastFewYears1Step.tsx` (imports; `LIMITS` from `capsOf`), `affairs/AffairsRows.tsx` (the `list` prop of its three components, `:89`, `:165`, `:222`, typed `Form107List`; the ceilings comment `:25-27` names both records; new rows keep `lastKey`, `:33`), `affairs/index.ts`, `backend/apps/forms/tests/test_form_107_prints.py` (one test).
- Commit 2: create `frontend/src/components/wizard/steps/LastFewYears2Step.tsx`, `steps/__tests__/LastFewYears2Step.test.tsx`.
- Commit 3: `steps/ReviewStep.tsx`, `steps/__tests__/ReviewStep.test.tsx`. Commit 4: `frontend/src/pages/FormDashboard.tsx` (`answerPathOf`, `:465-472`), `pages/__tests__/FormDashboard.test.tsx`.
- Frozen: `CreditorPick.tsx`, `IncomeGrid.tsx`, `LineSixQuestion.tsx`, `YearPrompt.tsx`, `AffairsDefinitions.tsx`; the rest of `LastFewYears1Step.tsx`.

**Interfaces:**
- Consumes: Task 1's words; Task 6's types and sentences; Task 7's names; `YesNoThenDetails`, `AffairsRows`, `HiddenLine`, `PublicRecordNotice`, `divisionOf`, `PartyAddressFields`, `isBlankPetitionRow`, the `petition/masks.ts` masks (`einNumber`, ZIP, MM/DD/YYYY, last 4); the reused `AFFAIRS_COUNT_BACK`, `AFFAIRS_FORM_SAYS`.
- Produces (Task 9):
  - `export function LastFewYears2Step(props: { answers: PropertyAffairs; onAnswersChange: (next: PropertyAffairs) => void; county: string | null; soleProprietor: string | null; onValidationChange: (ok: boolean) => void }): JSX.Element`. The wizard passes `county` and `petitionAnswers.sole_proprietor_answer ?? null` (R1-35). It holds no browser-only state beyond each row's `_key` and a hidden block's Show for the visit (R-37), and calls `onValidationChange(true)` on mount (the gate is the wizard's).
  - `export function propertyBody(answers: PropertyAffairs): { property_affairs: Record<string, unknown> }`: every key of `PROPERTY_AFFAIRS_KEYS` as held or null; each list without its all-blank rows (judged without `_` keys), a list with none left as null; never `answered_on`; rows keep `_key` (the wizard strips it, PF-1); built the same from loaded and edited data.
  - `stepHelpers.ts`: `yesNoOf(value: unknown): AffairsYesNo | null`, `hiddenRowsSentence(count: number): string`, `legendOf(block: string): string`, `capsOf(list: Form107List): Record<string, number>`.
  - `export function laterIsoDate(a: string | null, b: string | null): string | null` in `ReviewStep.tsx` beside `dateInWords` (`:136`): compares ISO parts, never through `new Date` (R-30).
  - `answerPathOf('form_107') === '/intake?step=last_few_years_1'` (R-33).
- What the step shows is D§6.1, each string Task 1's or reused: `AFFAIRS2_TITLE` as an `<h2>` (K17), `AFFAIRS2_INTRO`, `AFFAIRS2_SHEET_INFO`; Parts 5–11; one `YesNoThenDetails` a line with its question, OC's Yes caption and, on lines 17, 18 and 20, its `_INCLUDE`; rows as `<fieldset>`s `aria-labelledby` the question, legend `AFFAIRS_L<n>_ROW`, Add and Remove `_ADD`/`_REMOVE`, boxes labelled by OC §1.4's heads, up to 100 rows, addresses through `PartyAddressFields`, dates and last 4 masked, the EIN through `einNumber`. Line 27 in the form's order: the five checkboxes (legend `FORM_107_LINE_27`), the No/Yes radios, then rows; the boxes show while unanswered or Yes and sit behind `HIDDEN_ANSWERS` under No, Delete nulling all five (R-19); `fill(AFFAIRS2_L27_SOLE, { step })` shows only while `soleProprietor === 'yes'`. Rows kept under a No sit behind `hiddenRowsSentence`, Show and Delete named by the line's legend, no `REQUIRED_MARK` (T5-NAMES), Show fixing the block for the visit (4d-R15). Open details in a `role="status"` region after the Parts. Control names (D§6.2; E2E depends on them): `l<n>_answer`; `<list>_<i>_<cell>`; `l27_sole_proprietor` … `l27_owner`; `l20_rows_<i>_checking` …; `l21_rows_<i>_still_have`, `l22_rows_<i>_still_have` (`no`, `yes`); `l26_rows_<i>_status` (`pending`, `on_appeal`, `concluded`).

- [ ] **Step 0: Check for drift.** Re-grep this task's cites by symbol (`yesNoOf`, `hiddenRowsSentence`, `legendOf` and `LIMITS` in `LastFewYears1Step.tsx`; the three `list` props and `lastKey` in `AffairsRows.tsx`; `dateInWords`; `answerPathOf`). Otherwise stop.
- [ ] **Step 1 (commit 1): Write the failing tests.** `propertyBody.test.ts`: "a visit sends what the load would"; "an all-blank row stays out and a list with none left goes as null"; "the five connection boxes go as held or null"; "a Delete's nulls go"; "answered_on never goes"; "makes the body propertyBodyCase.json holds" (deep-equal `case.body`, R2-9).

  `test_form_107_prints.py::test_what_step_11_sends_prints_on_form_107` (`@pytest.mark.slow`): PATCH `case.body` through the API client: 200 (the server drops each `_key`); in the form part each line's first slot holds the body's row as it prints (dates MM/DD/YYYY, amounts to the cent, line 20's Checking and Other boxes with its words, line 27's sole proprietor box in its state); no sheet part (R2-9).

  `propertyBodyCase.json` is `{"answers": …, "body": …}`: every line 13–28 Yes with one row (Tasks 3–5's `L<n>_ROW` values with `_key`s), line 20's row with `checking` and `other` "yes" and `other_text` "Demo trust account", `l27_sole_proprietor` "yes", plus one all-blank row on line 13; `body` written out literally.
- [ ] **Step 2: Run them red.** vitest on `propertyBody.test.ts`: the module isn't found. `pt.sh apps/forms/tests/test_form_107_prints.py -k step_11_sends --ds=config.settings.test -q`: `FileNotFoundError` on the case file. Nothing else.
- [ ] **Step 3: Implement** `stepHelpers.ts` (step 10's three helpers moved, never forked, Ruling 4gii-8, plus `capsOf`), `LastFewYears1Step.tsx`'s imports and `LIMITS` from `capsOf`, `AffairsRows.tsx`'s prop type and comment, `propertyBody.ts`, the case file and `index.ts` (`propertyBody`). No UI. Step 10's own tests, unedited, guard the move.
- [ ] **Step 4: Run them green**, plus `fe.sh npx vitest run --maxWorkers=2 src/components/wizard/steps/__tests__/LastFewYears1Step.test.tsx src/components/wizard/steps/affairs`, `tsc`, `eslint` and prettier.
- [ ] **Step 5: Commit 1.** `/opt/local/bin/git add frontend/src/components/wizard/steps/affairs/stepHelpers.ts frontend/src/components/wizard/steps/affairs/propertyBody.ts frontend/src/components/wizard/steps/affairs/propertyBodyCase.json frontend/src/components/wizard/steps/affairs/__tests__/propertyBody.test.ts frontend/src/components/wizard/steps/LastFewYears1Step.tsx frontend/src/components/wizard/steps/affairs/AffairsRows.tsx frontend/src/components/wizard/steps/affairs/index.ts backend/apps/forms/tests/test_form_107_prints.py`; `/opt/local/bin/git commit -m "Share step 10's helpers and build step 11's body from one case file"`.
- [ ] **Step 6 (commit 2): Write the failing tests.** `LastFewYears2Step.test.tsx` (`vi.fn()` handlers, `userEvent`):
  - "asks the sixteen questions in the form's order with nothing chosen" (No before Yes; `getByText(FORM_107_LINE_19)` finds line 19's question whole, its asset-protection parenthetical included, G3);
  - "shows no DigniFi sentence but the approved ones" (G3, G4, G11): with every line No, `county: 'Cook'` and `soleProprietor: 'yes'`, every `copy` export that is a string of five words or more with no `{` (plus `AFFAIRS2_L27_SOLE` filled with `debtor_info`'s label) and is found in the step's text is one of `AFFAIRS2_TITLE`, `AFFAIRS2_INTRO`, `AFFAIRS2_SHEET_INFO`, `AFFAIRS2_L27_SOLE`, `AFFAIRS2_L15_FRAMING`, `AFFAIRS_COUNT_BACK` and the public-record notice's constants;
  - "shows the public-record notice once, with the division's clerk number for a county and the plain notice without one" (`'Cook'`, `null`; R-44);
  - "opens a line's rows only under its Yes, and keeps rows under a No behind Show and Delete named by the line";
  - "Delete clears what sits behind a No, and the next body sends the nulls" (line 13's rows → `l13_rows: null`; line 27's ticks under No → five nulls; line 20's hidden Other words → `other_text` null; R1-8);
  - "Show keeps a hidden block mounted while its last box is cleared" (4d-R15);
  - "numbers a gap by counted rows and a legend by the rows on screen": `l13_rows` `[{_key: 'a', name: '  '}, {_key: 'b', name: <over l13_rows.name's cap>, …the required cells}]`: the second legend is `AFFAIRS_L13_ROW` with n = 2, the status region's sentence names gift 1 (G16 (a), R-28);
  - "never pre-ticks a line 27 box, and shows the sole proprietor note only under Form 101 line 12's Yes" (`'yes'`; not `'no'` or `null`);
  - "names each line 27 box by its own words" (`getByRole('checkbox', { name: FORM_107_L27_CONNECTIONS[i] })`);
  - "each line 27 box sets its own key": from empty answers, box i alone gives exactly one key, 0 → `l27_sole_proprietor`, 1 → `l27_llc`, 2 → `l27_partner`, 3 → `l27_officer`, 4 → `l27_owner`; `propertyBody` holds it "yes" and the other four null (R2-4);
  - "each line 26 status radio sets its own status": the radio named `FORM_107_L26_STATUSES[i]` sets row 0's `status` to `['pending', 'on_appeal', 'concluded'][i]`;
  - "shows line 20's Other box only while Other is ticked, and keeps hidden words behind one line"; "asks lines 21 and 22's still-have question with nothing chosen"; "describes the EIN box with the form's warning";
  - "shows the count-back note under Parts 5, 7, 8 and 11 only": `AFFAIRS_COUNT_BACK` four times, once in each, none in Part 6;
  - "shows Part 10's words once above line 24, and no panel anywhere": `AFFAIRS_FORM_SAYS`, `FORM_107_PART_10_LEAD`, `FORM_107_DEF_ENVIRONMENTAL_LAW`, `FORM_107_DEF_SITE`, `FORM_107_DEF_HAZARDOUS`, `FORM_107_PART_10_REPORT` each once, before line 24's question; no "What does this mean?" (G3);
  - "shows one framing line, under line 15": `AFFAIRS2_L15_FRAMING` once, between line 15's and line 16's questions (G11);
  - "shows line 16's form sentence and no sentence of DigniFi's beside it": `AFFAIRS_FORM_SAYS` then `FORM_107_LINE_16_INCLUDE`, no other `copy` sentence in line 16's block (G4);
  - "labels each paired box by the form's head and its number" ("Dates you gave the gifts 1", "… 2");
  - "renders and sends the same after a reload, for every list" (R-37, R2-23), over the 16 lists: one ordinary row each, a tick-only line 20 row, `still_have` rows on 21 and 22, a status row on 26, hidden Other words, one line No with rows kept, and values the form can't print (date "13/40/2026" on 13, amount "12.345" on 14, last 4 "12a4" on 20, EIN "ab123456789" on 27); mount, unmount, remount from the same read: the DOM, Show and Delete and `propertyBody` match, each box shows its stored text, the status region names `AFFAIRS_DETAIL_DATE` and `AFFAIRS_DETAIL_AMOUNT` filled with their lines, `AFFAIRS_DETAIL_L20_LAST_4` and `AFFAIRS_DETAIL_L27_EIN`, and `propertyGate` is null;
  - "has no detectable accessibility violations" (vitest-axe).
- [ ] **Step 7: Run them red.** vitest on `LastFewYears2Step.test.tsx`: the module isn't found. Nothing else.
- [ ] **Step 8: Implement** `LastFewYears2Step.tsx` as Interfaces says (it may build lines 13–19 first and lines 20–28 second, inside this commit). Run green, plus `fe.sh npx vitest run --maxWorkers=2 src/components/wizard/steps/__tests__/LastFewYears1Step.test.tsx src/components/wizard/steps/affairs`, `tsc`, `eslint` and prettier.
- [ ] **Step 9: Commit 2.** `/opt/local/bin/git add frontend/src/components/wizard/steps/LastFewYears2Step.tsx frontend/src/components/wizard/steps/__tests__/LastFewYears2Step.test.tsx`; `/opt/local/bin/git commit -m "Ask Form 107 lines 13-28 on step 11 (not yet in the wizard)"`.
- [ ] **Step 10 (commit 3): `laterIsoDate`.** `ReviewStep.test.tsx` "laterIsoDate takes the later date or either one alone": ("2026-10-02", "2026-10-15"), its reverse and equal give "2026-10-15"; one null gives the other; two nulls give null; and, under `process.env.TZ = 'America/Chicago'` restored in a `finally` (`FormDashboard.test.tsx`'s pattern for a filer west of UTC), ("2026-10-01", "2026-09-30") gives "2026-10-01", which a date rebuilt from `new Date`'s local parts would turn to September 30 (R-30). Red (no export), implement, green with the file. `/opt/local/bin/git add frontend/src/components/wizard/steps/ReviewStep.tsx frontend/src/components/wizard/steps/__tests__/ReviewStep.test.tsx`; `/opt/local/bin/git commit -m "Take the later of two answered dates for Review"`.
- [ ] **Step 11 (commit 4): the pending card.** `FormDashboard.test.tsx` "Form 107's pending card answers at step 10" (`/intake?step=last_few_years_1`). Red, then the branch with the comment "Form 107's questions are on steps 10 and 11: `/ask/form_107` serves none since 4g-ii (R-33)", green. `/opt/local/bin/git add frontend/src/pages/FormDashboard.tsx frontend/src/pages/__tests__/FormDashboard.test.tsx`; `/opt/local/bin/git commit -m "Send Form 107's pending card to step 10"`.
- [ ] **Step 12: Gate.** `zsh $J/gate_task.sh <commit 4's full sha> 4gii-t5`.

---

### Task 9: Step 11 in the wizard; Review moves to step 12 (ii.6a)

The backend's step count and the browser's steps change together (`test_wizard_step_count_is_the_browsers`), so the shift, the wiring and the renumbered tests are one commit. Until Task 11 every journey stalls at step 11, so no E2E runs (H7, H8).

Rulings carried: R-4, R-32, R-38, R-40, R-50, R1-25, R1-28, R1-35, G6, G7; PF-1.

**Files** (at af42acb; re-verify after the rebase):
- Create: `backend/apps/intake/migrations/0053_shift_current_step_for_last_few_years_2.py`.
- Modify: `frontend/src/constants/wizardSteps.ts`; `backend/apps/intake/completion.py` (`WIZARD_STEP_COUNT`, `:15-17`); `frontend/src/pages/IntakeWizard.tsx` (`hydrateAffairs` `:229`, `listSavesRef` `:400`, the state beside `affairsAnsweredOn` `:471`, the session-read hydrate `setFinancialAffairs(hydrateAffairs(fresh.financial_affairs))` `:623`, `currentStepBody` `:836`, the gate chain `:903`, the save `:1105-1156`, the render switch `:1457`, `<ReviewStep>` `:1500`); `backend/apps/forms/services/answer_records.py` (delete `NEW_STEP_KEYS` `:26` and "or one of NEW_STEP_KEYS" in `record_step`'s docstring `:552`; its body never reads the tuple); its two test readers, `test_rule_fixes.py` (`:19`, `:125`) and `test_answer_records.py` (`:20`, `:217-218`) (R-38); `frontend/src/test/mocks/handlers.ts` (`answeredProperty`); the checklist below; new tests.
- Frozen: `0051_shift_current_step_for_last_few_years.py`; `ALWAYS_AUTOSAVE_STEPS` (it already lists `last_few_years_2`).

**Interfaces:**
- Consumes: Task 7's `propertyGate`, types; Task 8's `LastFewYears2Step`, `propertyBody`, `laterIsoDate`; `withoutKey`.
- Produces:
  - **`0053`**, depending on `0052_property_affairs_answers` (or the newest): forward `IntakeSession.objects.filter(current_step=11).update(current_step=12)`, reverse 12 → 11; docstrings as `0051`'s, adding that reversing `0053` then `0051` lands a Review session on 10 (R-40).
  - **`WIZARD_STEPS`**: `{ number: 11, key: 'last_few_years_2', label: 'The last few years, part 2' }`, Review `number: 12`. **`WIZARD_STEP_COUNT = 12`** ("Review, step 12").
  - **The wizard** (D§6.4): `useState<PropertyAffairs>({})` for `propertyAffairs` and `useState<string | null>(null)` for `propertyAnsweredOn`; `hydrateAffairs` takes either read type and keys rows `loaded-<i>`; the session read sets both from `fresh.property_affairs`; `currentStepBody`'s `case 'last_few_years_2': return propertyBody(propertyAffairs)` (in the memo's dependencies); the gate chain gains `currentStepKey === 'last_few_years_2' ? propertyGate(propertyAffairs) : …`, so Continue holds on an unanswered line 13–28 and nothing else (G7); the save sends `request.property_affairs` with every list through `withoutKey` (PF-1), bumps a new `listSavesRef.current.propertyAffairs` counter, and takes the reply's `answered_on` only while the counter is unchanged, never the answers; the render case passes `answers`, `onAnswersChange={setPropertyAffairs}`, `county`, `soleProprietor={petitionAnswers.sole_proprietor_answer ?? null}`, `onValidationChange`; `<ReviewStep affairsAnsweredOn={laterIsoDate(affairsAnsweredOn, propertyAnsweredOn)} />` (G6, R-32).
  - **`handlers.ts`**: `answeredProperty`, lines 13–28 `"no"`, on the mock session's `property_affairs`.

- [ ] **Step 0: List the step-shift sites by grep** (re-verify after the rebase). Over the five files `backend/apps/intake/tests/test_completion.py`, `backend/apps/intake/tests/test_completion_gaps.py`, `frontend/src/pages/__tests__/IntakeWizard.test.tsx`, `frontend/src/pages/__tests__/FormDashboard.test.tsx` and `frontend/src/components/wizard/steps/__tests__/ReviewStep.test.tsx`, run `/usr/bin/grep -nE "current_step.{0,4}1[123]\b|serveFiler\(1[12]|\[5, 1[12]\]|WIZARD_STEP_COUNT\", 1[23]|\"1[23]\"|'The last few years, part 1'|last_few_years_2|1_to_11|refuses_12|eleven"` and record the hits. Then `/usr/bin/grep -rlE "current_step.{0,4}1[12]\b|serveFiler\(1[12]|WIZARD_STEP_COUNT\", 1[23]" backend/apps frontend/src frontend/e2e`: any file but those five and the frozen `0051` stops the task with its hit, so Step 5 stages exactly the paths it lists. Each hit is renumbered by what it means (the rule): a number naming Review (11) becomes 12; the first number past Review (12) becomes 13; a walk from step 10 to Review gains `'The last few years, part 2'` before `'Review & Results'` and its `current_step` list gains 12; "eleven" in a comment becomes "twelve"; any other number, step 10's included, stays. A hit the rule doesn't decide stops the task. The sites at af42acb read today's values (Review 11) and take: `test_completion.py` `test_update_step_accepts_1_to_11_and_refuses_12` → `…_1_to_12_and_refuses_13`; `test_completion_gaps.py:517-532`'s patched bound 12 → 13, its values 13 and 14 and "1 to 13" (a patch equal to the real count proves nothing); `IntakeWizard.test.tsx:617`, `:676`, `:625`'s walks as the rule says; `ReviewStep.test.tsx:308`'s `step: 'last_few_years_2'`, an unknown step today, → `'not_a_step'`.
- [ ] **Step 1: Write the failing tests.** `test_data_migrations.py::test_a_session_on_review_moves_to_the_new_review_step` (11 → 12; 10 and 3 untouched; reverse 12 → 11; reversing `0053` then `0051` lands 10, with the file's migrator fixtures). In `test_completion.py`, the renamed `test_update_step_accepts_1_to_12_and_refuses_13` is Review's test. `IntakeWizard.test.tsx`: "step 11 saves only its own record" (step 11's PATCH carries `property_affairs` and no `financial_affairs`, step 10's the reverse); "every part 2 list reaches the server without _key" (a row of each of 16 lists; no `_` key in the request, PF-1); "Continue waits for line 13's answer on step 11"; "Continue waits for line 28 when lines 13-27 are answered" (R1-9); "details never hold Continue on step 11" (every line answered, line 13 Yes with no row, line 27 Yes with no box: Continue moves to Review; G7, R-50); "shows the sole proprietor note when Form 101 line 12 says Yes" (R1-35); "an overtaken step 11 reply never moves Review's date"; "Review shows the later of the two answered dates" (either later, only `financial_affairs` dated, and an overtaken step 10 reply, R1-28). Renumber Step 0's hits by its rule.
- [ ] **Step 2: Run them red.** `pt.sh apps/intake/tests/test_data_migrations.py apps/intake/tests/test_completion.py apps/intake/tests/test_completion_gaps.py --ds=config.settings.test -q`: the migrator names the missing `0053_shift_current_step_for_last_few_years_2`; `test_update_step_accepts_1_to_12_and_refuses_13` and the `[5, 12]` case each meet a 400 for step 12. `fe.sh npx vitest run --maxWorkers=2 src/pages/__tests__/IntakeWizard.test.tsx src/pages/__tests__/FormDashboard.test.tsx src/components/wizard/steps/__tests__/ReviewStep.test.tsx`: each new test, each walk through step 11 and each test opening Review at 12 fails to find its step. A renumbered site that doesn't read the count (the refused 13, the patched bound, `FormDashboard.test.tsx`'s mock session, `ReviewStep.test.tsx`'s unknown key) passes before and after: recorded, not a stop. Nothing else.
- [ ] **Step 3: Implement** the migration, steps, count, wizard, handlers and `NEW_STEP_KEYS`' removal.
- [ ] **Step 4: Run them green**, plus `pt.sh apps/forms/tests/test_rule_fixes.py apps/forms/tests/test_answer_records.py --ds=config.settings.test -q`, `makemigrations --check`, `check`, the full vitest run (`--maxWorkers=2`), `tsc`, `eslint` and prettier.
- [ ] **Step 5: Commit.** `/opt/local/bin/git add backend/apps/intake/migrations/0053_shift_current_step_for_last_few_years_2.py frontend/src/constants/wizardSteps.ts backend/apps/intake/completion.py frontend/src/pages/IntakeWizard.tsx backend/apps/forms/services/answer_records.py backend/apps/forms/tests/test_rule_fixes.py backend/apps/forms/tests/test_answer_records.py frontend/src/test/mocks/handlers.ts backend/apps/intake/tests/test_data_migrations.py backend/apps/intake/tests/test_completion.py backend/apps/intake/tests/test_completion_gaps.py frontend/src/pages/__tests__/IntakeWizard.test.tsx frontend/src/pages/__tests__/FormDashboard.test.tsx frontend/src/components/wizard/steps/__tests__/ReviewStep.test.tsx` (Step 0 stops on a step-number site in any other file, so this list is whole); `/opt/local/bin/git commit -m "Add step 11, The last few years, part 2, and move Review to step 12"`.
- [ ] **Step 6: Gate.** `zsh $J/gate_task.sh <full sha> 4gii-t6a`. No E2E.

---

### Task 10: The progress row takes twelve columns (ii.6c)

After Task 9, before Task 11 (R2-25). Twelve columns at 1100px would be about 89px, under T6-LAYOUT's 95.5px, so the row widens and the summary takes over sooner (G2).

Rulings carried: R-31 with G2, R1-29; T6-LAYOUT.

**Files** (at af42acb; re-verify after the rebase): create `frontend/src/test/progress-row.test.ts`; modify `frontend/src/styles/global.css` (the comment `:173-174`, `.wizard-progress`' `max-width` `:179-183`, the breakpoint and its comment `:385-400`), and the "eleven" comments in `frontend/src/components/common/ProgressIndicator.tsx:71`, `frontend/src/components/wizard/WizardLayout.tsx:125` and `ProgressIndicator.test.tsx`. Frozen: `DESIGN.md` (DIG-565).

**Interfaces:** Consumes Task 9's twelve `WIZARD_STEPS`. Produces `.wizard-progress { max-width: <M>px }` and `@media (max-width: <B>px)`, measured (D expects about 1180 and 1244), every column ≥ 95.5px (92.52px "Complete" + 3px) wherever the row shows.

- [ ] **Step 1: Measure on a replica, before editing.** In `/Users/controlroom/.claude/jobs/bb720722/tmp/4gii-progress/`, a static page loads the real `global.css` and renders twelve steps as `ProgressIndicator` does, labelled as `WIZARD_STEPS`, all "Complete". In Playwright (the frontend's `npx playwright`), at candidate B, B + 1 and 1280px with candidate M in a `<style>` override, record each column's width through `printf`. Pick the smallest M and B giving every column ≥ 95.5px at B + 1 and 1280px, the 17px scrollbar included (as 4f-ii found 1152px). Nothing enters the repo.
- [ ] **Step 2: Write the failing test.** `progress-row.test.ts` imports `global.css?raw` and `WIZARD_STEPS`, reads `.wizard-progress`' `max-width` and the breakpoint of the `@media (max-width: …px)` that hides `.progress-steps`: "twelve steps fit the numbered row with room to spare" (`(maxWidth − 32) / WIZARD_STEPS.length >= 95.52`); "the summary takes over before the row gets too narrow" (`breakpoint + 1 >= WIZARD_STEPS.length * 95.5 + 96`).
- [ ] **Step 3: Run it red**: both fail at 1100 and 1151.
- [ ] **Step 4: Implement** M and B, both comments rewritten with the measured numbers; then the other comments.
- [ ] **Step 5: Run it green** with `ProgressIndicator.test.tsx` and `WizardLayout`'s tests, prettier on the CSS; re-run the replica at the final values and record them.
- [ ] **Step 6: Commit.** `/opt/local/bin/git add frontend/src/test/progress-row.test.ts frontend/src/styles/global.css frontend/src/components/common/ProgressIndicator.tsx frontend/src/components/wizard/WizardLayout.tsx frontend/src/components/common/__tests__/ProgressIndicator.test.tsx`; `/opt/local/bin/git commit -m "Widen the progress row for twelve steps"`.
- [ ] **Step 7: Gate.** `zsh $J/gate_task.sh <full sha> 4gii-t6c`. No E2E (Task 11's run drives the row at 1280px).

---

### Task 11: The personas walk step 11; their briefs (ii.6b)

Two commits, the journeys then the briefs, then the wizard tasks' one E2E run.

Rulings carried: R-34 with G1, R2-18, R2-19; Ruling 4gii-14.

**Files** (at af42acb; re-verify after the rebase): modify `frontend/e2e/fixtures/personas.ts` (an interface beside `PersonaLastFewYears1`, `:229`; each persona's `lastFewYears2`); `frontend/e2e/pages/wizard.page.ts` (`walkLastFewYears2` after `walkLastFewYears1`, `:797`; "Step 11: Review" `:831` becomes "Step 12: Review"); the seven journeys, each calling `await wizard.walkLastFewYears2(persona)` right after `walkLastFewYears1` (andres-gig-driver `:77`, deshawn-assets `:76`, eviction-statement-journey `:93`, james-borderline `:73`, maria-happy-path `:79`, priya-ineligible `:86`, sarah-simplest `:75`) with their Review comments; commit 2, `docs/testing/persona-briefs/` `andres-kettleby.md`, `deshawn-mitchell.md`, `james-washington.md`, `maria-torres.md`, `priya-sharma.md`, `sarah-chen.md`.

**Interfaces:**
- Consumes: Task 8's control names; `daysBefore`, `chicagoToday` (`e2e/fixtures/fillDate.ts`).
- Produces (Task 12 reads both):
  - `export interface PersonaLastFewYears2 { counselingFeePaid: boolean; business: { name: string; street: string; city: string; state: string; zip: string; nature: string } | null }`;
  - `lastFewYears2` (G1): Maria and Sarah `{ counselingFeePaid: false, business: null }`; James, Priya and DeShawn `{ counselingFeePaid: true, business: null }`; Andrés `{ counselingFeePaid: true, business: { name: 'Rideshare and delivery driving', street: '1418 Marquette Ave Apt 2', city: 'Aurora', state: 'IL', zip: '60505', nature: 'Rideshare and delivery driving' } }` (one street string, as `personas.ts` holds it, R2-18);
  - `walkLastFewYears2(persona: Pick<PersonaData, 'lastFewYears2'>): Promise<void>`: every line No but the persona's Yes lines. Under `counselingFeePaid`, line 16 Yes with one row: name "Demo Credit Counseling", street "900 Demo Blvd", city "Chicago", state "IL", ZIP "60601", email "www.democreditcounseling.example", description "Credit counseling course fee", `date_1` `daysBefore(21)` (formatted as `walkLastFewYears1` formats dates), `amount_1` "25". Under `business`, it ticks the box named `FORM_107_L27_CONNECTIONS[0]`, answers line 27 Yes and fills one row (name, street, city, state, ZIP, nature, `from` `daysBefore(1095)`). Boxes by control name; then Continue. No date is stored in the fixture (CODE-11).
- The briefs (D§11.2, word for word). A bullet at the end of "## Who You Are": Maria and Sarah "- About three weeks ago you took the credit counseling course online from Demo Credit Counseling, which waived its fee, so you paid nothing."; James, Priya, DeShawn and Andrés "- About three weeks ago you took the credit counseling course online from Demo Credit Counseling and paid its $25 fee." And a one-line paragraph right after the step 10 paragraph, in its style:
  - Maria (Sarah's the same, with "Sarah's"): "**The last few years, part 2 (step 11, Form 107):** Every line (13 to 28): No. Demo Credit Counseling waived its fee, so nothing was paid for line 16. These are Maria's own answers for the demo."
  - James (Priya's and DeShawn's the same, with their names): "**The last few years, part 2 (step 11, Form 107):** Line 16: Yes. Demo Credit Counseling, 900 Demo Blvd, Chicago, IL 60601, www.democreditcounseling.example; Credit counseling course fee; paid three weeks before the day you fill in the forms; $25; Person Who Made the Payment left blank. Every other line (13 to 15 and 17 to 28): No. These are James's own answers for the demo."
  - Andrés: "**The last few years, part 2 (step 11, Form 107):** Line 16: Yes, as below. Demo Credit Counseling, 900 Demo Blvd, Chicago, IL 60601, www.democreditcounseling.example; Credit counseling course fee; paid three weeks before the day you fill in the forms; $25; Person Who Made the Payment left blank. Line 27: Yes. Check the first box (a sole proprietor or self-employed). Business Name: Rideshare and delivery driving, 1418 Marquette Ave Apt 2, Aurora, IL 60505; nature: Rideshare and delivery driving; From: three years before the day you fill in the forms; To, EIN and accountant left blank. Every other line (13 to 15, 17 to 26 and 28): No. These are Andrés's own answers for the demo."

  Andrés's paragraph says nothing about the Honda Fit (R2-19; G1 answers line 23 No).

- [ ] **Step 1: Implement** the interface, the six blocks, `walkLastFewYears2`, the seven calls, the comments. With no typecheck config for `e2e/`, run `fe.sh npx playwright test --config e2e/playwright.config.ts --list` (eight specs, no error), then `eslint` and prettier.
- [ ] **Step 2: Commit 1.** `/opt/local/bin/git add frontend/e2e/fixtures/personas.ts frontend/e2e/pages/wizard.page.ts frontend/e2e/journeys/andres-gig-driver.spec.ts frontend/e2e/journeys/deshawn-assets.spec.ts frontend/e2e/journeys/eviction-statement-journey.spec.ts frontend/e2e/journeys/james-borderline.spec.ts frontend/e2e/journeys/maria-happy-path.spec.ts frontend/e2e/journeys/priya-ineligible.spec.ts frontend/e2e/journeys/sarah-simplest.spec.ts`; `/opt/local/bin/git commit -m "Walk step 11 in every persona journey"`.
- [ ] **Step 3: Write the briefs** word for word; the controller checks Andrés's says nothing about the Honda Fit.
- [ ] **Step 4: Commit 2.** `/opt/local/bin/git add docs/testing/persona-briefs/andres-kettleby.md docs/testing/persona-briefs/deshawn-mitchell.md docs/testing/persona-briefs/james-washington.md docs/testing/persona-briefs/maria-torres.md docs/testing/persona-briefs/priya-sharma.md docs/testing/persona-briefs/sarah-chen.md`; `/opt/local/bin/git commit -m "Give each persona brief its step 11 answers (G1)"`.
- [ ] **Step 5: Gate, then E2E.** `zsh $J/gate_task.sh <commit 2's full sha> 4gii-t6b`; then, no gate running, `zsh $J/e2e-one.sh all 4gii-t6b`: all eight pass (each journey registers a fresh account, so Task 12's seed doesn't touch them). Summary through `printf`.
- [ ] **Step 6: Only on a red spec.** Nothing is amended. The repair is a commit 3 that touches only the paths of commit 1 the failure names (a journey, `wizard.page.ts`, `personas.ts`), each staged by path (`/opt/local/bin/git commit -m "Fix the step 11 walk: <what>"`); then the gate on commit 3 (label `4gii-t6b-fix`) and, no gate running, `e2e-one.sh all 4gii-t6b-fix`. A failure outside those paths (the step, the wizard, the server) stops the task for the controller.

---

### Task 12: The default and the seed, then the splice (ii.7)

Two commits (H6, H7 as amended by R1-20): commit 1 answers step 11 wherever a test or the seed builds a finished session (nothing gates on it yet); commit 2 splices `property_affairs_step_gaps` into `completion_gaps`.

Rulings carried: R-34, R-36, R-50, R1-20, R1-32, R2-7, R2-24, R2-27, G1, G14; H7, fix-wave item 12; Rulings 4gii-3, 4gii-13, 4gii-15.

**Files** (at af42acb; re-verify after the rebase):
- Commit 1: `backend/apps/intake/tests/builders.py` (beside `FINANCIAL_AFFAIRS_DEFAULTS` `:69`; `answer_household` `:110`, its `financial_affairs` branch `:221-234`); `backend/apps/intake/management/commands/seed_demo_data.py` (`_property_affairs` and two constants beside `_affairs` `:242`; each persona dict gains `"property_affairs"` beside `"affairs"`, `:524`, `:680`, `:931`, `:1207`, `:1371`, `:1708`; the write after step 10's, `:1926-1935`); `backend/apps/intake/tests/test_seed_demo_data.py`; `backend/apps/forms/tests/test_oracle_tier3.py` (`_form_107` `:233`); `backend/apps/forms/tests/test_api_readback.py` (`FORM_107_ANSWERS` `:77`); `test_affairs_frontend_copy.py` and `test_affairs_part_2_gaps.py` (`property_affairs=None` in their builders); any re-answer site the trial splice names.
- Commit 2: `backend/apps/intake/completion.py` (the import beside `affairs_step_gaps` `:84`; the splice after step 10's `gaps.extend` `:168`, the claims tail kept last); `test_completion_gaps.py`, `test_completion.py`; `backend/apps/forms/tests/test_form_views.py`; `frontend/src/components/forms/__tests__/GapsNotice.test.tsx`, `FormCard.test.tsx`.

**Interfaces:**
- Consumes: `property_affairs_step_gaps` (Task 6); `answer_property_affairs`, `PropertyAffairsAnswers.merge` (4g-i); Task 11's blocks, walk and briefs.
- Produces: `PROPERTY_AFFAIRS_DEFAULTS = MappingProxyType({f"l{n}_answer": "no" for n in range(13, 29)})`; `answer_household(..., property_affairs: Mapping[str, Any] | None = PROPERTY_AFFAIRS_DEFAULTS)`, mirroring `financial_affairs`' branch (told by identity, the default fills only keys not stored; a mapping is applied whole through `answer_property_affairs`; `None` leaves the record alone); in the seed, `COUNSELING_DAYS_BEFORE = 21`, `BUSINESS_DAYS_BEFORE = 1095` and `_property_affairs(fill: date, *, counseling_fee_paid: bool, business: dict | None) -> dict`: every `l<n>_answer` "no"; under `counseling_fee_paid`, `l16_answer` "yes" and `l16_rows` one row of the line 16 values Step 1's tier 3 bullet lists (name, street, city, state, ZIP, email, description, `amount_1` "25"), `date_1` fill − 21 days as MM/DD/YYYY; under `business`, `l27_answer` "yes", `l27_sole_proprietor` "yes", `l27_rows` `[{**business, "from": <fill − 1095 days, MM/DD/YYYY>}]` (1095 days, so February 29 never makes a bad date). Persona data (G1): `counseling_fee_paid` False for Maria and Sarah, True for the other four; `business` None but Andrés's, his six line 27 values as Step 1's tier 3 bullet lists them. The write is `PropertyAffairsAnswers.objects.get_or_create(session=session)`, `record.merge(data["property_affairs"])`, `record.save()`, after step 10's; the dict calls `_property_affairs(fill_date(), …)` where it calls `_affairs(…)`. `completion_gaps` lists step 11's gaps after step 10's, before the claims tail.

- [ ] **Step 1 (commit 1): Write the failing tests.**
  - `test_seed_demo_data.py`: `test_no_seeded_persona_has_a_step_11_detail` (beside its step 10 twin at `:1117`, at af42acb); `test_the_counseling_payment_is_three_weeks_before_the_fill_date` (the four: `date_1` is fill − 21 days, `amount_1 == "25"`); `test_maria_and_sarah_paid_nothing_for_counseling` (`l16_answer == "no"`, no rows); `test_andres_has_owned_his_business_for_three_years` (`l27_sole_proprietor == "yes"`, `from` fill − 1095 days, no `to`, `ein` or `accountant`); `test_each_personas_step_11_agrees_with_its_journey_and_brief` (R-34, R2-24): each persona's own `lastFewYears2` block in `personas.ts` (sliced by regex from that persona's object) holds each stored field as `<field>: '<value>'` and `counselingFeePaid: true` or `false`; its brief holds line 16's name, street, city, ZIP, website and description, and Andrés's business values; Maria's and Sarah's briefs say the fee was waived and hold no "$25", the four hold "$25 fee"; and the `daysBefore(N)` arguments in `walkLastFewYears2`'s body (by regex) are exactly `{COUNSELING_DAYS_BEFORE, BUSINESS_DAYS_BEFORE}`.
  - `test_oracle_tier3.py`: `_form_107` gains each persona's step 11 values at 2026-10-16: line 16 for the four ("Demo Credit Counseling", "900 Demo Blvd", "Chicago", "IL", "60601", "www.democreditcounseling.example", "Credit counseling course fee", "09/25/2026", "25.00"); Andrés's line 27 ("Rideshare and delivery driving", "1418 Marquette Ave Apt 2" with the street 2 box blank, "Aurora", "IL", "60505", the nature, From "10/17/2023", the sole proprietor box ticked); every other line 13–28 gate No for all six (R1-32, R2-18).
  - `test_api_readback.py`: `FORM_107_ANSWERS` gains Maria's (all No) and Andrés's lines 13–28 boxes as tier 3's.
- [ ] **Step 2: Run them red.** `pt.sh apps/intake/tests/test_seed_demo_data.py apps/forms/tests/test_oracle_tier3.py apps/forms/tests/test_api_readback.py --ds=config.settings.test -q`: `PropertyAffairsAnswers.DoesNotExist` (or `AttributeError` on `session.property_affairs`), `ImportError` on the two constants, blank line 16 and 27 boxes. Nothing else.
- [ ] **Step 3: Implement** the default, the seed, and the two part 2 builders' `property_affairs=None`, uncommitted.
- [ ] **Step 4: Trial splice.** Add commit 2's two `completion.py` lines, uncommitted, and run the whole backend once: `zsh $J/pt.sh apps --ds=config.settings.test -q` (no E2E meanwhile). Sort each red test: **intentional** if it is one of Step 7's tests or a step 11 gap test in `test_affairs_part_2_gaps.py` or `test_affairs_frontend_copy.py` (leave it); **a re-answer site** if its session reaches `completion_gaps` (Complete, `_prepare`, `/gaps/`, the seed's checks) built without step 11's answers (`finish_intake` or a completed session with no `answer_household`, or `property_affairs=None` outside the two part 2 builders): fix it in commit 1 with `answer_property_affairs(session, **PROPERTY_AFFAIRS_DEFAULTS)` where its session is built; **anything else** stops the task. Expected (Ruling 4gii-15): no site. The seven files that complete a session without `answer_household` (`apps/documents/tests/test_processing_outcomes.py`, `test_views.py`; `apps/forms/tests/test_exemption_rows.py`; `apps/intake/tests/test_claim_answers.py`, `test_exemptions_api.py`, `test_household_storage.py`, `test_list_saves.py`) never reach Complete or `_prepare`, `test_completion.py`'s stale-line-6 block needs no twin, and no `CaptureQueriesContext` site counts `property_affairs`. Log each red test, then remove the two lines.
- [ ] **Step 5: Run them green**, plus `pt.sh apps/intake/tests/test_affairs_frontend_copy.py apps/intake/tests/test_affairs_part_2_gaps.py apps/intake/tests/test_completion.py apps/intake/tests/test_completion_gaps.py apps/forms/tests/test_form_views.py --ds=config.settings.test -q` and `ruff check`.
- [ ] **Step 6: Commit 1.** `/opt/local/bin/git diff --stat backend/apps/intake/completion.py` prints nothing; then `/opt/local/bin/git add backend/apps/intake/tests/builders.py backend/apps/intake/management/commands/seed_demo_data.py backend/apps/intake/tests/test_seed_demo_data.py backend/apps/forms/tests/test_oracle_tier3.py backend/apps/forms/tests/test_api_readback.py backend/apps/intake/tests/test_affairs_frontend_copy.py backend/apps/intake/tests/test_affairs_part_2_gaps.py`, plus each re-answer site; `/opt/local/bin/git commit -m "Answer step 11 in every test builder, and seed each persona's lines 13-28"`.
- [ ] **Step 7 (commit 2): Write the failing tests.**
  - `test_completion_gaps.py`: `test_step_11s_gaps_come_after_step_10s` (every `last_few_years_1` gap before every `last_few_years_2` gap, claims tail last); `test_the_gaps_endpoint_lists_step_11s_gaps_and_writes_nothing` (the shape of its twin at `:436`, at af42acb, `property_affairs=None`: the 16 gates, kind `"gate"`, forms `[]`; no write query, counted as the twin counts; no row afterwards; R2-27).
  - `test_completion.py::test_complete_waits_for_step_11`: the 400's first step 11 error is `{step: "last_few_years_2", message: AFFAIRS_GATE_L13}`.
  - `test_form_views.py`: `test_a_completed_intake_with_no_step_11_answers_is_refused_at_generate` (the record deleted after Complete: 422 `{error: AFFAIRS_GATE_L13, step: "last_few_years_2"}`; fix-wave item 12); `test_no_reply_log_or_message_carries_the_filers_number` (`@pytest.mark.slow`, G14, Ruling 4gii-3), parametrized over G14's three sources as Task 5 builds them: `DebtorInfo.ssn` "123-45-6789" with the EIN "12-3456789"; `answer_petition(session, itin="912-70-1234")` with "91-2701234"; `answer_petition(session, other_ssn="234-56-7890")` with "23-4567890". Line 27 Yes, `l27_sole_proprietor` "yes", four full rows, rows 1 and 4 with the case's EIN (slot and sheet). Under `caplog.at_level(logging.DEBUG)` collect, with line 13 unanswered, `/gaps/` and a refused Complete's 400; then with line 13 No and Complete pressed, `/gaps/`, Generate All's and Form 107's Generate bodies, every value of every part of Form 107's stored `field_values`, its Download's drawn text (`read_drawn`, sheets included), and every log message. None holds the case's nine digits, its source spelling or its EIN spelling (Forms 101 and 121, which print the filer's own numbers by design, are outside the collected text); `/gaps/` lists `AFFAIRS_DETAIL_L27_EIN_SAME`; the session read's `property_affairs.l27_rows[0].ein` is the case's EIN (the echo, asserted).
  - `GapsNotice.test.tsx` (guards, Ruling 4gii-13): "sixteen step 11 gates show as a count with one link" (`DASHBOARD_GATES_MANY` with 16, one `GapLink` "Go to The last few years, part 2"; mutation: change step 11's label); "each line 27 detail counts as one blank answer", over `AFFAIRS_DETAIL_L27_BOXES`, `_L27_EIN`, `_L27_EIN_SAME` (`DASHBOARD_GAPS_ONE` and the step's link, R-50; mutation: add the sentence to `REFUSED_FORM_SENTENCES`); "a step 10 detail and a step 11 detail each link to their own step" (R2-7; mutation: give the step 11 detail step `last_few_years_1`).
  - `FormCard.test.tsx` "Form 107's card shows a detail from each affairs step, each with its own link" (guard; mutation: drop `"form_107"` from one detail's forms).
- [ ] **Step 8: Run them red.** `pt.sh apps/intake/tests/test_completion_gaps.py apps/intake/tests/test_completion.py apps/forms/tests/test_form_views.py --ds=config.settings.test -q`: no step 11 gap, Complete 200, Generate 201, the leak test failing on `/gaps/` lacking the detail. Nothing else. The frontend guards pass at once: run each mutation, see it fail, revert.
- [ ] **Step 9: Implement** the splice.
- [ ] **Step 10: Run them green**, plus `pt.sh apps/intake/tests/test_seed_demo_data.py apps/forms/tests/test_oracle_tier3.py apps/intake/tests/test_session_lock.py --ds=config.settings.test -q` and `fe.sh npx vitest run --maxWorkers=2 src/components/forms`.
- [ ] **Step 11: Commit 2.** `/opt/local/bin/git add backend/apps/intake/completion.py backend/apps/intake/tests/test_completion_gaps.py backend/apps/intake/tests/test_completion.py backend/apps/forms/tests/test_form_views.py frontend/src/components/forms/__tests__/GapsNotice.test.tsx frontend/src/components/forms/__tests__/FormCard.test.tsx`; `/opt/local/bin/git commit -m "Wait for step 11 on Complete"`.
- [ ] **Step 12: Gate, then E2E.** `zsh $J/gate_task.sh <commit 2's full sha> 4gii-t7`; then, no gate running, `zsh $J/e2e-one.sh all 4gii-t7` (the journeys meet the 16 gates at Complete; Maria's Form 107 download prints her step 11 answers, R1-19). Summary through `printf`.

---

### Task 13: 4g-ii docs, Plane, the PR gate (ii.8)

Rulings carried: D§11.3 (4g-ii rows), D§11.4, D§12, R-24, R-36, R-40; Rulings 4gii-3, 4gii-6.

**Files** (at af42acb; re-verify after the rebase):
- `CLAUDE.md`, D§11.3's 4g-ii rows, each anchored by its gotcha's bold title (re-grep), with what was built in place of D's conditionals:
  - new "**Form 107's step 11**" after step 10's: the step, its control names (as Task 8, the `still_have` and status radios included), body, gate, gaps (after step 10's), the words' homes, the line 27 note (G5), the EIN warning, Part 10's words (G3), no browser-only state (R-37), `stepHelpers.ts`, `laterIsoDate` (G6), the pending card (R-33), G16 (a)'s two numberings, G14 (server-only, never holds Continue, no number anywhere but the filer's echoed answer), the seed's step 11;
  - "**Form 107's step 10**": `WIZARD_STEP_COUNT` 12, `0053`, M and B, `progress-row.test.ts` (a thirteenth step fails it), replacing the twelfth-step forecast; 4g-i's "**Form 107's answers (lines 13–28)**": a step asks it, bindings read it, gaps name it;
  - "**Forms need a completed intake**": step 11's gaps after step 10's; `update_step` takes 1 to 12; `PROPERTY_AFFAIRS_DEFAULTS`; `GapsNotice` counts line 27's three details as blank answers (R-50);
  - "**Seed order**": personas seeded before 4g-ii meet `AFFAIRS_GATE_L13` (step `last_few_years_2`) after every earlier gate; re-create them with `seed_demo_data --reset`; the seed's step 11;
  - "**Autosave sends only real edits**": step 11's body; "**Document upload sits mid-wizard**": "steps 2–11" becomes "steps 2–12";
  - "**`field_values`, not `form_data`**" and "**Blank, not 0.00, on the forms**": lines 13–28 print from the answers, blank until given; 16 sheet groups counted by `check29`; an EIN equal to the filer's own number prints blank;
  - the File Map (both gap functions, the part, "12-step", the new step and affairs files and case files, `progress-row.test.ts`, `build_form_107.py` with `PAGE_12_KEPT`, no carried file and `render --unseen`, 132 caps) and E2E (`walkLastFewYears2`, `lastFewYears2`).

  Then `/usr/bin/grep -n` CLAUDE.md for "form_107_carried", "lines 13–28 have no", "no step asks it yet", "eleven", "11-step", "Review is step 11", "steps 2–11", "11 today", "is 11", "twelfth step" and "Twelve", re-read each hit and correct each stale sentence.
- `docs/superpowers/specs/2026-11-18-forms-step4-design.md`: `## Spec amendment, 4g-ii (as built)` after 4g-i's block, before the closing marker: each item of "Corrections to the spec", the as-built counts (with M and B), and the 4i hand-off (line 15's certificate answer for all six personas, about three weeks before the fill date).

- [ ] **Step 1: Edit** CLAUDE.md; `pt.sh apps/intake/tests/test_claude_md_asset_order.py --ds=config.settings.test -q`; prettier `--check` on CLAUDE.md.
- [ ] **Step 2: Append** the spec block; prettier `--check` on it.
- [ ] **Step 3: Commit.** `/opt/local/bin/git add CLAUDE.md docs/superpowers/specs/2026-11-18-forms-step4-design.md`; `/opt/local/bin/git commit -m "Document step 11 and Form 107 lines 13-28 (4g-ii)"`.
- [ ] **Step 4: The PR gate**, here, again after the final review's fix wave, and after the rebase: `zsh $J/gate_task.sh <head sha> 4gii-pr`; then, no gate running, `zsh $J/e2e-one.sh all 4gii-pr`; `known_defects.json` is `[]`; `ASSERTED_CASES` is Task 5's; `/opt/local/bin/git log develop..HEAD` (after the rebase) shows no trailer naming an agent. Counts through `printf`; DIG-523 is the known local failure, and skips are named.
- [ ] **Step 5: List the Plane items for the controller** (D§11.4): 4i's `/ask/form_107` retirement (R-33), paid-help move (S:393), line 15 certificate answer (R-34) and SOFA drop; 4j's `has_insider_payments` (G10); DIG-564's note (G10); DIG-565's M and B (G2); counsel's C-41 (58 sentences, 48 controls, G15's words) and C-43 (production-blocking per CR); the next step's length test failing by design. R-49, Q-2 and Q-4 need none.
- [ ] **Step 6: The owner report** (for the controller): D§7.3's costs (screens 1152–B px show the summary, G2; G16 (a)'s two numberings); R-36's deploy consequence (H9: every completed session is refused at Generate, Regenerate and an unfiled download with `AFFAIRS_GATE_L13` until step 11 is answered; old personas need `--reset`); Ruling 4gii-3's open reading; Ruling 4gii-6; R-40's rollback note; the image check (R-24): the crops viewed (114 + 94 + 78 expected, the ledger's counts) and each unreadable crop with its path.
- [ ] **Step 7: The PR body** (opened by the controller after the rebase, never from the stacked branch; H10): what a filer sees; that every completed session waits for step 11 after the deploy (H9); the personas' step 11 answers (G1, pinned by tier 3); the costs (G2, G16 (a)); G14's scope; and the image check (R-24, spec §9.6): every line 13–28 widget placed by name and rect and checked against its crop, the count checked, and the unreadable rows for the owner.

## Self-review

Run against D§10 [ii.1]–[ii.8], D§8, D§11, D§12 and G1–G16.

**Coverage.** Each [ii.n] is the task its heading names; the 53 gap sentences are Task 6's (R1-15); D§8's classes are Review Focus's. G1 Tasks 11, 12; G2 10; G3–G5, G9, G16 8; G6 8, 9; G7 6, 9; G8 6; G10 4g-i and Ruling 4gii-9; G11, G12, G15 1; G13 Pre-flight; G14 5, 6, 12.

**Red windows (R-51).** Each task's Files list names the twins that change in its commit (counts 223/330/417/492, 71/108/132, 86, 26; the sentences with their server twins; `WIZARD_STEP_COUNT` with `WIZARD_STEPS`; default and seed before the splice); `ASSERTED_CASES` moves only in Tasks 2–5, with `PART_2_LINES` from Task 3.

**Expected-failure honesty.** Green on arrival by design, each with its mutation: Task 2's two guards and Task 12's dashboard and card tests (Ruling 4gii-13). `test_part_2_coverage_is_counted_from_the_schema` is green at Task 3's red run (0 bindings) and turns red when the tool runs; step 10's tests guard Task 6's commit 1 and Task 8's commit 1. Every other new test fails first, and 4g-i's blank-row test fails for each new group (`StopIteration`) until its binding lands.

**Names across tasks.** Each name in "Built here" is read only by later tasks under the same spelling (`GROUPS`' rows also feed Task 8's case file); 4g-i's names, `_answer_rows`' `tail` included, are spelt as its Produces blocks spell them, and none is needed that 4g-i doesn't produce.

**Placeholders.** Only measured numbers: the sheet widths, M and B, each with its method and record. N1–N3 are the schema's binding counts (107, 87 and 75 predicted, equal to the addendum deltas), read from the coverage test and confirmed by tier 2. The addendum and crop counts are predicted from the index (Ruling 4gii-18) and confirmed by the runs.

**Residuals** (named, not fixed): JavaScript's `trim()` strips U+FEFF where Python's `strip()` keeps it (4g-i's), now on step 11; the stored EIN's echo in reads (Ruling 4gii-3); G16 (a)'s two numberings; DIG-564's untrimmed rule on every cell but line 20's Other words; the design's test-file names corrected here (Ruling 4gii-4), recorded in the ledger.

## Corrections to the spec (the spec is amended only by Task 13's appended block)

S:519 and S:428 are 4g-i's.

- **S:209** → one module, two gap functions through `AffairsPart` (CR P7; R-16).
- **S:237** → the summary shows below the measured B for twelve steps, tied to `WIZARD_STEPS.length` by `progress-row.test.ts` (G2; R-31).
- **S:367** (line 17 "as 16") → 11 boxes a row, no email or payer; the form's "Do not include any payment or transfer that you listed on line 16." shows as its words (index p8 T18–T28; CR P12; R-17).
- **S:377** → `AFFAIRS2_L27_SOLE` only under Form 101 line 12's Yes; box 1 never pre-ticked (G5; R-43).
- **S:648** → Form 107 keeps two `answer:form_101.*` bindings until 4i; the 234 carried `answer:form_107.*` bindings, 73 mis-gated, are all replaced (CR; R-2, R-25).
- **S:754** → Andrés's step 11 answers and every persona's line 16 (G1; R-34).
- **S:813** → `check29` was built in 4f-ii (T3-R34); 4g's groups join it.
- **S:160, S:259** → `LINE_12_FEEDS_107` reads "Form 107 line 27 asks about this business again, on a later step."; nothing on Form 107 is filled from line 12 (G15, G5).
- **G14 (new)** → an EIN equal to the filer's own SSN, ITIN or other SSN prints blank on the form and its sheet and raises `AFFAIRS_DETAIL_L27_EIN_SAME`, never holding Continue; the typed value stays stored; no message, log or reply carries either number beyond the filer's echoed answer (Ruling 4gii-3; R-49).
- **Counts:** `0053`; `WIZARD_STEP_COUNT` 12; Task 5's `ASSERTED_CASES`; 86 server gap sentences; 58 DigniFi sentences (5 step, 53 gap) and 48 row controls (`APPROVED` + 106); 132 caps; 492 addendum rows.

## Out of scope

4g-i's record, print table, predicates and checks (merged first); 4h's next step (Task 10's length test fails by design); 4i's `/ask/form_107` and plaintext rows, paid-help move, line 15 certificate answer, SOFA tables and § 362(h)/§ 521(a)(6) guide; 4j's `has_insider_payments` (G10); DIG-564, DIG-565, DIG-523 and 4g-i's Form 101 EIN/ITIN item in Plane.

<!-- prettier-ignore-end -->
