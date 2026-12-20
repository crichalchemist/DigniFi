/**
 * Intake Wizard - Main container for multi-step bankruptcy intake
 *
 * Orchestrates the wizard flow, manages step navigation,
 * and handles data persistence to backend API.
 */

import { useState, useEffect, useMemo, useRef, useLayoutEffect, useCallback } from 'react';
import { useAutoSave } from '../hooks/useAutoSave';
import { useFilingFeeStep } from '../hooks/useFilingFeeStep';
import type { FilingFeeBody } from '../hooks/useFilingFeeStep';
import { useExemptionsStep } from '../hooks/useExemptionsStep';
import type { ExemptionsBody } from '../hooks/useExemptionsStep';
import { useMeansTestStep } from '../hooks/useMeansTestStep';
import type { MeansStoppedOn, MeansTestBody } from '../hooks/useMeansTestStep';
import { useLocation, useNavigate, useSearchParams } from 'react-router-dom';
import { useIntake } from '../context/IntakeContext';
import { api, APIClientError } from '../api/client';
import { trackEvent } from '../utils/analytics';
import { decimalToNumber, hydrateAmounts } from '../utils/parseAmount';
import {
  isBlankCodebtor,
  isBlankContract,
  isBlankDebt,
  keptRows,
  noDebtsToSend,
  sentDebt,
} from '../utils/claimRows';
import type { SentDebt } from '../utils/claimRows';
import { membersToSend, sentMember } from '../utils/householdRows';
import { entriesToSend, hydrateEntries, sentEntry } from '../utils/incomeEntries';
import type { EntryRow } from '../utils/incomeEntries';
import { linkedSums } from '../components/wizard/steps/claims/linkedPayments';
import { legacyGaps } from '../components/wizard/steps/claims/legacyGaps';
import { Button } from '../components/common';
import { WizardLayout } from '../components/wizard/WizardLayout';
import { MeansTestPreview } from '../components/wizard/MeansTestPreview';
import {
  DebtorInfoStep,
  IncomeInfoStep,
  TakeHomePayStep,
  ExpenseInfoStep,
  AssetsStep,
  DebtsStep,
  ContractsStep,
  CodebtorsStep,
  ReviewStep,
} from '../components/wizard/steps';
import { PlansStep } from '../components/wizard/steps/PlansStep';
import { leasePlanRows, plansBody, securedPlanRows } from '../components/wizard/steps/plans';
import { LastFewYears1Step } from '../components/wizard/steps/LastFewYears1Step';
import { LastFewYears2Step } from '../components/wizard/steps/LastFewYears2Step';
import { FilingFeeStep } from '../components/wizard/steps/FilingFeeStep';
import { ExemptionsStep } from '../components/wizard/steps/ExemptionsStep';
import { MeansTestStep } from '../components/wizard/steps/MeansTestStep';
import { laterIsoDate } from '../components/wizard/steps/ReviewStep';
import {
  affairsBody,
  affairsGate,
  propertyBody,
  propertyGate,
} from '../components/wizard/steps/affairs';
import type {
  IntakeSession,
  DebtorInfo,
  IncomeInfo,
  ExpenseInfo,
  AssetInfo,
  AssetLineAnswer,
  ExecutoryContract,
  Codebtor,
  ContractRow,
  CodebtorRow,
  ClaimAnswers,
  CompletionError,
  CompletionGap,
  DebtRow,
  ExemptState,
  FinancialAffairs,
  FinancialAffairsRead,
  GuideFacts,
  HouseholdMember,
  IncomeEntry,
  IntentionAnswers,
  IncomePeriod,
  LegacyField,
  LegacyPayments,
  PetitionAnswers,
  PropertyAffairs,
  PropertyAffairsRead,
  ScheduleIAnswers,
  SpouseIncome,
  WizardRow,
} from '../types/api';
import {
  ASSISTANCE_AMOUNT_FIELDS,
  CURRENT_INCOME_FIELDS,
  DEDUCTION_FIELDS,
  EXPENSE_FIELDS,
  EXPENSE_SPECIFY_FIELDS,
  INCOME_FIELDS,
} from '../types/api';
import { WIZARD_STEPS } from '../constants/wizardSteps';
import { LOADING_YOUR_INFORMATION } from '../constants/copy';
import { AB_PARTS, ASSET_LINES } from '../constants/assetLines';
import { firstIncompletePart } from '../components/wizard/steps/assets/assetGaps';
import {
  DEBT_NATURE_KEYS,
  HAZARD_KEYS,
  hazardGap,
  isBlankPetitionRow,
  isItin,
  isNineDigits,
  LANDLORD_KEYS,
  RENT_KEYS,
  REVIEW_ANSWER_KEYS,
  reviewGate,
} from '../components/wizard/steps/petition/petitionGaps';
import { divisionOf } from '../constants/counties';
import {
  lineTwentyFourGate,
  scheduleIGate,
  STEP_2_SCHEDULE_I_KEYS,
  STEP_4_SCHEDULE_I_KEYS,
} from '../components/wizard/steps/scheduleI/scheduleIGaps';

// ============================================================================
// Wizard Configuration
// ============================================================================

// DRF sends these decimals as strings ("2500.00"). The steps add and compare them,
// so they become numbers as session data enters wizard state.
const ASSET_AMOUNT_FIELDS = ['current_value', 'entire_value'] as const;
const DEBT_AMOUNT_FIELDS = [
  'amount_owed',
  'monthly_payment',
  'priority_amount',
  'nonpriority_amount',
  'past_due_amount',
] as const;
// Step 8's claim answers, in the order the body names them (3c3 R16)
const CODEBTOR_ANSWER_KEYS = [
  'codebtors_answer',
  'community_lived',
  'community_spouse_lived_with',
  'community_state',
  'community_spouse_name',
  'community_spouse_street_address',
  'community_spouse_street_2',
  'community_spouse_city',
  'community_spouse_state',
  'community_spouse_zip_code',
  'community_spouse_outside_us',
] as const;
// Step 1's Form 101 answers, in spec §7.1's order (4b). The ITIN and the other Social Security
// number are left out: they are write-only and go only when typed (pendingSecrets).
// test_petition_frontend_copy.py pins this list to the server's step-1 keys.
const STEP_1_PETITION_KEYS = [
  'name_suffix',
  'other_names_answer',
  'itin_answer',
  'other_ssn_answer',
  'ein',
  'mailing_answer',
  'mailing_street',
  'mailing_po_box',
  'mailing_city',
  'mailing_state',
  'mailing_zip',
  'venue_choice',
  'venue_reason',
  'prior_bankruptcy_answer',
  'pending_case_answer',
  'sole_proprietor_answer',
  'business_name',
  'business_street',
  'business_city',
  'business_state',
  'business_zip',
  'business_kind',
  'other_names',
  'other_business_names',
  'prior_cases',
  'pending_cases',
] as const;
const PETITION_LIST_KEYS = [
  'other_names',
  'other_business_names',
  'prior_cases',
  'pending_cases',
] as const;
type PetitionSecret = 'itin' | 'other_ssn';

/**
 * Step 1's `petition_answers`: every step-1 key, null when unanswered, built the same way from
 * loaded and edited answers. A list keeps its rows' `_key`s here (saveCurrentStepData leaves them
 * out of the request) and drops a row with nothing typed in it; a list with no row left goes as
 * null. A secret goes only as nine typed digits (PF2-5), an ITIN only when it starts with 9.
 */
function step1PetitionBody(
  answers: PetitionAnswers,
  secrets: Partial<Record<PetitionSecret, string>>
): Record<string, unknown> {
  const body: Record<string, unknown> = {};
  for (const key of STEP_1_PETITION_KEYS) body[key] = answers[key] ?? null;
  for (const key of PETITION_LIST_KEYS) {
    const kept = (answers[key] ?? []).filter((row) => !isBlankPetitionRow(row));
    body[key] = kept.length === 0 ? null : kept;
  }
  // An ITIN goes only when it is one (nine digits starting with 9, PF2-U2): any other nine digits
  // would print blank, so they stay in the box with the server's sentence beside them
  // (PETITION_DETAIL_ITIN_NINE, owner ruling Q7)
  if (isItin(secrets.itin)) body.itin = secrets.itin;
  if (isNineDigits(secrets.other_ssn)) body.other_ssn = secrets.other_ssn;
  return body;
}

/**
 * A later step's `petition_answers`: its own keys only (HAZARD_KEYS on Assets, DEBT_NATURE_KEYS on
 * Amounts Owed, RENT_KEYS and LANDLORD_KEYS on Contracts & Leases, REVIEW_ANSWER_KEYS on Review),
 * null when unanswered, built the same way from loaded and edited answers, so showing the step
 * again sends nothing. A hazard text kept under a No still goes (PF2-T9-8), and so do military
 * answers kept under business.
 */
function stepPetitionBody(
  answers: PetitionAnswers,
  keys: readonly (keyof PetitionAnswers)[]
): Record<string, unknown> {
  return Object.fromEntries(keys.map((key) => [key, answers[key] ?? null]));
}

/** A loaded list's rows with the browser's own keys, the same keys on every read */
function hydratePetition(answers: PetitionAnswers | undefined): PetitionAnswers {
  const hydrated: PetitionAnswers = { ...(answers ?? {}) };
  for (const key of PETITION_LIST_KEYS) {
    const rows = answers?.[key];
    if (Array.isArray(rows)) {
      (hydrated as Record<string, unknown>)[key] = rows.map((row, index) => ({
        ...row,
        _key: `loaded-${index}`,
      }));
    }
  }
  return hydrated;
}

/**
 * Step 10's or step 11's answers as the wizard holds them (R-42): the read's record without the
 * values the server owns (`l4_year`, `fill_year` and `answered_on` on step 10's, `answered_on` on
 * step 11's), and each list's rows with the browser's own keys, the same keys on every read
 */
