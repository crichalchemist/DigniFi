/**
 * Text quoted from the court forms, kept in their words (3e1 spec §8.5). It lives outside
 * copy.ts, where the reading-level test would score it, because the forms' words are not
 * DigniFi's to simplify.
 *
 * Form 122A-1 line 1 (b_122a-1.pdf page 1) is asked on the Income step. The step has no
 * columns, so it drops each answer's column instruction, and the answers drop the period the
 * cut leaves at their end. Each constant names its cut. Nothing marks a cut on screen (rulings
 * P2).
 */
import type {
  BusinessKind,
  ClaimStatus,
  DeductionField,
  EntryKind,
  ExemptionLine1,
  ExpenseField,
  ExpenseSpecifyField,
  Intention,
  LienKind,
  MaritalStatus,
  PaymentChoice,
  PriorityType,
  PropertyKind,
  VenueChoice,
} from '../types/api';

// No cut: the question as printed
export const LINE_1_QUESTION = 'What is your marital and filing status? Check one only.';

// No cut: the third answer, under which the last two sit. It has no stored value of its own.
export const MARRIED_NOT_FILING =
  'Married and your spouse is NOT filing with you. You and your spouse are:';

export const MARRIAGE_ANSWER_WORDS: Record<MaritalStatus, string> = {
  // Cut: ". Fill out Column A, lines 2-11."
  not_married: 'Not married',
  // Cut: ". Fill out both Columns A and B, lines 2-11."
  married_spouse_filing: 'Married and your spouse is filing with you',
  // Cut: ". Fill out both Columns A and B, lines 2-11."
  married_together: 'Living in the same household and are not legally separated',
  // Cut: ". Fill out Column A, lines 2-11; do not fill out Column B."
  married_separately: 'Living separately or are legally separated',
};

// The rest of the fourth answer, whole, after its cut
export const LIVING_SEPARATELY_DECLARATION =
  'By checking this box, you declare under penalty of perjury that you and your spouse are legally separated under nonbankruptcy law that applies or that you and your spouse are living apart for reasons that do not include evading the Means Test requirements. 11 U.S.C. § 707(b)(7)(B).';

// The forms' instructions define a dependent this way; shown whole, as a quotation
export const DEPENDENT_GLOSSARY =
  'A person who is economically dependent on you regardless of whether the person can be claimed as a dependent on your federal tax return.';

// The averaging sentence beside the six-month boxes, whole (b_122a-1.pdf page 1)
export const AVERAGING_SENTENCE =
  'If the amount of your monthly income varied during the 6 months, add the income for all 6 months and divide the total by 6.';

// The sentence about counting an amount once, whole (b_122a-1.pdf page 1)
export const ONE_COLUMN_ONLY =
  'Do not include any income amount more than once. For example, if both spouses own the same rental property, put the income from that property in one column only.';

// Lines 5 and 6's names for the two kinds (b_122a-1.pdf page 1)
export const ENTRY_KIND_WORDS: Record<EntryKind, string> = {
  business: 'A business, profession, or farm, or self-employment',
  rental: 'Rental or other real property',
};

// Line 7's name (b_122a-1.pdf page 1)
export const INTEREST_LABEL = 'Interest, dividends, and royalties';

// Lines 5 and 6, box A (b_122a-1.pdf page 1)
export const GROSS_RECEIPTS_LABEL = 'Gross receipts (before all deductions)';

// Lines 5 and 6, box B (b_122a-1.pdf page 1)
export const OPERATING_EXPENSES_LABEL = 'Ordinary and necessary operating expenses';

// Schedule I line 8f, whole but for its last word, "Specify:" (form_b106i.pdf 8f)
export const ASSISTANCE_QUESTION =
  'Other government assistance that you regularly receive. Include cash assistance and the value (if known) of any non-cash assistance that you receive, such as food stamps (benefits under the Supplemental Nutrition Assistance Program) or housing subsidies.';

// Schedule I lines 5a-5h (form_b106i.pdf)
export const DEDUCTION_WORDS: Record<DeductionField, string> = {
  payroll_tax: '5a. Tax, Medicare, and Social Security deductions',
  payroll_mandatory_retirement: '5b. Mandatory contributions for retirement plans',
  payroll_voluntary_retirement: '5c. Voluntary contributions for retirement plans',
  payroll_retirement_loan: '5d. Required repayments of retirement fund loans',
  payroll_insurance: '5e. Insurance',
  payroll_support: '5f. Domestic support obligations',
  payroll_union_dues: '5g. Union dues',
  payroll_other: '5h. Other deductions. Specify:',
};

// Schedule I line 4 (form_b106i.pdf), cut of ". Add line 2 + line 3."
export const SCHEDULE_I_LINE_4 = '4. Calculate gross income';

// Schedule I line 6 (form_b106i.pdf), cut of ". Add lines 5a + … + 5h."
export const SCHEDULE_I_LINE_6 = '6. Add the payroll deductions';

// Schedule I line 7 (form_b106i.pdf), cut of ". Subtract line 6 from line 4."
export const SCHEDULE_I_LINE_7 = '7. Calculate total monthly take-home pay';

// Schedule J (form_b106j.pdf pages 1-2), asked on the Expenses step. Apostrophes are written
// as ', not the template's typographic one. Each constant names its cut.

// No cut: line 3
export const LINE_3_QUESTION =
  'Do your expenses include expenses of people other than yourself and your dependents?';

// No cut: the heading over lines 4a-4d
export const LINE_4_GROUP_HEADING = 'If not included in line 4:';

// No cut: the heading over lines 6a-6d
export const LINE_6_GROUP_HEADING = 'Utilities:';

// No cut: the heading over lines 15a-15d
export const LINE_15_GROUP_HEADING =
  'Insurance. Do not include insurance deducted from your pay or included in lines 4 or 20.';

// No cut: the heading over lines 20a-20e
export const LINE_20_GROUP_HEADING =
  'Other real property expenses not included in lines 4 or 5 of this form or on Schedule I: Your Income.';

// Cut: the template's trailing "(Official Form 106I.)"
export const NONCASH_EXPENSES_SENTENCE =
  'Include expenses paid for with non-cash government assistance if you know the value of such assistance and have included it on Schedule I.';

// The step's own heading over lines 4-21 (not on the form)
export const EXPENSES_HEADING = 'Your expenses';

export const EXPENSE_LINE_WORDS: Record<ExpenseField, string> = {
  // Line 4, no cut
  rent_or_mortgage:
    'The rental or home ownership expenses for your residence. Include first mortgage payments and any rent for the ground or lot.',
  // Line 4a, no cut
  real_estate_taxes: 'Real estate taxes',
  // Line 4b, no cut
  home_insurance: "Property, homeowner's, or renter's insurance",
  // Line 4c, no cut
  home_maintenance: 'Home maintenance, repair, and upkeep expenses',
  // Line 4d, no cut
  hoa_dues: "Homeowner's association or condominium dues",
  // Line 6a, no cut
  electricity_heat_gas: 'Electricity, heat, natural gas',
  // Line 6b, no cut
  water_sewer_garbage: 'Water, sewer, garbage collection',
  // Line 6c, no cut
  phone_internet_cable: 'Telephone, cell phone, Internet, satellite, and cable services',
  // Line 6d, cut: ". Specify:" (the "Utilities:" legend names the group, as line 21's pattern)
  utilities: 'Other',
  // Line 7, no cut
  food_and_groceries: 'Food and housekeeping supplies',
  // Line 8, no cut
  childcare: "Childcare and children's education costs",
  // Line 9, no cut
  clothing: 'Clothing, laundry, and dry cleaning',
  // Line 10, no cut
  personal_care: 'Personal care products and services',
  // Line 11, no cut
  medical_expenses: 'Medical and dental expenses',
  // Line 12, no cut
  vehicle_maintenance:
    'Transportation. Include gas, maintenance, bus or train fare. Do not include car payments.',
  // Line 13, no cut
  entertainment: 'Entertainment, clubs, recreation, newspapers, magazines, and books',
  // Line 14, no cut
  charitable_contributions: 'Charitable contributions and religious donations',
  // Line 15a, no cut
  life_insurance: 'Life insurance',
  // Line 15b, no cut
  health_insurance: 'Health insurance',
  // Line 15c, no cut
  vehicle_insurance: 'Vehicle insurance',
  // Line 15d, cut: ". Specify:", which EXPENSE_SPECIFY_WORDS carries
  insurance_not_deducted: 'Other insurance',
  // Line 16, cut: the "Specify:" that follows, which EXPENSE_SPECIFY_WORDS carries
  taxes_not_deducted:
    'Taxes. Do not include taxes deducted from your pay or included in lines 4 or 20.',
  // Line 18, no cut
  child_support_paid:
    'Your payments of alimony, maintenance, and support that you did not report as deducted from your pay on line 5, Schedule I, Your Income (Official Form 106I).',
  // Line 19, cut: "Specify:"
  support_others: 'Other payments you make to support others who do not live with you.',
  // Line 20b, no cut
  other_property_taxes: 'Real estate taxes',
  // Line 20c, no cut
  other_property_insurance: "Property, homeowner's, or renter's insurance",
  // Line 20d, no cut
  other_property_upkeep: 'Maintenance, repair, and upkeep expenses',
  // Line 20e, no cut
  other_property_hoa_dues: "Homeowner's association or condominium dues",
  // Line 21, cut: ". Specify:"
  other_expenses: 'Other',
};

// The field index's labels for the boxes `Other 6d`, `Other 15d`, `Other 16`, `Other 19` and
// `Other 21`
export const EXPENSE_SPECIFY_WORDS: Record<ExpenseSpecifyField, string> = {
  utilities_specify: 'Utilities: Other. Specify:',
  insurance_specify: 'Other insurance. Specify:',
  taxes_specify: 'Taxes. Specify:',
  support_others_specify:
    'Other payments you make to support others who do not live with you. Specify:',
  other_expenses_specify: 'Other. Specify:',
};

// Form 101 line 8 (page 3) and Form 103B, on the filing-fee page

// No cut: the field index's label for `Check Box7`
export const LINE_8_LABEL = 'How you will pay the fee';

// The field index's option_text for `Check Box7`
export const PAYMENT_CHOICE_WORDS: Record<PaymentChoice, string> = {
  // Cut: "Please check with the clerk's office..." to the end
  pay_in_full: 'I will pay the entire fee when I file my petition.',
  // Cut: "If you choose this option, sign and attach..." (LINE_8_INSTALLMENTS_ATTACH)
  installments: 'I need to pay the fee in installments.',
  // Cut: the parenthesis and "If you choose this option...". No period, as in the index.
  waiver: 'I request that my fee be waived',
};

// Cut: the parenthesis's first sentence and its brackets; a period added
export const FEE_LAW_SENTENCE =
  'By law, a judge may, but is not required to, waive your fee, and may do so only if your income is less than 150% of the official poverty line that applies to your family size and you are unable to pay the fee in installments.';

// Form 103B line 4, no cut
export const WAIVER_LINE_4_QUESTION =
  "Do you expect your family's average monthly net income to increase or decrease by more than 10% during the next 6 months?";

// Form 103B line 5, no cut
export const WAIVER_LINE_5_QUESTION =
  'Tell the court why you are unable to pay the filing fee in installments within 120 days. If you have some additional circumstances that cause you to not be able to pay your filing fee in installments, explain them.';

// Form 103B line 7, no cut
export const WAIVER_LINE_7_QUESTION =
  'Do these expenses cover anyone who is not included in your family as reported in line 1?';

// Form 103B line 9, no cut
export const WAIVER_LINE_9_QUESTION =
  'Do you expect your average monthly expenses to increase or decrease by more than 10% during the next 6 months?';

// Form 103B line 4, cut: "Yes."
export const WAIVER_LINE_4_EXPLAIN = 'Explain.';

// Form 103B line 9, cut: "Yes." Page 2 prints "Yes. Explain" with no period, unlike line 4.
export const WAIVER_LINE_9_EXPLAIN = 'Explain';

// Form 103B line 7, cut: "Yes."
export const WAIVER_IDENTIFY_WHO = 'Identify who';

// Form 101 line 8 (page 3): the sentence PAYMENT_CHOICE_WORDS.installments cuts. The template's
// capital "The" stays.
export const LINE_8_INSTALLMENTS_ATTACH =
  'If you choose this option, sign and attach the Application for Individuals to Pay The Filing Fee in Installments (Official Form 103A).';

// Form 103A (form_b103a.pdf, 12/15, page 1), shown on the schedule block under "installments".
// Cut: the line numbers, the dot leaders, the arrow and the bullet glyph. test_fee_form_words.py
// pins each string to the page. The date box's format is FORM_101_DATE_FORMAT.
export const FORM_103A_TITLE = 'Application for Individuals to Pay the Filing Fee in Installments';

export const FORM_103A_PART_1 = 'Part 1: Specify Your Proposed Payment Timetable';

// Line 2's first paragraph, cut: "2."
export const FORM_103A_LINE_2 =
  'You may apply to pay the filing fee in up to four installments. Fill in the amounts you propose to pay and the dates you plan to pay them. Be sure all dates are business days. Then add the payments you propose to pay.';

// Line 2's second paragraph, printed apart on the form
export const FORM_103A_LINE_2_DEADLINE =
  'You must propose to pay the entire fee no later than 120 days after you file this bankruptcy case. If the court approves your application, the court will set your final payment timetable.';

// The column head, also each amount box's label; keeps the form's ellipsis (U+2026)
export const FORM_103A_YOU_PROPOSE = 'You propose to pay…';

export const FORM_103A_WITH_PETITION = 'With the filing of the petition';

// Cut: the dot leaders
export const FORM_103A_ON_OR_BEFORE = 'On or before this date';

export const FORM_103A_TOTAL = 'Total';

// Cut: the arrow
export const FORM_103A_TOTAL_NOTE =
  'Your total must equal the entire fee for the chapter you checked in line 1.';

export const FORM_103A_PART_2_LEAD =
  'By signing here, you state that you are unable to pay the full filing fee at once, that you want to pay the fee in installments, and that you understand that:';

