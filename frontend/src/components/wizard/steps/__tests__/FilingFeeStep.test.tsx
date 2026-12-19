/**
 * The filing-fee page asks every filer Form 101 line 8 after Complete (3f spec §6). It shows the
 * court's limit and the filer's own figure as information, never a verdict, and it never decides
 * for the filer. Under installments it asks Form 103A's payment schedule and checks it against the
 * form's own limits, holding Continue with the reason beside the row (H3); under the waiver it
 * asks 103B lines 4, 5, 7, 9 and 17-19 (4h).
 */
import { act, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { http, HttpResponse } from 'msw';
import { axe } from 'vitest-axe';
import { server } from '../../../../test/mocks/server';
import { renderEndpointStep } from '../../../../test/endpointStepHarness';
import { useFilingFeeStep } from '../../../../hooks/useFilingFeeStep';
import { FilingFeeStep } from '../FilingFeeStep';
import { FILING_FEE_TEXT_LIMITS } from '../../../../constants/filingFee';
import {
  FEE_LAW_SENTENCE,
  FORM_103A_LINE_2,
  FORM_103A_LINE_2_DEADLINE,
  FORM_103A_ON_OR_BEFORE,
  FORM_103A_PART_1,
  FORM_103A_PART_2_BULLETS,
  FORM_103A_PART_2_LEAD,
  FORM_103A_TITLE,
  FORM_103A_TOTAL,
  FORM_103A_TOTAL_NOTE,
  FORM_103A_WITH_PETITION,
  FORM_103A_YOU_PROPOSE,
  LINE_8_INSTALLMENTS_ATTACH,
  PAYMENT_CHOICE_WORDS,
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
  WAIVER_LINE_4_QUESTION,
  WAIVER_LINE_5_QUESTION,
  WAIVER_LINE_7_QUESTION,
  WAIVER_LINE_9_QUESTION,
  WAIVER_PART_4,
  WAIVER_PAYER_CHOICES,
  WAIVER_SERVICE_CHOICES,
} from '../../../../constants/formText';
import {
  COURT_ADMIN_ORDERS_URL,
  COURT_FEES_URL,
  COURT_INSTALLMENT_INFO_URL,
  FEE_120_DAYS,
  FEE_AMOUNT,
  FEE_AMOUNT_SHAPE,
  FEE_CHOICE_MISSING,
  FEE_COURT_CLOSES,
  FEE_COURT_DECIDES,
  FEE_INCOME_GAP,
  FEE_INSTALLMENT_ADD,
  FEE_INSTALLMENT_INTRO,
  FEE_INSTALLMENT_LATER,
  FEE_INSTALLMENT_REMOVE,
  FEE_INSTALLMENT_ROW,
  FEE_LINE_5_NOTE,
  FEE_NAME_BOX_ROOM,
  FEE_NO_FEE,
  FEE_NO_TABLE,
  FEE_OTHER_LINES_NOTE,
  FEE_PAST_DATE_FILED,
  FEE_READ_FAILED,
  FEE_SAVE_FAILED,
  FEE_TERMS_FEES_PAGE,
  FEE_TERMS_JUDGE,
  FEE_TERMS_NOT_CHECKED,
  FEE_TERMS_READ,
  FEE_TERMS_RULE,
  FILING_FEE_TITLE,
  FORM_103A_SAYS,
} from '../../../../constants/copy';
import { fill } from '../assets/assetGaps';
import type {
  FeeInstallment,
  FilingFee,
  FilingFeeAmount,
  FilingFeeInformation,
  PaymentChoice,
} from '../../../../types/api';

const URL = 'http://localhost:8000/api/intake/sessions/:id/filing-fee/';

const GUIDELINE = {
  year: 2026,
  effective_date: '2026-01-15',
  source_url:
    'https://www.federalregister.gov/documents/2026/01/15/2026-00755/annual-update-of-the-hhs-poverty-guidelines',
};
// Sarah: a family of 1, below the limit. James: a family of 1, above it.
const SARAH: FilingFeeInformation = {
  family_size: 1,
  limit_monthly: '1995.00',
  guideline: GUIDELINE,
  family_income_monthly: '1750.00',
};
const JAMES: FilingFeeInformation = { ...SARAH, family_income_monthly: '4500.00' };

// The fee row in force on the mock's fill date, Friday 2026-10-16 (R-45)
const FEE: FilingFeeAmount = {
  amount: '338.00',
  source_url: 'https://www.ilnb.uscourts.gov/fee-schedule',
  effective_date: '2023-12-01',
};
// Andrés's schedule (owner H5): with the petition, then a week apart, each a business day
const ANDRES: FeeInstallment[] = [
  { amount: '84.50', on: 'with_petition' },
  { amount: '84.50', on: '10/23/2026' },
  { amount: '84.50', on: '10/30/2026' },
  { amount: '84.50', on: '11/06/2026' },
];
// Three payments that add up to the fee, so there is room to add a fourth row
const THREE: FeeInstallment[] = [
  { amount: '112.67', on: 'with_petition' },
  { amount: '112.67', on: '10/23/2026' },
  { amount: '112.66', on: '10/30/2026' },
];
// DeShawn's (owner H5): two weeks apart, the Friday after Thanksgiving a business day (H1)
const DESHAWN: FeeInstallment[] = [
  { amount: '84.50', on: '10/30/2026' },
  { amount: '84.50', on: '11/13/2026' },
  { amount: '84.50', on: '11/27/2026' },
  { amount: '84.50', on: '12/11/2026' },
];
// A refusal only the server can send: the page's own check let the schedule through
const ROW_REFUSAL = "Demo: the court's reason for this payment.";
const TOTAL_REFUSAL = "Demo: the court's reason for the whole schedule.";

function record(overrides: Partial<FilingFee> = {}): FilingFee {
  return {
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
    information: SARAH,
    information_gap: null,
    fee: FEE,
    fill_date: '2026-10-16',
    form_103a_filed: false,
    ...overrides,
  };
}

// Every line 17-19 answered Yes with each "Someone else" ticked, so every box shows
const EVERY_LINE_YES: Partial<FilingFee> = {
  payment_choice: 'waiver',
  paid_anyone_answer: 'yes',
  paid_whom: ['someone_else'],
  promised_to_pay_answer: 'yes',
  promised_whom: ['someone_else'],
  someone_paid_answer: 'yes',
  someone_paid_whom: ['someone_else'],
  someone_paid_by: ['someone_else'],
};

/** Serves `saved` and records each body the page PUTs */
function serve(saved: FilingFee) {
  const sent: Record<string, unknown>[] = [];
  server.use(
    http.get(URL, () => HttpResponse.json(saved)),
    http.put(URL, async ({ request }) => {
      const body = (await request.json()) as Record<string, unknown>;
      sent.push(body);
      return HttpResponse.json({ ...saved, ...body });
    })
  );
  return sent;
}

/** Answers every PUT with this 400 */
function refuse(body: Record<string, unknown>) {
  server.use(http.put(URL, () => HttpResponse.json(body, { status: 400 })));
}

function renderPage() {
  return renderEndpointStep(useFilingFeeStep, FilingFeeStep);
}

const choice = (c: PaymentChoice) => screen.findByRole('radio', { name: PAYMENT_CHOICE_WORDS[c] });
const group = (legend: string) => screen.getByRole('group', { name: legend });
const pressContinue = () => userEvent.click(screen.getByRole('button', { name: 'Continue' }));
const continueButton = () => screen.getByRole('button', { name: 'Continue' });

// The schedule block and its rows, by the words a filer sees
const schedule = () => screen.getByRole('region', { name: FORM_103A_TITLE });
const payment = (n: number) =>
  screen.getByRole('group', { name: fill(FEE_INSTALLMENT_ROW, { n: String(n) }) });
const amountOf = (n: number) =>
  within(payment(n)).getByRole('textbox', { name: FORM_103A_YOU_PROPOSE });
const dateOf = (n: number) =>
  within(payment(n)).getByRole('textbox', { name: FORM_103A_ON_OR_BEFORE });
const addPayment = () => userEvent.click(screen.getByRole('button', { name: FEE_INSTALLMENT_ADD }));
const removePayment = (n: number) =>
  userEvent.click(
    screen.getByRole('button', { name: fill(FEE_INSTALLMENT_REMOVE, { n: String(n) }) })
  );

/** The paragraph whose whole text, links included, is `text` */
const paragraph = (text: string) =>
  screen.getByText((_, element) => element?.tagName === 'P' && element.textContent === text);
const queryTotal = () =>
  screen.queryByText(
    (_, element) =>
      element?.tagName === 'P' && (element.textContent ?? '').startsWith(`${FORM_103A_TOTAL}:`)
  );
/** True when `later` comes after `earlier` in the page */
const follows = (earlier: Element, later: Element) =>
  Boolean(earlier.compareDocumentPosition(later) & Node.DOCUMENT_POSITION_FOLLOWING);

/** Payment 1 with the petition, for this amount */
async function payWithPetition(amount: string) {
  await userEvent.click(within(payment(1)).getByRole('radio', { name: FORM_103A_WITH_PETITION }));
  await userEvent.type(amountOf(1), amount);
}

describe('FilingFeeStep', () => {
  it('asks Form 101 line 8 in its own words with nothing chosen', async () => {
    serve(record());
    renderPage();
    expect(
      await screen.findByRole('heading', { level: 3, name: 'How you will pay the filing fee' })
    ).toBeInTheDocument();
    for (const c of ['pay_in_full', 'installments', 'waiver'] as const) {
      expect(await choice(c)).not.toBeChecked();
    }
    expect(screen.getByText(FEE_LAW_SENTENCE)).toBeInTheDocument();
  });

  it('draws no page of its own: no main, h1, Continue or disclaimer, since the layout has them', async () => {
    serve(record());
    renderPage();
    await choice('waiver');
    const step = screen.getByRole('main');
    expect(within(step).queryByRole('heading', { level: 1 })).not.toBeInTheDocument();
    expect(within(step).queryByRole('button', { name: 'Continue' })).not.toBeInTheDocument();
    expect(within(step).queryByRole('note')).not.toBeInTheDocument();
    expect(within(step).queryByRole('main')).not.toBeInTheDocument();
  });

  it("shows the court's limit and the family's own figure, and the court decides", async () => {
    serve(record());
    renderPage();
    expect(
      await screen.findByText(
        '150% of the official poverty line for a family of 1: $1,995.00 a month.'
      )
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        'This comes from the HHS poverty guidelines for 2026, published January 15, 2026.'
      )
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        "Your family's income, as Form 103B counts it from your answers: $1,750.00 a month."
      )
    ).toBeInTheDocument();
    expect(screen.getByText(FEE_COURT_DECIDES)).toBeInTheDocument();
  });

  it('says the same words whether the figure is below the limit or above it', async () => {
    // [UPL] The page compares nothing for the filer: only the two amounts differ
    const words = async (information: FilingFeeInformation) => {
      serve(record({ information }));
      const { unmount } = renderPage();
      await choice('waiver');
      const text = screen.getByRole('main').textContent ?? '';
      unmount();
      return text;
    };
    const below = await words(SARAH);
    const above = await words(JAMES);
    expect(below.replace('$1,750.00', '$X')).toBe(above.replace('$4,500.00', '$X'));
    expect(below).not.toMatch(/qualif|eligib|you should/i);
  });

  it('with an Income step gap shows no figure, links to the Income step, and still saves', async () => {
    const sent = serve(record({ information: null, information_gap: 'income' }));
    const { goneTo } = renderPage();
    expect(await screen.findByText(FEE_INCOME_GAP)).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'Go to Income' }));
    expect(goneTo).toEqual(['income_info']);
    expect(screen.getByRole('main').textContent).not.toMatch(/\$/);
    await userEvent.click(await choice('pay_in_full'));
    await pressContinue();
    await screen.findByText('moved on');
    expect(sent).toEqual([{ payment_choice: 'pay_in_full' }]);
  });

  it('with no poverty table in force says so, shows no old limit, and still saves', async () => {
    const sent = serve(record({ information: null, information_gap: 'no_table' }));
    renderPage();
    expect(await screen.findByText(FEE_NO_TABLE)).toBeInTheDocument();
    expect(screen.queryByText(/poverty line for a family of/)).not.toBeInTheDocument();
    await userEvent.click(await choice('waiver'));
    await pressContinue();
    await screen.findByText('moved on');
    expect(sent).toHaveLength(1);
  });

  it('holds Continue until the filer chooses, says why, and sends nothing', async () => {
    const sent = serve(record());
    renderPage();
    await choice('pay_in_full');
    expect(continueButton()).toBeDisabled();
    expect(screen.getByRole('status')).toHaveTextContent(FEE_CHOICE_MISSING);
    expect(sent).toHaveLength(0);
    expect(screen.queryByText('moved on')).not.toBeInTheDocument();
  });

  it('saves installments with no payment typed, and goes on to the exemptions page', async () => {
    // H3: an empty schedule saves; Form 103A's card names what is missing later
    const sent = serve(record());
    renderPage();
    await userEvent.click(await choice('installments'));
    await pressContinue();
    await screen.findByText('moved on');
    expect(sent).toEqual([{ payment_choice: 'installments', installments: null }]);
  });

  it("asks 103B's own questions only under the waiver, with nothing answered", async () => {
    serve(record());
    renderPage();
    await userEvent.click(await choice('pay_in_full'));
    expect(screen.queryByText(WAIVER_LINE_4_QUESTION)).not.toBeInTheDocument();
    await userEvent.click(await choice('waiver'));
    for (const legend of [WAIVER_LINE_4_QUESTION, WAIVER_LINE_7_QUESTION, WAIVER_LINE_9_QUESTION]) {
      for (const radio of within(group(legend)).getAllByRole('radio'))
        expect(radio).not.toBeChecked();
    }
    expect(screen.getByLabelText(WAIVER_LINE_5_QUESTION)).toHaveValue('');
    expect(screen.getByText(FEE_LINE_5_NOTE)).toBeInTheDocument();
    expect(screen.getByText(FEE_OTHER_LINES_NOTE)).toBeInTheDocument();
  });

  it("sends the waiver's answers with the choice, and a Yes's text only under its Yes", async () => {
    const sent = serve(record());
    renderPage();
    await userEvent.click(await choice('waiver'));
    await userEvent.click(
      within(group(WAIVER_LINE_4_QUESTION)).getByRole('radio', { name: 'Yes' })
    );
    await userEvent.type(
      within(group(WAIVER_LINE_4_QUESTION)).getByLabelText('Explain.'),
      'My hours were cut in October.'
    );
    await userEvent.type(screen.getByLabelText(WAIVER_LINE_5_QUESTION), 'I have no savings.');
    await userEvent.click(within(group(WAIVER_LINE_7_QUESTION)).getByRole('radio', { name: 'No' }));
    await userEvent.click(within(group(WAIVER_LINE_9_QUESTION)).getByRole('radio', { name: 'No' }));
    await pressContinue();
    await screen.findByText('moved on');
    expect(sent).toEqual([
      {
        payment_choice: 'waiver',
        income_change_answer: 'yes',
        income_change_explanation: 'My hours were cut in October.',
        installments_explanation: 'I have no savings.',
        others_covered_answer: 'no',
        expense_change_answer: 'no',
        paid_anyone_answer: null,
        promised_to_pay_answer: null,
        someone_paid_answer: null,
      },
    ]);
  });

  it('saves a waiver with its questions unanswered, since the forms page names what is missing', async () => {
    const sent = serve(record());
    renderPage();
    await userEvent.click(await choice('waiver'));
    await pressContinue();
    await screen.findByText('moved on');
    expect(sent).toEqual([
      {
        payment_choice: 'waiver',
        income_change_answer: null,
        installments_explanation: '',
        others_covered_answer: null,
        expense_change_answer: null,
        paid_anyone_answer: null,
        promised_to_pay_answer: null,
        someone_paid_answer: null,
      },
    ]);
  });

  it('opens with the saved answers, and moving off the waiver leaves them stored', async () => {
    const saved = record({
      payment_choice: 'waiver',
      income_change_answer: 'no',
      installments_explanation: 'I have no savings.',
      others_covered_answer: 'yes',
      others_covered_who: 'My mother',
      expense_change_answer: 'no',
    });
    const sent = serve(saved);
    renderPage();
    expect(await choice('waiver')).toBeChecked();
    expect(screen.getByLabelText(WAIVER_LINE_5_QUESTION)).toHaveValue('I have no savings.');
    expect(within(group(WAIVER_LINE_7_QUESTION)).getByLabelText('Identify who')).toHaveValue(
      'My mother'
    );
    await userEvent.click(await choice('installments'));
    await pressContinue();
    await screen.findByText('moved on');
    expect(sent).toEqual([{ payment_choice: 'installments', installments: null }]);
  });

  it('a filer who typed waiver answers and then chooses installments sends only the choice', async () => {
    // §4: the waiver answers stay stored and come back if the filer picks the waiver again. The
    // page never clears them, so the PUT leaves out every waiver key and the server keeps them.
    const sent = serve(record());
    renderPage();
    await userEvent.click(await choice('waiver'));
    await userEvent.click(
      within(group(WAIVER_LINE_4_QUESTION)).getByRole('radio', { name: 'Yes' })
    );
    await userEvent.type(
      within(group(WAIVER_LINE_4_QUESTION)).getByLabelText('Explain.'),
      'My hours were cut in October.'
    );
    await userEvent.type(screen.getByLabelText(WAIVER_LINE_5_QUESTION), 'I have no savings.');
    await userEvent.click(await choice('installments'));
    await userEvent.click(await choice('waiver'));
    expect(within(group(WAIVER_LINE_4_QUESTION)).getByRole('radio', { name: 'Yes' })).toBeChecked();
    expect(within(group(WAIVER_LINE_4_QUESTION)).getByLabelText('Explain.')).toHaveValue(
      'My hours were cut in October.'
    );
    expect(screen.getByLabelText(WAIVER_LINE_5_QUESTION)).toHaveValue('I have no savings.');
    await userEvent.click(await choice('installments'));
    await pressContinue();
    await screen.findByText('moved on');
    expect(sent).toEqual([{ payment_choice: 'installments', installments: null }]);
  });

  it('a waiver picked again shows what was saved under it before', async () => {
    serve(
      record({ payment_choice: 'pay_in_full', installments_explanation: 'I have no savings.' })
    );
    renderPage();
    expect(await choice('pay_in_full')).toBeChecked();
    await userEvent.click(await choice('waiver'));
    expect(screen.getByLabelText(WAIVER_LINE_5_QUESTION)).toHaveValue('I have no savings.');
  });

  it('stops each text at the length its box on the form can print', async () => {
    serve(
      record({
        income_change_answer: 'yes',
        others_covered_answer: 'yes',
        expense_change_answer: 'yes',
      })
    );
    renderPage();
    await userEvent.click(await choice('waiver'));
    const boxes = {
      income_change_explanation: within(group(WAIVER_LINE_4_QUESTION)).getByLabelText('Explain.'),
      installments_explanation: screen.getByLabelText(WAIVER_LINE_5_QUESTION),
      others_covered_who: within(group(WAIVER_LINE_7_QUESTION)).getByLabelText('Identify who'),
      // Line 9 prints "Yes. Explain" with no period
      expense_change_explanation: within(group(WAIVER_LINE_9_QUESTION)).getByLabelText('Explain'),
    };
    for (const [key, box] of Object.entries(boxes)) {
      expect(box).toHaveAttribute(
        'maxLength',
        String(FILING_FEE_TEXT_LIMITS[key as keyof typeof FILING_FEE_TEXT_LIMITS])
      );
    }
  });

  it('shows no question until the saved answers are read, and reads them again on Try again', async () => {
    // A blank page sent over the saved answers would undo them
    let reads = 0;
    server.use(
      http.get(URL, () => {
        reads += 1;
        return reads === 1
          ? HttpResponse.json({ detail: 'Bad request' }, { status: 400 })
          : HttpResponse.json(record({ payment_choice: 'installments' }));
      })
    );
    renderPage();
    expect(await screen.findByRole('alert')).toHaveTextContent(FEE_READ_FAILED);
    expect(screen.queryByRole('radio')).not.toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'Try again' }));
    expect(await choice('installments')).toBeChecked();
    expect(screen.queryByRole('alert')).not.toBeInTheDocument();
    expect(reads).toBe(2);
  });

  it("shows FEE_SAVE_FAILED only for a refusal it can't place, and keeps the filer on the page", async () => {
    // A 400 that names no payment and no amount box, then a server failure (tried three more
    // times, 3.5 s of backoff): neither has a box to sit beside, so the page says the save failed
    serve(record());
    refuse({ payment_choice: ['bad'] });
    const first = renderPage();
    await userEvent.click(await choice('pay_in_full'));
    await pressContinue();
    expect(await screen.findByRole('alert')).toHaveTextContent(FEE_SAVE_FAILED);
    expect(screen.queryByText('moved on')).not.toBeInTheDocument();
    first.unmount();

    serve(record());
    server.use(http.put(URL, () => HttpResponse.json({ detail: 'Demo' }, { status: 500 })));
    renderPage();
    await userEvent.click(await choice('pay_in_full'));
    await pressContinue();
    expect(await screen.findByRole('alert', {}, { timeout: 8000 })).toHaveTextContent(
      FEE_SAVE_FAILED
    );
    expect(screen.queryByText('moved on')).not.toBeInTheDocument();
  }, 15000);

  // R20: a retry could land an older save after a newer one, and the older answers would stay
  it('sends a failed save once, never again by itself, and shows the sentence until an edit changes what would be sent or the next save goes out', async () => {
    serve(record());
    let puts = 0;
    server.use(
      http.put(URL, async ({ request }) => {
        puts += 1;
        const body = (await request.json()) as Record<string, unknown>;
        return puts === 1
          ? HttpResponse.json({ detail: 'Demo' }, { status: 503 })
          : HttpResponse.json({ ...record(), ...body });
      })
    );
    renderPage();
    await userEvent.click(await choice('pay_in_full'));
    await pressContinue();
    expect(await screen.findByText(FEE_SAVE_FAILED)).toBeInTheDocument();
    expect(puts).toBe(1);

    await userEvent.click(await choice('installments'));
    expect(screen.queryByText(FEE_SAVE_FAILED)).not.toBeInTheDocument();
    await userEvent.click(await choice('pay_in_full'));
    await pressContinue();
    await waitFor(() => expect(screen.queryByText(FEE_SAVE_FAILED)).not.toBeInTheDocument());
    expect(puts).toBe(2);
    // Longer than the first retry's backoff: no third PUT goes out
    await new Promise((resolve) => setTimeout(resolve, 1200));
    expect(puts).toBe(2);
  }, 15000);

  it('keeps the save-failed sentence when an edit leaves what would be sent equal, a blank payment row', async () => {
    serve(record());
    refuse({ payment_choice: ['bad'] });
    renderPage();
    await userEvent.click(await choice('installments'));
    await pressContinue();
    expect(await screen.findByText(FEE_SAVE_FAILED)).toBeInTheDocument();
    await addPayment();
    expect(screen.getByText(FEE_SAVE_FAILED)).toBeInTheDocument();
  });

  it('clears the save-failed sentence on any edit that changes what would be sent, since an answer put back sends no new save', async () => {
    serve(record());
    refuse({ payment_choice: ['bad'] });
    renderPage();
    const failed = () => screen.queryByText(FEE_SAVE_FAILED);

    await userEvent.click(await choice('pay_in_full'));
    await pressContinue();
    expect(await screen.findByText(FEE_SAVE_FAILED)).toBeInTheDocument();
    await userEvent.click(await choice('installments'));
    expect(failed()).not.toBeInTheDocument();

    await pressContinue();
    expect(await screen.findByText(FEE_SAVE_FAILED)).toBeInTheDocument();
    await userEvent.type(amountOf(1), '1');
    expect(failed()).not.toBeInTheDocument();

    await userEvent.click(await choice('waiver'));
    await userEvent.click(
      within(group(WAIVER_LINE_17_QUESTION)).getByRole('radio', { name: 'Yes' })
    );
    await pressContinue();
    expect(await screen.findByText(FEE_SAVE_FAILED)).toBeInTheDocument();
    await userEvent.type(
      within(group(WAIVER_LINE_17_QUESTION)).getByRole('textbox', {
        name: WAIVER_LINE_17_HOW_MUCH,
      }),
      '1'
    );
    expect(failed()).not.toBeInTheDocument();
  });

  it("draws no page column of its own inside the wizard's padded column", async () => {
    serve(record());
    const { container } = renderPage();
    await choice('pay_in_full');
    expect(container.querySelector('.filing-fee-page')).toBeNull();
  });

  it('while the answers are being read shows the heading and the loading sentence in the one status', async () => {
    let release!: () => void;
    const held = new Promise<void>((resolve) => (release = resolve));
    server.use(
      http.get(URL, async () => {
        await held;
        return HttpResponse.json(record());
      })
    );
    renderPage();
    expect(screen.getByRole('heading', { level: 3, name: FILING_FEE_TITLE })).toBeInTheDocument();
    // A screen reader hears the wait: the sentence sits in the step's always-mounted status
    expect(screen.getAllByRole('status')).toHaveLength(1);
    expect(screen.getByRole('status')).toHaveTextContent('Loading your information...');
    expect(screen.queryByText(FEE_LAW_SENTENCE)).not.toBeInTheDocument();
    release();
    await choice('pay_in_full');
    expect(screen.queryByText('Loading your information...')).not.toBeInTheDocument();
    expect(screen.getAllByRole('status')).toHaveLength(1);
  });
});

