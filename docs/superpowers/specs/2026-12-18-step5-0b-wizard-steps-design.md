# Step 5-0b: the fee, exempt property and means test pages become wizard steps

Status: approved by the owner, 2026-12-18, the calls in §8 and the words in §9 included. It builds on develop cc390b78 (step 5-0a and its follow-ups merged).
Ticket: DIG-623. It also touches DIG-565 (DESIGN.md's breakpoint notes, the owner's to update).

## 1. Why

Today a filer presses Complete on step 12, and three more pages follow: how to pay the filing fee, the property claimed as exempt, and, above the median, the Form 122A-2 questions. Complete means "done", but it isn't true: forms are refused until those pages are answered. Their answers have their own save rules, they appear in no list of what is missing, and no step number shows them.

Success:

- Every question DigniFi asks is in the wizard, before Complete.
- Review's list names everything still missing, those questions included, with a link to the step that asks each one.
- After Complete, the next screen is the forms dashboard, and nothing on it waits for an unasked question.

## 2. Goals, non-goals, anti-goals

Goals:

- **G1:** steps 12 to 14 ask what the three pages ask today, in the same words. Review becomes step 15.
- **G2:** Complete waits for their answers.
- **G3:** the steps save the way every other step does: autosave, and a save on Continue. A save reopens a completed intake.
- **G4:** the acknowledgment in the Generate popup moves to Review, is stored, and Complete waits for it. The popup goes away.
- **G5:** old links (`/filing-fee`, `/exemptions`, `/means-test`, `/fee-waiver`) still lead to the right place.

Non-goals:

- New questions, or new wording for the questions themselves.
- Any change to what the forms print or to the means test arithmetic.
- Letting a filer jump between steps from the step row.
- Having the signing and filing guide on Review read the fee choice. It keeps naming forms by rule.
- DESIGN.md (DIG-565).

Anti-goals: this work fails, even if it works, if it ships any of these:

- A filer loses something they typed by moving between steps.
- A save deletes exemption claims the step hadn't loaded.
- Opening a step, without editing it, reopens a completed intake.
- A change in the filer's means test result goes by without being shown. The owner's rule: never let a filer wrongly assume a presumption of abuse, or end up with one unseen.
- A completed intake is refused as a whole because a day passed.
- develop holds a Complete that asks for answers no step can give.

## 3. Approaches considered

1. **Fold the pages into the wizard (chosen, 2026-12-18).** Each becomes a step like Assets or Your Plans, and the wizard holds the typed answers. It is the biggest change, about 45 frontend files. It is also the only option that saves like the other steps and keeps typed answers through Go Back.
2. **Self-contained steps that plug into the wizard's save.** Less code moves, but it makes a second kind of step that repeats the wizard's save rules. When a hookup is missed, typing is lost quietly.
3. **Keep the pages and link to them.** Each step would have two addresses, and the page would reload on every move in or out.

## 4. Owner decisions

| When           | Decision                                                                                                                                                   |
| -------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 2026-12-11     | The three pages become wizard steps before Complete (DIG-623).                                                                                             |
| 2026-12-14, Q1 | Complete is blocked until they are answered. A Form 103A payment date that passes after Complete stays a refusal on that form's own card.                  |
| 2026-12-14, Q2 | The acknowledgment goes at the end of the wizard, on Review, in the same words. It is stored, Complete waits for it, and later edits don't clear it.       |
| 2026-12-14, Q3 | The Generate popup goes away.                                                                                                                              |
| 2026-12-15, Q4 | The numbered step row keeps one column a step and gets wider. Narrower screens show the "Step N of 15" summary.                                            |
| 2026-12-15, Q5 | Step names: "Filing fee", "Exempt property", "Means test", "Review & Results". Each step keeps its page's heading.                                         |
| 2026-12-15     | The means test step always shows and says so when the form doesn't apply. Saves on these steps reopen a completed intake. Old links redirect to the steps. |
| 2026-12-18     | Approach 1.                                                                                                                                                |

## 5. Design

### 5.1 The step list

- Keys: `filing_fee` (12), `exemptions` (13), `means_test` (14), `review` (15), in `WIZARD_STEPS` and `WIZARD_STEP_COUNT`.
- A `current_step` migration moves a session resting on Review to the new Review, as `0053` did. Undoing it moves every step past the old count back to the old Review. A filer who lands on Review without having seen the new steps finds their questions in the list there.
- `update_step`'s two numbered side effects (3 and 7) come before the new steps and don't move. The seed's `current_step=7` stays.
- The step row's `max-width` and breakpoint grow together, by `progress-row.test.ts`'s own arithmetic: about 1,465px and 1,529px at 15 steps.