// The three bullets in the form's order, cut: the bullet glyph
export const FORM_103A_PART_2_BULLETS = [
  'You must pay your entire filing fee before you make any more payments or transfer any more property to an attorney, bankruptcy petition preparer, or anyone else for services in connection with your bankruptcy case.',
  'You must pay the entire fee no later than 120 days after you first file for bankruptcy, unless the court later extends your deadline. Your debts will not be discharged until your entire fee is paid.',
  'If you do not make any payment when it is due, your bankruptcy case may be dismissed, and your rights in other bankruptcy proceedings may be affected.',
];

// Form 103B (form_b103b.pdf, 12/15, page 3, Part 4), lines 17 to 19. Cut: the line numbers,
// "Yes." and, where the legend stands alone, "Check all that apply:"
export const WAIVER_PART_4 = 'Part 4: Answer These Additional Questions';

export const WAIVER_LINE_17_QUESTION =
  'Have you paid anyone for services for this case, including filling out this application, the bankruptcy filing package, or the schedules?';

export const WAIVER_LINE_17_WHOM = 'Whom did you pay?';

// Once under each tick list's question
export const WAIVER_CHECK_ALL = 'Check all that apply:';

// Lines 17 and 18, and line 19's "Who was paid on your behalf?", print these three each time
export const WAIVER_SERVICE_CHOICES = [
  'An attorney',
  'A bankruptcy petition preparer, paralegal, or typing service',
  'Someone else',
];

export const WAIVER_LINE_17_HOW_MUCH = 'How much did you pay?';

export const WAIVER_LINE_18_QUESTION =
  'Have you promised to pay or do you expect to pay someone for services for your bankruptcy case?';

export const WAIVER_LINE_18_WHOM = 'Whom do you expect to pay?';

export const WAIVER_LINE_18_HOW_MUCH = 'How much do you expect to pay?';

export const WAIVER_LINE_19_QUESTION =
  'Has anyone paid someone on your behalf for services for this case?';

export const WAIVER_LINE_19_WHO_WAS_PAID = 'Who was paid on your behalf?';

export const WAIVER_LINE_19_WHO_PAID = 'Who paid?';

export const WAIVER_PAYER_CHOICES = [
  'Parent',
  'Brother or sister',
  'Friend',
  'Pastor or clergy',
  'Someone else',
];

export const WAIVER_LINE_19_HOW_MUCH = 'How much did someone else pay?';

// Schedule A/B (form_b106ab.pdf), asked on the Assets step. Never the field index's labels, which
// read "No" on lines 12-14 and 26-28. Apostrophes are written as ', not the template's typographic
// one. The dotted leaders after "Yes" and the line number's own period are dropped.

// Each Part's title, cut of its "Part n:" prefix, which the step says as "Part n of 7"
export const AB_PART_TITLES: Record<number, string> = {
  1: 'Describe Each Residence, Building, Land, or Other Real Estate You Own or Have an Interest In',
  2: 'Describe Your Vehicles',
  3: 'Describe Your Personal and Household Items',
  4: 'Describe Your Financial Assets',
  5: 'Describe Any Business-Related Property You Own or Have an Interest In. List any real estate in Part 1.',
  6: 'Describe Any Farm- and Commercial Fishing-Related Property You Own or Have an Interest In.',
  7: 'Describe All Property You Own or Have an Interest in That You Did Not List Above',
};

// The sentence printed under a Part's title, no cut
export const AB_PART_LEADS: Partial<Record<number, string>> = {
  2: 'Do you own, lease, or have legal or equitable interest in any vehicles, whether they are registered or not? Include any vehicles you own that someone else drives. If you lease a vehicle, also report it on Schedule G: Executory Contracts and Unexpired Leases.',
  3: 'Do you own or have any legal or equitable interest in any of the following items?',
  4: 'Do you own or have any legal or equitable interest in any of the following?',
  6: 'If you own or have an interest in farmland, list it in Part 1.',
};

// No cut: the heading printed over lines 28-35 (page 7)
export const AB_OWED_TO_YOU_HEADING = 'Money or property owed to you?';

export interface AbLineWords {
  /** The line's words, without its number */
  words: string;
  /** What the form prints under the words, examples or a definition */
  examples?: string;
  /** The No and Yes answers, where the form says more than the word */
  no?: string;
  yes?: string;
  /** The name of the line's text box */
  textLabel?: string;
  /** The name of its value box, where the form doesn't call it the portion */
  valueLabel?: string;
}

const GIVE_SPECIFIC_ABOUT_THEM = 'Give specific information about them.';
const GIVE_SPECIFIC = 'Give specific information.';
const DESCRIBE = 'Describe.';
const DESCRIBE_EACH_CLAIM = 'Describe each claim.';
// The form's "Describe" with no period, on lines 38-41 (pages 8-9)
const DESCRIBE_NO_PERIOD = 'Describe';

export const AB_LINE_WORDS: Record<string, AbLineWords> = {
  '1': {
    words:
      'Do you own or have any legal or equitable interest in any residence, building, land, or similar property?',
    no: 'No. Go to Part 2.',
    yes: 'Yes. Where is the property?',
  },
  '3': { words: 'Cars, vans, trucks, tractors, sport utility vehicles, motorcycles' },
  '4': {
    words:
      'Watercraft, aircraft, motor homes, ATVs and other recreational vehicles, other vehicles, and accessories',
    examples:
      'Examples: Boats, trailers, motors, personal watercraft, fishing vessels, snowmobiles, motorcycle accessories',
  },
  '6': {
    words: 'Household goods and furnishings',
    examples: 'Examples: Major appliances, furniture, linens, china, kitchenware',
    textLabel: DESCRIBE,
  },
  '7': {
    words: 'Electronics',
    examples:
      'Examples: Televisions and radios; audio, video, stereo, and digital equipment; computers, printers, scanners; music collections; electronic devices including cell phones, cameras, media players, games',
    textLabel: DESCRIBE,
  },
  '8': {
    words: 'Collectibles of value',
    examples:
      'Examples: Antiques and figurines; paintings, prints, or other artwork; books, pictures, or other art objects; stamp, coin, or baseball card collections; other collections, memorabilia, collectibles',
    textLabel: DESCRIBE,
  },
  '9': {
    words: 'Equipment for sports and hobbies',
    examples:
      'Examples: Sports, photographic, exercise, and other hobby equipment; bicycles, pool tables, golf clubs, skis; canoes and kayaks; carpentry tools; musical instruments',
    textLabel: DESCRIBE,
  },
  '10': {
    words: 'Firearms',
    examples: 'Examples: Pistols, rifles, shotguns, ammunition, and related equipment',
    textLabel: DESCRIBE,
  },
  '11': {
    words: 'Clothes',
    examples: 'Examples: Everyday clothes, furs, leather coats, designer wear, shoes, accessories',
    textLabel: DESCRIBE,
  },
  '12': {
    words: 'Jewelry',
    examples:
      'Examples: Everyday jewelry, costume jewelry, engagement rings, wedding rings, heirloom jewelry, watches, gems, gold, silver',
    textLabel: DESCRIBE,
  },
  '13': {
    words: 'Non-farm animals',
    examples: 'Examples: Dogs, cats, birds, horses',
    textLabel: DESCRIBE,
  },
  '14': {
    words:
      'Any other personal and household items you did not already list, including any health aids you did not list',
    textLabel: GIVE_SPECIFIC,
  },
  '16': {
    words: 'Cash',
    examples:
      'Examples: Money you have in your wallet, in your home, in a safe deposit box, and on hand when you file your petition',
    valueLabel: 'Cash:',
  },
  '17': {
    words: 'Deposits of money',
    examples:
      'Examples: Checking, savings, or other financial accounts; certificates of deposit; shares in credit unions, brokerage houses, and other similar institutions. If you have multiple accounts with the same institution, list each.',
    textLabel: 'Institution name:',
  },
  '18': {
    words: 'Bonds, mutual funds, or publicly traded stocks',
    examples:
      'Examples: Bond funds, investment accounts with brokerage firms, money market accounts',
    textLabel: 'Institution or issuer name:',
  },
  '19': {
    words:
      'Non-publicly traded stock and interests in incorporated and unincorporated businesses, including an interest in an LLC, partnership, and joint venture',
    textLabel: 'Name of entity:',
  },
  '20': {
    words: 'Government and corporate bonds and other negotiable and non-negotiable instruments',
    examples:
      "Negotiable instruments include personal checks, cashiers' checks, promissory notes, and money orders. Non-negotiable instruments are those you cannot transfer to someone by signing or delivering them.",
    textLabel: 'Issuer name:',
  },
  '21': {
    words: 'Retirement or pension accounts',
    examples:
      'Examples: Interests in IRA, ERISA, Keogh, 401(k), 403(b), thrift savings accounts, or other pension or profit-sharing plans',
    textLabel: 'Institution name:',
  },
  '22': {
    words: 'Security deposits and prepayments',
    examples:
      'Your share of all unused deposits you have made so that you may continue service or use from a company. Examples: Agreements with landlords, prepaid rent, public utilities (electric, gas, water), telecommunications companies, or others',
    textLabel: 'Institution name or individual:',
  },
  '23': {
    words:
      'Annuities (A contract for a periodic payment of money to you, either for life or for a number of years)',
    textLabel: 'Issuer name and description:',
  },
  '24': {
    words:
      'Interests in an education IRA, in an account in a qualified ABLE program, or under a qualified state tuition program.',
    examples: '26 U.S.C. §§ 530(b)(1), 529A(b), and 529(b)(1).',
    textLabel:
      'Institution name and description. Separately file the records of any interests. 11 U.S.C. § 521(c):',
  },
  '25': {
    words:
      'Trusts, equitable or future interests in property (other than anything listed in line 1), and rights or powers exercisable for your benefit',
    textLabel: GIVE_SPECIFIC_ABOUT_THEM,
  },
  '26': {
    words: 'Patents, copyrights, trademarks, trade secrets, and other intellectual property',
    examples:
      'Examples: Internet domain names, websites, proceeds from royalties and licensing agreements',
    textLabel: GIVE_SPECIFIC_ABOUT_THEM,
  },
  '27': {
    words: 'Licenses, franchises, and other general intangibles',
    examples:
      'Examples: Building permits, exclusive licenses, cooperative association holdings, liquor licenses, professional licenses',
    textLabel: GIVE_SPECIFIC_ABOUT_THEM,
  },
  '28': {
    words: 'Tax refunds owed to you',
    textLabel:
      'Give specific information about them, including whether you already filed the returns and the tax years.',
  },
  '29': {
    words: 'Family support',
    examples:
      'Examples: Past due or lump sum alimony, spousal support, child support, maintenance, divorce settlement, property settlement',
    textLabel: GIVE_SPECIFIC,
  },
  '30': {
    words: 'Other amounts someone owes you',
    examples:
      "Examples: Unpaid wages, disability insurance payments, disability benefits, sick pay, vacation pay, workers' compensation, Social Security benefits; unpaid loans you made to someone else",
    textLabel: GIVE_SPECIFIC,
  },
  '31': {
    words: 'Interests in insurance policies',
    examples:
      "Examples: Health, disability, or life insurance; health savings account (HSA); credit, homeowner's, or renter's insurance",
    textLabel: 'Company name:',
    valueLabel: 'Surrender or refund value:',
  },
  '32': {
    words: 'Any interest in property that is due you from someone who has died',
    examples:
      'If you are the beneficiary of a living trust, expect proceeds from a life insurance policy, or are currently entitled to receive property because someone has died.',
    textLabel: GIVE_SPECIFIC,
  },
  '33': {
    words:
      'Claims against third parties, whether or not you have filed a lawsuit or made a demand for payment',
    examples: 'Examples: Accidents, employment disputes, insurance claims, or rights to sue',
    textLabel: DESCRIBE_EACH_CLAIM,
  },
  '34': {
    words:
      'Other contingent and unliquidated claims of every nature, including counterclaims of the debtor and rights to set off claims',
    textLabel: DESCRIBE_EACH_CLAIM,
  },
  '35': { words: 'Any financial assets you did not already list', textLabel: GIVE_SPECIFIC },
  '37': {
    words: 'Do you own or have any legal or equitable interest in any business-related property?',
    no: 'No. Go to Part 6.',
    yes: 'Yes. Go to line 38.',
  },
  '38': {
    words: 'Accounts receivable or commissions you already earned',
    textLabel: DESCRIBE_NO_PERIOD,
  },
  '39': {
    words: 'Office equipment, furnishings, and supplies',
    examples:
      'Examples: Business-related computers, software, modems, printers, copiers, fax machines, rugs, telephones, desks, chairs, electronic devices',
    textLabel: DESCRIBE_NO_PERIOD,
  },
  '40': {
    words: 'Machinery, fixtures, equipment, supplies you use in business, and tools of your trade',
    textLabel: DESCRIBE_NO_PERIOD,
  },
  '41': { words: 'Inventory', textLabel: DESCRIBE_NO_PERIOD },
  '42': { words: 'Interests in partnerships or joint ventures', textLabel: 'Name of entity:' },
  '43': { words: 'Customer lists, mailing lists, or other compilations', textLabel: DESCRIBE },
  '44': {
    words: 'Any business-related property you did not already list',
    textLabel: 'Give specific information',
  },
  '46': {
    words:
      'Do you own or have any legal or equitable interest in any farm- or commercial fishing-related property?',
    no: 'No. Go to Part 7.',
    yes: 'Yes. Go to line 47.',
  },
  '47': { words: 'Farm animals', examples: 'Examples: Livestock, poultry, farm-raised fish' },
  '48': { words: 'Crops—either growing or harvested', textLabel: GIVE_SPECIFIC },
  '49': {
    words: 'Farm and fishing equipment, implements, machinery, fixtures, and tools of trade',
  },
  '50': { words: 'Farm and fishing supplies, chemicals, and feed' },
  '51': {
    words: 'Any farm- and commercial fishing-related property you did not already list',
    textLabel: GIVE_SPECIFIC,
  },
  '53': {
    words: 'Do you have other property of any kind you did not already list?',
    examples: 'Examples: Season tickets, country club membership',
    textLabel: GIVE_SPECIFIC,
  },
};

