/**
 * MSW request handlers — default happy-path responses for all API endpoints.
 *
 * Tests can override individual handlers via server.use(...) for error scenarios.
 */

import { http, HttpResponse } from 'msw';
import type { Exemptions, FilingFee, GuideFacts, MeansTestUpdate } from '../../types/api';
import { meansPage } from '../fixtures/meansPage';

const API = 'http://localhost:8000/api';

// ---------------------------------------------------------------------------
// Fixture data
// ---------------------------------------------------------------------------

const mockUser = {
  id: 1,
  email: 'jane@example.com',
  username: 'janedoe',
  agreed_to_upl_disclaimer: true,
  upl_disclaimer_agreed_at: '2026-01-15T10:00:00Z',
  created_at: '2026-01-15T10:00:00Z',
};

/**
 * Step 10's ten lines answered No, line 6 for the consumer question, so a walk that doesn't test
 * step 10 passes its gate (CODE-3). With no line 16 answer line 6 opens no gate (P2), and with
 * `consumer` answered the stored pair matches. Read as the server sends it: this year and the day
 * of the last change beside the answers (none here).
 */
export const answeredAffairs = {
  fill_year: 2026,
  answered_on: null,
  l2_answer: 'no' as const,
  l4_answer: 'no' as const,
  l5_answer: 'no' as const,
  l6_answer: 'no' as const,
  l6_branch: 'consumer' as const,
  l7_answer: 'no' as const,
  l8_answer: 'no' as const,
  l9_answer: 'no' as const,
  l10_answer: 'no' as const,
  l11_answer: 'no' as const,
  l12_answer: 'no' as const,
};

/**
 * Step 11's sixteen lines (Form 107 lines 13-28) answered No, so a walk that doesn't test step 11
 * passes its gate. Read as the server sends it, with the day of the last change (none here).
 */
export const answeredProperty = {
  answered_on: null,
  l13_answer: 'no' as const,
  l14_answer: 'no' as const,
  l15_answer: 'no' as const,
  l16_answer: 'no' as const,
  l17_answer: 'no' as const,
  l18_answer: 'no' as const,
  l19_answer: 'no' as const,
  l20_answer: 'no' as const,
  l21_answer: 'no' as const,
  l22_answer: 'no' as const,
  l23_answer: 'no' as const,
  l24_answer: 'no' as const,
  l25_answer: 'no' as const,
  l26_answer: 'no' as const,
  l27_answer: 'no' as const,
  l28_answer: 'no' as const,
};

export const mockGuide: GuideFacts = {
  fee: {
    amount: '338.00',
    source_url: 'https://www.ilnb.uscourts.gov/fee-schedule',
    effective_date: '2023-12-01',
  },
  amendment_fee: {
    amount: '34.00',
    source_url: 'https://www.ilnb.uscourts.gov/fee-schedule',
    effective_date: '2023-12-01',
  },
  division: 'Eastern',
};

const mockSession = {
  id: 1,
  user: 1,
  district: 1,
  current_step: 1,
  status: 'started' as const,
  created_at: '2026-01-20T10:00:00Z',
  updated_at: '2026-01-20T10:00:00Z',
  completed_at: null,
  income_window: { start: '2026-04-01', end: '2026-09-30' },
  debtor_info: null,
  income_info: null,
  expense_info: null,
  assets: [],
  debts: [],
  financial_affairs: answeredAffairs,
  property_affairs: answeredProperty,
  guide: mockGuide,
};

export const mockGeneratedForm = {
  id: 1,
  session: 1,
  form_type: 'form_101' as const,
  form_type_display: 'Form 101 - Voluntary Petition',
  status: 'generated' as const,
  status_display: 'Generated',
  pdf_file_path: '/media/forms/form_101_1.pdf',
  upl_disclaimer: 'This form was prepared using information you provided.',
  generated_by: 1,
  generated_at: '2026-01-20T10:00:00Z',
  updated_at: '2026-01-20T10:00:00Z',
  filed_before_means_test: false,
  stored_box_2: null,
};

