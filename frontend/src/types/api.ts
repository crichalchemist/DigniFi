/**
 * TypeScript types for DigniFi backend API
 *
 * These interfaces match the Django REST Framework serializers.
 * Generated from backend/apps/intake/serializers.py and backend/apps/forms/serializers.py
 */

// ============================================================================
// District & Reference Data
// ============================================================================

export interface District {
  id: number;
  name: string;
  code: string;
  state: string;
  created_at: string;
  updated_at: string;
}

// ============================================================================
// Intake Session
// ============================================================================

export interface IntakeSession {
  id: number;
  user: number;
  district: number;
  current_step: number;
  status: 'started' | 'in_progress' | 'completed' | 'abandoned';
  created_at: string;
  updated_at: string;
  completed_at: string | null;
  // The six months the Income step's averages cover, worked out by the server (3e2 spec §4.4)
  income_window: IncomePeriod;

  // Related data (nested serializers)
  debtor_info?: DebtorInfo;
  income_info?: IncomeInfo;
  expense_info?: ExpenseInfo;
  assets?: AssetInfo[];
  asset_lines?: Record<string, AssetLineAnswer>;
  debts?: DebtInfo[];
  /** The Schedule D, E/F, G and H questions that aren't on a row (3c3 spec §7.3) */
  claim_answers?: ClaimAnswers;
  /** Form 101's and Form 121's asked answers, wherever the wizard asks them (4b spec §7.1) */
  petition_answers?: PetitionAnswers;
  /** Schedule I lines 1, 11 and 13 and Schedule J line 24 (4c spec §7.2) */
  schedule_i_answers?: ScheduleIAnswers;
  /** Form 108's choices, by debt id and lease id (4e, R-SHAPE) */
  intention_answers?: IntentionAnswers;
  /** Form 107 lines 1-12's answers, with the server's year label and dates (4f-i, R-42) */
  financial_affairs?: FinancialAffairsRead;
  /** Form 107 lines 13-28's answers, with the date of the last change (4g-i) */
  property_affairs?: PropertyAffairsRead;
  /** Read-only: each secured debt's Form 108 exempt state, by debt id (R-EXEMPT, 4e-R6) */
  intention_exempt?: Record<string, ExemptState>;
  guide?: GuideFacts;
  /** Read-only: the employer's name a pay stub gave, or "" (4c-R10) */
  paystub_employer_name?: string;
  /** The retired Expenses figures the server still holds, a two-place decimal string or null (3c4) */
  legacy_payments?: LegacyPayments;
  household?: Household | null;
  spouse_income?: SpouseIncome | null;
}

export type LegacyField = 'vehicle_payment' | 'other_property_mortgages';
export type LegacyPayments = Record<LegacyField, string | null>;

export interface DebtorInfo {
  id: number;
  session: number;

  // Personal information
  first_name: string;
  middle_name: string;
  last_name: string;
  ssn: string; // Encrypted in backend
  /** Read-only: whether the server holds a 9-digit SSN, which is never read back (owner Q3) */
  ssn_saved?: boolean;
  date_of_birth: string;

  // Contact information
  street_address: string;
  city: string;
  state: string;
  zip_code: string;
  phone: string;
  email: string;
}

/** A yes or no answer; null (unanswered) is kept apart from both */
export type YesNo = 'yes' | 'no';

export interface IncomeInfo {
  id: number;
  session: number;
  /** The six months the filer last confirmed by Continue on the Income step. Read-only. */
  answered_window?: IncomePeriod | null;
  data_source: 'manual' | 'bank_import' | 'tax_return';

  // The six-month total saved before income was stored by source. Read-only: the Income step
  // shows it while asking the filer to split it.
  monthly_income?: number[] | null;

  // The ten monthly amounts by source (INCOME_FIELDS). Empty (null) when the filer gave none.
  monthly_gross_wages?: number | null;
  monthly_overtime?: number | null;
  monthly_tips?: number | null;
  monthly_interest_and_dividends?: number | null;
  monthly_pension?: number | null;
  monthly_social_security?: number | null;
  monthly_unemployment?: number | null;
  monthly_child_support?: number | null;
  monthly_alimony?: number | null;
  monthly_other_income?: number | null;

  // The old rental figure. Read-only and unread by the step: rental income is a list entry now.
  readonly monthly_rental_income?: number | null;

  // The marriage answer, null until the filer gives one
  marital_status?: MaritalStatus | null;

  // The list of businesses and rental properties. null is unanswered; [] is none.
  business_and_rental?: IncomeEntry[] | null;

  // Whether the income is now different from the six-month average. null is unanswered.
  income_now_different?: YesNo | null;

  // The ten monthly amounts now, asked only under "yes" (CURRENT_INCOME_FIELDS)
  current_monthly_gross_wages?: number | null;
  current_monthly_overtime?: number | null;
  current_monthly_tips?: number | null;
  current_monthly_interest_and_dividends?: number | null;
  current_monthly_pension?: number | null;
  current_monthly_social_security?: number | null;
  current_monthly_unemployment?: number | null;
  current_monthly_child_support?: number | null;
  current_monthly_alimony?: number | null;
  current_monthly_other_income?: number | null;

  // Other government assistance (Schedule I line 8f): the answer, then cash and non-cash apart
  assistance_answer?: YesNo | null;
  cash_assistance_kind?: string;
  cash_assistance_amount?: number | null;
  noncash_assistance_kind?: string;
  noncash_assistance_value?: number | null;

  // Payroll deductions (Schedule I lines 5a-5h), asked on the Take-home pay step
  payroll_tax?: number | null;
  payroll_mandatory_retirement?: number | null;
  payroll_voluntary_retirement?: number | null;
  payroll_retirement_loan?: number | null;
  payroll_insurance?: number | null;
  payroll_support?: number | null;
  payroll_union_dues?: number | null;
  payroll_other?: number | null;
  payroll_other_specify?: string;

  // The last day of the six-month window the filer last confirmed. Read-only.
  readonly income_period_end?: string | null;

  // Calculated field: the ten added up, null when the filer gave none of them
  total_monthly_income: number | null;
}

/**
 * The ten monthly income amounts, under the names the backend stores and the court forms read.
 * DRF drops any other name without an error, so the step saves only these. The API sends each
 * as a decimal string or null.
 */
export const INCOME_FIELDS = [
  'monthly_gross_wages',
  'monthly_overtime',
  'monthly_tips',
  'monthly_interest_and_dividends',
  'monthly_pension',
  'monthly_social_security',
  'monthly_unemployment',
  'monthly_child_support',
  'monthly_alimony',
  'monthly_other_income',
] as const;

export type IncomeField = (typeof INCOME_FIELDS)[number];

/** The ten amounts now, asked only when the person's income is now different */
export const CURRENT_INCOME_FIELDS = [
  'current_monthly_gross_wages',
  'current_monthly_overtime',
  'current_monthly_tips',
  'current_monthly_interest_and_dividends',
  'current_monthly_pension',
  'current_monthly_social_security',
  'current_monthly_unemployment',
  'current_monthly_child_support',
  'current_monthly_alimony',
  'current_monthly_other_income',
] as const;