// The words the form prints beside each kind's box or amount, cut of their colons
export const AB_KIND_WORDS: Record<string, Record<string, string>> = {
  '17': {
    checking: 'Checking account',
    savings: 'Savings account',
    cd: 'Certificates of deposit',
    other: 'Other financial account',
  },
  '21': {
    '401k': '401(k) or similar plan',
    pension: 'Pension plan',
    ira: 'IRA',
    retirement: 'Retirement account',
    keogh: 'Keogh',
    additional: 'Additional account',
  },
  '22': {
    electric: 'Electric',
    gas: 'Gas',
    heating_oil: 'Heating oil',
    security_deposit: 'Security deposit on rental unit',
    prepaid_rent: 'Prepaid rent',
    telephone: 'Telephone',
    water: 'Water',
    rented_furniture: 'Rented furniture',
    other: 'Other',
  },
  '28': { federal: 'Federal', state: 'State', local: 'Local' },
  '29': {
    alimony: 'Alimony',
    maintenance: 'Maintenance',
    support: 'Support',
    divorce_settlement: 'Divorce settlement',
    property_settlement: 'Property settlement',
  },
};

// Line 21's name for its kinds (page 6), no cut
export const AB_ACCOUNT_TYPE_LABEL = 'Type of account:';

// Lines 1, 3 and 4, no cut
export const AB_ENTIRE_LABEL = 'Current value of the entire property?';
export const AB_PORTION_LABEL = 'Current value of the portion you own?';
export const AB_WHO_QUESTION = 'Who has an interest in the property? Check one.';
export const AB_COMMUNITY = 'Check if this is community property (see instructions)';
export const AB_DO_NOT_DEDUCT_SCHEDULE_D =
  'Do not deduct secured claims or exemptions. Put the amount of any secured claims on Schedule D: Creditors Who Have Claims Secured by Property.';

// The column heading's second sentence on Parts 3 to 6
export const AB_DO_NOT_DEDUCT = 'Do not deduct secured claims or exemptions.';

// Line 1's boxes
export const AB_STREET_LABEL = 'Street address, if available, or other description';
export const AB_CITY_LABEL = 'City';
export const AB_STATE_LABEL = 'State';
export const AB_ZIP_LABEL = 'ZIP Code';
export const AB_COUNTY_LABEL = 'County';
export const AB_PROPERTY_KIND_QUESTION = 'What is the property? Check all that apply.';
export const AB_NATURE_LABEL =
  'Describe the nature of your ownership interest (such as fee simple, tenancy by the entireties, or a life estate), if known.';
export const AB_PLACE_OTHER_INFO_LABEL =
  'Other information you wish to add about this item, such as local property identification number:';

// Keyed as the backend's PROPERTY_KIND_WORDS, which a sheet prints; the same words
export const AB_PROPERTY_KIND_WORDS: Record<PropertyKind, string> = {
  single_family: 'Single-family home',
  duplex: 'Duplex or multi-unit building',
  condo: 'Condominium or cooperative',
  manufactured: 'Manufactured or mobile home',
  land: 'Land',
  investment: 'Investment property',
  timeshare: 'Timeshare',
  other: 'Other',
};

// Lines 3 and 4's boxes
export const AB_MAKE_LABEL = 'Make:';
export const AB_MODEL_LABEL = 'Model:';
export const AB_YEAR_LABEL = 'Year:';
export const AB_MILEAGE_LABEL = 'Approximate mileage:';
export const AB_VEHICLE_OTHER_INFO_LABEL = 'Other information:';

// Lines 19 and 42's and line 31's other boxes
export const AB_PERCENT_LABEL = '% of ownership:';
export const AB_BENEFICIARY_LABEL = 'Beneficiary:';

// Line 43's question, after its "Yes."
export const AB_PERSONAL_INFO_QUESTION =
  'Do your lists include personally identifiable information (as defined in 11 U.S.C. § 101(41A))?';

// The words beside the form's two boxes, where a line prints nothing longer
export const AB_NO = 'No';

export const AB_YES = 'Yes';

// Schedule D and E/F, the claim rows (form_b106d.pdf pages 1 and 3, form_b106ef.pdf pages 1 and 3)

// D prints "Number" and "Street" as two captions under one line
export const CLAIM_STREET_LABEL = 'Number Street';
export const D_DESCRIBE_PROPERTY_LABEL = 'Describe the property that secures the claim:';
export const CLAIM_STATUS_QUESTION = 'As of the date you file, the claim is: Check all that apply.';

export const CLAIM_STATUS_WORDS: Record<ClaimStatus, string> = {
  contingent: 'Contingent',
  unliquidated: 'Unliquidated',
  disputed: 'Disputed',
};

export const LIEN_QUESTION = 'Nature of lien. Check all that apply.';

// Cut: the printed blank after "Other (including a right to offset)", and the first answer's
// second line is joined to its first
export const LIEN_KIND_WORDS: Record<LienKind, string> = {
  agreement: 'An agreement you made (such as mortgage or secured car loan)',
  statutory: 'Statutory lien (such as tax lien, mechanic’s lien)',
  judgment: 'Judgment lien from a lawsuit',
  other: 'Other (including a right to offset)',
};

export const D_COMMUNITY_LABEL = 'Check if this claim relates to a community debt';
export const EF_COMMUNITY_LABEL = 'Check if this claim is for a community debt';
export const D_DATE_LABEL = 'Date debt was incurred';
export const EF_DATE_LABEL = 'When was the debt incurred?';
export const CLAIM_OFFSET_QUESTION = 'Is the claim subject to offset?';

// Schedule E/F Part 1, row 2.1 (form_b106ef.pdf page 1), and 122A-2 line 35 (b_122a-2_0425-form.pdf
// page 7). Cut: line 35's ", such as those you listed in line 19".
export const PRIORITY_TYPE_WORDS: Record<PriorityType, string> = {
  domestic_support: 'Domestic support obligations',
  taxes: 'Taxes and certain other debts you owe the government',
  intoxicated: 'Claims for death or personal injury while you were intoxicated',
  other: 'Other. Specify',
};
export const PRIORITY_AMOUNT_LABEL = 'Priority amount';
export const NONPRIORITY_AMOUNT_LABEL = 'Nonpriority amount';
export const PRIORITY_OTHER_LABEL = 'Other. Specify';
export const PAST_DUE_NOTE = 'Do not include current or ongoing priority claims.';

export const CLAIM_LAST_4_LABEL = 'Last 4 digits of account number';

// Schedule D Part 2
export const CLAIM_NOTICE_NAME_LABEL = 'Name';

// Schedule G line 1. The answers are asked as "No" and "Yes". Cut from No: ". Check this box and
// file this form with the court with your other schedules. You have nothing else to report on
// this form." Cut from Yes: ". Fill in all of the information below even if the contracts or
// leases are listed on Schedule A/B: Property (Official Form 106A/B)." Both are instructions to a
// person holding the paper form.
export const SCHEDULE_G_LINE_1_QUESTION =
  'Do you have any executory contracts or unexpired leases?';
export const SCHEDULE_G_NAME_LABEL = 'Person or company with whom you have the contract or lease';
export const SCHEDULE_G_PURPOSE_LABEL = 'State what the contract or lease is for';

// Schedule H. The answers are asked as "No" and "Yes", and the line numbers "1.", "2." and "3."
// are dropped. Line 2's "No. Go to line 3." and "Yes." lose their instructions ("Go to line 3."
// and the question that follows each), which the step asks as its own question.
export const SCHEDULE_H_LINE_1_QUESTION =
  'Do you have any codebtors? (If you are filing a joint case, do not list either spouse as a codebtor.)';
export const SCHEDULE_H_LINE_2_QUESTION =
  'Within the last 8 years, have you lived in a community property state or territory? (Community property states and territories include Arizona, California, Idaho, Louisiana, Nevada, New Mexico, Puerto Rico, Texas, Washington, and Wisconsin.)';
export const SCHEDULE_H_LINE_2_SPOUSE_QUESTION =
  'Did your spouse, former spouse, or legal equivalent live with you at the time?';
export const SCHEDULE_H_LINE_2_STATE_LABEL = 'In which community state or territory did you live?';
export const SCHEDULE_H_LINE_2_PERSON_LEAD = 'Fill in the name and current address of that person.';
export const SCHEDULE_H_LINE_2_NAME_LABEL =
  'Name of your spouse, former spouse, or legal equivalent';
// Cut: the "Column 2: " that leads it. It is the legend of a row's links.
export const SCHEDULE_H_COLUMN_2 = 'The creditor to whom you owe the debt';

// Schedule C (form-106c-final.pdf, the 12/26 revision) page 1, line 1: the question as printed
export const EXEMPTIONS_LINE_1_QUESTION =
  'Which set of exemptions are you claiming? Check one only, even if your spouse is filing with you.';
// Schedule C line 1's two choices as printed, each with its statute
export const EXEMPTIONS_LINE_1_WORDS: Record<ExemptionLine1, string> = {
  state_and_federal:
    'You are claiming state and federal nonbankruptcy exemptions. 11 U.S.C. § 522(b)(3)',
  federal: 'You are claiming federal exemptions. 11 U.S.C. § 522(b)(2)',
};
// Schedule C's "Amount of the exemption you claim" column, the box for the full value
export const EXEMPTIONS_FAIR_MARKET_WORDS =
  '100% of fair market value, up to any applicable statutory limit';
// Schedule C line 3: the question as printed, and the note under it
export const EXEMPTIONS_LINE_3_QUESTION =
  'Are you claiming a homestead exemption of more than $214,000?';
export const EXEMPTIONS_LINE_3_NOTE =
  '(Subject to adjustment on 4/01/28 and every 3 years after that for cases filed on or after the date of adjustment.)';
// Schedule C line 3-1 as printed
export const EXEMPTIONS_LINE_3_1_QUESTION =
  'Did you acquire the property covered by the exemption within 1,215 days before you filed this case?';
// Form 122A-2's instructions (PDF p. 35), as printed: shown with a presumption of abuse
export const PRESUMPTION_INSTRUCTIONS =
  'A presumption of abuse does not mean you are actually trying to abuse the bankruptcy system. Rather, the presumption simply means that you are presumed to have enough income that you should not be granted relief under chapter 7. You may overcome the presumption by showing special circumstances that reduce your income or increase your expenses.';

// Form 122A-1 (12/19), b_122a-1.pdf, page 1, as printed: the signing and filing guide quotes it
// (sources record: guideSources.ts)
export const FORM_122A1_SUPP_INSTRUCTION =
  'If you believe that you are exempted from a presumption of abuse because you do not have primarily consumer debts or because of qualifying military service, complete and file Statement of Exemption from Presumption of Abuse Under § 707(b)(2) (Official Form 122A-1Supp) with this form.';

// Form 122A-1Supp (12/15) page 1, line 3's last sentence, as printed: shown after the military
// exclusion's outcome sentence (D8)
export const FORM_122A1SUPP_AMENDED =
  'If your exclusion period ends before your case is closed, you may have to file an amended form later.';
// Form 122A-1Supp page 1, Part 2, asked on Amounts Owed under consumer debts (4d): line 2 as
// printed
export const FORM_122A1SUPP_LINE_2 =
  'Are you a disabled veteran (as defined in 38 U.S.C. § 3741(1))?';
// Line 2's Yes, the question under it as printed, its citations included
export const FORM_122A1SUPP_LINE_2_FOLLOW_UP =
  'Did you incur debts mostly while you were on active duty or while you were performing a homeland defense activity? 10 U.S.C. § 101(d)(1); 32 U.S.C. § 901(1).';
// Line 3 as printed
export const FORM_122A1SUPP_LINE_3 =
  'Are you or have you been a Reservist or member of the National Guard?';
// Line 3's Yes, the question under it as printed, its citations included
export const FORM_122A1SUPP_LINE_3_FOLLOW_UP =
  'Were you called to active duty or did you perform a homeland defense activity? 10 U.S.C. § 101(d)(1); 32 U.S.C. § 901(1).';
// That question's Yes, the sentence above the categories
export const FORM_122A1SUPP_CATEGORIES_LEAD =
  'Check any one of the following categories that applies:';
// The four categories as printed, keyed by the duty_category answer each one is; the fifth answer,
// "none" (D9), is DigniFi's words (DUTY_CATEGORY_NONE in copy.ts)
export const FORM_122A1SUPP_CATEGORIES: Record<'1' | '2' | '3' | '4', string> = {
  1: 'I was called to active duty after September 11, 2001, for at least 90 days and remain on active duty.',
  2: 'I was called to active duty after September 11, 2001, for at least 90 days and was released from active duty on _______________, which is fewer than 540 days before I file this bankruptcy case.',
  3: 'I am performing a homeland defense activity for at least 90 days.',
  4: 'I performed a homeland defense activity for at least 90 days, ending on _______________, which is fewer than 540 days before I file this bankruptcy case.',
};

// The statutes' own words under "What does this mean?" on Amounts Owed (4d, B43), with their
// citations; pinned word for word by DebtNatureQuestion.test.tsx, re-checked against
// uscode.house.gov on 2026-11-24
// DRAFT: counsel C-39
export const STATUTE_DISABLED_VETERAN_CITATION = '38 U.S.C. § 3741(1)';
// DRAFT: counsel C-39
export const STATUTE_DISABLED_VETERAN =
  'The term “disabled veteran” means (A) a veteran who is entitled to compensation under laws administered by the Secretary for a disability rated at 30 percent or more, or (B) a veteran whose discharge or release from active duty was for a disability incurred or aggravated in line of duty.';
// DRAFT: counsel C-39
export const STATUTE_HOMELAND_DEFENSE_CITATION = '32 U.S.C. § 901(1)';
// DRAFT: counsel C-39
export const STATUTE_HOMELAND_DEFENSE =
  'The term “homeland defense activity” means an activity undertaken for the military protection of the territory or domestic population of the United States, or of infrastructure or other assets of the United States determined by the Secretary of Defense as being critical to national security, from a threat or aggression against the United States.';

// Form 108 (form_b108.pdf, 12/15), asked on Your Plans (forms step 4e, E6, R-FORM-WORDS). Copied
// from the template's text layer, its line breaks joined; test_form_108_frontend_copy.py finds
// each on the template.
// DRAFT: counsel C-37
export const FORM_108_TITLE = 'Statement of Intention for Individuals Filing Under Chapter 7';
// Page 1's instructions, the deadline sentence whole (E6), shown as the form's words
// DRAFT: counsel C-37
export const FORM_108_DEADLINE =
  'You must file this form with the court within 30 days after you file your bankruptcy petition or by the date set for the meeting of creditors, whichever is earlier, unless the court extends the time for cause.';