function hydrateAffairs(read: FinancialAffairsRead | undefined): FinancialAffairs;
function hydrateAffairs(read: PropertyAffairsRead | undefined): PropertyAffairs;
function hydrateAffairs(
  read: FinancialAffairsRead | PropertyAffairsRead | undefined
): FinancialAffairs | PropertyAffairs {
  const answers: Record<string, unknown> = { ...(read ?? {}) };
  delete answers.l4_year;
  delete answers.fill_year;
  delete answers.answered_on;
  for (const [key, value] of Object.entries(answers)) {
    if (Array.isArray(value)) {
      answers[key] = value.map((row, index) => ({ ...row, _key: `loaded-${index}` }));
    }
  }
  return answers as FinancialAffairs | PropertyAffairs;
}

/**
 * Step 2's `schedule_i_answers` (4c-R7): Schedule I lines 1, 11 and 13, every key null when
 * unanswered, built the same way from loaded and edited answers. The nine spouse keys go only for a
 * spouse at home, not filing (`married_together`), as `spouse_income` does, so a hidden block
 * neither saves nor clears. The line 11 amount goes as typed, and a blank box as null (PF-4c-C).
 * `answered_on` is never sent.
 */
function step2ScheduleIBody(
  answers: ScheduleIAnswers,
  marriedTogether: boolean
): Record<string, unknown> {
  const body: Record<string, unknown> = {};
  for (const key of STEP_2_SCHEDULE_I_KEYS) {
    if (key.startsWith('spouse_') && !marriedTogether) continue;
    body[key] = answers[key] ?? null;
  }
  if (typeof body.line_11_amount === 'string' && body.line_11_amount.trim() === '') {
    body.line_11_amount = null;
  }
  return body;
}

/**
 * Step 4's `schedule_i_answers` (4c-R7): Schedule J's line 24 alone, both keys null when
 * unanswered, built the same way from loaded and edited answers. A text kept under No still goes.
 * `answered_on` and step 2's keys are never sent, so neither step's saved copy overwrites the other.
 */
function step4ScheduleIBody(answers: ScheduleIAnswers): Record<string, unknown> {
  const body: Record<string, unknown> = {};
  for (const key of STEP_4_SCHEDULE_I_KEYS) body[key] = answers[key] ?? null;
  return body;
}

// The three step-4 steps and Review always autosave (step 4 spec §6.0, B3); Review saves its
// Form 101 answers (4i-i, R-8). Typed `readonly string[]`, not `as const`:
// `currentStepKey` is a plain string, and a literal tuple's `includes` would reject it.
const ALWAYS_AUTOSAVE_STEPS: readonly string[] = [
  'assets',
  'debts',
  'contracts',
  'codebtors',
  'plans',
  'last_few_years_1',
  'last_few_years_2',
  'review',
];

/** A stored contract's payment as a number, null kept as null, only on a row that has the key */
function hydrateContract(row: ExecutoryContract): ExecutoryContract {
  if (!('monthly_payment' in row)) return row;
  return { ...row, monthly_payment: decimalToNumber(row.monthly_payment) ?? null };
}
// The income amounts, the filer's and the spouse's: the ten, the ten now, the two assistance
// amounts and the eight payroll deductions (the Take-home pay step's)
const INCOME_AMOUNT_KEYS = [
  ...INCOME_FIELDS,
  ...CURRENT_INCOME_FIELDS,
  ...ASSISTANCE_AMOUNT_FIELDS,
  ...DEDUCTION_FIELDS,
] as const;

/** One person's eight deductions and the 5h text, a blank deduction as null (3e2 spec §7.4) */
function addDeductions(body: Partial<IncomeInfo>, data: Partial<IncomeInfo>) {
  for (const field of DEDUCTION_FIELDS) body[field] = data[field] ?? null;
  body.payroll_other_specify = data.payroll_other_specify ?? '';
}

/**
 * Adds one person's "now different" answer, the current ten only while it is "yes" (the server
 * keeps what an earlier "yes" stored), and the five assistance fields, always (3e2 spec §7.4).
 * The same keys for the filer's body and the spouse's.
 */
function addNowAndAssistance(body: Partial<IncomeInfo>, data: Partial<IncomeInfo>) {
  body.income_now_different = data.income_now_different ?? null;
  if (data.income_now_different === 'yes') {
    for (const field of CURRENT_INCOME_FIELDS) body[field] = data[field] ?? null;
  }
  body.assistance_answer = data.assistance_answer ?? null;
  body.cash_assistance_kind = data.cash_assistance_kind ?? '';
  body.cash_assistance_amount = data.cash_assistance_amount ?? null;
  body.noncash_assistance_kind = data.noncash_assistance_kind ?? '';
  body.noncash_assistance_value = data.noncash_assistance_value ?? null;
}

/**
 * What saving the step on screen sends: a session PATCH body, a contracts or codebtors list
 * with the step's claim answers (saved by a second request, R16), or the Filing fee or Exempt
 * property step's own answers, which go to the endpoint each reads
 */
type StepBody =
  | Partial<IntakeSession>
  | {
      contracts: ContractRow[];
      claim_answers: ClaimAnswers;
      petition_answers: Record<string, unknown>;
    }
  | { codebtors: CodebtorRow[]; claim_answers: ClaimAnswers }
  | FilingFeeBody
  | ExemptionsBody
  | MeansTestBody;

/** A row as the server takes it, without the browser's own keys (every key starting with `_`) */
function withoutKey<Row extends object>(row: Row): Partial<Row> {
  const sent: Record<string, unknown> = { ...(row as Record<string, unknown>) };
  for (const key of Object.keys(sent)) {
    if (key.startsWith('_')) delete sent[key];
  }
  return sent as Partial<Row>;
}

/**
 * The id each sent row came back with, by the row's key. A session save, or a contracts or codebtors
 * list save, returns a list it was sent in the order sent (DIG-273), so the row sent at each position takes the id at that
 * position, a row sent with a stale or foreign id included.
 */
function savedIds(sent: { _key: string }[], saved: { id: number }[] | undefined) {
  if (saved?.length !== sent.length) {
    throw new Error('The save did not return each row it was sent');
  }
  return new Map(sent.map((row, index) => [row._key, saved[index].id]));
}

/**
 * Writes each saved row's id into the row with the same key, wherever that row now sits. A key no
 * longer present (a row removed while its save was on its way) is skipped. Nothing else comes from
 * the reply, so the amounts stay as the filer typed them.
 */
function withSavedIds<Row extends { _key: string; id?: number }>(
  rows: Row[],
  ids: Map<string, number>
): Row[] {
  let changed = false;
  const next = rows.map((row) => {
    const id = ids.get(row._key);
    if (id === undefined || row.id === id) return row;
    changed = true;
    return { ...row, id };
  });
  // The same array when every id already matches, so a repeat write is no change to React
  return changed ? next : rows;
}