/** The two assistance amounts, which the API sends as decimal strings */
export const ASSISTANCE_AMOUNT_FIELDS = [
  'cash_assistance_amount',
  'noncash_assistance_value',
] as const;

/** The eight payroll deductions, Schedule I lines 5a-5h, which the API sends as decimal strings */
export const DEDUCTION_FIELDS = [
  'payroll_tax',
  'payroll_mandatory_retirement',
  'payroll_voluntary_retirement',
  'payroll_retirement_loan',
  'payroll_insurance',
  'payroll_support',
  'payroll_union_dues',
  'payroll_other',
] as const;

export type DeductionField = (typeof DEDUCTION_FIELDS)[number];

/** A business or a rental property on the Income step's list */
export type EntryKind = 'business' | 'rental';

/**
 * One business or property. A null is an unanswered box. The amounts are monthly averages;
 * the `current_` pair is asked only when the person's income is now different.
 */
export interface IncomeEntry {
  id?: number;
  kind: EntryKind | null;
  description: string | null;
  gross: number | null;
  expenses: number | null;
  current_gross: number | null;
  current_expenses: number | null;
}

/** The four amounts of an entry, which the API sends as decimal strings */
export const ENTRY_AMOUNT_KEYS = [
  'gross',
  'expenses',
  'current_gross',
  'current_expenses',
] as const;

/** A span of days, as ISO dates ("2026-04-01") */
export interface IncomePeriod {
  start: string;
  end: string;
}

/** The four answers to the marriage question on the Income step. */
export type MaritalStatus =
  | 'not_married'
  | 'married_spouse_filing'
  | 'married_together'
  | 'married_separately';

/** How a person on the household list is related to the filer. Never free text. */
export type Relationship =
  | 'spouse'
  | 'son'
  | 'daughter'
  | 'stepchild'
  | 'grandchild'
  | 'parent'
  | 'sibling'
  | 'other_relative'
  | 'unmarried_partner'
  | 'roommate'
  | 'other';

/** One person in the filer's home or supported by the filer. A null is an unanswered box. */
export interface HouseholdMember {
  id?: number;
  relationship: Relationship | null;
  age: number | null;
  lives_with_you: boolean | null;
  claimed_or_supported: boolean | null;
  // On the spouse's row only
  spouse_is_dependent?: boolean | null;
}

/**
 * The county (step 1) and the household list (Income step). A null `members` means the filer
 * never answered; an empty list means no one lives with them or depends on them.
 */
export interface Household {
  county: string | null;
  members: HouseholdMember[] | null;
  // Counted by the server
  readonly family_size?: number | null;
  readonly fee_waiver_household_size?: number | null;
}

/** A married filer's spouse's ten monthly income amounts, under the same names as the filer's. */
export type SpouseIncome = Partial<
  Omit<
    IncomeInfo,
    | 'id'
    | 'session'
    | 'data_source'
    | 'monthly_income'
    | 'marital_status'
    | 'income_period_end'
    | 'total_monthly_income'
  >
>;

export interface ExpenseInfo {
  id: number;
  session: number;
  data_source: 'manual' | 'bank_import';

  // The 29 Schedule J amounts, named in EXPENSE_FIELDS
  rent_or_mortgage: number;
  real_estate_taxes: number;
  home_insurance: number;
  home_maintenance: number;
  hoa_dues: number;
  electricity_heat_gas: number;
  water_sewer_garbage: number;
  phone_internet_cable: number;
  utilities: number;
  food_and_groceries: number;
  childcare: number;
  clothing: number;
  personal_care: number;
  medical_expenses: number;
  vehicle_maintenance: number;
  entertainment: number;
  charitable_contributions: number;
  life_insurance: number;
  health_insurance: number;
  vehicle_insurance: number;
  insurance_not_deducted: number;
  taxes_not_deducted: number;
  child_support_paid: number;
  support_others: number;
  other_property_taxes: number;
  other_property_insurance: number;
  other_property_upkeep: number;
  other_property_hoa_dues: number;
  other_expenses: number;

  // The five "Specify" texts beside lines 6d, 15d, 16, 19 and 21, up to 100 characters each
  utilities_specify: string;
  insurance_specify: string;
  taxes_specify: string;
  support_others_specify: string;
  other_expenses_specify: string;

  // Schedule J line 3; null is unanswered
  expenses_include_others: YesNo | null;

  // Calculated field, read-only: the server adds the amounts up
  total_monthly_expenses: number;
}

/**
 * The 29 monthly expense amounts, in Schedule J's order, under the names the backend stores
 * and the court forms read. DRF drops any other name without an error, so the step sums and
 * sends only these.
 */
export const EXPENSE_FIELDS = [
  'rent_or_mortgage',
  'real_estate_taxes',
  'home_insurance',
  'home_maintenance',
  'hoa_dues',
  'electricity_heat_gas',
  'water_sewer_garbage',
  'phone_internet_cable',
  'utilities',
  'food_and_groceries',
  'childcare',
  'clothing',
  'personal_care',
  'medical_expenses',
  'vehicle_maintenance',
  'entertainment',
  'charitable_contributions',
  'life_insurance',
  'health_insurance',
  'vehicle_insurance',
  'insurance_not_deducted',
  'taxes_not_deducted',
  'child_support_paid',
  'support_others',
  'other_property_taxes',
  'other_property_insurance',
  'other_property_upkeep',
  'other_property_hoa_dues',
  'other_expenses',
] as const;

export type ExpenseField = (typeof EXPENSE_FIELDS)[number];

/** The five "Specify" texts, which sit beside lines 6d, 15d, 16, 19 and 21 */
export const EXPENSE_SPECIFY_FIELDS = [
  'utilities_specify',
  'insurance_specify',
  'taxes_specify',
  'support_others_specify',
  'other_expenses_specify',
] as const;

export type ExpenseSpecifyField = (typeof EXPENSE_SPECIFY_FIELDS)[number];

/** A line's answer on Schedule A/B. A line with no key in the map is unanswered. */
export type AssetLineAnswer = 'yes' | 'no';

export type AssetWho = 'only_you' | 'with_someone';

export const PROPERTY_KINDS = [
  'single_family',
  'duplex',
  'condo',
  'manufactured',
  'land',
  'investment',
  'timeshare',
  'other',
] as const;

export type PropertyKind = (typeof PROPERTY_KINDS)[number];

/** The `details` keys that hold text. Pinned to AssetDetailsSerializer, which drops any other. */
export const ASSET_TEXT_DETAILS = [
  'kind',
  'street',
  'street_2',
  'city',
  'state',
  'zip',
  'county',
  'other_kind',
  'nature',
  'other_info',
  'make',
  'model',
  'year',
  'mileage',
  'beneficiary',
] as const;

/** The `details` keys that hold a true or false, pinned the same way */
export const ASSET_FLAG_DETAILS = [
  'community',
  'has_personal_info',
  'value_unknown',
  'entire_unknown',
] as const;