// DRAFT: counsel C-37
export const FORM_108_PART_1_HEADING = 'Part 1: List Your Creditors Who Have Secured Claims';
// Part 1's column head over the four choices
// DRAFT: counsel C-37
export const FORM_108_INTENTION_QUESTION =
  'What do you intend to do with the property that secures a debt?';
// The four choices as printed, in the form's order, keyed by the answer each one is
// DRAFT: counsel C-37
export const FORM_108_INTENTIONS: Record<Exclude<Intention, 'undecided'>, string> = {
  surrender: 'Surrender the property.',
  retain_redeem: 'Retain the property and redeem it.',
  retain_reaffirm: 'Retain the property and enter into a Reaffirmation Agreement.',
  retain_explain: 'Retain the property and [explain]:',
};
// Part 1's column head over the exempt box
// DRAFT: counsel C-37
export const FORM_108_EXEMPT_QUESTION = 'Did you claim the property as exempt on Schedule C?';
// DRAFT: counsel C-37
export const FORM_108_CREDITOR_LABEL = 'Creditor’s name:';
// DRAFT: counsel C-37
export const FORM_108_PROPERTY_LABEL = 'Description of property securing debt:';
// DRAFT: counsel C-37
export const FORM_108_PART_2_HEADING = 'Part 2: List Your Unexpired Personal Property Leases';
// Part 2's sentence, its citation included
// DRAFT: counsel C-37
export const FORM_108_ASSUME_SENTENCE =
  'You may assume an unexpired personal property lease if the trustee does not assume it. 11 U.S.C. § 365(p)(2).';
// Part 2's column head
// DRAFT: counsel C-37
export const FORM_108_ASSUMED_QUESTION = 'Will the lease be assumed?';
// Its two answers, in the form's order
// DRAFT: counsel C-37
export const FORM_108_ASSUMED: Record<'no' | 'yes', string> = {
  no: 'No',
  yes: 'Yes',
};
// DRAFT: counsel C-37
export const FORM_108_LESSOR_LABEL = 'Lessor’s name:';
// DRAFT: counsel C-37
export const FORM_108_LEASED_PROPERTY_LABEL = 'Description of leased property:';

// The statutes' own words under each choice's "What does … mean on this form?" on Your Plans (4e,
// E2, 4e-R7), with their citations; pinned word for word by PlansStep.test.tsx. Each is pasted
// from its uscode.house.gov page, fetched 2026-11-24, re-check before 2027-11-24. One rule for all
// four, taken from the approved words (owner-copy.md "Form words": "(a) The debtor shall—",
// "(2) if an individual…", "(2)(A) If the debtor…"): the page's U+2060 word joiner (before each
// em dash) is removed, an enumerator's U+00A0 and space before its words ("(a)&nbsp; The") read
// as one space, a lone U+00A0 between stacked enumerators ("(2)&nbsp;(A)") reads as nothing, and
// each paragraph (one <p> on the page) is one line.
// https://uscode.house.gov/us/usc/t11/s521 (R-521-LEAD: what makes (A) a sentence; "[…]" where
// text is left out)
// The signing and filing guide cites Cornell LII's copy [S10]: https://www.law.cornell.edu/uscode/text/11/521
// DRAFT: counsel C-37
export const STATUTE_521_A_2_A_CITATION = '11 U.S.C. § 521(a)(2)(A)';
// DRAFT: counsel C-37
export const STATUTE_521_A_2_A =
  '(a) The debtor shall—\n[…]\n(2) if an individual debtor’s schedule of assets and liabilities includes debts which are secured by property of the estate—\n(A) within thirty days after the date of the filing of a petition under chapter 7 of this title or on or before the date of the meeting of creditors, whichever is earlier, or within such additional time as the court, for cause, within such period fixes, file with the clerk a statement of his intention with respect to the retention or surrender of such property and, if applicable, specifying that such property is claimed as exempt, that the debtor intends to redeem such property, or that the debtor intends to reaffirm debts secured by such property; and\n[…]';
// https://uscode.house.gov/us/usc/t11/s722, whole
// DRAFT: counsel C-37
export const STATUTE_722_CITATION = '11 U.S.C. § 722';
// DRAFT: counsel C-37
export const STATUTE_722 =
  'An individual debtor may, whether or not the debtor has waived the right to redeem under this section, redeem tangible personal property intended primarily for personal, family, or household use, from a lien securing a dischargeable consumer debt, if such property is exempted under section 522 of this title or has been abandoned under section 554 of this title, by paying the holder of such lien the amount of the allowed secured claim of such holder that is secured by such lien in full at the time of redemption.';
// https://uscode.house.gov/us/usc/t11/s524, subsection (c) whole
// DRAFT: counsel C-37
export const STATUTE_524_C_CITATION = '11 U.S.C. § 524(c)';
// DRAFT: counsel C-37
export const STATUTE_524_C =
  '(c) An agreement between a holder of a claim and the debtor, the consideration for which, in whole or in part, is based on a debt that is dischargeable in a case under this title is enforceable only to any extent enforceable under applicable nonbankruptcy law, whether or not discharge of such debt is waived, only if—\n(1) such agreement was made before the granting of the discharge under section 727, 1141, 1192, 1228, or 1328 of this title;\n(2) the debtor received the disclosures described in subsection (k) at or before the time at which the debtor signed the agreement;\n(3) such agreement has been filed with the court and, if applicable, accompanied by a declaration or an affidavit of the attorney that represented the debtor during the course of negotiating an agreement under this subsection, which states that—\n(A) such agreement represents a fully informed and voluntary agreement by the debtor;\n(B) such agreement does not impose an undue hardship on the debtor or a dependent of the debtor; and\n(C) the attorney fully advised the debtor of the legal effect and consequences of—\n(i) an agreement of the kind specified in this subsection; and\n(ii) any default under such an agreement;\n(4) the debtor has not rescinded such agreement at any time prior to discharge or within sixty days after such agreement is filed with the court, whichever occurs later, by giving notice of rescission to the holder of such claim;\n(5) the provisions of subsection (d) of this section have been complied with; and\n(6)(A) in a case concerning an individual who was not represented by an attorney during the course of negotiating an agreement under this subsection, the court approves such agreement as—\n(i) not imposing an undue hardship on the debtor or a dependent of the debtor; and\n(ii) in the best interest of the debtor.\n(B) Subparagraph (A) shall not apply to the extent that such debt is a consumer debt secured by real property.';
// https://uscode.house.gov/us/usc/t11/s365, subsection (p) paragraph (2) whole
// DRAFT: counsel C-37
export const STATUTE_365_P_2_CITATION = '11 U.S.C. § 365(p)(2)';
// DRAFT: counsel C-37
export const STATUTE_365_P_2 =
  '(2)(A) If the debtor in a case under chapter 7 is an individual, the debtor may notify the creditor in writing that the debtor desires to assume the lease. Upon being so notified, the creditor may, at its option, notify the debtor that it is willing to have the lease assumed by the debtor and may condition such assumption on cure of any outstanding default on terms set by the contract.\n(B) If, not later than 30 days after notice is provided under subparagraph (A), the debtor notifies the lessor in writing that the lease is assumed, the liability under the lease will be assumed by the debtor and not by the estate.\n(C) The stay under section 362 and the injunction under section 524(a)(2) shall not be violated by notification of the debtor and negotiation of cure under this subsection.';

// The signing and filing guide's statutes (Cornell LII, 11 U.S.C. § 521 [S10], § 362 [S25]; the
// sources record, guideSources.ts, holds the links). Same form as the four above: "(a) The
// debtor shall—", "[…]" where text is left out, one paragraph a line.
// Cornell LII, 11 U.S.C. § 521 [S10]
export const STATUTE_521_A_2_B_CITATION = '11 U.S.C. § 521(a)(2)(B)';
// Cornell LII, 11 U.S.C. § 521 [S10], subsection (a)(2)(B)
export const STATUTE_521_A_2_B =
  '(a) The debtor shall—\n[…]\n(2) if an individual debtor’s schedule of assets and liabilities includes debts which are secured by property of the estate—\n[…]\n(B) within 30 days after the first date set for the meeting of creditors under section 341(a), or within such additional time as the court, for cause, within such 30-day period fixes, perform his intention with respect to such property, as specified by subparagraph (A) of this paragraph;\n[…]';
// Cornell LII, 11 U.S.C. § 521 [S10]
export const STATUTE_521_A_6_CITATION = '11 U.S.C. § 521(a)(6)';
// Cornell LII, 11 U.S.C. § 521 [S10], subsection (a)(6) and the closing paragraph of subsection (a)
export const STATUTE_521_A_6 =
  '(a) The debtor shall—\n[…]\n(6) in a case under chapter 7 of this title in which the debtor is an individual, not retain possession of personal property as to which a creditor has an allowed claim for the purchase price secured in whole or in part by an interest in such personal property unless the debtor, not later than 45 days after the first meeting of creditors under section 341(a), either—\n(A) enters into an agreement with the creditor pursuant to section 524(c) with respect to the claim secured by such property; or\n(B) redeems such property from the security interest pursuant to section 722; and\n[…]\nIf the debtor fails to so act within the 45-day period referred to in paragraph (6), the stay under section 362(a) is terminated with respect to the personal property of the estate or of the debtor which is affected, such property shall no longer be property of the estate, and the creditor may take whatever action as to such property as is permitted by applicable nonbankruptcy law, unless the court determines on the motion of the trustee filed before the expiration of such 45-day period, and after notice and a hearing, that such property is of consequential value or benefit to the estate, orders appropriate adequate protection of the creditor’s interest, and orders the debtor to deliver any collateral in the debtor’s possession to the trustee.';
// Cornell LII, 11 U.S.C. § 362 [S25]
export const STATUTE_362_H_CITATION = '11 U.S.C. § 362(h)';
// Cornell LII, 11 U.S.C. § 362 [S25], subsection (h) whole
export const STATUTE_362_H =
  '(h)(1) In a case in which the debtor is an individual, the stay provided by subsection (a) is terminated with respect to personal property of the estate or of the debtor securing in whole or in part a claim, or subject to an unexpired lease, and such personal property shall no longer be property of the estate if the debtor fails within the applicable time set by section 521(a)(2)—\n(A) to file timely any statement of intention required under section 521(a)(2) with respect to such personal property or to indicate in such statement that the debtor will either surrender such personal property or retain it and, if retaining such personal property, either redeem such personal property pursuant to section 722, enter into an agreement of the kind specified in section 524(c) applicable to the debt secured by such personal property, or assume such unexpired lease pursuant to section 365(p) if the trustee does not do so, as applicable; and\n(B) to take timely the action specified in such statement, as it may be amended before expiration of the period for taking action, unless such statement specifies the debtor’s intention to reaffirm such debt on the original contract terms and the creditor refuses to agree to the reaffirmation on such terms.\n(2) Paragraph (1) does not apply if the court determines, on the motion of the trustee filed before the expiration of the applicable time set by section 521(a)(2), after notice and a hearing, that such personal property is of consequential value or benefit to the estate, and orders appropriate adequate protection of the creditor’s interest, and orders the debtor to deliver any collateral in the debtor’s possession to the trustee. If the court does not so determine, the stay provided by subsection (a) shall terminate upon the conclusion of the hearing on the motion.';

// Form 107 (b_107_0425-form.pdf, 04/25), asked on step 10, The last few years, part 1 (forms step
// 4f-ii, R-FORM-WORDS). Copied from the template's text layer, whitespace collapsed, apostrophes as
// printed (U+2019); test_form_107_words.py finds each on the page named above it.
// Page 1
// DRAFT: counsel C-41
export const FORM_107_INSTRUCTION = 'Be as complete and accurate as possible.';
// Page 1
// DRAFT: counsel C-41
export const FORM_107_PART_1 =
  'Part 1: Give Details About Your Marital Status and Where You Lived Before';
// Page 1
// DRAFT: counsel C-41
export const FORM_107_PART_2 = 'Part 2: Explain the Sources of Your Income';
// Page 3
// DRAFT: counsel C-41
export const FORM_107_PART_3 =
  'Part 3: List Certain Payments You Made Before You Filed for Bankruptcy';
// Page 5
// DRAFT: counsel C-41
export const FORM_107_PART_4 = 'Part 4: Identify Legal Actions, Repossessions, and Foreclosures';
// Page 1
// DRAFT: counsel C-41
export const FORM_107_LINE_2 =
  'During the last 3 years, have you lived anywhere other than where you live now?';
// Page 1
// DRAFT: counsel C-41
export const FORM_107_LINE_2_YES =
  'List all of the places you lived in the last 3 years. Do not include where you live now.';
// Page 1
// DRAFT: counsel C-41
export const FORM_107_DATES_LIVED = 'Dates Debtor 1 lived there';
// Page 1
// DRAFT: counsel C-41
export const FORM_107_FROM = 'From';
// Page 1
// DRAFT: counsel C-41
export const FORM_107_TO = 'To';
// Page 3
// DRAFT: counsel C-41
export const FORM_107_CREDITOR_NAME = 'Creditor’s Name';
// Page 4
// DRAFT: counsel C-41
export const FORM_107_INSIDER_NAME = 'Insider’s Name';
// Page 5
// DRAFT: counsel C-41
export const FORM_107_COURT_NAME = 'Court Name';
// Page 2
// DRAFT: counsel C-41
export const FORM_107_LINE_4 =
  'Did you have any income from employment or from operating a business during this year or the two previous calendar years?';
// Page 2
// DRAFT: counsel C-41
export const FORM_107_LINE_4_HELP =
  'Fill in the total amount of income you received from all jobs and all businesses, including part-time activities.';
// Page 2
// DRAFT: counsel C-41
export const FORM_107_PERIOD_CURRENT =
  'From January 1 of current year until the date you filed for bankruptcy:';
// Page 2
// DRAFT: counsel C-41
export const FORM_107_PERIOD_LAST = 'For last calendar year:';
// Page 2
// DRAFT: counsel C-41
export const FORM_107_PERIOD_PRIOR = 'For the calendar year before that:';
// Page 2
// DRAFT: counsel C-41
export const FORM_107_WAGES = 'Wages, commissions, bonuses, tips';
// Page 2
// DRAFT: counsel C-41
export const FORM_107_BUSINESS = 'Operating a business';
// Page 2
// DRAFT: counsel C-41
export const FORM_107_LINE_5 =
  'Did you receive any other income during this year or the two previous calendar years?';
