/**
 * Step 11, The last few years, part 2 (forms step 4g-ii): Form 107 lines 13-28 in the form's words
 * and order, saved through PropertyAffairsAnswers. Every yes/no starts unanswered, No before Yes,
 * and no box is ticked for the filer, line 27's first box included (G5). A line's rows show under
 * its Yes; what was typed stays stored under a No, behind one line that offers Show and Delete, and
 * Show keeps it open for the visit (4d-R15). The form's own words show, and no panel (G3, G4).
 * Nothing here holds autosave: Continue's gate is the wizard's.
 *
 * It copies step 10's patterns (LastFewYears1Step.tsx) for its own lines on purpose (PF-84): a rule
 * change goes in both copies, and propertyGapCases.json and propertyBodyCase.json, which the server
 * runs too, are the arbiters. It keeps nothing a reload loses but each row's `_key` and a hidden
 * block's Show (R-37): every other thing it shows is worked out from the stored answers and Form
 * 101 line 12's answer. Each control's name is its record key, a row cell's `<list>_<i>_<cell>`.
 */
import { Fragment, useEffect, useState } from 'react';
import type { ReactNode } from 'react';
import { FormField } from '../../common';
import { PublicRecordNotice } from '../PublicRecordNotice';
import { YesNoThenDetails } from '../YesNoThenDetails';
import {
  AFFAIRS2_INTRO,
  AFFAIRS2_L15_FRAMING,
  AFFAIRS2_L27_SOLE,
  AFFAIRS2_SHEET_INFO,
  AFFAIRS2_TITLE,
  AFFAIRS_COUNT_BACK,
  AFFAIRS_FORM_SAYS,
  AFFAIRS_L13_ADD,
  AFFAIRS_L13_REMOVE,
  AFFAIRS_L13_ROW,
  AFFAIRS_L14_ADD,
  AFFAIRS_L14_REMOVE,
  AFFAIRS_L14_ROW,
  AFFAIRS_L15_ADD,
  AFFAIRS_L15_REMOVE,
  AFFAIRS_L15_ROW,
  AFFAIRS_L16_ADD,
  AFFAIRS_L16_REMOVE,
  AFFAIRS_L16_ROW,
  AFFAIRS_L17_ADD,
  AFFAIRS_L17_REMOVE,
  AFFAIRS_L17_ROW,
  AFFAIRS_L18_ADD,
  AFFAIRS_L18_REMOVE,
  AFFAIRS_L18_ROW,
  AFFAIRS_L19_ADD,
  AFFAIRS_L19_REMOVE,
  AFFAIRS_L19_ROW,
  AFFAIRS_L20_ADD,
  AFFAIRS_L20_REMOVE,
  AFFAIRS_L20_ROW,
  AFFAIRS_L21_ADD,
  AFFAIRS_L21_REMOVE,
  AFFAIRS_L21_ROW,
  AFFAIRS_L22_ADD,
  AFFAIRS_L22_REMOVE,
  AFFAIRS_L22_ROW,
  AFFAIRS_L23_ADD,
  AFFAIRS_L23_REMOVE,
  AFFAIRS_L23_ROW,
  AFFAIRS_L24_ADD,
  AFFAIRS_L24_REMOVE,
  AFFAIRS_L24_ROW,
  AFFAIRS_L25_ADD,
  AFFAIRS_L25_REMOVE,
  AFFAIRS_L25_ROW,
  AFFAIRS_L26_ADD,
  AFFAIRS_L26_REMOVE,
  AFFAIRS_L26_ROW,
  AFFAIRS_L27_ADD,
  AFFAIRS_L27_REMOVE,
  AFFAIRS_L27_ROW,
  AFFAIRS_L28_ADD,
  AFFAIRS_L28_REMOVE,
  AFFAIRS_L28_ROW,
  HIDDEN_ANSWERS,
} from '../../../constants/copy';
import { divisionOf } from '../../../constants/counties';
import {
  FORM_107_ACCESS_21,
  FORM_107_ACCESS_22,
  FORM_107_ACCOUNTANT,
  FORM_107_BUSINESS_NAME,
  FORM_107_CHARITY_HEAD,
  FORM_107_CHARITY_NAME,
  FORM_107_COL_ACCOUNT_DATE,
  FORM_107_COL_ACCOUNT_TYPE,
  FORM_107_COL_BUSINESS_NATURE,
  FORM_107_COL_CASE_NUMBER,
  FORM_107_COL_CASE_TITLE,
  FORM_107_COL_CONTENTS,
  FORM_107_COL_CONTRIBUTED,
  FORM_107_COL_CONTRIBUTED_DATE,
  FORM_107_COL_COURT,
  FORM_107_COL_EXCHANGE,
  FORM_107_COL_GIFT_DATES,
  FORM_107_COL_GIFTS,
  FORM_107_COL_INSURANCE,
  FORM_107_COL_LAST_4,
  FORM_107_COL_LAST_BALANCE,
  FORM_107_COL_LOSS,
  FORM_107_COL_LOSS_DATE,
  FORM_107_COL_LOSS_VALUE,
  FORM_107_COL_NATURE,
  FORM_107_COL_PAYMENT_AMOUNT,
  FORM_107_COL_PAYMENT_DATE,
  FORM_107_COL_PROPERTY,
  FORM_107_COL_PROPERTY_TRANSFERRED,
  FORM_107_COL_STATUS,
  FORM_107_COL_TRANSFER_DATE,
  FORM_107_COL_TRANSFERRED,
  FORM_107_COL_TRUST_PROPERTY,
  FORM_107_COURT_NAME,
  FORM_107_DATE_FORMAT,
  FORM_107_DATE_ISSUED,
  FORM_107_DATES_EXISTED,
  FORM_107_DEF_ENVIRONMENTAL_LAW,
  FORM_107_DEF_HAZARDOUS,
  FORM_107_DEF_SITE,
  FORM_107_EIN,
  FORM_107_EIN_WARNING,
  FORM_107_EMAIL,
  FORM_107_ENVIRONMENTAL_LAW,
  FORM_107_FROM,
  FORM_107_GIFT_PERSON,
  FORM_107_GIFTS_HEAD,
  FORM_107_GOVERNMENTAL_UNIT,
  FORM_107_INSTITUTION_NAME,
  FORM_107_INSURANCE_HELP,
  FORM_107_L20_KINDS,
  FORM_107_L26_STATUSES,
  FORM_107_L27_CONNECTIONS,
  FORM_107_LINE_13,
  FORM_107_LINE_13_YES,
  FORM_107_LINE_14,
  FORM_107_LINE_14_YES,
  FORM_107_LINE_15,
  FORM_107_LINE_16,
  FORM_107_LINE_16_INCLUDE,
  FORM_107_LINE_17,
  FORM_107_LINE_17_INCLUDE,
  FORM_107_LINE_18,
  FORM_107_LINE_18_INCLUDE,
  FORM_107_LINE_19,
  FORM_107_LINE_20,
  FORM_107_LINE_20_INCLUDE,
  FORM_107_LINE_21,
  FORM_107_LINE_22,
  FORM_107_LINE_23,
  FORM_107_LINE_24,
  FORM_107_LINE_25,
  FORM_107_LINE_26,
  FORM_107_LINE_27,
  FORM_107_LINE_27_NO,
  FORM_107_LINE_27_YES,
  FORM_107_LINE_28,
  FORM_107_LINE_28_YES,
  FORM_107_NAME,
  FORM_107_NOTICE_DATE,
  FORM_107_OWNER_NAME,
  FORM_107_PART_10,
  FORM_107_PART_10_LEAD,
  FORM_107_PART_10_REPORT,
  FORM_107_PART_11,
  FORM_107_PART_5,
  FORM_107_PART_6,
  FORM_107_PART_7,
  FORM_107_PART_8,
  FORM_107_PART_9,
  FORM_107_PAYER,
  FORM_107_PERSON_PAID,
  FORM_107_RELATIONSHIP,
  FORM_107_SITE_NAME,
  FORM_107_STILL_HAVE,
  FORM_107_STORAGE_NAME,
  FORM_107_TO,
  FORM_107_TRANSFEREE,
  FORM_107_TRUST_NAME,
  FORM_107_VALUE,
  FORM_107_WHERE_PROPERTY,
} from '../../../constants/formText';
import { WIZARD_STEPS } from '../../../constants/wizardSteps';
import type { AffairsRow, PropertyAffairs } from '../../../types/api';
import { fill } from './assets/assetGaps';
import { HiddenLine } from './petition/PetitionQuestions';
import { PartyAddressFields } from './petition/PartyAddressFields';
import { einNumber } from './petition/masks';
import { isBlankPetitionRow } from './petition/petitionGaps';
import {
  AffairsAmountCell,
  AffairsDateCell,
  AffairsRows,
  AffairsText,
  AffairsTextarea,
  AffairsTicks,
  openPropertyGaps,
} from './affairs';
import type { PropertyList } from './affairs/affairsGaps';
import { capsOf, hiddenRowsSentence, legendOf, yesNoOf } from './affairs/stepHelpers';

