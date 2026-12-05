/**
 * Persona fixture data for E2E tests.
 *
 * Mirrors the backend seed_demo_data command but in TypeScript.
 * Each persona exercises a distinct eligibility path through ILND.
 */

// Unique per test run so registration never collides with a previous run's
// users when the database persists (local dev). CI databases are fresh.
const RUN_ID = Date.now().toString(36);

export interface PersonaDebtor {
  first_name: string;
  last_name: string;
  middle_name: string;
  ssn: string;
  date_of_birth: string; // YYYY-MM-DD for input fields
  phone: string;
  email: string;
  street_address: string;
  city: string;
  state: string;
  zip_code: string;
  // One of the 18 counties step 1 lists
  county: string;
}

/** The Income step's ten boxes, named as the backend stores them (INCOME_FIELDS in types/api.ts) */
export type IncomeSourceKey =
  | 'monthly_gross_wages'
  | 'monthly_overtime'
  | 'monthly_tips'
  | 'monthly_interest_and_dividends'
  | 'monthly_pension'
  | 'monthly_social_security'
  | 'monthly_unemployment'
  | 'monthly_child_support'
  | 'monthly_alimony'
  | 'monthly_other_income';

/** The four answers to Form 122A-1 line 1 on the Income step (MaritalStatus in types/api.ts) */
export type MaritalStatus =
  | 'not_married'
  | 'married_spouse_filing'
  | 'married_together'
  | 'married_separately';

/** One person on the Income step's household list, every question answered */
export interface PersonaMember {
  relationship: string;
  age: number;
  lives_with_you: boolean;
  claimed_or_supported: boolean;
  // On the spouse's row only
  spouse_is_dependent?: boolean;
}

export interface PersonaIncome {
  marital_status: MaritalStatus;
  // Everyone in the persona's home or supported by them; [] answers "No one else"
  members: PersonaMember[];
  // Each amount the persona types, in its own box. A source left out stays blank.
  sources: Partial<Record<IncomeSourceKey, number>>;
  // The spouse's ten, typed only by a persona living with their spouse
  spouse_sources?: Record<IncomeSourceKey, number>;
  // The persona's businesses and rental properties; [] presses "I have no business or rental income."
  business: PersonaEntry[];
  // The spouse's, typed only by a persona living with their spouse
  spouse_business?: PersonaEntry[];
  // "Is your income now different from that average?" Every persona answers no: none has current
  // figures to type.
  now_different: 'yes' | 'no';
  spouse_now_different?: 'yes' | 'no';
  // Schedule I line 8f, other government assistance
  assistance: PersonaAssistance;
  spouse_assistance?: PersonaAssistance;
  // Schedule I line 1 (employment) and lines 11 and 13, answered on the Income step
  schedule_i: PersonaScheduleI;
}

/** One person's Schedule I line 1; an employer-less persona (Andrés, self-employed) leaves it out */
export interface PersonaEmployment {
  status: 'employed' | 'not_employed';
  occupation: string;
  employer_name?: string;
  employer_street?: string;
  employer_city?: string;
  employer_state?: string;
  employer_zip?: string;
  time_employed?: string;
}

export interface PersonaScheduleI {
  you: PersonaEmployment;
  // The spouse's, only for a persona living with their spouse
  spouse?: PersonaEmployment;
  line_11: 'yes' | 'no';
  line_13: 'yes' | 'no';
}

/** One person's answer to Schedule I 8f, with cash and non-cash help kept apart */
export interface PersonaAssistance {
  answer: 'yes' | 'no';
  cash_kind?: string;
  cash_amount?: number;
  noncash_kind?: string;
  noncash_value?: number;
}

/** One business or rental property on the Income step's list, in six-month averages */
export interface PersonaEntry {
  kind: 'business' | 'rental';
  description: string;
  gross: number;
  expenses: number;
}

/** The boxes a Schedule A/B row can hold, named as the backend's `details` keys */
export interface PersonaAssetDetails {
  street?: string;
  city?: string;
  state?: string;
  zip?: string;
  county?: string;
  property_kinds?: string[];
  nature?: string;
  make?: string;
  model?: string;
  year?: string;
  mileage?: string;
  other_info?: string;
  who?: 'only_you' | 'with_someone';
  kind?: string;
  beneficiary?: string;
  // Line 1 and line 4 rows: "Do you live here?"
  lives_here?: 'yes' | 'no';
}

/** One Schedule A/B row, as seed_demo_data writes it: its line, its words and its figures */
export interface PersonaAsset {
  ab_line: string;
  /** The line's one text box, where it has one */
  description?: string;
  details?: PersonaAssetDetails;
  /** Typed as given: a $0 is typed as 0, never skipped */
  current_value: number;
  entire_value?: number;
}

/** A line 3 row, as seed_demo_data's `_car`: the two values, the make and model, and who */
function car(
  value: number,
  entire: number,
  make: string,
  model: string,
  year: string,
  mileage: string,
  more: PersonaAssetDetails = {}
): PersonaAsset {
  return {
    ab_line: '3',
    details: { make, model, year, mileage, who: 'only_you', ...more },
    current_value: value,
    entire_value: entire,
  };
}

/** A synthetic address as the claims steps ask it; `outside_us` is ticked, never assumed */
export interface PersonaAddress {
  street_address: string;
  street_2?: string;
  city: string;
  state: string;
  zip_code: string;
  outside_us?: boolean;
}

export interface PersonaNoticeParty extends PersonaAddress {
  name: string;
  last_4: string;
}

export type ClaimStatusTick = 'contingent' | 'unliquidated' | 'disputed';
export type LienKind = 'agreement' | 'statutory' | 'judgment' | 'other';

/** What a secured debt asks: its property, by A/B position and by the picker's words, and its lien */
export interface PersonaSecured {
  /** The A/B row's place in the walk, as seed_demo_data's `link`: line "3", second row is "3.2" */
  position: string;
  /** A substring of the picker's option text for that row (its make and model, or its street) */
  pick: string;
  lien: LienKind[];
  home_payment_line?: 'first' | 'additional';
  collateral_who?: 'only_you' | 'with_someone';
}

export interface PersonaContract {
  counterparty_name: string;
  contract_type: 'lease' | 'contract' | 'other';
  description: string;
  address: PersonaAddress;
  lease_kind?: 'residential' | 'vehicle' | 'other_personal_property' | 'other';
  /** A vehicle lease's A/B row: its position and a substring of the picker's option text */
  vehicle?: { position: string; pick: string };
  monthly_payment?: number;
  owes_now: 'yes' | 'no';
}

/** A Form 108 Part 1 choice on Your Plans (4e, E5): the row is found by its creditor's name */
export interface PersonaIntention {
  creditor: string;
  intention: 'surrender' | 'retain_redeem' | 'retain_reaffirm' | 'retain_explain';
  /** The filer's own words, typed under "Retain the property and [explain]:" */
  explain?: string;
}

/** A Form 108 Part 2 answer on Your Plans: the lease is found by its lessor's name */
export interface PersonaLeasePlan {
  lessor: string;
  assumed: 'yes' | 'no';
}

/**
 * Step 10, The last few years, part 1 (Form 107 lines 2 and 4-12), the persona's own answers for
 * the demo (R-32): line 4 Yes with one kind of income, its monthly figure typed for the months so
 * far, last year and the year before; line 6 Yes with one row a creditor paid in the last 90 days
 * (found on Amounts Owed by name, three monthly payments), or No with none; every other line No
 */
export interface PersonaLastFewYears1 {
  l4: { kind: 'wages' | 'business'; monthly: number };
  l6: { creditor: string; tick: 'mortgage' | 'car' | 'credit_card'; payment: number }[];
}

/**
 * Step 11, The last few years, part 2 (Form 107 lines 13-28), the persona's own answers for the
 * demo (G1): every line No but line 16, Yes with the one credit counseling fee row when
 * `counselingFeePaid` (a persona whose course fee was waived answers No), and line 27, Yes with
 * one business for a persona who has one. The payment's date is never stored here (CODE-11): the
 * walk types three weeks before the fill date in Chicago.
 */
export interface PersonaLastFewYears2 {
  counselingFeePaid: boolean;
  business: {
    name: string;
    street: string;
    city: string;
    state: string;
    zip: string;
    nature: string;
  } | null;
}

/** Form 107 line 16's one row under `counselingFeePaid`, as the seed stores it (PF-46) */
export const LINE_16_COUNSELING_FEE = {
  name: 'Demo Credit Counseling',
  street: '900 Demo Blvd',
  city: 'Chicago',
  state: 'IL',
  zip: '60601',
  email: 'www.democreditcounseling.example',
  description: 'Credit counseling course fee',
  amount: '25',
};