// Page 2
// DRAFT: counsel C-41
export const FORM_107_LINE_5_HELP =
  'Include income regardless of whether that income is taxable. Examples of other income are alimony; child support; Social Security, unemployment, and other public benefit payments; pensions; rental income; interest; dividends; money collected from lawsuits; royalties; and gambling and lottery winnings.';
// Page 2
// DRAFT: counsel C-41
export const FORM_107_LINE_5_LIST =
  'List each source and the gross income from each source separately. Do not include income that you listed in line 4.';
// Page 2
// DRAFT: counsel C-41
export const FORM_107_COL_SOURCES = 'Sources of income';
// Page 2
// DRAFT: counsel C-41
export const FORM_107_COL_GROSS_EACH = 'Gross income from each source';
// Page 3
// DRAFT: counsel C-41
export const FORM_107_LINE_6_CONSUMER =
  'During the 90 days before you filed for bankruptcy, did you pay any creditor a total of $600 or more?';
// Page 3
// DRAFT: counsel C-41
export const FORM_107_LINE_6_CONSUMER_YES =
  'List below each creditor to whom you paid a total of $600 or more and the total amount you paid that creditor. Do not include payments for domestic support obligations, such as child support and alimony. Also, do not include payments to an attorney for this bankruptcy case.';
// Page 3
// DRAFT: counsel C-41
export const FORM_107_LINE_6_OTHER =
  'During the 90 days before you filed for bankruptcy, did you pay any creditor a total of $8,575* or more?';
// Page 3
// DRAFT: counsel C-41
export const FORM_107_LINE_6_OTHER_YES =
  'List below each creditor to whom you paid a total of $8,575* or more in one or more payments and the total amount you paid that creditor. Do not include payments for domestic support obligations, such as child support and alimony. Also, do not include payments to an attorney for this bankruptcy case.';
// Page 3
// DRAFT: counsel C-41
export const FORM_107_LINE_6_FOOTNOTE =
  '* Subject to adjustment on 4/01/28 and every 3 years after that for cases filed on or after the date of adjustment.';
// Page 3
// DRAFT: counsel C-41
export const FORM_107_PAID_FOR = 'Was this payment for…';
// Page 3, the form's order
// DRAFT: counsel C-41
export const FORM_107_L6_TICKS = [
  'Mortgage',
  'Car',
  'Credit card',
  'Loan repayment',
  'Suppliers or vendors',
  'Other',
];
// Page 3
// DRAFT: counsel C-41
export const FORM_107_COL_DATES = 'Dates of payment';
// Page 3
// DRAFT: counsel C-41
export const FORM_107_COL_PAID = 'Total amount paid';
// Page 3
// DRAFT: counsel C-41
export const FORM_107_COL_OWED = 'Amount you still owe';
// Page 4
// DRAFT: counsel C-41
export const FORM_107_LINE_7 =
  'Within 1 year before you filed for bankruptcy, did you make a payment on a debt you owed anyone who was an insider?';
// Page 4
// DRAFT: counsel C-41
export const FORM_107_INSIDERS =
  'Insiders include your relatives; any general partners; relatives of any general partners; partnerships of which you are a general partner; corporations of which you are an officer, director, person in control, or owner of 20% or more of their voting securities; and any managing agent, including one for a business you operate as a sole proprietor. 11 U.S.C. § 101.';
// Page 4
// DRAFT: counsel C-41
export const FORM_107_LINE_7_INCLUDE =
  'Include payments for domestic support obligations, such as child support and alimony.';
// Page 4
// DRAFT: counsel C-41
export const FORM_107_LINE_8 =
  'Within 1 year before you filed for bankruptcy, did you make any payments or transfer any property on account of a debt that benefited an insider?';
// Page 4
// DRAFT: counsel C-41
export const FORM_107_LINE_8_INCLUDE =
  'Include payments on debts guaranteed or cosigned by an insider.';
// Page 4
// DRAFT: counsel C-41
export const FORM_107_COL_REASON = 'Reason for this payment';
// Page 4
// DRAFT: counsel C-41
export const FORM_107_REASON_L8 = 'Include creditor’s name';
// Page 5
// DRAFT: counsel C-41
export const FORM_107_LINE_9 =
  'Within 1 year before you filed for bankruptcy, were you a party in any lawsuit, court action, or administrative proceeding?';
// Page 5
// DRAFT: counsel C-41
export const FORM_107_LINE_9_LIST =
  'List all such matters, including personal injury cases, small claims actions, divorces, collection suits, paternity actions, support or custody modifications, and contract disputes.';
// Page 5
// DRAFT: counsel C-41
export const FORM_107_COL_CASE_TITLE = 'Case title';
// Page 5
// DRAFT: counsel C-41
export const FORM_107_COL_CASE_NUMBER = 'Case number';
// Page 5
// DRAFT: counsel C-41
export const FORM_107_COL_NATURE = 'Nature of the case';
// Page 5
// DRAFT: counsel C-41
export const FORM_107_COL_COURT = 'Court or agency';
// Page 5
// DRAFT: counsel C-41
export const FORM_107_COL_STATUS = 'Status of the case';
// Page 5, the form's order
// DRAFT: counsel C-41
export const FORM_107_STATUSES = ['Pending', 'On appeal', 'Concluded'];
// Page 5
// DRAFT: counsel C-41
export const FORM_107_LINE_10 =
  'Within 1 year before you filed for bankruptcy, was any of your property repossessed, foreclosed, garnished, attached, seized, or levied?';
// Page 5
// DRAFT: counsel C-41
export const FORM_107_LINE_10_HELP = 'Check all that apply and fill in the details below.';
// Page 5
// DRAFT: counsel C-41
export const FORM_107_COL_PROPERTY = 'Describe the property';
// Page 5
// DRAFT: counsel C-41
export const FORM_107_COL_DATE = 'Date';
// Page 5
// DRAFT: counsel C-41
export const FORM_107_COL_VALUE = 'Value of the property';
// Page 5
// DRAFT: counsel C-41
export const FORM_107_COL_WHAT_HAPPENED = 'Explain what happened';
// Page 5, the form's order
// DRAFT: counsel C-41
export const FORM_107_L10_TICKS = [
  'Property was repossessed.',
  'Property was foreclosed.',
  'Property was garnished.',
  'Property was attached, seized, or levied.',
];
// Page 6
// DRAFT: counsel C-41
export const FORM_107_LINE_11 =
  'Within 90 days before you filed for bankruptcy, did any creditor, including a bank or financial institution, set off any amounts from your accounts or refuse to make a payment because you owed a debt?';
// Page 6
// DRAFT: counsel C-41
export const FORM_107_COL_ACTION = 'Describe the action the creditor took';
// Page 6
// DRAFT: counsel C-41
export const FORM_107_COL_ACTION_DATE = 'Date action was taken';
// Page 6
// DRAFT: counsel C-41
export const FORM_107_COL_AMOUNT = 'Amount';
// Page 6
// DRAFT: counsel C-41
export const FORM_107_COL_LAST_4 = 'Last 4 digits of account number';
// Page 6
// DRAFT: counsel C-41
export const FORM_107_LINE_12 =
  'Within 1 year before you filed for bankruptcy, was any of your property in the possession of an assignee for the benefit of creditors, a court-appointed receiver, a custodian, or another official?';

// Page 6
// DRAFT: counsel C-41
export const FORM_107_PART_5 = 'Part 5: List Certain Gifts and Contributions';
// Page 7
// DRAFT: counsel C-41
export const FORM_107_PART_6 = 'Part 6: List Certain Losses';
// Page 7
// DRAFT: counsel C-41
export const FORM_107_PART_7 = 'Part 7: List Certain Payments or Transfers';
// Page 9
// DRAFT: counsel C-41
export const FORM_107_PART_8 =
  'Part 8: List Certain Financial Accounts, Instruments, Safe Deposit Boxes, and Storage Units';
// Page 10
// DRAFT: counsel C-41
export const FORM_107_PART_9 = 'Part 9: Identify Property You Hold or Control for Someone Else';
// Page 10
// DRAFT: counsel C-41
export const FORM_107_PART_10 = 'Part 10: Give Details About Environmental Information';
// Page 11
// DRAFT: counsel C-41
export const FORM_107_PART_11 =
  'Part 11: Give Details About Your Business or Connections to Any Business';
// Page 6
// DRAFT: counsel C-41
export const FORM_107_LINE_13 =
  'Within 2 years before you filed for bankruptcy, did you give any gifts with a total value of more than $600 per person?';
// Page 6
// DRAFT: counsel C-41
export const FORM_107_LINE_13_YES = 'Fill in the details for each gift.';
// Page 7
// DRAFT: counsel C-41
export const FORM_107_LINE_14 =
  'Within 2 years before you filed for bankruptcy, did you give any gifts or contributions with a total value of more than $600 to any charity?';
// Page 7
// DRAFT: counsel C-41
export const FORM_107_LINE_14_YES = 'Fill in the details for each gift or contribution.';
// Page 7
// DRAFT: counsel C-41
export const FORM_107_LINE_15 =
  'Within 1 year before you filed for bankruptcy or since you filed for bankruptcy, did you lose anything because of theft, fire, other disaster, or gambling?';
// Page 7
// DRAFT: counsel C-41
export const FORM_107_LINE_16 =
  'Within 1 year before you filed for bankruptcy, did you or anyone else acting on your behalf pay or transfer any property to anyone you consulted about seeking bankruptcy or preparing a bankruptcy petition?';
// Page 7
// DRAFT: counsel C-41
export const FORM_107_LINE_16_INCLUDE =
  'Include any attorneys, bankruptcy petition preparers, or credit counseling agencies for services required in your bankruptcy.';
// Page 8
// DRAFT: counsel C-41
export const FORM_107_LINE_17 =
  'Within 1 year before you filed for bankruptcy, did you or anyone else acting on your behalf pay or transfer any property to anyone who promised to help you deal with your creditors or to make payments to your creditors?';
// Page 8
// DRAFT: counsel C-41
export const FORM_107_LINE_17_INCLUDE =
  'Do not include any payment or transfer that you listed on line 16.';
// Page 8
// DRAFT: counsel C-41
export const FORM_107_LINE_18 =
  'Within 2 years before you filed for bankruptcy, did you sell, trade, or otherwise transfer any property to anyone, other than property transferred in the ordinary course of your business or financial affairs?';
// Page 8
// DRAFT: counsel C-41
export const FORM_107_LINE_18_INCLUDE =
  'Include both outright transfers and transfers made as security (such as the granting of a security interest or mortgage on your property). Do not include gifts and transfers that you have already listed on this statement.';
// Page 9
// DRAFT: counsel C-41
export const FORM_107_LINE_19 =
  'Within 10 years before you filed for bankruptcy, did you transfer any property to a self-settled trust or similar device of which you are a beneficiary? (These are often called asset-protection devices.)';
// Page 9
// DRAFT: counsel C-41
export const FORM_107_LINE_20 =
  'Within 1 year before you filed for bankruptcy, were any financial accounts or instruments held in your name, or for your benefit, closed, sold, moved, or transferred?';
// Page 9
// DRAFT: counsel C-41
export const FORM_107_LINE_20_INCLUDE =
  'Include checking, savings, money market, or other financial accounts; certificates of deposit; shares in banks, credit unions, brokerage houses, pension funds, cooperatives, associations, and other financial institutions.';
// Page 9
// DRAFT: counsel C-41
export const FORM_107_LINE_21 =
  'Do you now have, or did you have within 1 year before you filed for bankruptcy, any safe deposit box or other depository for securities, cash, or other valuables?';
// Page 10
// DRAFT: counsel C-41
export const FORM_107_LINE_22 =
  'Have you stored property in a storage unit or place other than your home within 1 year before you filed for bankruptcy?';
// Page 10
// DRAFT: counsel C-41
export const FORM_107_LINE_23 =
  'Do you hold or control any property that someone else owns? Include any property you borrowed from, are storing for, or hold in trust for someone.';
// Page 10
// DRAFT: counsel C-41
export const FORM_107_LINE_24 =
  'Has any governmental unit notified you that you may be liable or potentially liable under or in violation of an environmental law?';
// Page 11
// DRAFT: counsel C-41
export const FORM_107_LINE_25 =
  'Have you notified any governmental unit of any release of hazardous material?';
// Page 11
// DRAFT: counsel C-41
export const FORM_107_LINE_26 =
  'Have you been a party in any judicial or administrative proceeding under any environmental law? Include settlements and orders.';
// Page 11
// DRAFT: counsel C-41
export const FORM_107_LINE_27 =
  'Within 4 years before you filed for bankruptcy, did you own a business or have any of the following connections to any business?';
// Page 11
// DRAFT: counsel C-41
export const FORM_107_LINE_27_NO = 'None of the above applies.';
// Page 11
// DRAFT: counsel C-41
export const FORM_107_LINE_27_YES =
  'Check all that apply above and fill in the details below for each business.';
// Page 12
// DRAFT: counsel C-41
export const FORM_107_LINE_28 =
  'Within 2 years before you filed for bankruptcy, did you give a financial statement to anyone about your business? Include all financial institutions, creditors, or other parties.';
// Page 12
// DRAFT: counsel C-41
export const FORM_107_LINE_28_YES = 'Fill in the details below.';
// Page 10
// DRAFT: counsel C-41
export const FORM_107_PART_10_LEAD = 'For the purpose of Part 10, the following definitions apply:';
// Page 10
// DRAFT: counsel C-41
export const FORM_107_DEF_ENVIRONMENTAL_LAW =
  'Environmental law means any federal, state, or local statute or regulation concerning pollution, contamination, releases of hazardous or toxic substances, wastes, or material into the air, land, soil, surface water, groundwater, or other medium, including statutes or regulations controlling the cleanup of these substances, wastes, or material.';
// Page 10
// DRAFT: counsel C-41
export const FORM_107_DEF_SITE =
  'Site means any location, facility, or property as defined under any environmental law, whether you now own, operate, or utilize it or used to own, operate, or utilize it, including disposal sites.';