interface LastFewYears2StepProps {
  /** The record's answers, without the server's answered_on */
  answers: PropertyAffairs;
  onAnswersChange: (next: PropertyAffairs) => void;
  /** The household's county, which names the clerk in the public-record notice */
  county: string | null;
  /** Form 101 line 12's answer, which alone shows line 27's sole proprietor note (G5) */
  soleProprietor: string | null;
  /** Always true: no answer here holds autosave */
  onValidationChange: (valid: boolean) => void;
}

type Change = (changes: Partial<AffairsRow>) => void;
/** A row cell's control name, `<list>_<i>_<cell>`, from AffairsRows */
type Name = (cell: string) => string;
/** One row's boxes, as AffairsRows draws them */
type RowBoxes = (row: AffairsRow, index: number, change: Change, name: Name) => ReactNode;

const LINES = [13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28] as const;
type Line = (typeof LINES)[number];

const listOf = (line: Line) => `l${line}_rows` as PropertyList;

// Each list's caps by cell, for PartyAddressFields
const LIMITS = Object.fromEntries(
  LINES.map((line) => [listOf(line), capsOf(listOf(line))])
) as Record<PropertyList, Record<string, number>>;

// Each line's row templates: the legend, Add and Remove
const ROW_WORDS: Record<Line, readonly [string, string, string]> = {
  13: [AFFAIRS_L13_ROW, AFFAIRS_L13_ADD, AFFAIRS_L13_REMOVE],
  14: [AFFAIRS_L14_ROW, AFFAIRS_L14_ADD, AFFAIRS_L14_REMOVE],
  15: [AFFAIRS_L15_ROW, AFFAIRS_L15_ADD, AFFAIRS_L15_REMOVE],
  16: [AFFAIRS_L16_ROW, AFFAIRS_L16_ADD, AFFAIRS_L16_REMOVE],
  17: [AFFAIRS_L17_ROW, AFFAIRS_L17_ADD, AFFAIRS_L17_REMOVE],
  18: [AFFAIRS_L18_ROW, AFFAIRS_L18_ADD, AFFAIRS_L18_REMOVE],
  19: [AFFAIRS_L19_ROW, AFFAIRS_L19_ADD, AFFAIRS_L19_REMOVE],
  20: [AFFAIRS_L20_ROW, AFFAIRS_L20_ADD, AFFAIRS_L20_REMOVE],
  21: [AFFAIRS_L21_ROW, AFFAIRS_L21_ADD, AFFAIRS_L21_REMOVE],
  22: [AFFAIRS_L22_ROW, AFFAIRS_L22_ADD, AFFAIRS_L22_REMOVE],
  23: [AFFAIRS_L23_ROW, AFFAIRS_L23_ADD, AFFAIRS_L23_REMOVE],
  24: [AFFAIRS_L24_ROW, AFFAIRS_L24_ADD, AFFAIRS_L24_REMOVE],
  25: [AFFAIRS_L25_ROW, AFFAIRS_L25_ADD, AFFAIRS_L25_REMOVE],
  26: [AFFAIRS_L26_ROW, AFFAIRS_L26_ADD, AFFAIRS_L26_REMOVE],
  27: [AFFAIRS_L27_ROW, AFFAIRS_L27_ADD, AFFAIRS_L27_REMOVE],
  28: [AFFAIRS_L28_ROW, AFFAIRS_L28_ADD, AFFAIRS_L28_REMOVE],
};

