/**
 * Form 122A-2's questions, in the form's order (forms step 3h2 spec §8), as the Means test step
 * shows them while the form applies: the result, the intro, every question and the status region.
 * The filer answers every one and nothing is chosen for them. The step's hook holds the answers and
 * saves them (autosave and Continue); nothing here is disabled while a save is on its way, since
 * what the filer types meanwhile is sent next.
 */

import { useEffect, useMemo, useRef, type ReactNode, type Ref } from 'react';
import { Button, FormField, FormSelect } from '../../../common';
import {
  FORM_122A2_LINE_11,
  FORM_122A2_LINE_25_ACTUAL,
  FORM_122A2_LINE_25_DISABILITY,
  FORM_122A2_LINE_25_HEALTH,
  FORM_122A2_LINE_25_HSA,
  FORM_122A2_LINE_25_SPENDS,
  FORM_122A2_LINE_3_AMOUNT,
  FORM_122A2_LINE_3_EXAMPLE,
  FORM_122A2_LINE_3_PURPOSE,
  FORM_122A2_LINE_3_QUESTION,
  FORM_122A2_LINE_34,
  FORM_122A2_LINE_34_CURE,
  FORM_122A2_LINE_34_DEBT,
  FORM_122A2_LINE_36,
  FORM_122A2_LINE_36_PAYMENT,
  FORM_122A2_LINE_WORDS,
  FORM_122A2_PART_2_AVERAGE,
  FORM_122A2_PART_2_LINE_3,
  FORM_122A2_PART_2_YOU,
  FORM_122A2_VEHICLE_1,
  FORM_122A2_VEHICLE_2,
  FORM_122A2_VEHICLE_CLAIM,
  FORM_122A2_VEHICLE_LIMIT,
  type MeansAskedLine,
} from '../../../../constants/formText';
import {
  MEANS_ADD_ROW,
  MEANS_LINE_27_NOTE,
  MEANS_LINE_35,
  MEANS_LINE_36_LIMITS,
  MEANS_LINE_36_LINK,
  MEANS_LINE_36_MULTIPLIER,
  MEANS_LINE_36_OTHER_RULES,
  MEANS_LINE_36_PRODUCT,
  MEANS_LINE_36_TOTALS,
  MEANS_PAGE_AGES,
  MEANS_PAGE_INTRO,
  MEANS_PAGE_SAVE_FAILED,
  MEANS_PAGE_UPDATED,
  MEANS_REMOVE_ROW,
  MEANS_RESULT_CHANGED,
  MEANS_ROW_LEGEND,
  MEANS_SPOUSE_VEHICLE_LEGEND,
} from '../../../../constants/copy';
import type { MeansStepView } from '../../../../hooks/useMeansTestStep';
import { formatIsoDate } from '../../../../utils/formatIsoDate';
import { AmountBox } from '../../../../pages/meansTest/AmountBox';
import { besideLine } from '../../../../pages/meansTest/beside';
import { Line43 } from '../../../../pages/meansTest/Line43';
import { DebtQuestions, type DebtItem } from '../../../../pages/meansTest/DebtQuestions';
import { MeansResult } from '../../../../pages/meansTest/MeansResult';
import { debtLines, slotCandidates } from '../../../../pages/meansTest/meansRows';
import { MAX_LIST_ROWS } from '../../../../pages/meansTest/limits';
import { firstMeansGap } from '../../../../pages/meansTest/meansTestGaps';
import { dollars } from '../../../../pages/meansTest/money';
import { planProduct } from '../../../../pages/meansTest/meansProduct';
import {
  aboveLine43,
  debtName,
  debtPrefix,
  gapStateOf,
  line11Vehicles,
  rowsInputOf,
  spouseLoanHeading,
  spouseLoanViews,
  withLiveRefs,
  type PageAnswers,
  type PageState,
} from '../../../../pages/meansTest/pageState';
import { SpouseBlock } from '../../../../pages/meansTest/SpouseBlock';
import { YesNoThenDetails } from '../../YesNoThenDetails';
import type { MeansDebtAnswers, MeansPage, YesNo } from '../../../../types/api';