// Page 10
// DRAFT: counsel C-41
export const FORM_107_DEF_HAZARDOUS =
  'Hazardous material means anything an environmental law defines as a hazardous waste, hazardous substance, toxic substance, hazardous material, pollutant, contaminant, or similar term.';
// Page 10
// DRAFT: counsel C-41
export const FORM_107_PART_10_REPORT =
  'Report all notices, releases, and proceedings that you know about, regardless of when they occurred.';
// Page 6
// DRAFT: counsel C-41
export const FORM_107_GIFTS_HEAD = 'Gifts with a total value of more than $600 per person';
// Page 7
// DRAFT: counsel C-41
export const FORM_107_CHARITY_HEAD =
  'Gifts or contributions to charities that total more than $600';
// Page 6
// DRAFT: counsel C-41
export const FORM_107_GIFT_PERSON = 'Person to Whom You Gave the Gift';
// Page 6
// DRAFT: counsel C-41
export const FORM_107_COL_GIFTS = 'Describe the gifts';
// Page 6
// DRAFT: counsel C-41
export const FORM_107_COL_GIFT_DATES = 'Dates you gave the gifts';
// Page 6
// DRAFT: counsel C-41
export const FORM_107_VALUE = 'Value';
// Page 6
// DRAFT: counsel C-41
export const FORM_107_RELATIONSHIP = 'Person’s relationship to you';
// Page 7
// DRAFT: counsel C-41
export const FORM_107_CHARITY_NAME = 'Charity’s Name';
// Page 7
// DRAFT: counsel C-41
export const FORM_107_COL_CONTRIBUTED = 'Describe what you contributed';
// Page 7
// DRAFT: counsel C-41
export const FORM_107_COL_CONTRIBUTED_DATE = 'Date you contributed';
// Page 7
// DRAFT: counsel C-41
export const FORM_107_COL_LOSS = 'Describe the property you lost and how the loss occurred';
// Page 7
// DRAFT: counsel C-41
export const FORM_107_COL_INSURANCE = 'Describe any insurance coverage for the loss';
// Page 7
// DRAFT: counsel C-41
export const FORM_107_INSURANCE_HELP =
  'Include the amount that insurance has paid. List pending insurance claims on line 33 of Schedule A/B: Property.';
// Page 7
// DRAFT: counsel C-41
export const FORM_107_COL_LOSS_DATE = 'Date of your loss';
// Page 7
// DRAFT: counsel C-41
export const FORM_107_COL_LOSS_VALUE = 'Value of property lost';
// Page 7
// DRAFT: counsel C-41
export const FORM_107_PERSON_PAID = 'Person Who Was Paid';
// Page 7
// DRAFT: counsel C-41
export const FORM_107_EMAIL = 'Email or website address';
// Page 7
// DRAFT: counsel C-41
export const FORM_107_COL_TRANSFERRED = 'Description and value of any property transferred';
// Page 7
// DRAFT: counsel C-41
export const FORM_107_COL_PAYMENT_DATE = 'Date payment or transfer was made';
// Page 7
// DRAFT: counsel C-41
export const FORM_107_COL_PAYMENT_AMOUNT = 'Amount of payment';
// Page 7
// DRAFT: counsel C-41
export const FORM_107_PAYER = 'Person Who Made the Payment, if Not You';
// Page 8
// DRAFT: counsel C-41
export const FORM_107_TRANSFEREE = 'Person Who Received Transfer';
// Page 8
// DRAFT: counsel C-41
export const FORM_107_COL_PROPERTY_TRANSFERRED = 'Description and value of property transferred';
// Page 8
// DRAFT: counsel C-41
export const FORM_107_COL_EXCHANGE =
  'Describe any property or payments received or debts paid in exchange';
// Page 8
// DRAFT: counsel C-41
export const FORM_107_COL_TRANSFER_DATE = 'Date transfer was made';
// Page 9
// DRAFT: counsel C-41
export const FORM_107_TRUST_NAME = 'Name of trust';
// Page 9
// DRAFT: counsel C-41
export const FORM_107_COL_TRUST_PROPERTY = 'Description and value of the property transferred';
// Page 9
// DRAFT: counsel C-41
export const FORM_107_INSTITUTION_NAME = 'Name of Financial Institution';
// Page 9
// DRAFT: counsel C-41
export const FORM_107_COL_ACCOUNT_TYPE = 'Type of account or instrument';
// Page 9
// DRAFT: counsel C-41
export const FORM_107_L20_KINDS = ['Checking', 'Savings', 'Money market', 'Brokerage', 'Other'];
// Page 9
// DRAFT: counsel C-41
export const FORM_107_COL_ACCOUNT_DATE = 'Date account was closed, sold, moved, or transferred';
// Page 9
// DRAFT: counsel C-41
export const FORM_107_COL_LAST_BALANCE = 'Last balance before closing or transfer';
// Page 9
// DRAFT: counsel C-41
export const FORM_107_ACCESS_21 = 'Who else had access to it?';
// Page 9
// DRAFT: counsel C-41
export const FORM_107_COL_CONTENTS = 'Describe the contents';
// Page 9
// DRAFT: counsel C-41
export const FORM_107_STILL_HAVE = 'Do you still have it?';
// Page 10
// DRAFT: counsel C-41
export const FORM_107_STORAGE_NAME = 'Name of Storage Facility';
// Page 10
// DRAFT: counsel C-41
export const FORM_107_ACCESS_22 = 'Who else has or had access to it?';
// Page 10
// DRAFT: counsel C-41
export const FORM_107_OWNER_NAME = 'Owner’s Name';
// Page 10
// DRAFT: counsel C-41
export const FORM_107_WHERE_PROPERTY = 'Where is the property?';
// Page 10
// DRAFT: counsel C-41
export const FORM_107_SITE_NAME = 'Name of site';
// Page 10
// DRAFT: counsel C-41
export const FORM_107_GOVERNMENTAL_UNIT = 'Governmental unit';
// Page 10
// DRAFT: counsel C-41
export const FORM_107_ENVIRONMENTAL_LAW = 'Environmental law, if you know it';
// Page 10
// DRAFT: counsel C-41
export const FORM_107_NOTICE_DATE = 'Date of notice';
// Page 11
// DRAFT: counsel C-41
export const FORM_107_L26_STATUSES = ['Pending', 'On appeal', 'Concluded'];
// Page 11
// DRAFT: counsel C-41
export const FORM_107_L27_CONNECTIONS = [
  'A sole proprietor or self-employed in a trade, profession, or other activity, either full-time or part-time',
  'A member of a limited liability company (LLC) or limited liability partnership (LLP)',
  'A partner in a partnership',
  'An officer, director, or managing executive of a corporation',
  'An owner of at least 5% of the voting or equity securities of a corporation',
];
// Page 11
// DRAFT: counsel C-41
export const FORM_107_BUSINESS_NAME = 'Business Name';
// Page 11
// DRAFT: counsel C-41
export const FORM_107_COL_BUSINESS_NATURE = 'Describe the nature of the business';
// Page 11
// DRAFT: counsel C-41
export const FORM_107_EIN = 'Employer Identification number';
// Page 11
// DRAFT: counsel C-41
export const FORM_107_EIN_WARNING = 'Do not include Social Security number or ITIN.';
// Page 11
// DRAFT: counsel C-41
export const FORM_107_ACCOUNTANT = 'Name of accountant or bookkeeper';
// Page 11
// DRAFT: counsel C-41
export const FORM_107_DATES_EXISTED = 'Dates business existed';
// Page 12
// DRAFT: counsel C-41
export const FORM_107_NAME = 'Name';
// Page 12
// DRAFT: counsel C-41
export const FORM_107_DATE_ISSUED = 'Date issued';
// Page 12
// DRAFT: counsel C-41
export const FORM_107_DATE_FORMAT = 'MM / DD / YYYY';
// Page 12, the question check29 answers, through the schema's attached_pages (4i-i, I11)
export const FORM_107_ATTACHED_PAGES =
  'Did you attach additional pages to Your Statement of Financial Affairs for Individuals Filing for Bankruptcy (Official Form 107)?';

// The two definitions step 10 shows under "What does … mean on this form?" (4f-ii, F2, R-29),
// pinned word for word by affairs-form-words.test.ts. Both fetched 2026-11-28, re-check before
// 2027-11-28.
// https://uscode.house.gov/us/usc/t11/s101, paragraph (11) whole, current through Public Law
// 119-149 (November 23, 2026), under 4e's rule above: the page's U+2060 word joiner removed, an
// enumerator's U+00A0 and space read as one space, each paragraph (one <p>) one line.
// DRAFT: counsel C-41
export const STATUTE_101_11 =
  '(11) The term “custodian” means—\n(A) receiver or trustee of any of the property of the debtor, appointed in a case or proceeding not under this title;\n(B) assignee under a general assignment for the benefit of the debtor’s creditors; or\n(C) trustee, receiver, or agent under applicable law, or under a contract, that is appointed or authorized to take charge of property of the debtor for the purpose of enforcing a lien against such property, or for the purpose of general administration of such property for the benefit of the debtor’s creditors.';
// DRAFT: counsel C-41
export const STATUTE_101_11_CITATION = '11 U.S.C. § 101(11)';
// The Garnishment entry of "Instructions for Bankruptcy Forms for Individuals" (December 2015, Rev.
// April 2025), https://www.uscourts.gov/sites/default/files/2025-04/instructions-individuals-2025-04v2-instructions.pdf,
// fetched 2026-11-28, sha256 f1b807320b68382d17eb8f875ad24fd5d71a13764fdf98a85d85d9efe3bacec2,
// printed page 42 (PDF page 48). The whole entry, both its sentences, as owner F2 quotes it
// (FR-GARNISH), re-read from that file on 2026-11-29.
// DRAFT: counsel C-41
export const GARNISHMENT_GLOSSARY =
  'A procedure by which a creditor can reach money of yours that is in the hands of a third party to satisfy a debt. Garnishments are sometimes used by creditors to obtain money from your wages or bank account.';
// DRAFT: counsel C-41
export const GARNISHMENT_GLOSSARY_CITATION =
  'Instructions for Bankruptcy Forms for Individuals, Glossary, page 42';

// Form 122A-2's title, page 1
export const FORM_122A2_TITLE = 'Form 122A-2: Chapter 7 Means Test Calculation';
// Part 2's note on whom "you" means, page 3
export const FORM_122A2_PART_2_YOU =
  'Whenever this part of the form refers to you, it means both you and your spouse if Column B of Form 122A-1 is filled in.';
// Part 2's note on line 3 and lines 5 and 6 of Form 122A-1, page 3
export const FORM_122A2_PART_2_LINE_3 =
  "Do not deduct any amounts that you subtracted from your spouse's income in line 3 and do not deduct any operating expenses that you subtracted from income in lines 5 and 6 of Form 122A-1.";
// Part 2's note on expenses that differ from month to month, page 3
export const FORM_122A2_PART_2_AVERAGE =
  'If your expenses differ from month to month, enter the average expense.';
// Line 3, the question as printed
export const FORM_122A2_LINE_3_QUESTION =
  'On line 11, Column B of Form 122A-1, was any amount of the income you reported for your spouse NOT regularly used for the household expenses of you or your dependents?';
// Line 3, the label of the purpose column
export const FORM_122A2_LINE_3_PURPOSE = 'State each purpose for which the income was used';
// Line 3, the label of the amount column
export const FORM_122A2_LINE_3_AMOUNT =
  "Fill in the amount you are subtracting from your spouse's income";
// Line 3's example, as printed
export const FORM_122A2_LINE_3_EXAMPLE =
  "For example, the income is used to pay your spouse's tax debt or to support people other than you or your dependents";
// Line 11's instruction, as printed
export const FORM_122A2_LINE_11 =
  'Check the number of vehicles for which you claim an ownership or operating expense.';
// Line 11, the question asked of each vehicle (its name in place of {name})
export const FORM_122A2_VEHICLE_CLAIM =
  'Do you claim an ownership or operating expense for {name}?';
// Line 11's limit of two vehicles
export const FORM_122A2_VEHICLE_LIMIT =
  'In addition, you may not claim the expense for more than two vehicles.';
