import { useEffect, useRef, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useIntake } from '../context/IntakeContext';
import { api, APIClientError } from '../api/client';
import { Button, FormTextarea } from '../components/common';
import { UPLDisclaimer } from '../components/compliance';
import { UPL_WIZARD_DISCLAIMER } from '../constants/upl';
import { FILING_FEE_TEXT_LIMITS } from '../constants/filingFee';
import { WIZARD_STEPS } from '../constants/wizardSteps';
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
} from '../constants/formText';
import {
  FEE_CHOICE_MISSING,
  FEE_COURT_DECIDES,
  FEE_FIGURE_LEAD,
  FEE_GUIDELINE_LEAD,
  FEE_INCOME_GAP,
  FEE_LIMIT_LEAD,
  FEE_LINE_5_NOTE,
  FEE_NO_TABLE,
  FEE_OTHER_LINES_NOTE,
  FEE_READ_FAILED,
  FEE_SAVE_FAILED,
  FILING_FEE_TITLE,
} from '../constants/copy';
import { formatIsoDate } from '../utils/formatIsoDate';
import type { FilingFee, PaymentChoice, YesNo } from '../types/api';
import { InstallmentRows, type ServerGaps } from './filingFee/InstallmentRows';
import { PaymentLines, paymentAmountError, paymentLinesBody } from './filingFee/PaymentLines';
import { scheduleGaps, sentInstallments, type InstallmentRow } from './filingFee/installmentGaps';

// The filer's answers; the information, the fee and the day are the server's and never sent
type Answers = Omit<
  FilingFee,
  'information' | 'information_gap' | 'fee' | 'fill_date' | 'form_103a_filed'
>;

// Form 103B lines 17-19's "How much" boxes, which a 400 can name
type AmountKey = 'paid_amount' | 'promised_amount' | 'someone_paid_amount';
const AMOUNT_KEYS: AmountKey[] = ['paid_amount', 'promised_amount', 'someone_paid_amount'];

const NO_SERVER_GAPS: ServerGaps = { byKey: {}, total: [] };

const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null && !Array.isArray(value);
const isWords = (value: unknown): value is string[] =>
  Array.isArray(value) && value.every((item) => typeof item === 'string');

/**
 * What a failed save says, placed where the filer can act on it: an `installments` list beside
 * the total, its `"<i>"` messages beside the screen row the save's `keys` name (nothing for a row
 * removed meanwhile), and an amount's beside its box. `other` is true when the failure says
 * anything else, so only the save-failed sentence can tell the filer about it (R-33).
 */
function readRefusal(
  caught: unknown,
  keys: string[]
): { gaps: ServerGaps; amounts: Partial<Record<AmountKey, string>>; other: boolean } {
  const gaps: ServerGaps = { byKey: {}, total: [] };
  const amounts: Partial<Record<AmountKey, string>> = {};
  if (!(caught instanceof APIClientError) || caught.statusCode !== 400 || !caught.body) {
    return { gaps, amounts, other: true };
  }
  let other = false;
  for (const [name, value] of Object.entries(caught.body)) {
    if (name === 'installments' && isWords(value)) {
      gaps.total = value;
    } else if (name === 'installments' && isRecord(value)) {
      for (const [index, words] of Object.entries(value)) {
        const key = keys[Number(index)];
        if (key === undefined || !isWords(words)) other = true;
        else gaps.byKey[key] = words;
      }
    } else if ((AMOUNT_KEYS as string[]).includes(name) && isWords(value) && value.length > 0) {
      amounts[name as AmountKey] = value[0];
    } else {
      other = true;
    }
  }
  return { gaps, amounts, other };
}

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

/**
 * Form 101 line 8, which every filer answers after Complete (3f spec §6). Beside it, as
 * information, the court's limit and the filer's own 103B figure; the court decides. Under
 * installments it asks Form 103A's payment schedule and holds Continue while the schedule has a
 * gap (H3); under the waiver it asks 103B lines 4, 5, 7, 9 and 17-19. Continues to the exemptions
 * page.
 */
