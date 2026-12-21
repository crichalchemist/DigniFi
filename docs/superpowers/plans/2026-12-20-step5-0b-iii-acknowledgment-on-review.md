# Step 5-0b, PR 3: the Acknowledgment Moves to Review — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The acknowledgment that today sits in the Generate popup becomes a stored checkbox on Review (step 15). Complete waits for it, and both Generate buttons generate at once.

**Architecture:** The tick is one more Review answer in `PetitionAnswers`, under the key `upl_acknowledged` (`"yes"` or absent). It is sent with Review's body (`REVIEW_ANSWER_KEYS`), and an unticked box is the last of Review's gates on both sides. Because Review's gates are never left out for a completed intake, `_prepare` refuses an intake completed before this PR until the filer ticks the box. `UPLConfirmationModal` is deleted.

**Tech Stack:** Django 5.0 and DRF, React 19, TypeScript, Vite, vitest with MSW, Playwright.

**Spec:** `docs/superpowers/specs/2026-12-18-step5-0b-wizard-steps-design.md`. Read §5.5, §6, §8 items 4–6 and the §9 row "Complete's reason when the box isn't ticked". This plan covers §5.7's third PR. PR 1 merged as 78e51af6 and PR 2 as 552bfa39. Their plans (`docs/superpowers/plans/2026-12-18-step5-0b-i-fee-and-exempt-property.md`, `docs/superpowers/plans/2026-12-20-step5-0b-ii-means-test-step.md`) show the conventions. The surveys behind this plan are in `/Users/controlroom/.claude/jobs/034cfac6/tmp/step5-0b-iii/` (`survey-backend.md`, `survey-frontend.md`, `survey-e2e-docs.md`, `survey-critic.md`), with line numbers at develop 435ce63a.

<!-- prettier-ignore-start -->

## Global Constraints