/** A below-median filer who pays the fee in full: the 15 forms every packet holds */
export const mockPacket = [
  'form_101',
  'form_106dec',
  'form_106sum',
  'form_107',
  'form_121',
  'list_of_creditors',
  'form_122a1',
  'schedule_a_b',
  'schedule_c',
  'schedule_d',
  'schedule_e_f',
  'schedule_g',
  'schedule_h',
  'schedule_i',
  'schedule_j',
];

const mockMeansTestResult = {
  cmi: 3500,
  median_income_threshold: 71304,
  family_size: 1,
  outcome: 'at_or_below_median',
  tables_gap: null,
  open_on: null,
  details: {
    cmi: 3500,
    annualized_cmi: 42000,
    median_income_threshold: 71304,
    family_size: 1,
  },
  means_test_id: 1,
};

// Nothing answered, no property and two laws in force
const mockMeansPage = meansPage();

export const mockExemptions: Exemptions = {
  line_1: null,
  line_3: null,
  line_3_1: null,
  funds_available: null,
  no_claims: false,
  claims: [],
  items: [],
  catalog: {
    effective_date: '2026-01-01',
    source_url: 'https://www.ilga.gov/legislation/ilcs/ilcs4.asp?DocName=073500050HArt%2E+XII',
    laws: [
      {
        key: 'il_735_5_12_1001_b',
        citation: '735 ILCS 5/12-1001(b)',
        jurisdiction: 'illinois',
        limit_text: 'Up to $4,000.',
      },
      {
        key: 'il_735_5_12_1001_c',
        citation: '735 ILCS 5/12-1001(c)',
        jurisdiction: 'illinois',
        limit_text: 'Up to $3,600 in one motor vehicle.',
      },
    ],
  },
  catalog_gap: null,
  intention_exempt: {},
};

// Nothing answered yet. The information is Sarah's: a family of 1, below the limit.
export const mockFilingFee: FilingFee = {
  payment_choice: null,
  income_change_answer: null,
  income_change_explanation: '',
  installments_explanation: '',
  others_covered_answer: null,
  others_covered_who: '',
  expense_change_answer: null,
  expense_change_explanation: '',
  installments: null,
  paid_anyone_answer: null,
  paid_whom: null,
  paid_other_name: '',
  paid_amount: '',
  promised_to_pay_answer: null,
  promised_whom: null,
  promised_other_name: '',
  promised_amount: '',
  someone_paid_answer: null,
  someone_paid_whom: null,
  someone_paid_other_name: '',
  someone_paid_by: null,
  someone_paid_by_other_name: '',
  someone_paid_amount: '',
  information: {
    family_size: 1,
    limit_monthly: '1995.00',
    guideline: {
      year: 2026,
      effective_date: '2026-01-15',
      source_url:
        'https://www.federalregister.gov/documents/2026/01/15/2026-00755/annual-update-of-the-hhs-poverty-guidelines',
    },
    family_income_monthly: '1750.00',
  },
  information_gap: null,
  // Page tests type literal dates valid against this day and fee, never the clock (R-45)
  fee: {
    amount: '338.00',
    source_url: 'https://www.ilnb.uscourts.gov/fee-schedule',
    effective_date: '2023-12-01',
  },
  fill_date: '2026-10-16',
  form_103a_filed: false,
};

// ---------------------------------------------------------------------------
// Handlers
// ---------------------------------------------------------------------------