export interface PersonaCodebtor {
  name: string;
  relationship?: string;
  address: PersonaAddress;
  /** The names the row shares: the creditor of a debt or the other party of a contract */
  links: string[];
}

/** The answers asked on steps 6-8 beside the rows (R16), as the seed's `claims` */
export interface PersonaClaimAnswers {
  contracts_answer: 'yes' | 'no';
  codebtors_answer: 'yes' | 'no';
  community_lived: 'yes' | 'no';
}

/** A synthetic address, one short call per debt */
export function addr(
  street_address: string,
  city: string,
  state: string,
  zip_code: string,
  street_2?: string
): PersonaAddress {
  return street_2 === undefined
    ? { street_address, city, state, zip_code }
    : { street_address, street_2, city, state, zip_code };
}

export interface PersonaDebt {
  creditor_name: string;
  debt_type: string;
  amount_owed: number;
  monthly_payment: number;
  is_in_collections: boolean;
  // Required by the Debts step when debt_type is secured (auto_loan, mortgage)
  collateral_description?: string;
  address: PersonaAddress;
  account_last_4?: string;
  date_incurred?: string;
  // [] ticks "None of these"
  claim_status: ClaimStatusTick[];
  // Unsecured rows only
  offset_answer?: 'yes' | 'no';
  // Unsecured rows only; "no" when absent
  priority_answer?: 'domestic_support' | 'taxes' | 'intoxicated' | 'other' | 'no' | 'not_sure';
  // Under one of the four kinds only: the Other words and the three figures
  priority_other?: string;
  priority_amount?: number;
  nonpriority_amount?: number;
  past_due_amount?: number;
  notice_parties: PersonaNoticeParty[];
  secured?: PersonaSecured;
}

/** The eight payroll deductions of Schedule I lines 5a-5h (DEDUCTION_FIELDS in types/api.ts) */
export type DeductionField =
  | 'payroll_tax'
  | 'payroll_mandatory_retirement'
  | 'payroll_voluntary_retirement'
  | 'payroll_retirement_loan'
  | 'payroll_insurance'
  | 'payroll_support'
  | 'payroll_union_dues'
  | 'payroll_other';

/**
 * Form 101's asked answers (forms step 4b), as the wizard's controls name them (each `name` is the
 * PetitionAnswers key). Every persona answers No to every step 1 gate but line 12, files where
 * they lived and owns no hazardous property. Andrés alone answers line 12 (sole proprietor) Yes,
 * with his business block; `rents_residence` follows the persona's contracts. Both as
 * seed_demo_data's `_petition` has it.
 */
export interface PersonaPetition {
  other_names_answer: 'no';
  itin_answer: 'no';
  other_ssn_answer: 'no';
  mailing_answer: 'no';
  venue_choice: 'lived_here';
  prior_bankruptcy_answer: 'no';
  pending_case_answer: 'no';
  sole_proprietor_answer: 'yes' | 'no';
  // Form 101 line 12, typed only under a Yes
  business?: { name: string; address: PersonaAddress; kind: 'none' };
  hazard_answer: 'no';
  rents_residence: 'yes' | 'no';
  // Asked only under a rent Yes
  eviction_judgment?: 'yes' | 'no';
  // Under an eviction Yes (Form 101A): the lease to copy the landlord from (an option's label),
  // then the landlord's name typed over the copy
  landlord_pick?: string;
  landlord_name?: string;
  // Amounts Owed (4d): Form 101 line 16 and Form 122A-1Supp's two military questions
  debt_nature: 'consumer' | 'business' | 'neither';
  disabled_veteran: 'yes' | 'no';
  reservist: 'yes' | 'no';
}

/**
 * A persona's Form 101 answers on every step that asks them: step 1's seven gates No (a persona
 * with a business sets line 12's Yes and its block over these), the venue "lived here", the
 * Assets step's hazard No, Amounts Owed's line 16 consumer with both military questions No (D18),
 * and Contracts & Leases' rent answer (an eviction No under a rent Yes)
 */
function gates(rents_residence: 'yes' | 'no'): PersonaPetition {
  return {
    other_names_answer: 'no',
    itin_answer: 'no',
    other_ssn_answer: 'no',
    mailing_answer: 'no',
    venue_choice: 'lived_here',
    prior_bankruptcy_answer: 'no',
    pending_case_answer: 'no',
    sole_proprietor_answer: 'no',
    hazard_answer: 'no',
    debt_nature: 'consumer',
    disabled_veteran: 'no',
    reservist: 'no',
    rents_residence,
    ...(rents_residence === 'yes' ? { eviction_judgment: 'no' as const } : {}),
  };
}

/**
 * Review's Form 101 answers (4i-i), each control named by its key: line 15's credit counseling
 * (the form's four choices, or the app's own not_yet), page 8's two awareness questions and the
 * paid preparer, with the preparer's name typed only under its Yes
 */
export interface PersonaReview {
  credit_counseling: 'certificate' | 'no_certificate' | 'exigent' | 'not_required' | 'not_yet';
  aware_consequences: 'yes' | 'no';
  aware_fraud: 'yes' | 'no';
  paid_preparer: 'yes' | 'no';
  preparer_name?: string;
}

// Line 15's certificate was received about three weeks before the fill date (I7); no key stores
// that date, since line 15 has no date box (R-43).
export const REVIEW_ANSWERS: PersonaReview = {
  // DRAFT: counsel C-40
  credit_counseling: 'certificate',
  // DRAFT: counsel C-40
  aware_consequences: 'yes',
  // DRAFT: counsel C-40
  aware_fraud: 'yes',
  // DRAFT: counsel C-43 (DIG-590), production-blocking
  paid_preparer: 'no',
};

export interface PersonaData {
  username: string;
  password: string;
  debtor: PersonaDebtor;
  income: PersonaIncome;
  // The Take-home pay step: each deduction typed, a box left out stays blank
  deductions: Partial<Record<DeductionField, number>>;
  // The spouse's, typed only by a persona living with their spouse
  spouse_deductions?: Partial<Record<DeductionField, number>>;
  expenses: Record<string, number>;
  // Schedule J line 3, answered on the Expenses step
  expenses_include_others: 'yes' | 'no';
  // Schedule J line 24, answered on the Expenses step
  schedule_j_line_24: 'yes' | 'no';
  // The Specify boxes beside lines 6d, 15d, 16, 19 and 21, typed only by a persona who has something to say
  expense_texts?: Partial<
    Record<
      | 'utilities_specify'
      | 'insurance_specify'
      | 'taxes_specify'
      | 'support_others_specify'
      | 'other_expenses_specify',
      string
    >
  >;
  assets: PersonaAsset[];
  /** Gate lines answered Yes: Part 5's lines show only under 37's Yes (Part 6's under 46's) */
  asset_gates?: string[];
  debts: PersonaDebt[];
  contracts: PersonaContract[];
  codebtors: PersonaCodebtor[];
  claim_answers: PersonaClaimAnswers;
  /** Your Plans (Form 108): each secured debt's choice and each lease of personal property's
   * answer, both lists empty when Form 108 doesn't apply */
  plans: { secured: PersonaIntention[]; leases: PersonaLeasePlan[] };
  lastFewYears1: PersonaLastFewYears1;
  lastFewYears2: PersonaLastFewYears2;
  petition: PersonaPetition;
  filing_fee: PersonaFilingFee;
  exemptions: PersonaExemptions;
  /** Review's Form 101 answers, step 12 */
  review: PersonaReview;
  /** Form 122A-2's answers, given only by a persona above the median */
  means_test?: PersonaMeansTest;
  expected: { passes_means_test: boolean };
}

/** Form 101 line 8, answered on the filing-fee page */
export type PaymentChoice = 'pay_in_full' | 'installments' | 'waiver';

/** 103B lines 4, 5, 7, 9 and 17-19, answered under the waiver. Every persona answers No to each yes/no. */
export interface PersonaWaiverAnswers {
  income_change_answer: 'no';
  installments_explanation: string;
  others_covered_answer: 'no';
  expense_change_answer: 'no';
  paid_anyone_answer: 'no';
  promised_to_pay_answer: 'no';
  someone_paid_answer: 'no';
}

/** One Form 103A payment: `on` is 'with_petition' (payment 1 only) or the days after the fill date */
export type PersonaInstallment = { amount: string; on: 'with_petition' | number };

/** What a persona answers on the filing-fee page (3f spec §10) */
export interface PersonaFilingFee {
  payment_choice: PaymentChoice;
  waiver?: PersonaWaiverAnswers;
  /** Form 103A's payments, typed under "installments" */
  schedule?: PersonaInstallment[];
}