/** What a line's rows ask beyond a description and a value. Every key may be absent. */
export type AssetDetails = { [K in (typeof ASSET_TEXT_DETAILS)[number]]?: string | null } & {
  [K in (typeof ASSET_FLAG_DETAILS)[number]]?: boolean | null;
} & {
  who?: AssetWho | null;
  property_kinds?: PropertyKind[] | null;
  // The column is JSON, so a stored share comes back as text ("25.00")
  percent?: number | string | null;
  lives_here?: YesNo | null;
};

export interface AssetInfo {
  id: number;
  session: number;
  /** The Schedule A/B line. Null only on a row saved before 3b, which has no line yet. */
  ab_line: string | null;
  details: AssetDetails;
  description: string;
  current_value: number | null; // Encrypted in backend. Null: unanswered, or "I don't know"
  entire_value: number | null; // Encrypted in backend. Lines 1, 3 and 4 only
  /** Read-only, on a row saved before 3b */
  asset_type?:
    | 'real_property'
    | 'vehicle'
    | 'bank_account'
    | 'retirement_account'
    | 'personal_property'
    | 'other'
    | null;
}

export type PriorityType = 'domestic_support' | 'taxes' | 'intoxicated' | 'other';
export type PriorityAnswer = PriorityType | 'no' | 'not_sure';

export interface DebtInfo {
  id: number;
  session: number;
  debt_type:
    | 'credit_card'
    | 'medical'
    | 'personal_loan'
    | 'student_loan'
    | 'auto_loan'
    | 'mortgage'
    | 'utility'
    | 'other';

  creditor_name: string;
  account_number: string; // Encrypted in backend
  amount_owed: number; // Encrypted in backend (trauma-informed: "amount owed" vs "debt")
  monthly_payment: number;

  // Classification
  is_secured: boolean;
  collateral_description: string;

  // The creditor's address (3c3). A blank state or ZIP is a gap unless outside_us is ticked.
  street_address?: string;
  street_2?: string;
  city?: string;
  state?: string;
  zip_code?: string;
  outside_us?: boolean;

  // Schedule D and E/F answers (3c3). null is unanswered.
  /** The id of the Assets row this debt is secured by, or null: a removed row reads as null */
  secured_by?: number | null;
  home_payment_line?: HomePaymentLine | null;
  collateral_who?: AssetWho | null;
  lien?: DebtLien | null;
  /** [] is "None of these" */
  claim_status?: ClaimStatus[] | null;
  offset_answer?: YesNo | null;
  /** Schedule E/F Part 1's question (3d1): a kind, "no" or "not_sure"; null is unanswered */
  priority_answer?: PriorityAnswer | null;
  /** The words of "Other. Specify", kept only under the kind `other` */
  priority_other?: string | null;
  /** Under a kind only; null is not given */
  priority_amount?: number | null;
  nonpriority_amount?: number | null;
  past_due_amount?: number | null;
  /** [] is No */
  notice_parties?: NoticeParty[] | null;
  /** "yes" or "" (a tick has no unanswered state) */
  community_debt?: 'yes' | '';
  date_incurred?: string | null;
  /** Read-only: the last four digits of the account number */
  account_last_4?: string;

  // Document scanning
  is_draft?: boolean;
  source_document?: number | null;
  source_document_name?: string | null;
}

/**
 * An asset or debt row as the wizard holds it. `_key` is the browser's own name for the row and
 * never reaches the server: a loaded row's id, or `new-<n>` from a counter for a new row. A save
 * writes the id the server gave each row into the row with that key (DIG-273).
 */
export type WizardRow<T> = Partial<T> & { _key: string };

/** The four ticks of Schedule D's "Type of lien" (3c3 R5), in the form's order */
export type LienKind = 'agreement' | 'statutory' | 'judgment' | 'other';
export interface DebtLien {
  kinds: LienKind[];
  other: string;
}
/** Schedule D's and E/F's "Is the claim" ticks, in the form's order */
export type ClaimStatus = 'contingent' | 'unliquidated' | 'disputed';
/** A person or company to notify about a debt (Schedule D Part 2, E/F's notice list) */
export interface NoticeParty {
  id?: number;
  name: string;
  street_address: string;
  street_2: string;
  city: string;
  state: string;
  zip_code: string;
  outside_us: boolean;
  last_4: string;
}
export type HomePaymentLine = 'first' | 'additional';

/** A debt the wizard holds: the browser-only `_securedPressed` mark says the filer pressed the secured question */
export type DebtRow = WizardRow<DebtInfo> & { _securedPressed?: boolean };

export type ContractType = 'lease' | 'contract' | 'other';
export type LeaseKind = 'residential' | 'vehicle' | 'other_personal_property' | 'other';
/** A contract or lease (Schedule G), as the contracts list endpoint sends and saves it */
export interface ExecutoryContract {
  id?: number;
  counterparty_name: string;
  /** '' on a row with no kind picked yet (B34) */
  contract_type: ContractType | '';
  description: string;
  // 3c3: the other party's address and Schedule G's questions. Optional so an old row still
  // compiles; every row a step builds has them all.
  street_address?: string;
  street_2?: string;
  city?: string;
  state?: string;
  zip_code?: string;
  outside_us?: boolean;
  lease_kind?: LeaseKind | null;
  monthly_payment?: number | null;
  vehicle_asset?: number | null;
  owes_now?: YesNo | null;
  owed_debt?: number | null;
}

export type CodebtorRelationship =
  | 'spouse'
  | 'former_spouse'
  | 'relative'
  | 'friend'
  | 'business_partner'
  | 'other';
/** A codebtor's link to the debt or contract they share (Schedule H) */
export interface CodebtorLink {
  kind: 'debt' | 'contract';
  id: number;
}

/** A codebtor (Schedule H), as the codebtors list endpoint sends and saves it */
export interface Codebtor {
  id?: number;
  name: string;
  street_address: string;
  city: string;
  state: string;
  zip_code: string;
  /** '' on a row with no relationship picked yet (B34) */
  relationship: CodebtorRelationship | '';
  street_2?: string;
  outside_us?: boolean;
  links?: CodebtorLink[];
}

/**
 * The claim questions that aren't on a row, saved under `claim_answers` on a session PATCH (3c3
 * spec §7.3). Every key is optional: a save sends only the keys it names, and null clears one.
 */
export interface ClaimAnswers {
  /** true or null, never false */
  no_debts?: true | null;
  contracts_answer?: YesNo | null;
  codebtors_answer?: YesNo | null;
  community_lived?: YesNo | null;
  community_spouse_lived_with?: YesNo | null;
  community_state?: string | null;
  community_spouse_name?: string | null;
  community_spouse_street_address?: string | null;
  community_spouse_street_2?: string | null;
  community_spouse_city?: string | null;
  community_spouse_state?: string | null;
  community_spouse_zip_code?: string | null;
  community_spouse_outside_us?: boolean | null;
  /** The typed rent or mortgage the filer confirmed beside a linked first mortgage (3c4 R7) */
  line_4_both_confirmed?: string | null;
}

