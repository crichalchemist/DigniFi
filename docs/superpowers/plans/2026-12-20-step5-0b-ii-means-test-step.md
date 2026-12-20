# Step 5-0b, PR 2: the Form 122A-2 Page Becomes the Means Test Step — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The Form 122A-2 page becomes wizard step 14, "Means test", before Review (now 15). Complete waits for its answers and then goes straight to `/forms`.

**Architecture:** The step follows PR 1's pattern. `useMeansTestStep` is built on `useEndpointStep` and carries the page's own rules. `MeansTestStep` is the page body without its route, lock or redirect. The wizard wires it in as a third endpoint step and gains two things for it: Continue may stay after a save, and Continue may move on with nothing to save. On the server, one function decides whether 122A-2 applies, without saving, so the stored calculation and Complete's new gate can't drift.

**Tech Stack:** Django 5.0 and DRF, React 19, TypeScript, Vite, vitest with MSW, Playwright.

**Spec:** `docs/superpowers/specs/2026-12-18-step5-0b-wizard-steps-design.md`. Read it whole. This plan covers §5.7's second PR. PR 1 is merged as 78e51af6, and its plan (`docs/superpowers/plans/2026-12-18-step5-0b-i-fee-and-exempt-property.md`) is the pattern this one follows. The acknowledgment is PR 3.

<!-- prettier-ignore-start -->

## Global Constraints

- Step keys and names, exact: `filing_fee` "Filing fee" (12), `exemptions` "Exempt property" (13), `means_test` "Means test" (14), `review` "Review & Results" (15). `WIZARD_STEP_COUNT` is 15.
- The questions' words don't change. The step keeps the page's heading, `FORM_122A2_TITLE`, as an `h3`. Headings inside it move down one level (`h2` to `h4`, the polish panel's `h3` to `h5`). The step shows no `UPL_WIZARD_DISCLAIMER` of its own, since the layout draws it.
- Information, never advice (`docs/UPL_COMPLIANCE.md`). A changed sentence keeps its counsel mark.
- Words, exact (spec §9, approved 2026-12-18):
  - New, `MEANS_STEP_NO_QUESTIONS`, `// DRAFT: counsel C-49`: "With the answers you have given, this step has no questions for you."
  - `MEANS_OUTCOME_ANSWER_PAGE`: "Its result can't be worked out until you answer the questions on the Means test step." `MEANS_OUTCOME_ANSWER_SIDEBAR` is deleted; the sidebar shows `MEANS_OUTCOME_ANSWER_PAGE` (Ruling P3).
  - `MEANS_PAGE_PHRASE`: 'the Means test step'.
  - `MEANS_STALE_ANSWERS`: "You answered the questions about your secured debts in {month}. If you've made payments since, check your answers on the Means test step."
  - `MEANS_PAGE_UPDATED`: "Your intake changed after this step opened. The step now shows your latest answers. Check them, then press Continue again."
  - `REVIEW_NEXT_PAGES` is deleted.
  - `MEANS_RESULT_CHANGED` keeps its words unless the owner rules otherwise (open question, see "After the tasks").
