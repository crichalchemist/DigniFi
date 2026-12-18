# Step 5-0b, PR 1: Filing Fee and Exempt Property Become Wizard Steps — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The filing-fee and exemptions pages become wizard steps 12 and 13, before Review (now 14), and Complete waits for their answers.

**Architecture:** One small hook, `useEndpointStep`, owns what is new about these steps: they read their own endpoint each time they are shown and must never lose typing or send unread data. Each step has a hook built on it and a controlled component; the wizard feeds their body, key and save into the `useAutoSave` it already has. On the server, the forms' own checks become functions that return every gap, read by both the form's `requires` and `completion_gaps`.

**Tech Stack:** Django 5.0 and DRF, React 19, TypeScript, Vite, vitest with MSW, Playwright.

**Spec:** `docs/superpowers/specs/2026-12-18-step5-0b-wizard-steps-design.md`. Read it whole. This plan covers §5.7's first PR. The means test step and the acknowledgment get their own plans.

<!-- prettier-ignore-start -->

## Global Constraints

- Step keys and names, exact: `filing_fee` "Filing fee" (12), `exemptions` "Exempt property" (13), `review` "Review & Results" (14). `WIZARD_STEP_COUNT` is 14.
- The questions' words don't change. The steps keep their headings, `FILING_FEE_TITLE` and `EXEMPTIONS_TITLE`.
- Information, never advice (`docs/UPL_COMPLIANCE.md`). A changed sentence keeps its counsel mark, and the server and browser copies change together.
- No filer value, id or answer in a log or an error message.
- `/means-test` stays exactly as it is in this PR: page, route, links, `page=` refusals, and a save that doesn't reopen.
- `src/pages/filingFee/` and `src/pages/exemptions/` stay where they are. Backend tests and `e2e/fixtures/fillDate.ts` read files there by path.
- Control names (`payment_choice`, `installment_<i>_*`, `exemptions_line_1`, `claim_<i>_*`, `exemptions_funds_available`) don't change.
- Synthetic data only. Never read an `.env` file. Never touch the `forms-step4b-ii` worktree or its containers, which hold real data, and run no E2E while that stack holds :8000 or :5173.
- Commits: `/opt/local/bin/git`, one plain command a call, no agent or co-author trailer. Never stage `.superpowers/`, `.claude/` or the `node_modules` symlink.
- pre-commit can't build its environments here. Run `PRE_COMMIT_HOME=/Users/controlroom/.claude/jobs/034cfac6/tmp/pre-commit-home uvx pre-commit run --files <staged files>`, then commit with `--no-verify`.

**Running tests** (from the step5-0b worktree):

- Backend, in `backend/`: `mkdir -p logs`, then `DJANGO_SECRET_KEY=test-only FIELD_ENCRYPTION_KEY=U9HKckkKBeT8wag2jMcOx2Cez2M2jtvNG4qxSHuYcAo= ../../step5-0a/backend/.venv/bin/python -m pytest --ds=config.settings.test <path>`
- Frontend, in `frontend/`: once, `ln -s ../../step5-0a/frontend/node_modules node_modules`; then `npx vitest run <path>`, `npx tsc --noEmit -p tsconfig.app.json` and `npx eslint src e2e`.
- The `step5-0a` worktree lends both environments, so it must not be deleted before this PR merges.

## Review Focus