describe("Form 103A's schedule, under installments", () => {
  describe('loaded and stale schedules', () => {
    it('loads a stored schedule as its rows', async () => {
      serve(record({ payment_choice: 'installments', installments: ANDRES }));
      const andres = renderPage();
      expect(await choice('installments')).toBeChecked();
      expect(
        within(payment(1)).getByRole('radio', { name: FORM_103A_WITH_PETITION })
      ).toBeChecked();
      expect(
        within(payment(1)).queryByRole('textbox', { name: FORM_103A_ON_OR_BEFORE })
      ).not.toBeInTheDocument();
      expect([2, 3, 4].map((n) => (dateOf(n) as HTMLInputElement).value)).toEqual([
        '10/23/2026',
        '10/30/2026',
        '11/06/2026',
      ]);
      for (const n of [1, 2, 3, 4]) expect(amountOf(n)).toHaveValue('84.50');
      expect(
        screen.queryByRole('group', { name: fill(FEE_INSTALLMENT_ROW, { n: '5' }) })
      ).not.toBeInTheDocument();
      andres.unmount();

      serve(record({ payment_choice: 'installments', installments: DESHAWN }));
      renderPage();
      await choice('installments');
      expect(within(payment(1)).getByRole('radio', { name: FORM_103A_ON_OR_BEFORE })).toBeChecked();
      expect(dateOf(1)).toHaveValue('10/30/2026');
    });

    it('reads a stored row 1 with an empty date as a date chosen and not typed', async () => {
      // R-11: "" is "On or before this date" with no date; a left-out `on` is neither choice
      serve(
        record({ payment_choice: 'installments', installments: [{ amount: '338.00', on: '' }] })
      );
      renderPage();
      await choice('installments');
      expect(within(payment(1)).getByRole('radio', { name: FORM_103A_ON_OR_BEFORE })).toBeChecked();
      expect(dateOf(1)).toHaveValue('');
      expect(within(payment(1)).getByText('Type the date for payment 1.')).toBeInTheDocument();
    });

    it('shows a stored date now past beside its row and holds Continue', async () => {
      // H2: a schedule saved valid goes stale as the days pass
      serve(
        record({ payment_choice: 'installments', installments: ANDRES, fill_date: '2026-10-24' })
      );
      renderPage();
      await choice('installments');
      expect(
        within(payment(2)).getByText('The date for payment 2 is before today.')
      ).toBeInTheDocument();
      expect(continueButton()).toBeDisabled();
    });

    // FR-1 (c), owner H14: this test is also the "Form 103A not filed" case, since record()
    // defaults form_103a_filed to false: a stale stored schedule still holds Continue (H3).
    const PAST = 'The date for payment 2 is before today.';
    const filedPast = () =>
      record({
        payment_choice: 'installments',
        installments: ANDRES,
        fill_date: '2026-10-24',
        form_103a_filed: true,
      });

    it('with Form 103A filed, a stored schedule whose date has passed holds nothing and is not sent', async () => {
      const sent = serve(filedPast());
      renderPage();
      await choice('installments');
      expect(screen.queryByText(PAST)).not.toBeInTheDocument();
      expect(continueButton()).toBeEnabled();
      await pressContinue();
      await screen.findByText('moved on');
      expect(sent).toEqual([{ payment_choice: 'installments' }]);
    });

    it('with Form 103A filed, a changed schedule is checked as before', async () => {
      const sent = serve(filedPast());
      renderPage();
      await choice('installments');
      await userEvent.clear(amountOf(1));
      await userEvent.type(amountOf(1), '80.00');
      expect(within(payment(2)).getByText(PAST)).toBeInTheDocument();
      expect(continueButton()).toBeDisabled();
      expect(sent).toEqual([]);
    });

    describe('the way out of a past date (S-A)', () => {
      const WAY_OUT = (element: Element | null) => element?.textContent === FEE_PAST_DATE_FILED;
      const wayOuts = () =>
        screen.queryAllByText((_, element) => element?.tagName === 'P' && WAY_OUT(element));

      it('names Mark as Filed once, with a link, under the first past payment', async () => {
        // payments 2 and 3 are both before 2026-11-01
        serve(
          record({ payment_choice: 'installments', installments: ANDRES, fill_date: '2026-11-01' })
        );
        renderPage();
        await choice('installments');
        expect(
          within(payment(3)).getByText(/The date for payment 3 is before today/)
        ).toBeVisible();
        expect(wayOuts()).toHaveLength(1);
        const sentence = wayOuts()[0];
        expect(within(payment(2)).getByText((_, e) => e === sentence)).toBeInTheDocument();
        expect(
          within(sentence as HTMLElement).getByRole('link', { name: 'Your Court Forms' })
        ).toHaveAttribute('href', '/forms');
        // Tied to the date box as the reason is
        const ids = (dateOf(2).getAttribute('aria-describedby') ?? '').split(/\s+/);
        expect(ids.some((id) => document.getElementById(id)?.contains(sentence as Element))).toBe(
          true
        );
      });

      it('is not shown for a date that is late', async () => {
        serve(
          record({
            payment_choice: 'installments',
            installments: [ANDRES[0], { amount: '84.50', on: '03/01/2027' }],
          })
        );
        renderPage();
        await choice('installments');
        expect(within(payment(2)).getByText(/more than 120 days after today/)).toBeVisible();
        expect(wayOuts()).toHaveLength(0);
      });

      it('is not shown for a weekend date', async () => {
        serve(
          record({
            payment_choice: 'installments',
            installments: [ANDRES[0], { amount: '84.50', on: '10/17/2026' }],
          })
        );
        renderPage();
        await choice('installments');
        expect(within(payment(2)).getByText(/is a Saturday/)).toBeVisible();
        expect(wayOuts()).toHaveLength(0);
      });

      it('is gone once the date is corrected', async () => {
        serve(
          record({ payment_choice: 'installments', installments: ANDRES, fill_date: '2026-10-24' })
        );
        renderPage();
        await choice('installments');
        expect(wayOuts()).toHaveLength(1);
        await userEvent.clear(dateOf(2));
        await userEvent.type(dateOf(2), '10/30/2026');
        await userEvent.clear(dateOf(3));
        await userEvent.type(dateOf(3), '11/06/2026');
        await userEvent.clear(dateOf(4));
        await userEvent.type(dateOf(4), '11/13/2026');
        expect(wayOuts()).toHaveLength(0);
      });

      it('is not shown when Form 103A is filed and the schedule is as it loaded', async () => {
        serve(filedPast());
        renderPage();
        await choice('installments');
        expect(screen.queryByText(PAST)).not.toBeInTheDocument();
        expect(wayOuts()).toHaveLength(0);
      });

      it('hides when an amount is edited and shows again when the loaded value is typed back', async () => {
        serve(
          record({ payment_choice: 'installments', installments: ANDRES, fill_date: '2026-10-24' })
        );
        renderPage();
        await choice('installments');
        expect(wayOuts()).toHaveLength(1);
        await userEvent.clear(amountOf(1));
        await userEvent.type(amountOf(1), '80.00');
        expect(within(payment(2)).getByText(PAST)).toBeInTheDocument();
        expect(wayOuts()).toHaveLength(0);
        await userEvent.clear(amountOf(1));
        await userEvent.type(amountOf(1), '84.50');
        expect(wayOuts()).toHaveLength(1);
      });

      it('is not shown for a past date typed into a schedule that was never stored', async () => {
        serve(record({ payment_choice: 'installments', fill_date: '2026-10-24' }));
        renderPage();
        await choice('installments');
        await userEvent.click(
          within(payment(1)).getByRole('radio', { name: FORM_103A_ON_OR_BEFORE })
        );
        await userEvent.type(dateOf(1), '10/01/2026');
        await userEvent.type(amountOf(1), '84.50');
        expect(within(payment(1)).getByText(/is before today/)).toBeVisible();
        expect(wayOuts()).toHaveLength(0);
      });

      it('has no axe violations while it shows', async () => {
        serve(
          record({ payment_choice: 'installments', installments: ANDRES, fill_date: '2026-10-24' })
        );
        renderPage();
        await choice('installments');
        expect(wayOuts()).toHaveLength(1);
        expect(await axe(schedule())).toHaveNoViolations();
      });
    });

    it('names both figures on load when the fee has changed since the save', async () => {
      serve(
        record({
          payment_choice: 'installments',
          installments: ANDRES,
          fee: { ...FEE, amount: '350.00' },
        })
      );
      renderPage();
      expect(
        await screen.findByText(
          'Your payments add up to $338.00. Form 103A asks for a total equal to the entire fee, $350.00.'
        )
      ).toBeInTheDocument();
      expect(continueButton()).toBeDisabled();
    });

    it('sends a loaded schedule back without a browser key', async () => {
      const sent = serve(record({ payment_choice: 'installments', installments: ANDRES }));
      renderPage();
      await choice('installments');
      await pressContinue();
      await screen.findByText('moved on');
      expect(sent).toEqual([{ payment_choice: 'installments', installments: ANDRES }]);
    });

    it('a stale stored schedule holds nothing once the choice moves off installments', async () => {
      const walks = [
        { changed: { fill_date: '2026-10-24' }, reason: 'The date for payment 2 is before today.' },
        {
          changed: { fee: { ...FEE, amount: '350.00' } },
          reason:
            'Your payments add up to $338.00. Form 103A asks for a total equal to the entire fee, $350.00.',
        },
      ];
      for (const { changed, reason } of walks) {
        const saved = record({ payment_choice: 'installments', installments: ANDRES, ...changed });
        serve(saved);
        const walk = renderPage();
        await choice('installments');
        expect(screen.getByText(reason)).toBeInTheDocument();
        expect(continueButton()).toBeDisabled();
        await userEvent.click(await choice('pay_in_full'));
        expect(continueButton()).toBeEnabled();
        await userEvent.click(await choice('waiver'));
        expect(continueButton()).toBeEnabled();
        await userEvent.click(await choice('installments'));
        expect(screen.getByText(reason)).toBeInTheDocument();
        expect(continueButton()).toBeDisabled();
        walk.unmount();

        // Each move saves with no schedule in its body, so the server keeps the stored one
        for (const moved of ['pay_in_full', 'waiver'] as const) {
          const sent = serve(saved);
          const page = renderPage();
          await userEvent.click(await choice(moved));
          await pressContinue();
          await screen.findByText('moved on');
          expect(sent).toHaveLength(1);
          expect(sent[0]).not.toHaveProperty('installments');
          if (moved === 'pay_in_full') expect(sent[0]).toEqual({ payment_choice: 'pay_in_full' });
          page.unmount();
        }
      }
    }, 15000);
  });

  describe('rows and their numbers (R-35)', () => {
    /** Payment 1 typed, payment 2 blank, payment 3 dated with $0: the second payment sent */
    async function brokenThirdRow() {
      serve(record({ payment_choice: 'installments' }));
      renderPage();
      await choice('installments');
      await payWithPetition('338.00');
      await addPayment();
      await addPayment();
      await userEvent.type(dateOf(3), '10/23/2026');
      await userEvent.type(amountOf(3), '0');
    }
    const ZERO_REASON = 'Type an amount above $0 for payment 2.';

    it('places a reason beside its own row while a blank row sits above it', async () => {
      // The sentence numbers the rows sent, as Form 103A prints them; the legend numbers the screen
      await brokenThirdRow();
      expect(within(payment(3)).getByText(ZERO_REASON)).toBeInTheDocument();
      expect(within(payment(2)).queryByText(ZERO_REASON)).not.toBeInTheDocument();
      expect(continueButton()).toBeDisabled();
    });

    it("drops a broken row's reason once the row is cleared", async () => {
      await brokenThirdRow();
      await userEvent.clear(dateOf(3));
      await userEvent.clear(amountOf(3));
      expect(screen.queryByText(ZERO_REASON)).not.toBeInTheDocument();
      expect(continueButton()).toBeEnabled();
    });

    it("drops a broken row's reason once the row is removed", async () => {
      await brokenThirdRow();
      await removePayment(3);
      expect(screen.queryByText(ZERO_REASON)).not.toBeInTheDocument();
      expect(continueButton()).toBeEnabled();
    });

    it("hides the total while an amount isn't plain", async () => {
      serve(record({ payment_choice: 'installments' }));
      renderPage();
      await choice('installments');
      await payWithPetition('84.55');
      expect(queryTotal()).toHaveTextContent(`${FORM_103A_TOTAL}: $84.55`);
      await userEvent.type(amountOf(1), '5');
      expect(queryTotal()).not.toBeInTheDocument();
      expect(screen.queryByText(/NaN/)).not.toBeInTheDocument();
      expect(screen.queryByText(/\$0\.00/)).not.toBeInTheDocument();
    });

    it('shows the whole-schedule reason only once no row gap stands', async () => {
      const centShort = [
        ANDRES[0],
        ANDRES[1],
        { amount: '84.49', on: '10/30/2026' },
        { amount: '84.50', on: '10/17/2026' },
      ];
      serve(record({ payment_choice: 'installments', installments: centShort }));
      renderPage();
      await choice('installments');
      expect(
        within(payment(4)).getByText('Form 103A asks for business days. 10/17/2026 is a Saturday.')
      ).toBeInTheDocument();
      expect(screen.queryByText(/Your payments add up to/)).not.toBeInTheDocument();
      await userEvent.clear(dateOf(4));
      await userEvent.type(dateOf(4), '11/06/2026');
      expect(
        screen.getByText(
          'Your payments add up to $337.99. Form 103A asks for a total equal to the entire fee, $338.00.'
        )
      ).toBeInTheDocument();
    });
  });

  describe("the server's refusals", () => {
    it('shows a whole-schedule refusal beside the total and stays on the page', async () => {
      serve(record({ payment_choice: 'installments', installments: ANDRES }));
      refuse({ installments: [FEE_NO_FEE] });
      renderPage();
      await choice('installments');
      await pressContinue();
      const refusal = await screen.findByText(FEE_NO_FEE);
      expect(follows(paragraph(FORM_103A_TOTAL_NOTE), refusal)).toBe(true);
      expect(follows(refusal, paragraph(FEE_120_DAYS))).toBe(true);
      expect(screen.queryByText(FEE_SAVE_FAILED)).not.toBeInTheDocument();
      expect(screen.queryByText('moved on')).not.toBeInTheDocument();
      expect(schedule()).toBeInTheDocument();
    });

    // No mixed-refusal test: DRF's list field sends either a list or an index-keyed object for
    // `installments`, never both, so the cases on either side of this note cover every shape it
    // can send (controller ruling 4h-C1)

    it("shows the server's refusal beside its row", async () => {
      serve(record({ payment_choice: 'installments', installments: ANDRES }));
      refuse({ installments: { '0': [ROW_REFUSAL] } });
      renderPage();
      await choice('installments');
      await pressContinue();
      expect(await within(payment(1)).findByText(ROW_REFUSAL)).toBeInTheDocument();
      expect(screen.queryByText(FEE_SAVE_FAILED)).not.toBeInTheDocument();
    });

    it('places a server refusal by the row the save sent, past a blank row', async () => {
      serve(record({ payment_choice: 'installments' }));
      refuse({ installments: { '1': [ROW_REFUSAL] } });
      renderPage();
      await choice('installments');
      await addPayment();
      await addPayment();
      await userEvent.type(dateOf(2), '10/23/2026');
      await userEvent.type(amountOf(2), '169.00');
      await userEvent.type(dateOf(3), '10/30/2026');
      await userEvent.type(amountOf(3), '169.00');
      await pressContinue();
      // The second row sent is the third on screen: payment 1 was left blank
      expect(await within(payment(3)).findByText(ROW_REFUSAL)).toBeInTheDocument();
      expect(within(payment(2)).queryByText(ROW_REFUSAL)).not.toBeInTheDocument();
    });

    it('shows nothing for a refused row removed while the save was out', async () => {
      let release!: () => void;
      const held = new Promise<void>((resolve) => (release = resolve));
      serve(record({ payment_choice: 'installments', installments: ANDRES }));
      server.use(
        http.put(URL, async () => {
          await held;
          return HttpResponse.json({ installments: { '1': [ROW_REFUSAL] } }, { status: 400 });
        })
      );
      renderPage();
      await choice('installments');
      await pressContinue();
      await removePayment(2);
      // The three left add up to the fee again, so Continue comes back once the save is in
      await userEvent.clear(amountOf(1));
      await userEvent.type(amountOf(1), '169.00');
      release();
      await waitFor(() => expect(continueButton()).toBeEnabled());
      expect(screen.queryByText(ROW_REFUSAL)).not.toBeInTheDocument();
      expect(screen.queryByText(FEE_SAVE_FAILED)).not.toBeInTheDocument();
    });

    it('shows a server refusal of a Form 103B amount beside its box', async () => {
      serve(record());
      refuse({ paid_amount: [FEE_AMOUNT_SHAPE] });
      renderPage();
      await userEvent.click(await choice('waiver'));
      await userEvent.click(
        within(group(WAIVER_LINE_17_QUESTION)).getByRole('radio', { name: 'Yes' })
      );
      const box = within(group(WAIVER_LINE_17_QUESTION)).getByRole('textbox', {
        name: WAIVER_LINE_17_HOW_MUCH,
      });
      await userEvent.type(box, '150.00');
      await pressContinue();
      expect(
        await within(group(WAIVER_LINE_17_QUESTION)).findByText(FEE_AMOUNT_SHAPE)
      ).toBeInTheDocument();
      expect(box).toHaveAccessibleDescription(FEE_AMOUNT_SHAPE);
      expect(screen.queryByText(FEE_SAVE_FAILED)).not.toBeInTheDocument();
    });

    it("drops a Form 103B amount's server reason once that amount changes", async () => {
      // As a row's does (4h-16): a backstop reason never sits beside an amount since retyped
      serve(record());
      refuse({ paid_amount: [FEE_AMOUNT_SHAPE] });
      renderPage();
      await userEvent.click(await choice('waiver'));
      await userEvent.click(
        within(group(WAIVER_LINE_17_QUESTION)).getByRole('radio', { name: 'Yes' })
      );
      const box = within(group(WAIVER_LINE_17_QUESTION)).getByRole('textbox', {
        name: WAIVER_LINE_17_HOW_MUCH,
      });
      await userEvent.type(box, '150.00');
      await pressContinue();
      expect(
        await within(group(WAIVER_LINE_17_QUESTION)).findByText(FEE_AMOUNT_SHAPE)
      ).toBeInTheDocument();
      // A plain amount, which the page's own check lets through, so only the server's words remain
      await userEvent.clear(box);
      await userEvent.type(box, '151.00');
      expect(screen.queryByText(FEE_AMOUNT_SHAPE)).not.toBeInTheDocument();
      expect(box).not.toHaveAccessibleDescription(FEE_AMOUNT_SHAPE);
    });

    it("drops a row's server reason once that row changes", async () => {
      // 4h-16: a backstop reason never sits beside a row the filer has since edited
      serve(record({ payment_choice: 'installments', installments: ANDRES }));
      refuse({ installments: { '1': [ROW_REFUSAL] } });
      renderPage();
      await choice('installments');
      await pressContinue();
      expect(await within(payment(2)).findByText(ROW_REFUSAL)).toBeInTheDocument();
      await userEvent.type(amountOf(2), '0');
      expect(screen.queryByText(ROW_REFUSAL)).not.toBeInTheDocument();
    });

    it('places no reason beside a row edited while the save was out, and no save-failed sentence for it', async () => {
      let release!: () => void;
      const held = new Promise<void>((resolve) => (release = resolve));
      serve(record({ payment_choice: 'installments', installments: ANDRES }));
      server.use(
        http.put(URL, async () => {
          await held;
          return HttpResponse.json({ installments: { '1': [ROW_REFUSAL] } }, { status: 400 });
        })
      );
      renderPage();
      await choice('installments');
      await pressContinue();
      // Held with a gap of its own, so nothing is sent again by itself
      await userEvent.type(amountOf(2), '0');
      release();
      await waitFor(() => expect(screen.queryByText('moved on')).not.toBeInTheDocument());
      await new Promise((resolve) => setTimeout(resolve, 300));
      expect(screen.queryByText(ROW_REFUSAL)).not.toBeInTheDocument();
      expect(screen.queryByText(FEE_SAVE_FAILED)).not.toBeInTheDocument();
    });

    it('places no reason beside a Form 103B amount typed over while the save was out', async () => {
      let release!: () => void;
      const held = new Promise<void>((resolve) => (release = resolve));
      serve(record());
      server.use(
        http.put(URL, async () => {
          await held;
          return HttpResponse.json({ paid_amount: [FEE_AMOUNT_SHAPE] }, { status: 400 });
        })
      );
      renderPage();
      await userEvent.click(await choice('waiver'));
      await userEvent.click(
        within(group(WAIVER_LINE_17_QUESTION)).getByRole('radio', { name: 'Yes' })
      );
      const box = within(group(WAIVER_LINE_17_QUESTION)).getByRole('textbox', {
        name: WAIVER_LINE_17_HOW_MUCH,
      });
      await userEvent.type(box, '150.00');
      await pressContinue();
      await userEvent.clear(box);
      await userEvent.type(box, '151.00');
      release();
      await new Promise((resolve) => setTimeout(resolve, 300));
      expect(screen.queryByText(FEE_AMOUNT_SHAPE)).not.toBeInTheDocument();
      expect(screen.queryByText(FEE_SAVE_FAILED)).not.toBeInTheDocument();
    });

    it('keeps a Form 103B amount reason when the box is retyped to what it sent, trimmed, while the save was out', async () => {
      let release!: () => void;
      const held = new Promise<void>((resolve) => (release = resolve));
      serve(record());
      server.use(
        http.put(URL, async () => {
          await held;
          return HttpResponse.json({ paid_amount: [FEE_AMOUNT_SHAPE] }, { status: 400 });
        })
      );
      renderPage();
      await userEvent.click(await choice('waiver'));
      await userEvent.click(
        within(group(WAIVER_LINE_17_QUESTION)).getByRole('radio', { name: 'Yes' })
      );
      const box = within(group(WAIVER_LINE_17_QUESTION)).getByRole('textbox', {
        name: WAIVER_LINE_17_HOW_MUCH,
      });
      await userEvent.type(box, '150.00');
      await pressContinue();
      // A trailing space sends the same amount: the reason is still about it
      await userEvent.type(box, ' ');
      release();
      expect(
        await within(group(WAIVER_LINE_17_QUESTION)).findByText(FEE_AMOUNT_SHAPE)
      ).toBeInTheDocument();
      expect(screen.queryByText(FEE_SAVE_FAILED)).not.toBeInTheDocument();
    });

    it("keeps a row's reason when a blank payment row is added after the refusal", async () => {
      serve(record({ payment_choice: 'installments', installments: THREE }));
      refuse({ installments: { '1': [ROW_REFUSAL] } });
      renderPage();
      await choice('installments');
      await pressContinue();
      expect(await within(payment(2)).findByText(ROW_REFUSAL)).toBeInTheDocument();
      await addPayment();
      expect(within(payment(2)).getByText(ROW_REFUSAL)).toBeInTheDocument();
    });

    it("keeps the schedule's total reason when a blank payment row is added after the refusal", async () => {
      serve(record({ payment_choice: 'installments', installments: THREE }));
      refuse({ installments: [TOTAL_REFUSAL] });
      renderPage();
      await choice('installments');
      await pressContinue();
      expect(await screen.findByText(TOTAL_REFUSAL)).toBeInTheDocument();
      await addPayment();
      expect(screen.getByText(TOTAL_REFUSAL)).toBeInTheDocument();
    });

    it('places a reason when a blank payment row was added while the save was out', async () => {
      let release!: () => void;
      const held = new Promise<void>((resolve) => (release = resolve));
      serve(record({ payment_choice: 'installments', installments: THREE }));
      server.use(
        http.put(URL, async () => {
          await held;
          return HttpResponse.json({ installments: { '1': [ROW_REFUSAL] } }, { status: 400 });
        })
      );
      renderPage();
      await choice('installments');
      await pressContinue();
      await addPayment();
      release();
      expect(await within(payment(2)).findByText(ROW_REFUSAL)).toBeInTheDocument();
      expect(screen.queryByText(FEE_SAVE_FAILED)).not.toBeInTheDocument();
    });

    it('keeps a whole-schedule server reason until a row changes or the next save is sent', async () => {
      let puts = 0;
      let release!: () => void;
      const held = new Promise<void>((resolve) => (release = resolve));
      const saved = record({ payment_choice: 'installments', installments: ANDRES });
      serve(saved);
      server.use(
        http.put(URL, async () => {
          puts += 1;
          if (puts === 1) {
            return HttpResponse.json({ installments: [TOTAL_REFUSAL] }, { status: 400 });
          }
          await held;
          return HttpResponse.json(saved);
        })
      );
      renderPage();
      await choice('installments');
      await pressContinue();
      expect(await screen.findByText(TOTAL_REFUSAL)).toBeInTheDocument();
      // A row edit takes it away, since a fixed row would otherwise sit under a stale total
      // (autosave): 10/26/2026 is a Monday
      await userEvent.clear(dateOf(2));
      await userEvent.type(dateOf(2), '10/26/2026');
      expect(screen.queryByText(TOTAL_REFUSAL)).not.toBeInTheDocument();
      await pressContinue();
      expect(screen.queryByText(TOTAL_REFUSAL)).not.toBeInTheDocument();
      release();
      await screen.findByText('moved on');
    });
  });

  describe('words, links and names', () => {
    it("shows the block's words in the form's order, with each court link", async () => {
      serve(record({ payment_choice: 'installments', installments: ANDRES }));
      renderPage();
      await choice('installments');
      const inOrder = [
        screen.getByRole('heading', { level: 4, name: FORM_103A_TITLE }),
        paragraph(FORM_103A_PART_1),
        paragraph(FEE_INSTALLMENT_INTRO),
        paragraph(FEE_INSTALLMENT_LATER),
        paragraph(FORM_103A_LINE_2),
        paragraph(FEE_COURT_CLOSES),
        paragraph(FORM_103A_LINE_2_DEADLINE),
        paragraph(FORM_103A_YOU_PROPOSE),
        payment(1),
        payment(2),
        payment(3),
        payment(4),
        paragraph(`${FORM_103A_TOTAL}: $338.00`),
        paragraph(FORM_103A_TOTAL_NOTE),
        paragraph(fill(FEE_AMOUNT, { fee: '$338.00' })),
        paragraph(FEE_120_DAYS),
        paragraph(FEE_TERMS_RULE),
        paragraph(FEE_TERMS_JUDGE),
        paragraph(FEE_TERMS_FEES_PAGE),
        paragraph(FEE_TERMS_READ),
        paragraph(FEE_TERMS_NOT_CHECKED),
        paragraph(FORM_103A_SAYS),
        paragraph(FORM_103A_PART_2_LEAD),
        ...FORM_103A_PART_2_BULLETS.map((bullet) => screen.getByText(bullet)),
      ];
      inOrder.slice(1).forEach((element, i) => {
        expect(follows(inOrder[i], element), element.textContent ?? '').toBe(true);
      });
      for (const element of inOrder) expect(schedule()).toContainElement(element as HTMLElement);
      const links: [string, string][] = [
        ['its orders', COURT_ADMIN_ORDERS_URL],
        ['fee schedule', FEE.source_url],
        ['Installment Information page', COURT_INSTALLMENT_INFO_URL],
        ['Fees page', COURT_FEES_URL],
      ];
      for (const [name, href] of links) {
        expect(within(schedule()).getByRole('link', { name })).toHaveAttribute('href', href);
      }
    });

    it('names every control E2E selects by, and describes each row by its reason', async () => {
      // Each row broken a different way, so every row shows a reason; payment 1 has its date chosen
      const broken: FeeInstallment[] = [
        { amount: '0', on: '' },
        { amount: '84.50', on: '10/17/2026' },
        { amount: '12.345', on: '10/23/2026' },
        { amount: '84.50', on: '13/40/2026' },
      ];
      const reasons = [
        'Type an amount above $0 for payment 1.',
        'Form 103A asks for business days. 10/17/2026 is a Saturday.',
        'Check the amount for payment 3. Use only numbers, with a period before the cents.',
        'A date is written as MM/DD/YYYY. Check the date for payment 4.',
      ];
      serve(record({ payment_choice: 'installments', installments: broken }));
      const installments = renderPage();
      await choice('installments');
      const named = (name: string) => document.querySelectorAll(`[name="${name}"]`);
      for (const i of [0, 1, 2, 3]) {
        expect(named(`installment_${i}_amount`)).toHaveLength(1);
        expect(named(`installment_${i}_date`)).toHaveLength(1);
      }
      expect(
        [...named('installment_0_on')].map((radio) => (radio as HTMLInputElement).value)
      ).toEqual(['with_petition', 'date']);
      reasons.forEach((reason, i) => {
        const row = payment(i + 1);
        const controls = [
          ...within(row).getAllByRole('textbox'),
          ...within(row).queryAllByRole('radio'),
        ];
        expect(controls.length).toBeGreaterThan(1);
        for (const control of controls) {
          const ids = (control.getAttribute('aria-describedby') ?? '').split(/\s+/).filter(Boolean);
          const described = ids.map((id) => document.getElementById(id)?.textContent ?? '');
          expect(
            described.some((text) => text.includes(reason)),
            control.outerHTML
          ).toBe(true);
        }
      });
      expect(await axe(schedule())).toHaveNoViolations();
      installments.unmount();

      serve(record(EVERY_LINE_YES));
      renderPage();
      await choice('waiver');
      for (const name of ['paid_anyone_answer', 'promised_to_pay_answer', 'someone_paid_answer']) {
        expect([...named(name)].map((radio) => (radio as HTMLInputElement).value)).toEqual([
          'no',
          'yes',
        ]);
      }
      const ticks = [
        'paid_whom_attorney',
        'paid_whom_preparer',
        'paid_whom_someone_else',
        'promised_whom_attorney',
        'promised_whom_preparer',
        'promised_whom_someone_else',
        'someone_paid_whom_attorney',
        'someone_paid_whom_preparer',
        'someone_paid_whom_someone_else',
        'someone_paid_by_parent',
        'someone_paid_by_sibling',
        'someone_paid_by_friend',
        'someone_paid_by_clergy',
        'someone_paid_by_someone_else',
      ];
      const boxes = [
        'paid_other_name',
        'promised_other_name',
        'someone_paid_other_name',
        'someone_paid_by_other_name',
        'paid_amount',
        'promised_amount',
        'someone_paid_amount',
      ];
      for (const name of [...ticks, ...boxes]) expect(named(name), name).toHaveLength(1);
    });

    it('links only the three court pages and the fee schedule, none a PDF', async () => {
      // H9: each link goes to a court page a filer can read, never a form to download
      serve(record({ payment_choice: 'installments', installments: ANDRES }));
      renderPage();
      await choice('installments');
      const hrefs = within(schedule())
        .getAllByRole('link')
        .map((link) => link.getAttribute('href') ?? '');
      expect([...hrefs].sort()).toEqual(
        [COURT_ADMIN_ORDERS_URL, COURT_FEES_URL, COURT_INSTALLMENT_INFO_URL, FEE.source_url].sort()
      );
      for (const href of hrefs) expect(href).not.toMatch(/\.pdf$/i);
    });
  });

  describe("payment 1's one when (H10)", () => {
    it('chooses the petition for payment 1 over a typed date, and back', async () => {
      const sent = serve(record());
      renderPage();
      await userEvent.click(await choice('installments'));
      await userEvent.type(amountOf(1), '338.00');
      await userEvent.click(
        within(payment(1)).getByRole('radio', { name: FORM_103A_ON_OR_BEFORE })
      );
      await userEvent.type(dateOf(1), '10/23/2026');
      await userEvent.click(
        within(payment(1)).getByRole('radio', { name: FORM_103A_WITH_PETITION })
      );
      expect(
        within(payment(1)).queryByRole('textbox', { name: FORM_103A_ON_OR_BEFORE })
      ).not.toBeInTheDocument();
      expect(screen.queryByText('Type the date for payment 1.')).not.toBeInTheDocument();
      expect(continueButton()).toBeEnabled();
      // Back to a date: the typed one is not kept, so the box is empty and asks for it
      await userEvent.click(
        within(payment(1)).getByRole('radio', { name: FORM_103A_ON_OR_BEFORE })
      );
      expect(dateOf(1)).toHaveValue('');
      expect(within(payment(1)).getByText('Type the date for payment 1.')).toBeInTheDocument();
      await userEvent.click(
        within(payment(1)).getByRole('radio', { name: FORM_103A_WITH_PETITION })
      );
      await pressContinue();
      await screen.findByText('moved on');
      expect(sent).toEqual([
        {
          payment_choice: 'installments',
          installments: [{ amount: '338.00', on: 'with_petition' }],
        },
      ]);
    });

    it('removing every row of a loaded schedule sends none', async () => {
      const sent = serve(record({ payment_choice: 'installments', installments: ANDRES }));
      renderPage();
      await choice('installments');
      for (let left = 4; left > 0; left -= 1) await removePayment(1);
      expect(
        screen.queryByRole('group', { name: fill(FEE_INSTALLMENT_ROW, { n: '1' }) })
      ).not.toBeInTheDocument();
      expect(screen.getByRole('button', { name: FEE_INSTALLMENT_ADD })).toBeInTheDocument();
      await pressContinue();
      await screen.findByText('moved on');
      expect(sent).toEqual([{ payment_choice: 'installments', installments: null }]);
    });
  });

  describe('the schedule as the page shows it', () => {
    it("under installments shows Form 103A's schedule with nothing filled in", async () => {
      serve(record());
      renderPage();
      await userEvent.click(await choice('pay_in_full'));
      expect(screen.queryByRole('region', { name: FORM_103A_TITLE })).not.toBeInTheDocument();
      await userEvent.click(await choice('installments'));
      expect(schedule()).toBeInTheDocument();
      expect(payment(1)).toBeInTheDocument();
      expect(
        screen.queryByRole('group', { name: fill(FEE_INSTALLMENT_ROW, { n: '2' }) })
      ).not.toBeInTheDocument();
      for (const radio of within(payment(1)).getAllByRole('radio')) expect(radio).not.toBeChecked();
      expect(amountOf(1)).toHaveValue('');
      expect(screen.getByText(FEE_INSTALLMENT_INTRO)).toBeInTheDocument();
      // The page asks the schedule itself now: no link to get Form 103A elsewhere
      for (const link of within(schedule()).getAllByRole('link')) {
        expect(link.getAttribute('href')).not.toContain('uscourts.gov/forms-rules');
      }
      await userEvent.click(await choice('waiver'));
      expect(screen.queryByRole('region', { name: FORM_103A_TITLE })).not.toBeInTheDocument();
    });

    it('sends the schedule it shows, without a blank row or a browser key', async () => {
      // Add stops at four rows, so three payments are typed and the fourth row is left blank
      const sent = serve(record());
      renderPage();
      await userEvent.click(await choice('installments'));
      await payWithPetition('84.50');
      await addPayment();
      await userEvent.type(dateOf(2), '10/23/2026');
      await userEvent.type(amountOf(2), '84.50');
      await addPayment();
      await userEvent.type(dateOf(3), '10/30/2026');
      await userEvent.type(amountOf(3), '169.00');
      await addPayment();
      expect(payment(4)).toBeInTheDocument();
      await pressContinue();
      await screen.findByText('moved on');
      expect(sent).toEqual([
        {
          payment_choice: 'installments',
          installments: [
            { amount: '84.50', on: 'with_petition' },
            { amount: '84.50', on: '10/23/2026' },
            { amount: '169.00', on: '10/30/2026' },
          ],
        },
      ]);
    });

    it('holds Continue with the reason beside the row', async () => {
      const weekend = [ANDRES[0], { amount: '84.50', on: '10/17/2026' }, ...ANDRES.slice(2)];
      serve(record({ payment_choice: 'installments', installments: weekend }));
      renderPage();
      await choice('installments');
      expect(
        within(payment(2)).getByText('Form 103A asks for business days. 10/17/2026 is a Saturday.')
      ).toBeInTheDocument();
      expect(continueButton()).toBeDisabled();
    });

    it("shows the total and names both figures when it isn't the fee", async () => {
      serve(record({ payment_choice: 'installments', installments: ANDRES.slice(0, 3) }));
      renderPage();
      await choice('installments');
      expect(queryTotal()).toHaveTextContent(`${FORM_103A_TOTAL}: $253.50`);
      expect(
        screen.getByText(
          'Your payments add up to $253.50. Form 103A asks for a total equal to the entire fee, $338.00.'
        )
      ).toBeInTheDocument();
      expect(continueButton()).toBeDisabled();
    });

    it('shows the no-fee sentence once and holds a typed schedule while no fee is in force', async () => {
      serve(record({ payment_choice: 'installments', installments: ANDRES, fee: null }));
      renderPage();
      await choice('installments');
      expect(screen.getAllByText(FEE_NO_FEE)).toHaveLength(1);
      expect(screen.queryByRole('link', { name: 'fee schedule' })).not.toBeInTheDocument();
      expect(continueButton()).toBeDisabled();
    });

    it('offers Add a payment only while fewer than four rows', async () => {
      serve(record());
      renderPage();
      await userEvent.click(await choice('installments'));
      for (const n of [2, 3, 4]) {
        await addPayment();
        expect(payment(n)).toBeInTheDocument();
      }
      expect(screen.queryByRole('button', { name: FEE_INSTALLMENT_ADD })).not.toBeInTheDocument();
      await removePayment(4);
      expect(screen.getByRole('button', { name: FEE_INSTALLMENT_ADD })).toBeInTheDocument();
    });

    it("never shows Form 101 line 8's sentence on the page", async () => {
      // R-40: the dashboard alone shows it
      serve(record());
      renderPage();
      for (const c of ['installments', 'pay_in_full', 'waiver'] as const) {
        await userEvent.click(await choice(c));
        expect(screen.queryByText(LINE_8_INSTALLMENTS_ATTACH)).not.toBeInTheDocument();
      }
    });

    it("counts from the server's fill date, not the browser clock", async () => {
      // R-32: in 2030 by the browser's clock, 10/23/2026 is still after the server's day
      vi.useFakeTimers({ toFake: ['Date'] });
      vi.setSystemTime(new Date('2030-01-01T12:00:00Z'));
      try {
        serve(record({ payment_choice: 'installments', installments: ANDRES }));
        renderPage();
        await choice('installments');
        expect(dateOf(2)).toHaveValue('10/23/2026');
        expect(screen.queryByText(/is before today/)).not.toBeInTheDocument();
        expect(continueButton()).toBeEnabled();
      } finally {
        vi.useRealTimers();
      }
    });

    it('keeps a stored schedule when the choice moves to the waiver', async () => {
      const sent = serve(record({ payment_choice: 'installments', installments: ANDRES }));
      renderPage();
      await userEvent.click(await choice('waiver'));
      await pressContinue();
      await screen.findByText('moved on');
      expect(sent).toHaveLength(1);
      expect(sent[0]).not.toHaveProperty('installments');
    });
  });
});

