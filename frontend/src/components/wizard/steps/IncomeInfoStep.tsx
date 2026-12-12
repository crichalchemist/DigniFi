/**
 * Income Info Step - Monthly income collection
 *
 * Trauma-informed design:
 * - Non-judgmental language about income sources
 * - Clear explanations of why each field is needed
 * - Real-time total calculation
 * - Plain language help text
 */

import { useState, useEffect, useMemo } from 'react';
import { FormField, Button } from '../../common';
import { HouseholdList } from './HouseholdList';
import { IncomeEntryList } from './IncomeEntryList';
import { EmploymentBlock } from './scheduleI/EmploymentBlock';
import { LineQuestion } from './scheduleI/LineQuestion';
import { scheduleIGate } from './scheduleI/scheduleIGaps';
import { amountError, decimalToNumber, parseAmount } from '../../../utils/parseAmount';
import { newHouseholdMember } from '../../../utils/householdRows';
import { flooredNet, startFromAverages } from '../../../utils/incomeEntries';
import type { EntryRow } from '../../../utils/incomeEntries';
import { formatIsoDate } from '../../../utils/formatIsoDate';
import { windowNotice } from '../../../utils/windowNotice';
import { MAX_AGE, MAX_HOUSEHOLD_ROWS } from '../../../constants/household';
import {
  ASSISTANCE_QUESTION,
  AVERAGING_SENTENCE,
  FORM_106I_LINE_11,
  FORM_106I_LINE_11_BOX_LABEL,
  FORM_106I_LINE_13_QUESTION,
  FORM_106I_LINE_13_YES,
  INTEREST_LABEL,
  LINE_1_QUESTION,
  LIVING_SEPARATELY_DECLARATION,
  MARRIAGE_ANSWER_WORDS,
  MARRIED_NOT_FILING,
} from '../../../constants/formText';
import {
  AGE_OUT_OF_RANGE,
  AMOUNT_DECIMALS,
  AMOUNT_NEGATIVE,
  ASSISTANCE_HEADING,
  ASSISTANCE_OWN_BOXES_NOTE,
  BOTH_TOTALS_MONTHLY,
  CASH_AMOUNT_LABEL,
  CASH_KIND_LABEL,
  INCOME_AVERAGE_HEADING,
  INCOME_NOW_HEADING,
  INCOME_WINDOW_LEAD,
  NONCASH_KIND_LABEL,
  NONCASH_VALUE_LABEL,
  NOT_ANSWERED_YET,
  NOW_DIFFERENT_QUESTION,
  SCHEDULE_I_LINE_11_AMOUNT_LABEL,
  SCHEDULE_I_LINE_11_QUESTION,
  SPOUSE_ASSISTANCE_HEADING,
  SPOUSE_ASSISTANCE_QUESTION,
  SPOUSE_CASH_AMOUNT_LABEL,
  SPOUSE_CASH_KIND_LABEL,
  SPOUSE_NONCASH_KIND_LABEL,
  SPOUSE_NONCASH_VALUE_LABEL,
  SPOUSE_FILING_INFO,
  SPOUSE_INCOME_HELP,
  SPOUSE_INCOME_NOW_HEADING,
  SPOUSE_INCOME_WINDOW_LEAD,
  SPOUSE_NOW_DIFFERENT_QUESTION,
  SPOUSE_START_FROM_AVERAGES,
  START_FROM_AVERAGES,
} from '../../../constants/copy';
import { ASSISTANCE_AMOUNT_FIELDS, CURRENT_INCOME_FIELDS, INCOME_FIELDS } from '../../../types/api';
import type {
  HouseholdMember,
  IncomeInfo,
  IncomePeriod,
  MaritalStatus,
  ScheduleIAnswers,
  SpouseIncome,
  WizardRow,
  YesNo,
} from '../../../types/api';