- The key is `upl_acknowledged`. It holds `"yes"` or is absent. A null in a PATCH removes it. `"no"`, `""`, `true` and any other string are a 400.
- The box's words are `UPL_FORM_GENERATION_CONFIRMATION` (`frontend/src/constants/upl.ts`), unchanged. It starts unticked. No form prints it.
- The gate's sentence, exact, with `DRAFT: counsel C-49` on the line above it on both sides: "Read the statement on the Review & Results step and check its box." Server: `GATE_UPL_ACKNOWLEDGED` in `backend/apps/intake/review.py`. Browser: `REVIEW_GATE_UPL_ACKNOWLEDGED` in `frontend/src/constants/copy.ts`.
- The gate is the last of Review's gates, after `GATE_PAID_PREPARER` and before every Review detail.
- Edits on other steps never clear the tick. `UPL_REVIEW_DISCLAIMER`'s banner on Review is unchanged (owner Q2). The dashboard says nothing about the tick beyond a refusal and its link (spec §8 item 6).
- No migration: `PetitionAnswers.answers` is one encrypted JSON column, and the key tables are `ClassVar`s.
- No new words beyond the gate sentence. Information, never advice (`docs/UPL_COMPLIANCE.md`).
- Backend, in `backend/`: `DJANGO_SECRET_KEY=test-only FIELD_ENCRYPTION_KEY=U9HKckkKBeT8wag2jMcOx2Cez2M2jtvNG4qxSHuYcAo= .venv/bin/python -m pytest --ds=config.settings.test <path>`. Lint: `.venv/bin/ruff check <files>` and `.venv/bin/ruff format --check <files>`.
- Frontend, in `frontend/`: `NO_COLOR=1 npx vitest run <path>`, `npx tsc -b` and `npx eslint src e2e`. Under fake timers, user-event hangs (CLAUDE.md's last gotcha).
- Git: `/opt/local/bin/git`, one plain command per call. Never stage `.superpowers/`, `.claude/` or `frontend/node_modules`. Run hooks with `PRE_COMMIT_HOME=/Users/controlroom/.claude/jobs/034cfac6/tmp/pre-commit-home uvx pre-commit run --files <files>`, re-add what they change, then `git commit --no-verify`. Messages end with `(DIG-623)` and carry no `Co-Authored-By` or other agent line.
- Leave stale "step 12/14" names in Review code alone (Rule 5). Change only the comments this work makes false: the ones that count Review's gates as three or name the popup.

## Rulings made while planning (the controller's; the owner may overturn any)

- **P1. `TICK_KEYS`, not `CHOICE_KEYS`.** `PetitionAnswers` gains `TICK_KEYS = ("upl_acknowledged",)`, spliced into `KEYS`, with one branch in `_petition_value_ok` before the text fall-through. This mirrors `PropertyAffairsAnswers.TICK_KEYS`, the existing "yes or absent" class (Rule 12). If wrong: a rename inside two files.
- **P2. The box is the last block of `ReviewQuestions`.** It comes after page 8's questions and `REVIEW_PREPARER_PRINTS`. Review's one `role="status"` gap region and the guide follow it, so Review keeps one status region and the guide stays "after Review's questions and their gap list". If wrong: the box moves one block down in `ReviewStep`.
- **P3. Markup copies Form 107 line 27's box.** A native checkbox inside a `<label>` that holds the sentence, `name="upl_acknowledged"` and `value="yes"`, with `aria-required="true"` and `REQUIRED_MARK` after the sentence, as the other gates carry. No `aria-label`, no `role`, no heading. The `UPLDisclaimer` `checkbox` variant is not reused: its `aria-label` would replace the sentence as the name.
- **P4. No counsel mark on the default tick** in `PETITION_DEFAULTS`, the seed's `REVIEW_ANSWERS` or personas.ts. The tick is the filer's statement in words already shipped, not a drafted answer to a counsel question; §9 marks only the new sentence. If wrong: three comment lines and one test row.
- **P5. The task order keeps every commit completable.** The key and its box land first, with no gate (Task 1), and the gate after (Task 2), together with the journeys' tick, so E2E holds at every commit too. The spec's §5.7 rule applies inside this PR: a gate without its control blocks every Complete.
- **P6. `reviewGapCases.json` carries no `"no"` case.** The server tests `is None` and the browser tests `!== 'yes'`. They agree on "yes" and absent, the only values that can be stored. `"no"` is pinned as a 400 in a serializer test instead.
- **P7. Cleanup scope.** The `.upl-modal*` CSS rules, the barrel line and the modal's tests go with the component. `UPLDisclaimerVariant` keeps `'modal'`: only the comments naming the deleted component are reworded. DESIGN.md is the owner's file (DIG-565), so its stale modal token and section are filed in Plane, not edited. `docs/testing/test_maria_quick.py` and `test_persona_full_flow.py` were already stale (13 forms) and stay as the 3c6 plan left them. `data-protection.md` already omits `PetitionAnswers` and four sibling records; that is filed in Plane, not patched for one record.
- **P8. The owner's notes.** Two things go to the owner in the PR body, as consequences rather than open questions:
  - Ticking on an intake completed before this PR is an edit, so it reopens the intake (spec §5.3). The next Complete then checks Filing fee, Exempt property and Means test again. A Form 103A date that has passed is cleared by Mark as Filed (FR-1 Case B).
  - Until the tick, Download of an unfiled card is refused too, not only Generate. Mark as Filed outside the means pair, and the download of a filed form with stored values, still work.

## Review Focus

1. **An intake completed before this PR, with no tick.** Generate, Generate All, the Download of an unfiled form and `mark_pair_filed` are refused with `step: "review"` in the gate's words, and nothing is deleted. The packet list still answers. Once ticked, the intake is `in_progress`, Complete passes, and Generate succeeds. (Task 2, Step 1.)
2. **Tick, then untick.** The body sends `upl_acknowledged: null`, the server removes the key, and the gate is back. (Task 1, Steps 1 and 5.)
3. **A visit sends nothing,** with the tick stored and with it absent, so opening Review on a completed intake doesn't reopen it. (Task 1, Step 5.)
4. **Another step's save never clears the tick.** A step 1 `petition_answers` PATCH and a `debts` PATCH leave it stored. (Task 1, Step 1.)
5. **Generate All pressed twice quickly,** now that no popup stands between the press and the call, sends one request. (Task 3, Step 1.)

---

### Task 1: The acknowledgment is stored and asked on Review (no gate yet)

**Files:**
- Modify: `backend/apps/intake/models.py` (`PetitionAnswers`: `TICK_KEYS`, `KEYS`)
- Modify: `backend/apps/intake/serializers.py` (`_petition_value_ok`)
- Modify: `backend/apps/forms/services/answer_records.py` (`PETITION_STEP_OF_KEY`'s `review` block)
- Modify: `frontend/src/types/api.ts` (`PetitionAnswers`)
- Modify: `frontend/src/components/wizard/steps/petition/petitionGaps.ts` (`REVIEW_ANSWER_KEYS` only)
- Modify: `frontend/src/components/wizard/steps/petition/ReviewQuestions.tsx`
- Test: `backend/apps/intake/tests/test_petition_answers.py`, `backend/apps/intake/tests/test_review_frontend_copy.py` (passes unchanged once both sides gain the key), `frontend/src/components/wizard/steps/petition/__tests__/ReviewQuestions.test.tsx`, `frontend/src/components/wizard/steps/__tests__/ReviewStep.test.tsx`, `frontend/src/pages/__tests__/IntakeWizard.test.tsx`

**Interfaces:**
- Produces: `PetitionAnswers.TICK_KEYS: ClassVar[tuple[str, ...]] = ("upl_acknowledged",)`. Browser: `PetitionAnswers['upl_acknowledged']?: 'yes' | null`, and `REVIEW_ANSWER_KEYS` ending `'preparer_name', 'upl_acknowledged'`. `PETITION_STEP_OF_KEY["upl_acknowledged"] == "review"`, placed last in the `review` block, so `test_the_review_body_names_exactly_the_keys_step_12_asks` still holds.
- The box: `input[type=checkbox][name="upl_acknowledged"][value="yes"]`. Task 2 and Task 4's `fillReview` rely on this name and value.

- [ ] **Step 1: Write the failing backend tests** in `test_petition_answers.py`:
  - `test_the_acknowledgment_stores_yes_and_a_null_removes_it`: PATCH `{"petition_answers": {"upl_acknowledged": "yes"}}` gives a 200 and the stored answers hold `"yes"`. A second PATCH with `None` leaves no key.
  - `test_the_acknowledgment_refuses_anything_but_yes`, parametrized over `"no"`, `""`, `True`, `"YES"`, `"Yes "`: 400, body `{"petition_answers": ["Check the answer for upl_acknowledged."]}` (match the serializer's existing message shape), and nothing stored.
  - `test_another_steps_save_never_clears_the_acknowledgment`: store the tick, then PATCH `{"petition_answers": {"other_names_answer": "no"}}`, then a `debts` PATCH. The tick is still `"yes"`.
  - `test_no_form_binds_the_acknowledgment`: no file in `data/forms/schemas/*.json` contains the string `upl_acknowledged`.
- [ ] **Step 2: Run them to see them fail.** Run: `.venv/bin/python -m pytest --ds=config.settings.test apps/intake/tests/test_petition_answers.py -k acknowledg`. Expected: FAIL, because the key is "Not a petition answer".
- [ ] **Step 3: Add the key on the server.** In `models.py`, give `PetitionAnswers` `TICK_KEYS = ("upl_acknowledged",)`, commented `# Review's acknowledgment, "yes" or absent (spec §5.5); no form prints it.`, and add `*TICK_KEYS` to `KEYS`. In `serializers.py`, add `if key in PetitionAnswers.TICK_KEYS: return value == "yes"` to `_petition_value_ok`, before the `SECRET_KEYS` and text checks. In `answer_records.py`, append `"upl_acknowledged"` to the `review` block, after `"preparer_name"`. `FORMS_OF_KEY`, `RADIO_KEYS` and the limits files stay as they are.
- [ ] **Step 4: Run the backend tests.** Run them on `apps/intake/tests/test_petition_answers.py apps/forms/tests/test_oracle_tier1.py apps/forms/tests/test_answer_records.py`. Expected: PASS. `test_review_frontend_copy.py` fails until Step 7.
- [ ] **Step 5: Write the failing frontend tests.**
  - `ReviewQuestions.test.tsx`: `the_acknowledgment_starts_unticked_and_is_required` (the checkbox's accessible name starts with `UPL_FORM_GENERATION_CONFIRMATION`, it is not checked, and it has `aria-required="true"`); `ticking_and_unticking_the_acknowledgment` (`onChange` is called with `upl_acknowledged: 'yes'`, then with `upl_acknowledged: null`, the other answers spread unchanged); `the_block_shows_the_approved_words_in_page_order` gains the box after `REVIEW_PREPARER_PRINTS`; `has_no_axe_violations` adds a ticked render.
  - `ReviewStep.test.tsx` `review_keeps_its_blocks_in_order`: the box sits after `line15` and before `stepRegion`.
  - `IntakeWizard.test.tsx`: `NO_REVIEW_ANSWERS` gains `upl_acknowledged: null`, and its comment says seven keys. The exact body literals near lines 1373 and 1474 gain the key. Add `a_review_visit_sends_nothing_with_the_acknowledgment_stored_or_absent`: serve a session on Review whose `petition_answers` holds `ANSWERED_REVIEW` plus `upl_acknowledged: 'yes'`, wait past the 2-second autosave with real timers (`idle(2_500)`, as the file's other autosave tests do), and expect no session PATCH. Repeat with the key deleted explicitly from the answers, so the case still tests absence after Task 2 adds the tick to `ANSWERED_REVIEW`. Query the box by `input[name="upl_acknowledged"]` or by a name that starts with the sentence: `REQUIRED_MARK` makes the full accessible name "<sentence> required".
- [ ] **Step 6: Run them to see them fail.** Run: `NO_COLOR=1 npx vitest run src/components/wizard/steps/petition src/components/wizard/steps/__tests__/ReviewStep.test.tsx src/pages/__tests__/IntakeWizard.test.tsx`. Expected: the new and edited tests fail.
- [ ] **Step 7: Add the key and the box in the browser.** In `types/api.ts`, add `upl_acknowledged?: 'yes' | null;` after `preparer_name`. In `petitionGaps.ts`, append `'upl_acknowledged'` to `REVIEW_ANSWER_KEYS`, and leave `openReviewGaps` alone. In `ReviewQuestions.tsx`, add the box last, per P3:

```tsx
<div className="review-acknowledgment">
  <label className="ab-choice">
    <input
      type="checkbox"
      name="upl_acknowledged"
      value="yes"
      aria-required="true"
      checked={answers.upl_acknowledged === 'yes'}
      onChange={(e) => set({ upl_acknowledged: e.target.checked ? 'yes' : null })}
    />
    {UPL_FORM_GENERATION_CONFIRMATION} {REQUIRED_MARK}
  </label>
</div>
```

  Import `UPL_FORM_GENERATION_CONFIRMATION` from `constants/upl` and `REQUIRED_MARK` from `../assets/AssetRowFields`, as `DebtNatureQuestion.tsx` does.
- [ ] **Step 8: Run all of it.** Run the full frontend suite (`NO_COLOR=1 npx vitest run`), `npx tsc -b`, `npx eslint src e2e`, and in `backend/` the Step 4 command plus `apps/intake/tests/test_review_frontend_copy.py apps/intake/tests/test_review_gaps.py`, then the fast suite (`-m "not slow"`). Expected: all PASS.
- [ ] **Step 9: Commit.** Message: `feat: Review asks for the acknowledgment and stores it as upl_acknowledged (DIG-623)`.

### Task 2: Complete waits for the acknowledgment

**Files:**
- Modify: `backend/apps/intake/review.py` (`GATE_UPL_ACKNOWLEDGED`, the gate loop, docstrings), `backend/apps/intake/completion.py` (the docstring and the comment that count Review's gates)
- Modify: `backend/apps/intake/tests/builders.py` (`PETITION_DEFAULTS`), `backend/apps/intake/management/commands/seed_demo_data.py` (`REVIEW_ANSWERS`)
- Modify: `frontend/src/constants/copy.ts`, `frontend/src/components/wizard/steps/petition/petitionGaps.ts` (`openReviewGaps`), `frontend/src/components/wizard/steps/petition/reviewGapCases.json`
- Modify: `frontend/e2e/fixtures/personas.ts` (`PersonaReview`, `REVIEW_ANSWERS`), `frontend/e2e/pages/wizard.page.ts` (`fillReview` and its JSDoc), so the journeys tick the box in the commit that turns the gate on
- Modify the comments that count Review's gates as three: `ReviewQuestions.tsx:5`, `petitionGaps.ts:183`, `IntakeWizard.tsx:1038` and `:1194`, `copy.ts:1687`, `completion.py:192`, `review.py`'s docstrings. Leave `test_schedule_i_gaps.py` and `DebtNatureQuestion.test.tsx`, whose "three" counts other things.
- Test: `backend/apps/intake/tests/test_review_gaps.py`, `test_review_frontend_copy.py`, `test_completion.py`, `test_completion_gaps.py`, `test_step_12_counsel_marks.py`, `test_seed_demo_data.py`; `frontend/src/test/upl-review-copy.test.ts`, `ReviewStep.test.tsx`, `IntakeWizard.test.tsx`, `petition/__tests__/reviewGaps.test.ts` (runs the case file, unchanged)

**Interfaces:**
- Consumes: Task 1's key, box and `REVIEW_ANSWER_KEYS`.
- Produces: `review.GATE_UPL_ACKNOWLEDGED` and `REVIEW_GATE_UPL_ACKNOWLEDGED`, same text. `review_answer_gaps` lists it as the fourth gate. `openReviewGaps` lists it after `REVIEW_GATE_PAID_PREPARER` when `answers.upl_acknowledged !== 'yes'`. `PETITION_DEFAULTS` and the seed's `REVIEW_ANSWERS` hold `"upl_acknowledged": "yes"`, unmarked (P4). Task 3's dashboard test uses the browser constant.

- [ ] **Step 1: Write the failing backend tests.**
  - `test_review_gaps.py`, `test_an_intake_completed_before_the_acknowledgment_is_refused_until_it_is_ticked`. Use the setup of `test_an_intake_completed_without_step_12s_answers_is_refused_at_generate_with_the_review_step` (`record.merge({"upl_acknowledged": None}); record.save()` on a completed, generated session, without reopening). Strip only the tick: don't copy that test's `funds_available=None`, or the tick's PATCH reopens the intake into `FORM_101_NO_ESTIMATE` and Complete answers 400. Generate gives 422 `{form_type, error: GATE_UPL_ACKNOWLEDGED, step: "review"}`. Generate All gives a whole-call 422 `{error, step: "review"}` and deletes no row. The download of an unfiled row gives 422 with `step: "review"`. `mark_pair_filed` gives 422 with `step: "review"`. The packet list gives 200. Then PATCH the tick: the session's status is `in_progress`, Complete gives 200, and Generate gives 200.
  - `test_review_gaps.py:93`: the gate forms become `[(), (), (), ()]`.
  - `test_completion.py`: append `{"step": "review", "message": review.GATE_UPL_ACKNOWLEDGED}` after the three Review gates (about line 617), and insert `("review", Gap.GATE, review.GATE_UPL_ACKNOWLEDGED)` between `GATE_PAID_PREPARER` and `DETAIL_COUNSELING` (about line 684). Do the same insertion in `test_completion_gaps.py` (about lines 516–520).
  - `test_review_frontend_copy.py`: `len(server) == 8`, and `ANSWERED` gains `"upl_acknowledged": "yes"`.
  - `test_step_12_counsel_marks.py`: a `C49 = "# DRAFT: counsel C-49"` list holding `GATE_UPL_ACKNOWLEDGED`.
  - `test_seed_demo_data.py` `STEP_12_ANSWERS`: gains `"upl_acknowledged": "yes"`.
  - `test_step_12_counsel_marks.py` `test_every_persona_answers_step_12_and_line_17_as_i7_says`: the expected `REVIEW_ANSWERS` body gains `upl_acknowledged: 'yes',` after `paid_preparer: 'no',`.
- [ ] **Step 2: Edit the shared case file.** In `reviewGapCases.json`, every case whose `answers` aren't `{}` or `{"paid_preparer": "yes"}` gains `"upl_acknowledged": "yes"`, so its `gaps` are unchanged. The cases `"untouched"` and `"only the preparer answered, Yes with no name"` gain `{"kind": "gate", "message": "Read the statement on the Review & Results step and check its box."}` after their last gate. Add two cases: `"unticked, everything else answered"` (the `"answered"` case's answers without the tick, giving that one gate) and `"ticked alone"` (`{"upl_acknowledged": "yes"}`, giving the three other gates and the counseling detail). Add no `"no"` case (P6).
- [ ] **Step 3: Run them to see them fail.** Run: `.venv/bin/python -m pytest --ds=config.settings.test apps/intake/tests/test_review_gaps.py apps/intake/tests/test_review_frontend_copy.py apps/intake/tests/test_completion.py apps/intake/tests/test_completion_gaps.py apps/intake/tests/test_step_12_counsel_marks.py`. Expected: FAIL.
- [ ] **Step 4: Add the gate on the server.** In `review.py`, add `GATE_UPL_ACKNOWLEDGED` under `# DRAFT: counsel C-49`, after `GATE_PAID_PREPARER`, and add `("upl_acknowledged", GATE_UPL_ACKNOWLEDGED)` as the loop's fourth entry. Add `"upl_acknowledged": "yes",` after `"paid_preparer": "no",` in `PETITION_DEFAULTS` and in the seed's `REVIEW_ANSWERS`, with no mark comment. Fix the gate-count comments listed under Files. In the journeys: `PersonaReview` gains `upl_acknowledged: 'yes'`, `REVIEW_ANSWERS` gains `upl_acknowledged: 'yes',` after `paid_preparer: 'no',` with no mark (P4), and `fillReview` adds `if (review.upl_acknowledged === 'yes') await this.page.locator('input[name="upl_acknowledged"]').check();` before its final `expect`; its JSDoc says Complete waits for the four gates, the acknowledgment last. Playwright isn't run locally; CI's E2E job runs the journeys.
- [ ] **Step 5: Write the failing frontend tests.**
  - `upl-review-copy.test.ts`: `GAP_NAMES` gains `REVIEW_GATE_UPL_ACKNOWLEDGED`, and "the seven" becomes "the eight". `REVIEW_COPY_NAMES` gains it. Add a `C49_NAMES` list that the C-40 check leaves out, and check that each of its names carries `// DRAFT: counsel C-49`. `EXACT_WORDS` gains the sentence word for word.
  - `ReviewStep.test.tsx`: `ANSWERED_REVIEW` and the `LIVE.gate` literal gain the tick, and so does the `not_yet` test's literal. `a_held_complete_always_shows_its_reason…` gains the sentence. Add `an_unticked_acknowledgment_shows_its_gate_and_never_nothing_is_missing`: answers without the tick, server gaps `[]`, read done. The status region shows `REVIEW_GATE_UPL_ACKNOWLEDGED`, and `REVIEW_NOTHING_MISSING` is absent.
  - `IntakeWizard.test.tsx`: `ANSWERED_REVIEW` gains `upl_acknowledged: 'yes'`, and the `radio()` loop finds the box through `value="yes"`. The tests at about lines 1393 and 1586 tick `input[name="upl_acknowledged"]` before Complete enables, and expect `upl_acknowledged: 'yes'` in the save before Complete. The exact body literals near lines 1373 (`OPEN_FRAUD`'s autosave) and 1474 (the name typed before Complete), which Task 1 set to `upl_acknowledged: null`, now expect `'yes'`, since their sessions spread `ANSWERED_REVIEW`. Add `complete_waits_for_the_acknowledgment`: every other Review answer given, Complete disabled; tick the box, Complete enabled.
- [ ] **Step 6: Run them to see them fail.** Run: `NO_COLOR=1 npx vitest run src/test/upl-review-copy.test.ts src/components/wizard/steps src/pages/__tests__/IntakeWizard.test.tsx`. Expected: FAIL.
- [ ] **Step 7: Add the gate in the browser.** In `copy.ts`, add `export const REVIEW_GATE_UPL_ACKNOWLEDGED = 'Read the statement on the Review & Results step and check its box.';` after `REVIEW_GATE_PAID_PREPARER`, under `// DRAFT: counsel C-49`. In `openReviewGaps`, after the paid-preparer gate, add `if (answers.upl_acknowledged !== 'yes') gate(REVIEW_GATE_UPL_ACKNOWLEDGED);`.
- [ ] **Step 8: Run all of it.** Run the full frontend suite (`NO_COLOR=1 npx vitest run`), `npx tsc -b` and `npx eslint src e2e`. In `backend/`, run the Step 3 files plus `apps/intake/tests/test_seed_demo_data.py apps/intake/tests/test_petition_answers.py apps/forms/tests/test_form_views.py`, then the fast suite: `... -m "not slow"`. Expected: all PASS, and `test_every_seeded_persona_has_no_gate_gap` among them.
- [ ] **Step 9: Commit.** Message: `feat: Complete waits for the acknowledgment on Review (DIG-623)`.

### Task 3: The Generate popup goes

**Files:**
- Delete: `frontend/src/components/compliance/UPLConfirmationModal.tsx`, `frontend/src/components/compliance/__tests__/UPLConfirmationModal.test.tsx`
- Modify: `frontend/src/components/compliance/index.ts` (drop its line 2), `frontend/src/components/forms/GenerateAllButton.tsx`, `frontend/src/components/forms/FormCard.tsx`, `frontend/src/styles/global.css` (every `.upl-modal*` rule), `frontend/src/constants/upl.ts` (the comment above `UPL_FORM_GENERATION_CONFIRMATION`), and the comments naming the modal: `UPLDisclaimer.tsx:7` and `:101`, `UPLDisclaimer.test.tsx:76`'s test name, `FormCard.tsx:6` and `:91`, `GenerateAllButton.tsx:5`
- Modify: `frontend/e2e/pages/dashboard.page.ts` (delete lines 22–27, the modal's check and Continue)
- Test: `frontend/src/components/forms/__tests__/FormCard.test.tsx`, `frontend/src/pages/__tests__/FormDashboard.test.tsx`, `frontend/src/test/accessibility.test.tsx` (drop the import at line 32 and the case at lines 201–207; `REVIEW_PROPS`, a copy of ReviewStep's `baseProps`, gains the tick)

**Interfaces:**
- Consumes: `REVIEW_GATE_UPL_ACKNOWLEDGED` (Task 2).
- Produces: `GenerateAllButton`'s and a pending `FormCard`'s Generate call `onGenerateAll()` / `onGenerate(formType)` on press. `FormDashboard.tsx` itself doesn't change.

- [ ] **Step 1: Write the failing tests.**
  - `FormCard.test.tsx`: replace the three modal tests (about lines 65–115) with `generate_prepares_the_form_at_once` (one press calls `onGenerate('form_101')`, and there is no `dialog`) and `a_double_press_of_generate_sends_once` (hold `onGenerate`'s promise pending until both presses are made, or the busy flag can clear between them).
  - `FormDashboard.test.tsx`: drop the checkbox and Continue clicks at the inline sites (about 551, 586, 645, 1031, 1291, 1409, 1446, 1554 and 3990) and in the helpers `confirmed`, `pressGenerateAll`, `generateAll` and `generateOne`. `openGenerateAll` returns the Generate All button, unclicked, so its callers work unchanged. Add `generate_all_pressed_twice_sends_one_request` (two quick presses while the `generate_all` reply is held, one POST) and `a_generate_all_refused_for_the_acknowledgment_links_to_review`: the twin of `a_generate_all_refused_for_a_review_gate_links_to_review`, fed `{error: REVIEW_GATE_UPL_ACKNOWLEDGED, step: 'review'}`, expecting the sentence and "Go to Review & Results" to `/intake?step=review`.
- [ ] **Step 2: Run them to see them fail.** Run: `NO_COLOR=1 npx vitest run src/components/forms src/pages/__tests__/FormDashboard.test.tsx`. Expected: FAIL, because the popup still opens.
- [ ] **Step 3: Remove the popup.** In `GenerateAllButton.tsx`, the button's `onClick` runs the generate handler at once; drop `showConfirmation` and the modal. In `FormCard.tsx`, Generate's `onClick` is `() => void handleAction(() => onGenerate(formType))`; drop `showConfirmation`, the import and the modal. Leave the pair confirm (`confirmingPair`, its refs) as it is. `Button` disables itself while `isLoading`, which keeps a double press to one call. Delete the files, the barrel line, the accessibility case and the CSS rules. Reword the comments, and the `dashboard.page.ts` lines go.
- [ ] **Step 4: Run all of it.** Run the full frontend suite (`NO_COLOR=1 npx vitest run`), `npx tsc -b` and `npx eslint src e2e`. Then, from the worktree root, `rtk proxy grep -rn -i -E "UPLConfirmationModal|upl-modal|confirmation modal" frontend/src frontend/e2e` (this also catches the stale comment at `FormDashboard.test.tsx:1404`, which goes). Expected: all PASS. The grep finds nothing, except `UPL_ARIA_LABELS.modal`/`'modal'` in `upl.ts` and `UPLDisclaimer`, kept by P7.
- [ ] **Step 5: Commit.** Message: `feat: Generate generates at once, now that Review holds the acknowledgment (DIG-623)`.

### Task 4: The docs

**Files:**
- Modify: `CLAUDE.md`, `README.md:172`, the six briefs in `docs/testing/persona-briefs/`, `docs/security/deployment.md` ("Forms step 3: before deploying")

**Interfaces:**
- Consumes: Tasks 1–3 as built.

- [ ] **Step 1: CLAUDE.md.** Edit only these clauses, and keep the four phrases `test_claude_md_asset_order.py` checks:
  - "Forms need a completed intake": Review has four gates, the acknowledgment (`GATE_UPL_ACKNOWLEDGED`) last. `_prepare`'s list names it. One added sentence: Review's gates are not among the blocks a completed intake leaves out, so an intake completed before this change is refused, Download of an unfiled form included, until the filer ticks the box (which reopens it) and presses Complete. `PETITION_DEFAULTS` answers five Review keys, the tick unmarked, and `answer_petition(session, upl_acknowledged=None)` opts out.
  - "Seed order": `REVIEW_ANSWERS` gains the tick. Append, after the 4i-i note: "Personas seeded before 5-0b's third PR (DIG-623) have no `upl_acknowledged`, so every `_prepare` caller meets `GATE_UPL_ACKNOWLEDGED` (step `review`) after Review's other gates: re-create them with `seed_demo_data --reset`."
  - "Form 101's answers": the value rule gains "a tick (`TICK_KEYS`, only `upl_acknowledged`) only `"yes"`". Review's controls gain the checkbox `upl_acknowledged` (`UPL_FORM_GENERATION_CONFIRMATION`, unticked at first, last in `ReviewQuestions`, printed nowhere, cleared by no other step's save, `DRAFT: counsel C-49` on its gate sentence only), and `fillReview` ticks it.
  - The File Map: the `review.py` bullet counts four gates; the `ReviewQuestions.tsx` bullet names the box; the `UPLConfirmationModal.tsx` bullet goes.
- [ ] **Step 2: Other docs.**
  - `README.md:172` becomes "- A UPL acknowledgment on the Review step, which Complete waits for, comes before any form is generated".
  - In each brief's Review line, add "Then the statement that DigniFi is a self-help tool, with its box checked." before "These are … own answers".
  - In `deployment.md`'s checklist, add "Every completed intake needs the Review step's acknowledgment once before its forms generate again (DIG-623, step 5-0b's third PR)."
- [ ] **Step 3: Commit.** Message: `docs: the acknowledgment on Review in CLAUDE.md, README, the briefs and the deploy checklist (DIG-623)`.

## Controller steps (not tasks)

- File in Plane, after Task 4: DESIGN.md's stale modal mentions (the `upl-modal` token, the Clean Sheet, Sand Tint and Overlay Scrim notes, H2's "modal title" and the "UPL Confirmation Modal" section), for the owner (DIG-565's precedent); and `docs/security/data-protection.md`'s missing `PetitionAnswers`, `ScheduleIAnswers`, `IntentionAnswers`, `FinancialAffairsAnswers` and `PropertyAffairsAnswers`.
- The PR body also says that §6's doc list is met except `data-protection.md` (filed in Plane, P7) and `docs/REFERENCE_TABLES.md`, which covers dated tables only and has nothing about Review.
- The PR body carries P8's two notes and the rollout line: re-create the personas with `seed_demo_data --reset` after merge, and the owner's own intake needs the tick once (spec §6, §5.5).

<!-- prettier-ignore-end -->
