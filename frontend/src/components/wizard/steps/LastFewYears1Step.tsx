/**
 * Step 10, The last few years, part 1 (forms step 4f-ii): Form 107 lines 2 and 4-12 in the form's
 * words and order, saved through FinancialAffairsAnswers (lines 1 and 3 print from earlier steps).
 * Every yes/no starts unanswered, No before Yes. A line's rows show under its Yes; what was typed
 * stays stored under a No, behind one line that offers Show and Delete, and Show keeps it open for
 * the visit (R-43, 4d-R15). No figure from the Income step, no total and no comparison shows (F3,
 * R-28, R-45). Nothing here holds autosave: Continue's gate is the wizard's (CODE-15).
 *
 * Controlled: the wizard holds the answers, and the year label (`l4Year`) and this year
 * (`fillYear`) are the server's (R-4, R-42), never the browser clock's. Each control's name is its
 * record key, a row cell's `<list>_<i>_<cell>` and a row's pick `<list>_<i>_pick`.
 */
import { useEffect, useState } from 'react';
import type { ReactNode } from 'react';
import { FormField } from '../../common';
import { PublicRecordNotice } from '../PublicRecordNotice';
import { YesNoThenDetails } from '../YesNoThenDetails';
import { AFFAIRS_TEXT_LIMITS } from '../../../constants/affairsLimits';
import {
  AFFAIRS_COUNT_BACK,
  AFFAIRS_FORM_SAYS,
  AFFAIRS_INTRO,
  AFFAIRS_L10_ADD,
  AFFAIRS_L10_REMOVE,
  AFFAIRS_L10_ROW,
  AFFAIRS_L11_ADD,
  AFFAIRS_L11_REMOVE,
  AFFAIRS_L11_ROW,
  AFFAIRS_L2_ADD,
  AFFAIRS_L2_REMOVE,
  AFFAIRS_L2_ROW,
  AFFAIRS_L5_ADD,
  AFFAIRS_L5_REMOVE,
  AFFAIRS_L5_ROW,
  AFFAIRS_L6_ADD,
  AFFAIRS_L6_REMOVE,
  AFFAIRS_L6_ROW,
  AFFAIRS_L7_ADD,
  AFFAIRS_L7_REMOVE,
  AFFAIRS_L7_ROW,
  AFFAIRS_L8_ADD,
  AFFAIRS_L8_REMOVE,
  AFFAIRS_L8_ROW,
  AFFAIRS_L9_ADD,
  AFFAIRS_L9_REMOVE,
  AFFAIRS_L9_ROW,
  AFFAIRS_LINE_1_FROM,
  AFFAIRS_LINE_3_FROM,
  AFFAIRS_PAYMENT_DATE,
  AFFAIRS_TITLE,
  HIDDEN_ANSWERS,
  HIDDEN_ROWS_MANY,
  HIDDEN_ROWS_ONE,
  SECTION_INTRO_PAUSE,
  SECTION_INTRO_TIME,
} from '../../../constants/copy';
import { divisionOf } from '../../../constants/counties';
import {
  FORM_107_COL_ACTION,
  FORM_107_COL_ACTION_DATE,
  FORM_107_COL_AMOUNT,
  FORM_107_COL_CASE_NUMBER,
  FORM_107_COL_CASE_TITLE,
  FORM_107_COL_COURT,
  FORM_107_COL_DATE,
  FORM_107_COL_DATES,
  FORM_107_COL_GROSS_EACH,
  FORM_107_COL_LAST_4,
  FORM_107_COL_NATURE,
  FORM_107_COL_OWED,
  FORM_107_COL_PAID,
  FORM_107_COL_PROPERTY,
  FORM_107_COL_REASON,
  FORM_107_COL_SOURCES,
  FORM_107_COL_STATUS,
  FORM_107_COL_VALUE,
  FORM_107_COL_WHAT_HAPPENED,
  FORM_107_COURT_NAME,
  FORM_107_CREDITOR_NAME,
  FORM_107_DATES_LIVED,
  FORM_107_FROM,
  FORM_107_INSIDER_NAME,
  FORM_107_INSIDERS,
  FORM_107_INSTRUCTION,
  FORM_107_L10_TICKS,
  FORM_107_L6_TICKS,
  FORM_107_LINE_10,
  FORM_107_LINE_10_HELP,
  FORM_107_LINE_11,
  FORM_107_LINE_12,
  FORM_107_LINE_2,
  FORM_107_LINE_2_YES,
  FORM_107_LINE_4,
  FORM_107_LINE_4_HELP,
  FORM_107_LINE_5,
  FORM_107_LINE_5_HELP,
  FORM_107_LINE_5_LIST,
  FORM_107_LINE_7,
  FORM_107_LINE_7_INCLUDE,
  FORM_107_LINE_8,
  FORM_107_LINE_8_INCLUDE,
  FORM_107_LINE_9,
  FORM_107_LINE_9_LIST,
  FORM_107_PAID_FOR,
  FORM_107_PART_1,
  FORM_107_PART_2,
  FORM_107_PART_3,
  FORM_107_PART_4,
  FORM_107_REASON_L8,
  FORM_107_STATUSES,
  FORM_107_TO,
} from '../../../constants/formText';
import type { AffairsRow, AffairsYesNo, DebtRow, FinancialAffairs } from '../../../types/api';
import { fill } from './assets/assetGaps';
import { HiddenLine } from './petition/PetitionQuestions';
import { PartyAddressFields } from './petition/PartyAddressFields';
import { isBlankPetitionRow } from './petition/petitionGaps';
import {
  AffairsAmountCell,
  AffairsDateCell,
  AffairsRows,
  AffairsText,
  AffairsTextarea,
  AffairsTicks,
  CreditorPick,
  CustodianDefinition,
  GarnishmentDefinition,
  IncomeGrid,
  LineSixQuestion,
  PeriodGroups,
  StatementBox,
  YearPrompt,
  openAffairsGaps,
} from './affairs';
import type { AffairsList } from './affairs/affairsGaps';