export type VenueChoice = 'lived_here' | 'other';
export type BusinessKind =
  | 'health_care'
  | 'single_asset'
  | 'stockbroker'
  | 'commodity_broker'
  | 'none';

/** One of Form 101 line 2's other names; `_key` is the browser's, which the server drops */
export interface OtherNameRow {
  _key: string;
  first?: string | null;
  middle?: string | null;
  last?: string | null;
}

/** One of Form 101 line 2's business or trade names */
export interface OtherBusinessNameRow {
  _key: string;
  name?: string | null;
}

/** One of Form 101 line 9's earlier cases; a date is MM/DD/YYYY */
export interface PriorCaseRow {
  _key: string;
  district?: string | null;
  filed_on?: string | null;
  case_number?: string | null;
}

/** One of Form 101 line 10's pending cases, filed by someone other than the filer */
export interface PendingCaseRow {
  _key: string;
  debtor?: string | null;
  relationship?: string | null;
  district?: string | null;
  filed_on?: string | null;
  case_number?: string | null;
}

/**
 * Form 101's and Form 121's asked answers (4b spec §7.1). An absent or null key is unanswered; a
 * yes/no is never a boolean. `itin` and `other_ssn` are write-only: a read carries `itin_saved` and
 * `other_ssn_saved` instead, and a body carries a secret only when the filer typed one.
 */
export interface PetitionAnswers {
  name_suffix?: string | null;
  other_names_answer?: YesNo | null;
  itin_answer?: YesNo | null;
  itin?: string | null;
  other_ssn_answer?: YesNo | null;
  other_ssn?: string | null;
  ein?: string | null;
  mailing_answer?: YesNo | null;
  mailing_street?: string | null;
  mailing_po_box?: string | null;
  mailing_city?: string | null;
  mailing_state?: string | null;
  mailing_zip?: string | null;
  venue_choice?: VenueChoice | null;
  venue_reason?: string | null;
  prior_bankruptcy_answer?: YesNo | null;
  pending_case_answer?: YesNo | null;
  sole_proprietor_answer?: YesNo | null;
  business_name?: string | null;
  business_street?: string | null;
  business_city?: string | null;
  business_state?: string | null;
  business_zip?: string | null;
  business_kind?: BusinessKind | null;
  hazard_answer?: YesNo | null;
  hazard_what?: string | null;
  hazard_why?: string | null;
  hazard_street?: string | null;
  hazard_city?: string | null;
  hazard_state?: string | null;
  hazard_zip?: string | null;
  debt_nature?: 'consumer' | 'business' | 'neither' | null;
  debt_nature_text?: string | null;
  disabled_veteran?: YesNo | null;
  debts_on_duty?: YesNo | null;
  reservist?: YesNo | null;
  called_to_duty?: YesNo | null;
  duty_category?: '1' | '2' | '3' | '4' | 'none' | null;
  duty_released_on?: string | null;
  duty_ended_on?: string | null;
  rents_residence?: YesNo | null;
  eviction_judgment?: YesNo | null;
  landlord_name?: string | null;
  landlord_street?: string | null;
  landlord_city?: string | null;
  landlord_state?: string | null;
  landlord_zip?: string | null;
  credit_counseling?:
    | 'certificate'
    | 'no_certificate'
    | 'exigent'
    | 'not_required'
    | 'not_yet'
    | null;
  exigent_text?: string | null;
  not_required_reason?: 'incapacity' | 'disability' | 'active_duty' | null;
  aware_consequences?: YesNo | null;
  aware_fraud?: YesNo | null;
  paid_preparer?: YesNo | null;
  preparer_name?: string | null;
  upl_acknowledged?: 'yes' | null;
  other_names?: OtherNameRow[] | null;
  other_business_names?: OtherBusinessNameRow[] | null;
  prior_cases?: PriorCaseRow[] | null;
  pending_cases?: PendingCaseRow[] | null;
  /** Read-only: whether a stored ITIN is nine digits starting with 9 (PF2-U2) */
  itin_saved?: boolean;
  /** Read-only: whether a stored other Social Security number is nine digits */
  other_ssn_saved?: boolean;
  /** Read-only: the fill date of the last change */
  answered_on?: string | null;
}

/** Every text key of ScheduleIAnswers: line 1's boxes (yours, then the spouse's) and the three lines' texts */
export type ScheduleITextKey =
  | 'occupation'
  | 'employer_name'
  | 'employer_street'
  | 'employer_street_2'
  | 'employer_city'
  | 'employer_state'
  | 'employer_zip'
  | 'time_employed'
  | 'spouse_occupation'
  | 'spouse_employer_name'
  | 'spouse_employer_street'
  | 'spouse_employer_street_2'
  | 'spouse_employer_city'
  | 'spouse_employer_state'
  | 'spouse_employer_zip'
  | 'spouse_time_employed'
  | 'line_11_text'
  | 'line_13_text'
  | 'schedule_j_line_24_text';

export type EmploymentStatus = 'employed' | 'not_employed';

/**
 * Schedule I's lines 1, 11 and 13 and Schedule J's line 24 (4c spec §7.2). An absent or null key
 * is unanswered; a yes/no is never a boolean. `line_11_amount` is a two-place decimal string, held
 * and sent as typed.
 */
export type ScheduleIAnswers = {
  [key in ScheduleITextKey]?: string | null;
} & {
  employment_status?: EmploymentStatus | null;
  spouse_employment_status?: EmploymentStatus | null;
  line_11_answer?: YesNo | null;
  line_11_amount?: string | null;
  line_13_answer?: YesNo | null;
  schedule_j_line_24_answer?: YesNo | null;
  /** Read-only: the fill date of the last change */
  answered_on?: string | null;
};

/** Form 108 Part 1's four choices, then "I haven't decided yet.", which prints blank (4e) */
export type Intention =
  | 'surrender'
  | 'retain_redeem'
  | 'retain_reaffirm'
  | 'retain_explain'
  | 'undecided';
/** Form 108 Part 2's "Will the lease be assumed?", or undecided */
export type Assumed = 'yes' | 'no' | 'undecided';
/** Where a secured debt's property stands on the Exempt property step (4e-R6) */
export type ExemptState = 'listed' | 'not_claiming' | 'later' | 'not_named' | 'no_property';

/** Form 108's answers, keyed by the debt's or the lease's id as a string (R-SHAPE) */
export type IntentionAnswers = {
  secured?: Record<string, { intention?: Intention; explain?: string }>;
  leases?: Record<string, { assumed?: Assumed }>;
  /** Read-only: the fill date of the last change */
  answered_on?: string | null;
};

/** A Form 107 line's Yes or No (4f-i) */
export type AffairsYesNo = 'yes' | 'no';

/**
 * One row of a Form 107 list, each cell as typed. `_key`, `_pickedReason` and `_pickedOwed` are the
 * browser's own and never reach the server (Ruling PF-1), so none survives a reload.
 */
export interface AffairsRow {
  _key?: string;
  _pickedReason?: string;
  [cell: string]: string | undefined;
}