interface IncomeInfoStepProps {
  initialData?: Partial<IncomeInfo>;
  onDataChange: (data: Partial<IncomeInfo>) => void;
  onValidationChange: (isValid: boolean) => void;
  /** The wizard's household rows. The step keeps no copy, so an id a save writes stays there. */
  householdRows: WizardRow<HouseholdMember>[];
  onHouseholdRowsChange: (rows: WizardRow<HouseholdMember>[]) => void;
  /** The filer said no one else lives with them or depends on them */
  noOneElse: boolean;
  onNoOneElseChange: (pressed: boolean) => void;
  initialSpouseIncome?: SpouseIncome;
  onSpouseIncomeChange: (data: SpouseIncome) => void;
  /** The six months the averages cover, worked out by the server */
  incomeWindow: IncomePeriod;
  /** The six months the filer last confirmed by Continue, or null before they have */
  answeredWindow: IncomePeriod | null;
  /** The wizard's businesses and rental properties, the filer's and the spouse's */
  entryRows: EntryRow[];
  onEntryRowsChange: (rows: EntryRow[]) => void;
  spouseEntryRows: EntryRow[];
  onSpouseEntryRowsChange: (rows: EntryRow[]) => void;
  /** The person said they have no business or rental income */
  noEntries: boolean;
  onNoEntriesChange: (pressed: boolean) => void;
  spouseNoEntries: boolean;
  onSpouseNoEntriesChange: (pressed: boolean) => void;
  /** The wizard's Schedule I answers (4c). The step keeps no copy, so a Delete's nulls are sent. */
  scheduleIAnswers: ScheduleIAnswers;
  onScheduleIAnswersChange: (answers: ScheduleIAnswers) => void;
  /** The employer's name a pay stub gave, or "": a hint beside your employer box (4c-R10) */
  paystubEmployerName?: string;
  /** Saves the step and goes to the upload page, for the pay stub sentence's link (5-0a, A2) */
  onAddDocuments?: () => void | Promise<void>;
}

type IncomeSource = (typeof INCOME_FIELDS)[number];

/** One amount box: the filer's, and the spouse's under the same words */
interface IncomeBox {
  field: IncomeSource;
  label: string;
  helpText?: string;
}

// The ten boxes, by section and by row as the step shows them. A row of two shares a line.
const INCOME_SECTIONS: { title: string; description: string; rows: IncomeBox[][] }[] = [
  {
    title: 'Employment Income',
    description: 'Include income from all jobs, before taxes and deductions.',
    rows: [
      [
        {
          field: 'monthly_gross_wages',
          label: 'Monthly Wages/Salary',
          helpText: 'Regular wages before taxes',
        },
      ],
      [
        {
          field: 'monthly_overtime',
          label: 'Monthly Overtime',
          helpText: 'Average monthly overtime pay',
        },
        {
          field: 'monthly_tips',
          label: 'Monthly Tips',
          helpText: 'Average monthly tips and bonuses',
        },
      ],
    ],
  },
  {
    title: 'Support and Interest',
    description: 'Include child support and alimony you receive, and interest and dividends.',
    rows: [
      [
        {
          field: 'monthly_child_support',
          label: 'Child Support Received',
          helpText: 'Child support you receive',
        },
        {
          field: 'monthly_alimony',
          label: 'Alimony Received',
          helpText: 'Alimony/spousal support you receive',
        },
      ],
      [{ field: 'monthly_interest_and_dividends', label: INTEREST_LABEL }],
    ],
  },
  {
    title: 'Government Benefits',
    description: 'Include Social Security and unemployment.',
    rows: [
      [
        {
          field: 'monthly_social_security',
          label: 'Social Security',
          helpText: 'SSI, SSDI, or retirement benefits',
        },
        { field: 'monthly_unemployment', label: 'Unemployment Benefits' },
      ],
    ],
  },
  {
    title: 'Other Income',
    description: 'Include pensions and any other regular income.',
    rows: [
      [{ field: 'monthly_pension', label: 'Pension/Retirement' }],
      [
        {
          field: 'monthly_other_income',
          label: 'Other Monthly Income',
          helpText: 'Any other regular monthly income',
        },
      ],
    ],
  },
];

// Line 1's first level. The third answer, "NOT filing with you", is the browser's own: it stores
// nothing until one of the two answers under it is picked.
type LineOnePick = 'not_married' | 'married_spouse_filing' | 'not_filing';

const SPOUSE_NOT_FILING: MaritalStatus[] = ['married_together', 'married_separately'];

function lineOnePick(answer: MaritalStatus | null | undefined): LineOnePick | null {
  if (!answer) return null;
  return SPOUSE_NOT_FILING.includes(answer) ? 'not_filing' : (answer as LineOnePick);
}

interface YesNoGroupProps {
  /** The box name, which the spouse's twin prefixes with `spouse_` */
  name: string;
  legend: string;
  answer: YesNo | null | undefined;
  onAnswer: (answer: YesNo) => void;
  /** Set on the spouse's group, whose name also carries this heading */
  headingId?: string;
}