/** One Schedule C claim, as the exemptions page shows it: an option's text, never a key */
export interface PersonaExemptionClaim {
  /** The property option, `<name> (line <label>)` */
  property: string;
  /** The law option: its citation */
  law: string;
  amount: number | 'fair_market_value';
  /** The shorter description, typed only for a name that doesn't fit Schedule C's box */
  short?: string;
}

/** What a persona answers on the exemptions page (3g1 spec §5.4) */
export interface PersonaExemptions {
  line_1: 'state_and_federal';
  line_3: 'no';
  /** Form 101 line 17's estimate, answered last */
  funds_available: 'yes' | 'no';
  claims: PersonaExemptionClaim[];
}

/** The lines of Form 122A-2 the page asks by amount or opt-in (line 24 is not asked) */
export type MeansAskedLine =
  | '15'
  | '16'
  | '17'
  | '18'
  | '19'
  | '20'
  | '21'
  | '22'
  | '23'
  | '25'
  | '26'
  | '27'
  | '28'
  | '29'
  | '30'
  | '31';

/** What a persona answers on the Form 122A-2 page (3h2 spec §8) */
export interface PersonaMeansTest {
  // The next four are asked only of a filer married and living together
  line_3?: 'yes' | 'no';
  line_3_rows?: { purpose: string; amount: string }[];
  spouse_vehicles?: 'yes' | 'no';
  spouse_loans?: 'yes' | 'no';
  vehicles: { name: string; claimed: 'yes' | 'no' }[];
  debts: { creditor: string; payments_left: string; changes: 'yes' | 'no' }[];
  /** Line 15's answer is opt_ins['15'], answered only while a vehicle is claimed */
  opt_ins: Partial<Record<MeansAskedLine, { answer: 'yes' | 'no'; amount?: string }>>;
  amounts: Partial<Record<MeansAskedLine, string>>;
  line_25: { answer: 'yes'; health: string; disability: string; hsa: string; spends: 'yes' | 'no' };
  line_34: 'yes' | 'no';
  line_36: { answer: 'yes' | 'no'; payment?: string };
  line_43: 'yes' | 'no';
}

export const MARIA: PersonaData = {
  username: `e2e_maria_${RUN_ID}`,
  password: 'TestPass-2026!',
  debtor: {
    first_name: 'Maria',
    last_name: 'Torres',
    middle_name: '',
    ssn: '900-11-1001',
    date_of_birth: '1988-06-15',
    phone: '312-555-0101',
    email: `maria.e2e+${RUN_ID}@test.dignifi.org`,
    county: 'Cook',
    street_address: '2145 W Division St Apt 3',
    city: 'Chicago',
    state: 'IL',
    zip_code: '60622',
  },
  income: {
    marital_status: 'not_married',
    members: [
      { relationship: 'son', age: 8, lives_with_you: true, claimed_or_supported: true },
      { relationship: 'daughter', age: 5, lives_with_you: true, claimed_or_supported: true },
    ],
    sources: { monthly_gross_wages: 3200, monthly_interest_and_dividends: 0 },
    business: [],
    now_different: 'no',
    assistance: { answer: 'yes', noncash_kind: 'SNAP (food stamps)', noncash_value: 350 },
    schedule_i: {
      you: {
        status: 'employed',
        occupation: 'Cashier',
        employer_name: 'Demo Pharmacy',
        employer_street: '200 Demo Ave',
        employer_city: 'Chicago',
        employer_state: 'IL',
        employer_zip: '60601',
        time_employed: '6 years',
      },
      line_11: 'no',
      line_13: 'no',
    },
  },
  deductions: {
    payroll_tax: 400,
    payroll_mandatory_retirement: 0,
    payroll_voluntary_retirement: 0,
    payroll_retirement_loan: 0,
    payroll_insurance: 0,
    payroll_support: 0,
    payroll_union_dues: 0,
    payroll_other: 0,
  },
  expenses_include_others: 'no',
  schedule_j_line_24: 'no',
  expenses: {
    rent_or_mortgage: 1100,
    electricity_heat_gas: 95,
    water_sewer_garbage: 25,
    phone_internet_cable: 60,
    utilities: 0,
    home_maintenance: 0,
    vehicle_insurance: 85,
    vehicle_maintenance: 40,
    food_and_groceries: 450,
    clothing: 60,
    medical_expenses: 75,
    childcare: 400,
    child_support_paid: 0,
    life_insurance: 120,
    health_insurance: 0,
    insurance_not_deducted: 0,
    other_expenses: 50,
    personal_care: 40,
  },
  expense_texts: {
    other_expenses_specify: 'School supplies and fees',
  },
  assets: [
    car(6500, 6500, 'Honda', 'Civic', '2015', '120000'),
    { ab_line: '6', description: 'Beds, sofa, kitchen table, dishes', current_value: 600 },
    { ab_line: '7', description: 'Old laptop, cell phone, 32-inch TV', current_value: 200 },
    { ab_line: '11', description: 'Everyday clothes and shoes', current_value: 250 },
    { ab_line: '16', current_value: 40 },
    {
      ab_line: '17',
      description: 'JPMorgan Chase',
      details: { kind: 'checking' },
      current_value: 340,
    },
    // Her insurance policy has no cash value: typed 0, not skipped
    { ab_line: '31', description: 'Millbrook Mutual Life', current_value: 0 },
  ],
  debts: [
    {
      creditor_name: 'Brightwater Card Services',
      debt_type: 'credit_card',
      amount_owed: 4200,
      monthly_payment: 85,
      is_in_collections: true,
      address: addr('1 Demo Way', 'Richmond', 'VA', '23238'),
      account_last_4: '1001',
      date_incurred: '2019–2025',
      claim_status: [],
      offset_answer: 'no',
      notice_parties: [
        {
          name: 'Lakefront Demo Recovery LLC',
          ...addr('10 Demo Ct', 'Chicago', 'IL', '60604'),
          last_4: '4004',
        },
      ],
    },
    {
      creditor_name: 'Larkfield General Hospital',
      debt_type: 'medical',
      amount_owed: 12800,
      monthly_payment: 0,
      is_in_collections: true,
      address: addr('2 Demo Plaza', 'Chicago', 'IL', '60611'),
      account_last_4: '2002',
      date_incurred: '11/2025',
      claim_status: [],
      offset_answer: 'no',
      notice_parties: [
        {
          name: 'Prairie Demo Collections Inc.',
          ...addr('20 Demo Ave', 'Oak Brook', 'IL', '60523'),
          last_4: '5005',
        },
      ],
    },
    {
      creditor_name: 'Ironbridge Card Company',
      debt_type: 'personal_loan',
      amount_owed: 3500,
      monthly_payment: 120,
      is_in_collections: false,
      address: addr('3 Demo Rd', 'Riverwoods', 'IL', '60015'),
      account_last_4: '3003',
      date_incurred: '05/2024',
      claim_status: [],
      offset_answer: 'no',
      notice_parties: [],
    },
  ],
  contracts: [
    {
      counterparty_name: 'Division Demo Properties LLC',
      contract_type: 'lease',
      description:
        'Residential lease for 2145 W Division St Apt 3, 07/01/2026–06/30/2027, $1,100 a month',
      address: addr('30 Demo St', 'Chicago', 'IL', '60622'),
      lease_kind: 'residential',
      owes_now: 'no',
    },
  ],
  codebtors: [],
  claim_answers: { contracts_answer: 'yes', codebtors_answer: 'no', community_lived: 'no' },
  // No secured debt and only a residential lease: Form 108 doesn't apply
  plans: { secured: [], leases: [] },
  lastFewYears1: { l4: { kind: 'wages', monthly: 3200 }, l6: [] },
  lastFewYears2: { counselingFeePaid: false, business: null },
  filing_fee: {
    payment_choice: 'waiver',
    waiver: {
      income_change_answer: 'no',
      installments_explanation:
        "I support two children on what I earn. After rent, food, the car and the children's costs, there is not enough left each month to pay the fee, even in parts.",
      others_covered_answer: 'no',
      expense_change_answer: 'no',
      paid_anyone_answer: 'no',
      promised_to_pay_answer: 'no',
      someone_paid_answer: 'no',
    },
  },
  petition: gates('yes'),
  exemptions: {
    line_1: 'state_and_federal',
    line_3: 'no',
    // DRAFT: counsel C-45
    funds_available: 'no',
    claims: [
      { property: 'Honda Civic 2015 (line 3.1)', law: '735 ILCS 5/12-1001(c)', amount: 3600 },
      { property: 'Honda Civic 2015 (line 3.1)', law: '735 ILCS 5/12-1001(b)', amount: 2900 },
      {
        property: 'Beds, sofa, kitchen table, dishes (line 6)',
        law: '735 ILCS 5/12-1001(b)',
        amount: 520,
      },
      {
        property: 'Old laptop, cell phone, 32-inch TV (line 7)',
        law: '735 ILCS 5/12-1001(b)',
        amount: 200,
      },
      {
        property: 'Everyday clothes and shoes (line 11)',
        law: '735 ILCS 5/12-1001(a)',
        amount: 'fair_market_value',
      },
      { property: 'Cash (line 16)', law: '735 ILCS 5/12-1001(b)', amount: 40 },
      { property: 'JPMorgan Chase (line 17.1)', law: '735 ILCS 5/12-1001(b)', amount: 340 },
    ],
  },
  review: REVIEW_ANSWERS,
  expected: { passes_means_test: true },
};