1. **A filer leaves a step with a half-typed payment schedule (which can't be saved), then comes back.** The typing is still there. → Task 2, and Task 5 through the wizard.
2. **The step's read is slow and the filer comes back to a step they had been typing on.** The late read never replaces the typing, and the property list and fee still refresh. → Task 2.
3. **A filer removes a property on Assets that a claim names, then opens Exempt property.** The claim shows its "no longer on your property list" reason, isn't deleted, and isn't resent by the visit. → Task 4.
4. **A filer marked Form 103A filed, its dates have passed, and they change something else and press Complete again.** Complete doesn't ask for new dates. → Task 7.
5. **An intake completed before this ships, with no fee choice or exemption answers.** Its other forms still generate, and the affected cards name the step. → Task 7.

## File Structure

| File | Responsibility |
|---|---|
| `backend/apps/intake/fee_gaps.py` (new) | Every gap the fee and exemption steps leave: the 103B and schedule lists, and the two step lists Complete reads |
| `backend/apps/intake/migrations/0058_shift_current_step_for_fee_and_exemptions.py` (new) | Review moves from 12 to 14 |
| `frontend/src/hooks/useEndpointStep.ts` (new) | Read on show, unsaved typing, newest save, the autosave key |
| `frontend/src/hooks/useFilingFeeStep.ts`, `useExemptionsStep.ts` (new) | Each step's state, body, save and refusals |
| `frontend/src/components/wizard/steps/FilingFeeStep.tsx`, `ExemptionsStep.tsx` (new) | What each step shows |
| `frontend/src/test/endpointStepHarness.tsx` (new) | A step's hook and component with the real `useAutoSave`, wired as the wizard wires them |
| `frontend/src/pages/FilingFeePage.tsx`, `ExemptionsPage.tsx` and their tests | Deleted in Task 6 |

---

### Task 1: The server lists every fee gap, not only the first

No behavior changes in this task.

**Files:**
- Create: `backend/apps/intake/fee_gaps.py`, `backend/apps/intake/tests/test_fee_gaps.py`
- Modify: `backend/apps/forms/registry.py:85-104, 201-321`

**Interfaces:**
- Produces:
  - `waiver_gaps(fee: FilingFee | None) -> list[str]`: Form 103B's lines 4, 5, 7, 9, 17, 18, 19 in the form's order.
  - `installment_gaps(fee: FilingFee | None, today: date) -> list[str]`: Form 103A's schedule. As today, the row gaps come back alone when there are any, and the fee is read only when there are none. That read's `NoFilingFee` goes through to the caller.
  - The 14 `WAIVER_GAP_*` constants, moved here with their `# DRAFT: counsel C-38` marks and imported back by `registry.py`, plus `FEE_CHOICE_GAP = "Choose how you will pay the filing fee."`

- [ ] **Step 1: Write the failing tests**

```python
def test_every_unanswered_103b_line_is_listed_in_the_forms_order():
    gaps = waiver_gaps(None)
    assert len(gaps) == 7  # lines 4, 5, 7, 9, 17, 18, 19
    assert gaps[-3:] == [WAIVER_GAP_L17, WAIVER_GAP_L18, WAIVER_GAP_L19]

def test_a_yes_lists_everything_it_asks_for(session):
    fee = FilingFee(session=session, paid_anyone_answer="yes")
    assert waiver_gaps(fee)[4:7] == [WAIVER_GAP_L17_WHOM, WAIVER_GAP_L17_AMOUNT, WAIVER_GAP_L18]

def test_no_schedule_is_one_gap(session):
    fee = answer_installments(session, [])
    assert installment_gaps(fee, fill_date()) == [FORM_103A_NO_SCHEDULE]

def test_each_payment_with_a_gap_is_listed(session):
    fee = answer_installments(session, [{"amount": ""}, {"amount": "0", "on": ""}])
    assert installment_gaps(fee, fill_date()) == [
        FEE_ROW_AMOUNT_MISSING.format(n=1), FEE_ROW_AMOUNT_ZERO.format(n=2)]

def test_row_gaps_are_listed_with_no_fee_in_force(session):
    FilingFeeSchedule.objects.all().delete()
    assert installment_gaps(answer_installments(session, [{"amount": ""}]), fill_date()) == [
        FEE_ROW_AMOUNT_MISSING.format(n=1)]

def test_a_whole_schedule_has_no_gap(session, filing_fee_2023):
    assert installment_gaps(answer_installments(session), fill_date()) == []
```

- [ ] **Step 2: Run them.** `pytest apps/intake/tests/test_fee_gaps.py`. Expected: FAIL, no module `fee_gaps`.
- [ ] **Step 3: Write `fee_gaps.py`.** Move the checks as they stand, appending where they raised. Under a Yes, a line can have up to three gaps (whom, the Someone else name, the amount); line 19 up to five.
- [ ] **Step 4: Make `_needs_fee_waiver_answers` and `_needs_installments` raise the first of these lists**, with `page="/filing-fee"` as now.
- [ ] **Step 5: Run** `pytest apps/intake/tests/test_fee_gaps.py apps/intake/tests/test_fee_sentences.py apps/intake/tests/test_fee_copy.py apps/forms/tests/test_filing_fee_forms.py apps/forms/tests/test_form_103a_prints.py apps/forms/tests/test_form_103b_payment_lines.py apps/forms/tests/test_rule_fixes.py`. Expected: PASS, with no edit to an existing assertion. A test that counts the C-38 marks in `registry.py` reads them from `fee_gaps.py` instead.
- [ ] **Step 6: Commit** `refactor: list every Form 103A and 103B gap in one place (DIG-623)`

---

### Task 2: A step that reads its own endpoint

The timing rules are the riskiest part of this PR, so they are built and reviewed alone, before anything stands on them.

**Files:**
- Create: `frontend/src/hooks/useEndpointStep.ts`
- Test: `frontend/src/hooks/__tests__/useEndpointStep.test.ts`

**Interfaces:**
- Produces:

```ts
// useEndpointStep.ts
export type StepRead = 'pending' | 'done' | 'failed';
/** What the wizard needs from a step whose answers have an endpoint of their own */
export interface EndpointStep<Body> {
  read: StepRead;
  retry: () => void;
  saveKey: string;          // useAutoSave's dataKey
  body: Body | null;        // null: nothing to send
  canSave: boolean;         // false while a box holds what the server would refuse
  gate: string | null;      // what Continue waits for beyond canSave
  save: (body: Body) => Promise<Body | void>; // rethrows a failure, after placing its reasons
}
export function useEndpointStep<Reply, State, Body>(options: {
  name: string;
  sessionId: number | undefined;
  shown: boolean;
  get: (sessionId: number) => Promise<Reply>;
  fromReply: (reply: Reply) => State;
  refresh: (held: State, reply: Reply) => State;
  bodyOf: (state: State) => Body | null;
}): {
  read: StepRead;
  retry: () => void;
  saveKey: string;
  state: State | null;
  body: Body | null;
  edit: (change: (current: State) => State) => void;   // the filer changed an answer
  patch: (change: (current: State) => State) => void;  // ids and the server's parts: no edit
  beginSave: () => { isNewest: () => boolean; landed: (copy: Body) => void; failed: () => void };
};
```

`useEndpointStep`'s rules. The signatures don't decide these:

- A read starts each time `shown` turns true, and on `retry`. Leaving the step cancels it.
- **Unsaved typing** means the body, as JSON, differs from the last copy loaded or landed, or a save is in flight. `landed` takes the copy the server now holds (ids included) and keeps it only if its save is still the newest. Counting edits instead would stick: `useAutoSave` skips a body equal to its saved copy, so an answer changed and changed back, or an empty claim row, would never be marked as saved.
- A read **replaces** the state, through `fromReply`, only if there was no unsaved typing when it started, and no edit and no save has happened since. Otherwise it goes through `refresh`. A save still in flight when the read starts counts as unsaved, so a read that raced it never brings back the older answers.
- `read` is `pending` from the moment the step is shown until the read lands, except when there is unsaved typing, which shows at once. This holds on the first render of the visit (adjust the state during render, not in an effect), or Continue could send the last visit's answers.
- A failed read is `failed` and sends nothing. With unsaved typing it leaves `read` at `done` instead, so the typing stays on screen and still saves. So whenever `read` isn't `done`, there is nothing to lose by leaving.
- `saveKey` is `<name>:<n>`, where `n` goes up each time a read replaces the state, so the replaced state counts as loaded and not as an edit. It is `<name>:pending` while `state` is null.

- [ ] **Step 1: Write `useEndpointStep`'s failing tests**, with a hand-resolved `get`:
  - `sends nothing and shows no answers until the first read lands`: `read` is `pending`, `state` null, `saveKey` `fee:pending`.
  - `a clean return reads again and counts as loaded`: second show gives `pending`, then the new state and a new `saveKey`.
  - `typing not yet saved survives leaving and coming back`: edit, hide, show; `read` is `done` at once; the read lands; the edit is there, the server's parts are new, `saveKey` is unchanged.
  - `a read that started before an edit never replaces it`
  - `a read that raced a save in flight never brings the older answers back`: begin a save, hide, show, land the save, then land a read holding the old answers. The edit stands.
  - `only the newest save marks typing as saved`
  - `an answer changed and changed back is not unsaved typing`: the next visit reads and replaces.
  - `the first render of a second visit is already pending`
  - `a failed read offers retry; with unsaved typing it leaves the step usable`
- [ ] **Step 2: Run** `npx vitest run src/hooks/__tests__/useEndpointStep.test.ts`. Expected: FAIL, no module.
- [ ] **Step 3: Implement `useEndpointStep`.** Run again. Expected: PASS.
- [ ] **Step 4: Run** `npx tsc --noEmit -p tsconfig.app.json` and `npx eslint src`. Expected: clean.
- [ ] **Step 5: Commit** `feat: a hook for steps that read their own endpoint (DIG-623)`

---

### Task 3: The Filing fee step

Built and tested on its own here. The wizard shows it in Task 5.

**Files:**
- Create: `frontend/src/hooks/useFilingFeeStep.ts`, `frontend/src/components/wizard/steps/FilingFeeStep.tsx`, `frontend/src/test/endpointStepHarness.tsx`
- Test: `frontend/src/components/wizard/steps/__tests__/FilingFeeStep.test.tsx`

**Interfaces:**
- Consumes: `useEndpointStep`, `EndpointStep` (Task 2).
- Produces `renderEndpointStep` (Step 1) and:

```ts
// useFilingFeeStep.ts. FilingFeeAnswers is the page's own `Answers` type, exported from here
export interface FilingFeeBody { filing_fee: Partial<FilingFeeAnswers>; keys: string[] }
export function useFilingFeeStep(sessionId: number | undefined, shown: boolean):
  EndpointStep<FilingFeeBody> & { view: FilingFeeView };

// FilingFeeStep.tsx
export function FilingFeeStep(props: {
  step: ReturnType<typeof useFilingFeeStep>;
  onGoToStep: (key: string) => void;
}): JSX.Element;
```

The Filing fee step's rules:

- Body, held rows, refusals, `filedAndUnchanged` and server gaps move over from `FilingFeePage.tsx:212-324` unchanged. `keys` carries `sentInstallments`'s row keys, so a 400's reasons find their rows.
- A save that a newer one has overtaken writes nothing from its failure either: no gaps, amount errors or message. Task 4's save follows the same rule. Changing a row also clears `serverGaps.total`, since under autosave a held row would otherwise keep a stale total beside its own reason.
- `body` is null while no choice is made. `gate` is then `FEE_CHOICE_MISSING`, shown in an always-mounted `role="status"`. `canSave` is `!held(answers)`.
- `refresh` keeps `answers`, `rows` and `loadedRows`, and takes `information`, `information_gap`, `fee`, `fill_date` and `form_103a_filed`. So does a save's reply, when it is the newest.
- The component has no `<main>`, `h1`, Continue or wizard disclaimer, since the layout draws them. `FILING_FEE_TITLE` is an `h3`, and the `h2`s in `InstallmentRows.tsx:119` and `PaymentLines.tsx:232` become `h4`. The Income step link becomes a button, `Go to Income`, calling `onGoToStep('income_info')`.
- A held schedule or amount marks its reason element `tabIndex={-1}` and `data-hold-reason`, which Task 5 uses.

- [ ] **Step 1: Write the harness**: `renderEndpointStep(useStep, Component)` mounts the hook and component with the real `useAutoSave` (`data: step.body`, `dataKey: step.saveKey`, `enabled: step.read === 'done' && step.canSave`), a Continue button disabled while `read !== 'done' || !canSave || gate !== null` that calls `saveNow` and then shows "moved on", and buttons that hide and show the step. Mock only the network, with MSW.
- [ ] **Step 2: Port the 59 tests of `pages/__tests__/FilingFeePage.test.tsx`** to the harness. "Lands on the exemptions page" becomes "moved on". Keep every other assertion. Where a test needs no choice, Continue is now disabled with its reason shown. Add:
  - `a visit sends nothing`: show, wait 3 s of fake time, hide, show; no PUT.
  - `a choice saves by itself after two seconds`
  - `a half-typed schedule is not sent, and is still there after leaving and coming back`
  - `a refused save shows its reason beside the payment and Continue stays`
  - `the fee and the court's limit refresh on return while typing is kept`
  - `an overtaken save that fails leaves no reason on the step`
- [ ] **Step 3: Run the file.** Expected: FAIL, no module. **Implement** the hook and component. Run again. Expected: PASS.
- [ ] **Step 4: Run** `npx tsc --noEmit -p tsconfig.app.json` and `npx eslint src`. Expected: clean.
- [ ] **Step 5: Commit** `feat: a filing fee step that reads on show and autosaves (DIG-623)`

---

### Task 4: The Exempt property step

**Files:**
- Create: `frontend/src/hooks/useExemptionsStep.ts`, `frontend/src/components/wizard/steps/ExemptionsStep.tsx`
- Modify: `backend/apps/intake/views.py:631` (the reply), `frontend/src/types/api.ts` (`Exemptions`)
- Test: `frontend/src/components/wizard/steps/__tests__/ExemptionsStep.test.tsx`, `backend/apps/intake/tests/test_exemptions_api.py`

**Interfaces:**
- Consumes: `useEndpointStep`, `EndpointStep` (Task 2), `renderEndpointStep` (Task 3).
- Produces:

```ts
export interface ExemptionsBody {
  exemptions: Omit<ExemptionsUpdate, 'claims'> & { claims: (ExemptionClaim & { _key: string })[] };
}
export function useExemptionsStep(
  sessionId: number | undefined,
  shown: boolean,
  onExemptStates: (states: Record<string, ExemptState>) => void
): EndpointStep<ExemptionsBody> & { view: ExemptionsView };
export function ExemptionsStep(props: { step: ReturnType<typeof useExemptionsStep> }): JSX.Element;
```

- The exemptions GET and PUT replies gain `intention_exempt`, in the session read's shape: `{"<debt id>": state}` from `exempt_states(session)`.

Rules:

- Claims move over from `ExemptionsPage.tsx:61-160`. Each sent claim carries its `_key`, stripped before the request.
- A row with no id and nothing in it (no property, law, typed law, amount kind, amount or description) stays out of the body.
- The reply's claims pair with the sent ones by position. When the save is the newest, each id goes into the row with that `_key` through `patch`, and `save` returns the body with those ids, so autosave sends nothing more. A reply with a different number of claims fails the save.
- A newest reply's `intention_exempt` goes to `onExemptStates`, because Your Plans shows those states and the filer can go back to it.
- `canSave` is false while `claimAmountError` refuses an amount. `gate` is `firstExemptionGap(...) ?? EXEMPTIONS_LINE_17_GAP` while the estimate is unanswered.
- `refresh` keeps answers and claims, takes `items` and `catalog`, and gives a claim whose property is no longer in `items` `asset: null` and `itemGone: true`, as a fresh read does.
- No `<fieldset disabled>`. `EXEMPTIONS_TITLE` is an `h3` and the headings inside it `h4` and `h5`. `UPL_EXEMPTION_DISCLAIMER` stays.

- [ ] **Step 1: Write the failing backend test** `test_the_reply_carries_each_secured_debts_exempt_state`: a secured debt linked to the car; PUT a claim on the car; the reply's `intention_exempt` is `{str(debt.pk): "listed"}`, and the GET's is the same.
- [ ] **Step 2: Run it.** Expected: FAIL, KeyError. **Add the field.** Run again. Expected: PASS.
- [ ] **Step 3: Port the 46 tests of `pages/__tests__/ExemptionsPage.test.tsx`** to the harness; "lands on the 122A-2 page" becomes "moved on". Drop the assertion that controls are disabled during a save. Add:
  - `a half-filled claim saves and keeps one row`: add a claim, choose a property, let it autosave, choose a law, let it autosave. The second PUT carries the id the first reply gave.
  - `two saves of a new claim that overlap leave one row`: the first reply lands last and changes nothing.
  - `an empty claim row is not sent`
  - `a claim whose property was removed shows its reason and the visit sends nothing`
  - `nothing is sent when the read fails, however long the step shows`
  - `an edit made while a save is on its way is kept`
  - `the exempt states reach the caller after a save`
- [ ] **Step 4: Run.** Expected: FAIL. **Implement.** Run again, with `tsc` and `eslint`. Expected: PASS, clean.
- [ ] **Step 5: Commit** `feat: an exempt property step that reads on show and autosaves (DIG-623)`

---

### Task 5: Steps 12 and 13 join the wizard

**Files:**
- Modify: `frontend/src/constants/wizardSteps.ts`, `frontend/src/pages/IntakeWizard.tsx`, `frontend/src/styles/global.css:173-183, 385-388`, `backend/apps/intake/completion.py:17`
- Create: `backend/apps/intake/migrations/0058_shift_current_step_for_fee_and_exemptions.py`
- Test: `frontend/src/pages/__tests__/IntakeWizard.test.tsx`, `frontend/src/test/progress-row.test.ts`, `backend/apps/intake/tests/test_data_migrations.py`, `test_completion.py`, `test_completion_gaps.py`

**Interfaces:**
- Consumes: `useFilingFeeStep`, `useExemptionsStep`, `FilingFeeStep`, `ExemptionsStep`.
- Produces: step keys `filing_fee` and `exemptions`, `WIZARD_STEP_COUNT = 14`.

Wiring:

- Both hooks are called on every render, with `shown` true only once the session read is done and their step is on screen. `ownStep` is the shown one, or null.
- While `ownStep` is set, `useAutoSave` takes its `body` and `saveKey`, and is enabled while its read is done and `canSave` holds. `canGoNext` and `handleNext` need the same plus no `gate`.
- `saveCurrentStepData` hands a body with `filing_fee` or `exemptions` to that step's `save`. `onExemptStates` is `setIntentionExempt`.
- `handleAddDocuments` handles these steps before its `canProceed` check, which their steps never set: if the read isn't done, leave without saving. If `canSave` is false, stay, and focus the first `[aria-invalid="true"]`, or else the first `[data-hold-reason]`, in `#main-content`.
- The migration moves `current_step` 12 to 14. Its reverse moves 13 and 14 to 12 and leaves 12 alone.
- `.wizard-progress` `max-width: 1370px`; breakpoint `max-width: 1433px`; the two comments say fourteen.

- [ ] **Step 1: Write the failing tests.**
  - Wizard: the stepUpdates list ends `[…, 11, 12, 13, 14]`; `sessionOnReview` has `current_step: 14`; `typing on Filing fee survives Go Back and returning`; `opening Filing fee and Exempt property on a completed intake sends no request but reads`; `a failed filing-fee read leaves step 1 working`; `Your Plans shows the exempt state a new claim gave`; `Add documents leaves a step that is still loading`; `?step=exemptions opens that step and sends no update_step`.
  - Migration, with its `_on_postgres` twin: rows at 3, 11 and 12 end at 3, 11 and 14; undone, 12, 13 and 14 all read 12, and 11 reads 11.
  - `test_completion.py`: the literal bounds become 14 accepted, 15 refused. `test_update_step_bound_follows_the_wizards_step_count` patches 15 and refuses 16.
- [ ] **Step 2: Run them.** Expected: FAIL.
- [ ] **Step 3: Implement.** `handleComplete` still goes to `/filing-fee` until Task 6.
- [ ] **Step 4: Run** `npx vitest run src/pages/__tests__/IntakeWizard.test.tsx src/test/progress-row.test.ts src/components/wizard src/components/common`, then `pytest apps/intake/tests/test_data_migrations.py apps/intake/tests/test_completion.py apps/intake/tests/test_completion_gaps.py`. Expected: PASS. The postgres twins skip here and run in CI.
- [ ] **Step 5: Commit** `feat: Filing fee and Exempt property are wizard steps 12 and 13 (DIG-623)`

---

### Task 6: The two pages go, and every link names a step

**Files:**
- Delete: `frontend/src/pages/FilingFeePage.tsx`, `ExemptionsPage.tsx`, and their two page test files
- Modify: `frontend/src/App.tsx:80-83`, `frontend/src/pages/IntakeWizard.tsx` (`handleComplete`), `frontend/src/pages/FormDashboard.tsx:96-102, 517-526, 811`, `frontend/src/constants/copy.ts`, `frontend/src/components/wizard/steps/ReviewStep.tsx:302-307`, `backend/apps/forms/registry.py`, `backend/apps/forms/services/derivations.py`, `backend/apps/forms/services/fill_resolver.py:661, 670`
- Test: `App.test.tsx`, `no-dead-links.test.ts`, `FormDashboard.test.tsx`, `FormCard.test.tsx`, `ReviewStep.test.tsx`, `accessibility.test.tsx`, the copy tests, and the backend tests that name either page (list: `grep -rn '"/filing-fee"\|"/exemptions"' backend/apps`)

Changes:

- Every `page="/filing-fee"` becomes `step="filing_fee"`, and every `{"page": "/filing-fee"}` `{"step": "filing_fee"}`. The same for `/exemptions` and `exemptions`. `PreconditionMissing` still carries one or the other.
- `PAGE_LINK_LABELS` drops both. 103A's and 103B's answer path and the line 8 link become `/intake?step=filing_fee`.
- Routes: `/filing-fee` and `/fee-waiver` go to `/intake?step=filing_fee`, `/exemptions` to `/intake?step=exemptions`, each a `<Navigate … replace />`. `config/tests/test_urls.py` is unchanged: the server still serves these addresses.
- `handleComplete` goes to `/means-test`, which already sends a filer it doesn't apply to on to `/forms`.
- Words, in `copy.ts` and, where there is one, the server's copy. The first two rows are approved (spec §9). **The last two wait for the owner's approval; don't ship them before it is recorded here.**

| Constant | New words |
|---|---|
| `EXEMPTIONS_LINE_17_GAP` and `FORM_101_NO_ESTIMATE` | Answer Form 101 line 17, the last question on the Exempt property step. |
| `REVIEW_PRINTS_LINE_17_NOTE` | Line 17 then asks for your own estimate. It is the last question on the Exempt property step. |
| `PLANS_EXEMPT_LATER` | You answer Schedule C on the Exempt property step. This box follows your answers there. |
| `REVIEW_NEXT_PAGES` | After you complete your intake, one more page may ask questions for Form 122A-2. |

  `REVIEW_NEXT_PAGES` still renders where it does now. The second PR removes it, once no page follows Complete.

- [ ] **Step 1: Change the tests first.** New: `each old link opens its step` in `App.test.tsx`, over the three addresses; `test_no_refusal_names_a_retired_page` in `test_rule_fixes.py`, that no clause of `_named_steps_and_pages()` holds either page; nine Complete tests in `IntakeWizard.test.tsx` land on `/means-test`. In `test_rule_fixes.py:282`, `{"step": "filing_fee"}` is among the preconditions. The app serves 10 page routes today and 8 after this, so the two floors of 10 (`test_the_route_pattern_reads_every_route` and `no-dead-links.test.ts`) become 8, and the sentinels in `no-dead-links.test.ts` that name `ExemptionsPage.tsx` move to `IntakeWizard.tsx`'s `/means-test`.
- [ ] **Step 2: Run them.** Expected: FAIL.
- [ ] **Step 3: Make the changes and delete the pages.** Comments that say "filing-fee page" or "exemptions page" in the files touched name the step. Comments that call Review "step 12" say "Review", with no number, since the next PR moves it again.
- [ ] **Step 4: Run** the full frontend suite (`npx vitest run`), `tsc`, `eslint`, then `pytest apps/forms apps/intake -m "not slow"`. Expected: PASS. `grep -rn "'/filing-fee'\|'/exemptions'" frontend/src` finds only `App.tsx`'s routes and tests of them.
- [ ] **Step 5: Commit** `feat: retire the filing-fee and exemptions pages (DIG-623)`

---

### Task 7: Complete waits for both steps, and their saves reopen

**Files:**
- Modify: `backend/apps/intake/fee_gaps.py`, `backend/apps/intake/completion.py:59-183`, `backend/apps/intake/views.py:498-625`, `backend/apps/intake/models.py:61-71` (docstring)
- Test: `test_fee_gaps.py`, `test_completion_gaps.py`, `test_filing_fee.py:687`, `test_exemptions_api.py:138, 492`, `backend/apps/forms/tests/test_api_readback.py:304-364`, `test_form_views.py`, `test_session_lock.py`

**Interfaces:**
- Produces: `filing_fee_step_gaps(session) -> list[Gap]` and `exemption_step_gaps(session) -> list[Gap]`, every entry `Gap.GATE`, steps `filing_fee` and `exemptions`.

Rules:

- `completion_gaps` adds both lists after step 11's and before Review's, and only while `session.status != "completed"`. The reason goes in a comment: any edit reopens the intake, so on a completed one only a passing day can open these gaps, and each form's own `requires` still refuses its card.
- Filing fee: no choice is `FEE_CHOICE_GAP` alone. Under installments, `installment_gaps`, but nothing when `form_103a_filed(session)`, and nothing when `NoFilingFee` is raised. Under the waiver, `waiver_gaps`.
- Exemptions: `exemption_gaps(session, exemption_items(session), law_keys)`, then `FORM_101_NO_ESTIMATE` while `funds_available` is null. With `NoExemptionCatalog`, `law_keys` is the claims' own laws, so a missing list is never a gate.
- Each PUT calls `reopen()` on the locked session, after its refusals and beside its writes, when the validated body holds any key. A refused save reopens nothing. `{}` reopens nothing.

- [ ] **Step 1: Write the failing tests.**

```python
def test_complete_names_every_missing_fee_and_exemption_answer_by_its_step(client, unanswered):
    errors = client.post(_url(unanswered, "complete/")).json()["errors"]
    steps = [e["step"] for e in errors]
    assert steps.count("filing_fee") == 1
    assert [e["message"] for e in errors if e["step"] == "exemptions"] == [
        EXEMPTION_GAP_LINE_1, EXEMPTION_GAP_NO_ITEMS, EXEMPTION_GAP_LINE_3, FORM_101_NO_ESTIMATE]
```

  - `test_the_new_gates_sit_after_step_11_and_before_review`
  - `test_a_date_that_passes_after_complete_holds_back_form_103a_alone`: complete with installments, move the day past payment 2; `/gaps/` lists no `filing_fee`; `generate_all` generates the rest, and 103A's entry carries `step: "filing_fee"`.
  - `test_a_law_list_replaced_after_complete_holds_back_schedule_c_alone`
  - `test_a_filed_103a_with_past_dates_does_not_hold_complete`
  - `test_an_intake_completed_before_these_steps_still_generates_its_other_forms`: status completed, no `FilingFee`, no `ExemptionAnswers`; only Forms 101 and Schedule C are refused, each naming its step.
  - `test_a_missing_fee_table_or_law_list_does_not_hold_complete`
  - Turned around and renamed: `test_a_filing_fee_save_reopens_a_completed_intake` (its three bodies), `test_the_estimate_saves_and_reopens_a_completed_intake`, `test_an_exemptions_save_reopens_a_completed_intake`. Added: `test_a_refused_save_leaves_a_completed_intake_complete` and `test_an_empty_body_leaves_a_completed_intake_complete`, over both endpoints.
  - `test_session_lock.py` (postgres, so it runs in CI): `test_a_fee_or_exemptions_save_made_while_complete_runs_reopens_the_intake`, over both PUTs, in the shape of `test_an_edit_made_while_complete_runs_reopens_the_intake`.
  - `test_api_readback.py`: the fee and exemptions PUTs go before `complete/`. The means-test PUT stays after it.
- [ ] **Step 2: Run them.** Expected: FAIL.
- [ ] **Step 3: Implement.** `registry.py` imports `fee_gaps.py`, so `fee_gaps.py` imports `Gap`, `exemption_items`, `form_103a_filed` and `FORM_101_NO_ESTIMATE` inside its functions, as `completion_gaps` does.
- [ ] **Step 4: Run** `pytest -m "not slow"`, the whole backend. Expected: PASS. A test that lacks a fee or exemption answer only by accident gets it from `answer_household`. A test that is about the missing answer (Form 101's line 17 estimate, an empty session's full gap list) keeps it missing and expects the new gate. No assertion gets weaker. List each one in the task report.
- [ ] **Step 5: Commit** `feat: Complete waits for the filing fee and exempt property steps (DIG-623)`

---

### Task 8: The journeys and the docs

**Files:**
- Modify: `frontend/e2e/pages/{filing-fee,exemptions,wizard}.page.ts`, the seven journeys that reach Complete, `CLAUDE.md`, `docs/testing/persona-briefs/*.md`, `docs/REFERENCE_TABLES.md:206`, `README.md:169`, the spec's §9
- Test: `backend/apps/intake/tests/test_claude_md_asset_order.py`

- [ ] **Step 1: Page objects.** `waitForLoad` waits for `.step-title` ("Filing fee" or "Exempt property") and the first control. `answer` ends with `wizard.nextStep()`, so each takes the `WizardPage`. `completeIntake(next = '**/forms')` waits for that address.
- [ ] **Step 2: Journeys.** Order: `walkLastFewYears2`, `filingFee.answer`, `exemptions.answer`, `fillReview`, `completeIntake`. Sarah's and Priya's limit checks stay on the fee step. Priya completes with `'**/means-test'`. Andrés's watcher starts before `completeIntake`, so it still proves the 122A-2 heading never shows.
- [ ] **Step 3: Add one check to Maria's journey**: before Review, go back from Exempt property to Filing fee, see her waiver answers, and continue again.
- [ ] **Step 4: Run** `npx eslint e2e`. Expected: clean. The journeys themselves run in CI, because the owner's filing stack holds the local ports.
- [ ] **Step 5: Docs.** In CLAUDE.md: the step list and count; "Saves lock the session", "Forms need a completed intake", "The wizard re-reads the session" and "Autosave sends only real edits" for the two steps; "The filing fee" and "Exemptions are the filer's own" (steps now, saves reopen); the progress row's numbers; the File Map. Say that step 11's successors are read on show and why. The briefs, README and REFERENCE_TABLES name the steps.
- [ ] **Step 6: Run** `pytest apps/intake/tests/test_claude_md_asset_order.py`. Expected: PASS.
- [ ] **Step 7: Commit** `test: journeys answer the fee and exemptions inside the wizard; docs (DIG-623)`

---

## After the tasks

1. Full gate: backend `pytest`, frontend `npx vitest run`, `tsc`, `eslint`, `ruff check .` with ruff 0.8.5. The postgres-marked tests run in CI.
2. Whole-branch review by a fresh Claude reviewer, and a second one through Antigravity on `git diff origin/develop...HEAD`. Check every finding against the code before acting on it.
3. Draft PR into `develop`. CI must be green, journeys included. The owner merges.
4. Journal entry and memory update. New findings outside this PR go to Plane.

<!-- prettier-ignore-end -->