type AmountKey = {
  [K in keyof PageAnswers]: PageAnswers[K] extends string | null ? K : never;
}[keyof PageAnswers];

const PLAIN_LINES = ['16', '17', '18', '19', '20', '21', '23'] as const;
const OPT_IN_LINES = ['22', '26', '27', '28', '29', '30', '31'] as const;

const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null && !Array.isArray(value);

// The whole number as the server's whole dollars: its § 104 amounts are whole, so no ".00"
const wholeDollars = (amount: string) => dollars(amount).replace(/\.00$/, '');

// split/join, not replace: replace reads $& in a figure as a pattern
const fill = (sentence: string, values: Record<string, string | number>) =>
  Object.entries(values).reduce(
    (text, [key, value]) => text.split(`{${key}}`).join(String(value)),
    sentence
  );

/** True once any answer is given (a row counts, however empty): a step nobody began says nothing */
function anythingAnswered(state: PageState): boolean {
  const given = (value: unknown): boolean => {
    if (value === null || value === undefined) return false;
    // A row counts however empty its boxes are; the Vehicle 1 and 2 pair counts once one is chosen
    if (Array.isArray(value)) return value.some(given);
    if (isRecord(value)) return Object.values(value).some(given);
    return true;
  };
  const debtKeys = [
    'payments_left',
    'payment_changes',
    'total_60_months',
    'taxes_or_insurance',
    'necessary_for_support',
    'cure',
  ] as const;
  return (
    Object.values(state.answers).some(given) ||
    state.debts.some((debt) => debtKeys.some((key) => given(debt[key])))
  );
}

interface MeansQuestionsProps {
  view: MeansStepView;
  /** The read has landed, so the page and the answers are there */
  page: MeansPage;
  state: PageState;
  onGoToStep: (key: string) => void;
  focusLine43: boolean;
  onLine43Focused: () => void;
  /** The result block's ref: the step owns it and focuses it when a press brings a new result */
  resultRef: Ref<HTMLElement>;
}