export const JAMES: PersonaData = {
  username: `e2e_james_${RUN_ID}`,
  password: 'TestPass-2026!',
  debtor: {
    first_name: 'James',
    last_name: 'Washington',
    middle_name: 'D',
    ssn: '900-22-2002',
    date_of_birth: '1975-03-22',
    phone: '312-555-0202',
    email: `james.e2e+${RUN_ID}@test.dignifi.org`,
    county: 'Cook',
    street_address: '850 N State St Apt 1204',
    city: 'Chicago',
    state: 'IL',
    zip_code: '60610',
  },
  income: {
    marital_status: 'not_married',
    members: [],
    sources: { monthly_gross_wages: 5833, monthly_interest_and_dividends: 0 },
    business: [],
    now_different: 'no',
    assistance: { answer: 'no' },
    schedule_i: {
      you: {
        status: 'employed',
        occupation: 'Maintenance technician',
        employer_name: 'Demo Hotel',
        employer_street: '300 Demo Plaza',
        employer_city: 'Chicago',
        employer_state: 'IL',
        employer_zip: '60602',
        time_employed: '9 years',
      },
      line_11: 'no',
      line_13: 'no',
    },
  },
  deductions: { payroll_tax: 1288, payroll_union_dues: 45 },
  expenses_include_others: 'no',
  schedule_j_line_24: 'no',
  expenses: {
    rent_or_mortgage: 1650,
    electricity_heat_gas: 60,
    water_sewer_garbage: 15,
    phone_internet_cable: 45,
    utilities: 0,
    home_maintenance: 0,
    vehicle_insurance: 110,
    vehicle_maintenance: 50,
    food_and_groceries: 400,
    clothing: 80,
    medical_expenses: 50,
    childcare: 0,
    child_support_paid: 0,
    life_insurance: 0,
    health_insurance: 200,
    insurance_not_deducted: 0,
    other_expenses: 100,
    home_insurance: 15,
    personal_care: 40,
    entertainment: 45,
  },
  expense_texts: {
    other_expenses_specify: 'Work boots and small tools for my job',
  },
  assets: [
    car(14000, 14000, 'Toyota', 'Camry', '2019', '78000'),
    {
      ab_line: '6',
      description: 'Bed, couch, table, kitchenware (secondhand)',
      current_value: 500,
    },
    { ab_line: '7', description: 'TV, laptop, cell phone', current_value: 400 },
    { ab_line: '11', description: 'Everyday clothes and work clothes', current_value: 300 },
    { ab_line: '16', current_value: 40 },
    {
      ab_line: '17',
      description: 'Bank of America',
      details: { kind: 'checking' },
      current_value: 1200,
    },
  ],
  debts: [
    {
      creditor_name: 'Meridale National Bank',
      debt_type: 'credit_card',
      amount_owed: 9800,
      monthly_payment: 200,
      is_in_collections: false,
      address: addr('PO Box 90222', 'Sioux Falls', 'SD', '57117'),
      account_last_4: '4402',
      date_incurred: '06/2015–2026',
      claim_status: [],
      offset_answer: 'no',
      notice_parties: [],
    },
    {
      creditor_name: 'Crestway Auto Credit',
      debt_type: 'auto_loan',
      amount_owed: 8500,
      monthly_payment: 350,
      is_in_collections: false,
      address: addr('PO Box 90122', 'Plano', 'TX', '75025'),
      account_last_4: '7702',
      date_incurred: '12/2023',
      claim_status: [],
      secured: { position: '3.1', pick: 'Camry', lien: ['agreement'] },
      notice_parties: [],
      collateral_description: '2019 Toyota Camry',
    },
  ],
  contracts: [
    {
      counterparty_name: 'Gold Coast Example Residential LLC',
      contract_type: 'lease',
      description: 'Residential lease, Apt 1204, 06/01/2026–05/31/2027, $1,650 a month',
      address: addr('850 N State St', 'Chicago', 'IL', '60610', 'c/o Management Office'),
      lease_kind: 'residential',
      owes_now: 'no',
    },
  ],
  codebtors: [],
  claim_answers: { contracts_answer: 'yes', codebtors_answer: 'no', community_lived: 'no' },
  // Form 108 (E5): James's own choice for the demo, not a recommended one
  plans: {
    secured: [{ creditor: 'Crestway Auto Credit', intention: 'retain_reaffirm' }],
    leases: [],
  },
  lastFewYears1: {
    l4: { kind: 'wages', monthly: 5833 },
    l6: [
      { creditor: 'Meridale National Bank', tick: 'credit_card', payment: 200 },
      { creditor: 'Crestway Auto Credit', tick: 'car', payment: 350 },
    ],
  },
  lastFewYears2: { counselingFeePaid: true, business: null },
  filing_fee: { payment_choice: 'pay_in_full' },
  petition: gates('yes'),
  exemptions: {
    line_1: 'state_and_federal',
    line_3: 'no',
    // DRAFT: counsel C-45
    funds_available: 'no',
    claims: [
      { property: 'Toyota Camry 2019 (line 3.1)', law: '735 ILCS 5/12-1001(c)', amount: 3600 },
      { property: 'Toyota Camry 2019 (line 3.1)', law: '735 ILCS 5/12-1001(b)', amount: 1900 },
      {
        property: 'Bed, couch, table, kitchenware (secondhand) (line 6)',
        law: '735 ILCS 5/12-1001(a)',
        amount: 'fair_market_value',
        short: 'Bed, couch, table, kitchenware',
      },
      {
        property: 'TV, laptop, cell phone (line 7)',
        law: '735 ILCS 5/12-1001(a)',
        amount: 'fair_market_value',
      },
      {
        property: 'Everyday clothes and work clothes (line 11)',
        law: '735 ILCS 5/12-1001(a)',
        amount: 'fair_market_value',
      },
      { property: 'Cash (line 16)', law: '735 ILCS 5/12-1001(b)', amount: 40 },
      { property: 'Bank of America (line 17.1)', law: '735 ILCS 5/12-1001(b)', amount: 1200 },
    ],
  },
  review: REVIEW_ANSWERS,
  expected: { passes_means_test: true },
};

