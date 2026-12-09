/**
 * Review Step - Summary of all entered information
 *
 * Allows users to review and edit their information before
 * submitting for means test calculation.
 */

import { useEffect } from 'react';
import { Button } from '../../common';
import { UPLDisclaimer } from '../../compliance';
import { FilingGuide } from '../../guide/FilingGuide';
import { UPL_REVIEW_DISCLAIMER } from '../../../constants/upl';
import { divisionOf } from '../../../constants/counties';
import {
  AFFAIRS_REVIEW_ANSWERED_ON,
  GO_TO_STEP_FOR_ROW,
  NOT_ANSWERED_YET,
  OLD_ASSET_TYPE_WORDS,
  OLD_ROWS_HEADING,
  ONE_ITEM,
  PRIORITY_NO,
  PRIORITY_NOT_SURE,
  REVIEW_ASSET_PART,
  REVIEW_ASSET_ROW,
  REVIEW_ASSISTANCE,
  REVIEW_DEDUCTIONS,
  REVIEW_ENTRIES,
  REVIEW_GAPS_UNAVAILABLE,
  REVIEW_HOUSEHOLD_COUNT,
  REVIEW_INTRO,
  REVIEW_LINE_3,
  REVIEW_LINKED_PAYMENTS,
  REVIEW_MONTHLY_TOTAL,
  REVIEW_NO_CODEBTORS,
  REVIEW_NO_CONTRACTS,
  REVIEW_NO_DEBTS,
  REVIEW_NO_ENTRIES,
  REVIEW_NEXT_PAGES,
  REVIEW_NOTHING_MISSING,
  REVIEW_NOW_DIFFERENT,
  REVIEW_PAST_DUE,
  REVIEW_PRINTS_ATTACHED_PAGES,
  REVIEW_PRINTS_BY_HAND,
  REVIEW_PRINTS_FORM_101_LINE,
  REVIEW_PRINTS_FORM_107,
  REVIEW_PRINTS_HEADING,
  REVIEW_PRINTS_LINE_17_NOTE,
  REVIEW_RENT_OR_LOT_RENT,
  REVIEW_SPOUSE_ASSISTANCE,
  REVIEW_SPOUSE_DEDUCTIONS,
  REVIEW_SPOUSE_ENTRIES,
  REVIEW_SPOUSE_NOW_DIFFERENT,
  REVIEW_TYPED_TOTAL,
  REVIEW_UNNAMED_CODEBTOR,
  REVIEW_UNNAMED_CONTRACT,
  REVIEW_VALUE_NOT_KNOWN,
  REVIEW_YES_NO,
  VALUE_UNKNOWN_HEADING,
} from '../../../constants/copy';
import {
  CODEBTOR_RELATIONSHIP_WORDS,
  CONTRACT_TYPE_WORDS,
  DEBT_TYPE_WORDS,
} from '../../../constants/claims';
import { linkedSums } from './claims/linkedPayments';
import { ReviewQuestions, openReviewGaps } from './petition';
import { fill, isPriorityType } from './claims/claimNames';
import { WIZARD_STEPS } from '../../../constants/wizardSteps';
import { AB_PARTS, ASSET_LINES } from '../../../constants/assetLines';
import { deductionsTotal, takeHomePayNotEntered } from '../../../utils/takeHomePay';
import {
  AB_LINE_WORDS,
  AB_PART_TITLES,
  FORM_101_LINE_13_NO,
  FORM_101_LINE_17_CHAPTER_7,
  FORM_101_LINE_7_CHAPTER_7,
  FORM_107_ATTACHED_PAGES,
  MARRIAGE_ANSWER_WORDS,
  MARRIED_NOT_FILING,
  NONPRIORITY_AMOUNT_LABEL,
  PRIORITY_AMOUNT_LABEL,
  PRIORITY_TYPE_WORDS,
} from '../../../constants/formText';
import type {
  CompletionGap,
  DebtorInfo,
  IncomeInfo,
  ExpenseInfo,
  AssetInfo,
  DebtInfo,
  ExecutoryContract,
  ClaimAnswers,
  Codebtor,
  GuideFacts,
  IncomeEntry,
  PetitionAnswers,
  SpouseIncome,
  YesNo,
} from '../../../types/api';

