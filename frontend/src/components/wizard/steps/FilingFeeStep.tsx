/**
 * Filing fee step (wizard step 12): Form 101 line 8, which every filer answers. Beside it, as
 * information, the court's limit and the filer's own 103B figure; the court decides. Under
 * installments it asks Form 103A's payment schedule and holds Continue while the schedule has a
 * gap (H3); under the waiver it asks 103B lines 4, 5, 7, 9 and 17-19.
 *
 * The step's hook holds the answers and saves them; the wizard draws the page's heading
 * structure, Continue and the disclaimer.
 */

import { Button, FormTextarea } from '../../common';
import { FILING_FEE_TEXT_LIMITS } from '../../../constants/filingFee';
import { WIZARD_STEPS } from '../../../constants/wizardSteps';
import {
  FEE_LAW_SENTENCE,
  LINE_8_LABEL,
  PAYMENT_CHOICE_WORDS,
  WAIVER_IDENTIFY_WHO,
  WAIVER_LINE_4_EXPLAIN,
  WAIVER_LINE_4_QUESTION,
  WAIVER_LINE_5_QUESTION,
  WAIVER_LINE_7_QUESTION,
  WAIVER_LINE_9_EXPLAIN,
  WAIVER_LINE_9_QUESTION,
} from '../../../constants/formText';
import {
  FEE_COURT_DECIDES,
  FEE_FIGURE_LEAD,
  FEE_GUIDELINE_LEAD,
  FEE_INCOME_GAP,
  FEE_LIMIT_LEAD,
  FEE_LINE_5_NOTE,
  FEE_NO_TABLE,
  FEE_OTHER_LINES_NOTE,
  FEE_READ_FAILED,
  FILING_FEE_TITLE,
  LOADING_YOUR_INFORMATION,
} from '../../../constants/copy';
import { formatIsoDate } from '../../../utils/formatIsoDate';
import type { useFilingFeeStep, FilingFeeAnswers } from '../../../hooks/useFilingFeeStep';
import type { PaymentChoice, YesNo } from '../../../types/api';
import { InstallmentRows } from '../../../pages/filingFee/InstallmentRows';
import { PaymentLines } from '../../../pages/filingFee/PaymentLines';

// 103B lines 4, 7 and 9: a Yes/No answer and the text its Yes asks for
type WaiverQuestion = {
  legend: string;
  answer: 'income_change_answer' | 'others_covered_answer' | 'expense_change_answer';
  text: 'income_change_explanation' | 'others_covered_who' | 'expense_change_explanation';
  textLabel: string;
};

const LINE_4: WaiverQuestion = {
  legend: WAIVER_LINE_4_QUESTION,
  answer: 'income_change_answer',
  text: 'income_change_explanation',
  textLabel: WAIVER_LINE_4_EXPLAIN,
};
const LINE_7: WaiverQuestion = {
  legend: WAIVER_LINE_7_QUESTION,
  answer: 'others_covered_answer',
  text: 'others_covered_who',
  textLabel: WAIVER_IDENTIFY_WHO,
};
const LINE_9: WaiverQuestion = {
  legend: WAIVER_LINE_9_QUESTION,
  answer: 'expense_change_answer',
  text: 'expense_change_explanation',
  textLabel: WAIVER_LINE_9_EXPLAIN,
};

const CHOICES: PaymentChoice[] = ['pay_in_full', 'installments', 'waiver'];

const money = (amount: string) =>
  new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' }).format(Number(amount));

const incomeStep = WIZARD_STEPS.find((s) => s.key === 'income_info')!;

interface FilingFeeStepProps {
  step: ReturnType<typeof useFilingFeeStep>;
  onGoToStep: (key: string) => void;
}