export const PRIYA: PersonaData = {
  username: `e2e_priya_${RUN_ID}`,
  password: 'TestPass-2026!',
  debtor: {
    first_name: 'Priya',
    last_name: 'Sharma',
    middle_name: '',
    ssn: '900-33-3003',
    date_of_birth: '1982-11-08',
    phone: '312-555-0303',
    email: `priya.e2e+${RUN_ID}@test.dignifi.org`,
    county: 'Cook',
    street_address: '456 W Fullerton Pkwy',
    city: 'Chicago',
    state: 'IL',
    zip_code: '60614',
  },
  income: {
    marital_status: 'married_together',
    members: [
      {
        relationship: 'spouse',
        age: 45,
        lives_with_you: true,
        claimed_or_supported: true,
        spouse_is_dependent: false,
      },
      { relationship: 'daughter', age: 10, lives_with_you: true, claimed_or_supported: true },
      { relationship: 'son', age: 7, lives_with_you: true, claimed_or_supported: true },
    ],
    // $12,000 plus the spouse's $1,800 is $13,800 a month, $165,600 a year — above the
    // $137,902 HH4 median, so the annualized § 707(b) comparison fails as the persona intends.
    sources: { monthly_gross_wages: 12000, monthly_interest_and_dividends: 0 },
    business: [],
    now_different: 'no',
    assistance: { answer: 'no' },
    spouse_sources: {
      monthly_gross_wages: 1800,
      monthly_overtime: 0,
      monthly_tips: 0,
      monthly_interest_and_dividends: 0,
      monthly_pension: 0,
      monthly_social_security: 0,
      monthly_unemployment: 0,
      monthly_child_support: 0,
      monthly_alimony: 0,
      monthly_other_income: 0,
    },
    spouse_business: [],
    spouse_now_different: 'no',
    spouse_assistance: { answer: 'no' },
    schedule_i: {
      you: {
        status: 'employed',
        occupation: 'Software engineer',
        employer_name: 'Demo Software LLC',
        employer_street: '400 Demo Blvd',
        employer_city: 'Chicago',
        employer_state: 'IL',
        employer_zip: '60606',
        time_employed: '4 years',
      },
      spouse: {
        status: 'employed',
        occupation: 'Tutor',
        employer_name: 'Demo Tutoring Center',
        employer_street: '410 Demo Blvd',
        employer_city: 'Chicago',
        employer_state: 'IL',
        employer_zip: '60606',
        time_employed: '2 years',
      },
      line_11: 'no',
      line_13: 'no',
    },
  },
  deductions: { payroll_tax: 2450, payroll_voluntary_retirement: 600, payroll_insurance: 620 },
  spouse_deductions: { payroll_tax: 250 },
  expenses_include_others: 'yes',
  schedule_j_line_24: 'no',
  expenses: {
    rent_or_mortgage: 2800,
    electricity_heat_gas: 120,
    water_sewer_garbage: 40,
    phone_internet_cable: 90,
    utilities: 0,
    home_maintenance: 100,
    vehicle_insurance: 180,
    vehicle_maintenance: 60,
    food_and_groceries: 800,
    clothing: 150,
    medical_expenses: 100,
    childcare: 1200,
    child_support_paid: 0,
    life_insurance: 170,
    health_insurance: 0,
    insurance_not_deducted: 180,
    other_expenses: 200,
    home_insurance: 20,
    personal_care: 60,
    entertainment: 80,
    charitable_contributions: 50,
    taxes_not_deducted: 200,
  },
  expense_texts: {
    insurance_specify: 'Disability insurance',
    taxes_specify: 'IRS installment agreement, 2025 tax',
    other_expenses_specify: "Children's after-school activities",
  },
  assets: [
    car(20500, 20500, 'Honda', 'CR-V EX', '2021', '41000'),
    { ab_line: '6', description: 'Household goods and furniture', current_value: 2500 },
    { ab_line: '7', description: 'Family laptop, two phones, TV', current_value: 1500 },
    { ab_line: '11', description: 'Clothes', current_value: 800 },
    { ab_line: '12', description: 'Wedding and engagement rings', current_value: 1200 },
    // Both joint accounts: the whole balance is her portion
    {
      ab_line: '17',
      description: 'JPMorgan Chase',
      details: { kind: 'checking' },
      current_value: 1900,
    },
    {
      ab_line: '17',
      description: 'JPMorgan Chase',
      details: { kind: 'savings' },
      current_value: 8500,
    },
    {
      ab_line: '21',
      description: 'Vanguard',
      details: { kind: '401k' },
      current_value: 31000,
    },
    // Line 31's text box is the form's "Company name": two companies, both typed 0
    {
      ab_line: '31',
      description: 'Wrenfield Life',
      details: { beneficiary: 'Spouse' },
      current_value: 0,
    },
    { ab_line: '31', description: 'Alderbrook Assurance', current_value: 0 },
  ],
  debts: [
    {
      creditor_name: 'Silverpine Card Services',
      debt_type: 'credit_card',
      amount_owed: 22000,
      monthly_payment: 500,
      is_in_collections: false,
      address: addr('P.O. Box 9313', 'El Paso', 'TX', '79998'),
      account_last_4: '3313',
      date_incurred: '2024–2025',
      claim_status: [],
      offset_answer: 'no',
      notice_parties: [],
    },
    {
      creditor_name: 'Westhaven University Medical Center',
      debt_type: 'medical',
      amount_owed: 35000,
      monthly_payment: 0,
      is_in_collections: true,
      address: addr('1653 W Congress Pkwy', 'Chicago', 'IL', '60612'),
      account_last_4: '3323',
      date_incurred: '02/2025',
      claim_status: [],
      offset_answer: 'no',
      notice_parties: [
        {
          name: 'Lakeshore Medical Recovery LLC',
          ...addr('P.O. Box 9333', 'Chicago', 'IL', '60690'),
          last_4: '7310',
        },
      ],
    },
    {
      creditor_name: 'Kestrel Auto Finance',
      debt_type: 'auto_loan',
      amount_owed: 14900,
      monthly_payment: 450,
      is_in_collections: false,
      collateral_description: '2021 Honda CR-V EX',
      address: addr('P.O. Box 9303', 'Torrance', 'CA', '90503'),
      account_last_4: '3303',
      date_incurred: '11/2023',
      claim_status: [],
      secured: { position: '3.1', pick: 'CR-V', lien: ['agreement'] },
      notice_parties: [],
    },
    {
      creditor_name: 'Internal Revenue Service',
      debt_type: 'other',
      amount_owed: 3000,
      monthly_payment: 200,
      is_in_collections: false,
      address: addr(
        'Centralized Insolvency Operation',
        'Philadelphia',
        'PA',
        '19101-7346',
        'P.O. Box 7346'
      ),
      account_last_4: '0003',
      date_incurred: 'tax year 2025',
      claim_status: [],
      offset_answer: 'no',
      priority_answer: 'taxes',
      priority_amount: 3000,
      past_due_amount: 3000,
      notice_parties: [],
    },
  ],
  contracts: [
    {
      counterparty_name: 'Fullerton Parkway Apartments LLC',
      contract_type: 'lease',
      description: 'Residential lease, 456 W Fullerton Pkwy, to 07/31/2027, $2,800 a month',
      address: addr('456 W Fullerton Pkwy', 'Chicago', 'IL', '60614', 'Management Office'),
      lease_kind: 'residential',
      owes_now: 'no',
    },
  ],
  codebtors: [
    {
      name: 'Rohan Sharma',
      relationship: 'spouse',
      address: addr('456 W Fullerton Pkwy', 'Chicago', 'IL', '60614'),
      links: ['Westhaven University Medical Center'],
    },
  ],
  claim_answers: { contracts_answer: 'yes', codebtors_answer: 'yes', community_lived: 'no' },
  // Form 108 (E5): Priya's own choice for the demo, not a recommended one
  plans: {
    secured: [{ creditor: 'Kestrel Auto Finance', intention: 'retain_redeem' }],
    leases: [],
  },
  lastFewYears1: {
    l4: { kind: 'wages', monthly: 12000 },
    l6: [
      { creditor: 'Kestrel Auto Finance', tick: 'car', payment: 450 },
      { creditor: 'Silverpine Card Services', tick: 'credit_card', payment: 500 },
    ],
  },
  lastFewYears2: { counselingFeePaid: true, business: null },
  filing_fee: { payment_choice: 'pay_in_full' },
  petition: gates('yes'),
  exemptions: {
    line_1: 'state_and_federal',
    line_3: 'no',
    // DRAFT: counsel C-45
    funds_available: 'no',
    claims: [
      {
        property: 'Honda CR-V EX 2021 (line 3.1)',
        law: '735 ILCS 5/12-1001(c)',
        amount: 'fair_market_value',
      },
      { property: 'Clothes (line 11)', law: '735 ILCS 5/12-1001(a)', amount: 'fair_market_value' },
      { property: 'JPMorgan Chase (line 17.1)', law: '735 ILCS 5/12-1001(b)', amount: 1900 },
      { property: 'JPMorgan Chase (line 17.3)', law: '735 ILCS 5/12-1001(b)', amount: 2100 },
      { property: 'Vanguard (line 21)', law: '735 ILCS 5/12-1006', amount: 'fair_market_value' },
    ],
  },
  // The same answers the seed writes for her
  means_test: {
    line_3: 'yes',
    line_3_rows: [{ purpose: 'His payroll taxes withheld from his pay', amount: '250.00' }],
    spouse_vehicles: 'no',
    spouse_loans: 'no',
    vehicles: [{ name: 'Honda CR-V EX 2021', claimed: 'yes' }],
    debts: [{ creditor: 'Kestrel Auto Finance', payments_left: '37', changes: 'no' }],
    opt_ins: {
      '15': { answer: 'no' },
      '22': { answer: 'no' },
      '26': { answer: 'no' },
      '27': { answer: 'no' },
      '28': { answer: 'no' },
      '29': { answer: 'no' },
      '30': { answer: 'no' },
      '31': { answer: 'yes', amount: '50.00' },
    },
    amounts: {
      '16': '2300.00',
      '17': '0.00',
      '18': '120.00',
      '19': '0.00',
      '20': '0.00',
      '21': '1200.00',
      '23': '0.00',
    },
    line_25: { answer: 'yes', health: '620.00', disability: '180.00', hsa: '0.00', spends: 'yes' },
    line_34: 'no',
    line_36: { answer: 'yes', payment: '1400.00' },
    line_43: 'no',
  },
  review: REVIEW_ANSWERS,
  expected: { passes_means_test: false },
};