/** Form 107 lines 1-12's answers as step 10 holds and sends them (4f-i), all but l4_year */
export interface FinancialAffairs {
  l2_answer?: AffairsYesNo | null;
  l2_rows?: AffairsRow[] | null;
  l4_answer?: AffairsYesNo | null;
  l4_current_wages?: string | null;
  l4_current_business?: string | null;
  l4_last_wages?: string | null;
  l4_last_business?: string | null;
  l4_prior_wages?: string | null;
  l4_prior_business?: string | null;
  l5_answer?: AffairsYesNo | null;
  l5_current_rows?: AffairsRow[] | null;
  l5_last_rows?: AffairsRow[] | null;
  l5_prior_rows?: AffairsRow[] | null;
  l6_answer?: AffairsYesNo | null;
  /** The question line 6 was answered for, from Form 101 line 16 (R-5) */
  l6_branch?: 'consumer' | 'other' | null;
  l6_rows?: AffairsRow[] | null;
  l7_answer?: AffairsYesNo | null;
  l7_rows?: AffairsRow[] | null;
  l8_answer?: AffairsYesNo | null;
  l8_rows?: AffairsRow[] | null;
  l9_answer?: AffairsYesNo | null;
  l9_rows?: AffairsRow[] | null;
  l10_answer?: AffairsYesNo | null;
  l10_rows?: AffairsRow[] | null;
  l11_answer?: AffairsYesNo | null;
  l11_rows?: AffairsRow[] | null;
  l12_answer?: AffairsYesNo | null;
  l12_statement?: AffairsRow[] | null;
}

/** The session read's Form 107 answers, with the server's year label, year and last change */
export type FinancialAffairsRead = FinancialAffairs & {
  l4_year?: number;
  fill_year: number;
  answered_on: string | null;
};

/** Form 107 lines 13-28's answers as step 11 holds and sends them (4g-i) */
export interface PropertyAffairs {
  l13_answer?: AffairsYesNo | null;
  l13_rows?: AffairsRow[] | null;
  l14_answer?: AffairsYesNo | null;
  l14_rows?: AffairsRow[] | null;
  l15_answer?: AffairsYesNo | null;
  l15_rows?: AffairsRow[] | null;
  l16_answer?: AffairsYesNo | null;
  l16_rows?: AffairsRow[] | null;
  l17_answer?: AffairsYesNo | null;
  l17_rows?: AffairsRow[] | null;
  l18_answer?: AffairsYesNo | null;
  l18_rows?: AffairsRow[] | null;
  l19_answer?: AffairsYesNo | null;
  l19_rows?: AffairsRow[] | null;
  l20_answer?: AffairsYesNo | null;
  l20_rows?: AffairsRow[] | null;
  l21_answer?: AffairsYesNo | null;
  l21_rows?: AffairsRow[] | null;
  l22_answer?: AffairsYesNo | null;
  l22_rows?: AffairsRow[] | null;
  l23_answer?: AffairsYesNo | null;
  l23_rows?: AffairsRow[] | null;
  l24_answer?: AffairsYesNo | null;
  l24_rows?: AffairsRow[] | null;
  l25_answer?: AffairsYesNo | null;
  l25_rows?: AffairsRow[] | null;
  l26_answer?: AffairsYesNo | null;
  l26_rows?: AffairsRow[] | null;
  l27_answer?: AffairsYesNo | null;
  /** Line 27's five connection boxes, each ticked or absent (R-19) */
  l27_sole_proprietor?: 'yes' | null;
  l27_llc?: 'yes' | null;
  l27_partner?: 'yes' | null;
  l27_officer?: 'yes' | null;
  l27_owner?: 'yes' | null;
  l27_rows?: AffairsRow[] | null;
  l28_answer?: AffairsYesNo | null;
  l28_rows?: AffairsRow[] | null;
}

/** The session read's Form 107 lines 13-28 answers, with the date of the last change */
export type PropertyAffairsRead = PropertyAffairs & { answered_on?: string | null };

/** A contract or codebtor the wizard holds: every field, and the browser's own key (3c2) */
export type ContractRow = ExecutoryContract & { _key: string };
export type CodebtorRow = Codebtor & { _key: string };

// ============================================================================
// Means Test
// ============================================================================

// Mirrors MeansTestCalculator.calculate() — cmi is monthly, the median is
// annual, annualized_cmi (details) is what the § 707(b) comparison uses
export type MeansOutcome =
  | 'at_or_below_median'
  | 'cannot_work_out'
  | 'no_presumption'
  | 'presumption'
  | 'not_consumer'
  | 'veteran_exemption'
  | 'military_exclusion';

// The words come from `outcome` (see utils/meansOutcome.ts)
export interface MeansTestResult {
  cmi: number;
  median_income_threshold: number;
  family_size: number;
  outcome: MeansOutcome | null;
  /** The name of the table the means test needs and DigniFi doesn't have, else null */
  tables_gap: string | null;
  /** "debts" while the result waits on an answer on the Amounts Owed step, else null (4d-R27) */
  open_on: 'debts' | null;
  details: {
    cmi: number;
    annualized_cmi: number;
    median_income_threshold: number;
    family_size: number;
    [key: string]: unknown;
  };
  means_test_id: number;
}

// ============================================================================
// The Means test step (3h2, a page until DIG-623): GET and PUT .../means-test/
// Amounts are two-place decimal strings or null; null is unanswered.
// ============================================================================

/** How many payments are left on a secured debt: a whole number, or "60_or_more" */
export type PaymentsLeft = number | '60_or_more';

/** One use of the spouse's income on line 3 */
export interface MeansLine3Row {
  purpose: string;
  amount: string | null;
}

/** A vehicle of the spouse's that isn't on the filer's property list; `ref` is `spouse-<id>` */
export interface MeansSpouseVehicle {
  ref: string;
  description: string;
  leased: YesNo | null;
  claimed: YesNo | null;
}

/** The questions each secured debt asks (lines 33 and 34) */
export interface MeansDebtAnswers {
  payments_left: PaymentsLeft | null;
  payment_changes: YesNo | null;
  total_60_months: string | null;
  taxes_or_insurance: YesNo | null;
  necessary_for_support: YesNo | null;
  cure: string | null;
}

/** A loan of the spouse's; `debt` is the id of the Amounts Owed debt it names, if any */
export interface MeansSpouseLoan extends MeansDebtAnswers {
  ref: string;
  on_amounts_owed: YesNo | null;
  debt: number | null;
  creditor: string;
  secured_by: string | null;
  property: string;
  payment: string | null;
}

/** One special circumstance on line 43 */
export interface MeansCircumstance {
  happened: string;
  change: string;
  choices: string;
  papers: string;
  amount: string | null;
  explanation: string | null;
  original_explanation?: string | null;
}