// Line 11, the label of Vehicle 1
export const FORM_122A2_VEHICLE_1 = 'Vehicle 1';
// Line 11, the label of Vehicle 2
export const FORM_122A2_VEHICLE_2 = 'Vehicle 2';
// The lines Form 122A-2's page asks past line 14, as keys (line 24 is a total, so it has none)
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
// Each of those lines' words as the template prints them, after the line's number: its title
// and the sentences up to its amount box, joined
export const FORM_122A2_LINE_WORDS: Record<MeansAskedLine, string> = {
  '15': 'Additional public transportation expense: If you claimed 1 or more vehicles in line 11 and if you claim that you may also deduct a public transportation expense, you may fill in what you believe is the appropriate expense, but you may not claim more than the IRS Local Standard for Public Transportation.',
  '16': 'Taxes: The total monthly amount that you will actually owe for federal, state and local taxes, such as income taxes, self-employment taxes, Social Security taxes, and Medicare taxes. You may include the monthly amount withheld from your pay for these taxes. However, if you expect to receive a tax refund, you must divide the expected refund by 12 and subtract that number from the total monthly amount that is withheld to pay for taxes. Do not include real estate, sales, or use taxes.',
  '17': 'Involuntary deductions: The total monthly payroll deductions that your job requires, such as retirement contributions, union dues, and uniform costs. Do not include amounts that are not required by your job, such as voluntary 401(k) contributions or payroll savings.',
  '18': "Life insurance: The total monthly premiums that you pay for your own term life insurance. If two married people are filing together, include payments that you make for your spouse's term life insurance. Do not include premiums for life insurance on your dependents, for a non-filing spouse's life insurance, or for any form of life insurance other than term.",
  '19': 'Court-ordered payments: The total monthly amount that you pay as required by the order of a court or administrative agency, such as spousal or child support payments. Do not include payments on past due obligations for spousal or child support. You will list these obligations in line 35.',
  '20': 'Education: The total monthly amount that you pay for education that is either required: as a condition for your job, or for your physically or mentally challenged dependent child if no public education is available for similar services.',
  '21': 'Childcare: The total monthly amount that you pay for childcare, such as babysitting, daycare, nursery, and preschool. Do not include payments for any elementary or secondary school education.',
  '22': 'Additional health care expenses, excluding insurance costs: The monthly amount that you pay for health care that is required for the health and welfare of you or your dependents and that is not reimbursed by insurance or paid by a health savings account. Include only the amount that is more than the total entered in line 7. Payments for health insurance or health savings accounts should be listed only in line 25.',
  '23': 'Optional telephones and telephone services: The total monthly amount that you pay for telecommunication services for you and your dependents, such as pagers, call waiting, caller identification, special long distance, or business cell phone service, to the extent necessary for your health and welfare or that of your dependents or for the production of income, if it is not reimbursed by your employer. Do not include payments for basic home telephone, internet and cell phone service. Do not include self-employment expenses, such as those reported on line 5 of Official Form 122A-1, or any amount you previously deducted.',
  '25': 'Health insurance, disability insurance, and health savings account expenses. The monthly expenses for health insurance, disability insurance, and health savings accounts that are reasonably necessary for yourself, your spouse, or your dependents.',
  '26': 'Continuing contributions to the care of household or family members. The actual monthly expenses that you will continue to pay for the reasonable and necessary care and support of an elderly, chronically ill, or disabled member of your household or member of your immediate family who is unable to pay for such expenses. These expenses may include contributions to an account of a qualified ABLE program. 26 U.S.C. § 529A(b).',
  '27': 'Protection against family violence. The reasonably necessary monthly expenses that you incur to maintain the safety of you and your family under the Family Violence Prevention and Services Act or other federal laws that apply. By law, the court must keep the nature of these expenses confidential.',
  '28': 'Additional home energy costs. Your home energy costs are included in your insurance and operating expenses on line 8. If you believe that you have home energy costs that are more than the home energy costs included in expenses on line 8, then fill in the excess amount of home energy costs. You must give your case trustee documentation of your actual expenses, and you must show that the additional amount claimed is reasonable and necessary.',
  '29': 'Education expenses for dependent children who are younger than 18. The monthly expenses (not more than $214.58* per child) that you pay for your dependent children who are younger than 18 years old to attend a private or public elementary or secondary school. You must give your case trustee documentation of your actual expenses, and you must explain why the amount claimed is reasonable and necessary and not already accounted for in lines 6-23. * Subject to adjustment on 4/01/28, and every 3 years after that for cases begun on or after the date of adjustment.',
  '30': "Additional food and clothing expense. The monthly amount by which your actual food and clothing expenses are higher than the combined food and clothing allowances in the IRS National Standards. That amount cannot be more than 5% of the food and clothing allowances in the IRS National Standards. To find a chart showing the maximum additional allowance, go online using the link specified in the separate instructions for this form. This chart may also be available at the bankruptcy clerk's office. You must show that the additional amount claimed is reasonable and necessary.",
  '31': 'Continuing charitable contributions. The amount that you will continue to contribute in the form of cash or financial instruments to a religious or charitable organization. 26 U.S.C. § 170(c)(1)-(2).',
};
// Line 25, the health insurance amount label
export const FORM_122A2_LINE_25_HEALTH = 'Health insurance';
// Line 25, the disability insurance amount label
export const FORM_122A2_LINE_25_DISABILITY = 'Disability insurance';
// Line 25, the health savings account amount label
export const FORM_122A2_LINE_25_HSA = 'Health savings account';
// Line 25, the question under its total
export const FORM_122A2_LINE_25_SPENDS = 'Do you actually spend this total amount?';
// Line 25, the label of the amount actually spent
export const FORM_122A2_LINE_25_ACTUAL = 'How much do you actually spend?';
// Line 33d, the question asked of each debt
export const FORM_122A2_LINE_33D_TAXES = 'Does payment include taxes or insurance?';
// Line 34, the question as printed
export const FORM_122A2_LINE_34 =
  'Are any debts that you listed in line 33 secured by your primary residence, a vehicle, or other property necessary for your support or the support of your dependents?';
// Line 34, the question asked of each debt (its name in place of {name})
export const FORM_122A2_LINE_34_DEBT =
  'Is your debt to {name} secured by your primary residence, a vehicle, or other property necessary for your support or the support of your dependents?';
// Line 34, the label of the total cure amount
export const FORM_122A2_LINE_34_CURE = 'Total cure amount';
// Line 36, the question as printed
export const FORM_122A2_LINE_36 = 'Are you eligible to file a case under Chapter 13?';
// Line 36, the label of the projected plan payment
export const FORM_122A2_LINE_36_PAYMENT =
  'Projected monthly plan payment if you were filing under Chapter 13';
// Line 43, the question as printed
export const FORM_122A2_LINE_43 =
  'Do you have any special circumstances that justify additional expenses or adjustments of current monthly income for which there is no reasonable alternative? 11 U.S.C. § 707(b)(2)(B).';
// Line 43's instructions, as printed
export const FORM_122A2_LINE_43_INSTRUCTIONS =
  'Fill in the following information. All figures should reflect your average monthly expense or income adjustment for each item. You may include expenses you listed in line 25. You must give a detailed explanation of the special circumstances that make the expenses or income adjustments necessary and reasonable. You must also give your case trustee documentation of your actual expenses or income adjustments.';
// Line 43, the label of the explanation box
export const FORM_122A2_LINE_43_EXPLANATION =
  'Give a detailed explanation of the special circumstances';
// Line 43, the label of the amount column
export const FORM_122A2_LINE_43_AMOUNT = 'Average monthly expense or income adjustment';

// Form 101 (form_b101.pdf, the 12/26 revision) and Form 121, asked on Your Information (forms
// step 4b). Copied from the template's text layer; each constant names its line and any cut.

// The edition each template prints beside its title (4b-R9), one key a line: every form type
// but the List of Creditors, which prints none; the signing and filing guide lists them, and
// test_petition_frontend_copy.py pins them to page 1's title line and to the registry
export const FORM_REVISIONS: Record<string, string> = {
  form_101: '12/26',
  form_101a: '12/15',
  form_122a1_supp: '12/15',
  form_108: '12/15',
  form_107: '04/25',
  form_103a: '12/15',
  form_103b: '12/15',
  schedule_c: '12/26',
  form_106dec: '12/15',
  form_106sum: '12/15',
  form_121: '12/15',
  form_122a1: '12/19',
  form_122a2: '04/25',
  schedule_a_b: '12/15',
  schedule_d: '12/15',
  schedule_e_f: '12/15',
  schedule_g: '12/15',
  schedule_h: '12/15',
  schedule_i: '12/15',
  schedule_j: '12/15',
};

// Line 1, the label under the suffix box
export const FORM_101_SUFFIX = 'Suffix (Sr., Jr., II, III)';
// Line 2, the question as printed, its line breaks joined
export const FORM_101_LINE_2 = 'All other names you have used in the last 8 years';
// Line 2, the instructions under the question, no cut
export const FORM_101_LINE_2_INSTRUCTIONS =
  'Include your married or maiden names and any assumed, trade names and doing business as names. Do NOT list the name of any separate legal entity such as a corporation, partnership, or LLC that is not filing this petition.';
// Line 2, the labels under the name boxes
export const FORM_101_LINE_2_CELLS = {
  first: 'First name',
  middle: 'Middle name',
  last: 'Last name',
  name: 'Business name (if applicable)',
};
// Line 3, cut: "Only the last 4 digits of your Social Security number or federal"
// DRAFT: counsel C-44
export const FORM_101_LINE_3_ITIN = 'Individual Taxpayer Identification number (ITIN)';
// Form 121 line 2 (form_b121.pdf page 1), the question as printed, its line breaks joined
// DRAFT: counsel C-44
export const FORM_121_LINE_2_OTHER_SSN = 'All Social Security Numbers you have used';
// Line 4, the question as printed (12/26), its line breaks joined and the bare line number cut
export const FORM_101_LINE_4 = 'EIN (Employer Identification Number) issued to you, if any.';
// Line 4, the warning printed under the question (12/26), its line breaks joined, no cut
export const FORM_101_LINE_4_WARNING =
  'Do NOT list the EIN of any separate legal entity, such as your employer, a corporation, a partnership, or an LLC, that is not filing this petition.';

// Form 101 lines 7, 13, 15 and 17 and page 8 (4i-i), copied from the template's text layer; each
// constant names its page and any cut. Page 8 has no Part number (page 7 is "Part 7: Sign Below").

// Line 7, page 3: the box DigniFi ticks for everyone, "Chapter 7"; the first occurrence on the
// page is the line 7 box, after "check the appropriate box." and before "Chapter 11"
export const FORM_101_LINE_7_CHAPTER_7 = 'Chapter 7';
// Line 13, page 4: the first box, which prints for everyone
export const FORM_101_LINE_13_NO = 'No. I am not filing under Chapter 11.';
// Line 15, page 5, the question; cut: the bare line number
export const FORM_101_LINE_15 =
  'Tell the court whether you have received a briefing about credit counseling.';
// Line 15, page 5: the two paragraphs of the left column, whole
export const FORM_101_LINE_15_LEAD = [
  'The law requires that you receive a briefing about credit counseling before you file for bankruptcy. You must truthfully check one of the following choices. If you cannot do so, you are not eligible to file.',
  'If you file anyway, the court can dismiss your case, you will lose whatever filing fee you paid, and your creditors can begin collection activities again.',
];
// Line 15's first choice (certificate); cut: the check box glyph
export const FORM_101_LINE_15_CERTIFICATE =
  'I received a briefing from an approved credit counseling agency within the 180 days before I filed this bankruptcy petition, and I received a certificate of completion.';
// Line 15, the first choice's second paragraph
export const FORM_101_LINE_15_CERTIFICATE_NOTE =
  'Attach a copy of the certificate and the payment plan, if any, that you developed with the agency.';
// Line 15's second choice (no_certificate)
export const FORM_101_LINE_15_NO_CERTIFICATE =
  'I received a briefing from an approved credit counseling agency within the 180 days before I filed this bankruptcy petition, but I do not have a certificate of completion.';
// Line 15, the second choice's 14-day paragraph
export const FORM_101_LINE_15_NO_CERTIFICATE_NOTE =
  'Within 14 days after you file this bankruptcy petition, you MUST file a copy of the certificate and payment plan, if any.';
// Line 15's third choice (exigent)
export const FORM_101_LINE_15_EXIGENT =
  'I certify that I asked for credit counseling services from an approved agency, but was unable to obtain those services during the 7 days after I made my request, and exigent circumstances merit a 30-day temporary waiver of the requirement.';
// Line 15, the form's instruction for the 30-day waiver: shown as information, never asked
export const FORM_101_LINE_15_EXIGENT_SHEET =
  'To ask for a 30-day temporary waiver of the requirement, attach a separate sheet explaining what efforts you made to obtain the briefing, why you were unable to obtain it before you filed for bankruptcy, and what exigent circumstances required you to file this case.';
// Line 15, the exigent box's other three paragraphs, whole
export const FORM_101_LINE_15_EXIGENT_NOTE = [
  'Your case may be dismissed if the court is dissatisfied with your reasons for not receiving a briefing before you filed for bankruptcy.',
  'If the court is satisfied with your reasons, you must still receive a briefing within 30 days after you file. You must file a certificate from the approved agency, along with a copy of the payment plan you developed, if any. If you do not do so, your case may be dismissed.',
  'Any extension of the 30-day deadline is granted only for cause and is limited to a maximum of 15 days.',
];
// Line 15's fourth choice (not_required), the lead-in to its three reasons
export const FORM_101_LINE_15_NOT_REQUIRED =
  'I am not required to receive a briefing about credit counseling because of:';
// Line 15's reasons: incapacity, the bold word and its text as printed
export const FORM_101_LINE_15_INCAPACITY =
  'Incapacity. I have a mental illness or a mental deficiency that makes me incapable of realizing or making rational decisions about finances.';
// Line 15's reasons: disability
export const FORM_101_LINE_15_DISABILITY =
  'Disability. My physical disability causes me to be unable to participate in a briefing in person, by phone, or through the internet, even after I reasonably tried to do so.';
// Line 15's reasons: active duty
export const FORM_101_LINE_15_ACTIVE_DUTY =
  'Active duty. I am currently on active military duty in a military combat zone.';
// Line 15, the sentence under the three reasons
export const FORM_101_LINE_15_MOTION =
  'If you believe you are not required to receive a briefing about credit counseling, you must file a motion for waiver of credit counseling with the court.';
// Line 17, page 6, the question under the box "Yes. I am filing under Chapter 7."
export const FORM_101_LINE_17 =
  'Do you estimate that after any exempt property is excluded and administrative expenses are paid that funds will be available to distribute to unsecured creditors?';
// Line 17, page 6: the box DigniFi ticks for everyone. Cut: the printed box reads "Yes. I am filing
// under Chapter 7." and goes on with FORM_101_LINE_17's question; this is its first sentence only
export const FORM_101_LINE_17_CHAPTER_7 = 'Yes. I am filing under Chapter 7.';
// Form 101 (12/26), form_b101.pdf, page 7, the heading above the signature block; the text layer
// prints it right after the page footer's "page 7"
export const FORM_101_PART_7_HEADING = 'Part 7: Sign Below';
// Page 8, the section heading above its three questions; the text layer prints it right after the
// page footer's "page 8"
export const FORM_101_PAGE_8_HEADING =
  'For you if you are filing this bankruptcy without an attorney';
// Page 8, aware_consequences
export const FORM_101_PAGE_8_AWARE_CONSEQUENCES =
  'Are you aware that filing for bankruptcy is a serious action with long-term financial and legal consequences?';
// Page 8, aware_fraud
export const FORM_101_PAGE_8_AWARE_FRAUD =
  'Are you aware that bankruptcy fraud is a serious crime and that if your bankruptcy forms are inaccurate or incomplete, you could be fined or imprisoned?';
// Page 8, paid_preparer
// DRAFT: counsel C-43 (DIG-590)
export const FORM_101_PAGE_8_PAID_PREPARER =
  'Did you pay or agree to pay someone who is not an attorney to help you fill out your bankruptcy forms?';