export const DESHAWN: PersonaData = {
  username: `e2e_deshawn_${RUN_ID}`,
  password: 'TestPass-2026!',
  debtor: {
    first_name: 'DeShawn',
    last_name: 'Mitchell',
    middle_name: 'R',
    ssn: '900-44-4004',
    date_of_birth: '1980-09-03',
    phone: '312-555-0404',
    email: `deshawn.e2e+${RUN_ID}@test.dignifi.org`,
    county: 'Cook',
    street_address: '7823 S Sangamon St',
    city: 'Chicago',
    state: 'IL',
    zip_code: '60620',
  },
  income: {
    marital_status: 'married_together',
    members: [
      {
        relationship: 'spouse',
        age: 44,
        lives_with_you: true,
        claimed_or_supported: true,
        spouse_is_dependent: false,
      },
    ],
    sources: { monthly_gross_wages: 3500, monthly_interest_and_dividends: 0 },
    business: [],
    now_different: 'no',
    assistance: { answer: 'no' },
    spouse_sources: {
      monthly_gross_wages: 1000,
      monthly_overtime: 0,
      monthly_tips: 0,
      monthly_interest_and_dividends: 0,
      monthly_pension: 0,
      monthly_social_security: 0,
      monthly_unemployment: 0,
      monthly_child_support: 0,
      monthly_alimony: 0,
      monthly_other_income: 0,
    },
    spouse_business: [],
    spouse_now_different: 'no',
    spouse_assistance: { answer: 'no' },
    schedule_i: {
      you: {
        status: 'employed',
        occupation: 'Warehouse supervisor',
        employer_name: 'Demo Logistics',
        employer_street: '500 Demo Rd',
        employer_city: 'Chicago',
        employer_state: 'IL',
        employer_zip: '60609',
        time_employed: '11 years',
      },
      spouse: {
        status: 'employed',
        occupation: 'Grocery clerk',
        employer_name: 'Demo Grocery',
        employer_street: '510 Demo Rd',
        employer_city: 'Chicago',
        employer_state: 'IL',
        employer_zip: '60609',
        time_employed: '3 years',
      },
      line_11: 'no',
      line_13: 'no',
    },
  },
  deductions: { payroll_tax: 450 },
  spouse_deductions: { payroll_tax: 115 },
  expenses_include_others: 'yes',
  schedule_j_line_24: 'no',
  expenses: {
    rent_or_mortgage: 0,
    electricity_heat_gas: 95,
    water_sewer_garbage: 30,
    phone_internet_cable: 55,
    utilities: 20,
    home_maintenance: 100,
    vehicle_insurance: 95,
    vehicle_maintenance: 50,
    food_and_groceries: 350,
    clothing: 50,
    medical_expenses: 60,
    childcare: 0,
    child_support_paid: 0,
    life_insurance: 0,
    health_insurance: 150,
    insurance_not_deducted: 0,
    other_expenses: 40,
    personal_care: 40,
    entertainment: 25,
    charitable_contributions: 50,
  },
  expense_texts: {
    utilities_specify: 'Septic tank pumping',
    other_expenses_specify: 'Printer ink, paper and postage',
  },
  assets: [
    {
      ab_line: '1',
      details: {
        street: '7823 S Sangamon St',
        city: 'Chicago',
        state: 'IL',
        zip: '60620',
        county: 'Cook',
        property_kinds: ['single_family'],
        who: 'only_you',
        nature: 'Fee simple',
        lives_here: 'yes',
      },
      current_value: 180000,
      entire_value: 180000,
    },
    car(8000, 8000, 'Ford', 'F-150', '2012', '168000'),
    { ab_line: '6', description: 'Furniture, appliances and beds', current_value: 1500 },
    { ab_line: '7', description: 'TV, laptop and phone', current_value: 400 },
    { ab_line: '11', description: 'Everyday clothes and work boots', current_value: 300 },
    { ab_line: '12', description: 'Wedding band and watch', current_value: 600 },
    { ab_line: '16', current_value: 60 },
    {
      ab_line: '17',
      description: 'PNC Bank',
      details: { kind: 'checking' },
      current_value: 640,
    },
    {
      ab_line: '21',
      description: 'Fidelity',
      details: { kind: '401k' },
      current_value: 12000,
    },
  ],
  debts: [
    {
      creditor_name: 'Harrowgate Home Loans',
      debt_type: 'mortgage',
      amount_owed: 160000,
      monthly_payment: 1200,
      is_in_collections: false,
      address: addr('PO Box 4401', 'Chicago', 'IL', '60680'),
      account_last_4: '0441',
      date_incurred: '2019',
      claim_status: [],
      secured: {
        position: '1.1',
        pick: 'Sangamon',
        lien: ['agreement'],
        home_payment_line: 'first',
      },
      notice_parties: [],
      collateral_description: 'Single-family home, 7823 S Sangamon St',
    },
    {
      creditor_name: 'Tallgrass Credit Management',
      debt_type: 'credit_card',
      amount_owed: 6700,
      monthly_payment: 0,
      is_in_collections: true,
      address: addr('PO Box 4402', 'Chicago', 'IL', '60680'),
      account_last_4: '0442',
      date_incurred: '2017–2025',
      claim_status: [],
      offset_answer: 'no',
      notice_parties: [],
    },
    {
      creditor_name: 'Lakeline Electric',
      debt_type: 'utility',
      amount_owed: 800,
      monthly_payment: 0,
      is_in_collections: true,
      address: addr('PO Box 4403', 'Chicago', 'IL', '60680'),
      account_last_4: '0443',
      date_incurred: '2025',
      claim_status: [],
      offset_answer: 'no',
      notice_parties: [
        {
          name: 'Demo Recovery Services',
          ...addr('PO Box 4405', 'Chicago', 'IL', '60680'),
          last_4: '7443',
        },
      ],
    },
    {
      creditor_name: 'Southmoor Health',
      debt_type: 'medical',
      amount_owed: 4200,
      monthly_payment: 0,
      is_in_collections: true,
      address: addr('PO Box 4404', 'Chicago', 'IL', '60680'),
      account_last_4: '0444',
      date_incurred: '2025',
      claim_status: [],
      offset_answer: 'no',
      notice_parties: [
        {
          name: 'Demo Medical Collections',
          ...addr('PO Box 4406', 'Chicago', 'IL', '60680'),
          last_4: '7444',
        },
      ],
    },
  ],
  contracts: [],
  codebtors: [],
  claim_answers: { contracts_answer: 'no', codebtors_answer: 'no', community_lived: 'no' },
  // Form 108 (E5, 4e-R18): DeShawn's own choice and words for the demo, not a recommended one
  plans: {
    secured: [
      {
        creditor: 'Harrowgate Home Loans',
        intention: 'retain_explain',
        explain: 'I am current on the mortgage and will keep paying as agreed',
      },
    ],
    leases: [],
  },
  // Line 4 is his Income step wages (4f-ii-R5)
  lastFewYears1: {
    l4: { kind: 'wages', monthly: 3500 },
    l6: [{ creditor: 'Harrowgate Home Loans', tick: 'mortgage', payment: 1200 }],
  },
  lastFewYears2: { counselingFeePaid: true, business: null },
  filing_fee: {
    payment_choice: 'installments',
    schedule: [
      { amount: '84.50', on: 14 },
      { amount: '84.50', on: 28 },
      { amount: '84.50', on: 42 },
      { amount: '84.50', on: 56 },
    ],
  },
  petition: gates('no'),
  exemptions: {
    line_1: 'state_and_federal',
    line_3: 'no',
    // DRAFT: counsel C-45
    funds_available: 'no',
    claims: [
      { property: '7823 S Sangamon St (line 1.1)', law: '735 ILCS 5/12-901', amount: 20000 },
      { property: 'Ford F-150 2012 (line 3.1)', law: '735 ILCS 5/12-1001(c)', amount: 3600 },
      { property: 'Ford F-150 2012 (line 3.1)', law: '735 ILCS 5/12-1001(b)', amount: 4000 },
      {
        property: 'Everyday clothes and work boots (line 11)',
        law: '735 ILCS 5/12-1001(a)',
        amount: 'fair_market_value',
      },
      { property: 'Fidelity (line 21)', law: '735 ILCS 5/12-1006', amount: 'fair_market_value' },
    ],
  },
  review: REVIEW_ANSWERS,
  expected: { passes_means_test: true },
};