export const handlers = [
  // -- Auth -----------------------------------------------------------------

  http.post(`${API}/token/obtain/`, () =>
    HttpResponse.json({
      access: 'mock-access-token',
      refresh: 'mock-refresh-token',
    })
  ),

  http.post(`${API}/token/refresh/`, () => HttpResponse.json({ access: 'refreshed-access-token' })),

  http.post(`${API}/users/register/`, () =>
    HttpResponse.json({ id: 1, email: 'jane@example.com', username: 'janedoe' })
  ),

  http.get(`${API}/users/me/`, () => HttpResponse.json(mockUser)),

  // -- Intake Sessions ------------------------------------------------------

  http.post(`${API}/intake/sessions/`, () =>
    HttpResponse.json({ session: mockSession, message: 'Session created.' })
  ),

  http.get(`${API}/intake/sessions/:id/`, () => HttpResponse.json(mockSession)),

  http.post(`${API}/intake/sessions/:id/update_step/`, () =>
    HttpResponse.json({
      session: { ...mockSession, current_step: 2, status: 'in_progress' },
      message: 'Step updated.',
    })
  ),

  http.post(`${API}/intake/sessions/:id/complete/`, () =>
    HttpResponse.json({ message: 'Session completed.' })
  ),

  http.get(`${API}/intake/sessions/:id/gaps/`, () => HttpResponse.json({ gaps: [] })),

  http.post(`${API}/intake/sessions/:id/calculate_means_test/`, () =>
    HttpResponse.json({
      means_test_result: mockMeansTestResult,
      session_id: 1,
    })
  ),

  http.get(`${API}/intake/sessions/:id/summary/`, () =>
    HttpResponse.json({
      session: mockSession,
      progress: { current_step: 1, status: 'started', completion_percentage: 16 },
      forms: { generated_count: 0, forms: [] },
    })
  ),

  // -- Filing fee -----------------------------------------------------------
  // Nothing answered yet; the page shows Sarah's limit and figure beside the question
  http.get(`${API}/intake/sessions/:id/filing-fee/`, () => HttpResponse.json(mockFilingFee)),

  http.put(`${API}/intake/sessions/:id/filing-fee/`, async ({ request }) => {
    const body = (await request.json()) as Partial<FilingFee>;
    return HttpResponse.json({ ...mockFilingFee, ...body });
  }),

  // -- Exemptions -----------------------------------------------------------
  http.get(`${API}/intake/sessions/:id/exemptions/`, () => HttpResponse.json(mockExemptions)),

  http.put(`${API}/intake/sessions/:id/exemptions/`, async ({ request }) => {
    const body = (await request.json()) as Partial<Exemptions>;
    return HttpResponse.json({ ...mockExemptions, ...body });
  }),

  // -- Form 122A-2 page -----------------------------------------------------
  http.get(`${API}/intake/sessions/:id/means-test/`, () => HttpResponse.json(mockMeansPage)),

  // The reply merges the answer keys sent into `answers`, and each `debts` row into its debt
  http.put(`${API}/intake/sessions/:id/means-test/`, async ({ request }) => {
    const { debts, ...answers } = (await request.json()) as MeansTestUpdate;
    return HttpResponse.json({
      ...mockMeansPage,
      answers: { ...mockMeansPage.answers, ...answers },
      debts: mockMeansPage.debts.map((debt) => {
        const sent = (debts ?? []).find((row) => row.id === debt.id);
        return sent ? { ...debt, ...sent } : debt;
      }),
    });
  }),

  // The line 43 polish: a rewrite of the explanation sent, which the page never saves unapproved
  http.post(`${API}/intake/sessions/:id/means-test/polish/`, () =>
    HttpResponse.json({ rewrite: 'Demo rewrite words' })
  ),

  // -- Assets / Debts ------------------------------------------------------

  http.post(`${API}/intake/assets/`, () =>
    HttpResponse.json({ id: 1, session: 1, ab_line: '6', description: 'Sofa', details: {} })
  ),

  http.post(`${API}/intake/debts/`, () =>
    HttpResponse.json({ id: 1, session: 1, debt_type: 'credit_card', creditor_name: 'Visa' })
  ),

  // -- Contracts / Codebtors (the wizard reads both lists with the session) --

  http.get(`${API}/intake/sessions/:id/contracts/`, () => HttpResponse.json([])),

  http.put(`${API}/intake/sessions/:id/contracts/`, async ({ request }) =>
    HttpResponse.json(await request.json())
  ),

  http.get(`${API}/intake/sessions/:id/codebtors/`, () => HttpResponse.json([])),

  http.put(`${API}/intake/sessions/:id/codebtors/`, async ({ request }) =>
    HttpResponse.json(await request.json())
  ),

  // -- Documents -----------------------------------------------------------

  http.post(`${API}/documents/upload/`, () =>
    HttpResponse.json({ id: 1, status: 'processing' }, { status: 202 })
  ),

  http.get(`${API}/documents/`, () => HttpResponse.json([])),

  // Before `/documents/:id/`, which would otherwise take `readers/` for an id.
  http.get(`${API}/documents/readers/`, () =>
    HttpResponse.json({ hosted: [{ company: 'OpenAI' }], local: false, persist: true })
  ),

  http.post(`${API}/documents/:id/reread/`, ({ params }) =>
    HttpResponse.json({
      id: Number(params.id),
      document_type: 'creditor_bill',
      original_filename: 'bill.pdf',
      uploaded_at: '2026-01-20T10:00:00Z',
      ocr_result: {
        status: 'completed',
        failure_reason: '',
        confidence_scores: {},
        overall_confidence: 0.9,
        user_validated: false,
        read_by: 'ai',
        incomplete: false,
        drafts_added: 1,
        unfinished: false,
      },
    })
  ),

  http.get(`${API}/documents/:id/`, ({ params }) =>
    HttpResponse.json({
      id: Number(params.id),
      document_type: 'creditor_bill',
      original_filename: 'bill.pdf',
      uploaded_at: '2026-01-20T10:00:00Z',
      ocr_result: {
        status: 'completed',
        failure_reason: '',
        confidence_scores: {},
        overall_confidence: 0.9,
        user_validated: false,
        read_by: 'ai',
        incomplete: false,
        drafts_added: 0,
        unfinished: false,
      },
    })
  ),

  // -- Forms ---------------------------------------------------------------

  http.post(`${API}/forms/generate/`, async ({ request }) => {
    const body = (await request.json()) as { form_type?: string };
    return HttpResponse.json({
      form: {
        ...mockGeneratedForm,
        form_type: body.form_type ?? 'form_101',
        form_type_display: `${body.form_type ?? 'form_101'}`,
      },
      message: 'Form generated.',
    });
  }),

  http.post(`${API}/forms/generate_all/`, () =>
    HttpResponse.json({
      generated: [mockGeneratedForm],
      errors: [],
      total_generated: 1,
      total_errors: 0,
    })
  ),

  http.get(`${API}/forms/`, () => HttpResponse.json([mockGeneratedForm])),

  http.get(`${API}/forms/packet/`, () =>
    HttpResponse.json({
      session: 1,
      form_types: mockPacket,
      tables: [],
      payment_choice: 'pay_in_full',
      outcome: null,
      family_size: null,
      tables_gap: null,
      open_on: null,
      means_debts_answered: null,
      guide: mockGuide,
    })
  ),

  http.post(`${API}/forms/:id/mark_downloaded/`, () =>
    HttpResponse.json({ message: 'Marked as downloaded.' })
  ),

  http.post(`${API}/forms/:id/mark_filed/`, () =>
    HttpResponse.json({ message: 'Marked as filed.' })
  ),

  http.post(`${API}/forms/mark_pair_filed/`, () =>
    HttpResponse.json({
      forms: [
        { ...mockGeneratedForm, form_type: 'form_122a1', status: 'filed' },
        { ...mockGeneratedForm, form_type: 'form_122a2', status: 'filed' },
      ],
      message: 'Form 122A-1 and Form 122A-2 marked as filed with court',
    })
  ),
];
