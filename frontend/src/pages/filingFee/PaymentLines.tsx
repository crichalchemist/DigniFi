import { FormField } from '../../components/common';
import { FILING_FEE_TEXT_LIMITS } from '../../constants/filingFee';
import { FEE_AMOUNT_SHAPE, FEE_NAME_BOX_ROOM } from '../../constants/copy';
import {
  WAIVER_CHECK_ALL,
  WAIVER_LINE_17_HOW_MUCH,
  WAIVER_LINE_17_QUESTION,
  WAIVER_LINE_17_WHOM,
  WAIVER_LINE_18_HOW_MUCH,
  WAIVER_LINE_18_QUESTION,
  WAIVER_LINE_18_WHOM,
  WAIVER_LINE_19_HOW_MUCH,
  WAIVER_LINE_19_QUESTION,
  WAIVER_LINE_19_WHO_PAID,
  WAIVER_LINE_19_WHO_WAS_PAID,
  WAIVER_PART_4,
  WAIVER_PAYER_CHOICES,
  WAIVER_SERVICE_CHOICES,
} from '../../constants/formText';
import type { FilingFee, YesNo } from '../../types/api';
import { isPlainAmount } from '../../components/wizard/steps/affairs/affairsGaps';
import { fill } from '../../components/wizard/steps/assets/assetGaps';

/** Form 103B lines 17-19's 14 columns on the filing-fee record */
export type PaymentLineKey =
  | 'paid_anyone_answer'
  | 'paid_whom'
  | 'paid_other_name'
  | 'paid_amount'
  | 'promised_to_pay_answer'
  | 'promised_whom'
  | 'promised_other_name'
  | 'promised_amount'
  | 'someone_paid_answer'
  | 'someone_paid_whom'
  | 'someone_paid_other_name'
  | 'someone_paid_by'
  | 'someone_paid_by_other_name'
  | 'someone_paid_amount';

type Lines = Pick<FilingFee, PaymentLineKey>;
type AmountKey = 'paid_amount' | 'promised_amount' | 'someone_paid_amount';
type ListKey = 'paid_whom' | 'promised_whom' | 'someone_paid_whom' | 'someone_paid_by';
type NameKey =
  | 'paid_other_name'
  | 'promised_other_name'
  | 'someone_paid_other_name'
  | 'someone_paid_by_other_name';

// A "How much" box's column holds 16 characters (FilingFee's paid_amount and its twins)
const AMOUNT_COLUMN = 16;
const SOMEONE_ELSE = 'someone_else';

// One tick list: its column, its legend, and its boxes' values beside the words the form prints
// for them, in the form's order (the server's FilingFee.SERVICE_CHOICES and PAYER_CHOICES)
interface TickList {
  key: ListKey;
  legend: string;
  values: readonly string[];
  words: readonly string[];
  // The name box its "Someone else" opens
  name: NameKey;
}

interface Line {
  answer: 'paid_anyone_answer' | 'promised_to_pay_answer' | 'someone_paid_answer';
  question: string;
  lists: TickList[];
  amount: AmountKey;
  howMuch: string;
}

const SERVICES = ['attorney', 'preparer', SOMEONE_ELSE] as const;
const PAYERS = ['parent', 'sibling', 'friend', 'clergy', SOMEONE_ELSE] as const;

// Lines 17, 18 and 19, in the form's order
const LINES: Line[] = [
  {
    answer: 'paid_anyone_answer',
    question: WAIVER_LINE_17_QUESTION,
    lists: [
      {
        key: 'paid_whom',
        legend: WAIVER_LINE_17_WHOM,
        values: SERVICES,
        words: WAIVER_SERVICE_CHOICES,
        name: 'paid_other_name',
      },
    ],
    amount: 'paid_amount',
    howMuch: WAIVER_LINE_17_HOW_MUCH,
  },
  {
    answer: 'promised_to_pay_answer',
    question: WAIVER_LINE_18_QUESTION,
    lists: [
      {
        key: 'promised_whom',
        legend: WAIVER_LINE_18_WHOM,
        values: SERVICES,
        words: WAIVER_SERVICE_CHOICES,
        name: 'promised_other_name',
      },
    ],
    amount: 'promised_amount',
    howMuch: WAIVER_LINE_18_HOW_MUCH,
  },
  {
    answer: 'someone_paid_answer',
    question: WAIVER_LINE_19_QUESTION,
    lists: [
      {
        key: 'someone_paid_whom',
        legend: WAIVER_LINE_19_WHO_WAS_PAID,
        values: SERVICES,
        words: WAIVER_SERVICE_CHOICES,
        name: 'someone_paid_other_name',
      },
      {
        key: 'someone_paid_by',
        legend: WAIVER_LINE_19_WHO_PAID,
        values: PAYERS,
        words: WAIVER_PAYER_CHOICES,
        name: 'someone_paid_by_other_name',
      },
    ],
    amount: 'someone_paid_amount',
    howMuch: WAIVER_LINE_19_HOW_MUCH,
  },
];