export function FilingFeeStep({ step, onGoToStep }: FilingFeeStepProps) {
  const { state, filedAndUnchanged, scheduleUnchanged, set, setLine, changeRows, newKey } =
    step.view;

  const yesNoQuestion = (a: FilingFeeAnswers, q: WaiverQuestion) => (
    <fieldset className="form-field fee-waiver-question">
      <legend className="form-label">{q.legend}</legend>
      {(['no', 'yes'] as YesNo[]).map((value) => (
        <label key={value} className="fee-waiver-checkbox">
          <input
            type="radio"
            name={q.answer}
            value={value}
            checked={a[q.answer] === value}
            onChange={() => set(q.answer, value)}
          />{' '}
          {value === 'yes' ? 'Yes' : 'No'}
        </label>
      ))}
      {a[q.answer] === 'yes' && (
        <FormTextarea
          name={q.text}
          label={q.textLabel}
          value={a[q.text]}
          maxLength={FILING_FEE_TEXT_LIMITS[q.text]}
          onChange={(e) => set(q.text, e.target.value)}
        />
      )}
    </fieldset>
  );

  return (
    // Not `filing-fee-page`: that class is a page's own 640px column and padding, and the wizard
    // already pads and centres its column
    <div className="wizard-endpoint-step">
      <h3>{FILING_FEE_TITLE}</h3>
      {step.read !== 'pending' && <p>{FEE_LAW_SENTENCE}</p>}

      {step.read === 'failed' && (
        <div className="filing-fee-error">
          <p role="alert">{FEE_READ_FAILED}</p>
          <Button type="button" onClick={step.retry}>
            Try again
          </Button>
        </div>
      )}

      {step.read === 'done' && state && (
        <>
          {state.information && (
            <>
              <p>{`${FEE_LIMIT_LEAD} ${state.information.family_size}: ${money(state.information.limit_monthly)} a month.`}</p>
              <p>{`${FEE_GUIDELINE_LEAD} ${state.information.guideline.year}, published ${formatIsoDate(state.information.guideline.effective_date)}.`}</p>
              <p>{`${FEE_FIGURE_LEAD} ${money(state.information.family_income_monthly)} a month.`}</p>
            </>
          )}
          {state.informationGap === 'income' && (
            <>
              <p>{FEE_INCOME_GAP}</p>
              <p>
                <Button type="button" onClick={() => onGoToStep(incomeStep.key)}>
                  {`Go to ${incomeStep.label}`}
                </Button>
              </p>
            </>
          )}
          {state.informationGap === 'no_table' && <p>{FEE_NO_TABLE}</p>}
          <p>{FEE_COURT_DECIDES}</p>

          <fieldset className="form-field fee-waiver-question">
            <legend className="form-label">{LINE_8_LABEL}</legend>
            {CHOICES.map((choice) => (
              <label key={choice} className="fee-waiver-checkbox">
                <input
                  type="radio"
                  name="payment_choice"
                  value={choice}
                  checked={state.answers.payment_choice === choice}
                  onChange={() => set('payment_choice', choice)}
                />{' '}
                {PAYMENT_CHOICE_WORDS[choice]}
              </label>
            ))}
          </fieldset>

          {state.answers.payment_choice === 'installments' && (
            <InstallmentRows
              rows={state.rows}
              onRowsChange={changeRows}
              fee={state.fee}
              fillDate={state.fillDate}
              serverGaps={state.serverGaps}
              hideReasons={filedAndUnchanged}
              storedUnchanged={scheduleUnchanged}
              newKey={newKey}
            />
          )}

          {state.answers.payment_choice === 'waiver' && (
            <>
              {yesNoQuestion(state.answers, LINE_4)}
              <FormTextarea
                name="installments_explanation"
                label={WAIVER_LINE_5_QUESTION}
                helpText={FEE_LINE_5_NOTE}
                value={state.answers.installments_explanation}
                maxLength={FILING_FEE_TEXT_LIMITS.installments_explanation}
                onChange={(e) => set('installments_explanation', e.target.value)}
              />
              {yesNoQuestion(state.answers, LINE_7)}
              {yesNoQuestion(state.answers, LINE_9)}
              <PaymentLines
                answers={state.answers}
                onChange={setLine}
                serverErrors={state.amountErrors}
              />
              <p className="form-help-text">{FEE_OTHER_LINES_NOTE}</p>
            </>
          )}

          {state.message && (
            <div className="filing-fee-error" role="alert">
              <p>{state.message}</p>
            </div>
          )}
        </>
      )}

      {/* Always mounted, so a screen reader hears what Continue waits for when it appears. While
          the answers are being read it holds the wizard's own loading sentence. */}
      <p role="status">
        {step.read === 'pending'
          ? LOADING_YOUR_INFORMATION
          : step.read === 'done'
            ? step.gate
            : null}
      </p>
    </div>
  );
}