export const SARAH: PersonaData = {
  username: `e2e_sarah_${RUN_ID}`,
  password: 'TestPass-2026!',
  debtor: {
    first_name: 'Sarah',
    last_name: 'Chen',
    middle_name: '',
    ssn: '900-55-5005',
    date_of_birth: '1995-01-20',
    phone: '312-555-0505',
    email: `sarah.e2e+${RUN_ID}@test.dignifi.org`,
    county: 'Cook',
    street_address: '1520 N Damen Ave Apt 2F',
    city: 'Chicago',
    state: 'IL',
    zip_code: '60622',
  },
  income: {
    marital_status: 'not_married',
    members: [
      { relationship: 'roommate', age: 29, lives_with_you: true, claimed_or_supported: false },
    ],
    sources: { monthly_gross_wages: 2000, monthly_interest_and_dividends: 0 },
    business: [],
    now_different: 'no',
    assistance: { answer: 'no' },
    schedule_i: {
      you: {
        status: 'employed',
        occupation: 'Bookstore clerk',
        employer_name: 'Demo Books',
        employer_street: '600 Demo St',
        employer_city: 'Chicago',
        employer_state: 'IL',
        employer_zip: '60622',
        time_employed: '1 year',
      },
      line_11: 'no',
      line_13: 'no',
    },
  },
  deductions: { payroll_tax: 250 },
  expenses_include_others: 'no',
  schedule_j_line_24: 'no',
  expenses: {
    rent_or_mortgage: 850,
    electricity_heat_gas: 45,
    water_sewer_garbage: 0,
    phone_internet_cable: 35,
    utilities: 0,
    home_maintenance: 0,
    vehicle_insurance: 0,
    vehicle_maintenance: 0,
    food_and_groceries: 250,
    clothing: 30,
    medical_expenses: 20,
    childcare: 0,
    child_support_paid: 0,
    life_insurance: 0,
    health_insurance: 0,
    insurance_not_deducted: 0,
    other_expenses: 0,
    personal_care: 30,
    entertainment: 20,
  },
  assets: [],
  debts: [
    {
      creditor_name: 'Keelson Loan Servicing',
      debt_type: 'student_loan',
      amount_owed: 28000,
      monthly_payment: 0,
      is_in_collections: false,
      address: addr('60 Demo Way', 'Wilkes-Barre', 'PA', '18773'),
      account_last_4: '6006',
      date_incurred: '2016–2020',
      claim_status: [],
      offset_answer: 'no',
      notice_parties: [],
    },
    {
      creditor_name: 'Lakemont University Hospital',
      debt_type: 'medical',
      amount_owed: 3400,
      monthly_payment: 0,
      is_in_collections: true,
      address: addr('70 Demo Plaza', 'Chicago', 'IL', '60612', 'Lakemont Health Patient Accounts'),
      account_last_4: '7007',
      date_incurred: '02/2026',
      claim_status: [],
      offset_answer: 'no',
      notice_parties: [
        {
          name: 'Wicker Demo Recovery LLC',
          ...addr('80 Demo Ct', 'Oak Brook', 'IL', '60523'),
          last_4: '8008',
        },
      ],
    },
  ],
  contracts: [
    {
      counterparty_name: 'Damen Demo Flats LLC',
      contract_type: 'lease',
      description:
        'Residential lease, one bedroom at 1520 N Damen Ave Apt 2F, 07/01/2026–06/30/2027, $850 a month',
      address: addr('90 Demo St', 'Chicago', 'IL', '60622'),
      lease_kind: 'residential',
      owes_now: 'no',
    },
  ],
  codebtors: [],
  claim_answers: { contracts_answer: 'yes', codebtors_answer: 'no', community_lived: 'no' },
  // No secured debt and only a residential lease: Form 108 doesn't apply
  plans: { secured: [], leases: [] },
  lastFewYears1: { l4: { kind: 'wages', monthly: 2000 }, l6: [] },
  lastFewYears2: { counselingFeePaid: false, business: null },
  filing_fee: {
    payment_choice: 'waiver',
    waiver: {
      income_change_answer: 'no',
      installments_explanation:
        'I have no savings. My pay covers rent, food and my bus pass, and what is left each month goes to bills I already owe.',
      others_covered_answer: 'no',
      expense_change_answer: 'no',
      paid_anyone_answer: 'no',
      promised_to_pay_answer: 'no',
      someone_paid_answer: 'no',
    },
  },
  petition: gates('yes'),
  exemptions: {
    line_1: 'state_and_federal',
    line_3: 'no',
    // DRAFT: counsel C-45
    funds_available: 'no',
    claims: [],
  },
  review: REVIEW_ANSWERS,
  expected: { passes_means_test: true },
};