interface LastFewYears1StepProps {
  /** The record's answers, without the server's l4_year, fill_year and answered_on (R-42) */
  answers: FinancialAffairs;
  onAnswersChange: (next: FinancialAffairs) => void;
  onGoToStep: (stepNumber: number) => void;
  /** The Amounts Owed rows the pick copies from */
  debts: DebtRow[];
  /** Form 101 line 16's answer, which decides line 6's question (R-5, P2) */
  debtNature: string | null;
  /** The household's county, which names the clerk in the public-record notice */
  county: string | null;
  /** The year lines 4's and 5's amounts were saved for, or null while none is stored */
  l4Year: number | null;
  /** This year, from the server's fill date */
  fillYear: number;
  /** Always true: no answer here holds autosave */
  onValidationChange: (valid: boolean) => void;
}

type Change = (changes: Partial<AffairsRow>) => void;
/** A row cell's control name, `<list>_<i>_<cell>`, from AffairsRows */
type Name = (cell: string) => string;

const LINES = [2, 4, 5, 6, 7, 8, 9, 10, 11, 12] as const;
type Line = (typeof LINES)[number];

const L4_AMOUNT_KEYS = [
  'l4_current_wages',
  'l4_current_business',
  'l4_last_wages',
  'l4_last_business',
  'l4_prior_wages',
  'l4_prior_business',
] as const;

const ADDRESS_LISTS: AffairsList[] = [
  'l2_rows',
  'l6_rows',
  'l7_rows',
  'l8_rows',
  'l9_rows',
  'l10_rows',
  'l11_rows',
];

// Each list's caps by cell, its `<list>.` prefix dropped, for PartyAddressFields
const LIMITS = Object.fromEntries(
  ADDRESS_LISTS.map((list) => [
    list,
    Object.fromEntries(
      Object.entries(AFFAIRS_TEXT_LIMITS)
        .filter(([key]) => key.startsWith(`${list}.`))
        .map(([key, cap]) => [key.slice(list.length + 1), cap])
    ),
  ])
) as Record<AffairsList, Record<string, number>>;

// The form's ticks, in its order: [cell, the form's words]
const L6_TICKS = (['mortgage', 'car', 'credit_card', 'loan', 'vendors', 'other'] as const).map(
  (cell, index) => [cell, FORM_107_L6_TICKS[index]] as const
);
const L10_TICKS = (['repossessed', 'foreclosed', 'garnished', 'attached'] as const).map(
  (cell, index) => [cell, FORM_107_L10_TICKS[index]] as const
);
const STATUSES = (['pending', 'on_appeal', 'concluded'] as const).map(
  (value, index) => [value, FORM_107_STATUSES[index]] as const
);