/** Every answer the page saves but the filer's per-debt ones (`MeansDebt` holds those) */
export interface MeansAnswers {
  line_3_answer: YesNo | null;
  line_3_rows: MeansLine3Row[];
  spouse_vehicles_answer: YesNo | null;
  spouse_vehicles: MeansSpouseVehicle[];
  spouse_loans_answer: YesNo | null;
  spouse_loans: MeansSpouseLoan[];
  vehicle_claims: Record<string, YesNo | null>;
  vehicle_choice: [string | null, string | null];
  line_15_answer: YesNo | null;
  line_15_amount: string | null;
  line_16: string | null;
  line_17: string | null;
  line_18: string | null;
  line_19: string | null;
  line_20: string | null;
  line_21: string | null;
  line_22_answer: YesNo | null;
  line_22_amount: string | null;
  line_23: string | null;
  line_25_answer: YesNo | null;
  line_25_health: string | null;
  line_25_disability: string | null;
  line_25_hsa: string | null;
  line_25_spends: YesNo | null;
  line_25_actual: string | null;
  line_26_answer: YesNo | null;
  line_26_amount: string | null;
  line_27_answer: YesNo | null;
  line_27_amount: string | null;
  line_28_answer: YesNo | null;
  line_28_amount: string | null;
  line_29_answer: YesNo | null;
  line_29_amount: string | null;
  line_30_answer: YesNo | null;
  line_30_amount: string | null;
  line_31_answer: YesNo | null;
  line_31_amount: string | null;
  line_34_answer: YesNo | null;
  line_36_answer: YesNo | null;
  line_36_payment: string | null;
  line_43_answer: YesNo | null;
  line_43_circumstances: MeansCircumstance[];
}

/** A secured debt from the Amounts Owed step, with the page's answers about it */
export interface MeansDebt extends MeansDebtAnswers {
  id: number;
  ref: string;
  creditor: string;
  property: string;
  monthly_payment: string | null;
  secured_by: string | null;
  on_home: boolean;
}

/** A Schedule A/B vehicle the filer may claim an expense for */
export interface MeansVehicle {
  ref: string;
  name: string;
  leased: boolean;
}

/** Figures read from what the filer entered, shown beside lines (information only) */
export interface MeansInformation {
  schedule_i: { you: Record<string, string>; spouse: Record<string, string> | null };
  schedule_j: Record<string, string>;
  line_7g: string | null;
  line_8: string | null;
  /** The past due total of the confirmed priority debts (line 35 before its ÷ 60), or null */
  line_35: string | null;
  line_39c: string | null;
  line_15_cap: string;
  line_29_per_child: string;
  line_30_people: number | null;
  line_30_cap: string | null;
  /** The spouse's income on Form 122A-1, Column B (the cap on line 3), or null */
  spouse_cmi: string | null;
  limits: { effective_date: string; unsecured: string; secured: string };
  totals: { unsecured: string; secured: string };
  multiplier: string;
  line_36_product: string | null;
}

/** The step's GET body, and a PUT's reply */
export interface MeansPage {
  /** Null when the server can't say whether Form 122A-2 applies (`applies_gap` says why) */
  applies: boolean | null;
  applies_gap: string | null;
  married_together: boolean;
  answers: MeansAnswers;
  debts: MeansDebt[];
  vehicles: MeansVehicle[];
  amounts_owed_loans: { id: number; creditor: string }[];
  /** Each secured debt's line by ref (9b, 13b, 13e or 33d), null while it waits */
  debt_lines: Record<string, string | null> | null;
  debts_answered_on: string | null;
  fill_date: string;
  information: MeansInformation | null;
  /** "no_table" when the means test figures are missing, else null */
  information_gap: string | null;
  outcome: MeansOutcome | null;
  family_size: number | null;
  tables_gap: string | null;
  /** "debts" while the result waits on an answer on the Amounts Owed step, else null (4d-R27) */
  open_on: 'debts' | null;
  /** The server's first gap, null when none */
  gap: string | null;
  /** True when an AI service is set up to rewrite a line 43 explanation */
  polish_available: boolean;
}

/** The polish endpoint's reply: the rewrite, which the page never saves until the filer approves */
export interface PolishReply {
  rewrite: string;
}

/** A PUT sets only the answer keys sent; each `debts` row only the keys it sends */
export type MeansTestUpdate = Partial<MeansAnswers> & {
  debts?: ({ id: number } & Partial<MeansDebtAnswers>)[];
};

/** When the filer last changed their secured-debt answers, and the day the packet was read */
export interface MeansDebtsAnswered {
  answered_on: string;
  now: string;
}

// ============================================================================
// Filing fee
// ============================================================================

// Form 101 line 8, "How you will pay the fee"
export type PaymentChoice = 'pay_in_full' | 'installments' | 'waiver';

// What the page shows beside the question (3f spec §6.2): amounts as decimal strings
export interface FilingFeeInformation {
  family_size: number;
  limit_monthly: string;
  guideline: { year: number; effective_date: string; source_url: string };
  family_income_monthly: string;
}

// Form 103B lines 17-19's ticks, in the form's order (the server's closed sets)
export type ServiceChoice = 'attorney' | 'preparer' | 'someone_else';
export type PayerChoice = 'parent' | 'sibling' | 'friend' | 'clergy' | 'someone_else';

// One Form 103A payment: an amount as typed, and "with_petition" (payment 1 only) or a
// MM/DD/YYYY date; `on` is left out until a "when" is chosen
export interface FeeInstallment {
  amount: string;
  on?: string;
}

// The Chapter 7 fee in force on the fill date, as a decimal string, and where it comes from
export interface FilingFeeAmount {
  amount: string;
  source_url: string;
  effective_date: string;
}

// The signing and filing guide's facts: the fill date's two fees (null while no row is in force)
// and the filer's division (null with no county). Read-only, on the session and the packet reply.
export interface GuideFacts {
  fee: FilingFeeAmount | null;
  amendment_fee: FilingFeeAmount | null;
  division: 'Eastern' | 'Western' | null;
}

// The session's filing-fee record, as GET and PUT .../filing-fee/ return it. Null is unanswered.
export interface FilingFee {
  payment_choice: PaymentChoice | null;
  income_change_answer: YesNo | null;
  income_change_explanation: string;
  installments_explanation: string;
  others_covered_answer: YesNo | null;
  others_covered_who: string;
  expense_change_answer: YesNo | null;
  expense_change_explanation: string;
  installments: FeeInstallment[] | null;
  paid_anyone_answer: YesNo | null;
  paid_whom: ServiceChoice[] | null;
  paid_other_name: string;
  paid_amount: string;
  promised_to_pay_answer: YesNo | null;
  promised_whom: ServiceChoice[] | null;
  promised_other_name: string;
  promised_amount: string;
  someone_paid_answer: YesNo | null;
  someone_paid_whom: ServiceChoice[] | null;
  someone_paid_other_name: string;
  someone_paid_by: PayerChoice[] | null;
  someone_paid_by_other_name: string;
  someone_paid_amount: string;
  information: FilingFeeInformation | null;
  information_gap: 'income' | 'no_table' | null;
  // Null while no fee row is in force on the fill date
  fee: FilingFeeAmount | null;
  // The day the server checks the schedule against, ISO (YYYY-MM-DD)
  fill_date: string;
  // True when this session's Form 103A is marked filed (reply only, never sent)
  form_103a_filed: boolean;
}