export function IntakeWizard() {
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const {
    session,
    createSession,
    loadSession,
    updateCurrentStep,
    completeSession,
    calculateMeansTest,
  } = useIntake();
  const [currentStepNumber, setCurrentStepNumber] = useState(1);
  const [canProceed, setCanProceed] = useState(false);
  const sessionStartRef = useRef<number>(0);
  // Set while a Continue or Complete press is saving, so a second press can't save the step
  // again: a list saved twice prints each row twice on Schedule G or H
  const pressInFlightRef = useRef(false);
  // How many saves of each list have gone out. A reply writes its ids only if no later save of
  // the list has gone out since: that save left before these ids arrived, so the server has
  // already replaced any row this one created, and the later save's reply brings the ids that hold.
  // `review` counts Review's saves and `gaps` the reads of the gap list that have gone out: a
  // read's reply writes only while neither has moved since it went out (I15)
  const listSavesRef = useRef({
    assets: 0,
    debts: 0,
    members: 0,
    entries: 0,
    spouseEntries: 0,
    contracts: 0,
    codebtors: 0,
    affairs: 0,
    propertyAffairs: 0,
    review: 0,
    gaps: 0,
    // Every request whose reply can set the exempt states (the exemptions PUT and a session PATCH
    // outside Review) takes a ticket as it goes out (`exemptStates`); `exemptStatesApplied` is the
    // highest ticket whose states were applied. A reply applies only with a higher ticket, so the
    // newest reply to land wins and a later request that fails blocks nothing (Q-B)
    exemptStates: 0,
    exemptStatesApplied: 0,
  });

  // Initialize session start time after first render
  useLayoutEffect(() => {
    sessionStartRef.current = Date.now();
  }, []);

  // Step-specific data
  const [debtorData, setDebtorData] = useState<Partial<DebtorInfo>>({});
  // Saved under `household`, beside the debtor's answers
  const [county, setCounty] = useState<string | null>(null);
  // Form 101's answers (4b): step 1's go in its body under `petition_answers`. The ITIN and the
  // other Social Security number typed since the last save are held apart, as digits, since the
  // server never reads them back; each is cleared once a save that carried it succeeds.
  const [petitionAnswers, setPetitionAnswers] = useState<PetitionAnswers>({});
  // Form 101 line 16's and the Supp's answers as the server last held them (loaded, or a step 6
  // save that landed), and how many landed saves have changed them. Each change works the means
  // test out again, which saves the row an unfinished intake's dashboard reads (F0).
  const landedRouteAnswersRef = useRef<string | null>(null);
  const [routeAnswersSaved, setRouteAnswersSaved] = useState(0);
  const [pendingSecrets, setPendingSecrets] = useState<Partial<Record<PetitionSecret, string>>>({});
  // Schedule I lines 1, 11 and 13 and Schedule J line 24 (4c): step 2 sends its keys, step 4 its
  // own. The pay stub's employer name is the read's, shown beside the box and never sent (4c-R10).
  const [scheduleIAnswers, setScheduleIAnswers] = useState<ScheduleIAnswers>({});
  const [paystubEmployerName, setPaystubEmployerName] = useState('');
  // The signing and filing guide's figures on Review, from the mount's read only, never a save's
  // reply (R-8)
  const [guideFacts, setGuideFacts] = useState<GuideFacts | null>(null);
  const [incomeData, setIncomeData] = useState<Partial<IncomeInfo>>({});
  // The Income step's household list, saved under `household` beside the income, and whether
  // the filer said no one else lives with them or depends on them
  const [householdRows, setHouseholdRows] = useState<WizardRow<HouseholdMember>[]>([]);
  const [noOneElse, setNoOneElse] = useState(false);
  const [spouseIncomeData, setSpouseIncomeData] = useState<SpouseIncome>({});
  // The Income step's businesses and rental properties, the filer's and the spouse's, and whether
  // each said they have none
  const [entryRows, setEntryRows] = useState<EntryRow[]>([]);
  const [noEntries, setNoEntries] = useState(false);
  const [spouseEntryRows, setSpouseEntryRows] = useState<EntryRow[]>([]);
  const [spouseNoEntries, setSpouseNoEntries] = useState(false);
  const [expenseData, setExpenseData] = useState<Partial<ExpenseInfo>>({});
  const [assetsData, setAssetsData] = useState<WizardRow<AssetInfo>[]>([]);
  const [assetAnswers, setAssetAnswers] = useState<Record<string, AssetLineAnswer>>({});
  // The Part showing, set each time the Assets step opens and never stored (3b spec §4)
  const [assetPart, setAssetPart] = useState(1);
  const [debtsData, setDebtsData] = useState<DebtRow[]>([]);
  // The Schedule D, E/F, G and H questions that aren't on a row (3c3 §7.3)
  const [claimAnswers, setClaimAnswers] = useState<ClaimAnswers>({});
  // The retired Expenses figures the server still holds (3c4), shown on Amounts Owed with Remove
  const [legacyPayments, setLegacyPayments] = useState<LegacyPayments | undefined>(undefined);
  const noDebts = claimAnswers.no_debts === true;
  const [contractsData, setContractsData] = useState<ContractRow[]>([]);
  const [codebtorsData, setCodebtorsData] = useState<CodebtorRow[]>([]);
  // Form 108's choices (4e), by the debt's or the lease's id (R-SHAPE), and each secured debt's
  // exempt state, the server's (R-EXEMPT): read with the session and taken again from each session
  // save's reply (F1), since a debt added on Amounts Owed has none in the read. Never sent.
  const [intentionAnswers, setIntentionAnswers] = useState<IntentionAnswers>({});
  const [intentionExempt, setIntentionExempt] = useState<Record<string, ExemptState>>({});
  // Form 107 lines 2 and 4-12 (4f-ii), and the three values the server owns (R-42): the year lines
  // 4's and 5's amounts are labelled with (null while none is stored), this year, and the day the
  // answers last changed. Read with the session and taken again from each step 10 save's reply that
  // no later step 10 save has overtaken; never sent, and never written into the answers.
  const [financialAffairs, setFinancialAffairs] = useState<FinancialAffairs>({});
  const [affairsYear, setAffairsYear] = useState<number | null>(null);
  const [affairsFillYear, setAffairsFillYear] = useState<number>(0);
  const [affairsAnsweredOn, setAffairsAnsweredOn] = useState<string | null>(null);
  // Form 107 lines 13-28 (4g-ii), and the day they last changed, the server's: read with the
  // session and taken again from each step 11 save's reply that no later step 11 save has
  // overtaken; never sent. Review names the later of the two records' days (G6).
  const [propertyAffairs, setPropertyAffairs] = useState<PropertyAffairs>({});
  const [propertyAnsweredOn, setPropertyAnsweredOn] = useState<string | null>(null);
  // What the server says is missing, read when Review shows, again after a refused Complete, and
  // quietly after each Review save (I15). The list is the server's; the browser keeps Complete's
  // own reasons only until a read answers, to show them if it fails (`refusalReasons`).
  const [gaps, setGaps] = useState<CompletionGap[] | null>(null);
  const [gapsStatus, setGapsStatus] = useState<'loading' | 'done' | 'failed'>('loading');
  const [gapsRead, setGapsRead] = useState(0);
  // The `errors` of the last refused Complete: shown only when the re-read after it fails, so a
  // read that works is the one list on Review
  const [refusalReasons, setRefusalReasons] = useState<CompletionError[] | null>(null);

  // =========================================================================
  // Read the session on mount
  // =========================================================================

  // Fixed at mount: the session in context, else the saved resume pointer, else null for a
  // filer with no saved session. A failed read is retried for this same session rather
  // than starting a new one, even if the pointer was cleared in the meantime.
  const [sessionIdToRead] = useState<number | null>(() => {
    const savedSessionId = localStorage.getItem('current_session_id');
    return session?.id ?? (savedSessionId ? parseInt(savedSessionId, 10) : null);
  });
  // Fixed at mount too: the step a link names (`?step=<key>`, from a refusal on the forms
  // dashboard), opened instead of the saved step once the read returns, and then dropped from the
  // address. Opening it sends no update_step, so the saved step stays where Continue last put it.
  const [linkedStep] = useState(
    () => WIZARD_STEPS.find((step) => step.key === searchParams.get('step'))?.number
  );
  // Read once at mount, beside `?step=`: a link to `/intake?step=means_test#line-43` asks the
  // Means test step to focus line 43 once. Kept in a ref, since the address drops `?step=` in place.
  const location = useLocation();
  // It counts only when the wizard opened on Means test from such a link, and only until the first
  // Means test read lands, whatever that read shows.
  const line43HashRef = useRef(
    location.hash === '#line-43' && searchParams.get('step') === 'means_test'
  );
  const onLine43Focused = useCallback(() => {
    line43HashRef.current = false;
  }, []);
  const [sessionRead, setSessionRead] = useState<'pending' | 'failed' | 'done'>('pending');
  const [readAttempt, setReadAttempt] = useState(0);

  // Every wizard entry re-reads the session, and no step renders until the read returns
  // (DIG-1, DIG-30). The copy in context can predate an upload on /documents; a step that
  // mounted on it would autosave that stale copy over what the server now holds.
  useEffect(() => {
    let cancelled = false;

    // Contracts and codebtors have their own endpoints, and a new session has none yet. Both
    // lists load before any step shows: Review lists them (DIG-166), and steps 7 and 8 save the
    // whole list, by autosave and on Continue, so a list that failed to load is never saved as
    // empty.
    const openSession = async (): Promise<{
      fresh: IntakeSession;
      contracts: ExecutoryContract[];
      codebtors: Codebtor[];
    }> => {
      if (sessionIdToRead === null) {
        // No session in context AND no saved session — create a new one (District ID 1 = ILND)
        return { fresh: await createSession(1), contracts: [], codebtors: [] };
      }
      let fresh: IntakeSession;
      try {
        fresh = await loadSession(sessionIdToRead);
      } catch (error) {
        // A 404 means the saved session is gone or belongs to someone else (a shared
        // computer). Retrying cannot help, so start a new one, as for a new filer.
        if (error instanceof APIClientError && error.statusCode === 404) {
          return { fresh: await createSession(1), contracts: [], codebtors: [] };
        }
        throw error;
      }
      const [contracts, codebtors] = await Promise.all([
        api.intake.contracts(fresh.id),
        api.intake.codebtors(fresh.id),
      ]);
      return { fresh, contracts, codebtors };
    };

    openSession()
      .then(({ fresh, contracts, codebtors }) => {
        if (cancelled) return;
        setCurrentStepNumber(linkedStep ?? fresh.current_step);
        // The link has done its work. Dropped from the address in place, with no new history
        // entry, so a refresh, or Back to the wizard from a later page, opens the saved step,
        // not the linked one again.
        if (linkedStep !== undefined) {
          setSearchParams(
            (params) => {
              const next = new URLSearchParams(params);
              next.delete('step');
              return next;
            },
            { replace: true }
          );
        }
        if (fresh.debtor_info) setDebtorData(fresh.debtor_info);
        setPetitionAnswers(hydratePetition(fresh.petition_answers));
        landedRouteAnswersRef.current = JSON.stringify(
          stepPetitionBody(fresh.petition_answers ?? {}, DEBT_NATURE_KEYS)
        );
        setScheduleIAnswers(fresh.schedule_i_answers ?? {});
        setPaystubEmployerName(fresh.paystub_employer_name ?? '');
        setGuideFacts(fresh.guide ?? null);
        if (fresh.household) {
          setCounty(fresh.household.county);
          // A loaded row's key is its id. A list loaded as [] is the filer's "no one else".
          const members = fresh.household.members;
          setHouseholdRows((members ?? []).map((m) => ({ _key: String(m.id), ...m })));
          setNoOneElse(members?.length === 0);
        }
        if (fresh.income_info) {
          setIncomeData(hydrateAmounts(fresh.income_info, INCOME_AMOUNT_KEYS));
          // A list loaded as [] is the filer's "I have none"
          setEntryRows(hydrateEntries(fresh.income_info.business_and_rental));
          setNoEntries(fresh.income_info.business_and_rental?.length === 0);
        }
        if (fresh.spouse_income) {
          setSpouseIncomeData(hydrateAmounts(fresh.spouse_income, INCOME_AMOUNT_KEYS));
          setSpouseEntryRows(hydrateEntries(fresh.spouse_income.business_and_rental));
          setSpouseNoEntries(fresh.spouse_income.business_and_rental?.length === 0);
        }
        if (fresh.expense_info) setExpenseData(hydrateAmounts(fresh.expense_info, EXPENSE_FIELDS));
        // A loaded row's key is its id
        const loadedAssets = (fresh.assets ?? []).map((asset) => ({
          ...hydrateAmounts(asset, ASSET_AMOUNT_FIELDS),
          _key: String(asset.id),
        }));
        const loadedAnswers = fresh.asset_lines ?? {};
        setAssetsData(loadedAssets);
        setAssetAnswers(loadedAnswers);
        // The read's own answers: the state set above isn't visible in this closure
        setAssetPart(
          firstIncompletePart(
            loadedAssets,
            loadedAnswers,
            hazardGap(fresh.petition_answers ?? {}) !== null
          )
        );
        // A loaded debt counts as pressed on the secured question, unless it is a scanned draft
        // (R15, B43). A blank debt type reads as none.
        if (fresh.debts)
          setDebtsData(
            fresh.debts.map((debt) => ({
              ...hydrateAmounts(debt, DEBT_AMOUNT_FIELDS),
              debt_type: debt.debt_type || undefined,
              _key: String(debt.id),
              _securedPressed: !debt.is_draft,
            }))
          );
        // "I have no amounts owed" shows pressed only while the read holds no debt row, so a stored
        // true beside rows never shows a button the filer can't unpress
        const loadedClaims = fresh.claim_answers ?? {};
        setClaimAnswers({
          ...loadedClaims,
          no_debts: loadedClaims.no_debts === true && !fresh.debts?.length ? true : null,
        });
        setLegacyPayments(fresh.legacy_payments);
        setContractsData(
          contracts.map((row) => ({ ...hydrateContract(row), _key: String(row.id) }))
        );
        setCodebtorsData(codebtors.map((row) => ({ ...row, _key: String(row.id) })));
        setIntentionAnswers(fresh.intention_answers ?? {});
        setIntentionExempt(fresh.intention_exempt ?? {});
        setFinancialAffairs(hydrateAffairs(fresh.financial_affairs));
        setAffairsYear(fresh.financial_affairs?.l4_year ?? null);
        // This year as the server counts it (R-4), never the browser clock: every read carries it
        const fillYear = fresh.financial_affairs?.fill_year;
        if (typeof fillYear === 'number') setAffairsFillYear(fillYear);
        setAffairsAnsweredOn(fresh.financial_affairs?.answered_on ?? null);
        setPropertyAffairs(hydrateAffairs(fresh.property_affairs));
        setPropertyAnsweredOn(fresh.property_affairs?.answered_on ?? null);
        setSessionRead('done');
      })
      .catch(() => {
        if (!cancelled) setSessionRead('failed');
      });

    return () => {
      cancelled = true;
    };
    // Runs once per wizard entry and once per Try again. createSession and loadSession are
    // fresh closures on every render, so listing them would re-read on every render.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [readAttempt]);

  const handleRetry = () => {
    setSessionRead('pending');
    setReadAttempt((attempt) => attempt + 1);
  };

  // =========================================================================
  // Autosave
  // =========================================================================

  // What saving the step on screen sends: PATCH /api/intake/sessions/{id}/, whose nested
  // serializer creates and updates each section. Contracts and Codebtors send their bare list
  // to their own endpoint instead (saveCurrentStepData). null for Your Plans with no row to ask
  // about.
  // useAutoSave compares it with the step's last saved or loaded copy, so a step that only
  // shows what the server holds (a blank row, a recomputed total) sends nothing.
  const currentStepKey = WIZARD_STEPS[currentStepNumber - 1]?.key;

  // Filing fee and Exempt property read their own endpoints each time they show, so their hooks
  // run on every render and read only once the session has (`shown`). `ownStep` is the one on
  // screen, or null: it stands in for the session body, `canProceed` and the gate below, and
  // these steps never set `canProceed`.
  const stepsRead = sessionRead === 'done';
  const applyExemptStates = (ticket: number, states: Record<string, ExemptState>) => {
    if (ticket <= listSavesRef.current.exemptStatesApplied) return;
    listSavesRef.current.exemptStatesApplied = ticket;
    setIntentionExempt(states);
  };
  const filingFeeStep = useFilingFeeStep(session?.id, stepsRead && currentStepKey === 'filing_fee');
  const exemptionsStep = useExemptionsStep(
    session?.id,
    stepsRead && currentStepKey === 'exemptions',
    () => {
      const ticket = ++listSavesRef.current.exemptStates;
      return (states) => applyExemptStates(ticket, states);
    }
  );
  // The result the filer last stopped on at Means test: it outlives the hook's held state (P1)
  const meansStoppedOnRef = useRef<MeansStoppedOn | null>(null);
  const meansTestStep = useMeansTestStep(
    session?.id,
    stepsRead && currentStepKey === 'means_test',
    meansStoppedOnRef
  );
  // The child's focus effect has run by the time this one does, so a read that lands clears the hash
  useEffect(() => {
    if (currentStepKey === 'means_test' && meansTestStep.read === 'done') {
      line43HashRef.current = false;
    }
  }, [currentStepKey, meansTestStep.read]);
  const ownStep =
    stepsRead && currentStepKey === 'filing_fee'
      ? filingFeeStep
      : stepsRead && currentStepKey === 'exemptions'
        ? exemptionsStep
        : stepsRead && currentStepKey === 'means_test'
          ? meansTestStep
          : null;
  // Read, valid and with something to send: what Continue and autosave wait for on those steps
  // Means test is also ready with no body where the form doesn't apply: Continue then moves on
  // without a save (autosave still needs a body).
  const ownStepReady =
    ownStep !== null &&
    ownStep.read === 'done' &&
    ownStep.canSave &&
    (ownStep.body !== null || (ownStep === meansTestStep && meansTestStep.movesOnWithoutSave));

  // Reads the gap list. The read when Review shows and the one after a refused Complete clear the
  // list first, so Review shows it loading; the read after a Review save is quiet, keeping the list
  // and its status on screen until its reply lands (PL-17). Only the newest read writes: a reply,
  // landed or failed, changes nothing once a later read or a later Review save has gone out, since
  // that save's own read follows it. A failed read leaves the list as it is.
  const readGaps = (sessionId: number, clearFirst: boolean) => {
    const read = ++listSavesRef.current.gaps;
    const reviewSaves = listSavesRef.current.review;
    const overtaken = () =>
      read !== listSavesRef.current.gaps || reviewSaves !== listSavesRef.current.review;
    if (clearFirst) {
      setGaps(null);
      setGapsStatus('loading');
    }
    api.intake
      .gaps(sessionId)
      .then((reply) => {
        if (overtaken()) return;
        setGaps(reply.gaps);
        setRefusalReasons(null);
        setGapsStatus('done');
      })
      .catch((error) => {
        if (overtaken()) return;
        setGapsStatus('failed');
        console.error('Error reading what is missing:', error);
      });
  };

  // Review lists what the server says is missing. Read each time Review shows, again after a
  // press of Complete fails (`gapsRead`), so the list is never a copy of an old refusal, and
  // quietly after each Review save (saveCurrentStepData, I15). A read left behind when the filer
  // leaves Review is overtaken by the one sent when Review shows again.
  useEffect(() => {
    if (sessionRead !== 'done' || currentStepKey !== 'review' || !session) return;
    readGaps(session.id, true);
    // `session` itself changes on every save; the id is what the read depends on
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sessionRead, currentStepKey, session?.id, gapsRead]);
  // A refusal's reasons belong to Review; they don't wait for the filer's next visit
  useEffect(() => {
    if (currentStepKey !== 'review') setRefusalReasons(null);
  }, [currentStepKey]);
  const currentStepBody = useMemo((): StepBody | null => {
    switch (currentStepKey) {
      case 'debtor_info': {
        // The SSN goes only when typed: the server keeps the stored one for a save without it, and
        // refuses a blank one. `ssn_saved` is the read's, never sent (owner ruling Q3).
        const debtor: Partial<DebtorInfo> = { ...debtorData };
        delete debtor.ssn;
        delete debtor.ssn_saved;
        if (debtorData.ssn?.trim()) debtor.ssn = debtorData.ssn;
        const body: Partial<Record<keyof IntakeSession, unknown>> = {
          debtor_info: debtor,
          household: { county },
          petition_answers: step1PetitionBody(petitionAnswers, pendingSecrets),
        };
        return body as Partial<IntakeSession>;
      }

      case 'income_info': {
        // The ten amounts and the marriage answer. A blank box is sent as null, so it stays
        // empty on the server and a box the filer cleared is emptied there too, never saved as
        // $0. The old six-month total is read-only.
        const income: Partial<IncomeInfo> = {};
        for (const field of INCOME_FIELDS) income[field] = incomeData[field] ?? null;
        income.marital_status = incomeData.marital_status ?? null;
        income.business_and_rental = entriesToSend(entryRows, noEntries) as IncomeEntry[] | null;
        addNowAndAssistance(income, incomeData);
        // Each household row and entry keeps its `_key` here; saveCurrentStepData leaves it out
        // of the request.
        const body: Partial<Record<keyof IntakeSession, unknown>> = {
          income_info: income,
          household: { members: membersToSend(householdRows, noOneElse) },
          schedule_i_answers: step2ScheduleIBody(
            scheduleIAnswers,
            incomeData.marital_status === 'married_together'
          ),
        };
        // The spouse's ten only while they live together, so a hidden section neither saves nor
        // blocks, and the server keeps the figures it holds (3e1 spec §5.1)
        if (incomeData.marital_status === 'married_together') {
          const spouse: SpouseIncome = {};
          for (const field of INCOME_FIELDS) spouse[field] = spouseIncomeData[field] ?? null;
          spouse.business_and_rental = entriesToSend(spouseEntryRows, spouseNoEntries) as
            | IncomeEntry[]
            | null;
          addNowAndAssistance(spouse, spouseIncomeData);
          body.spouse_income = spouse;
        }
        return body as Partial<IntakeSession>;
      }

      case 'take_home_pay': {
        // The deductions alone, so neither this step's saved copy nor the Income step's can
        // overwrite what the other saved. Lines 4, 6 and 7 are shown, never sent.
        const income: Partial<IncomeInfo> = {};
        addDeductions(income, incomeData);
        const body: Partial<Record<keyof IntakeSession, unknown>> = { income_info: income };
        if (incomeData.marital_status === 'married_together') {
          const spouse: SpouseIncome = {};
          addDeductions(spouse, spouseIncomeData);
          body.spouse_income = spouse;
        }
        return body as Partial<IntakeSession>;
      }

      case 'expense_info': {
        // The 29 amounts, the five Specify texts and line 3. The total is read-only on the
        // server: the step adds it up in floating point, so it can differ from the server's
        // decimal sum in the last digit. A blank box is sent as 0, the column's default; left
        // out, a box the filer cleared would keep its old amount on the server (DIG-55). A
        // blank Specify box is '' and an unanswered line 3 is null. Schedule J's line 24 rides
        // beside it in `schedule_i_answers`, never inside `expense_info`.
        const expenses: Partial<ExpenseInfo> = {};
        for (const field of EXPENSE_FIELDS) expenses[field] = expenseData[field] ?? 0;
        for (const field of EXPENSE_SPECIFY_FIELDS) expenses[field] = expenseData[field] ?? '';
        expenses.expenses_include_others = expenseData.expenses_include_others ?? null;
        return {
          expense_info: expenses,
          schedule_i_answers: step4ScheduleIBody(scheduleIAnswers),
        } as Partial<IntakeSession>;
      }

      case 'assets':
        // Every row of every Part, unfiltered: a stored row left out of a save is deleted. Each
        // row keeps its `_key` here; saveCurrentStepData leaves it out of the request. A value goes
        // as null, since the server keeps what it holds for a key left out. So does each line
        // with no answer, since the server merges the answers and only a null clears one.
        return {
          assets: assetsData.map((row) => ({
            ...row,
            current_value: row.current_value ?? null,
            entire_value: row.entire_value ?? null,
          })),
          asset_lines: Object.fromEntries(
            ASSET_LINES.map((line) => [line.key, assetAnswers[line.key] ?? null])
          ),
          // Form 101 line 14, which Part 7 asks: the hazard's keys alone (4b)
          petition_answers: stepPetitionBody(petitionAnswers, HAZARD_KEYS),
        } as Partial<IntakeSession>;

      case 'debts': {
        // A half-filled row saves too (R17): only a new row with nothing on it stays in the
        // browser, and a stored row always goes, since the server deletes a stored row a save
        // leaves out. A blank amount goes as 0 and a blank payment as null, since the server keeps
        // what it holds for a key left out. `no_debts` is true only while it is pressed and no row
        // is kept (R18).
        const kept = keptRows(debtsData, isBlankDebt).map(sentDebt);
        return {
          debts: kept,
          claim_answers: { no_debts: noDebtsToSend(kept, noDebts) },
          // Form 101 line 16 and Form 122A-1Supp's questions: the step's own keys alone (4d)
          petition_answers: stepPetitionBody(petitionAnswers, DEBT_NATURE_KEYS),
        } as unknown as Partial<IntakeSession>;
      }

      case 'contracts':
        // Only a new row with nothing on it stays in the browser. A stored row always goes, since
        // the list save deletes a stored row it leaves out, so one whose name was cleared goes
        // nameless under its id (R17).
        // Form 101 line 11's keys (RENT_KEYS) and Form 101A's landlord keys (LANDLORD_KEYS) alone go
        // beside G's answer, in the same PATCH (PF2-T9-5)
        return {
          contracts: keptRows(contractsData, isBlankContract),
          claim_answers: { contracts_answer: claimAnswers.contracts_answer ?? null },
          petition_answers: stepPetitionBody(petitionAnswers, [...RENT_KEYS, ...LANDLORD_KEYS]),
        };

      case 'codebtors': {
        const answers: Record<string, unknown> = {};
        for (const key of CODEBTOR_ANSWER_KEYS) answers[key] = claimAnswers[key] ?? null;
        return {
          codebtors: keptRows(codebtorsData, isBlankCodebtor),
          claim_answers: answers as ClaimAnswers,
        };
      }

      case 'plans': {
        // The rows the step shows, keyed by server id (4e-R3): built the same way from loaded and
        // chosen answers, so a visit sends nothing, and with no row shown nothing at all, Continue
        // included, never {intention_answers: null}
        const body = plansBody(
          intentionAnswers,
          securedPlanRows(debtsData),
          leasePlanRows(contractsData)
        );
        return body === null ? null : ({ intention_answers: body } as Partial<IntakeSession>);
      }

      case 'last_few_years_1':
        // Every answer the record asks, as held or null, built the same way from loaded and edited
        // answers, so a visit sends nothing. The rows keep the browser's own keys here;
        // saveCurrentStepData leaves them out of the request (Ruling PF-1).
        return affairsBody(financialAffairs) as unknown as Partial<IntakeSession>;

      case 'last_few_years_2':
        // Step 11's own record alone, built as step 10's is, so neither save carries the other's
        // keys (R-4). The rows keep `_key` here, left out of the request below (Ruling PF-1).
        return propertyBody(propertyAffairs) as unknown as Partial<IntakeSession>;

      case 'review':
        // Form 101 line 15, page 8's two awareness questions and the paid preparer: Review's own
        // keys alone, each null while unanswered (R-7)
        return {
          petition_answers: stepPetitionBody(petitionAnswers, REVIEW_ANSWER_KEYS),
        } as Partial<IntakeSession>;

      default:
        return null;
    }
  }, [
    currentStepKey,
    debtorData,
    county,
    petitionAnswers,
    pendingSecrets,
    incomeData,
    householdRows,
    noOneElse,
    entryRows,
    noEntries,
    spouseEntryRows,
    spouseNoEntries,
    spouseIncomeData,
    scheduleIAnswers,
    expenseData,
    assetsData,
    assetAnswers,
    debtsData,
    contractsData,
    codebtorsData,
    claimAnswers,
    noDebts,
    intentionAnswers,
    financialAffairs,
    propertyAffairs,
  ]);

  // Your Plans with no row to show has nothing to save (its body is null), so it is kept under a
  // name of its own: the first view with rows is then the copy a visit is compared with, and a
  // row that appears later (a scanned debt confirmed) sends nothing by being shown (fix wave R1)
  const stepSaveKey =
    currentStepKey === 'plans' && currentStepBody === null ? 'plans-no-rows' : currentStepKey;

  const { saveStatus, saveNow, lastSavedAt } = useAutoSave<StepBody | null>({
    data: ownStep ? ownStep.body : currentStepBody,
    // Until the read returns, the steps hold empty placeholders, not the session's data, so
    // they are kept under no step's name.
    dataKey: sessionRead === 'done' ? (ownStep ? ownStep.saveKey : stepSaveKey) : undefined,
    onSave: (body) => saveCurrentStepData(body),
    // Only autosave a complete, valid step (see architecture rationale), but for the steps in
    // ALWAYS_AUTOSAVE_STEPS, whose half-filled rows save too: a row is kept by what is on it,
    // never by the step being valid (3b spec §4, 3c3 B4 and B47). Review saves its Form 101
    // answers (4i-i) while another step's gate holds it; disabled until a session exists.
    // Filing fee and Exempt property save once read, with nothing their boxes would have refused
    enabled:
      !!session &&
      (ownStep
        ? ownStepReady && ownStep.body !== null
        : canProceed || ALWAYS_AUTOSAVE_STEPS.includes(currentStepKey ?? '')),
  });

  // What Continue waits for beyond the step's own checks (4c-R4): the Income step's lines 11 and
  // 13, the Expenses step's line 24, step 10's ten lines (CODE-15), step 11's sixteen (G7: a
  // detail never holds it), and what Complete waits for on Review: its three gates (R-10).
  // Autosave keeps reading the step's checks alone, so typed amounts save while it waits.
  const gate = ownStep
    ? ownStep.gate
    : currentStepKey === 'income_info'
      ? scheduleIGate(scheduleIAnswers)
      : currentStepKey === 'expense_info'
        ? lineTwentyFourGate(scheduleIAnswers)
        : currentStepKey === 'last_few_years_1'
          ? affairsGate(financialAffairs, petitionAnswers.debt_nature ?? null)
          : currentStepKey === 'last_few_years_2'
            ? propertyGate(propertyAffairs)
            : currentStepKey === 'review'
              ? reviewGate(petitionAnswers)
              : null;

  // Every way onto a step but the first read. The Assets step opens at the first Part with
  // something left, wherever the filer last was on it.
  const showStep = (stepNumber: number) => {
    setCurrentStepNumber(stepNumber);
    if (WIZARD_STEPS[stepNumber - 1]?.key === 'assets') {
      setAssetPart(
        firstIncompletePart(assetsData, assetAnswers, hazardGap(petitionAnswers) !== null)
      );
    }
  };

  // =========================================================================
  // Navigation Handlers
  // =========================================================================

  const handleNext = async () => {
    if (!session || pressInFlightRef.current || gate !== null) return;
    // Filing fee, Exempt property and Means test: nothing is saved while unread or while a box
    // holds what the server would refuse (the step says why), and never with nothing to send
    if (ownStep && !ownStepReady) return;
    pressInFlightRef.current = true;

    try {
      if (ownStep === meansTestStep) {
        // Where the form doesn't apply, or the server can't say, there is nothing to save. Either
        // way the step may stop the press once on a changed result or an open gap (P2).
        if (!meansTestStep.movesOnWithoutSave) {
          const savedMeans = await saveNow();
          if (!savedMeans) return;
        }
        if (!meansTestStep.mayLeave()) return;
      } else {
        // Save the current step immediately (flushes any pending debounce). If it
        // fails, do NOT advance — the WizardLayout indicator shows the error.
        const saved = await saveNow();
        if (!saved) return;
      }

      // Below Part 7 Continue stays on the step, with no update_step. canProceed stays as it is:
      // the step is still mounted and reports the next Part's validity only when it differs.
      // The filer may have gone back while the save was on its way, and stays where they went.
      if (currentStepKey === 'assets' && assetPart < AB_PARTS.length) {
        setAssetPart((part) => (part === assetPart ? part + 1 : part));
        return;
      }

      // Advance to next step (updateCurrentStep can rethrow, so keep in try/catch)
      try {
        const nextStep = currentStepNumber + 1;
        await updateCurrentStep(nextStep);

        // update_step 7 has confirmed every scanned draft on the server, so the wizard's rows
        // are confirmed too, and Your Plans asks about them (4e-R2). sentDebt leaves `is_draft`
        // out of step 6's body, so going back sends nothing.
        if (nextStep === 7) {
          setDebtsData((rows) =>
            rows.some((row) => row.is_draft)
              ? rows.map((row) => (row.is_draft ? { ...row, is_draft: false } : row))
              : rows
          );
        }

        // Document upload sits between step 1 and step 2. The debtor's own details are
        // typed by hand; uploads then pre-fill the financial steps that follow, so the
        // detour has to happen before Income rather than after Review. current_step is
        // already persisted as 2, so returning to /intake resumes at Income — see the
        // session-read effect above.
        if (nextStep === 2) {
          navigate('/documents');
          return;
        }

        showStep(nextStep);
        // Each step reports its own validity once it shows (Contracts and Codebtors too, DIG-165)
        setCanProceed(false);
      } catch (error) {
        console.error('Error advancing to next step:', error);
      }
    } finally {
      pressInFlightRef.current = false;
    }
  };

  // "Add documents" (5-0a, A1): saves the step as autosave would, then goes to the upload page.
  // A failed save keeps the filer here with the save error showing. A step whose checks fail
  // can't be saved, so it is a failed save too (R-F1): leaving would unmount the wizard and lose
  // every edit since the last save. Focus goes to the first box the step marks invalid, whose own
  // message says what is wrong. It shares Continue's press guard.
  const handleAddDocuments = async () => {
    if (!session || pressInFlightRef.current) return;
    pressInFlightRef.current = true;
    try {
      if (ownStep) {
        // Still loading, or the read failed: nothing typed to lose, so leave without saving. Means
        // test with no body (the form doesn't apply) has nothing to save either.
        if (ownStep.read !== 'done' || ownStep.body === null) {
          navigate(`/documents?from=${currentStepKey}`);
          return;
        }
        // A box holds what the server would refuse: stay, and focus the box that says why, else
        // the step's own reason
        if (!ownStep.canSave) {
          const main = '#main-content';
          (
            document.querySelector<HTMLElement>(`${main} [aria-invalid="true"]`) ??
            document.querySelector<HTMLElement>(`${main} [data-hold-reason]`)
          )?.focus();
          return;
        }
      } else if (!canProceed && !ALWAYS_AUTOSAVE_STEPS.includes(currentStepKey ?? '')) {
        document.querySelector<HTMLElement>('#main-content [aria-invalid="true"]')?.focus();
        return;
      }
      const saved = await saveNow();
      if (!saved) return;
      navigate(`/documents?from=${currentStepKey}`);
    } finally {
      pressInFlightRef.current = false;
    }
  };

  // Go Back, and the "Go to" button beside each gap, move without update_step: current_step
  // stays where Continue last put it.
  const moveToStep = (stepNumber: number) => {
    showStep(stepNumber);
  };

  const handlePrevious = () => {
    if (currentStepKey === 'assets' && assetPart > 1) {
      setAssetPart(assetPart - 1);
      return;
    }
    const prevStep = currentStepNumber - 1;
    if (prevStep >= 1) {
      moveToStep(prevStep);
      // Load data for previous step if needed
    }
  };

  const handleComplete = async () => {
    // Complete waits for Review's three gates whatever presses it (R-9, PF-J14f)
    if (gate !== null) return;
    if (pressInFlightRef.current) return;
    pressInFlightRef.current = true;

    try {
      // Save the current step immediately. If it fails, do NOT complete, and read the gap list
      // once, since the press's own save read none (I15)
      const saved = await saveNow();
      if (!saved) {
        if (session) readGaps(session.id, false);
        return;
      }

      try {
        await completeSession();
        trackEvent('intake_completed', {
          total_duration_ms: Date.now() - sessionStartRef.current,
          session_id: session?.id,
        });
        await calculateMeansTest();
        // Step 14 has asked every Form 122A-2 question; nothing routes on the means test's result
        navigate('/forms');
      } catch (error) {
        // The filer stays on Review, where WizardLayout shows the reason the context recorded
        // (DIG-150). Review reads the server's list again after any failure, so it lists what is
        // missing now. If only the means test failed, the intake is already complete, and
        // pressing Complete again retries both calls.
        setRefusalReasons(error instanceof APIClientError ? (error.errors ?? null) : null);
        setGapsRead((n) => n + 1);
        console.error('Error completing intake:', error);
      }
    } finally {
      pressInFlightRef.current = false;
    }
  };

  // =========================================================================
  // Data Persistence
  // =========================================================================

  const saveCurrentStepData = async (body: StepBody | null): Promise<StepBody | void> => {
    if (!session) return;

    // Your Plans with no row has nothing to save
    if (body === null) return;

    // Filing fee and Exempt property save through their own hooks, which place a refusal's reasons
    // and return the copy the server now holds
    if ('filing_fee' in body) return filingFeeStep.save(body);
    if ('exemptions' in body) return exemptionsStep.save(body);
    if ('means_test' in body) return meansTestStep.save(body);

    // Review's body holds no list and no secret, so it needs none of the handling below. Like
    // Expenses' line 4 PATCH, its reply never sets `intention_exempt` (Ruling F1): a Review save
    // changes no exempt state. Once the save settles, landed or failed, the gap list is read again
    // (I15), unless a later Review save has gone out (its own read follows it) or any press is in
    // flight as it settles, whether the press sent this save or an autosave went out before it (on
    // Review that press is Complete's, and handleComplete reads if the press fails). A failed save
    // reads too: it overtook every read sent before it, so with no read after it Review would stay
    // loading.
    if (currentStepKey === 'review') {
      const save = ++listSavesRef.current.review;
      try {
        await api.intake.updateSession(session.id, body as Partial<IntakeSession>);
      } finally {
        if (save === listSavesRef.current.review && !pressInFlightRef.current) {
          readGaps(session.id, false);
        }
      }
      return;
    }

    // Each list saves through its own PUT, which takes the bare list and replies in the order
    // sent, and then the step's claim answers go in a session PATCH of their own (R16). Either
    // failing fails the save, so the next save sends both again. The ids go into the rows after
    // the PATCH, even when it fails: a PATCH that fails leaves the rows holding the ids the server
    // gave them, so the next save updates those rows and never creates them again. Writing them
    // after it, not before, keeps the render from seeing a body that differs from the copy on its
    // way and starting one more identical save. A save a later save of the
    // list has overtaken sends no PATCH: the later one carries the same answers.
    if ('contracts' in body) {
      // Form 101 line 11's answers ride in the claim answers' PATCH, one request (PF2-T9-5), and
      // the copy returned keeps the body's three keys in its order, so autosave sees no change
      const { contracts: rows, claim_answers, petition_answers } = body;
      const save = ++listSavesRef.current.contracts;
      const saved = await api.intake.saveContracts(
        session.id,
        rows.map(withoutKey) as ExecutoryContract[]
      );
      if (save !== listSavesRef.current.contracts) return;
      const ids = savedIds(rows, saved as { id: number }[]);
      try {
        await api.intake.updateSession(session.id, {
          claim_answers,
          petition_answers,
        } as Partial<IntakeSession>);
      } finally {
        if (save === listSavesRef.current.contracts)
          setContractsData((current) => withSavedIds(current, ids));
      }
      if (save !== listSavesRef.current.contracts) return;
      return { contracts: withSavedIds(rows, ids), claim_answers, petition_answers };
    }
    if ('codebtors' in body) {
      const { codebtors: rows, claim_answers } = body;
      const save = ++listSavesRef.current.codebtors;
      const saved = await api.intake.saveCodebtors(session.id, rows.map(withoutKey) as Codebtor[]);
      if (save !== listSavesRef.current.codebtors) return;
      const ids = savedIds(rows, saved as { id: number }[]);
      try {
        await api.intake.updateSession(session.id, { claim_answers });
      } finally {
        if (save === listSavesRef.current.codebtors)
          setCodebtorsData((current) => withSavedIds(current, ids));
      }
      if (save !== listSavesRef.current.codebtors) return;
      return { codebtors: withSavedIds(rows, ids), claim_answers };
    }

    // Assets, debts, household members and the Income step's entries carry the browser's own key,
    // which never reaches the server. A household or entry list of null (unanswered) has no rows
    // to pair, but it is still a save of the list: the server then holds no row an earlier save
    // of the list created.
    const { assets, debts, household, income_info, spouse_income } = body as {
      assets?: WizardRow<AssetInfo>[];
      debts?: SentDebt[];
      household?: { members?: WizardRow<HouseholdMember>[] | null };
      income_info?: { business_and_rental?: EntryRow[] | null };
      spouse_income?: { business_and_rental?: EntryRow[] | null };
    };
    const sendsMembers = household?.members !== undefined;
    const members = Array.isArray(household?.members) ? household.members : undefined;
    const sendsEntries = income_info?.business_and_rental !== undefined;
    const entries = Array.isArray(income_info?.business_and_rental)
      ? income_info.business_and_rental
      : undefined;
    const sendsSpouseEntries = spouse_income?.business_and_rental !== undefined;
    const spouseEntries = Array.isArray(spouse_income?.business_and_rental)
      ? spouse_income.business_and_rental
      : undefined;
    const request: Partial<Record<keyof IntakeSession, unknown>> = { ...body };
    // Step 1's Form 101 lists carry the browser's row keys, which never reach the server
    const petition = (body as { petition_answers?: Record<string, unknown> }).petition_answers;
    if (petition) {
      request.petition_answers = Object.fromEntries(
        Object.entries(petition).map(([key, value]) => [
          key,
          Array.isArray(value) ? value.map(withoutKey) : value,
        ])
      );
    }
    // Step 10's lists carry the browser's own row cells (`_key`, a pick's `_pickedReason` and
    // `_pickedOwed`), and the server refuses a whole save holding a cell it doesn't know (PF-1)
    const affairs = (body as { financial_affairs?: Record<string, unknown> }).financial_affairs;
    if (affairs) {
      request.financial_affairs = Object.fromEntries(
        Object.entries(affairs).map(([key, value]) => [
          key,
          Array.isArray(value) ? value.map(withoutKey) : value,
        ])
      );
    }
    // Step 11's lists carry the browser's row keys too, which the server refuses the same way
    const property = (body as { property_affairs?: Record<string, unknown> }).property_affairs;
    if (property) {
      request.property_affairs = Object.fromEntries(
        Object.entries(property).map(([key, value]) => [
          key,
          Array.isArray(value) ? value.map(withoutKey) : value,
        ])
      );
    }
    if (assets) request.assets = assets.map(withoutKey);
    if (debts) request.debts = debts.map(withoutKey);
    if (members) request.household = { members: members.map(withoutKey) };
    if (entries) {
      request.income_info = { ...income_info, business_and_rental: entries.map(withoutKey) };
    }
    if (spouseEntries) {
      request.spouse_income = {
        ...spouse_income,
        business_and_rental: spouseEntries.map(withoutKey),
      };
    }
    const assetsSave = assets ? ++listSavesRef.current.assets : 0;
    const debtsSave = debts ? ++listSavesRef.current.debts : 0;
    const membersSave = sendsMembers ? ++listSavesRef.current.members : 0;
    const entriesSave = sendsEntries ? ++listSavesRef.current.entries : 0;
    const spouseEntriesSave = sendsSpouseEntries ? ++listSavesRef.current.spouseEntries : 0;
    const affairsSave = affairs ? ++listSavesRef.current.affairs : 0;
    const propertySave = property ? ++listSavesRef.current.propertyAffairs : 0;
    const exemptStatesSave = ++listSavesRef.current.exemptStates;
    const saved = await api.intake.updateSession(session.id, request as Partial<IntakeSession>);

    // Step 10's three server values as this save left them (R-42): the year label (a reply without
    // one has removed it), this year and the day of the change, so the labels and the prompt
    // always say what the form prints. A reply a later step 10 save has overtaken is not what the
    // server holds. The answers are never taken from a reply, so typing since the save stays.
    if (affairs && affairsSave === listSavesRef.current.affairs && saved.financial_affairs) {
      const read = saved.financial_affairs;
      setAffairsYear(read.l4_year ?? null);
      if (typeof read.fill_year === 'number') setAffairsFillYear(read.fill_year);
      setAffairsAnsweredOn(read.answered_on ?? null);
    }

    // Step 11's day of the change as this save left it (R-32), unless a later step 11 save has
    // overtaken the reply. Its answers are never taken from a reply either.
    if (
      property &&
      propertySave === listSavesRef.current.propertyAffairs &&
      saved.property_affairs
    ) {
      setPropertyAnsweredOn(saved.property_affairs.answered_on ?? null);
    }

    // Each secured debt's exempt state as the server worked it out for this save (F1): a debt
    // added since the read has its state only here. A reply a later save of the debts or the
    // assets (whose rows the state reads) has overtaken is not what the server holds, and a reply
    // without the field changes nothing. So is one the exemptions PUT or a later session PATCH has
    // overtaken. The exemptions PUT and a session PATCH share one ticket counter, and a reply
    // applies only if its ticket is higher than the last one applied (`applyExemptStates`).
    if (
      saved.intention_exempt !== undefined &&
      (!debts || debtsSave === listSavesRef.current.debts) &&
      (!assets || assetsSave === listSavesRef.current.assets)
    ) {
      applyExemptStates(exemptStatesSave, saved.intention_exempt);
    }

    // Step 6's save has landed: if it changed line 16's or the Supp's answers, the sidebar works
    // the means test out again (F0). An edit alone, or a save that changed none of them, doesn't,
    // and neither does a reply a later save of the list has overtaken: the server holds that save's
    // answers, so only the newest save sets what the server holds.
    if (debts && petition && debtsSave === listSavesRef.current.debts) {
      const sentRouteAnswers = JSON.stringify(petition);
      if (sentRouteAnswers !== landedRouteAnswersRef.current) {
        landedRouteAnswersRef.current = sentRouteAnswers;
        setRouteAnswersSaved((count) => count + 1);
      }
    }

    // A secret this save carried is now the server's (PF2-T8-6): the value sent is cleared, unless
    // the filer has typed another since, the step shows it as saved by the server's own rule, and
    // the saved copy leaves it out, as the next body will, so no second identical save goes out
    if (petition && (petition.itin !== undefined || petition.other_ssn !== undefined)) {
      const sent = petition as Partial<Record<PetitionSecret, string>>;
      setPendingSecrets((current) => {
        const next = { ...current };
        for (const key of ['itin', 'other_ssn'] as const) {
          if (sent[key] !== undefined && current[key] === sent[key]) delete next[key];
        }
        return next;
      });
      setPetitionAnswers((current) => ({
        ...current,
        ...(sent.itin !== undefined && { itin_saved: isItin(sent.itin) }),
        ...(sent.other_ssn !== undefined && { other_ssn_saved: isNineDigits(sent.other_ssn) }),
      }));
      const kept = { ...petition };
      delete kept.itin;
      delete kept.other_ssn;
      return { ...body, petition_answers: kept } as Partial<IntakeSession>;
    }

    // A new row keeps the id its first save gave it, so the next save updates that row instead of
    // replacing it. The copy returned is what the server now holds, built by the same merge as
    // the rows, so autosave sends nothing more until the filer changes something (DIG-273).
    // An older save's reply, once a later save of the list has gone out, changes nothing and
    // keeps the copy sent.
    if (assets) {
      if (assetsSave !== listSavesRef.current.assets) return;
      const ids = savedIds(assets, saved.assets);
      setAssetsData((rows) => withSavedIds(rows, ids));
      return { ...body, assets: withSavedIds(assets, ids) } as Partial<IntakeSession>;
    }
    if (debts) {
      if (debtsSave !== listSavesRef.current.debts) return;
      const ids = savedIds(debts, saved.debts);
      setDebtsData((rows) => withSavedIds(rows, ids));
      return { ...body, debts: withSavedIds(debts, ids) } as Partial<IntakeSession>;
    }

    // One reply pairs every list the body carried: the household's members, the filer's entries
    // and the spouse's. The saved copy goes back through sentMember and sentEntry, as the next
    // body will, so the id written last into each row doesn't make that body differ. A list a
    // later save has overtaken keeps the rows sent.
    if (!members && !entries && !spouseEntries) return;
    const freshMembers = members && membersSave === listSavesRef.current.members;
    const freshEntries = entries && entriesSave === listSavesRef.current.entries;
    const freshSpouseEntries =
      spouseEntries && spouseEntriesSave === listSavesRef.current.spouseEntries;
    if (!freshMembers && !freshEntries && !freshSpouseEntries) return;

    const savedCopy: Partial<Record<keyof IntakeSession, unknown>> = { ...body };
    if (freshMembers) {
      const ids = savedIds(members, saved.household?.members as { id: number }[] | undefined);
      setHouseholdRows((rows) => withSavedIds(rows, ids));
      savedCopy.household = { members: withSavedIds(members, ids).map(sentMember) };
    }
    if (freshEntries) {
      const ids = savedIds(
        entries,
        saved.income_info?.business_and_rental as { id: number }[] | undefined
      );
      setEntryRows((rows) => withSavedIds(rows, ids));
      savedCopy.income_info = {
        ...income_info,
        business_and_rental: withSavedIds(entries, ids).map(sentEntry),
      };
    }
    if (freshSpouseEntries) {
      const ids = savedIds(
        spouseEntries,
        saved.spouse_income?.business_and_rental as { id: number }[] | undefined
      );
      setSpouseEntryRows((rows) => withSavedIds(rows, ids));
      savedCopy.spouse_income = {
        ...spouse_income,
        business_and_rental: withSavedIds(spouseEntries, ids).map(sentEntry),
      };
    }
    return savedCopy as Partial<IntakeSession>;
  };

  // =========================================================================
  // Render Step Content
  // =========================================================================

  // "Yes, I pay both" on the Expenses step (3c4 R9): its own session PATCH, and the step shows
  // the failure
  const confirmLine4 = async (figure: string) => {
    if (!session) throw new Error('no session');
    await api.intake.confirmLine4(session.id, figure);
    setClaimAnswers((answers) => ({ ...answers, line_4_both_confirmed: figure }));
  };

  // Remove on Amounts Owed (3c4 B39): its own session PATCH, and the step shows the failure
  const removeLegacy = async (field: LegacyField) => {
    if (!session) throw new Error('no session');
    await api.intake.removeLegacyPayment(session.id, field);
    setLegacyPayments((held) => (held ? { ...held, [field]: null } : held));
  };

  // Delete under a saved ITIN or other number (F10): its own session PATCH, and the step shows the
  // failure. Once the server has removed it, it reads as not saved
  const deleteSecret = async (key: PetitionSecret) => {
    if (!session) throw new Error('no session');
    // Digits typed for this number are dropped with it, or the next save would send them again
    setPendingSecrets((current) => {
      const rest = { ...current };
      delete rest[key];
      return rest;
    });
    await api.intake.deleteSavedSecret(session.id, key);
    setPetitionAnswers((current) => ({ ...current, [`${key}_saved`]: false }));
  };

  const renderStepContent = (key: string) => {
    switch (key) {
      case 'debtor_info':
        return (
          <DebtorInfoStep
            initialData={debtorData}
            onDataChange={setDebtorData}
            onValidationChange={setCanProceed}
            county={county}
            onCountyChange={setCounty}
            petition={petitionAnswers}
            onPetitionChange={setPetitionAnswers}
            pendingSecrets={pendingSecrets}
            onSecretChange={(key, value) =>
              setPendingSecrets((current) => ({ ...current, [key]: value }))
            }
            onSecretDelete={deleteSecret}
            division={divisionOf(county)}
          />
        );

      case 'income_info':
        return (
          <IncomeInfoStep
            onAddDocuments={handleAddDocuments}
            initialData={incomeData}
            onDataChange={setIncomeData}
            onValidationChange={setCanProceed}
            householdRows={householdRows}
            onHouseholdRowsChange={setHouseholdRows}
            noOneElse={noOneElse}
            onNoOneElseChange={setNoOneElse}
            initialSpouseIncome={spouseIncomeData}
            onSpouseIncomeChange={setSpouseIncomeData}
            // Steps are built before the read, but mount only once `session` is set
            incomeWindow={session?.income_window as IncomePeriod}
            answeredWindow={session?.income_info?.answered_window ?? null}
            entryRows={entryRows}
            onEntryRowsChange={setEntryRows}
            spouseEntryRows={spouseEntryRows}
            onSpouseEntryRowsChange={setSpouseEntryRows}
            noEntries={noEntries}
            onNoEntriesChange={setNoEntries}
            spouseNoEntries={spouseNoEntries}
            onSpouseNoEntriesChange={setSpouseNoEntries}
            scheduleIAnswers={scheduleIAnswers}
            onScheduleIAnswersChange={setScheduleIAnswers}
            paystubEmployerName={paystubEmployerName}
          />
        );

      case 'take_home_pay':
        return (
          <TakeHomePayStep
            incomeData={incomeData}
            onIncomeDataChange={setIncomeData}
            spouseIncomeData={spouseIncomeData}
            onSpouseIncomeDataChange={setSpouseIncomeData}
            maritalStatus={incomeData.marital_status}
            onValidationChange={setCanProceed}
          />
        );

      case 'expense_info':
        return (
          <ExpenseInfoStep
            initialData={expenseData}
            onDataChange={setExpenseData}
            onValidationChange={setCanProceed}
            linkedFirstMortgage={linkedSums(debtsData, contractsData, assetsData).firstMortgage}
            line4Confirmed={claimAnswers.line_4_both_confirmed ?? null}
            onLine4Confirm={confirmLine4}
            scheduleIAnswers={scheduleIAnswers}
            onScheduleIAnswersChange={setScheduleIAnswers}
          />
        );

      case 'assets':
        return (
          <AssetsStep
            rows={assetsData}
            onRowsChange={setAssetsData}
            answers={assetAnswers}
            onAnswersChange={setAssetAnswers}
            hazard={petitionAnswers}
            onHazardChange={setPetitionAnswers}
            part={assetPart}
            onValidationChange={setCanProceed}
          />
        );

      case 'debts':
        return (
          <DebtsStep
            onAddDocuments={handleAddDocuments}
            rows={debtsData}
            onRowsChange={setDebtsData}
            noDebts={noDebts}
            onNoDebtsChange={(pressed) =>
              setClaimAnswers((answers) => ({ ...answers, no_debts: pressed ? true : null }))
            }
            assets={assetsData}
            onValidationChange={setCanProceed}
            legacyGaps={legacyGaps(
              legacyPayments,
              linkedSums(debtsData, contractsData, assetsData)
            )}
            onRemoveLegacy={removeLegacy}
            petition={petitionAnswers}
            onPetitionChange={setPetitionAnswers}
          />
        );

      case 'contracts':
        return (
          <ContractsStep
            rows={contractsData}
            onRowsChange={setContractsData}
            answer={claimAnswers.contracts_answer ?? null}
            onAnswerChange={(answer) =>
              setClaimAnswers((answers) => ({ ...answers, contracts_answer: answer }))
            }
            rent={petitionAnswers}
            onRentChange={setPetitionAnswers}
            division={divisionOf(county)}
            debts={debtsData}
            assets={assetsData}
            onValidationChange={setCanProceed}
            onGoToStep={moveToStep}
          />
        );

      case 'codebtors':
        return (
          <CodebtorsStep
            rows={codebtorsData}
            onRowsChange={setCodebtorsData}
            answers={claimAnswers}
            onAnswersChange={setClaimAnswers}
            debts={debtsData}
            contracts={contractsData}
            onValidationChange={setCanProceed}
          />
        );

      case 'plans':
        return (
          <PlansStep
            debts={debtsData}
            contracts={contractsData}
            answers={intentionAnswers}
            onAnswersChange={setIntentionAnswers}
            exempt={intentionExempt}
            onGoToStep={(key) => {
              const step = WIZARD_STEPS.find((wizardStep) => wizardStep.key === key);
              if (step) moveToStep(step.number);
            }}
            onValidationChange={setCanProceed}
          />
        );

      case 'last_few_years_1':
        return (
          <LastFewYears1Step
            answers={financialAffairs}
            onAnswersChange={setFinancialAffairs}
            onGoToStep={moveToStep}
            debts={debtsData.filter((d) => d.id != null && !d.is_draft)}
            debtNature={petitionAnswers.debt_nature ?? null}
            county={county}
            l4Year={affairsYear}
            fillYear={affairsFillYear}
            onValidationChange={setCanProceed}
          />
        );

      case 'last_few_years_2':
        return (
          <LastFewYears2Step
            answers={propertyAffairs}
            onAnswersChange={setPropertyAffairs}
            county={county}
            soleProprietor={petitionAnswers.sole_proprietor_answer ?? null}
            onValidationChange={setCanProceed}
          />
        );

      case 'filing_fee':
        return (
          <FilingFeeStep
            step={filingFeeStep}
            onGoToStep={(key) => {
              const step = WIZARD_STEPS.find((wizardStep) => wizardStep.key === key);
              if (step) moveToStep(step.number);
            }}
          />
        );

      case 'exemptions':
        return <ExemptionsStep step={exemptionsStep} />;

      case 'means_test':
        return (
          <MeansTestStep
            step={meansTestStep}
            onGoToStep={(key) => {
              const step = WIZARD_STEPS.find((wizardStep) => wizardStep.key === key);
              if (step) moveToStep(step.number);
            }}
            focusLine43={line43HashRef.current}
            onLine43Focused={onLine43Focused}
          />
        );

      case 'review':
        return (
          <ReviewStep
            debtorData={debtorData}
            incomeData={incomeData}
            spouseIncomeData={spouseIncomeData}
            entries={entriesToSend(entryRows, noEntries) as IncomeEntry[] | null}
            spouseEntries={entriesToSend(spouseEntryRows, spouseNoEntries) as IncomeEntry[] | null}
            expenseData={expenseData}
            assetsData={assetsData}
            debtsData={keptRows(debtsData, isBlankDebt)}
            contractsData={contractsData.filter((row) => row.id !== undefined)}
            codebtorsData={codebtorsData.filter((row) => row.id !== undefined)}
            claimAnswers={claimAnswers}
            householdCount={session?.household?.family_size ?? null}
            county={county}
            onValidationChange={setCanProceed}
            petitionAnswers={petitionAnswers}
            onPetitionChange={setPetitionAnswers}
            // After a failed read: a refused Complete's reasons if it gave any, else the list a
            // quiet read kept, which the two clearing reads leave null (PL-10, PL-17)
            gaps={
              gapsStatus === 'failed'
                ? refusalReasons?.length
                  ? refusalReasons.map((reason) => ({
                      ...reason,
                      kind: 'gate' as const,
                      forms: [],
                    }))
                  : gaps
                : gaps
            }
            gapsStatus={gapsStatus}
            onGoToStep={moveToStep}
            affairsAnsweredOn={laterIsoDate(affairsAnsweredOn, propertyAnsweredOn)}
            guideFacts={guideFacts}
          />
        );

      default:
        return <div>Unknown step</div>;
    }
  };

  const wizardSteps = WIZARD_STEPS.map((step) => ({
    ...step,
    component: renderStepContent(step.key),
  }));

  // =========================================================================
  // Render
  // =========================================================================

  if (sessionRead === 'failed') {
    return (
      <div className="wizard-loading">
        <p role="alert">
          We couldn't get your latest information just now. Please try again in a moment.
        </p>
        <Button onClick={handleRetry}>Try again</Button>
      </div>
    );
  }

  // Steps mount only once the read has filled them, so the first autosave sends server data.
  if (!session || sessionRead !== 'done') {
    return (
      <div className="wizard-loading">
        <div className="loading-spinner">
          <svg
            className="spinner"
            viewBox="0 0 24 24"
            fill="none"
            xmlns="http://www.w3.org/2000/svg"
          >
            <circle
              className="spinner-track"
              cx="12"
              cy="12"
              r="10"
              stroke="currentColor"
              strokeWidth="4"
            />
            <path
              className="spinner-head"
              fill="currentColor"
              d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
            />
          </svg>
        </div>
        <p>
          {sessionIdToRead === null ? 'Starting your intake session...' : LOADING_YOUR_INFORMATION}
        </p>
      </div>
    );
  }

  return (
    <WizardLayout
      steps={wizardSteps}
      currentStepNumber={currentStepNumber}
      onNext={handleNext}
      onPrevious={handlePrevious}
      onComplete={handleComplete}
      onAddDocuments={
        currentStepKey && currentStepKey !== 'debtor_info' ? handleAddDocuments : undefined
      }
      canGoNext={(ownStep ? ownStepReady : canProceed) && gate === null}
      canGoPrevious={currentStepNumber > 1}
      isLastStep={currentStepNumber === WIZARD_STEPS.length}
      // The Means test step shows the result itself, so it has no sidebar (P8)
      sidebar={
        currentStepKey === 'means_test' ? undefined : (
          <MeansTestPreview
            sessionId={session.id}
            currentStep={currentStepNumber}
            routeAnswersSaved={routeAnswersSaved}
          />
        )
      }
      saveStatus={saveStatus}
      lastSavedAt={lastSavedAt}
    />
  );
}

export default IntakeWizard;