/** A yes/no question, nothing checked until the person answers; "Not answered yet" joins the group */
function YesNoGroup({ name, legend, answer, onAnswer, headingId }: YesNoGroupProps) {
  const noteId = `${name}-unanswered`;
  const legendId = `${name}-legend`;
  return (
    <fieldset
      className="form-field fee-waiver-question"
      aria-describedby={answer == null ? noteId : undefined}
      aria-labelledby={headingId ? `${headingId} ${legendId}` : undefined}
    >
      <legend id={legendId} className="form-label">
        {legend}
      </legend>
      {(['yes', 'no'] as const).map((value) => (
        <label key={value} className="fee-waiver-checkbox">
          <input
            type="radio"
            name={name}
            value={value}
            checked={answer === value}
            onChange={() => onAnswer(value)}
          />{' '}
          {value === 'yes' ? 'Yes' : 'No'}
        </label>
      ))}
      {answer == null && (
        <p id={noteId} className="form-help-text">
          {NOT_ANSWERED_YET}
        </p>
      )}
    </fieldset>
  );
}

// The one shape the server takes for line 11's amount: digits, then at most two places (PF-4c-C)
const PLAIN_AMOUNT = /^\d+(\.\d{1,2})?$/;

/**
 * Why the server would refuse line 11's amount, in the words the other amount boxes use, or
 * undefined. A blank box is sent as null, never refused.
 */
function line11AmountError(value: string | null | undefined): string | undefined {
  if (value == null || value.trim() === '') return undefined;
  if (!PLAIN_AMOUNT.test(value)) {
    return value.trimStart().startsWith('-') ? AMOUNT_NEGATIVE : AMOUNT_DECIMALS;
  }
  return amountError(Number(value), 12);
}