// ============================================================================
// Exemptions (Schedule C)
// ============================================================================

// Schedule C line 1: which set of exemptions the filer claims
export type ExemptionLine1 = 'state_and_federal' | 'federal';
export type ExemptionAmountKind = 'dollars' | 'fair_market_value';

// One claim: an item from the filer's Schedule A/B, a law and an amount. Null is unanswered.
export interface ExemptionClaim {
  id: number | null;
  asset: number | null;
  law: string | null;
  other_law: string;
  amount_kind: ExemptionAmountKind | null;
  amount: string | null;
  short_description: string | null;
  // Reply only, never sent: a property was chosen and has left the list
  item_gone?: boolean;
}

// A property the filer may claim, as the page shows it
export interface ExemptionItem {
  id: number;
  name: string;
  line_label: string;
  value: string | null;
  description_fits: boolean;
}

export interface ExemptionLaw {
  key: string;
  citation: string;
  jurisdiction: 'illinois' | 'federal';
  limit_text: string;
}

export interface ExemptionCatalog {
  effective_date: string;
  source_url: string;
  laws: ExemptionLaw[];
}

// GET and PUT .../exemptions/
export interface Exemptions {
  line_1: ExemptionLine1 | null;
  line_3: YesNo | null;
  line_3_1: YesNo | null;
  funds_available: YesNo | null;
  no_claims: boolean;
  claims: ExemptionClaim[];
  items: ExemptionItem[];
  catalog: ExemptionCatalog | null;
  catalog_gap: 'no_table' | null;
  // Each secured debt's exempt state, in the session read's shape: Your Plans shows them
  intention_exempt: Record<string, ExemptState>;
}

export type ExemptionsUpdate = Partial<
  Pick<Exemptions, 'line_1' | 'line_3' | 'line_3_1' | 'funds_available' | 'no_claims'>
> & { claims?: ExemptionClaim[] };

// ============================================================================
// Form Generation
// ============================================================================

/** All 21 form types registered in the backend form registry */
export type FormType =
  | 'form_101' // Voluntary Petition
  | 'form_101a' // Eviction Judgment Statement
  | 'form_103a' // Installment Application
  | 'form_103b' // Fee Waiver Application
  | 'form_106dec' // Declaration
  | 'form_106sum' // Summary of Assets/Liabilities
  | 'form_107' // Statement of Financial Affairs
  | 'form_108' // Statement of Intention
  | 'form_121' // SSN Statement
  | 'list_of_creditors' // List of Creditors
  | 'form_122a1' // Means Test
  | 'form_122a1_supp' // Means Test Supplement
  | 'form_122a2' // Means Test Expense Calculation
  | 'schedule_a_b' // Property
  | 'schedule_c' // Exemptions
  | 'schedule_d' // Secured Creditors
  | 'schedule_e_f' // Unsecured Creditors
  | 'schedule_g' // Executory Contracts & Unexpired Leases
  | 'schedule_h' // Codebtors
  | 'schedule_i' // Income
  | 'schedule_j'; // Expenses

export type FormStatus = 'generated' | 'downloaded' | 'filed';

export interface GeneratedForm {
  id: number;
  session: number;
  form_type: FormType;
  form_type_display: string;
  status: FormStatus;
  status_display: string;
  pdf_file_path: string | null;
  upl_disclaimer?: string;
  generated_by: number;
  generated_at: string;
  updated_at: string;
  /** A Form 122A-1 or 122A-2 marked filed before DigniFi filled in all of Form 122A-2 */
  filed_before_means_test: boolean;
  /** A filed Form 122A-1's box 2 as stored; null for any other form, or nothing stored */
  stored_box_2: boolean | null;
}

/** Display metadata for each form type (frontend-only, for the dashboard) */
export const FORM_TYPE_METADATA: Record<
  FormType,
  { label: string; description: string; order: number }
> = {
  form_101: {
    label: 'Form 101 - Voluntary Petition',
    description: 'Your official petition to file for bankruptcy',
    order: 1,
  },
  form_101a: {
    label: 'Form 101A - Eviction Judgment Statement',
    description: 'Initial Statement About an Eviction Judgment Against You',
    order: 2,
  },
  // The label is the form's own title (R-28); the description is DigniFi's words
  // DRAFT: counsel C-38
  form_103a: {
    label: 'Form 103A - Application for Individuals to Pay the Filing Fee in Installments',
    description: 'Request to pay the filing fee in installments',
    order: 3,
  },
  form_103b: {
    label: 'Form 103B - Fee Waiver Application',
    description: 'Request to waive the filing fee',
    order: 4,
  },
  form_106dec: {
    label: 'Form 106Dec - Declaration',
    description: 'Declaration about the accuracy of your forms',
    order: 5,
  },
  form_106sum: {
    label: 'Form 106Sum - Summary',
    description: 'Summary of your assets and liabilities',
    order: 6,
  },
  form_107: {
    label: 'Form 107 - Financial Affairs',
    description: 'Statement of your financial affairs',
    order: 7,
  },
  form_108: {
    label: 'Form 108 - Statement of Intention',
    description: 'Statement of Intention for Individuals Filing Under Chapter 7',
    order: 8,
  },
  form_121: {
    label: 'Form 121 - SSN Statement',
    description: 'Social Security number verification',
    order: 9,
  },
  form_122a1: {
    label: 'Form 122A-1 - Means Test',
    description: 'Chapter 7 means test calculation',
    order: 10,
  },
  // DRAFT: counsel C-39
  form_122a1_supp: {
    label: 'Form 122A-1Supp - Statement of Exemption from Presumption of Abuse',
    description: 'Supplement to the Chapter 7 means test',
    order: 11,
  },
  form_122a2: {
    label: 'Form 122A-2 - Means Test Expenses',
    description: 'Chapter 7 means test expense calculation',
    order: 12,
  },
  list_of_creditors: {
    label: 'List of Creditors',
    description:
      "The court's list of the name and address of everyone you owe money to, or who must be told about your case.",
    order: 13,
  },
  schedule_a_b: {
    label: 'Schedule A/B - Property',
    description: 'List of all your property',
    order: 14,
  },
  schedule_c: {
    label: 'Schedule C - Exemptions',
    description: 'Property you claim as exempt',
    order: 15,
  },
  schedule_d: {
    label: 'Schedule D - Secured Creditors',
    description: 'Creditors with collateral claims',
    order: 16,
  },
  schedule_e_f: {
    label: 'Schedule E/F - Unsecured Creditors',
    description: 'Creditors without collateral',
    order: 17,
  },
  schedule_g: {
    label: 'Schedule G - Executory Contracts',
    description: 'Executory contracts and unexpired leases',
    order: 18,
  },
  schedule_h: {
    label: 'Schedule H - Codebtors',
    description: 'People who are also liable for your debts',
    order: 19,
  },
  schedule_i: { label: 'Schedule I - Income', description: 'Your current income', order: 20 },
  schedule_j: { label: 'Schedule J - Expenses', description: 'Your current expenses', order: 21 },
};