const blank = (value: unknown) => typeof value !== 'string' || value.trim() === '';

function yesNoOf(value: unknown): AffairsYesNo | null {
  return value === 'yes' || value === 'no' ? value : null;
}

function hiddenRowsSentence(count: number): string {
  return count === 1 ? HIDDEN_ROWS_ONE : fill(HIDDEN_ROWS_MANY, { count: String(count) });
}

/** A line's legend id (`l7` → `l7_legend`): its hidden line's Show and Delete are named by it */
function legendOf(block: string): string {
  return `${block}_legend`;
}

/** Lines 7 and 8: the form's sentence about insiders, set apart under DigniFi's lead (R-29) */
function insiderSentence(include: string): ReactNode {
  return (
    <>
      <p className="form-help-text">{AFFAIRS_FORM_SAYS}</p>
      <blockquote>
        <p>{FORM_107_INSIDERS}</p>
        <p>{include}</p>
      </blockquote>
    </>
  );
}

/** The question line 6 shows for Form 101 line 16's answer, or null before one is given */
function lineSixBranch(debtNature: string | null): 'consumer' | 'other' | null {
  if (debtNature === null) return null;
  return debtNature === 'consumer' ? 'consumer' : 'other';
}

export function LastFewYears1Step({
  answers,
  onAnswersChange,
  onGoToStep,
  debts,
  debtNature,
  county,
  l4Year,
  fillYear,
  onValidationChange,
}: LastFewYears1StepProps) {
  // Blocks the filer asked to see again: open for the rest of the visit (4d-R15)
  const [shown, setShown] = useState<Record<string, boolean>>({});
  useEffect(() => onValidationChange(true), [onValidationChange]);

  const set = (changes: Partial<FinancialAffairs>) => onAnswersChange({ ...answers, ...changes });
  const show = (block: string) => setShown((current) => ({ ...current, [block]: true }));
  const rowsOf = (list: AffairsList): AffairsRow[] => answers[list] ?? [];
  const setRows = (list: AffairsList) => (rows: AffairsRow[]) => set({ [list]: rows });
  const year = l4Year ?? fillYear;
  // Once any line is answered, a line still open says so
  const touched = LINES.some((line) => answers[`l${line}_answer`] != null);

  // Line 6 asks the question line 16's answer leads to, and an answer given for the other
  // question reads as unanswered, its rows kept behind the hidden line (R-5)
  const branch = lineSixBranch(debtNature);
  const l6Matches = branch !== null && answers.l6_branch === branch;
  const l6Answer = l6Matches ? yesNoOf(answers.l6_answer) : null;
  const l6Stale = branch !== null && answers.l6_branch != null && answers.l6_branch !== branch;

  const yesNoLine = (
    line: Line,
    question: string,
    note: string | readonly string[] | undefined,
    children: ReactNode,
    beforeAnswer?: ReactNode
  ) => {
    const answer = yesNoOf(answers[`l${line}_answer`]);
    return (
      <YesNoThenDetails
        question={question}
        name={`l${line}_answer`}
        legendId={legendOf(`l${line}`)}
        value={answer}
        onChange={(next) => set({ [`l${line}_answer`]: next })}
        note={note}
        beforeAnswer={beforeAnswer}
        unanswered={touched && answer === null}
      >
        {children}
      </YesNoThenDetails>
    );
  };

  /** A line's rows under its Yes, or after Show; when kept, the line that holds them */
  const rowsUnder = (
    block: string,
    answer: AffairsYesNo | null,
    kept: boolean,
    lists: AffairsList[],
    open: ReactNode
  ) => {
    if (answer === 'yes' || shown[block]) return open;
    if (!kept) return null;
    const count = lists.reduce(
      (sum, list) => sum + rowsOf(list).filter((row) => !isBlankPetitionRow(row)).length,
      0
    );
    if (count === 0) return null;
    return (
      <HiddenLine
        sentence={hiddenRowsSentence(count)}
        labelledby={legendOf(block)}
        onShow={() => show(block)}
        onDelete={() => set(Object.fromEntries(lists.map((list) => [list, []])))}
      />
    );
  };

  const address = (
    list: AffairsList,
    row: AffairsRow,
    change: Change,
    name: Name,
    nameBox?: { key: string; label: string }
  ) => (
    <PartyAddressFields
      answers={row}
      onChange={change}
      name={nameBox}
      streetKey="street"
      street2Key="street_2"
      cityKey="city"
      stateKey="state"
      zipKey="zip"
      limits={LIMITS[list]}
      nameOf={name}
      emptyState=""
    />
  );

  const paymentDates = (list: AffairsList, index: number, row: AffairsRow, change: Change) => (
    <fieldset className="form-field">
      <legend className="form-label">{FORM_107_COL_DATES}</legend>
      {(['date_1', 'date_2', 'date_3'] as const).map((cell, i) => (
        <AffairsDateCell
          key={cell}
          list={list}
          index={index}
          cell={cell}
          label={fill(AFFAIRS_PAYMENT_DATE, { n: String(i + 1) })}
          row={row}
          change={change}
        />
      ))}
    </fieldset>
  );

  /** A row of lines 6, 7 and 8: the pick, the name and address, the dates and the amounts */
  const paymentRow = (
    list: 'l6_rows' | 'l7_rows' | 'l8_rows',
    nameLabel: string,
    index: number,
    row: AffairsRow,
    change: Change,
    name: Name
  ) => (
    <>
      <CreditorPick list={list} name={name('pick')} row={row} debts={debts} change={change} />
      {address(list, row, change, name, { key: 'name', label: nameLabel })}
      {paymentDates(list, index, row, change)}
      <AffairsAmountCell
        list={list}
        index={index}
        cell="paid"
        label={FORM_107_COL_PAID}
        row={row}
        change={change}
      />
      <AffairsAmountCell
        list={list}
        index={index}
        cell="owed"
        label={FORM_107_COL_OWED}
        row={row}
        change={change}
      />
    </>
  );

  const lineSixRow = (row: AffairsRow, index: number, change: Change, name: Name) => {
    // The form prints the Other words only beside a ticked Other, so the box shows only then;
    // words kept under an unticked Other wait behind the hidden line (T5-OTHER, 4e-R16)
    const otherBlock = `l6_other_${row._key ?? index}`;
    const otherOpen = row.other === 'yes' || shown[otherBlock];
    return (
      <>
        {paymentRow('l6_rows', FORM_107_CREDITOR_NAME, index, row, change, name)}
        <AffairsTicks
          list="l6_rows"
          index={index}
          legend={FORM_107_PAID_FOR}
          ticks={L6_TICKS}
          row={row}
          change={change}
        >
          {otherOpen ? (
            <AffairsText
              list="l6_rows"
              index={index}
              cell="other_text"
              label={FORM_107_L6_TICKS[5]}
              row={row}
              change={change}
            />
          ) : (
            !blank(row.other_text) && (
              <HiddenLine
                sentence={HIDDEN_ANSWERS}
                labelledby={name('legend')}
                onShow={() => show(otherBlock)}
                onDelete={() => change({ other_text: '' })}
              />
            )
          )}
        </AffairsTicks>
      </>
    );
  };

  const insiderRow =
    (list: 'l7_rows' | 'l8_rows') =>
    (row: AffairsRow, index: number, change: Change, name: Name) => (
      <>
        {paymentRow(list, FORM_107_INSIDER_NAME, index, row, change, name)}
        <AffairsTextarea
          list={list}
          index={index}
          cell="reason"
          label={FORM_107_COL_REASON}
          helpText={list === 'l8_rows' ? FORM_107_REASON_L8 : undefined}
          row={row}
          change={change}
        />
      </>
    );

  const answerOf = (line: Line) => yesNoOf(answers[`l${line}_answer`]);
  const [a2, a4, a5, a7, a8, a9, a10, a11, a12] = ([2, 4, 5, 7, 8, 9, 10, 11, 12] as const).map(
    answerOf
  );

  const l4Kept = L4_AMOUNT_KEYS.some((key) => !blank(answers[key]));
  const statement = answers.l12_statement ?? [];
  const statementKept = statement.some((row) => !isBlankPetitionRow(row));

  const open = openAffairsGaps(answers, debtNature);

  return (
    <div className="last-few-years-step">
      <h2 className="section-title">{AFFAIRS_TITLE}</h2>
      <p className="section-description">{AFFAIRS_INTRO}</p>
      <p className="form-help-text">{fill(SECTION_INTRO_TIME, { n: '10' })}</p>
      <p className="form-help-text">{SECTION_INTRO_PAUSE}</p>
      <blockquote>{FORM_107_INSTRUCTION}</blockquote>

      <section className="form-section">
        <h3 className="section-title">{FORM_107_PART_1}</h3>
        <p className="form-help-text">{AFFAIRS_COUNT_BACK}</p>
        <p className="form-help-text">{AFFAIRS_LINE_1_FROM}</p>
        <PublicRecordNotice division={divisionOf(county)} />
        {yesNoLine(
          2,
          FORM_107_LINE_2,
          undefined,
          rowsUnder(
            'l2',
            a2,
            a2 === 'no',
            ['l2_rows'],
            <>
              <p className="form-help-text">{FORM_107_LINE_2_YES}</p>
              <AffairsRows
                list="l2_rows"
                rows={rowsOf('l2_rows')}
                onRowsChange={setRows('l2_rows')}
                legend={AFFAIRS_L2_ROW}
                add={AFFAIRS_L2_ADD}
                remove={AFFAIRS_L2_REMOVE}
              >
                {(row, index, change, name) => (
                  <>
                    {address('l2_rows', row, change, name)}
                    <fieldset className="form-field">
                      <legend className="form-label">{FORM_107_DATES_LIVED}</legend>
                      <AffairsDateCell
                        list="l2_rows"
                        index={index}
                        cell="from"
                        label={FORM_107_FROM}
                        row={row}
                        change={change}
                      />
                      <AffairsDateCell
                        list="l2_rows"
                        index={index}
                        cell="to"
                        label={FORM_107_TO}
                        row={row}
                        change={change}
                      />
                    </fieldset>
                  </>
                )}
              </AffairsRows>
            </>
          )
        )}
        <p className="form-help-text">{AFFAIRS_LINE_3_FROM}</p>
      </section>

      <section className="form-section">
        <h3 className="section-title">{FORM_107_PART_2}</h3>
        <p className="form-help-text">{AFFAIRS_COUNT_BACK}</p>
        <YearPrompt l4Year={l4Year} fillYear={fillYear} />
        {yesNoLine(
          4,
          FORM_107_LINE_4,
          FORM_107_LINE_4_HELP,
          a4 === 'yes' || shown.l4 ? (
            <IncomeGrid answers={answers} year={year} onChange={set} />
          ) : (
            a4 === 'no' && l4Kept && (
              <HiddenLine
                sentence={HIDDEN_ANSWERS}
                labelledby={legendOf('l4')}
                onShow={() => show('l4')}
                onDelete={() => set(Object.fromEntries(L4_AMOUNT_KEYS.map((key) => [key, null])))}
              />
            )
          )
        )}
        {yesNoLine(
          5,
          FORM_107_LINE_5,
          [FORM_107_LINE_5_HELP, FORM_107_LINE_5_LIST],
          rowsUnder(
            'l5',
            a5,
            a5 === 'no',
            ['l5_current_rows', 'l5_last_rows', 'l5_prior_rows'],
            <PeriodGroups year={year}>
              {(period, periodYear) => {
                const list = `l5_${period}_rows` as const;
                return (
                  <AffairsRows
                    list={list}
                    rows={rowsOf(list)}
                    onRowsChange={setRows(list)}
                    legend={AFFAIRS_L5_ROW}
                    add={AFFAIRS_L5_ADD}
                    remove={AFFAIRS_L5_REMOVE}
                    year={periodYear}
                  >
                    {(row, index, change) => (
                      <>
                        <AffairsText
                          list={list}
                          index={index}
                          cell="source"
                          label={FORM_107_COL_SOURCES}
                          row={row}
                          change={change}
                        />
                        <AffairsAmountCell
                          list={list}
                          index={index}
                          cell="amount"
                          label={FORM_107_COL_GROSS_EACH}
                          row={row}
                          change={change}
                        />
                      </>
                    )}
                  </AffairsRows>
                );
              }}
            </PeriodGroups>
          )
        )}
      </section>

      <section className="form-section">
        <h3 className="section-title">{FORM_107_PART_3}</h3>
        <p className="form-help-text">{AFFAIRS_COUNT_BACK}</p>
        <LineSixQuestion
          branch={branch}
          answer={l6Answer}
          // One click sends the answer with the question it answers (R-5)
          onAnswer={(next) => set({ l6_answer: next, l6_branch: branch })}
          onGoToStep={onGoToStep}
          unanswered={touched && l6Answer === null}
          rowsOpen={l6Answer === 'yes' || shown.l6 === true}
          legendId={legendOf('l6')}
        >
          {rowsUnder(
            'l6',
            l6Answer,
            l6Answer === 'no' || l6Stale,
            ['l6_rows'],
            <AffairsRows
              list="l6_rows"
              rows={rowsOf('l6_rows')}
              onRowsChange={setRows('l6_rows')}
              legend={AFFAIRS_L6_ROW}
              add={AFFAIRS_L6_ADD}
              remove={AFFAIRS_L6_REMOVE}
            >
              {lineSixRow}
            </AffairsRows>
          )}
        </LineSixQuestion>
        {yesNoLine(
          7,
          FORM_107_LINE_7,
          undefined,
          rowsUnder(
            'l7',
            a7,
            a7 === 'no',
            ['l7_rows'],
            <AffairsRows
              list="l7_rows"
              rows={rowsOf('l7_rows')}
              onRowsChange={setRows('l7_rows')}
              legend={AFFAIRS_L7_ROW}
              add={AFFAIRS_L7_ADD}
              remove={AFFAIRS_L7_REMOVE}
            >
              {insiderRow('l7_rows')}
            </AffairsRows>
          ),
          // Before the answer, as on the form
          insiderSentence(FORM_107_LINE_7_INCLUDE)
        )}
        {yesNoLine(
          8,
          FORM_107_LINE_8,
          undefined,
          rowsUnder(
            'l8',
            a8,
            a8 === 'no',
            ['l8_rows'],
            <AffairsRows
              list="l8_rows"
              rows={rowsOf('l8_rows')}
              onRowsChange={setRows('l8_rows')}
              legend={AFFAIRS_L8_ROW}
              add={AFFAIRS_L8_ADD}
              remove={AFFAIRS_L8_REMOVE}
            >
              {insiderRow('l8_rows')}
            </AffairsRows>
          ),
          insiderSentence(FORM_107_LINE_8_INCLUDE)
        )}
      </section>

      <section className="form-section">
        <h3 className="section-title">{FORM_107_PART_4}</h3>
        <p className="form-help-text">{AFFAIRS_COUNT_BACK}</p>
        {yesNoLine(
          9,
          FORM_107_LINE_9,
          FORM_107_LINE_9_LIST,
          rowsUnder(
            'l9',
            a9,
            a9 === 'no',
            ['l9_rows'],
            <AffairsRows
              list="l9_rows"
              rows={rowsOf('l9_rows')}
              onRowsChange={setRows('l9_rows')}
              legend={AFFAIRS_L9_ROW}
              add={AFFAIRS_L9_ADD}
              remove={AFFAIRS_L9_REMOVE}
            >
              {(row, index, change, name) => (
                <>
                  <AffairsText
                    list="l9_rows"
                    index={index}
                    cell="case_title"
                    label={FORM_107_COL_CASE_TITLE}
                    row={row}
                    change={change}
                  />
                  <AffairsText
                    list="l9_rows"
                    index={index}
                    cell="case_number"
                    label={FORM_107_COL_CASE_NUMBER}
                    row={row}
                    change={change}
                  />
                  <AffairsText
                    list="l9_rows"
                    index={index}
                    cell="nature"
                    label={FORM_107_COL_NATURE}
                    row={row}
                    change={change}
                  />
                  <fieldset className="form-field">
                    <legend className="form-label">{FORM_107_COL_COURT}</legend>
                    <PartyAddressFields
                      answers={row}
                      onChange={change}
                      name={{ key: 'court_name', label: FORM_107_COURT_NAME }}
                      streetKey="court_street"
                      cityKey="court_city"
                      stateKey="court_state"
                      zipKey="court_zip"
                      limits={LIMITS.l9_rows}
                      nameOf={name}
                      emptyState=""
                    />
                  </fieldset>
                  <fieldset className="form-field">
                    <legend className="form-label">{FORM_107_COL_STATUS}</legend>
                    {STATUSES.map(([value, label]) => (
                      <label key={value} className="ab-choice">
                        <input
                          type="radio"
                          name={name('status')}
                          value={value}
                          checked={row.status === value}
                          onChange={() => change({ status: value })}
                        />
                        {label}
                      </label>
                    ))}
                  </fieldset>
                </>
              )}
            </AffairsRows>
          )
        )}
        {yesNoLine(
          10,
          FORM_107_LINE_10,
          FORM_107_LINE_10_HELP,
          <>
            <GarnishmentDefinition />
            {rowsUnder(
              'l10',
              a10,
              a10 === 'no',
              ['l10_rows'],
              <AffairsRows
                list="l10_rows"
                rows={rowsOf('l10_rows')}
                onRowsChange={setRows('l10_rows')}
                legend={AFFAIRS_L10_ROW}
                add={AFFAIRS_L10_ADD}
                remove={AFFAIRS_L10_REMOVE}
              >
                {(row, index, change, name) => (
                  <>
                    {address('l10_rows', row, change, name, {
                      key: 'name',
                      label: FORM_107_CREDITOR_NAME,
                    })}
                    <AffairsText
                      list="l10_rows"
                      index={index}
                      cell="property"
                      label={FORM_107_COL_PROPERTY}
                      row={row}
                      change={change}
                    />
                    <AffairsDateCell
                      list="l10_rows"
                      index={index}
                      cell="date"
                      label={FORM_107_COL_DATE}
                      row={row}
                      change={change}
                    />
                    <AffairsAmountCell
                      list="l10_rows"
                      index={index}
                      cell="value"
                      label={FORM_107_COL_VALUE}
                      row={row}
                      change={change}
                    />
                    <AffairsTicks
                      list="l10_rows"
                      index={index}
                      legend={FORM_107_COL_WHAT_HAPPENED}
                      ticks={L10_TICKS}
                      row={row}
                      change={change}
                    />
                  </>
                )}
              </AffairsRows>
            )}
          </>
        )}
        {yesNoLine(
          11,
          FORM_107_LINE_11,
          undefined,
          rowsUnder(
            'l11',
            a11,
            a11 === 'no',
            ['l11_rows'],
            <AffairsRows
              list="l11_rows"
              rows={rowsOf('l11_rows')}
              onRowsChange={setRows('l11_rows')}
              legend={AFFAIRS_L11_ROW}
              add={AFFAIRS_L11_ADD}
              remove={AFFAIRS_L11_REMOVE}
            >
              {(row, index, change, name) => (
                <>
                  {address('l11_rows', row, change, name, {
                    key: 'name',
                    label: FORM_107_CREDITOR_NAME,
                  })}
                  <AffairsText
                    list="l11_rows"
                    index={index}
                    cell="action"
                    label={FORM_107_COL_ACTION}
                    row={row}
                    change={change}
                  />
                  <AffairsDateCell
                    list="l11_rows"
                    index={index}
                    cell="date"
                    label={FORM_107_COL_ACTION_DATE}
                    row={row}
                    change={change}
                  />
                  <AffairsAmountCell
                    list="l11_rows"
                    index={index}
                    cell="amount"
                    label={FORM_107_COL_AMOUNT}
                    row={row}
                    change={change}
                  />
                  {/* Only the last 4 digits, masked as typed (R-24) */}
                  <FormField
                    label={FORM_107_COL_LAST_4}
                    name={name('last_4')}
                    type="text"
                    inputMode="numeric"
                    autoComplete="off"
                    value={row.last_4 ?? ''}
                    onChange={(e) =>
                      change({ last_4: e.target.value.replace(/\D/g, '').slice(0, 4) })
                    }
                  />
                </>
              )}
            </AffairsRows>
          )
        )}
        {yesNoLine(
          12,
          FORM_107_LINE_12,
          undefined,
          <>
            <CustodianDefinition />
            {a12 === 'yes' || shown.l12 ? (
              <StatementBox
                rows={statement}
                onRowsChange={(rows) => set({ l12_statement: rows })}
              />
            ) : (
              a12 === 'no' &&
              statementKept && (
                <HiddenLine
                  sentence={HIDDEN_ANSWERS}
                  labelledby={legendOf('l12')}
                  onShow={() => show('l12')}
                  onDelete={() => set({ l12_statement: null })}
                />
              )
            )}
          </>
        )}
      </section>

      {/* A status, not an alert, mounted from the start so a screen reader reads what arrives */}
      <div role="status">
        {open.map((gap, index) => (
          <p key={index}>{gap.message}</p>
        ))}
      </div>
    </div>
  );
}