// Page 8, the preparer_name box's label, under Yes only; Form 101 prints a capital P
// DRAFT: counsel C-43 (DIG-590)
export const FORM_101_PAGE_8_PREPARER_NAME = 'Name of Person';
// Page 8, shown under Yes only, as information; keeps the template's U+2019 in "Preparer’s"
// DRAFT: counsel C-43 (DIG-590)
export const FORM_101_PAGE_8_FORM_119 =
  'Attach Bankruptcy Petition Preparer’s Notice, Declaration, and Signature (Official Form 119).';
// Line 5, the sentence above the mailing address, no cut
export const FORM_101_LINE_5 =
  'If your mailing address is different from the one above, fill it in here. Note that the court will send any notices to you at this mailing address.';
// Line 5, the label under the mailing address's second box
export const FORM_101_PO_BOX = 'P.O. Box';
// Line 6, the question as printed, its line breaks joined
export const FORM_101_LINE_6 = 'Why you are choosing this district to file for bankruptcy';
// Line 6's two choices; the second is cut before its citation "(See 28 U.S.C. § 1408.)"
export const FORM_101_VENUE_CHOICES: Record<VenueChoice, string> = {
  lived_here:
    'Over the last 180 days before filing this petition, I have lived in this district longer than in any other district.',
  other: 'I have another reason. Explain.',
};
// Line 9, the question as printed, its line breaks joined
export const FORM_101_LINE_9 = 'Have you filed for bankruptcy within the last 8 years?';
// Line 9, the labels beside each case's boxes
export const FORM_101_LINE_9_CELLS = {
  district: 'District',
  filed_on: 'When',
  case_number: 'Case number',
};
// Line 10, the question as printed, its line breaks and a double space joined
export const FORM_101_LINE_10 =
  'Are any bankruptcy cases pending or being filed by a spouse who is not filing this case with you, or by a business partner, or by an affiliate?';
// Line 10, the labels beside each case's boxes
export const FORM_101_LINE_10_CELLS = {
  debtor: 'Debtor',
  relationship: 'Relationship to you',
  district: 'District',
  filed_on: 'When',
  case_number: 'Case number, if known',
};
// Lines 9 and 10, the format printed under each "When" box
export const FORM_101_DATE_FORMAT = 'MM / DD / YYYY';
// Line 12, the question as printed, its line breaks joined
export const FORM_101_LINE_12 = 'Are you a sole proprietor of any full- or part-time business?';
// Line 12, the Yes box's words, cut: "Yes."
export const FORM_101_LINE_12_LOCATION = 'Name and location of business';
// Line 12, the label under the business's name box
export const FORM_101_LINE_12_NAME = 'Name of business, if any';
// Line 12, the sentence above the five kinds, its colon kept
export const FORM_101_LINE_12_KIND = 'Check the appropriate box to describe your business:';
// Line 12's five kinds, the statutory words included, no cut
export const FORM_101_BUSINESS_KINDS: Record<BusinessKind, string> = {
  health_care: 'Health Care Business (as defined in 11 U.S.C. § 101(27A))',
  single_asset: 'Single Asset Real Estate (as defined in 11 U.S.C. § 101(51B))',
  stockbroker: 'Stockbroker (as defined in 11 U.S.C. § 101(53A))',
  commodity_broker: 'Commodity Broker (as defined in 11 U.S.C. § 101(6))',
  none: 'None of the above',
};

// Line 11 (page 3), asked on Contracts & Leases: the question as printed, its line break joined
export const FORM_101_LINE_11_RENT = 'Do you rent your residence?';
// Line 11's Yes, the question under it as printed
export const FORM_101_LINE_11_EVICTION =
  'Has your landlord obtained an eviction judgment against you?';
// Line 11, the sentence beside that question's Yes, cut: "Yes."
export const FORM_101_LINE_11_NOTICE =
  'Fill out Initial Statement About an Eviction Judgment Against You (Form 101A) and file it as part of this bankruptcy petition.';
// Line 14 (page 4), asked on Assets: the question as printed, its line breaks joined, no cut
export const FORM_101_LINE_14 =
  'Do you own or have any property that poses or is alleged to pose a threat of imminent and identifiable hazard to public health or safety? Or do you own any property that needs immediate attention?';
// Line 14, the example printed under the question, its line breaks joined
export const FORM_101_LINE_14_EXAMPLE =
  'For example, do you own perishable goods, or livestock that must be fed, or a building that needs urgent repairs?';
// Line 14's Yes, the three prompts beside its boxes, the first cut: "Yes."
export const FORM_101_LINE_14_PROMPTS = {
  what: 'What is the hazard?',
  why: 'If immediate attention is needed, why is it needed?',
  where: 'Where is the property?',
};
// Line 16 (page 6), asked on Amounts Owed as one choice (4d): the question as printed
export const FORM_101_LINE_16 = 'What kind of debts do you have?';
// 16a, the `consumer` choice, as printed, no cut
export const FORM_101_LINE_16A =
  'Are your debts primarily consumer debts? Consumer debts are defined in 11 U.S.C. § 101(8) as “incurred by an individual primarily for a personal, family, or household purpose.”';
// 16b, the `business` choice, as printed, no cut
export const FORM_101_LINE_16B =
  'Are your debts primarily business debts? Business debts are debts that you incurred to obtain money for a business or investment or through the operation of the business or investment.';
// 16c, the `neither` choice and its box, as printed
export const FORM_101_LINE_16C =
  'State the type of debts you owe that are not consumer debts or business debts.';

// Form 101A (form_b101a_0.pdf, the 12/15 revision, page 1), quoted on Contracts & Leases under
// Form 101 line 11's two Yes answers (owner answer Q2). The opening sentence, as printed
export const FORM_101A_SERVICE_SENTENCE =
  'File this form with the court and serve a copy on your landlord when you first file bankruptcy only if:';
// Form 101A page 1, the opening sentence's two conditions, each without its bullet, line breaks
// joined
export const FORM_101A_SERVICE_CONDITIONS = [
  'you rent your residence; and',
  'your landlord has obtained a judgment for possession in an eviction, unlawful detainer action, or similar proceeding (called eviction judgment) against you to possess your residence.',
];
// Form 101A (form_b101a_0.pdf, 12/15) page 1, the label of the landlord's name box, the ’ kept
export const FORM_101A_LANDLORD_NAME = 'Landlord’s name';
// Form 101A (form_b101a_0.pdf, 12/15) page 1, the label over the landlord's address boxes, the ’ kept
export const FORM_101A_LANDLORD_ADDRESS = 'Landlord’s address';
// Form 101A (form_b101a_0.pdf, 12/15) page 1, the sentence after the address boxes, line breaks
// joined (4b2-R10)
export const FORM_101A_GATE_SENTENCE =
  'If you want to stay in your rented residence after you file your case for bankruptcy, also complete the certification below.';
// Form 101A (12/15) page 1, the certification's heading as printed. Owner ruling Q11: quoted
// before paragraph (a), so (a)'s "both boxes above" has its two boxes
export const FORM_101A_CERTIFICATION_HEADING =
  'Certification About Applicable Law and Deposit of Rent';
// Form 101A (12/15) page 1, the certification's sentence under its heading, as printed
export const FORM_101A_CERTIFICATION_SENTENCE = 'I certify under penalty of perjury that:';
// Form 101A (12/15) page 1, the certification's first box, without its check box, line breaks
// joined
export const FORM_101A_CERTIFICATION_BOX_1 =
  'Under the state or other nonbankruptcy law that applies to the judgment for possession (eviction judgment), I have the right to stay in my residence by paying my landlord the entire delinquent amount.';
// Form 101A (12/15) page 1, the certification's second box, without its check box, line breaks
// joined
export const FORM_101A_CERTIFICATION_BOX_2 =
  'I have given the bankruptcy court clerk a deposit for the rent that would be due during the 30 days after I file the Voluntary Petition for Individuals Filing for Bankruptcy (Official Form 101).';
// Form 101A (12/15) page 1, "Stay of Eviction:", paragraph (a)'s heading as printed (owner ruling
// Q9: (b)'s "that 30-day period" starts here)
export const FORM_101A_STAY_HEADING_A = '(a) First 30 days after bankruptcy.';
// Form 101A (12/15) page 1, paragraph (a)'s one sentence after its heading, line breaks joined
export const FORM_101A_STAY_SENTENCE_A =
  'If you checked both boxes above, signed the form to certify that both apply, and served your landlord with a copy of this statement, the automatic stay under 11 U.S.C. § 362(a)(3) will apply to the continuation of the eviction against you for 30 days after you file your Voluntary Petition for Individuals Filing for Bankruptcy (Official Form 101).';
// Form 101A (12/15) page 1, "Stay of Eviction:", paragraph (b)'s heading as printed
export const FORM_101A_STAY_HEADING_B = '(b) Stay after the initial 30 days.';
// Form 101A (12/15) page 1, "Stay of Eviction: (b) Stay after the initial 30 days.", both sentences
// after that heading, line breaks joined
export const FORM_101B_STAY_SENTENCE =
  'If you wish to stay in your residence after that 30-day period and continue to receive the protection of the automatic stay under 11 U.S.C. § 362(a)(3), you must pay the entire delinquent amount to your landlord as stated in the eviction judgment before the 30-day period ends. You must also fill out Statement About Payment of an Eviction Judgment Against You (Official Form 101B), file it with the bankruptcy court, and serve your landlord a copy of it before the 30-day period ends.';

// Schedule I (form_b106i.pdf) and Schedule J (form_b106j.pdf), quoted on the Income and Expenses
// steps beside DigniFi's own questions (4c, owner-approved 2026-11-22). Each is the template's text
// layer, the ’ kept and the line breaks joined; test_schedule_i_frontend_copy.py finds each whole
// on its page. Schedule I page 1: the two column heads, which name your block and your spouse's
export const FORM_106I_COLUMN_YOU = 'Debtor 1';
export const FORM_106I_COLUMN_SPOUSE = 'Debtor 2 or non-filing spouse';
// Schedule I page 1, line 1's labels
export const FORM_106I_EMPLOYMENT_STATUS = 'Employment status';
export const FORM_106I_EMPLOYED = 'Employed';
export const FORM_106I_NOT_EMPLOYED = 'Not employed';
export const FORM_106I_OCCUPATION = 'Occupation';
export const FORM_106I_EMPLOYER_NAME = 'Employer’s name';
export const FORM_106I_EMPLOYER_ADDRESS = 'Employer’s address';
export const FORM_106I_HOW_LONG = 'How long employed there?';
// Schedule I page 1, line 1's two notes, each as printed
export const FORM_106I_LINE_1_NOTES = [
  'If you have more than one job, attach a separate page with information about additional employers.',
  'Include part-time, seasonal, or self-employed work. Occupation may include student or homemaker, if it applies.',
];
// Schedule I page 2, line 11's sentence, from "State" to the box label after it
export const FORM_106I_LINE_11 =
  'State all other regular contributions to the expenses that you list in Schedule J. Include contributions from an unmarried partner, members of your household, your dependents, your roommates, and other friends or relatives. Do not include any amounts already included in lines 2-10 or amounts that are not available to pay expenses listed in Schedule J. Specify:';
// Schedule I page 2, the label of line 11's box
export const FORM_106I_LINE_11_BOX_LABEL = 'Specify:';
// Schedule I page 2, line 13's question and its two answers, the second cut at its box
export const FORM_106I_LINE_13_QUESTION =
  'Do you expect an increase or decrease within the year after you file this form?';
export const FORM_106I_LINE_13_NO = 'No.';
export const FORM_106I_LINE_13_YES = 'Yes. Explain:';
// Schedule J page 3, line 24's question, its example and its two answers
export const FORM_106J_LINE_24_QUESTION =
  'Do you expect an increase or decrease in your expenses within the year after you file this form?';
export const FORM_106J_LINE_24_EXAMPLE =
  'For example, do you expect to finish paying for your car loan within the year or do you expect your mortgage payment to increase or decrease because of a modification to the terms of your mortgage?';
export const FORM_106J_LINE_24_NO = 'No.';
export const FORM_106J_LINE_24_YES = 'Yes. Explain here:';

// The court's own words, quoted by the signing and filing guide; each comment names its source and
// pinpoint, and the sources record (guideSources.ts) holds the title and link of each [Sn].
// [S1] lines 43-45
export const ILND_PACKET_COUNTER_PAYMENTS =
  'Over the counter payments can be made with cash, cashier’s check, certified check, or money order made payable to “Clerk, U.S. Bankruptcy Court.” The Clerk’s Office does not accept personal checks.';
// [S1] lines 107-110, the eDB section ("PAYMENT OF FILING FEE." run-in heading left out)
export const ILND_PACKET_FEE_ROUTES =
  "If the petition or document requires a filing fee, the fee must be sent to the Clerk by electronic payment online, mailing a certified check or money order payable to “Clerk, U.S. Bankruptcy Court” (no cash accepted by mail), or by utilizing the Clerk's Office Drop Box located in the building.";
// [S1] line 111
export const ILND_PACKET_MAIL_PAYMENT_LEAD =
  'Please mail payment by money order or cashier’s check to:';
// [S1] lines 112-115, Eastern Division
export const ILND_PACKET_MAIL_CHICAGO: readonly string[] = [
  'Chicago Cases',
  'U.S. Bankruptcy Court, Northern District of Illinois',
  '219 S. Dearborn St, Room 710',
  'Chicago, Illinois 60604',
];
// [S1] lines 116-119, Western Division
export const ILND_PACKET_MAIL_ROCKFORD: readonly string[] = [
  'Rockford Cases',
  'U.S. Bankruptcy Court, Northern District of Illinois',
  '327 South Church Street',
  'Rockford, Illinois 61101',
];
// [S11], after its "Chicago Office -" prefix
export const ILND_DROP_BOX_LOCATION_EASTERN = '7th Floor outside of the Intake Office';
// [S11], after its "Rockford Office -" prefix
export const ILND_DROP_BOX_LOCATION_WESTERN = '1st Floor (Atrium) outside of the Intake Office';
// [S9] p.4
export const ILND_GUIDE_DISCHARGE =
  'The bankruptcy discharge gets a debtor out of pre-bankruptcy debts unless an exception to discharge applies to a particular debt.';
// [S11], the close of its sentence about the hours
export const ILND_DROP_BOX_DAYS = 'Monday through Friday, excluding federal holidays.';