export function FilingFeePage() {
  const navigate = useNavigate();
  const { session } = useIntake();
  const sessionId = session?.id;

  const [answers, setAnswers] = useState<Answers | null>(null);
  const [information, setInformation] = useState<FilingFee['information']>(null);
  const [informationGap, setInformationGap] = useState<FilingFee['information_gap']>(null);
  // The fee in force and the day the server checks the schedule against (R-32)
  const [fee, setFee] = useState<FilingFee['fee']>(null);
  const [fillDate, setFillDate] = useState('');
  const [rows, setRows] = useState<InstallmentRow[]>([]);
  // The rows as they loaded, and whether Form 103A is filed: a filed form is never checked
  // again, so an unchanged schedule holds nothing and is not sent (FR-1 (c), owner H14)
  const [loadedRows, setLoadedRows] = useState<InstallmentRow[]>([]);
  const [form103aFiled, setForm103aFiled] = useState(false);
  const newRows = useRef(0);
  const [serverGaps, setServerGaps] = useState<ServerGaps>(NO_SERVER_GAPS);
  const [amountErrors, setAmountErrors] = useState<Partial<Record<AmountKey, string>>>({});
  const [read, setRead] = useState<'pending' | 'done' | 'failed'>('pending');
  const [readAttempt, setReadAttempt] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [isSaving, setIsSaving] = useState(false);

  // A new row's browser-only key, from a counter (no crypto.randomUUID, which plain HTTP lacks)
  const newKey = () => {
    newRows.current += 1;
    return `new-${newRows.current}`;
  };

  // The questions wait for the saved answers: a blank page sent over them would undo them
  useEffect(() => {
    if (sessionId == null) return;
    let cancelled = false;
    api.intake.filingFee
      .get(sessionId)
      .then((saved) => {
        if (cancelled) return;
        const {
          information: info,
          information_gap: gap,
          fee: feeRow,
          fill_date,
          form_103a_filed,
          ...rest
        } = saved;
        setAnswers(rest);
        setForm103aFiled(form_103a_filed);
        setInformation(info);
        setInformationGap(gap);
        setFee(feeRow);
        setFillDate(fill_date);
        // A stored schedule loads as it is, with no blank row added; none stored starts one empty
        let loaded: InstallmentRow[];
        if (rest.installments) {
          loaded = rest.installments.map((row, i) => ({ _key: `loaded-${i}`, ...row }));
        } else {
          newRows.current += 1;
          loaded = [{ _key: `new-${newRows.current}` }];
        }
        setRows(loaded);
        setLoadedRows(loaded);
        setRead('done');
      })
      .catch(() => {
        if (!cancelled) setRead('failed');
      });

    return () => {
      cancelled = true;
    };
  }, [sessionId, readAttempt]);

  const handleRetry = () => {
    setRead('pending');
    setReadAttempt((attempt) => attempt + 1);
  };

  // Each control sets only its own key. Changing the choice clears nothing, so answers typed
  // under the waiver come back when it is picked again (§4).
  const set = <K extends keyof Answers>(key: K, value: Answers[K]) =>
    setAnswers((current) => (current ? { ...current, [key]: value } : current));

  // A 103B amount's server reason goes once that amount changes, as a row's does (Ruling 4h-16)
  const setLine = <K extends keyof Answers>(key: K, value: Answers[K]) => {
    if ((AMOUNT_KEYS as string[]).includes(key)) {
      setAmountErrors((current) => {
        const next = { ...current };
        delete next[key as AmountKey];
        return next;
      });
    }
    set(key, value);
  };

  // A row's server reason goes once that row changes or is removed (Ruling 4h-16); an unchanged
  // row keeps its object, so a changed one is a new object under the same key
  const changeRows = (next: InstallmentRow[]) => {
    setServerGaps((current) => {
      const byKey = { ...current.byKey };
      for (const key of Object.keys(byKey)) {
        const before = rows.find((row) => row._key === key);
        const after = next.find((row) => row._key === key);
        if (before !== after) delete byKey[key];
      }
      return { ...current, byKey };
    });
    setRows(next);
  };

  // Only what the choice shows is sent. A text behind No is left out, so the server keeps it.
  // Under installments the schedule always goes, null with no row left, which clears a stored one;
  // under any other choice it stays out, so a stored schedule is kept (R-34). `keys` names the
  // screen row of each payment sent.
  // With Form 103A filed and the schedule as it loaded, the schedule stays out too (Ruling
  // 4h-FR1-3: any difference from what loaded, retyped values included, is a change and is checked
  // whole).
  const filedAndUnchanged =
    form103aFiled &&
    JSON.stringify(sentInstallments(rows).sent) ===
      JSON.stringify(sentInstallments(loadedRows).sent);

  const requestBody = (a: Answers): { body: Partial<Answers>; keys: string[] } => {
    if (a.payment_choice === 'installments') {
      if (filedAndUnchanged) return { body: { payment_choice: a.payment_choice }, keys: [] };
      const { sent, keys } = sentInstallments(rows);
      return { body: { payment_choice: a.payment_choice, installments: sent }, keys };
    }
    if (a.payment_choice !== 'waiver')
      return { body: { payment_choice: a.payment_choice }, keys: [] };
    const body: Partial<Answers> = {
      payment_choice: a.payment_choice,
      income_change_answer: a.income_change_answer,
      installments_explanation: a.installments_explanation,
      others_covered_answer: a.others_covered_answer,
      expense_change_answer: a.expense_change_answer,
    };
    for (const q of [LINE_4, LINE_7, LINE_9]) {
      if (a[q.answer] === 'yes') body[q.text] = a[q.text];
    }
    return { body: { ...body, ...paymentLinesBody(a) }, keys: [] };
  };

  const handleContinue = async () => {
    if (sessionId == null || !answers) return;
    if (!answers.payment_choice) {
      setError(FEE_CHOICE_MISSING);
      return;
    }
    const { body, keys } = requestBody(answers);
    // The server's last reasons go as the next save is sent (Ruling 4h-16)
    setServerGaps(NO_SERVER_GAPS);
    setAmountErrors({});
    setIsSaving(true);
    setError(null);
    try {
      await api.intake.filingFee.put(sessionId, body);
      // The exemptions page comes next, then the 122A-2 page or the forms dashboard (DIG-149)
      navigate('/exemptions');
    } catch (caught) {
      const { gaps, amounts, other } = readRefusal(caught, keys);
      setServerGaps(gaps);
      setAmountErrors(amounts);
      const placed =
        gaps.total.length > 0 ||
        Object.keys(gaps.byKey).length > 0 ||
        Object.keys(amounts).length > 0;
      if (other || !placed) setError(FEE_SAVE_FAILED);
    } finally {
      setIsSaving(false);
    }
  };

  // Continue waits while the choice shown has a gap: a schedule with one (an empty schedule saves,
  // H3), or a lines 17-19 amount the form can't print under its line's Yes (Ruling 4h-15). Under
  // any other choice a stored schedule, stale or broken, holds nothing.
  const held = (a: Answers): boolean => {
    if (a.payment_choice === 'installments') {
      if (filedAndUnchanged) return false;
      const { sent } = sentInstallments(rows);
      return sent !== null && scheduleGaps(sent, fillDate, fee?.amount ?? null).length > 0;
    }
    if (a.payment_choice === 'waiver') {
      const lines = paymentLinesBody(a);
      return AMOUNT_KEYS.some((key) => {
        const amount = lines[key];
        return amount !== undefined && paymentAmountError(amount) !== null;
      });
    }
    return false;
  };

  const yesNoQuestion = (a: Answers, q: WaiverQuestion) => (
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
    <main className="filing-fee-page">
      <h1>{FILING_FEE_TITLE}</h1>
      <p>{FEE_LAW_SENTENCE}</p>
      <UPLDisclaimer text={UPL_WIZARD_DISCLAIMER} variant="inline" />

      {read === 'failed' && (
        <div className="filing-fee-error">
          <p role="alert">{FEE_READ_FAILED}</p>
          <Button type="button" onClick={handleRetry}>
            Try again
          </Button>
        </div>
      )}

      {read === 'done' && answers && (
        <>
          {information && (
            <>
              <p>{`${FEE_LIMIT_LEAD} ${information.family_size}: ${money(information.limit_monthly)} a month.`}</p>
              <p>{`${FEE_GUIDELINE_LEAD} ${information.guideline.year}, published ${formatIsoDate(information.guideline.effective_date)}.`}</p>
              <p>{`${FEE_FIGURE_LEAD} ${money(information.family_income_monthly)} a month.`}</p>
            </>
          )}
          {informationGap === 'income' && (
            <>
              <p>{FEE_INCOME_GAP}</p>
              <p>
                <Link to={`/intake?step=${incomeStep.key}`}>{`Go to ${incomeStep.label}`}</Link>
              </p>
            </>
          )}
          {informationGap === 'no_table' && <p>{FEE_NO_TABLE}</p>}
          <p>{FEE_COURT_DECIDES}</p>

          <fieldset className="form-field fee-waiver-question">
            <legend className="form-label">{LINE_8_LABEL}</legend>
            {CHOICES.map((choice) => (
              <label key={choice} className="fee-waiver-checkbox">
                <input
                  type="radio"
                  name="payment_choice"
                  value={choice}
                  checked={answers.payment_choice === choice}
                  onChange={() => set('payment_choice', choice)}
                />{' '}
                {PAYMENT_CHOICE_WORDS[choice]}
              </label>
            ))}
          </fieldset>

          {answers.payment_choice === 'installments' && (
            <InstallmentRows
              rows={rows}
              onRowsChange={changeRows}
              fee={fee}
              fillDate={fillDate}
              serverGaps={serverGaps}
              hideReasons={filedAndUnchanged}
              newKey={newKey}
            />
          )}

          {answers.payment_choice === 'waiver' && (
            <>
              {yesNoQuestion(answers, LINE_4)}
              <FormTextarea
                name="installments_explanation"
                label={WAIVER_LINE_5_QUESTION}
                helpText={FEE_LINE_5_NOTE}
                value={answers.installments_explanation}
                maxLength={FILING_FEE_TEXT_LIMITS.installments_explanation}
                onChange={(e) => set('installments_explanation', e.target.value)}
              />
              {yesNoQuestion(answers, LINE_7)}
              {yesNoQuestion(answers, LINE_9)}
              <PaymentLines answers={answers} onChange={setLine} serverErrors={amountErrors} />
              <p className="form-help-text">{FEE_OTHER_LINES_NOTE}</p>
            </>
          )}

          {error && (
            <div className="filing-fee-error" role="alert">
              <p>{error}</p>
            </div>
          )}

          <Button type="button" onClick={handleContinue} disabled={isSaving || held(answers)}>
            Continue
          </Button>
        </>
      )}
    </main>
  );
}