### 5.2 The three steps in the browser

**Held by the wizard.** `IntakeWizard` holds each step's answers, builds its body in `currentStepBody`, and saves it in `saveCurrentStepData` through the endpoint the page uses today. Each step's state may live in its own hook, called by the wizard, so the wizard file doesn't grow by three pages of logic. The pure helpers and their JSON case files stay in `src/pages/{filingFee,exemptions,meansTest}/`, because backend tests and E2E read them by path. The three page components are deleted.

**Read on entry.** Each step reads its own data each time it is shown, never when the wizard opens, so a means test failure can't block step 1.

- Until the first read lands, the step shows a loading line and nothing is sent.
- If the read fails, the step shows the page's own "Try again", and nothing is sent.
- If the filer has no unsaved typing on that step, the read replaces what is held. A visit sends nothing, whatever changed on the server.
- If the filer does have unsaved typing, it is kept and will still save. Only the server's own parts are refreshed: the property list, law list, fee, dates, limits, debts, vehicles and result.
- A read that lands after the filer has started typing, or after a newer save has gone out, never overwrites either.

**Saves.**

- Newest save wins, as for assets and contracts: a reply writes ids only when no later save of that step has gone out.
- New claims, and new rows for a spouse's vehicles and loans, take their ids from the reply, so the next autosave updates them and doesn't recreate them.
- When the server refuses a save, the step shows the reasons beside the boxes they name, as the pages do, and the save counts as failed.
- No control is disabled while a save is on its way. The pages' `<fieldset disabled>` locks go, since an autosave would take the box out from under the filer's hands.

**Filing fee.**

- `payment_choice` is left out of the body until one is chosen, because the server refuses a null.
- Autosave waits while the schedule has a gap or a 103B amount is one the server refuses, as the Income step waits on a malformed amount.
- Continue waits for a choice, and for the same things the page's Continue waits for today. An empty schedule, or an unanswered 103B question, doesn't hold Continue; Review lists it and Complete waits for it.
- The rule for a Form 103A already marked filed is unchanged: an untouched schedule is neither checked nor sent.
- The link to the Income step becomes a button that moves the wizard.

**Exempt property.**

- Autosave sends half-filled claims, which the server accepts. It waits only while an amount is one the server would refuse.
- A claim row with nothing in it and no id stays out of the save, as on every other list.
- Continue waits for what the page waits for today, the line 17 estimate included.

**Means test.**

- Autosave always runs. Continue always saves, and stays on the step while a question is open, as now.
- **The result notice.** The step compares each result with the one the filer last stopped on, not with the last reply. Otherwise an autosave would absorb the change before Continue could show it. The first read sets that starting result. The wizard then keeps it across visits, so a filer who goes back, changes their income and returns is still stopped on a changed result. Only a stop on Continue updates it. A page reload starts over from the result on screen; nothing is stored on the server for this. Only a press of Continue moves focus to the result; an autosave updates it in place.
- **When the form doesn't apply**, the step shows its heading, the result in the sentences the dashboard already uses, and one new sentence (§9). Continue moves on.
- **When DigniFi can't tell yet** (an Income step gap, or no median table), it shows the reason the page shows today. Continue moves on without a save.
- If a reply changes whether the form applies, the step changes view in place and keeps what was typed.
- The sidebar's income test is hidden on this step, which shows the same result itself.
- `#line-43` in a link still brings line 43 into view once the step has loaded.
- The link to Amounts Owed becomes a button that moves the wizard.

**Headings.** The wizard's layout already draws the `<main>`, the `h1` and the step's name as an `h2`. The page's heading sits under it as an `h3`, and the headings inside the step move down to match. The layout already shows the wizard disclaimer, so the steps don't repeat it. Exempt property keeps its own exemption disclaimer.

### 5.3 Complete

`completion_gaps` gains three blocks, after step 11's and before Review's. The claims tail stays last. Every entry is a `gate`, in the words the forms refuse in today, and every missing answer is listed, not only the first.

| Step         | What it lists                                                                                                                                                              |
| ------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `filing_fee` | No choice. Under installments: no schedule, then each payment's gap, then the total. Under the waiver: lines 4, 5, 7, 9 and 17–19.                                         |
| `exemptions` | `exemption_gaps`, then the line 17 estimate.                                                                                                                               |
| `means_test` | `means_test_gaps`, only when the Income step has no gap, the calculation says 122A-2 applies, and it isn't waiting on Amounts Owed (that step's own gates already say so). |

Rules:

- **One source for each list.** The checks inside `_needs_fee_waiver_answers` and `_needs_installments` become functions that return every gap. The form's precondition raises the first, and Complete lists them all, so the two can't drift.
- **The means test is worked out without saving.** `/gaps/` still writes nothing. Building an unsaved `MeansTest` from the session must not leave it cached as `session.means_test`, because later code in the same request would read it.
- **A missing table is never a gate.** If there is no fee, exemption list, median table or 122A-2 table for today, the filer can't fix it, so Complete lets it through and the forms refuse as they do now.
- **A filed Form 103A** is not checked again, so its schedule is no gate.
- **A line DigniFi can't work out** (`FORM_122A2_LINE_MISSING`) is never a gate either, for the same reason.
- **On a completed intake these three blocks are left out**, by the session's own status, for Complete, Generate and `/gaps/` alike. Pressing Complete in the browser saves Review first, which reopens the intake, so a re-Complete always checks them. Any edit reopens the intake, so once it is complete only the passing of time can open one of these gaps: a payment date goes by, a law list is replaced, a new median puts the filer above it. Each affected form still refuses on its own card, with its link, as today. Every other form still prints. This extends the owner's Q1 exception to the two other cases with the same cause.

### 5.4 Saves reopen

The three PUTs call `session.reopen()` under the lock they already take, on every save that carries an answer, even one equal to what is stored, as the other answer records do. So the rule that a visit sends nothing is the browser's to keep (§5.2). The polish call stays as it is: it writes nothing, and its own test stays. The four tests that pin "never reopens" are turned around: one in `test_filing_fee.py`, two in `test_exemptions_api.py` and one in `test_means_test_api.py`.

### 5.5 The acknowledgment

- It is a checkbox on Review, after step 15's other questions and before the guide. Its words are `UPL_FORM_GENERATION_CONFIRMATION`, unchanged, and it starts unticked.
- It is stored in `PetitionAnswers` under its own key, which holds `"yes"` or is absent. It saves with Review's other answers (`REVIEW_ANSWER_KEYS`). No form prints it.
- Unticked is a `gate` on step `review`, last of that step's gates, so Complete waits and Review says why.
- It is the filer's statement about the whole packet, so edits on other steps don't clear it.
- `UPLConfirmationModal` is deleted, and both Generate buttons generate at once.
- An intake completed before this ships has no stored tick, so its next Generate is refused with a link to Review. The filer ticks the box and presses Complete once. This happens to the owner's own intake too.

### 5.6 Links and routes

- `/filing-fee`, `/exemptions` and `/means-test` redirect to `/intake?step=<key>` and keep any `#line-43`. `/fee-waiver` goes straight to the Filing fee step.
- Every refusal that names one of the three pages names the step instead: the preconditions in `registry.py`, `RULE_FIXES` and `binding_fix`. The dashboard's page labels for the three go, and its own links point at the steps.
- Complete goes to `/forms`.
- `REVIEW_NEXT_PAGES` goes in the second PR, when no page follows Complete. The first PR rewords it, since the Form 122A-2 page still does.

### 5.7 Delivery

Three pull requests into develop. Each one turns on a step's gate in the same change that adds the step, because a gate without its step would block every Complete.

1. **Filing fee and Exempt property** become steps 12 and 13, with their gates, reopening, links and redirects. Complete goes to `/means-test` until the second PR.
2. **Means test** becomes step 14, with the same four changes. Complete goes to `/forms`.
3. **The acknowledgment** moves to Review, and the popup goes.

The step count, the migration and the step row's width move in the first PR (to 14 steps, Review moving from 12 to 14) and again in the second (to 15, Review moving from 14 to 15).

Between the first and second PRs, the means test stays exactly as it is today: its page, its route, its dashboard links, its refusals naming the page, and a save that doesn't reopen. Each sentence in §9 changes in the PR that creates the step it names.

### 5.8 Tests

Beyond each part's own unit tests:

- A filer who types on each new step, goes back, and returns finds the typing there and saved.
- Opening each step on a completed intake sends nothing, even after a debt, asset or result changed on the server.
- No exemptions save goes out before the step's read has landed, or after it has failed.
- Two overlapping saves of a new claim, and of a new spouse vehicle that a loan names, leave one row.
- A result that an autosave changed still stops the next Continue and shows its notice.
- Complete refuses each missing answer by its own step, and `/gaps/` leaves the `MeansTest` table untouched.
- On a completed intake, a 103A date that passes refuses Form 103A alone, and a new median table refuses only the 122A pair.
- Each missing table lets Complete through.
- Lock tests for the three PUTs, now that they also write the session row.
- The six persona journeys and the eviction journey, in the new order. Andrés's test that the 122A-2 page never shows becomes a test that the step says it doesn't apply. Priya's keeps its two presses.