// The form's ticks and choices, in its order: [cell or value, the form's words]
const L20_KINDS = (['checking', 'savings', 'money_market', 'brokerage', 'other'] as const).map(
  (cell, index) => [cell, FORM_107_L20_KINDS[index]] as const
);
const L26_STATUSES = (['pending', 'on_appeal', 'concluded'] as const).map(
  (value, index) => [value, FORM_107_L26_STATUSES[index]] as const
);
// Line 27's five connection boxes, each its own key, beside the form's words for it (R-19, R2-4)
const L27_TICKS = (
  ['l27_sole_proprietor', 'l27_llc', 'l27_partner', 'l27_officer', 'l27_owner'] as const
).map((key, index) => [key, FORM_107_L27_CONNECTIONS[index]] as const);

// The step 1 label line 27's note names, built from the wizard's own steps (Ruling 4gii-7)
const YOUR_INFORMATION = WIZARD_STEPS.find((step) => step.key === 'debtor_info')?.label ?? '';

const blank = (value: unknown) => typeof value !== 'string' || value.trim() === '';

export function LastFewYears2Step({
  answers,
  onAnswersChange,
  county,
  soleProprietor,
  onValidationChange,
}: LastFewYears2StepProps) {
  // Blocks the filer asked to see again: open for the rest of the visit (4d-R15)
  const [shown, setShown] = useState<Record<string, boolean>>({});
  useEffect(() => onValidationChange(true), [onValidationChange]);

  const set = (changes: Partial<PropertyAffairs>) => onAnswersChange({ ...answers, ...changes });
  const show = (block: string) => setShown((current) => ({ ...current, [block]: true }));
  const rowsOf = (list: PropertyList): AffairsRow[] => answers[list] ?? [];
  const answerOf = (line: Line) => yesNoOf(answers[`l${line}_answer`]);
  const keptRows = (list: PropertyList) =>
    rowsOf(list).filter((row) => !isBlankPetitionRow(row)).length;
  // Once any line is answered, a line still open says so
  const touched = LINES.some((line) => answers[`l${line}_answer`] != null);

  /** A line's rows, each named by the line's question then its legend (OC §2.6) */
  const rows = (line: Line, boxes: RowBoxes) => {
    const list = listOf(line);
    const [legend, add, remove] = ROW_WORDS[line];
    return (
      <AffairsRows
        list={list}
        rows={rowsOf(list)}
        onRowsChange={(next) => set({ [list]: next })}
        legend={legend}
        add={add}
        remove={remove}
        questionId={legendOf(`l${line}`)}
      >
        {boxes}
      </AffairsRows>
    );
  };

  /** A line's rows under its Yes, or after Show; rows kept under a No wait behind one line */
  const rowsUnder = (line: Line, open: ReactNode) => {
    const block = `l${line}`;
    const answer = answerOf(line);
    if (answer === 'yes' || shown[block]) return open;
    const count = answer === 'no' ? keptRows(listOf(line)) : 0;
    if (count === 0) return null;
    return (
      <HiddenLine
        sentence={hiddenRowsSentence(count)}
        labelledby={legendOf(block)}
        onShow={() => show(block)}
        onDelete={() => set({ [listOf(line)]: null })}
      />
    );
  };

  /** One line: the form's question, No then Yes, its help, and its rows */
  const yesNoLine = (
    line: Line,
    question: string,
    children: ReactNode,
    help?: { note?: string; beforeAnswer?: ReactNode }
  ) => {
    const answer = answerOf(line);
    return (
      <YesNoThenDetails
        question={question}
        name={`l${line}_answer`}
        legendId={legendOf(`l${line}`)}
        value={answer}
        onChange={(next) => set({ [`l${line}_answer`]: next })}
        note={help?.note}
        beforeAnswer={help?.beforeAnswer}
        unanswered={touched && answer === null}
      >
        {children}
      </YesNoThenDetails>
    );
  };

  /** A name, where the block has one, and an address, each box named `<list>_<i>_<prefix><part>` */
  const address = (
    list: PropertyList,
    row: AffairsRow,
    change: Change,
    name: Name,
    options: { nameBox?: { key: string; label: string }; prefix?: string; street2?: boolean } = {}
  ) => {
    const { nameBox, prefix = '', street2 = true } = options;
    return (
      <PartyAddressFields
        answers={row}
        onChange={change}
        name={nameBox}
        streetKey={`${prefix}street`}
        street2Key={street2 ? `${prefix}street_2` : undefined}
        cityKey={`${prefix}city`}
        stateKey={`${prefix}state`}
        zipKey={`${prefix}zip`}
        limits={LIMITS[list]}
        nameOf={name}
        emptyState=""
      />
    );
  };

  /**
   * Lines 13, 14, 16 and 17's two dates and two amounts, as the form pairs them: each box shows
   * the form's head as its label, and its name adds the box's number (OC §2.6, WCAG 2.5.3)
   */
  const pairs = (
    list: PropertyList,
    index: number,
    row: AffairsRow,
    change: Change,
    dateHead: string,
    amount: { cell: 'value' | 'amount'; head: string }
  ) =>
    ([1, 2] as const).map((n) => (
      <Fragment key={n}>
        <AffairsDateCell
          list={list}
          index={index}
          cell={`date_${n}`}
          label={dateHead}
          ariaLabel={`${dateHead} ${n}`}
          row={row}
          change={change}
        />
        <AffairsAmountCell
          list={list}
          index={index}
          cell={`${amount.cell}_${n}`}
          label={amount.head}
          ariaLabel={`${amount.head} ${n}`}
          row={row}
          change={change}
        />
      </Fragment>
    ));

  /** Lines 21 and 22's "Do you still have it?", nothing chosen (R-23) */
  const stillHave = (row: AffairsRow, change: Change, name: Name) => (
    <fieldset className="form-field">
      <legend className="form-label">{FORM_107_STILL_HAVE}</legend>
      {(['no', 'yes'] as const).map((value) => (
        <label key={value} className="ab-choice">
          <input
            type="radio"
            name={name('still_have')}
            value={value}
            checked={row.still_have === value}
            onChange={() => change({ still_have: value })}
          />
          {value === 'yes' ? 'Yes' : 'No'}
        </label>
      ))}
    </fieldset>
  );

  /** Lines 21 and 22's safe deposit box or storage unit, and who else had access to it */
  const depositRow =
    (list: 'l21_rows' | 'l22_rows', nameLabel: string, access: string): RowBoxes =>
    (row, index, change, name) => (
      <>
        {address(list, row, change, name, { nameBox: { key: 'name', label: nameLabel } })}
        <fieldset className="form-field">
          <legend className="form-label">{access}</legend>
          {address(list, row, change, name, {
            nameBox: { key: 'access_name', label: FORM_107_NAME },
            prefix: 'access_',
            street2: false,
          })}
        </fieldset>
        <AffairsTextarea
          list={list}
          index={index}
          cell="contents"
          label={FORM_107_COL_CONTENTS}
          row={row}
          change={change}
        />
        {stillHave(row, change, name)}
      </>
    );

  /**
   * Lines 24 and 25's site and governmental unit, each block a group named by the form's head
   * so their like-named boxes are told apart, then the law and the notice's date
   */
  const siteRow =
    (list: 'l24_rows' | 'l25_rows'): RowBoxes =>
    (row, index, change, name) => (
      <>
        <fieldset className="form-field">
          <legend className="form-label">{FORM_107_SITE_NAME}</legend>
          {address(list, row, change, name, {
            nameBox: { key: 'site_name', label: FORM_107_SITE_NAME },
            prefix: 'site_',
          })}
        </fieldset>
        <fieldset className="form-field">
          <legend className="form-label">{FORM_107_GOVERNMENTAL_UNIT}</legend>
          {address(list, row, change, name, {
            nameBox: { key: 'unit_name', label: FORM_107_GOVERNMENTAL_UNIT },
            prefix: 'unit_',
            street2: false,
          })}
        </fieldset>
        <AffairsText
          list={list}
          index={index}
          cell="law"
          label={FORM_107_ENVIRONMENTAL_LAW}
          row={row}
          change={change}
        />
        <AffairsDateCell
          list={list}
          index={index}
          cell="date"
          label={FORM_107_NOTICE_DATE}
          row={row}
          change={change}
        />
      </>
    );

  const lineTwentyRow: RowBoxes = (row, index, change, name) => {
    // The form prints the Other words only beside a ticked Other, so the box shows only then;
    // words kept under an unticked Other wait behind the hidden line (T5-OTHER, 4e-R16)
    const otherBlock = `l20_other_${row._key ?? index}`;
    const otherOpen = row.other === 'yes' || shown[otherBlock];
    return (
      <>
        {address('l20_rows', row, change, name, {
          nameBox: { key: 'name', label: FORM_107_INSTITUTION_NAME },
        })}
        {/* Only the last 4 digits, masked as typed (R-22) */}
        <FormField
          label={FORM_107_COL_LAST_4}
          name={name('last_4')}
          type="text"
          inputMode="numeric"
          autoComplete="off"
          value={row.last_4 ?? ''}
          onChange={(e) => change({ last_4: e.target.value.replace(/\D/g, '').slice(0, 4) })}
        />
        <AffairsTicks
          list="l20_rows"
          index={index}
          legend={FORM_107_COL_ACCOUNT_TYPE}
          ticks={L20_KINDS}
          row={row}
          change={change}
        >
          {otherOpen ? (
            <AffairsText
              list="l20_rows"
              index={index}
              cell="other_text"
              label={FORM_107_L20_KINDS[4]}
              row={row}
              change={change}
            />
          ) : (
            !blank(row.other_text) && (
              <HiddenLine
                sentence={HIDDEN_ANSWERS}
                labelledby={name('legend')}
                onShow={() => show(otherBlock)}
                onDelete={() => change({ other_text: undefined })}
              />
            )
          )}
        </AffairsTicks>
        <AffairsDateCell
          list="l20_rows"
          index={index}
          cell="date"
          label={FORM_107_COL_ACCOUNT_DATE}
          row={row}
          change={change}
        />
        <AffairsAmountCell
          list="l20_rows"
          index={index}
          cell="balance"
          label={FORM_107_COL_LAST_BALANCE}
          row={row}
          change={change}
        />
      </>
    );
  };

  const a13 = answerOf(13);
  const a14 = answerOf(14);
  const a27 = answerOf(27);
  const a28 = answerOf(28);

  // Line 27: the five boxes show while the line is unanswered or Yes; under a No, ticked boxes and
  // kept rows wait behind one line, whose Delete clears all of them (R-19)
  const ticksKept = L27_TICKS.some(([key]) => answers[key] === 'yes');
  const rowsKept27 = a27 === 'no' ? keptRows('l27_rows') : 0;
  const line27Open = a27 === 'yes' || shown.l27 === true;
  const boxesOpen = a27 !== 'no' || shown.l27 === true;

  const open = openPropertyGaps(answers);

  return (
    <div className="last-few-years-step">
      <h2 className="section-title">{AFFAIRS2_TITLE}</h2>
      <p className="section-description">{AFFAIRS2_INTRO}</p>
      <p className="form-help-text">{AFFAIRS2_SHEET_INFO}</p>
      <PublicRecordNotice division={divisionOf(county)} />

      <section className="form-section">
        <h3 className="section-title">{FORM_107_PART_5}</h3>
        <p className="form-help-text">{AFFAIRS_COUNT_BACK}</p>
        {yesNoLine(
          13,
          FORM_107_LINE_13,
          rowsUnder(
            13,
            <>
              {a13 === 'yes' && <p className="form-help-text">{FORM_107_LINE_13_YES}</p>}
              <p className="form-label">{FORM_107_GIFTS_HEAD}</p>
              {rows(13, (row, index, change, name) => (
                <>
                  {address('l13_rows', row, change, name, {
                    nameBox: { key: 'name', label: FORM_107_GIFT_PERSON },
                  })}
                  <AffairsText
                    list="l13_rows"
                    index={index}
                    cell="relationship"
                    label={FORM_107_RELATIONSHIP}
                    row={row}
                    change={change}
                  />
                  <AffairsTextarea
                    list="l13_rows"
                    index={index}
                    cell="description"
                    label={FORM_107_COL_GIFTS}
                    row={row}
                    change={change}
                  />
                  {pairs('l13_rows', index, row, change, FORM_107_COL_GIFT_DATES, {
                    cell: 'value',
                    head: FORM_107_VALUE,
                  })}
                </>
              ))}
            </>
          )
        )}
        {yesNoLine(
          14,
          FORM_107_LINE_14,
          rowsUnder(
            14,
            <>
              {a14 === 'yes' && <p className="form-help-text">{FORM_107_LINE_14_YES}</p>}
              <p className="form-label">{FORM_107_CHARITY_HEAD}</p>
              {rows(14, (row, index, change, name) => (
                <>
                  {address('l14_rows', row, change, name, {
                    nameBox: { key: 'name', label: FORM_107_CHARITY_NAME },
                  })}
                  <AffairsTextarea
                    list="l14_rows"
                    index={index}
                    cell="description"
                    label={FORM_107_COL_CONTRIBUTED}
                    row={row}
                    change={change}
                  />
                  {pairs('l14_rows', index, row, change, FORM_107_COL_CONTRIBUTED_DATE, {
                    cell: 'value',
                    head: FORM_107_VALUE,
                  })}
                </>
              ))}
            </>
          )
        )}
      </section>

      <section className="form-section">
        <h3 className="section-title">{FORM_107_PART_6}</h3>
        {yesNoLine(
          15,
          FORM_107_LINE_15,
          rowsUnder(
            15,
            rows(15, (row, index, change) => (
              <>
                <AffairsTextarea
                  list="l15_rows"
                  index={index}
                  cell="description"
                  label={FORM_107_COL_LOSS}
                  row={row}
                  change={change}
                />
                <AffairsTextarea
                  list="l15_rows"
                  index={index}
                  cell="insurance"
                  label={FORM_107_COL_INSURANCE}
                  helpText={FORM_107_INSURANCE_HELP}
                  row={row}
                  change={change}
                />
                <AffairsDateCell
                  list="l15_rows"
                  index={index}
                  cell="date"
                  label={FORM_107_COL_LOSS_DATE}
                  row={row}
                  change={change}
                />
                <AffairsAmountCell
                  list="l15_rows"
                  index={index}
                  cell="value"
                  label={FORM_107_COL_LOSS_VALUE}
                  row={row}
                  change={change}
                />
              </>
            ))
          ),
          // The one framing line (G11)
          { note: AFFAIRS2_L15_FRAMING }
        )}
      </section>

      <section className="form-section">
        <h3 className="section-title">{FORM_107_PART_7}</h3>
        <p className="form-help-text">{AFFAIRS_COUNT_BACK}</p>
        {yesNoLine(
          16,
          FORM_107_LINE_16,
          rowsUnder(
            16,
            rows(16, (row, index, change, name) => (
              <>
                {address('l16_rows', row, change, name, {
                  nameBox: { key: 'name', label: FORM_107_PERSON_PAID },
                })}
                <AffairsText
                  list="l16_rows"
                  index={index}
                  cell="email"
                  label={FORM_107_EMAIL}
                  row={row}
                  change={change}
                />
                <AffairsText
                  list="l16_rows"
                  index={index}
                  cell="payer"
                  label={FORM_107_PAYER}
                  row={row}
                  change={change}
                />
                <AffairsTextarea
                  list="l16_rows"
                  index={index}
                  cell="description"
                  label={FORM_107_COL_TRANSFERRED}
                  row={row}
                  change={change}
                />
                {pairs('l16_rows', index, row, change, FORM_107_COL_PAYMENT_DATE, {
                  cell: 'amount',
                  head: FORM_107_COL_PAYMENT_AMOUNT,
                })}
              </>
            ))
          ),
          {
            // The form's sentence and nothing of DigniFi's beside it (G4)
            beforeAnswer: (
              <>
                <p className="form-help-text">{AFFAIRS_FORM_SAYS}</p>
                <blockquote>
                  <p>{FORM_107_LINE_16_INCLUDE}</p>
                </blockquote>
              </>
            ),
          }
        )}
        {yesNoLine(
          17,
          FORM_107_LINE_17,
          rowsUnder(
            17,
            rows(17, (row, index, change, name) => (
              <>
                {address('l17_rows', row, change, name, {
                  nameBox: { key: 'name', label: FORM_107_PERSON_PAID },
                })}
                <AffairsTextarea
                  list="l17_rows"
                  index={index}
                  cell="description"
                  label={FORM_107_COL_TRANSFERRED}
                  row={row}
                  change={change}
                />
                {pairs('l17_rows', index, row, change, FORM_107_COL_PAYMENT_DATE, {
                  cell: 'amount',
                  head: FORM_107_COL_PAYMENT_AMOUNT,
                })}
              </>
            ))
          ),
          { note: FORM_107_LINE_17_INCLUDE }
        )}
        {yesNoLine(
          18,
          FORM_107_LINE_18,
          rowsUnder(
            18,
            rows(18, (row, index, change, name) => (
              <>
                {address('l18_rows', row, change, name, {
                  nameBox: { key: 'name', label: FORM_107_TRANSFEREE },
                })}
                <AffairsText
                  list="l18_rows"
                  index={index}
                  cell="relationship"
                  label={FORM_107_RELATIONSHIP}
                  row={row}
                  change={change}
                />
                <AffairsTextarea
                  list="l18_rows"
                  index={index}
                  cell="description"
                  label={FORM_107_COL_PROPERTY_TRANSFERRED}
                  row={row}
                  change={change}
                />
                <AffairsTextarea
                  list="l18_rows"
                  index={index}
                  cell="exchange"
                  label={FORM_107_COL_EXCHANGE}
                  row={row}
                  change={change}
                />
                <AffairsDateCell
                  list="l18_rows"
                  index={index}
                  cell="date"
                  label={FORM_107_COL_TRANSFER_DATE}
                  row={row}
                  change={change}
                />
              </>
            ))
          ),
          { note: FORM_107_LINE_18_INCLUDE }
        )}
        {yesNoLine(
          19,
          FORM_107_LINE_19,
          rowsUnder(
            19,
            rows(19, (row, index, change) => (
              <>
                <AffairsText
                  list="l19_rows"
                  index={index}
                  cell="trust"
                  label={FORM_107_TRUST_NAME}
                  row={row}
                  change={change}
                />
                <AffairsTextarea
                  list="l19_rows"
                  index={index}
                  cell="description"
                  label={FORM_107_COL_TRUST_PROPERTY}
                  row={row}
                  change={change}
                />
                <AffairsDateCell
                  list="l19_rows"
                  index={index}
                  cell="date"
                  label={FORM_107_COL_TRANSFER_DATE}
                  row={row}
                  change={change}
                />
              </>
            ))
          )
        )}
      </section>

      <section className="form-section">
        <h3 className="section-title">{FORM_107_PART_8}</h3>
        <p className="form-help-text">{AFFAIRS_COUNT_BACK}</p>
        {yesNoLine(20, FORM_107_LINE_20, rowsUnder(20, rows(20, lineTwentyRow)), {
          note: FORM_107_LINE_20_INCLUDE,
        })}
        {yesNoLine(
          21,
          FORM_107_LINE_21,
          rowsUnder(
            21,
            rows(21, depositRow('l21_rows', FORM_107_INSTITUTION_NAME, FORM_107_ACCESS_21))
          )
        )}
        {yesNoLine(
          22,
          FORM_107_LINE_22,
          rowsUnder(22, rows(22, depositRow('l22_rows', FORM_107_STORAGE_NAME, FORM_107_ACCESS_22)))
        )}
      </section>

      <section className="form-section">
        <h3 className="section-title">{FORM_107_PART_9}</h3>
        {yesNoLine(
          23,
          FORM_107_LINE_23,
          rowsUnder(
            23,
            rows(23, (row, index, change, name) => (
              <>
                {address('l23_rows', row, change, name, {
                  nameBox: { key: 'name', label: FORM_107_OWNER_NAME },
                })}
                <fieldset className="form-field">
                  <legend className="form-label">{FORM_107_WHERE_PROPERTY}</legend>
                  {address('l23_rows', row, change, name, { prefix: 'where_' })}
                </fieldset>
                <AffairsTextarea
                  list="l23_rows"
                  index={index}
                  cell="description"
                  label={FORM_107_COL_PROPERTY}
                  row={row}
                  change={change}
                />
                <AffairsAmountCell
                  list="l23_rows"
                  index={index}
                  cell="value"
                  label={FORM_107_VALUE}
                  row={row}
                  change={change}
                />
              </>
            ))
          )
        )}
      </section>

      <section className="form-section">
        <h3 className="section-title">{FORM_107_PART_10}</h3>
        {/* The form's definitions and its report sentence, once, as its own words (G3) */}
        <p className="form-help-text">{AFFAIRS_FORM_SAYS}</p>
        <blockquote>
          <p>{FORM_107_PART_10_LEAD}</p>
          <p>{FORM_107_DEF_ENVIRONMENTAL_LAW}</p>
          <p>{FORM_107_DEF_SITE}</p>
          <p>{FORM_107_DEF_HAZARDOUS}</p>
          <p>{FORM_107_PART_10_REPORT}</p>
        </blockquote>
        {yesNoLine(24, FORM_107_LINE_24, rowsUnder(24, rows(24, siteRow('l24_rows'))))}
        {yesNoLine(25, FORM_107_LINE_25, rowsUnder(25, rows(25, siteRow('l25_rows'))))}
        {yesNoLine(
          26,
          FORM_107_LINE_26,
          rowsUnder(
            26,
            rows(26, (row, index, change, name) => (
              <>
                <AffairsText
                  list="l26_rows"
                  index={index}
                  cell="case_title"
                  label={FORM_107_COL_CASE_TITLE}
                  row={row}
                  change={change}
                />
                <AffairsText
                  list="l26_rows"
                  index={index}
                  cell="case_number"
                  label={FORM_107_COL_CASE_NUMBER}
                  row={row}
                  change={change}
                />
                <AffairsTextarea
                  list="l26_rows"
                  index={index}
                  cell="nature"
                  label={FORM_107_COL_NATURE}
                  row={row}
                  change={change}
                />
                <fieldset className="form-field">
                  <legend className="form-label">{FORM_107_COL_COURT}</legend>
                  {address('l26_rows', row, change, name, {
                    nameBox: { key: 'court_name', label: FORM_107_COURT_NAME },
                    prefix: 'court_',
                    street2: false,
                  })}
                </fieldset>
                <fieldset className="form-field">
                  <legend className="form-label">{FORM_107_COL_STATUS}</legend>
                  {L26_STATUSES.map(([value, label]) => (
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
            ))
          )
        )}
      </section>

      <section className="form-section">
        <h3 className="section-title">{FORM_107_PART_11}</h3>
        <p className="form-help-text">{AFFAIRS_COUNT_BACK}</p>
        {yesNoLine(
          27,
          FORM_107_LINE_27,
          <>
            {a27 === 'no' && <p className="form-help-text">{FORM_107_LINE_27_NO}</p>}
            {line27Open ? (
              <>
                {a27 === 'yes' && <p className="form-help-text">{FORM_107_LINE_27_YES}</p>}
                {rows(27, (row, index, change, name) => (
                  <>
                    {address('l27_rows', row, change, name, {
                      nameBox: { key: 'name', label: FORM_107_BUSINESS_NAME },
                    })}
                    <AffairsTextarea
                      list="l27_rows"
                      index={index}
                      cell="nature"
                      label={FORM_107_COL_BUSINESS_NATURE}
                      row={row}
                      change={change}
                    />
                    {/* Nine digits as the form's 2 + 7 boxes print them, under the form's
                        warning (P11, R-21) */}
                    <FormField
                      label={FORM_107_EIN}
                      name={name('ein')}
                      type="text"
                      inputMode="numeric"
                      autoComplete="off"
                      helpText={FORM_107_EIN_WARNING}
                      value={row.ein ?? ''}
                      onChange={(e) => change({ ein: einNumber(e.target.value) })}
                    />
                    <AffairsText
                      list="l27_rows"
                      index={index}
                      cell="accountant"
                      label={FORM_107_ACCOUNTANT}
                      row={row}
                      change={change}
                    />
                    <fieldset className="form-field">
                      <legend className="form-label">{FORM_107_DATES_EXISTED}</legend>
                      <AffairsDateCell
                        list="l27_rows"
                        index={index}
                        cell="from"
                        label={FORM_107_FROM}
                        row={row}
                        change={change}
                      />
                      <AffairsDateCell
                        list="l27_rows"
                        index={index}
                        cell="to"
                        label={FORM_107_TO}
                        row={row}
                        change={change}
                      />
                    </fieldset>
                  </>
                ))}
              </>
            ) : (
              a27 === 'no' &&
              (ticksKept || rowsKept27 > 0) && (
                <HiddenLine
                  sentence={ticksKept ? HIDDEN_ANSWERS : hiddenRowsSentence(rowsKept27)}
                  labelledby={legendOf('l27')}
                  onShow={() => show('l27')}
                  onDelete={() =>
                    set({
                      l27_rows: null,
                      ...(ticksKept
                        ? Object.fromEntries(L27_TICKS.map(([key]) => [key, null]))
                        : {}),
                    })
                  }
                />
              )
            )}
          </>,
          {
            // In the form's order: the five boxes under the question, then No and Yes (OC §1.4)
            beforeAnswer: (
              <>
                {soleProprietor === 'yes' && (
                  <p className="form-help-text">
                    {fill(AFFAIRS2_L27_SOLE, { step: YOUR_INFORMATION })}
                  </p>
                )}
                {boxesOpen && (
                  <div className="form-field">
                    {L27_TICKS.map(([key, label]) => (
                      <label key={key} className="ab-choice">
                        <input
                          type="checkbox"
                          name={key}
                          checked={answers[key] === 'yes'}
                          onChange={(e) => set({ [key]: e.target.checked ? 'yes' : null })}
                        />
                        {label}
                      </label>
                    ))}
                  </div>
                )}
              </>
            ),
          }
        )}
        {yesNoLine(
          28,
          FORM_107_LINE_28,
          rowsUnder(
            28,
            <>
              {a28 === 'yes' && <p className="form-help-text">{FORM_107_LINE_28_YES}</p>}
              {rows(28, (row, index, change, name) => (
                <>
                  {address('l28_rows', row, change, name, {
                    nameBox: { key: 'name', label: FORM_107_NAME },
                  })}
                  <AffairsDateCell
                    list="l28_rows"
                    index={index}
                    cell="date"
                    label={FORM_107_DATE_ISSUED}
                    helpText={FORM_107_DATE_FORMAT}
                    row={row}
                    change={change}
                  />
                </>
              ))}
            </>
          )
        )}
      </section>

      {/* A status, not an alert, mounted from the start so a screen reader reads what arrives */}
      <div role="status">
        {open.map((message, index) => (
          <p key={index}>{message}</p>
        ))}
      </div>
    </div>
  );
}