// ============================================================================
// Document scanning
// ============================================================================

export type OCRStatus = 'pending' | 'processing' | 'completed' | 'failed' | 'validated';

/** Why a failed scan failed. Blank on every other status, and on rows from before 0006. */
export type OCRFailureReason =
  | 'nothing_found'
  | 'processing_error'
  | 'service_unavailable'
  | 'no_reader';

export interface OCRResult {
  status: OCRStatus;
  failure_reason: OCRFailureReason | '';
  confidence_scores: Record<string, number>;
  overall_confidence: number;
  user_validated: boolean;
  /** Who read the file: a hosted AI company, the no-AI reader, or nobody yet. */
  read_by: 'ai' | 'local' | null;
  /** A credit report read with some accounts possibly missing. */
  incomplete: boolean;
  drafts_added: number;
  /** The read never finished (a stuck row), so the page cannot call it read. */
  unfinished: boolean;
}

/** What `GET /documents/readers/` says can read an upload on this server. */
export interface DocumentReaders {
  hosted: { company: string; passes_to?: string }[];
  local: 'full' | 'text_pdf' | false;
  /** Whether the server keeps an uploaded file, so "Try again" has a file to read. */
  persist: boolean;
}

export interface UploadedDocument {
  id: number;
  document_type: string;
  original_filename: string;
  uploaded_at: string;
  ocr_result: OCRResult | null;
}

export interface DocumentUploadResponse {
  id: number;
  status: 'processing';
}

// ============================================================================
// API Request/Response Types
// ============================================================================

export interface CreateSessionRequest {
  district: number;
  current_step: number;
}

export interface CreateSessionResponse {
  session: IntakeSession;
  message: string;
}

export interface UpdateStepRequest {
  current_step: number;
  data?: Partial<IntakeSession>;
}

export interface UpdateStepResponse {
  session: IntakeSession;
  message: string;
}

export interface CalculateMeansTestResponse {
  means_test_result: MeansTestResult;
  session_id: number;
}

export interface GenerateFormRequest {
  session_id: number;
  form_type?: FormType;
}

export interface GenerateFormResponse {
  form: GeneratedForm;
  message: string;
}

/** Form 122A-1 and Form 122A-2 marked filed together; both rows, 122A-1 first */
export interface MarkPairFiledResponse {
  forms: GeneratedForm[];
  message: string;
}

/** @deprecated Use GenerateFormRequest */
export type GenerateForm101Request = GenerateFormRequest;
/** @deprecated Use GenerateFormResponse */
export type GenerateForm101Response = GenerateFormResponse;

export interface GenerateAllFormsResponse {
  generated: GeneratedForm[];
  /** Each form refused, with the wizard step (a `WIZARD_STEPS` key) or page that fixes it, if any */
  errors: Array<{ form_type: string; error: string; step?: string; page?: string }>;
  total_generated: number;
  total_errors: number;
}

/** A dated reference table the forms were filled from (forms step 3a1 spec §3.6) */
export interface DatedTableUsed {
  name: string;
  /** ISO date, YYYY-MM-DD */
  effective_date: string;
  /** ISO date; null when no newer table is expected */
  valid_through: string | null;
  source_url: string;
}

/** The six months the filer last confirmed, and the six months in force now */
export interface IncomePeriodNotice {
  answered_for: IncomePeriod | null;
  now: IncomePeriod;
}

/** What GET /api/forms/packet/ returns: the forms that apply to this filer, in filing order */
export interface FormPacketResponse {
  session: number;
  form_types: FormType[];
  tables: DatedTableUsed[];
  income_period?: IncomePeriodNotice;
  /** Form 101 line 8: the filer's answer, null until they choose (forms step 3f §7) */
  payment_choice?: PaymentChoice | null;
  /** The means test's result; null for a row saved before 3h1 (`family_size` may still be set) */
  outcome?: MeansOutcome | null;
  family_size?: number | null;
  tables_gap?: string | null;
  /** "debts" while the result waits on an answer on the Amounts Owed step (4d-R27) */
  open_on?: 'debts' | null;
  /** When the secured-debt answers were last changed, and today; null before they were */
  means_debts_answered?: MeansDebtsAnswered | null;
  guide?: GuideFacts;
}

/** What `api.forms.packet` returns */
export interface Packet {
  form_types: FormType[];
  tables: DatedTableUsed[];
  income_period: IncomePeriodNotice | null;
  payment_choice: PaymentChoice | null;
  outcome: MeansOutcome | null;
  family_size: number | null;
  tables_gap: string | null;
  open_on: 'debts' | null;
  means_debts_answered: MeansDebtsAnswered | null;
  guide?: GuideFacts;
}

export interface SessionSummaryResponse {
  session: IntakeSession;
  progress: {
    current_step: number;
    status: string;
    completion_percentage: number;
  };
  means_test?: {
    outcome: MeansOutcome | null;
  };
  forms: {
    generated_count: number;
    forms: Array<{ form_type: string; status: string }>;
  };
}

// ============================================================================
// Authentication
// ============================================================================

export interface LoginRequest {
  username: string;
  password: string;
}

export interface LoginResponse {
  access: string;
  refresh: string;
}

export interface DemoLoginResponse extends LoginResponse {
  session_id?: number;
}

export interface RegisterRequest {
  email: string;
  username: string;
  password: string;
  agreed_to_upl_disclaimer: boolean;
  agreed_to_terms: boolean;
}

export interface RegisterResponse {
  id: number;
  email: string;
  username: string;
}

export interface UserProfile {
  id: number;
  email: string;
  username: string;
  agreed_to_upl_disclaimer: boolean;
  upl_disclaimer_agreed_at: string | null;
  created_at: string;
}

// ============================================================================
// API Error Response
// ============================================================================

/** One thing Complete found missing, with the wizard step (a `WIZARD_STEPS` key) that fixes it */
export interface CompletionError {
  step: string;
  message: string;
}

/**
 * One thing the server finds missing from an intake: the step (a `WIZARD_STEPS` key) that fixes
 * it, and whether Complete refuses it (`gate`) or lets it through (`detail`): a missing answer
 * prints its box blank; a text over its character cap, or one its box can't take, is listed too
 * long, and Generate refuses that form only while the box can't take it
 */
export interface CompletionGap {
  message: string;
  step: string;
  kind: 'gate' | 'detail';
  /** The forms a detail concerns, whose box prints blank or refuses the answer; [] for a gate (4b-R12) */
  forms: string[];
}

/** GET /api/intake/sessions/{id}/gaps/ */
export interface GapsResponse {
  gaps: CompletionGap[];
}

export interface APIError {
  error: string;
  message: string;
  details?: Record<string, unknown>;
  /** Complete's refusal: each thing missing, in wizard order */
  errors?: CompletionError[];
  /** The wizard step key that fixes a refusal, when one does */
  step?: string;
  /** The page (a route) that fixes a refusal, when one does */
  page?: string;
}