## 6. Rollout

- Personas must be re-created with `seed_demo_data --reset` after the third PR, since older ones have no stored tick.
- The owner's filing stack holds real data. It moves only when he says so, after a backup, as in December. His fee, exemption and means test answers are kept, because the records don't change.
- No deploy is part of this work.
- Docs updated with the code: CLAUDE.md, the six persona briefs, README, `docs/REFERENCE_TABLES.md` and `docs/security/data-protection.md`.

## 7. Left to the builder

- Whether each step's state is a hook or sits in the wizard.
- How unsaved typing is tracked, so long as §5.2's rules hold.
- Names of functions, migrations and the acknowledgment's key.
- Where focus goes when the means test step changes view.
- How test fixtures above the median get their 122A-2 answers.

## 8. Calls made while writing this, for the owner to check

1. **A completed intake never loses its whole packet because time passed** (§5.3). The owner decided this for a Form 103A date. The same rule now covers a replaced law list and a new median table.
2. **Review lists every missing fee answer, but Continue on that step doesn't wait for them all** (§5.2). It waits for what the page waits for today.
3. **The means test step keeps its own rule**: Continue saves and stays until every question is answered.
4. **The tick has no date and no history.** It is one stored yes.
5. **An intake completed before this ships needs the tick once** before it can generate again (§5.5).
6. **The dashboard doesn't mention the tick.** The owner left this open in Q3; a missing tick already shows there as a reason with a link.
7. **Three pull requests**, each adding a step with its gate (§5.7).

## 9. Words for the owner to approve

New or changed sentences. Each is information only. The two new sentences are marked `DRAFT: counsel C-49`; a changed sentence keeps the mark it has.

| Where                                            | Now                                                                                                                                          | Proposed                                                                                                                     |
| ------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------- |
| Means test step, when the form doesn't apply     | (none)                                                                                                                                       | "With the answers you have given, this step has no questions for you."                                                       |
| Complete's reason when the box isn't ticked      | (none)                                                                                                                                       | "Read the statement on the Review & Results step and check its box."                                                         |
| Sidebar and dashboard, result not worked out yet | "…until you answer the questions on the Form 122A-2 page, once you finish your intake." and "…on the Form 122A-2 page."                      | "Its result can't be worked out until you answer the questions on the Means test step."                                      |
| Dashboard, older answers about secured debts     | "…check your answers on the Form 122A-2 page."                                                                                               | "…check your answers on the Means test step."                                                                                |
| Form 101's refusal without the estimate          | "Answer Form 101 line 17, the last question on the page about the property you claim as exempt."                                             | "Answer Form 101 line 17, the last question on the Exempt property step."                                                    |
| Review, about line 17                            | "Line 17 then asks for your own estimate. You answer it after you complete your intake, on the page about the property you claim as exempt." | "Line 17 then asks for your own estimate. It is the last question on the Exempt property step."                              |
| Means test step, intake changed in another tab   | "Your intake changed after this page opened. The page now shows your latest answers. Check them, then press Continue again."                 | "Your intake changed after this step opened. The step now shows your latest answers. Check them, then press Continue again." |
| Review, nothing missing                          | "After you complete your intake, the next pages ask a few more questions, such as how you will pay the filing fee."                          | Removed.                                                                                                                     |

Added while building the first PR and approved by the owner on 2026-12-18: the Filing fee step's installments sentence (`FEE_INSTALLMENT_LATER`), "You can leave the payments for later. DigniFi prepares Form 103A once they are filled in.", is now "You can leave the payments for later and go on to the next step. Fill them in before you press Complete.", because Complete waits for the payments. Also approved (owner decision Q2, 2026-12-18): when a payment of the stored schedule, unchanged, shows the date-in-the-past reason (an edit hides it, typing the loaded value back shows it again, and a past date typed into a schedule not stored never shows it, ruling R25), the step adds "If you already gave Form 103A to the court, mark it as filed on the Your Court Forms page. Its past dates won't stop you after that." (`FEE_PAST_DATE_FILED`, once, with a link to `/forms`), since a filer who gave the court the form but never pressed Mark as Filed is otherwise held with no named way out.

Delivered in the first PR: the rows about Form 101's refusal without the estimate and Review's line 17 sentence, in the words above. The "nothing missing" row is reworded there to "After you complete your intake, one more page may ask questions for Form 122A-2." (`REVIEW_NEXT_PAGES`), because the Form 122A-2 page still follows Complete, and removed in the second PR. The rows about the Means test step and the sidebar and dashboard wait for the second PR.