describe('Form 103B lines 17-19, under the waiver', () => {
  const yes = (question: string) =>
    userEvent.click(within(group(question)).getByRole('radio', { name: 'Yes' }));
  const no = (question: string) =>
    userEvent.click(within(group(question)).getByRole('radio', { name: 'No' }));
  const howMuch = (question: string, label: string) =>
    within(group(question)).getByRole('textbox', { name: label });

  it("shows lines 17-19 in the form's words and order", async () => {
    serve(record(EVERY_LINE_YES));
    renderPage();
    await choice('waiver');
    const heading = screen.getByRole('heading', { name: WAIVER_PART_4 });
    const lines: { question: string; lists: [string, string[]][]; howMuch: string }[] = [
      {
        question: WAIVER_LINE_17_QUESTION,
        lists: [[WAIVER_LINE_17_WHOM, WAIVER_SERVICE_CHOICES]],
        howMuch: WAIVER_LINE_17_HOW_MUCH,
      },
      {
        question: WAIVER_LINE_18_QUESTION,
        lists: [[WAIVER_LINE_18_WHOM, WAIVER_SERVICE_CHOICES]],
        howMuch: WAIVER_LINE_18_HOW_MUCH,
      },
      {
        question: WAIVER_LINE_19_QUESTION,
        lists: [
          [WAIVER_LINE_19_WHO_WAS_PAID, WAIVER_SERVICE_CHOICES],
          [WAIVER_LINE_19_WHO_PAID, WAIVER_PAYER_CHOICES],
        ],
        howMuch: WAIVER_LINE_19_HOW_MUCH,
      },
    ];
    let previous: Element = heading;
    for (const line of lines) {
      const lineGroup = group(line.question);
      expect(follows(previous, lineGroup), line.question).toBe(true);
      for (const [legend, words] of line.lists) {
        const list = within(lineGroup).getByRole('group', { name: legend });
        expect(within(list).getByText(WAIVER_CHECK_ALL)).toBeInTheDocument();
        for (const word of words) {
          expect(within(list).getByRole('checkbox', { name: word })).toBeInTheDocument();
        }
      }
      expect(howMuch(line.question, line.howMuch)).toBeInTheDocument();
      previous = lineGroup;
    }
  });

  it('shows lines 17-19 before FEE_OTHER_LINES_NOTE', async () => {
    serve(record());
    renderPage();
    await userEvent.click(await choice('waiver'));
    const heading = screen.getByRole('heading', { name: WAIVER_PART_4 });
    expect(follows(group(WAIVER_LINE_9_QUESTION), heading)).toBe(true);
    expect(follows(group(WAIVER_LINE_19_QUESTION), screen.getByText(FEE_OTHER_LINES_NOTE))).toBe(
      true
    );
  });

  it('under the waiver asks lines 17-19 and sends details only under Yes', async () => {
    const sent = serve(record());
    renderPage();
    await userEvent.click(await choice('waiver'));
    for (const radio of within(group(WAIVER_LINE_17_QUESTION)).getAllByRole('radio')) {
      expect(radio).not.toBeChecked();
    }
    await yes(WAIVER_LINE_17_QUESTION);
    const whom = within(group(WAIVER_LINE_17_QUESTION)).getByRole('group', {
      name: WAIVER_LINE_17_WHOM,
    });
    await userEvent.click(within(whom).getByRole('checkbox', { name: 'An attorney' }));
    await userEvent.click(within(whom).getByRole('checkbox', { name: 'Someone else' }));
    await userEvent.type(
      within(whom).getByRole('textbox', { name: 'Someone else' }),
      'Demo Typing Service'
    );
    await userEvent.type(howMuch(WAIVER_LINE_17_QUESTION, WAIVER_LINE_17_HOW_MUCH), ' 150.00');
    // Line 18: a name typed and then its "Someone else" unticked is not sent
    await yes(WAIVER_LINE_18_QUESTION);
    const promised = within(group(WAIVER_LINE_18_QUESTION)).getByRole('group', {
      name: WAIVER_LINE_18_WHOM,
    });
    await userEvent.click(within(promised).getByRole('checkbox', { name: 'Someone else' }));
    await userEvent.type(within(promised).getByRole('textbox', { name: 'Someone else' }), 'Demo');
    await userEvent.click(within(promised).getByRole('checkbox', { name: 'Someone else' }));
    await userEvent.click(
      within(promised).getByRole('checkbox', { name: WAIVER_SERVICE_CHOICES[1] })
    );
    // Line 19: what is typed under its Yes stays out of the body once it is No
    await yes(WAIVER_LINE_19_QUESTION);
    await userEvent.type(howMuch(WAIVER_LINE_19_QUESTION, WAIVER_LINE_19_HOW_MUCH), '75.00');
    await no(WAIVER_LINE_19_QUESTION);
    await pressContinue();
    await screen.findByText('moved on');
    expect(sent).toEqual([
      {
        payment_choice: 'waiver',
        income_change_answer: null,
        installments_explanation: '',
        others_covered_answer: null,
        expense_change_answer: null,
        paid_anyone_answer: 'yes',
        paid_whom: ['attorney', 'someone_else'],
        paid_other_name: 'Demo Typing Service',
        paid_amount: '150.00',
        promised_to_pay_answer: 'yes',
        promised_whom: ['preparer'],
        promised_amount: '',
        someone_paid_answer: 'no',
      },
    ]);
  }, 15000);

  it('stops each box at the width it saves', async () => {
    serve(record(EVERY_LINE_YES));
    const { container } = renderPage();
    await choice('waiver');
    const box = (name: string) => container.querySelector(`input[name="${name}"]`);
    for (const name of [
      'paid_other_name',
      'promised_other_name',
      'someone_paid_other_name',
      'someone_paid_by_other_name',
    ] as const) {
      expect(box(name), name).toHaveAttribute('maxLength', String(FILING_FEE_TEXT_LIMITS[name]));
    }
    for (const name of ['paid_amount', 'promised_amount', 'someone_paid_amount']) {
      expect(box(name), name).toHaveAttribute('maxLength', '16');
    }
  });

  it('says how many characters each Someone else box takes', async () => {
    serve(record(EVERY_LINE_YES));
    const { container } = renderPage();
    await choice('waiver');
    for (const name of [
      'paid_other_name',
      'promised_other_name',
      'someone_paid_other_name',
      'someone_paid_by_other_name',
    ] as const) {
      const box = container.querySelector(`input[name="${name}"]`);
      expect(box, name).toHaveAccessibleName('Someone else');
      expect(box, name).toHaveAccessibleDescription(
        fill(FEE_NAME_BOX_ROOM, { room: String(FILING_FEE_TEXT_LIMITS[name]) })
      );
    }
  });

  it("holds Continue on a Form 103B amount the form can't print", async () => {
    serve(record());
    renderPage();
    await userEvent.click(await choice('waiver'));
    await yes(WAIVER_LINE_18_QUESTION);
    const box = howMuch(WAIVER_LINE_18_QUESTION, WAIVER_LINE_18_HOW_MUCH);
    await userEvent.type(box, '12.345');
    expect(box).toHaveAccessibleDescription(FEE_AMOUNT_SHAPE);
    expect(continueButton()).toBeDisabled();
  });

  it('a malformed amount left under a No holds nothing', async () => {
    // 4h-15: an amount counts only under its line's Yes, and a No sends none
    const sent = serve(record());
    renderPage();
    await userEvent.click(await choice('waiver'));
    await yes(WAIVER_LINE_17_QUESTION);
    await userEvent.type(howMuch(WAIVER_LINE_17_QUESTION, WAIVER_LINE_17_HOW_MUCH), '12.345');
    expect(continueButton()).toBeDisabled();
    await no(WAIVER_LINE_17_QUESTION);
    expect(continueButton()).toBeEnabled();
    expect(screen.queryByText(FEE_AMOUNT_SHAPE)).not.toBeInTheDocument();
    await yes(WAIVER_LINE_17_QUESTION);
    expect(howMuch(WAIVER_LINE_17_QUESTION, WAIVER_LINE_17_HOW_MUCH)).toHaveAccessibleDescription(
      FEE_AMOUNT_SHAPE
    );
    expect(continueButton()).toBeDisabled();
    await no(WAIVER_LINE_17_QUESTION);
    await pressContinue();
    await screen.findByText('moved on');
    expect(sent).toHaveLength(1);
    expect(sent[0]).toMatchObject({ paid_anyone_answer: 'no' });
    expect(sent[0]).not.toHaveProperty('paid_amount');
  });
});