interface ReviewStepProps {
  debtorData: Partial<DebtorInfo>;
  incomeData: Partial<IncomeInfo>;
  spouseIncomeData: SpouseIncome;
  /** The business and rental list as the Income step sends it: null while unanswered */
  entries: IncomeEntry[] | null;
  /** The spouse's list, the same way */
  spouseEntries: IncomeEntry[] | null;
  expenseData: Partial<ExpenseInfo>;
  assetsData: Partial<AssetInfo>[];
  debtsData: Partial<DebtInfo>[];
  contractsData: ExecutoryContract[];
  codebtorsData: Codebtor[];
  /** What the filer pressed on the claim steps, so an empty list says so */
  claimAnswers?: ClaimAnswers;
  /** Form 122A-1 line 13's count, or null while the server can't work it out */
  householdCount: number | null;
  county: string | null;
  onValidationChange: (isValid: boolean) => void;
  /** Form 101's answers, which step 12 asks on this page (4i-i) */
  petitionAnswers: PetitionAnswers;
  /** Step 12's answers changed */
  onPetitionChange: (next: PetitionAnswers) => void;
  /**
   * What the server says is missing: null until a read has returned. After a failed read it holds
   * the reasons a refused Complete gave, if it gave any. Otherwise it holds the list a quiet read
   * (after a Review save) kept, which is null after a failed read when Review shows or after a
   * refused Complete, since those two reads clear it first (I15, PL-17).
   */
  gaps: CompletionGap[] | null;
  /** Whether that read is still out, has returned, or failed */
  gapsStatus: 'loading' | 'done' | 'failed';
  /** Moves to a wizard step, the way Go Back does */
  onGoToStep?: (stepNumber: number) => void;
  /** The day step 10's answers last changed (an ISO date), or null before they are first given */
  affairsAnsweredOn?: string | null;
  /** The signing and filing guide's figures, from the wizard's session read, or null (R-8) */
  guideFacts: GuideFacts | null;
}

const MONTHS = [
  'January',
  'February',
  'March',
  'April',
  'May',
  'June',
  'July',
  'August',
  'September',
  'October',
  'November',
  'December',
];

/**
 * "2026-09-30" as "September 30, 2026", read from the string's own parts: `new Date('2026-09-30')`
 * is midnight UTC, which is the day before in America/Chicago (R-30)
 */
function dateInWords(iso: string): string {
  const [year, month, day] = iso.split('-').map(Number);
  return `${MONTHS[month - 1]} ${day}, ${year}`;
}

/**
 * The later of two "YYYY-MM-DD" dates, or either one alone, or null: Form 107's two records each
 * keep the day they last changed, and Review names the later (G6, R-32). The strings are compared
 * as they are, since that form orders as dates, never through `new Date` (R-30).
 */
// eslint-disable-next-line react-refresh/only-export-components
export function laterIsoDate(a: string | null, b: string | null): string | null {
  if (a === null) return b;
  if (b === null) return a;
  return a > b ? a : b;
}