// Data from docs/testing/persona-briefs/andres-kettleby.md, with an SSN of the journey's own:
// the seed's demo_andres has 900-66-0006.
export const ANDRES: PersonaData = {
  username: `e2e_andres_${RUN_ID}`,
  password: 'TestPass-2026!',
  debtor: {
    first_name: 'Andrés',
    last_name: 'Kettleby',
    middle_name: 'J',
    ssn: '900-66-6006',
    date_of_birth: '1988-04-12',
    phone: '630-555-0161',
    email: `andres.e2e+${RUN_ID}@test.dignifi.org`,
    county: 'Kane',
    street_address: '1418 Marquette Ave Apt 2',
    city: 'Aurora',
    state: 'IL',
    zip_code: '60505',
  },
  income: {
    marital_status: 'not_married',
    members: [
      { relationship: 'daughter', age: 9, lives_with_you: true, claimed_or_supported: true },
    ],
    // His driving ($4,200 from the apps less $830 of driving costs) is a business entry.
    // Every box is $0.
    sources: {
      monthly_gross_wages: 0,
      monthly_overtime: 0,
      monthly_tips: 0,
      monthly_interest_and_dividends: 0,
      monthly_pension: 0,
      monthly_social_security: 0,
      monthly_unemployment: 0,
      monthly_child_support: 0,
      monthly_alimony: 0,
      monthly_other_income: 0,
    },
    business: [
      {
        kind: 'business',
        description: 'Rideshare and delivery driving',
        gross: 4200,
        expenses: 830,
      },
    ],
    now_different: 'no',
    assistance: { answer: 'no' },
    schedule_i: {
      you: {
        status: 'employed',
        occupation: 'Rideshare and delivery driver',
      },
      line_11: 'no',
      line_13: 'no',
    },
  },
  deductions: {},
  expenses_include_others: 'no',
  schedule_j_line_24: 'no',
  expenses: {
    rent_or_mortgage: 1150,
    electricity_heat_gas: 110,
    water_sewer_garbage: 0,
    phone_internet_cable: 100,
    utilities: 0,
    home_maintenance: 0,
    vehicle_insurance: 165,
    vehicle_maintenance: 60,
    food_and_groceries: 520,
    clothing: 60,
    medical_expenses: 45,
    childcare: 180,
    child_support_paid: 0,
    life_insurance: 0,
    health_insurance: 0,
    insurance_not_deducted: 0,
    other_expenses: 0,
    home_insurance: 15,
    personal_care: 40,
    entertainment: 30,
    charitable_contributions: 20,
    taxes_not_deducted: 150,
  },
  expense_texts: {
    taxes_specify: '2026 estimated income tax',
  },
  assets: [
    // Leased, so 0 and 0 (the lease is on Schedule G)
    car(0, 0, 'Toyota', 'Corolla Hybrid', '2024', '61000', { other_info: 'Leased' }),
    // His half of a car titled to him and his brother
    car(4300, 8600, 'Honda', 'Fit', '2017', '96000', { who: 'with_someone' }),
    { ab_line: '6', description: 'Beds, couch, table, kitchen things', current_value: 1200 },
    { ab_line: '7', description: 'Phone, TV', current_value: 400 },
    { ab_line: '11', description: 'Clothes', current_value: 300 },
    { ab_line: '16', current_value: 60 },
    {
      ab_line: '17',
      description: 'Harborline Bank',
      details: { kind: 'checking' },
      current_value: 412,
    },
    {
      ab_line: '17',
      description: 'Prairie Line Credit Union',
      details: { kind: 'savings' },
      current_value: 85,
    },
    // Part 5: driving is his business, so line 37 is Yes
    {
      ab_line: '38',
      description: 'Driving payouts already earned, not yet paid by the apps',
      current_value: 310,
    },
    {
      ab_line: '40',
      description: 'Insulated delivery bags, phone mount, dash camera',
      current_value: 150,
    },
  ],
  asset_gates: ['37'],
  debts: [
    {
      creditor_name: 'Copperline Auto Finance',
      debt_type: 'auto_loan',
      amount_owed: 7800,
      // His brother drives the car and pays the loan he co-signed
      monthly_payment: 0,
      is_in_collections: false,
      address: addr('PO Box 48210', 'Schaumburg', 'IL', '60168'),
      date_incurred: '08/15/2022',
      claim_status: [],
      secured: { position: '3.2', pick: 'Fit', lien: ['agreement'] },
      notice_parties: [],
      collateral_description: '2017 Honda Fit, co-owned with my brother',
    },
    {
      creditor_name: 'Bright Signal Wireless',
      debt_type: 'utility',
      amount_owed: 640,
      monthly_payment: 0,
      is_in_collections: false,
      address: addr('PO Box 77031', 'Dallas', 'TX', '75377'),
      date_incurred: '07/20/2025',
      claim_status: [],
      offset_answer: 'no',
      notice_parties: [],
    },
    {
      creditor_name: 'Calumet Ridge Medical Center',
      debt_type: 'medical',
      amount_owed: 3850,
      monthly_payment: 0,
      is_in_collections: true,
      address: addr('2500 Ridge Crest Pkwy', 'Aurora', 'IL', '60504'),
      date_incurred: '02/08/2025',
      claim_status: [],
      offset_answer: 'no',
      notice_parties: [
        {
          name: 'Ashgrove Recovery Group',
          ...addr('900 Commerce Dr Ste 210', 'Oak Brook', 'IL', '60523'),
          last_4: '4417',
        },
      ],
    },
    {
      creditor_name: 'Driveline Tire & Auto',
      debt_type: 'credit_card',
      amount_owed: 1180,
      monthly_payment: 0,
      is_in_collections: false,
      address: addr('1650 N Farnsworth Ave', 'Aurora', 'IL', '60505'),
      date_incurred: '10/03/2025',
      claim_status: [],
      offset_answer: 'no',
      notice_parties: [],
    },
    {
      creditor_name: 'Illinois State Toll Highway Authority',
      debt_type: 'other',
      amount_owed: 380,
      monthly_payment: 0,
      is_in_collections: false,
      address: addr('2700 Ogden Ave', 'Downers Grove', 'IL', '60515'),
      date_incurred: '01/14/2026',
      claim_status: [],
      offset_answer: 'no',
      priority_answer: 'not_sure',
      notice_parties: [],
    },
    {
      creditor_name: 'Tallowfield Lending Co.',
      debt_type: 'personal_loan',
      amount_owed: 4100,
      monthly_payment: 0,
      is_in_collections: false,
      address: addr('PO Box 31544', 'Wilmington', 'DE', '19850'),
      date_incurred: '09/05/2025',
      claim_status: [],
      offset_answer: 'no',
      notice_parties: [],
    },
    {
      creditor_name: 'Northgate Card Services',
      debt_type: 'credit_card',
      amount_owed: 6420,
      monthly_payment: 0,
      is_in_collections: false,
      address: addr('PO Box 60917', 'Phoenix', 'AZ', '85082'),
      date_incurred: '05/10/2019',
      claim_status: [],
      offset_answer: 'no',
      notice_parties: [],
    },
    {
      creditor_name: 'Prairie Line Credit Union',
      debt_type: 'credit_card',
      amount_owed: 1760,
      monthly_payment: 0,
      is_in_collections: false,
      address: addr('310 E Galena Blvd', 'Aurora', 'IL', '60505'),
      date_incurred: '03/02/2020',
      claim_status: [],
      offset_answer: 'yes',
      notice_parties: [],
    },
    {
      creditor_name: 'Hollowmere Residential LLC',
      debt_type: 'other',
      amount_owed: 1850,
      monthly_payment: 0,
      is_in_collections: false,
      address: addr('88 Ridgeway Ct', 'Naperville', 'IL', '60540'),
      date_incurred: '12/31/2024',
      claim_status: ['disputed'],
      offset_answer: 'no',
      notice_parties: [],
    },
    {
      creditor_name: 'Sablewood Bank',
      debt_type: 'credit_card',
      amount_owed: 2980,
      monthly_payment: 0,
      is_in_collections: false,
      address: addr('PO Box 15022', 'Columbus', 'OH', '43218'),
      date_incurred: '10/18/2021',
      claim_status: [],
      offset_answer: 'no',
      notice_parties: [],
    },
    {
      creditor_name: 'Internal Revenue Service',
      debt_type: 'other',
      amount_owed: 2140,
      monthly_payment: 0,
      is_in_collections: false,
      address: addr(
        'Centralized Insolvency Operation',
        'Philadelphia',
        'PA',
        '19101-7346',
        'P.O. Box 7346'
      ),
      date_incurred: 'tax year 2025',
      claim_status: [],
      offset_answer: 'no',
      priority_answer: 'taxes',
      past_due_amount: 2140,
      notice_parties: [],
    },
  ],
  contracts: [
    {
      counterparty_name: 'Northlight Auto Leasing',
      contract_type: 'lease',
      description: 'Lease of a 2024 Toyota Corolla Hybrid, 36 months, 03/01/2025–02/29/2028',
      address: addr('PO Box 92650', 'Itasca', 'IL', '60143'),
      lease_kind: 'vehicle',
      vehicle: { position: '3.1', pick: 'Corolla' },
      monthly_payment: 389,
      owes_now: 'no',
    },
    {
      counterparty_name: 'Fox Run Property Management',
      contract_type: 'lease',
      description: 'Apartment lease, 06/01/2026–05/31/2027',
      address: addr('2200 W Indian Trail', 'Aurora', 'IL', '60506'),
      lease_kind: 'residential',
      owes_now: 'no',
    },
  ],
  codebtors: [
    {
      name: 'Mateo Kettleby',
      relationship: 'relative',
      address: addr('377 Douglas Ave', 'Elgin', 'IL', '60120'),
      links: ['Copperline Auto Finance'],
    },
  ],
  claim_answers: { contracts_answer: 'yes', codebtors_answer: 'yes', community_lived: 'no' },
  // Form 108 (E5): Andrés's own choices for the demo, not recommended ones. His apartment lease
  // (Fox Run) is residential, so Part 2 asks only about the Northlight vehicle lease.
  plans: {
    secured: [
      {
        creditor: 'Copperline Auto Finance',
        intention: 'retain_explain',
        explain: 'My brother Mateo, the co-owner, keeps paying the loan.',
      },
    ],
    leases: [{ lessor: 'Northlight Auto Leasing', assumed: 'yes' }],
  },
  lastFewYears1: { l4: { kind: 'business', monthly: 4200 }, l6: [] },
  lastFewYears2: {
    counselingFeePaid: true,
    business: {
      name: 'Rideshare and delivery driving',
      street: '1418 Marquette Ave Apt 2',
      city: 'Aurora',
      state: 'IL',
      zip: '60505',
      nature: 'Rideshare and delivery driving',
    },
  },
  filing_fee: {
    payment_choice: 'installments',
    schedule: [
      { amount: '84.50', on: 'with_petition' },
      { amount: '84.50', on: 7 },
      { amount: '84.50', on: 14 },
      { amount: '84.50', on: 21 },
    ],
  },
  petition: {
    ...gates('yes'),
    sole_proprietor_answer: 'yes',
    business: {
      name: 'Rideshare and delivery driving',
      address: addr('1418 Marquette Ave Apt 2', 'Aurora', 'IL', '60505'),
      kind: 'none',
    },
  },
  exemptions: {
    line_1: 'state_and_federal',
    line_3: 'no',
    // DRAFT: counsel C-45
    funds_available: 'no',
    claims: [
      {
        property: 'Honda Fit 2017 (line 3.2)',
        law: '735 ILCS 5/12-1001(c)',
        amount: 'fair_market_value',
      },
      {
        property: 'Beds, couch, table, kitchen things (line 6)',
        law: '735 ILCS 5/12-1001(a)',
        amount: 1200,
      },
      { property: 'Phone, TV (line 7)', law: '735 ILCS 5/12-1001(a)', amount: 400 },
      { property: 'Clothes (line 11)', law: '735 ILCS 5/12-1001(a)', amount: 300 },
      { property: 'Cash (line 16)', law: '735 ILCS 5/12-1001(b)', amount: 60 },
      { property: 'Harborline Bank (line 17.1)', law: '735 ILCS 5/12-1001(b)', amount: 412 },
      {
        property: 'Prairie Line Credit Union (line 17.3)',
        law: '735 ILCS 5/12-1001(b)',
        amount: 85,
      },
      {
        property: 'Driving payouts already earned, not yet paid by the apps (line 38)',
        law: '735 ILCS 5/12-1001(b)',
        amount: 310,
        short: 'Driving payouts earned',
      },
      {
        property: 'Insulated delivery bags, phone mount, dash camera (line 40)',
        law: '735 ILCS 5/12-1001(d)',
        amount: 150,
        short: 'Delivery bags, mount, dash cam',
      },
    ],
  },
  review: REVIEW_ANSWERS,
  expected: { passes_means_test: true },
};