describe('the step as the wizard times it', () => {
  const hide = () => userEvent.click(screen.getByRole('button', { name: 'Hide step' }));
  const show = () => userEvent.click(screen.getByRole('button', { name: 'Show step' }));
  // Fake time that still ticks, so MSW and user-event keep working while the debounce is stepped
  const later = (ms: number) => act(() => vi.advanceTimersByTimeAsync(ms));

  beforeEach(() => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
  });
  afterEach(() => {
    vi.useRealTimers();
  });

  it('a visit sends nothing', async () => {
    const sent = serve(record({ payment_choice: 'installments', installments: ANDRES }));
    renderPage();
    await choice('installments');
    await later(3000);
    await hide();
    await show();
    await choice('installments');
    await later(3000);
    expect(sent).toEqual([]);
  });

  it('a choice saves by itself after two seconds, and takes no focus', async () => {
    const sent = serve(record());
    renderPage();
    const radio = await choice('pay_in_full');
    await userEvent.click(radio);
    await later(1500);
    expect(sent).toEqual([]);
    await later(1000);
    await waitFor(() => expect(sent).toEqual([{ payment_choice: 'pay_in_full' }]));
    expect(radio).toHaveFocus();
    // What it saved is the loaded copy now: nothing more goes
    await later(3000);
    expect(sent).toHaveLength(1);
  });

  it('a half-typed schedule is not sent, and is still there after leaving and coming back', async () => {
    const sent = serve(record());
    renderPage();
    await userEvent.click(await choice('installments'));
    await payWithPetition('84.50');
    await later(3000);
    expect(continueButton()).toBeDisabled();
    await hide();
    await show();
    await later(3000);
    expect(within(payment(1)).getByRole('radio', { name: FORM_103A_WITH_PETITION })).toBeChecked();
    expect(amountOf(1)).toHaveValue('84.50');
    expect(continueButton()).toBeDisabled();
    expect(sent).toEqual([]);
  });

  it('a refused save shows its reason beside the payment and Continue stays', async () => {
    serve(record({ payment_choice: 'installments', installments: ANDRES }));
    let puts = 0;
    server.use(
      http.put(URL, () => {
        puts += 1;
        return HttpResponse.json({ installments: { '0': [ROW_REFUSAL] } }, { status: 400 });
      })
    );
    renderPage();
    await choice('installments');
    await pressContinue();
    expect(await within(payment(1)).findByText(ROW_REFUSAL)).toBeInTheDocument();
    expect(screen.queryByText('moved on')).not.toBeInTheDocument();
    expect(screen.queryByText(FEE_SAVE_FAILED)).not.toBeInTheDocument();
    expect(continueButton()).toBeEnabled();
    // A refused body is not sent again by itself
    await later(5000);
    expect(puts).toBe(1);
  });

  it("the fee and the court's limit refresh on return while typing is kept", async () => {
    serve(record({ payment_choice: 'installments' }));
    renderPage();
    await choice('installments');
    await payWithPetition('84.50');
    expect(screen.getByText(/\$1,995\.00 a month/)).toBeInTheDocument();
    await hide();
    serve(
      record({
        payment_choice: 'installments',
        fee: { ...FEE, amount: '350.00' },
        information: { ...SARAH, limit_monthly: '2100.00' },
      })
    );
    await show();
    expect(await screen.findByText(/\$2,100\.00 a month/)).toBeInTheDocument();
    expect(paragraph(fill(FEE_AMOUNT, { fee: '$350.00' }))).toBeInTheDocument();
    expect(within(payment(1)).getByRole('radio', { name: FORM_103A_WITH_PETITION })).toBeChecked();
    expect(amountOf(1)).toHaveValue('84.50');
  });

  it('an overtaken save that fails leaves no reason on the step', async () => {
    let puts = 0;
    let release!: () => void;
    const held = new Promise<void>((resolve) => (release = resolve));
    const saved = record({ payment_choice: 'installments', installments: ANDRES });
    serve(saved);
    server.use(
      http.put(URL, async () => {
        puts += 1;
        if (puts > 1) return HttpResponse.json(saved);
        await held;
        return HttpResponse.json({ installments: { '1': [ROW_REFUSAL] } }, { status: 400 });
      })
    );
    renderPage();
    await choice('installments');
    await pressContinue();
    // A second save goes out while the first is on its way, so the first is overtaken
    await userEvent.clear(dateOf(2));
    await userEvent.type(dateOf(2), '10/26/2026');
    await pressContinue();
    await screen.findByText('moved on');
    release();
    await later(500);
    expect(puts).toBe(2);
    expect(screen.queryByText(ROW_REFUSAL)).not.toBeInTheDocument();
    expect(screen.queryByText(FEE_SAVE_FAILED)).not.toBeInTheDocument();
  });

  it('marks the reasons that hold Continue, for the wizard to focus', async () => {
    const weekend = [ANDRES[0], { amount: '84.50', on: '10/17/2026' }, ...ANDRES.slice(2)];
    serve(record({ payment_choice: 'installments', installments: weekend }));
    const first = renderPage();
    await choice('installments');
    const reason = within(payment(2)).getByText(
      'Form 103A asks for business days. 10/17/2026 is a Saturday.'
    );
    expect(reason.closest('[data-hold-reason]')).toHaveAttribute('tabindex', '-1');
    first.unmount();

    serve(record(EVERY_LINE_YES));
    renderPage();
    await choice('waiver');
    const box = within(group(WAIVER_LINE_17_QUESTION)).getByRole('textbox', {
      name: WAIVER_LINE_17_HOW_MUCH,
    });
    await userEvent.type(box, '12.345');
    const amountReason = within(group(WAIVER_LINE_17_QUESTION)).getByText(FEE_AMOUNT_SHAPE);
    expect(amountReason).toHaveAttribute('data-hold-reason');
    expect(amountReason).toHaveAttribute('tabindex', '-1');
  });
});