export function ReviewStep({
  debtorData,
  incomeData,
  spouseIncomeData,
  entries,
  spouseEntries,
  expenseData,
  assetsData,
  debtsData,
  contractsData,
  codebtorsData,
  claimAnswers = {},
  householdCount,
  county,
  onValidationChange,
  petitionAnswers,
  onPetitionChange,
  gaps,
  gapsStatus,
  onGoToStep,
  affairsAnsweredOn = null,
  guideFacts,
}: ReviewStepProps) {
  // Invalid only while a list that came back holds a gate. While the check is loading or has
  // failed the server decides: it refuses a gate anyway, and a check that never answers must not
  // leave the filer on a page whose one button is disabled (step 4a, 4a-R3).
  // Step 12's own entries are left out: they go stale the moment an answer here changes, and the
  // live check of the answers on screen (reviewGate in the wizard) stands in for them (PL-10).
  const otherGaps = (gaps ?? []).filter((gap) => gap.step !== 'review');
  const holdsGate = gapsStatus === 'done' && otherGaps.some((gap) => gap.kind === 'gate');
  useEffect(() => {
    onValidationChange(!holdsGate);
  }, [holdsGate, onValidationChange]);
  const stepTwelveGaps = openReviewGaps(petitionAnswers);

  const formatCurrency = (amount?: number | null) => {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'USD',
    }).format(amount || 0);
  };

  // The typed total never holds a linked payment; Review adds them in cents (3c4 R8)
  const linkedTotal = linkedSums(debtsData, contractsData, assetsData).allLinked;
  const monthlyTotal =
    (Math.round((expenseData.total_monthly_expenses || 0) * 100) + Math.round(linkedTotal * 100)) /
    100;

  const fullName =
    [debtorData.first_name, debtorData.middle_name, debtorData.last_name]
      .filter(Boolean)
      .join(' ') || '—';

  const marriage = incomeData.marital_status
    ? incomeData.marital_status === 'not_married' ||
      incomeData.marital_status === 'married_spouse_filing'
      ? MARRIAGE_ANSWER_WORDS[incomeData.marital_status]
      : `${MARRIED_NOT_FILING} ${MARRIAGE_ANSWER_WORDS[incomeData.marital_status]}`
    : NOT_ANSWERED_YET;

  const spouseAtHome = incomeData.marital_status === 'married_together';

  const yesNo = (answer?: YesNo | null) => (answer ? REVIEW_YES_NO[answer] : NOT_ANSWERED_YET);

  const entriesText = (list: IncomeEntry[] | null) => {
    if (list === null) return NOT_ANSWERED_YET;
    if (list.length === 0) return REVIEW_NO_ENTRIES;
    return list.map((entry) => entry.description?.trim() || NOT_ANSWERED_YET).join('; ');
  };

  const deductionsText = (data: Partial<IncomeInfo> | SpouseIncome) =>
    takeHomePayNotEntered(data) ? NOT_ANSWERED_YET : formatCurrency(deductionsTotal(data));

  const takeHomePayLabel = WIZARD_STEPS.find((step) => step.key === 'take_home_pay')?.label;

  // A row by what the filer typed, then its line's words: a line 16 row or a place has no description
  const assetLabel = (asset: Partial<AssetInfo>) => {
    const key = asset.ab_line as string;
    const name =
      asset.description?.trim() ||
      asset.details?.street?.trim() ||
      asset.details?.make?.trim() ||
      AB_LINE_WORDS[key].words;
    // A function, since a string replacement would read a $ the filer typed as a pattern
    return REVIEW_ASSET_ROW.replace('{key}', key).replace('{name}', () => name);
  };

  // A value the filer doesn't know is an answer and no $0, and a typed $0 is one too
  const assetValue = (asset: Partial<AssetInfo>) => {
    if (asset.current_value !== null && asset.current_value !== undefined) {
      return formatCurrency(asset.current_value);
    }
    return asset.details?.value_unknown ? REVIEW_VALUE_NOT_KNOWN : NOT_ANSWERED_YET;
  };

  const oldAssets = assetsData.filter(
    (asset) => asset.ab_line === null || asset.ab_line === undefined
  );
  // ordered_assets's order, as the form prints them: the catalog, then id, with a row not saved yet
  // last, where the id it gets will put it
  const assetsOnLines = ASSET_LINES.flatMap((line) =>
    assetsData
      .filter((asset) => asset.ab_line === line.key)
      .sort((a, b) => (a.id ?? Infinity) - (b.id ?? Infinity))
  );
  const assetParts = AB_PARTS.map((part) => ({
    part,
    rows: assetsOnLines.filter(
      (asset) => ASSET_LINES.find((line) => line.key === asset.ab_line)?.part === part
    ),
  })).filter(({ rows }) => rows.length > 0);
  const unknownAssets = assetsOnLines.filter(
    (asset) => asset.details?.value_unknown || asset.details?.entire_unknown
  );
  const assetsStep = WIZARD_STEPS.find((step) => step.key === 'assets');

  return (
    <div className="review-step">
      {/* Below the wizard's alert, which keeps Complete's general message (step 3a1 spec §4.4).
          A polite live region from the start, so a screen reader reads out the reasons a
          refused Complete adds to it. */}
      <div className="review-reasons" aria-live="polite">
        {gapsStatus === 'failed' && otherGaps.length === 0 && <p>{REVIEW_GAPS_UNAVAILABLE}</p>}
        {/* The pair needs the whole server list empty, step 12's entries included, and step 12's
            live answers clean (PL-17, OC 2.11) */}
        {gapsStatus === 'done' && (gaps ?? []).length === 0 && stepTwelveGaps.length === 0 && (
          <>
            <p>{REVIEW_NOTHING_MISSING}</p>
            <p>{REVIEW_NEXT_PAGES}</p>
          </>
        )}
        {(gapsStatus === 'done' || gapsStatus === 'failed') && otherGaps.length > 0 && (
          <section className="review-section">
            <ul className="review-list">
              {otherGaps.map(({ message, step: stepKey }, index) => {
                // A step this browser doesn't know (a server ahead of it) gets its words, no button
                const step = WIZARD_STEPS.find((wizardStep) => wizardStep.key === stepKey);
                return (
                  <li key={index} className="review-list-item">
                    <span>{message}</span>
                    {step && (
                      <Button variant="outline" size="sm" onClick={() => onGoToStep?.(step.number)}>
                        Go to {step.label}
                      </Button>
                    )}
                  </li>
                );
              })}
            </ul>
          </section>
        )}
      </div>

      <div className="info-box">
        <h3 className="info-title">Review Your Information</h3>
        <p className="info-message">{REVIEW_INTRO}</p>
      </div>

      {/* Debtor Info Summary */}
      <section className="review-section">
        <h4 className="review-section-title">Personal Information</h4>
        <div className="review-grid">
          <div className="review-field">
            <span className="review-field-label">Name</span>
            <span className="review-field-value">{fullName}</span>
          </div>
          <div className="review-field">
            <span className="review-field-label">SSN</span>
            <span className="review-field-value">***-**-{debtorData.ssn?.slice(-4) || '****'}</span>
          </div>
        </div>
      </section>

      {/* Household Summary */}
      <section className="review-section">
        <h4 className="review-section-title">Your household</h4>
        <div className="review-grid">
          <div className="review-field">
            <span className="review-field-label">County</span>
            <span className="review-field-value">{county ?? NOT_ANSWERED_YET}</span>
          </div>
          <div className="review-field">
            <span className="review-field-label">Your marriage</span>
            <span className="review-field-value">{marriage}</span>
          </div>
          <div className="review-field">
            <span className="review-field-label">{REVIEW_HOUSEHOLD_COUNT}</span>
            <span className="review-field-value">{householdCount ?? NOT_ANSWERED_YET}</span>
          </div>
        </div>
      </section>

      {/* Income Summary */}
      <section className="review-section">
        <h4 className="review-section-title">Income</h4>
        <div className="review-grid">
          <div className="review-field">
            <span className="review-field-label">Total Monthly Income</span>
            <span className="review-field-value">
              {formatCurrency(incomeData.total_monthly_income)}
            </span>
          </div>
          <div className="review-field">
            <span className="review-field-label">{REVIEW_ENTRIES}</span>
            <span className="review-field-value">{entriesText(entries)}</span>
          </div>
          <div className="review-field">
            <span className="review-field-label">{REVIEW_NOW_DIFFERENT}</span>
            <span className="review-field-value">{yesNo(incomeData.income_now_different)}</span>
          </div>
          <div className="review-field">
            <span className="review-field-label">{REVIEW_ASSISTANCE}</span>
            <span className="review-field-value">{yesNo(incomeData.assistance_answer)}</span>
          </div>
          {spouseAtHome && (
            <>
              <div className="review-field">
                <span className="review-field-label">{REVIEW_SPOUSE_ENTRIES}</span>
                <span className="review-field-value">{entriesText(spouseEntries)}</span>
              </div>
              <div className="review-field">
                <span className="review-field-label">{REVIEW_SPOUSE_NOW_DIFFERENT}</span>
                <span className="review-field-value">
                  {yesNo(spouseIncomeData.income_now_different)}
                </span>
              </div>
              <div className="review-field">
                <span className="review-field-label">{REVIEW_SPOUSE_ASSISTANCE}</span>
                <span className="review-field-value">
                  {yesNo(spouseIncomeData.assistance_answer)}
                </span>
              </div>
            </>
          )}
        </div>
      </section>

      {/* Take-home pay Summary */}
      <section className="review-section">
        <h4 className="review-section-title">{takeHomePayLabel}</h4>
        <div className="review-grid">
          <div className="review-field">
            <span className="review-field-label">{REVIEW_DEDUCTIONS}</span>
            <span className="review-field-value">{deductionsText(incomeData)}</span>
          </div>
          {spouseAtHome && (
            <div className="review-field">
              <span className="review-field-label">{REVIEW_SPOUSE_DEDUCTIONS}</span>
              <span className="review-field-value">{deductionsText(spouseIncomeData)}</span>
            </div>
          )}
        </div>
      </section>

      {/* Expenses Summary */}
      <section className="review-section">
        <h4 className="review-section-title">Monthly Expenses</h4>
        <div className="review-grid">
          <div className="review-field">
            <span className="review-field-label">{REVIEW_RENT_OR_LOT_RENT}</span>
            <span className="review-field-value">
              {formatCurrency(expenseData.rent_or_mortgage)}
            </span>
          </div>
          <div className="review-field">
            <span className="review-field-label">{REVIEW_TYPED_TOTAL}</span>
            <span className="review-field-value">
              {formatCurrency(expenseData.total_monthly_expenses)}
            </span>
          </div>
          <div className="review-field">
            <span className="review-field-label">{REVIEW_LINKED_PAYMENTS}</span>
            <span className="review-field-value">{formatCurrency(linkedTotal)}</span>
          </div>
          <div className="review-field">
            <span className="review-field-label">{REVIEW_MONTHLY_TOTAL}</span>
            <span className="review-field-value">{formatCurrency(monthlyTotal)}</span>
          </div>
          <div className="review-field">
            <span className="review-field-label">{REVIEW_LINE_3}</span>
            <span className="review-field-value">{yesNo(expenseData.expenses_include_others)}</span>
          </div>
        </div>
      </section>

      {/* Assets Summary */}
      <section className="review-section">
        <h4 className="review-section-title">Assets ({assetsData.length})</h4>
        {assetsData.length === 0 ? (
          <p className="review-empty">No assets listed.</p>
        ) : (
          <>
            {oldAssets.length > 0 && (
              <>
                <h5 className="ab-subheading">{OLD_ROWS_HEADING}</h5>
                <ul className="review-list">
                  {oldAssets.map((asset, index) => (
                    <li key={asset.id ?? index} className="review-list-item">
                      <span>
                        {asset.description?.trim() || ONE_ITEM}
                        {asset.asset_type && OLD_ASSET_TYPE_WORDS[asset.asset_type]
                          ? ` (${OLD_ASSET_TYPE_WORDS[asset.asset_type]})`
                          : ''}
                      </span>
                      <span className="review-field-value">{assetValue(asset)}</span>
                    </li>
                  ))}
                </ul>
              </>
            )}
            {assetParts.map(({ part, rows }) => (
              <div key={part}>
                <h5 className="ab-subheading">
                  {REVIEW_ASSET_PART.replace('{n}', String(part)).replace(
                    '{title}',
                    AB_PART_TITLES[part]
                  )}
                </h5>
                <ul className="review-list">
                  {rows.map((asset, index) => (
                    <li key={asset.id ?? index} className="review-list-item">
                      <span>{assetLabel(asset)}</span>
                      <span className="review-field-value">{assetValue(asset)}</span>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
            {unknownAssets.length > 0 && (
              <>
                <h5 className="ab-subheading">{VALUE_UNKNOWN_HEADING}</h5>
                <ul className="review-list">
                  {unknownAssets.map((asset, index) => (
                    <li key={asset.id ?? index} className="review-list-item">
                      <span>{assetLabel(asset)}</span>
                      {assetsStep && (
                        <Button
                          variant="outline"
                          size="sm"
                          aria-label={GO_TO_STEP_FOR_ROW.replace(
                            '{step}',
                            assetsStep.label
                          ).replace('{row}', () => assetLabel(asset))}
                          onClick={() => onGoToStep?.(assetsStep.number)}
                        >
                          Go to {assetsStep.label}
                        </Button>
                      )}
                    </li>
                  ))}
                </ul>
              </>
            )}
          </>
        )}
      </section>

      {/* Debts Summary */}
      <section className="review-section">
        <h4 className="review-section-title">Amounts Owed ({debtsData.length})</h4>
        {debtsData.length === 0 ? (
          <p className="review-empty">
            {claimAnswers.no_debts === true ? REVIEW_NO_DEBTS : 'No amounts owed listed.'}
          </p>
        ) : (
          <ul className="review-list">
            {debtsData.map((debt, index) => (
              <li key={debt.id || index} className="review-list-item">
                <span>
                  {debt.creditor_name || 'Unnamed Creditor'}
                  {debt.debt_type && DEBT_TYPE_WORDS[debt.debt_type]
                    ? ` (${DEBT_TYPE_WORDS[debt.debt_type]})`
                    : ''}
                  {!debt.is_secured && debt.priority_answer && (
                    <span style={{ display: 'block' }}>
                      {debt.priority_answer === 'no'
                        ? PRIORITY_NO
                        : debt.priority_answer === 'not_sure'
                          ? PRIORITY_NOT_SURE
                          : debt.priority_answer === 'other' && debt.priority_other?.trim()
                            ? `${PRIORITY_TYPE_WORDS.other}: ${debt.priority_other.trim()}`
                            : PRIORITY_TYPE_WORDS[debt.priority_answer]}
                    </span>
                  )}
                  {(
                    [
                      [PRIORITY_AMOUNT_LABEL, debt.priority_amount],
                      [NONPRIORITY_AMOUNT_LABEL, debt.nonpriority_amount],
                      [REVIEW_PAST_DUE, debt.past_due_amount],
                    ] as const
                  ).map(([label, figure]) =>
                    debt.is_secured ||
                    !isPriorityType(debt.priority_answer) ||
                    figure === null ||
                    figure === undefined ? null : (
                      <span key={label} style={{ display: 'block' }}>
                        {label}: {formatCurrency(figure)}
                      </span>
                    )
                  )}
                </span>
                <span className="review-field-value">{formatCurrency(debt.amount_owed)}</span>
              </li>
            ))}
          </ul>
        )}
      </section>

      {/* Contracts Summary */}
      <section className="review-section">
        <h4 className="review-section-title">Contracts & Leases ({contractsData.length})</h4>
        {contractsData.length === 0 ? (
          <p className="review-empty">
            {claimAnswers.contracts_answer === 'no'
              ? REVIEW_NO_CONTRACTS
              : 'No contracts or leases listed.'}
          </p>
        ) : (
          <ul className="review-list">
            {contractsData.map((contract, index) => (
              <li key={contract.id || index} className="review-list-item">
                <span>
                  {contract.counterparty_name || REVIEW_UNNAMED_CONTRACT}
                  {contract.contract_type && CONTRACT_TYPE_WORDS[contract.contract_type]
                    ? ` (${CONTRACT_TYPE_WORDS[contract.contract_type]})`
                    : ''}
                </span>
              </li>
            ))}
          </ul>
        )}
      </section>

      {/* Codebtors Summary */}
      <section className="review-section">
        <h4 className="review-section-title">Codebtors ({codebtorsData.length})</h4>
        {codebtorsData.length === 0 ? (
          <p className="review-empty">
            {claimAnswers.codebtors_answer === 'no' ? REVIEW_NO_CODEBTORS : 'No codebtors listed.'}
          </p>
        ) : (
          <ul className="review-list">
            {codebtorsData.map((codebtor, index) => (
              <li key={codebtor.id || index} className="review-list-item">
                <span>
                  {codebtor.name || REVIEW_UNNAMED_CODEBTOR}
                  {codebtor.relationship && CODEBTOR_RELATIONSHIP_WORDS[codebtor.relationship]
                    ? ` (${CODEBTOR_RELATIONSHIP_WORDS[codebtor.relationship]})`
                    : ''}
                </span>
              </li>
            ))}
          </ul>
        )}
      </section>

      {/* Steps 10 and 11 have no section of their own: their open answers are in the list above (R-REVIEW-ONCE) */}
      {affairsAnsweredOn && (
        <p className="form-help-text">
          {fill(AFFAIRS_REVIEW_ANSWERED_ON, { date: dateInWords(affairsAnsweredOn) })}
        </p>
      )}

      <ReviewQuestions answers={petitionAnswers} onChange={onPetitionChange} />

      {/* Always mounted, so a screen reader reads out what a changed answer leaves open; it lists
          every open gate and detail whatever was touched, since Complete is held by the gates
          whatever the server says (R-10) */}
      <div role="status">
        {stepTwelveGaps.length > 0 && (
          <ul className="review-list">
            {stepTwelveGaps.map(({ message }) => (
              <li key={message} className="review-list-item">
                <span>{message}</span>
              </li>
            ))}
          </ul>
        )}
      </div>

      <FilingGuide
        view="review"
        facts={guideFacts}
        division={divisionOf(county)}
        counselingNotYet={petitionAnswers.credit_counseling === 'not_yet'}
      />

      {/* What prints for everyone who files under Chapter 7, in the forms' own words (I11). Four
          tests pin what each item claims: test_petition_ticks_chapter_7_on_both_pages (line 7's
          boxes) and test_line_13_says_not_filing_under_chapter_11_for_everyone
          (test_form_101_schema.py), line 17's Chapter 7 box in that file's bare-session
          dictionary, and check29's tests in test_form_107_prints.py. A change to one of those
          bindings changes this note. */}
      <section className="review-section">
        <h4 className="review-section-title">{REVIEW_PRINTS_HEADING}</h4>
        <ul className="review-list">
          <li className="review-list-item">
            {`${fill(REVIEW_PRINTS_FORM_101_LINE, { n: '7' })}: "${FORM_101_LINE_7_CHAPTER_7}"`}
          </li>
          <li className="review-list-item">
            {`${fill(REVIEW_PRINTS_FORM_101_LINE, { n: '13' })}: "${FORM_101_LINE_13_NO}"`}
          </li>
          <li className="review-list-item">
            {`${fill(REVIEW_PRINTS_FORM_101_LINE, { n: '17' })}: "${FORM_101_LINE_17_CHAPTER_7}" ${REVIEW_PRINTS_LINE_17_NOTE}`}
          </li>
          <li className="review-list-item">
            {`${REVIEW_PRINTS_FORM_107}: "${FORM_107_ATTACHED_PAGES}" ${REVIEW_PRINTS_ATTACHED_PAGES} ${REVIEW_PRINTS_BY_HAND}`}
          </li>
        </ul>
      </section>

      <UPLDisclaimer text={UPL_REVIEW_DISCLAIMER} variant="banner" />
    </div>
  );
}