- Gaps never disable Continue on this step: its `gate` is always null, and `canSave` is true once the read is done (owner rule, spec §8.3; the page's test "a gap never disables Continue").
- No filer value, id or answer in a log or an error message.
- `src/pages/meansTest/` stays where it is: backend tests read its case files by path.
- Control names (`means_line_<n>`, `means_vehicle_*`, `means_spouse_*`, `means_debt_*`, `means_line_43*`; CLAUDE.md "The 122A-2 page") don't change. Neither does the `role="status"` result named "Income test".
- Synthetic data only. Never read an `.env` file. Never touch the `forms-step4b-ii` worktree or its containers, which hold real data, and run no E2E while that stack holds :8000 or :5173.
- Commits: `/opt/local/bin/git`, one plain command a call, no agent or co-author trailer. Never stage `.superpowers/` or `.claude/`.
- pre-commit can't build its environments here. Run `PRE_COMMIT_HOME=/Users/controlroom/.claude/jobs/034cfac6/tmp/pre-commit-home uvx pre-commit run --files <staged files>`, then commit with `--no-verify`.

**Running tests** (from the `step5-0b-ii` worktree, which has its own environments):

- Backend, in `backend/`: `DJANGO_SECRET_KEY=test-only FIELD_ENCRYPTION_KEY=U9HKckkKBeT8wag2jMcOx2Cez2M2jtvNG4qxSHuYcAo= .venv/bin/python -m pytest --ds=config.settings.test <path>`
- Frontend, in `frontend/`: `NO_COLOR=1 npx vitest run <path>`, `npx tsc -b` and `npx eslint src e2e`. Under fake timers, user-event hangs: see CLAUDE.md's last gotcha. The 2-second autosave is new on this screen.

## Rulings made while planning

- **P1 (stopped-on result).** The wizard holds, per session, the result the filer last stopped on (`meansStoppedOn`, a ref in `IntakeWizard`), outside the state a read replaces. The step's first read sets it when it is empty or names another session. Only a Continue that stops on a changed result updates it. A page reload starts over from the result on screen.
- **P2 (Continue in every view).** On every Continue press, in all three views: if the result differs from the stopped-on one, the result takes focus at once. Under applies true, an open gap (the browser's copy or the reply's) keeps the filer there showing the gap, and the stopped-on result stays as it was. Otherwise, a result that differs stops once with `MEANS_RESULT_CHANGED` and updates the stopped-on result. Only then does Continue move on. So a reply that changes whether the form applies changes the view in place and stops once, since its outcome changed. Cost if wrong: one extra press when the news is good.
- **P3 (sidebar sentence).** With §9's words, the sidebar's and the step's "can't be worked out" sentences are the same. One constant stays; `place` still keeps the sidebar off `MEANS_OUTCOME_ANSWER_DEBTS` (B34).
- **P4 (autosave).** Autosave runs whenever the form applies and the read is done. An amount box already hands the step null for a part-typed or refused figure, so autosave never sends a malformed amount. A part-typed box can briefly clear a stored figure until typing resumes, and that is accepted. `debts_answered_on` is stamped by autosaves of per-debt answers too; it is a month-level date of the filer's own edits.
- **P5 (polish).** An unapproved rewrite and the consent are the line 43 component's own, as on the page, and are dropped when the filer leaves the step; leaving also aborts an in-flight request. An unapproved rewrite never reaches a PUT, autosave included.
- **P6 (missing table key).** `MeansTableKeyMissing`, like a missing table, is never a gate. Generate keeps its 500.
- **P7 (Complete).** `handleComplete` keeps `calculateMeansTest()`, which stores the row the dashboard reads, and its failure path. It navigates to `/forms`.
- **P8 (sidebar).** On the Means test step the wizard passes no sidebar, so the layout draws one column there.

## Review Focus

1. **A result that an autosave changed, or one changed on Income after a Go Back, still stops the next gap-free Continue with `MEANS_RESULT_CHANGED`.** → Task 3 (hook), Task 5 (through the wizard).
2. **Opening the step on a completed intake sends nothing,** even after a debt, a vehicle or the result changed on the server, on Priya's shape of answers (spouse rows, circumstances, vehicle claims, per-debt answers). → Task 3.
3. **A filer below the median, under a Supp outcome, or whom DigniFi can't tell about yet, can press Continue and move on** with no save. → Task 5.
4. **Two overlapping saves of a new spouse vehicle that a loan names** leave one vehicle, still named by the loan, and the next visit sends nothing. → Task 3.
5. **Typing during an in-flight save survives its reply,** and is sent next. → Task 3.

## File Structure

| File | Responsibility |
|---|---|
| `backend/apps/eligibility/means_route.py` (new) | `means_route(session)`: the median comparison, the Supp route and the outcome, without saving |
| `backend/apps/intake/means_gaps.py` (new) | `means_test_step_gaps(session)`: step 14's gates for Complete |
| `backend/apps/intake/migrations/0060_shift_current_step_for_means_test.py` (new) | Review moves from 14 to 15 |
| `frontend/src/hooks/useMeansTestStep.ts` (new) | The step's state, body, saves, refusals and the Continue verdict |
| `frontend/src/components/wizard/steps/MeansTestStep.tsx` (new) | What the step shows, in its three views |
| `frontend/src/pages/meansTest/limits.ts` (new) | `MAX_LIST_ROWS`, which `test_means_test_copy.py` reads |
| `frontend/src/components/routing/MeansTestRedirect.tsx` (new) | `/means-test` to the step, keeping `#line-43` |
| `frontend/src/pages/MeansTestPage.tsx` and its four test files | Deleted in Task 6 |

---

### Task 1: One function decides whether 122A-2 applies, and the server lists the step's gaps

No behavior changes in this task. Nothing is spliced into `completion_gaps` yet.

**Files:**
- Create: `backend/apps/eligibility/means_route.py`, `backend/apps/intake/means_gaps.py`
- Modify: `backend/apps/eligibility/models.py` (`MeansTest.calculate` calls `means_route`)
- Test: `backend/apps/eligibility/tests/test_means_route.py`, `backend/apps/intake/tests/test_means_gaps.py`

**Interfaces:**
- Produces: `means_route(session, district) -> MeansRoute`, a frozen dataclass `MeansRoute(cmi: Decimal, spouse_cmi: Decimal | None, family_size: int, median_income_threshold: Decimal, above_median: bool, outcome: str, details: dict)`. It raises what `calculate` raises today: the Income step's `IncomeStepGap`, `NoTableInForce` for the median, and `MeansTableKeyMissing`.
- Produces: `means_test_step_gaps(session) -> list[Gap]`, each a `Gap(message, "means_test", Gap.GATE)`.

- [ ] **Step 1: Write the failing tests.**
  - `test_calculate_and_means_route_agree`: for each of below median, `not_consumer`, `veteran_exemption`, `military_exclusion`, open on debts (`cannot_work_out` with `open_on`), no 122A-2 table, and above median with answers, `MeansTest.calculate()`'s stored outcome and details equal `means_route(...)`'s.
  - `test_means_route_writes_nothing_and_caches_nothing`: `MeansTest.objects.count()` is unchanged, and `getattr(session, "means_test", None)` is still None afterwards.
  - `test_gaps_list_every_open_question_of_a_filer_above_the_median`: equal to `means_test_gaps(read_inputs(s), tables, page_answers(s))`, in order, each with step `means_test` and kind `gate`.
  - `test_no_gap_below_the_median_or_under_a_supp_outcome_or_open_on_debts`, `test_no_gap_while_the_income_step_has_one`, `test_no_gap_for_a_missing_median_or_122a2_table_or_table_key`, `test_form_122a2_line_missing_is_never_a_gate`.
  - `test_the_gate_agrees_with_the_page`: over the same cases, `bool(means_test_step_gaps(s))` equals `page["applies"] is True and page["open_on"] is None and page["gap"] is not None`, and the first gate's message is `page["gap"]` (`page = means_page(s)`, read after the gaps).
  - `test_the_gates_write_nothing`: no write query (`CaptureQueriesContext`, as `test_completion_gaps.py:426`), no `MeansTest` row, no cached `session.means_test`.
- [ ] **Step 2: Run them; expect import errors.**
- [ ] **Step 3: Implement.** Move the middle of `MeansTest.calculate` into `means_route`; `calculate` assigns the instance's fields from it, so the stored path and the gate share one body. `means_test_step_gaps` returns `[]` for an Income step gap, no `income_info` or `district`, a missing table or table key, below the median, a Supp outcome or `open_on == "debts"`; otherwise it returns the gaps of `means_test_gaps`. Import `Gap` inside the function, as `fee_gaps.py` does.
- [ ] **Step 4: Run** the two new files and `apps/eligibility/tests` whole; expect PASS.
- [ ] **Step 5: Commit** `feat: one function decides whether Form 122A-2 applies, and the server lists step 14's gaps (DIG-623)`.

### Task 2: A means-test save reopens a completed intake

**Files:**
- Modify: `backend/apps/intake/means_page.py` (`save_means_answers` and the module docstring), `backend/apps/intake/views.py` (`means_test` docstring), `backend/apps/intake/models.py` (`reopen`'s docstring)
- Test: `backend/apps/intake/tests/test_means_test_api.py`, `test_session_lock.py`, `backend/apps/forms/tests/test_means_hold.py` and any other test that PUTs `means-test/` and then expects `completed`

**Interfaces:** none new.

- [ ] **Step 1: Read `means_page.py:345-469` whole first.** Then turn `test_a_save_never_reopens_a_completed_intake` around: a save carrying an answer, even one equal to what is stored, leaves the intake `in_progress`. Add `test_an_empty_or_refused_save_reopens_nothing` (`{}`, and a body naming a debt that isn't counted). `test_polish.py:652` stays as it is.
- [ ] **Step 2: Add the lock row:** in `test_session_lock.py`, a means-test PUT on a session that starts completed, so the reopen writes under the lock (`postgres`, the pattern of PR 1's fee and exemption rows).
- [ ] **Step 3: Run; expect the turned test to FAIL.**
- [ ] **Step 4: Implement** `session.reopen()` under the lock, after every check has passed and before the writes, when `data` holds any key.
- [ ] **Step 5: Repair the tests that PUT on a completed intake and then generate.** Give `test_means_hold.py` a helper that completes the intake again after each PUT (grep `means-test/` across `backend/apps/*/tests`). Fix the comments at `test_api_readback.py:342` and `test_means_hold.py:1582`.
- [ ] **Step 6: Run** `apps/intake/tests/test_means_test_api.py`, `apps/forms/tests/test_means_hold.py`, `apps/intake/tests/test_polish.py` and the lock file; expect PASS (the lock rows skip without Postgres).
- [ ] **Step 7: Commit** `feat: a means-test save reopens a completed intake (DIG-623)`.

### Task 3: The Means test step's hook

**Files:**
- Create: `frontend/src/hooks/useMeansTestStep.ts`, `frontend/src/pages/meansTest/limits.ts`
- Modify: `frontend/src/api/client.ts` (`meansTest.put` through `apiFetchOnce`), `frontend/src/pages/MeansTestPage.tsx` (imports `MAX_LIST_ROWS` from `limits.ts`), `backend/apps/intake/tests/test_means_test_copy.py` (reads `limits.ts`)
- Test: `frontend/src/hooks/__tests__/useMeansTestStep.test.ts`

**Interfaces:**
- Consumes: `useEndpointStep` (its `beginSave`, `edit`, `patch`, `refresh`), and from `pages/meansTest/pageState.ts`: `fromReply`, `toPutBody`, `withSentRefs`, `adoptRefs`, `withLatestIntake`, `withGoneSpouseVehiclesAsNew`, `aboveLine43`, `gapStateOf`; `firstMeansGap`.
- Produces: `type MeansTestBody = { means_test: MeansTestUpdate }`; `type MeansStoppedOn = { sessionId: number; outcome: string | null }`; `useMeansTestStep(sessionId: number | undefined, shown: boolean, stoppedOn: MutableRefObject<MeansStoppedOn | null>): EndpointStep<MeansTestBody> & { view: MeansStepView; movesOnWithoutSave: boolean; mayLeave: () => boolean }`. `view` carries what the component needs: `page`, `state`, `edit`, `fieldErrors`, `clearFieldError`, `setFieldError`, `notice` (`'changed' | 'updated' | null`), `saveFailed`, `savedAbove`, `resultFocus` (a counter the component focuses on), `nextKey`.

Rules the hook keeps. Each needs a test.

- `body` is `{means_test: toPutBody(withSentRefs(page, state))}` while `page.applies === true` and the read is done, and null otherwise. `movesOnWithoutSave` is `page.applies !== true` once the read is done. `canSave` is true once the read is done, and `gate` is always null.
- `fromReply` then `bodyOf` must give the same JSON on the next render, so opening the step sends nothing.
- `refresh(held, reply)` (a read over unsaved typing) is `withGoneSpouseVehiclesAsNew(withLatestIntake(held.state, reply), reply, nextKey)`, plus the reply's server parts on `page`: `applies`, `applies_gap`, `married_together`, `debts`, `vehicles`, `amounts_owed_loans`, `debt_lines`, `information`, `outcome`, `family_size`, `tables_gap`, `open_on`, `gap`, `debts_answered_on`.
- A save takes `beginSave()`. The landed copy is `bodyOf` of `withLatestIntake(adoptRefs(sent, sent, reply), reply)`, which is what the server now holds. Held state becomes `withLatestIntake(adoptRefs(current, sent, reply), reply)`, so typing done during the save stays and is sent next. Only the newest save adopts ids, the server parts or the outcome; an older reply changes nothing.
- A refusal is placed as the page places it (`readRefusal`). A 400 naming a row that has gone reads the GET again, merges it as `refresh` does, and sets `notice` to `'updated'`. Any other failure sets `saveFailed`. Every failure rethrows.
- `savedAbove` is `aboveLine43` of the state as last loaded or landed.
- The stopped-on result follows P1. `mayLeave()` follows P2, reading the latest reply and state from refs that `save` updates before it resolves. A press that finds a changed result bumps `resultFocus`; an autosave never does.

- [ ] **Step 1: Write the failing tests** with MSW and the real `useAutoSave`, each named for the rule it pins:
  - `opening the step on Priya's completed intake sends no PUT`, also after the GET's debts and outcome changed.
  - `nothing is sent before the read lands or after it fails`.
  - `typing during an in-flight save is kept and sent next`.
  - `an older reply that lands last adopts nothing`.
  - `two overlapping saves of a new spouse vehicle named by a loan leave one vehicle and the loan names it` (a delayed first reply, then the next visit sends nothing).
  - `a gone-row refusal reads the step again and keeps the typing`.
  - `mayLeave stays on a gap, stops once on a changed result, then goes`.
  - `a result an autosave changed still stops the next Continue`.
  - `the stopped-on result survives hiding and showing the step`.
  - `no PUT in the not-applies and can't-tell views`.
  - `an unapproved rewrite never reaches a PUT` (the rewrite is the component's; assert on the PUT bodies after a polish reply).
- [ ] **Step 2: Run; expect FAIL** (no such module).
- [ ] **Step 3: Implement** the hook, switch `meansTest.put` to `apiFetchOnce`, and move `MAX_LIST_ROWS` to `limits.ts`.
- [ ] **Step 4: Run** the hook's tests, the four `MeansTestPage*.test.tsx` files and `backend/apps/intake/tests/test_means_test_copy.py`; expect PASS.
- [ ] **Step 5: Commit** `feat: the Means test step's hook (DIG-623)`.

### Task 4: The Means test step's component

**Files:**
- Create: `frontend/src/components/wizard/steps/MeansTestStep.tsx`, `frontend/src/constants/copy.ts` (`MEANS_STEP_NO_QUESTIONS`, `MEANS_PAGE_UPDATED`'s new words)
- Modify: `frontend/src/pages/meansTest/MeansResult.tsx` (the Amounts Owed phrase becomes a button through `onGoToStep`; heading levels), `DebtQuestions.tsx`, `SpouseBlock.tsx`, `Polish.tsx` (heading levels), `frontend/src/test/endpointStepHarness.tsx` (a `mayLeave` and a `movesOnWithoutSave`, used only when the step has them, and the stopped-on ref), `frontend/src/test/upl-means-test-copy.test.ts`
- Test: `frontend/src/components/wizard/steps/__tests__/MeansTestStep.test.tsx`, `.debts.test.tsx`, `.line43.test.tsx`, `.polish.test.tsx`; `frontend/src/test/accessibility.test.tsx`

**Interfaces:**
- Consumes: Task 3's hook.
- Produces: `MeansTestStep({ step, onGoToStep, focusLine43, onLine43Focused }: { step: ReturnType<typeof useMeansTestStep>; onGoToStep: (key: string) => void; focusLine43: boolean; onLine43Focused: () => void })`.

The three views, under `<div className="wizard-endpoint-step means-test-page">` and `<h3>{FORM_122A2_TITLE}</h3>`:

- **Loading:** `LOADING_YOUR_INFORMATION`, as on the Exempt property step.
- **Read failed:** `MEANS_PAGE_READ_FAILED` with Try again (`step.retry`).
- **Applies false:** the result in `meansOutcomeSentences(..., 'dashboard')`, then `MEANS_STEP_NO_QUESTIONS`.
- **Applies null:** the page's `applies_gap` region.
- **Applies true:** the page's body with no `fieldset disabled`, no disabled Continue, and the status region giving `changed`, `updated`, then the gap, as the page does.

`focusLine43` brings line 43's legend into view once, after the read is done with applies true, then calls `onLine43Focused`.

- [ ] **Step 1: Copy the four page test files** to the step's test files with a helper layer that keeps their `renderPage`, `serve`, `ready`, `gapRegion` and `pressContinue` names over the harness. Leave the old files alone; Task 6 deletes them. Change only what the step changes:
  - "goes on to the forms dashboard" becomes "moved on";
  - applies false shows `MEANS_STEP_NO_QUESTIONS` and the result, not a redirect;
  - the heading is an `h3`;
  - `#line-43` comes through `focusLine43`;
  - the Amounts Owed phrase calls `onGoToStep('debts')`.
- [ ] **Step 2: Add tests:**
  - `typing kept across hide and show`;
  - `no control is disabled while a save is on its way`;
  - `a reply that stops applying changes the view in place and keeps the typing, and the next Continue moves on`;
  - `the rebuttal figure follows the landed copy`.
  - Re-point the seven means-test cases in `accessibility.test.tsx` to the step through the harness.
- [ ] **Step 3: Run; expect FAIL** (no component).
- [ ] **Step 4: Implement** the component and the words.
- [ ] **Step 5: Run** the step's tests, `accessibility.test.tsx`, `upl-means-test-copy.test.ts`, `src/pages/meansTest` and the old page tests; expect PASS.
- [ ] **Step 6: Commit** `feat: the Means test step (DIG-623)`.

### Task 5: Step 14 joins the wizard, and Complete waits for it

**Files:**
- Modify: `frontend/src/constants/wizardSteps.ts`, `frontend/src/pages/IntakeWizard.tsx`, `frontend/src/styles/global.css` (`.wizard-progress` `max-width: 1465px`; breakpoint `max-width: 1529px`; their comments), `frontend/src/test/progress-row.test.ts` (fifteen), `frontend/src/components/wizard/steps/ReviewStep.tsx` (no `REVIEW_NEXT_PAGES`), `copy.ts`, `backend/apps/intake/completion.py` (`WIZARD_STEP_COUNT = 15`; splice `means_test_step_gaps` after `exemption_step_gaps`, inside the not-completed block)
- Create: `backend/apps/intake/migrations/0060_shift_current_step_for_means_test.py` (forward 14 to 15; reverse 14 and 15 to 14)
- Test: `IntakeWizard.test.tsx`, `ReviewStep.test.tsx`, `upl-review-copy.test.ts`, `upl-frame-copy.test.ts`, `test_completion.py` (15 accepted, 16 refused), `test_completion_gaps.py` (order, the completed-intake set, `test_update_step_bound_follows_the_wizards_step_count` patched to 16), `test_data_migrations.py` (the 0060 pair, on the 0059 model), `test_review_gaps.py`

**Interfaces:**
- Consumes: Tasks 1, 3 and 4.
- Produces: `/intake?step=means_test` works. The wizard reads `location.hash` once at mount, beside `?step=`, and keeps it in a ref; `focusLine43` is true while that hash is `#line-43` and not yet used.

Wizard rules:

- `meansTestStep` is the third `ownStep`. `saveCurrentStepData` routes a body with a `means_test` key to `meansTestStep.save`.
- `ownStepReady` additionally accepts `meansTestStep.movesOnWithoutSave` in place of a body. `useAutoSave`'s `enabled` still requires a body.
- `handleNext` on this step:
  - with `movesOnWithoutSave`, no save;
  - otherwise `saveNow()`, which must succeed;
  - then `meansTestStep.mayLeave()` must be true;
  - then the usual `update_step`.
- `sidebar` is undefined on this step (P8).
- `onGoToStep` moves the wizard as on the Filing fee step.
- `handleComplete` navigates to `/forms` (P7).
- `IntakeWizard.test.tsx` serves a not-applies means page by default (its `beforeEach`), so every walk from Exempt property presses Continue once more on "Means test". Fixtures resting on Review use step 15.

- [ ] **Step 1: Write the failing tests:**
  - `a below-median filer moves on from Means test with no PUT`;
  - `a can't-tell filer moves on with no PUT`;
  - `a gap keeps the filer on Means test after the save`;
  - `a result changed on Income after a Go Back stops the next Continue on Means test`;
  - `the sidebar is hidden on Means test only`;
  - `#line-43 in a step link focuses line 43 once`;
  - `Complete goes to the forms dashboard`;
  - `opening Means test on a completed intake sends nothing`;
  - `Complete refuses a missing 122A-2 answer by step means_test, and a completed intake lists no means_test gate`;
  - `/gaps/ leaves the MeansTest table untouched`;
  - `on a completed intake a new median table that puts the filer above it refuses only the 122A pair` (Generate All: Form 122A-1 and 122A-2 in `errors` with `step: "means_test"`, every other form generated; spec §5.8).
  - Add the 0060 migration pair. Update the backend step-count, order and completed-intake tests.
- [ ] **Step 2: Run; expect FAIL.**
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `IntakeWizard.test.tsx`, `ReviewStep.test.tsx`, `progress-row.test.ts`, the copy tests, and in the backend `test_completion.py`, `test_completion_gaps.py`, `test_data_migrations.py`, `test_review_gaps.py` and `test_means_gaps.py`; expect PASS.
- [ ] **Step 5: Commit** `feat: step 14, Means test, joins the wizard, and Complete waits for it (DIG-623)`.

### Task 6: The page goes, and every link names the step

**Files:**
- Create: `frontend/src/components/routing/MeansTestRedirect.tsx`: `<Navigate to={'/intake?step=means_test' + hash} replace />`, keeping `#line-43`.
- Modify:
  - `frontend/src/App.tsx` (the `/means-test` route renders `MeansTestRedirect`);
  - `frontend/src/pages/FormDashboard.tsx`: no `/means-test` in `PAGE_LINK_LABELS`; `answerPathOf` gives `/intake?step=means_test`; the stale notice uses `fixLink({ step: 'means_test' })`; the phrase link goes to `/intake?step=means_test` and the line 43 link to `/intake?step=means_test#line-43`;
  - `frontend/src/utils/meansOutcome.ts` (P3);
  - `copy.ts` (§9's remaining words);
  - `backend/apps/forms/registry.py:273` (`step="means_test"`, and the `PreconditionMissing` docstring's example);
  - `backend/apps/forms/services/fill_resolver.py:681` (`{"step": "means_test"}`).
- Delete: `frontend/src/pages/MeansTestPage.tsx`, `MeansTestPage.test.tsx`, `.debts.test.tsx`, `.line43.test.tsx`, `.polish.test.tsx`, `meansTestPageHelpers.tsx`.
- Test:
  - `App.test.tsx`: an Old-links row for `/means-test`, and `/means-test#line-43` keeps its hash.
  - `no-dead-links.test.ts`: read `MeansTestRedirect` as a redirect; point each sentinel at a literal that still exists, and change the six-destination set.
  - `backend/apps/forms/tests/test_rule_fixes.py`: read the redirect component the same way.
  - `FormDashboard.test.tsx`, `FormCard.test.tsx`, `meansOutcome.test.ts`, `MeansTestPreview.test.tsx`, `upl-means-test-copy.test.ts`.
  - The backend `"/means-test"` literals: `test_means_hold.py`, `test_check.py:255`, `test_fill_resolver.py:530`, `test_form_views.py:1533,1543`, `test_means_mark_filed.py:195`, `test_part_fixes.py:97`, `test_printed_page.py:140`.

**Interfaces:** none new.

- [ ] **Step 1: Change the tests first.** Each refusal now carries `step: "means_test"` and no `page`, and each link goes to the step. Run them; expect FAIL.
- [ ] **Step 2: Implement and delete.**
- [ ] **Step 3: Run** the full frontend suite and `backend/apps/forms/tests`; expect PASS. A grep for `'/means-test'` in `frontend/src` finds only the redirect route.
- [ ] **Step 4: Commit** `feat: the Form 122A-2 page goes, and every link names the Means test step (DIG-623)`.

### Task 7: The journeys and the docs

**Files:**
- Modify:
  - `frontend/e2e/pages/means-test.page.ts`: `waitForLoad` waits for `.step-title` "Means test", the `h3` and line 43's box; a new `noQuestions()` asserts `MEANS_STEP_NO_QUESTIONS`; `continue()` presses Continue and stays.
  - `frontend/e2e/pages/wizard.page.ts`: `completeIntake()` loses its parameter and always waits for `**/forms`.
  - The seven persona and eviction journeys.
- Modify the docs: `CLAUDE.md` (every passage the survey lists: "The 122A-2 page", "Forms need a completed intake", "The wizard's endpoint steps", "Autosave sends only real edits", the step numbers, the progress row's numbers, the file map), `README.md`, the six persona briefs, `docs/REFERENCE_TABLES.md:53`, `docs/security/data-protection.md:52`.

The journeys:
- **Priya:** answers on step 14, and her first Continue stays with `MEANS_RESULT_CHANGED`. The second moves to Review, then `fillReview` and Complete.
- **Andrés:** his h1 watcher becomes `meansTest.noQuestions()`.
- **The other five:** press Continue once on step 14.

- [ ] **Step 1: Update the journeys and page objects.** Run tsc and eslint on `e2e`. Local E2E is not run (the real-data stack holds the ports); CI runs it.
- [ ] **Step 2: Update the docs**, checking every claim against the code as built (PR 1's journal: provenance written from the design was wrong).
- [ ] **Step 3: Commit** `docs: the Means test step in the journeys, CLAUDE.md, README and briefs (DIG-623)`.

## After the tasks

- Full backend and frontend suites, then the whole-branch reviews: Claude's lenses, and Antigravity on a file with no `.env` content.
- Open the draft PR into `develop` with every ruling and the owner's open question listed.
- **Open owner question:** `MEANS_RESULT_CHANGED` says "It is at the top of the page." On the step, the progress row and headings sit above the result. The words stay until the owner rules.

<!-- prettier-ignore-end -->