/**
 * FEE_AMOUNT_SHAPE for a "How much" the server would refuse: the server's rule (a plain amount no
 * longer than its column) on the value paymentLinesBody sends, which is trimmed. Blank is no gap.
 */
// eslint-disable-next-line react-refresh/only-export-components
export function paymentAmountError(value: string): string | null {
  const trimmed = value.trim();
  if (trimmed === '') return null;
  return isPlainAmount(trimmed) && trimmed.length <= AMOUNT_COLUMN ? null : FEE_AMOUNT_SHAPE;
}

/**
 * What the page sends for lines 17-19: the three answers as held, null while unanswered; under a
 * line's Yes its list or lists, each name only while its "Someone else" is ticked, and its amount
 * trimmed. Under a No nothing more goes, so what is stored there stays stored (R-34, Ruling 4h-15).
 */
// eslint-disable-next-line react-refresh/only-export-components
export function paymentLinesBody(a: Lines): Partial<FilingFee> {
  const body: Partial<FilingFee> = {};
  const put = <K extends PaymentLineKey>(key: K, value: FilingFee[K]) => {
    body[key] = value;
  };
  for (const line of LINES) {
    put(line.answer, a[line.answer]);
    if (a[line.answer] !== 'yes') continue;
    for (const list of line.lists) {
      const ticks = a[list.key] as string[] | null;
      put(list.key, a[list.key]);
      if (ticks?.includes(SOMEONE_ELSE)) put(list.name, a[list.name]);
    }
    put(line.amount, a[line.amount].trim());
  }
  return body;
}

interface PaymentLinesProps {
  answers: Lines;
  onChange: <K extends PaymentLineKey>(key: K, value: FilingFee[K]) => void;
  // The server's refusal of an amount, from the last save's 400
  serverErrors: Partial<Record<AmountKey, string>>;
}

/**
 * Form 103B Part 4, lines 17 to 19, in the form's words and order. A line's ticks, names and
 * amount show only under its Yes, a name only while its "Someone else" is ticked; what is kept
 * under a No stays stored and shows nothing (OC §1.2).
 */
export function PaymentLines({ answers, onChange, serverErrors }: PaymentLinesProps) {
  // Each list's column takes its own tick type; the list's values are that type's, in its order
  const setTicks = onChange as (key: ListKey, value: string[]) => void;

  const tickList = (list: TickList) => {
    const held = (answers[list.key] as string[] | null) ?? [];
    const roomId = `${list.name}-room`;
    const room = FILING_FEE_TEXT_LIMITS[list.name];
    return (
      <fieldset key={list.key} className="form-field">
        <legend className="form-label">{list.legend}</legend>
        <p className="form-help-text">{WAIVER_CHECK_ALL}</p>
        {list.values.map((value, i) => (
          <div key={value}>
            <label className="fee-waiver-checkbox">
              <input
                type="checkbox"
                name={`${list.key}_${value}`}
                checked={held.includes(value)}
                onChange={(e) =>
                  setTicks(
                    list.key,
                    e.target.checked ? [...held, value] : held.filter((tick) => tick !== value)
                  )
                }
              />{' '}
              {list.words[i]}
            </label>
            {value === SOMEONE_ELSE && held.includes(SOMEONE_ELSE) && (
              <div className="form-field">
                <input
                  type="text"
                  name={list.name}
                  className="form-input"
                  aria-label={list.words[i]}
                  aria-describedby={roomId}
                  maxLength={room}
                  value={answers[list.name]}
                  onChange={(e) => onChange(list.name, e.target.value)}
                />
                <p id={roomId} className="form-help-text">
                  {fill(FEE_NAME_BOX_ROOM, { room: String(room) })}
                </p>
              </div>
            )}
          </div>
        ))}
      </fieldset>
    );
  };

  return (
    <>
      <h2>{WAIVER_PART_4}</h2>
      {LINES.map((line) => (
        <fieldset key={line.answer} className="form-field fee-waiver-question">
          <legend className="form-label">{line.question}</legend>
          {(['no', 'yes'] as YesNo[]).map((value) => (
            <label key={value} className="fee-waiver-checkbox">
              <input
                type="radio"
                name={line.answer}
                value={value}
                checked={answers[line.answer] === value}
                onChange={() => onChange(line.answer, value)}
              />{' '}
              {value === 'yes' ? 'Yes' : 'No'}
            </label>
          ))}
          {answers[line.answer] === 'yes' && (
            <>
              {line.lists.map(tickList)}
              <FormField
                label={line.howMuch}
                name={line.amount}
                type="text"
                inputMode="decimal"
                autoComplete="off"
                maxLength={AMOUNT_COLUMN}
                value={answers[line.amount]}
                onChange={(e) => onChange(line.amount, e.target.value)}
                error={
                  paymentAmountError(answers[line.amount]) ?? serverErrors[line.amount] ?? undefined
                }
                // The step's Continue is held by this reason, so it can take focus (data-hold-reason)
                errorProps={
                  paymentAmountError(answers[line.amount]) === null
                    ? undefined
                    : { tabIndex: -1, 'data-hold-reason': true }
                }
              />
            </>
          )}
        </fieldset>
      ))}
    </>
  );
}