/** A month's total, in dollars and cents */
function formatTotal(total: number) {
  return `$${total.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

export function IncomeInfoStep({
  initialData,
  onDataChange,
  onValidationChange,
  householdRows,
  onHouseholdRowsChange,
  noOneElse,
  onNoOneElseChange,
  initialSpouseIncome,
  onSpouseIncomeChange,
  incomeWindow,
  answeredWindow,
  entryRows,
  onEntryRowsChange,
  spouseEntryRows,
  onSpouseEntryRowsChange,
  noEntries,
  onNoEntriesChange,
  spouseNoEntries,
  onSpouseNoEntriesChange,
  scheduleIAnswers,
  onScheduleIAnswersChange,
  paystubEmployerName,
  onAddDocuments,
}: IncomeInfoStepProps) {
  // Fields start undefined (empty) rather than 0 so an untouched field reads
  // blank, while a deliberately entered 0 is preserved by parseAmount + `?? ''`.
  const [formData, setFormData] = useState<Partial<IncomeInfo>>(initialData || {});
  const [spouseData, setSpouseData] = useState<SpouseIncome>(initialSpouseIncome || {});
  const [pick, setPick] = useState(() => lineOnePick(initialData?.marital_status));
  // The spouse row this visit added, whose "Lives with you?" follows the marriage answer until
  // the filer answers it. A loaded row is never followed: its answer is the filer's (U:308).
  const [followedKey, setFollowedKey] = useState<string | null>(null);
  // Focus has left lines 11 and 13: the status line may then name the one still unanswered
  const [linesLeft, setLinesLeft] = useState(false);
  const [line11AmountFocused, setLine11AmountFocused] = useState(false);

  const livingTogether = formData.marital_status === 'married_together';

  // Calculate total monthly income: the ten, and each kind's net, which is $0 below $0
  const totalMonthlyIncome =
    INCOME_FIELDS.reduce((sum, field) => sum + (formData[field] || 0), 0) +
    flooredNet(entryRows, 'business', false) +
    flooredNet(entryRows, 'rental', false);
  const spouseTotal =
    INCOME_FIELDS.reduce((sum, field) => sum + (spouseData[field] || 0), 0) +
    flooredNet(spouseEntryRows, 'business', false) +
    flooredNet(spouseEntryRows, 'rental', false);

  // A filer who saved income before it was stored by source has only the old six-month total,
  // read-only. It counts toward nothing, so the step asks them to split it until they enter an
  // amount in any box (forms step 2 §5.5).
  const savedMonths = Array.isArray(formData.monthly_income) ? formData.monthly_income : [];
  const savedTotal = savedMonths.length
    ? savedMonths.reduce((sum, month) => sum + (decimalToNumber(month) ?? 0), 0) /
      savedMonths.length
    : 0;
  const asksToSplit = savedTotal > 0 && INCOME_FIELDS.every((field) => formData[field] == null);

  // An age the server can't store, by the row's position. An unanswered age is never an error.
  const ageErrors = useMemo(() => {
    const found: Record<number, string> = {};
    householdRows.forEach((row, index) => {
      const age = row.age;
      if (age != null && !(Number.isInteger(age) && age >= 0 && age <= MAX_AGE)) {
        found[index] = AGE_OUT_OF_RANGE;
      }
    });
    return found;
  }, [householdRows]);

  const errors = useMemo<Record<string, string>>(() => {
    const newErrors: Record<string, string> = {};

    // No "at least one source" gate: a blank box means none of that kind, and a filer
    // with no income types $0 in a box (O-1). The means test refuses all ten blank.

    // Each amount as the server stores it (amountError). Only the boxes: the total the step
    // last added up comes back in initialData, and no box shows it.
    for (const field of INCOME_FIELDS) {
      const message = amountError(formData[field] ?? undefined, 10);
      if (message) newErrors[field] = message;
    }

    // Each entry's amounts, under the box's name. The current pair is always checked: an entry
    // always carries it, so a refused amount must stop the save whatever the answer is now.
    const entryAmountErrors = (rows: EntryRow[], prefix: string) => {
      rows.forEach((row, index) => {
        for (const key of ['gross', 'expenses', 'current_gross', 'current_expenses'] as const) {
          const message = amountError(row[key] ?? undefined, 10);
          if (message) newErrors[`${prefix}entry_${key}_${index}`] = message;
        }
      });
    };
    entryAmountErrors(entryRows, '');

    // A person's current ten only under Yes, the only time they are sent; the two assistance
    // amounts always, since they are always sent
    const personAmountErrors = (data: Partial<IncomeInfo>, prefix: string) => {
      if (data.income_now_different === 'yes') {
        for (const field of CURRENT_INCOME_FIELDS) {
          const message = amountError(data[field] ?? undefined, 10);
          if (message) newErrors[`${prefix}${field}`] = message;
        }
      }
      for (const field of ASSISTANCE_AMOUNT_FIELDS) {
        const message = amountError(data[field] ?? undefined, 10);
        if (message) newErrors[`${prefix}${field}`] = message;
      }
    };
    personAmountErrors(formData, '');

    // The spouse's boxes only while they show: a hidden section is neither sent nor checked
    if (livingTogether) {
      for (const field of INCOME_FIELDS) {
        const message = amountError(spouseData[field] ?? undefined, 10);
        if (message) newErrors[`spouse_${field}`] = message;
      }
      entryAmountErrors(spouseEntryRows, 'spouse_');
      personAmountErrors(spouseData, 'spouse_');
    }

    for (const [index, message] of Object.entries(ageErrors)) newErrors[`age_${index}`] = message;

    // Line 11's amount as the server takes it. It rides the body whatever the answer (4c-R6), so
    // it is checked whatever the answer, and its box stays shown while it says why
    const line11Error = line11AmountError(scheduleIAnswers.line_11_amount);
    if (line11Error) newErrors.line_11_amount = line11Error;

    return newErrors;
  }, [
    formData,
    spouseData,
    livingTogether,
    ageErrors,
    entryRows,
    spouseEntryRows,
    scheduleIAnswers.line_11_amount,
  ]);

  // Continue waits for lines 11 and 13 (4c-R4); the status line names the first one left once
  // either is answered or focus has left them, or as soon as every box on the step is valid, when
  // the gate alone holds Continue (FR-1, step 1's F8)
  const linesGate = scheduleIGate(scheduleIAnswers);
  const linesTouched =
    linesLeft || scheduleIAnswers.line_11_answer != null || scheduleIAnswers.line_13_answer != null;
  const gateAloneHolds = Object.keys(errors).length === 0;

  // "250." on its way to "250.50" (FR-2): while the box has focus, an amount that is good but for
  // a lone trailing point shows no alert, so none interrupts a screen reader mid-entry. It still
  // holds autosave and Continue, and its reason shows once focus leaves the box.
  const line11Amount = scheduleIAnswers.line_11_amount ?? '';
  const line11Typing =
    line11AmountFocused &&
    /^\d+\.$/.test(line11Amount) &&
    line11AmountError(line11Amount.slice(0, -1)) === undefined;

  // Update parent when form data changes
  useEffect(() => {
    const dataWithTotal = {
      ...formData,
      total_monthly_income: totalMonthlyIncome,
    };
    onDataChange(dataWithTotal);
    onSpouseIncomeChange(spouseData);
    onValidationChange(Object.keys(errors).length === 0);
    // onDataChange/onValidationChange are fresh closures each render; including
    // them would loop. Matches the suppression on the sibling step effects.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [formData, totalMonthlyIncome, spouseData, errors]);

  const handleChange = (field: keyof IncomeInfo, value: string) => {
    setFormData((prev) => ({ ...prev, [field]: parseAmount(value) }));
  };

  const handleSpouseChange = (field: keyof SpouseIncome, value: string) => {
    setSpouseData((prev) => ({ ...prev, [field]: parseAmount(value) }));
  };

  // A change to one person's answers, the filer's or the spouse's
  const updatePerson = (spouse: boolean, patch: Partial<SpouseIncome>) => {
    if (spouse) setSpouseData((prev) => ({ ...prev, ...patch }));
    else setFormData((prev) => ({ ...prev, ...patch }));
  };

  // A change of the marriage answer. Picking "Living in the same household" adds the spouse's row,
  // living with the filer, when the list has none and room for one; only this pick adds it, never a
  // load or a render, so it never undoes a Remove.
  const handleMarriageAnswer = (answer: MaritalStatus | null) => {
    setFormData((prev) => ({ ...prev, marital_status: answer }));
    const hasSpouseRow = householdRows.some((row) => row.relationship === 'spouse');
    if (
      answer === 'married_together' &&
      !hasSpouseRow &&
      householdRows.length < MAX_HOUSEHOLD_ROWS
    ) {
      const spouseRow = newHouseholdMember({
        relationship: 'spouse',
        lives_with_you: true,
        spouse_is_dependent: null,
      });
      onHouseholdRowsChange([...householdRows, spouseRow]);
      setFollowedKey(spouseRow._key);
      onNoOneElseChange(false);
      return;
    }
    // The added row's "Lives with you?" rests on the marriage answer until the filer answers it
    const followed = householdRows.find((row) => row._key === followedKey);
    if (followed?.relationship === 'spouse') {
      const livesWithYou = answer === 'married_together' ? true : null;
      onHouseholdRowsChange(
        householdRows.map((row) =>
          row._key === followedKey ? { ...row, lives_with_you: livesWithYou } : row
        )
      );
    }
  };

  const handleLineOnePick = (next: LineOnePick) => {
    setPick(next);
    if (next !== 'not_filing') {
      handleMarriageAnswer(next);
      return;
    }
    // Keeps an answer already given under it; otherwise line 1 is half answered and stores null
    const current = formData.marital_status;
    if (!current || !SPOUSE_NOT_FILING.includes(current)) handleMarriageAnswer(null);
  };

  // `current` is the same box for the person's income now, named `current_<field>`
  const amountBox = ({ field, label, helpText }: IncomeBox, spouse: boolean, current = false) => {
    const key = current ? (`current_${field}` as const) : field;
    const name = spouse ? `spouse_${key}` : key;
    return (
      <FormField
        key={name}
        label={spouse ? `Spouse's ${label}` : label}
        name={name}
        type="number"
        min="0"
        step="0.01"
        value={(spouse ? spouseData[key] : formData[key]) ?? ''}
        onChange={(e) =>
          spouse ? handleSpouseChange(key, e.target.value) : handleChange(key, e.target.value)
        }
        error={errors[name]}
        // The help speaks to the filer ("Child support you receive"); under a spouse's box it
        // could draw the filer's own figures into the spouse's column, which would count twice
        helpText={spouse || current ? undefined : helpText}
        placeholder="0.00"
      />
    );
  };

  // The months the averages cover, named in words (3e2 spec §4.4)
  const windowSentence = (lead: string) =>
    `${lead} ${formatIsoDate(incomeWindow.start)} through ${formatIsoDate(incomeWindow.end)}`;

  // Each row of boxes, a row of two sharing a line
  const amountRows = (rows: IncomeBox[][], spouse: boolean, current = false) =>
    rows.map((row) =>
      row.length === 1 ? (
        amountBox(row[0], spouse, current)
      ) : (
        <div key={row[0].field} className="form-row">
          {row.map((box) => amountBox(box, spouse, current))}
        </div>
      )
    );

  // "Is your income now different?" (3e2 spec §4.4) and government assistance (§4.6), for the
  // filer or the spouse. Both start unanswered; the current figures start empty.
  const nowAndAssistance = (spouse: boolean) => {
    const prefix = spouse ? 'spouse_' : '';
    const data: Partial<SpouseIncome> = spouse ? spouseData : formData;
    const rows = spouse ? spouseEntryRows : entryRows;
    const onRowsChange = spouse ? onSpouseEntryRowsChange : onEntryRowsChange;
    const nowYes = data.income_now_different === 'yes';
    const assistanceYes = data.assistance_answer === 'yes';
    // A box with a refused amount is never hidden, so Continue is never off for an unseen reason
    const showAssistance =
      assistanceYes || ASSISTANCE_AMOUNT_FIELDS.some((field) => errors[`${prefix}${field}`]);
    const headingId = `${prefix}assistance-heading`;
    const nowHeadingId = `${prefix}income-now-heading`;

    const startFromAverage = () => {
      const started = startFromAverages(data, rows);
      updatePerson(spouse, started.data);
      onRowsChange(started.rows);
    };

    return (
      <>
        <section className="form-section">
          <YesNoGroup
            name={`${prefix}income_now_different`}
            legend={spouse ? SPOUSE_NOW_DIFFERENT_QUESTION : NOW_DIFFERENT_QUESTION}
            answer={data.income_now_different}
            onAnswer={(answer) => updatePerson(spouse, { income_now_different: answer })}
          />
        </section>

        {nowYes && (
          <section className="form-section" aria-labelledby={nowHeadingId}>
            <h3 id={nowHeadingId} className="section-title">
              {spouse ? SPOUSE_INCOME_NOW_HEADING : INCOME_NOW_HEADING}
            </h3>
            <Button variant="outline" onClick={startFromAverage}>
              {spouse ? SPOUSE_START_FROM_AVERAGES : START_FROM_AVERAGES}
            </Button>
            {amountRows(
              INCOME_SECTIONS.flatMap((section) => section.rows),
              spouse,
              true
            )}
          </section>
        )}
        <IncomeEntryList
          rows={rows}
          onRowsChange={onRowsChange}
          noEntries={false}
          onNoEntriesChange={() => {}}
          spouse={spouse}
          errors={errors}
          current
          currentShown={nowYes}
        />

        <section className="form-section">
          <h3 id={headingId} className="section-title">
            {spouse ? SPOUSE_ASSISTANCE_HEADING : ASSISTANCE_HEADING}
          </h3>
          <YesNoGroup
            name={`${prefix}assistance_answer`}
            legend={spouse ? SPOUSE_ASSISTANCE_QUESTION : ASSISTANCE_QUESTION}
            answer={data.assistance_answer}
            onAnswer={(answer) => updatePerson(spouse, { assistance_answer: answer })}
            headingId={spouse ? headingId : undefined}
          />
          <p className="section-description">{ASSISTANCE_OWN_BOXES_NOTE}</p>
          {showAssistance && (
            <>
              <FormField
                label={spouse ? SPOUSE_CASH_KIND_LABEL : CASH_KIND_LABEL}
                name={`${prefix}cash_assistance_kind`}
                type="text"
                maxLength={100}
                value={data.cash_assistance_kind ?? ''}
                onChange={(e) => updatePerson(spouse, { cash_assistance_kind: e.target.value })}
              />
              <FormField
                label={spouse ? SPOUSE_CASH_AMOUNT_LABEL : CASH_AMOUNT_LABEL}
                name={`${prefix}cash_assistance_amount`}
                type="number"
                min="0"
                step="0.01"
                value={data.cash_assistance_amount ?? ''}
                onChange={(e) =>
                  updatePerson(spouse, { cash_assistance_amount: parseAmount(e.target.value) })
                }
                error={errors[`${prefix}cash_assistance_amount`]}
                placeholder="0.00"
              />
              <FormField
                label={spouse ? SPOUSE_NONCASH_KIND_LABEL : NONCASH_KIND_LABEL}
                name={`${prefix}noncash_assistance_kind`}
                type="text"
                maxLength={100}
                value={data.noncash_assistance_kind ?? ''}
                onChange={(e) => updatePerson(spouse, { noncash_assistance_kind: e.target.value })}
              />
              <FormField
                label={spouse ? SPOUSE_NONCASH_VALUE_LABEL : NONCASH_VALUE_LABEL}
                name={`${prefix}noncash_assistance_value`}
                type="number"
                min="0"
                step="0.01"
                value={data.noncash_assistance_value ?? ''}
                onChange={(e) =>
                  updatePerson(spouse, { noncash_assistance_value: parseAmount(e.target.value) })
                }
                error={errors[`${prefix}noncash_assistance_value`]}
                placeholder="0.00"
              />
            </>
          )}
        </section>
      </>
    );
  };

  return (
    <div className="income-info-step">
      {/* Only a stamp older than the window; a filer who never confirmed one is told on the dashboard */}
      {answeredWindow && answeredWindow.end < incomeWindow.end && (
        <p className="form-dashboard-notice">{windowNotice(answeredWindow, incomeWindow)}</p>
      )}

      {/* Explainer */}
      <div className="info-box">
        <svg className="info-icon" viewBox="0 0 20 20" fill="currentColor" aria-hidden="true">
          <path
            fillRule="evenodd"
            d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z"
            clipRule="evenodd"
          />
        </svg>
        <div>
          <h3 className="info-title">Why we ask about income</h3>
          <p className="info-message">
            Income information helps determine which bankruptcy chapter you may qualify for. Enter
            your average monthly income before taxes. Leave a box blank if you don't get that kind
            of income. If you have no income at all, enter $0 in any box.
          </p>
        </div>
      </div>

      {/* A total saved before income was stored by source */}
      {asksToSplit && (
        <div className="info-box">
          <p className="info-message">
            You entered $
            {savedTotal.toLocaleString('en-US', {
              minimumFractionDigits: 2,
              maximumFractionDigits: 2,
            })}{' '}
            a month in total. Please split it by source.
          </p>
        </div>
      )}

      {/* General error */}
      {errors.general && (
        <div className="form-error" role="alert">
          {errors.general}
        </div>
      )}

      {/* Your marriage: Form 122A-1 line 1, in the form's words */}
      <section className="form-section">
        <h3 className="section-title">Your marriage</h3>
        <fieldset className="form-field fee-waiver-question">
          <legend className="form-label">{LINE_1_QUESTION}</legend>
          <label className="fee-waiver-checkbox">
            <input
              type="radio"
              name="marital_status"
              value="not_married"
              checked={pick === 'not_married'}
              onChange={() => handleLineOnePick('not_married')}
            />{' '}
            {MARRIAGE_ANSWER_WORDS.not_married}
          </label>
          <label className="fee-waiver-checkbox">
            <input
              type="radio"
              name="marital_status"
              value="married_spouse_filing"
              checked={pick === 'married_spouse_filing'}
              onChange={() => handleLineOnePick('married_spouse_filing')}
            />{' '}
            {MARRIAGE_ANSWER_WORDS.married_spouse_filing}
          </label>
          <label className="fee-waiver-checkbox">
            <input
              type="radio"
              name="marital_status"
              value="not_filing"
              checked={pick === 'not_filing'}
              onChange={() => handleLineOnePick('not_filing')}
            />{' '}
            {MARRIED_NOT_FILING}
          </label>

          {pick === 'not_filing' && (
            // The answer above is this question's words, so they name it without showing twice
            <fieldset
              className="form-field fee-waiver-question"
              aria-label={MARRIED_NOT_FILING}
              aria-describedby={
                !formData.marital_status ? 'spouse_household-unanswered' : undefined
              }
            >
              <label className="fee-waiver-checkbox">
                <input
                  type="radio"
                  name="spouse_household"
                  value="married_together"
                  checked={formData.marital_status === 'married_together'}
                  onChange={() => handleMarriageAnswer('married_together')}
                />{' '}
                {MARRIAGE_ANSWER_WORDS.married_together}
              </label>
              <label className="fee-waiver-checkbox">
                <input
                  type="radio"
                  name="spouse_household"
                  value="married_separately"
                  checked={formData.marital_status === 'married_separately'}
                  onChange={() => handleMarriageAnswer('married_separately')}
                  aria-describedby="living-separately-declaration"
                />{' '}
                {MARRIAGE_ANSWER_WORDS.married_separately}
              </label>
              <p id="living-separately-declaration" className="form-help-text">
                {LIVING_SEPARATELY_DECLARATION}
              </p>
              {!formData.marital_status && (
                <p id="spouse_household-unanswered" className="form-help-text">
                  {NOT_ANSWERED_YET}
                </p>
              )}
            </fieldset>
          )}
        </fieldset>

        {pick === 'married_spouse_filing' && (
          <div className="info-box">
            <p className="info-message">{SPOUSE_FILING_INFO}</p>
          </div>
        )}
      </section>

      <HouseholdList
        rows={householdRows}
        onRowsChange={onHouseholdRowsChange}
        noOneElse={noOneElse}
        onNoOneElseChange={onNoOneElseChange}
        ageErrors={ageErrors}
        followedKey={followedKey}
        onFollowedKeyChange={setFollowedKey}
      />

      {/* The six months the boxes below average, in 122A-1's own words */}
      <section className="form-section">
        <h3 className="section-title">{INCOME_AVERAGE_HEADING}</h3>
        <p className="section-description">{windowSentence(INCOME_WINDOW_LEAD)}</p>
        <p className="section-description">{AVERAGING_SENTENCE}</p>
      </section>

      {INCOME_SECTIONS.map((section) => (
        <section key={section.title} className="form-section">
          <h3 className="section-title">{section.title}</h3>
          <p className="section-description">{section.description}</p>
          {amountRows(section.rows, false)}
        </section>
      ))}

      {/* Schedule I line 1, the filer's column */}
      <EmploymentBlock
        answers={scheduleIAnswers}
        onChange={onScheduleIAnswersChange}
        spouse={false}
        payStubName={paystubEmployerName}
        onAddDocuments={onAddDocuments}
      />

      <IncomeEntryList
        rows={entryRows}
        onRowsChange={onEntryRowsChange}
        noEntries={noEntries}
        onNoEntriesChange={onNoEntriesChange}
        spouse={false}
        errors={errors}
      />

      {nowAndAssistance(false)}

      {/* The spouse's ten, only for a spouse in the same household (122A-1 Column B) */}
      {livingTogether && (
        <section className="form-section">
          <h3 className="section-title">Your spouse's income</h3>
          <p className="section-description">{SPOUSE_INCOME_HELP}</p>
          <p className="section-description">{windowSentence(SPOUSE_INCOME_WINDOW_LEAD)}</p>
          {amountRows(
            INCOME_SECTIONS.flatMap((section) => section.rows),
            true
          )}
          {/* Schedule I line 1, the spouse's column, only while it is shown (D5) */}
          <EmploymentBlock answers={scheduleIAnswers} onChange={onScheduleIAnswersChange} spouse />
          <IncomeEntryList
            rows={spouseEntryRows}
            onRowsChange={onSpouseEntryRowsChange}
            noEntries={spouseNoEntries}
            onNoEntriesChange={onSpouseNoEntriesChange}
            spouse
            errors={errors}
          />
          {nowAndAssistance(true)}
        </section>
      )}

      {/* Schedule I lines 11 and 13, for the household */}
      <section
        className="form-section"
        onBlur={(event) => {
          if (!event.currentTarget.contains(event.relatedTarget as Node | null)) {
            setLinesLeft(true);
          }
        }}
      >
        <LineQuestion
          question={SCHEDULE_I_LINE_11_QUESTION}
          note={FORM_106I_LINE_11}
          name="line_11_answer"
          answers={scheduleIAnswers}
          onChange={onScheduleIAnswersChange}
          boxes={[
            { key: 'line_11_text', label: FORM_106I_LINE_11_BOX_LABEL },
            {
              key: 'line_11_amount',
              label: SCHEDULE_I_LINE_11_AMOUNT_LABEL,
              amount: true,
              error: line11Typing ? undefined : errors.line_11_amount,
              held: line11Typing,
              onFocus: () => setLine11AmountFocused(true),
              onBlur: () => setLine11AmountFocused(false),
            },
          ]}
        />
        <LineQuestion
          question={FORM_106I_LINE_13_QUESTION}
          name="line_13_answer"
          answers={scheduleIAnswers}
          onChange={onScheduleIAnswersChange}
          boxes={[{ key: 'line_13_text', label: FORM_106I_LINE_13_YES, long: true }]}
        />
      </section>

      {/* Total Summary */}
      <section className="form-section form-section--summary">
        <dl className="income-total">
          <div>
            <dt className="total-label">Your income</dt>
            <dd className="total-amount">{formatTotal(totalMonthlyIncome)}</dd>
          </div>
          {livingTogether && (
            <div>
              <dt className="total-label">Your spouse's income</dt>
              <dd className="total-amount">{formatTotal(spouseTotal)}</dd>
            </div>
          )}
        </dl>
        <p className="total-help-text">
          {livingTogether
            ? BOTH_TOTALS_MONTHLY
            : 'This is your total monthly income before taxes and deductions.'}
        </p>
      </section>

      {/* A status, not an alert, as on Contracts & Leases. It stays mounted because a screen reader
          may not read a status region that arrives with its text. */}
      <div role="status">
        {(linesTouched || gateAloneHolds) && linesGate !== null && (
          <div className="info-box">
            <p className="info-message">{linesGate}</p>
          </div>
        )}
      </div>
    </div>
  );
}

export default IncomeInfoStep;