describe('Form 103A filed: what the screen shows is what the server holds', () => {
  const later = (ms: number) => act(() => vi.advanceTimersByTimeAsync(ms));
  beforeEach(() => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
  });
  afterEach(() => {
    vi.useRealTimers();
  });

  const typeInto = async (box: HTMLElement, text: string) => {
    await userEvent.clear(box);
    await userEvent.type(box, text);
  };

  it('sends a schedule typed back to what loaded once a different one has been saved', async () => {
    const sent = serve(
      record({ payment_choice: 'installments', installments: ANDRES, form_103a_filed: true })
    );
    renderPage();
    await choice('installments');
    // A valid B: the first two payments trade a dollar
    await typeInto(amountOf(1), '85.50');
    await typeInto(amountOf(2), '83.50');
    await later(2500);
    await waitFor(() => expect(sent).toHaveLength(1));
    expect(sent[0]).toHaveProperty('installments');
    // A again: the server holds B, so A must go
    await typeInto(amountOf(1), '84.50');
    await typeInto(amountOf(2), '84.50');
    await later(2500);
    await waitFor(() => expect(sent).toHaveLength(2));
    expect(sent[1]).toEqual({ payment_choice: 'installments', installments: ANDRES });
  });

  it('clears the stored schedule when every row is removed after a save that made it filed', async () => {
    // Nothing stored; the save's reply says Form 103A is filed
    const sent: Record<string, unknown>[] = [];
    server.use(
      http.get(URL, () => HttpResponse.json(record())),
      http.put(URL, async ({ request }) => {
        const body = (await request.json()) as Record<string, unknown>;
        sent.push(body);
        return HttpResponse.json(record({ ...body, form_103a_filed: true }));
      })
    );
    renderPage();
    await userEvent.click(await choice('installments'));
    await payWithPetition('338.00');
    await later(2500);
    await waitFor(() => expect(sent).toHaveLength(1));
    await removePayment(1);
    await later(2500);
    await waitFor(() => expect(sent).toHaveLength(2));
    expect(sent[1]).toEqual({ payment_choice: 'installments', installments: null });
  });

  it('sends nothing more by itself after the schedule saved', async () => {
    const sent: Record<string, unknown>[] = [];
    server.use(
      http.get(URL, () => HttpResponse.json(record())),
      http.put(URL, async ({ request }) => {
        const body = (await request.json()) as Record<string, unknown>;
        sent.push(body);
        return HttpResponse.json(record({ ...body, form_103a_filed: true }));
      })
    );
    renderPage();
    await userEvent.click(await choice('installments'));
    await payWithPetition('338.00');
    await later(2500);
    await waitFor(() => expect(sent).toHaveLength(1));
    await later(6000);
    expect(sent).toHaveLength(1);
  });

  it('sends nothing more by itself after a stored filed schedule was changed and saved', async () => {
    const sent = serve(
      record({ payment_choice: 'installments', installments: ANDRES, form_103a_filed: true })
    );
    renderPage();
    await choice('installments');
    await typeInto(amountOf(1), '85.50');
    await typeInto(amountOf(2), '83.50');
    await later(2500);
    await waitFor(() => expect(sent).toHaveLength(1));
    await later(6000);
    expect(sent).toHaveLength(1);
  });

  it('sends the schedule whole after a save of it failed, since a failed save may have been stored', async () => {
    const sent: Record<string, unknown>[] = [];
    server.use(
      http.get(URL, () =>
        HttpResponse.json(
          record({ payment_choice: 'installments', installments: ANDRES, form_103a_filed: true })
        )
      ),
      http.put(URL, async ({ request }) => {
        sent.push((await request.json()) as Record<string, unknown>);
        return HttpResponse.json({ payment_choice: ['bad'] }, { status: 400 });
      })
    );
    renderPage();
    await choice('installments');
    await typeInto(amountOf(1), '85.50');
    await typeInto(amountOf(2), '83.50');
    await later(2500);
    await waitFor(() => expect(sent).toHaveLength(1));
    await typeInto(amountOf(1), '84.50');
    await typeInto(amountOf(2), '84.50');
    await userEvent.click(screen.getByRole('button', { name: 'Continue' }));
    await waitFor(() => expect(sent.length).toBeGreaterThan(1));
    expect(sent[sent.length - 1]).toEqual({ payment_choice: 'installments', installments: ANDRES });
  });

  it('sends A whole when A is retyped and Continue pressed while the save of B is still out', async () => {
    let release!: () => void;
    const held = new Promise<void>((resolve) => (release = resolve));
    const sent: Record<string, unknown>[] = [];
    const saved = record({
      payment_choice: 'installments',
      installments: ANDRES,
      form_103a_filed: true,
    });
    server.use(
      http.get(URL, () => HttpResponse.json(saved)),
      http.put(URL, async ({ request }) => {
        const body = (await request.json()) as Record<string, unknown>;
        sent.push(body);
        if (sent.length === 1) await held;
        return HttpResponse.json({ ...saved, ...body });
      })
    );
    renderPage();
    await choice('installments');
    await typeInto(amountOf(1), '85.50');
    await typeInto(amountOf(2), '83.50');
    await later(2500);
    await waitFor(() => expect(sent).toHaveLength(1));
    await typeInto(amountOf(1), '84.50');
    await typeInto(amountOf(2), '84.50');
    await userEvent.click(screen.getByRole('button', { name: 'Continue' }));
    await waitFor(() => expect(sent).toHaveLength(2));
    release();
    expect(sent[1]).toEqual({ payment_choice: 'installments', installments: ANDRES });
  });
});