export function MeansQuestions({
  view,
  page,
  state,
  onGoToStep,
  focusLine43,
  onLine43Focused,
  resultRef,
}: MeansQuestionsProps) {
  const { edit, fieldErrors, clearFieldError, setFieldError, nextKey } = view;
  const line43Ref = useRef<HTMLLegendElement>(null);

  // The wizard asked for line 43 (a link to #line-43): bring its legend into view and focus it once
  useEffect(() => {
    if (!focusLine43) return;
    const legend = line43Ref.current;
    legend?.closest('fieldset')?.scrollIntoView?.();
    legend?.focus();
    onLine43Focused();
  }, [focusLine43, onLine43Focused]);

  const rows = useMemo(() => rowsInputOf(page, state), [page, state]);
  const browserGap = useMemo(() => firstMeansGap(gapStateOf(page, state)), [page, state]);

  const setAnswer = <K extends keyof PageAnswers>(key: K, value: PageAnswers[K]) =>
    edit((current) => ({ ...current, answers: { ...current.answers, [key]: value } }));
  const setAmount = (key: AmountKey, value: string | null) =>
    setAnswer(key, value as PageAnswers[typeof key]);

  const addRow = () => {
    const key = nextKey();
    edit((current) => ({
      ...current,
      answers: {
        ...current.answers,
        line_3_rows: [...current.answers.line_3_rows, { _key: key, purpose: '', amount: null }],
      },
    }));
  };

  const linkToLine43 = () => {
    const legend = line43Ref.current;
    legend?.closest('fieldset')?.scrollIntoView?.();
    legend?.focus();
  };

  const { answers } = state;
  const { information } = page;
  const together = page.married_together;
  const besides = (line: MeansAskedLine, answer?: YesNo | null) =>
    besideLine(line, information, together, answer).map((sentence) => (
      <p key={sentence} className="form-help-text">
        {sentence}
      </p>
    ));

  const amountOf = (key: AmountKey) => answers[key] as string | null;
  const answerOf = (key: keyof PageAnswers) => answers[key] as YesNo | null;

  const plainLine = (line: (typeof PLAIN_LINES)[number]) => {
    const key = `line_${line}` as AmountKey;
    return (
      <div className="means-line" key={line}>
        <AmountBox
          name={`means_line_${line}`}
          label={FORM_122A2_LINE_WORDS[line]}
          value={amountOf(key)}
          onChange={(value) => setAmount(key, value)}
        />
        {besides(line)}
      </div>
    );
  };

  // A line the filer may decline: a Yes/No, and under Yes its amount (and any extra boxes)
  const optInLine = (line: MeansAskedLine, extra?: ReactNode, note?: string) => {
    const answerKey = `line_${line}_answer` as keyof PageAnswers;
    const amountKey = `line_${line}_amount` as AmountKey;
    const answer = answerOf(answerKey);
    return (
      <div className="means-line" key={line}>
        <YesNoThenDetails
          question={FORM_122A2_LINE_WORDS[line]}
          name={`means_line_${line}`}
          value={answer}
          note={note}
          onChange={(next) => setAnswer(answerKey, next as never)}
        />
        {answer === 'yes' &&
          (extra ?? (
            <AmountBox
              name={`means_line_${line}_amount`}
              label={FORM_122A2_LINE_WORDS[line]}
              value={amountOf(amountKey)}
              onChange={(value) => setAmount(amountKey, value)}
            />
          ))}
        {besides(line, answer)}
      </div>
    );
  };

  // What the step shows is read as the server will read it: a reference to a removed row is none
  const live = withLiveRefs(page, state).answers;
  const listedVehicles = line11Vehicles(page, answers);
  // A candidate spouse row with no description reads as its legend, never its ref
  const vehicleNames = new Map([
    ...page.vehicles.map((vehicle) => [vehicle.ref, vehicle.name] as const),
    ...answers.spouse_vehicles.map(
      (row, index) =>
        [
          row.ref,
          row.description.trim() === ''
            ? fill(MEANS_SPOUSE_VEHICLE_LEGEND, { n: index + 1 })
            : row.description,
        ] as const
    ),
  ]);
  const candidates = slotCandidates(rows);
  const chooseSlot = (index: 0 | 1, ref: string) =>
    edit((current) => {
      const choice: [string | null, string | null] = [...current.answers.vehicle_choice];
      choice[index] = ref === '' ? null : ref;
      return { ...current, answers: { ...current.answers, vehicle_choice: choice } };
    });
  const slotSelect = (index: 0 | 1) => {
    const other = live.vehicle_choice[index === 0 ? 1 : 0];
    return (
      <FormSelect
        label={index === 0 ? FORM_122A2_VEHICLE_1 : FORM_122A2_VEHICLE_2}
        name={`means_vehicle_${index + 1}`}
        placeholder=""
        required
        value={live.vehicle_choice[index] ?? ''}
        options={(candidates ?? [])
          .filter((ref) => ref !== other)
          .map((ref) => ({ value: ref, label: vehicleNames.get(ref) ?? '' }))}
        onChange={(ref) => chooseSlot(index, ref)}
      />
    );
  };

  const claimedVehicle = rows.vehicles.some((vehicle) => vehicle.claimed);

  // Each secured debt, as the step asks about it: the filer's, then the spouse's loans whose
  // identity is given (a loan with none has no line to ask about)
  const lines = debtLines(rows);
  const debtItems: (DebtItem & { creditor: string })[] = [
    ...state.debts.map((debt) => ({
      key: debt.ref,
      ref: debt.ref,
      prefix: debtPrefix(debt.ref),
      heading: debtName(debt.creditor),
      creditor: debtName(debt.creditor),
      property: debt.property,
      monthlyPayment: debt.monthly_payment,
      answers: debt as MeansDebtAnswers,
    })),
    ...spouseLoanViews(page, state)
      .filter((loanView) => loanView.identityGiven)
      .map((loanView) => ({
        key: loanView.loan._key,
        ref: loanView.loan.ref,
        prefix: debtPrefix(loanView.loan.ref),
        heading: spouseLoanHeading(debtName(loanView.creditor)),
        creditor: debtName(loanView.creditor),
        property: loanView.property,
        monthlyPayment: null,
        answers: loanView.loan as MeansDebtAnswers,
      })),
  ];
  const changeDebt = (key: string, change: Partial<MeansDebtAnswers>) =>
    edit((current) => ({
      ...current,
      debts: current.debts.map((debt) => (debt.ref === key ? { ...debt, ...change } : debt)),
      answers: {
        ...current.answers,
        spouse_loans: current.answers.spouse_loans.map((loan) =>
          loan._key === key ? { ...loan, ...change } : loan
        ),
      },
    }));

  // Priority: a changed result, then an intake that changed under the step, then the gap. A step
  // nobody began says nothing about a gap until Continue is pressed.
  const shownGap = view.pressed || anythingAnswered(state) ? (browserGap ?? page.gap) : null;
  const gapText =
    view.notice === 'changed'
      ? MEANS_RESULT_CHANGED
      : view.notice === 'updated'
        ? MEANS_PAGE_UPDATED
        : shownGap;

  return (
    <>
      <MeansResult
        page={page}
        linkToLine43={linkToLine43}
        onGoToDebts={() => onGoToStep('debts')}
        ref={resultRef}
      />
      <p>{MEANS_PAGE_INTRO}</p>
      <p>{MEANS_PAGE_AGES}</p>

      <div className="fee-waiver-question">
        {together && (
          <div className="means-line">
            <YesNoThenDetails
              question={FORM_122A2_LINE_3_QUESTION}
              name="means_line_3"
              value={answers.line_3_answer}
              note={FORM_122A2_LINE_3_EXAMPLE}
              onChange={(next) =>
                edit((current) => ({
                  ...current,
                  answers: {
                    ...current.answers,
                    line_3_answer: next,
                  },
                }))
              }
            />
            {answers.line_3_answer === 'yes' && (
              <>
                {answers.line_3_rows.map((row, index) => (
                  <fieldset key={row._key} className="form-field fee-waiver-question">
                    <legend className="form-label">
                      {MEANS_ROW_LEGEND.replace('{n}', String(index + 1))}
                    </legend>
                    <FormField
                      label={FORM_122A2_LINE_3_PURPOSE}
                      name={`means_line_3_${index}_purpose`}
                      value={row.purpose}
                      maxLength={200}
                      error={fieldErrors[`line_3:${row._key}`]}
                      onChange={(event) => {
                        clearFieldError(`line_3:${row._key}`);
                        edit((current) => ({
                          ...current,
                          answers: {
                            ...current.answers,
                            line_3_rows: current.answers.line_3_rows.map((own) =>
                              own._key === row._key ? { ...own, purpose: event.target.value } : own
                            ),
                          },
                        }));
                      }}
                    />
                    <AmountBox
                      name={`means_line_3_${index}_amount`}
                      label={FORM_122A2_LINE_3_AMOUNT}
                      value={row.amount}
                      onChange={(value) =>
                        edit((current) => ({
                          ...current,
                          answers: {
                            ...current.answers,
                            line_3_rows: current.answers.line_3_rows.map((own) =>
                              own._key === row._key ? { ...own, amount: value } : own
                            ),
                          },
                        }))
                      }
                    />
                    <Button
                      type="button"
                      variant="outline"
                      onClick={() =>
                        edit((current) => ({
                          ...current,
                          answers: {
                            ...current.answers,
                            line_3_rows: current.answers.line_3_rows.filter(
                              (own) => own._key !== row._key
                            ),
                          },
                        }))
                      }
                    >
                      {MEANS_REMOVE_ROW.replace('{n}', String(index + 1))}
                    </Button>
                  </fieldset>
                ))}
                {answers.line_3_rows.length < MAX_LIST_ROWS && (
                  <Button type="button" variant="outline" onClick={addRow}>
                    {MEANS_ADD_ROW}
                  </Button>
                )}
              </>
            )}
          </div>
        )}

        {together && (
          <SpouseBlock
            page={page}
            answers={answers}
            edit={edit}
            nextKey={nextKey}
            boxErrors={fieldErrors}
            clearBoxError={clearFieldError}
          />
        )}

        {listedVehicles.length > 0 && (
          <div className="means-line">
            <p className="form-label">{FORM_122A2_LINE_11}</p>
            {listedVehicles.map((vehicle) => {
              // A spouse's claim is on its row, so a new row's claim travels with it
              const spouseRow = vehicle.spouse
                ? answers.spouse_vehicles.find((row) => row.ref === vehicle.ref)
                : undefined;
              return (
                <YesNoThenDetails
                  key={spouseRow?._key ?? vehicle.ref}
                  question={fill(FORM_122A2_VEHICLE_CLAIM, { name: vehicle.name })}
                  name={`means_vehicle_${vehicle.ref.replace('asset-', '').replace('-', '_')}_claimed`}
                  value={
                    spouseRow ? spouseRow.claimed : (answers.vehicle_claims[vehicle.ref] ?? null)
                  }
                  onChange={(next) =>
                    edit((current) =>
                      spouseRow
                        ? {
                            ...current,
                            answers: {
                              ...current.answers,
                              spouse_vehicles: current.answers.spouse_vehicles.map((row) =>
                                row._key === spouseRow._key ? { ...row, claimed: next } : row
                              ),
                            },
                          }
                        : {
                            ...current,
                            // The server replaces the claims whole: every other claim goes with this one
                            answers: {
                              ...current.answers,
                              vehicle_claims: {
                                ...current.answers.vehicle_claims,
                                [vehicle.ref]: next,
                              },
                            },
                          }
                    )
                  }
                />
              );
            })}
            {candidates !== null && candidates.length > 2 && (
              <>
                <p className="form-help-text">{FORM_122A2_VEHICLE_LIMIT}</p>
                {slotSelect(0)}
                {slotSelect(1)}
              </>
            )}
          </div>
        )}

        {claimedVehicle && optInLine('15')}

        <p className="form-help-text">{FORM_122A2_PART_2_AVERAGE}</p>
        <p className="form-help-text">{FORM_122A2_PART_2_LINE_3}</p>
        {together && <p className="form-help-text">{FORM_122A2_PART_2_YOU}</p>}

        {PLAIN_LINES.filter((line) => line !== '23').map(plainLine)}
        {optInLine('22')}
        {plainLine('23')}

        {optInLine(
          '25',
          <>
            <AmountBox
              name="means_line_25_health"
              label={FORM_122A2_LINE_25_HEALTH}
              value={answers.line_25_health}
              onChange={(value) => setAmount('line_25_health', value)}
            />
            <AmountBox
              name="means_line_25_disability"
              label={FORM_122A2_LINE_25_DISABILITY}
              value={answers.line_25_disability}
              onChange={(value) => setAmount('line_25_disability', value)}
            />
            <AmountBox
              name="means_line_25_hsa"
              label={FORM_122A2_LINE_25_HSA}
              value={answers.line_25_hsa}
              onChange={(value) => setAmount('line_25_hsa', value)}
            />
            <YesNoThenDetails
              question={FORM_122A2_LINE_25_SPENDS}
              name="means_line_25_spends"
              value={answers.line_25_spends}
              onChange={(next) => setAnswer('line_25_spends', next)}
            />
            {answers.line_25_spends === 'no' && (
              <AmountBox
                name="means_line_25_actual"
                label={FORM_122A2_LINE_25_ACTUAL}
                value={answers.line_25_actual}
                onChange={(value) => setAmount('line_25_actual', value)}
              />
            )}
          </>
        )}

        {OPT_IN_LINES.filter((line) => line !== '22').map((line) =>
          optInLine(line, undefined, line === '27' ? MEANS_LINE_27_NOTE : undefined)
        )}

        <DebtQuestions items={debtItems} lines={lines} onChange={changeDebt} />

        <div className="means-line">
          <YesNoThenDetails
            question={FORM_122A2_LINE_34}
            name="means_line_34"
            value={answers.line_34_answer}
            onChange={(next) => setAnswer('line_34_answer', next)}
          />
          {answers.line_34_answer === 'yes' &&
            debtItems
              .filter((item) => (lines[item.ref] ?? null) !== null)
              .map((item) => (
                <div key={item.key}>
                  <YesNoThenDetails
                    question={fill(FORM_122A2_LINE_34_DEBT, { name: item.creditor })}
                    name={`${item.prefix}_support`}
                    value={item.answers.necessary_for_support}
                    onChange={(next) => changeDebt(item.key, { necessary_for_support: next })}
                  />
                  {item.answers.necessary_for_support === 'yes' && (
                    <AmountBox
                      name={`${item.prefix}_cure`}
                      label={FORM_122A2_LINE_34_CURE}
                      value={item.answers.cure}
                      onChange={(value) => changeDebt(item.key, { cure: value })}
                    />
                  )}
                </div>
              ))}
        </div>

        {information !== null && information.line_35 !== null && (
          <p className="form-help-text">
            {fill(MEANS_LINE_35, { amount: dollars(information.line_35) })}
          </p>
        )}

        <div className="means-line">
          <YesNoThenDetails
            question={FORM_122A2_LINE_36}
            name="means_line_36"
            value={answers.line_36_answer}
            onChange={(next) => setAnswer('line_36_answer', next)}
          />
          <p className="form-help-text">
            <a
              href="https://www.uscourts.gov/court-programs/bankruptcy/bankruptcy-basics"
              target="_blank"
              rel="noopener noreferrer"
            >
              {MEANS_LINE_36_LINK}
            </a>
          </p>
          {information && (
            <>
              <p className="form-help-text">
                {fill(MEANS_LINE_36_LIMITS, {
                  date: formatIsoDate(information.limits.effective_date),
                  unsecured: wholeDollars(information.limits.unsecured),
                  secured: wholeDollars(information.limits.secured),
                })}
              </p>
              <p className="form-help-text">
                {fill(MEANS_LINE_36_TOTALS, {
                  ef: dollars(information.totals.unsecured),
                  d: dollars(information.totals.secured),
                })}
              </p>
            </>
          )}
          <p className="form-help-text">{MEANS_LINE_36_OTHER_RULES}</p>
          {answers.line_36_answer === 'yes' && (
            <>
              <AmountBox
                name="means_line_36_payment"
                label={FORM_122A2_LINE_36_PAYMENT}
                value={answers.line_36_payment}
                onChange={(value) => setAmount('line_36_payment', value)}
              />
              {information && (
                <>
                  <p className="form-help-text">
                    {fill(MEANS_LINE_36_MULTIPLIER, { m: information.multiplier })}
                  </p>
                  {answers.line_36_payment !== null && (
                    <p className="form-help-text">
                      {fill(MEANS_LINE_36_PRODUCT, {
                        m: information.multiplier,
                        payment: dollars(answers.line_36_payment),
                        product: dollars(
                          planProduct(answers.line_36_payment, information.multiplier)
                        ),
                      })}
                    </p>
                  )}
                </>
              )}
            </>
          )}
        </div>

        <div className="means-line">
          <Line43
            answers={answers}
            onChange={(change) =>
              edit((current) => ({ ...current, answers: change(current.answers) }))
            }
            outcome={page.outcome}
            line39c={information?.line_39c ?? null}
            savedAbove={aboveLine43(state) === view.savedAbove}
            refusals={fieldErrors}
            clearRefusal={clearFieldError}
            nextKey={nextKey}
            legendRef={line43Ref}
            sessionId={view.sessionId ?? 0}
            polishAvailable={page.polish_available}
            setRefusal={setFieldError}
          />
        </div>
      </div>

      {/* A status, not an alert. It stays mounted because a screen reader may not read a status
          region that arrives with its text. */}
      <div role="status">
        {gapText !== null && (
          <div className="info-box">
            <p className="info-message">{gapText}</p>
          </div>
        )}
      </div>

      {view.saveFailed && (
        <div className="filing-fee-error" role="alert">
          <p>{MEANS_PAGE_SAVE_FAILED}</p>
        </div>
      )}
    </>
  );
}
