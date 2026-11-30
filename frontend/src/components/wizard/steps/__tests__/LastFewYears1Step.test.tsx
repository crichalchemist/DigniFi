import { useEffect, useState } from 'react';
import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { axe } from 'vitest-axe';
import { LastFewYears1Step } from '../LastFewYears1Step';
import { affairsBody } from '../affairs/affairsBody';
import { fill } from '../assets/assetGaps';
import * as copy from '../../../../constants/copy';
import * as formText from '../../../../constants/formText';
import { AFFAIRS_TEXT_LIMITS } from '../../../../constants/affairsLimits';
import type { DebtRow, FinancialAffairs } from '../../../../types/api';

// Step 10 asks Form 107 lines 2 and 4-12 in the form's words, chooses nothing for the filer, keeps
// what was typed under a No, and shows nothing the form doesn't ask: no Income step figure, no
// total and no comparison (forms step 4f-ii).

// Amounts Owed rows as a fixture gives them: the amount as the API's string, which a pick reads as
// the wizard's hydrated number
const card: DebtRow = {
  _key: '7',
  id: 7,
  creditor_name: 'Demo Card Bank',
  street_address: '1 Demo Way',
  city: 'Chicago',
  state: 'IL',
  zip_code: '60601',
  amount_owed: '9800.00' as unknown as number,
  debt_type: 'credit_card',
  is_draft: false,
};
const clinic: DebtRow = {
  _key: '8',
  id: 8,
  creditor_name: 'Demo Clinic',
  street_address: '9 Demo Road',
  city: 'Joliet',
  state: 'IL',
  zip_code: '60431',
  amount_owed: '0.00' as unknown as number,
  debt_type: 'medical',
  is_draft: false,
};

interface HarnessProps {
  initial?: FinancialAffairs;
  debts?: DebtRow[];
  debtNature?: string | null;
  county?: string | null;
  l4Year?: number | null;
  fillYear?: number;
  onAnswersChange?: (next: FinancialAffairs) => void;
  onGoToStep?: (stepNumber: number) => void;
  onValidationChange?: (valid: boolean) => void;
  /** Called after each render with the answers the wizard holds */
  onHeld?: (answers: FinancialAffairs) => void;
}

/** The wizard's part: it holds the answers */
function Harness({
  initial = {},
  debts = [card, clinic],
  debtNature = 'consumer',
  county = 'Cook',
  l4Year = null,
  fillYear = 2026,
  onAnswersChange = () => {},
  onGoToStep = () => {},
  onValidationChange = () => {},
  onHeld,
}: HarnessProps) {
  const [answers, setAnswers] = useState<FinancialAffairs>(initial);
  useEffect(() => onHeld?.(answers));
  return (
    <LastFewYears1Step
      answers={answers}
      onAnswersChange={(next) => {
        setAnswers(next);
        onAnswersChange(next);
      }}
      onGoToStep={onGoToStep}
      debts={debts}
      debtNature={debtNature}
      county={county}
      l4Year={l4Year}
      fillYear={fillYear}
      onValidationChange={onValidationChange}
    />
  );
}

/** A line's fieldset, found by its radios' name */
const line = (n: number) =>
  document.querySelector(`input[name="l${n}_answer"]`)!.closest('fieldset') as HTMLElement;
const radio = (name: string, value: string) =>
  document.querySelector(`input[name="${name}"][value="${value}"]`) as HTMLInputElement;
const box = (name: string) => document.querySelector(`[name="${name}"]`) as HTMLInputElement;
const row = (legend: string) => screen.getByRole('group', { name: legend });
const lastAnswers = (spy: ReturnType<typeof vi.fn>) => spy.mock.lastCall![0] as FinancialAffairs;
// A hidden line's buttons: each name ends with the button's own word, after the words naming it
const SHOW = new RegExp(`${copy.SHOW_HIDDEN}$`);
const DELETE = new RegExp(`${copy.DELETE_HIDDEN}$`);
const pickBox = (name: string) => box(name) as unknown as HTMLSelectElement;

const STALE: FinancialAffairs = {
  l6_answer: 'yes',
  l6_branch: 'consumer',
  l6_rows: [{ _key: 'a', name: 'Demo Card Bank', paid: '600.00' }],
};

afterEach(() => {
  vi.useRealTimers();
});

describe('The last few years, part 1', () => {
  it("every line asks the form's question with nothing chosen", () => {
    render(<Harness />);
    for (const question of [
      formText.FORM_107_LINE_2,
      formText.FORM_107_LINE_4,
      formText.FORM_107_LINE_5,
      formText.FORM_107_LINE_6_CONSUMER,
      formText.FORM_107_LINE_7,
      formText.FORM_107_LINE_8,
      formText.FORM_107_LINE_9,
      formText.FORM_107_LINE_10,
      formText.FORM_107_LINE_11,
      formText.FORM_107_LINE_12,
    ]) {
      expect(screen.getByText(question)).toBeInTheDocument();
    }
    const radios = screen.getAllByRole('radio') as HTMLInputElement[];
    expect(radios).toHaveLength(20);
    for (const choice of radios) expect(choice).not.toBeChecked();
  });

  it('numbers a gap by counted rows and a legend by the rows on screen', () => {
    // G16 (a): a legend numbers the rows the filer holds, so it never jumps while they type;
    // the gap sentence numbers counted rows, as Review and the printed form do (DIG-560)
    const name = 'Demo Kettleby Family Holdings Limited Liability Company';
    expect(name.length).toBeGreaterThan(AFFAIRS_TEXT_LIMITS['l7_rows.name']);
    render(
      <Harness
        initial={{
          l7_answer: 'yes',
          l7_rows: [
            { _key: 'a', name: '  ' },
            { _key: 'b', name, date_1: '09/01/2026', paid: '700' },
          ],
        }}
      />
    );
    expect(within(row('Insider payment 2')).getByDisplayValue(name)).toBeInTheDocument();
    const sentence = fill(copy.PETITION_DETAIL_TOO_LONG_ROW, {
      label: "line 7's insider's name",
      noun: 'insider payment',
      n: '1',
      forms: 'Form 107',
    });
    expect(screen.getByRole('status')).toHaveTextContent(sentence);
  });

  it('a No hides the rows behind one line with Show and Delete, and Delete sends the empty list', async () => {
    const initial: FinancialAffairs = {
      l7_answer: 'no',
      l7_rows: [
        { _key: 'a', name: 'Demo Sister', paid: '300' },
        { _key: 'b', name: 'Demo Brother', paid: '200' },
      ],
    };
    const user = userEvent.setup();
    const shown = render(<Harness initial={initial} />);
    expect(
      within(line(7)).getByText(fill(copy.HIDDEN_ROWS_MANY, { count: '2' }))
    ).toBeInTheDocument();
    expect(screen.queryByRole('group', { name: 'Insider payment 1' })).toBeNull();
    await user.click(within(line(7)).getByRole('button', { name: SHOW }));
    expect(row('Insider payment 1')).toBeInTheDocument();
    expect(row('Insider payment 2')).toBeInTheDocument();
    shown.unmount();

    const onAnswersChange = vi.fn();
    render(<Harness initial={initial} onAnswersChange={onAnswersChange} />);
    await user.click(within(line(7)).getByRole('button', { name: DELETE }));
    expect(lastAnswers(onAnswersChange).l7_rows).toEqual([]);
    // A list with no row left goes as null, which the server reads as no rows (as Form 101's lists)
    expect(affairsBody(lastAnswers(onAnswersChange)).financial_affairs.l7_rows).toBeNull();
    expect(within(line(7)).queryByText(/saved rows are hidden/)).toBeNull();
  });

  it("line 4's amounts under a No sit behind the hidden-answers line, and Delete clears all six", async () => {
    const initial: FinancialAffairs = {
      l4_answer: 'no',
      l4_current_wages: '1200',
      l4_last_business: '300',
    };
    const user = userEvent.setup();
    const shown = render(<Harness initial={initial} />);
    expect(within(line(4)).getByText(copy.HIDDEN_ANSWERS)).toBeInTheDocument();
    expect(box('l4_current_wages')).toBeNull();
    await user.click(within(line(4)).getByRole('button', { name: SHOW }));
    expect(box('l4_current_wages').value).toBe('1200');
    shown.unmount();

    const onAnswersChange = vi.fn();
    render(<Harness initial={initial} onAnswersChange={onAnswersChange} />);
    await user.click(within(line(4)).getByRole('button', { name: DELETE }));
    expect(lastAnswers(onAnswersChange)).toMatchObject({
      l4_current_wages: null,
      l4_current_business: null,
      l4_last_wages: null,
      l4_last_business: null,
      l4_prior_wages: null,
      l4_prior_business: null,
    });
  });

  it("line 12's statement under a No sits behind the hidden-answers line", async () => {
    const initial: FinancialAffairs = {
      l12_answer: 'no',
      l12_statement: [{ _key: 's', text: 'A receiver held my car' }],
    };
    const user = userEvent.setup();
    const shown = render(<Harness initial={initial} />);
    expect(within(line(12)).getByText(copy.HIDDEN_ANSWERS)).toBeInTheDocument();
    expect(box('l12_statement_0_text')).toBeNull();
    await user.click(within(line(12)).getByRole('button', { name: SHOW }));
    expect(box('l12_statement_0_text').value).toBe('A receiver held my car');
    shown.unmount();

    const onAnswersChange = vi.fn();
    render(<Harness initial={initial} onAnswersChange={onAnswersChange} />);
    await user.click(within(line(12)).getByRole('button', { name: DELETE }));
    expect(lastAnswers(onAnswersChange).l12_statement).toBeNull();
  });

  it("line 4's boxes are labelled with the stored year and the year prompt shows only while it differs from this year", () => {
    const initial: FinancialAffairs = {
      l4_answer: 'yes',
      l4_current_wages: '1200',
      l5_answer: 'yes',
    };
    const { rerender } = render(<Harness initial={initial} l4Year={2026} fillYear={2027} />);
    const headings = [
      `${formText.FORM_107_PERIOD_CURRENT} 2026 so far`,
      `${formText.FORM_107_PERIOD_LAST} 2025`,
      `${formText.FORM_107_PERIOD_PRIOR} 2024`,
    ];
    for (const heading of headings) {
      expect(within(line(4)).getByRole('group', { name: heading })).toBeInTheDocument();
      expect(within(line(5)).getByRole('group', { name: heading })).toBeInTheDocument();
    }
    expect(
      within(line(5)).getByRole('button', { name: 'Add a 2026 income source' })
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        "These amounts were entered for 2026. Today it is 2027. Check each year's amount."
      )
    ).toBeInTheDocument();

    rerender(<Harness initial={initial} l4Year={2027} fillYear={2027} />);
    expect(screen.queryByText(/These amounts were entered for/)).toBeNull();
    expect(
      within(line(4)).getByRole('group', {
        name: `${formText.FORM_107_PERIOD_CURRENT} 2027 so far`,
      })
    ).toBeInTheDocument();
  });

  it('no prompt while no amount is stored', () => {
    render(<Harness initial={{ l4_answer: 'yes' }} l4Year={null} fillYear={2027} />);
    expect(screen.queryByText(/These amounts were entered for/)).toBeNull();
  });

  it('the prompt shows above line 5 when line 4 is No and line 5 holds amounts from an earlier year', () => {
    render(
      <Harness
        initial={{
          l4_answer: 'no',
          l5_answer: 'yes',
          l5_last_rows: [{ _key: 'r', source: 'Demo pension', amount: '500' }],
        }}
        l4Year={2025}
        fillYear={2026}
      />
    );
    const prompt = screen.getByText(
      "These amounts were entered for 2025. Today it is 2026. Check each year's amount."
    );
    // Once, above line 4's question, so above lines 4 and 5 whatever line 4 answers
    expect(screen.getAllByText(/These amounts were entered for/)).toHaveLength(1);
    expect(prompt.compareDocumentPosition(line(4)) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(prompt.compareDocumentPosition(line(5)) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(row('2024 income source 1')).toBeInTheDocument();
  });

  it("the year labels come from the server's year, never the browser clock", () => {
    vi.useFakeTimers({ toFake: ['Date'] });
    vi.setSystemTime(new Date('2031-06-01T12:00:00Z'));
    render(<Harness initial={{ l4_answer: 'yes' }} l4Year={null} fillYear={2026} />);
    expect(
      within(line(4)).getByRole('group', {
        name: `${formText.FORM_107_PERIOD_CURRENT} 2026 so far`,
      })
    ).toBeInTheDocument();
    expect(document.body.textContent).not.toContain('2031');
  });

  it('line 4 shows no figure from the Income step and no total of its own', async () => {
    render(<Harness initial={{ l4_answer: 'yes' }} debtNature={null} />);
    const user = userEvent.setup();
    await user.type(box('l4_current_wages'), '1200');
    await user.type(box('l4_current_business'), '300');
    expect(box('l4_current_wages').value).toBe('1200');
    // Text only: the figures typed stay inside their boxes
    expect(document.body.textContent).not.toContain('1500');
    expect(document.body.textContent).not.toMatch(/\$/);
  });

  it('line 6 shows no sum, count or comparison beside the rows', () => {
    render(
      <Harness
        initial={{
          l6_answer: 'yes',
          l6_branch: 'consumer',
          l6_rows: [
            { _key: 'a', name: 'Demo Card Bank', paid: '300.00' },
            { _key: 'b', name: 'Demo Auto Credit', paid: '450.00' },
          ],
        }}
      />
    );
    // The form's own sentences carry its $600; nothing else on line 6 names a figure or a count
    const text = line(6)
      .textContent!.replace(formText.FORM_107_LINE_6_CONSUMER, '')
      .replace(formText.FORM_107_LINE_6_CONSUMER_YES, '');
    expect(text).not.toMatch(/\$|750|600/);
    expect(text).not.toMatch(/\d+ (creditors|payments)/);
  });

  it('line 6 shows the debts question first while it is unanswered, and nothing holds Continue for it', async () => {
    const onGoToStep = vi.fn();
    const onValidationChange = vi.fn();
    render(
      <Harness debtNature={null} onGoToStep={onGoToStep} onValidationChange={onValidationChange} />
    );
    expect(screen.getByText(copy.AFFAIRS_LINE_6_DEBT_NATURE_FIRST)).toBeInTheDocument();
    expect(document.querySelector('input[name="l6_answer"]')).toBeNull();
    expect(screen.queryByText(formText.FORM_107_LINE_6_CONSUMER)).toBeNull();
    expect(screen.queryByText(formText.FORM_107_LINE_6_OTHER)).toBeNull();
    expect(screen.queryByRole('link')).toBeNull();
    expect(document.querySelector('a[href*="step=debts"]')).toBeNull();
    await userEvent.setup().click(screen.getByRole('button', { name: copy.GO_TO_AMOUNTS_OWED }));
    expect(onGoToStep).toHaveBeenCalledWith(6);
    expect(onValidationChange).toHaveBeenLastCalledWith(true);
    expect(onValidationChange).not.toHaveBeenCalledWith(false);
  });

  it("each row box is labelled in the form's words", async () => {
    const onAnswersChange = vi.fn();
    render(
      <Harness
        onAnswersChange={onAnswersChange}
        initial={{
          l2_answer: 'yes',
          l2_rows: [{ _key: 'a', street: '1 Demo Way', state: 'IL' }],
          l6_answer: 'yes',
          l6_branch: 'consumer',
          l6_rows: [{ _key: 'b' }],
          l8_answer: 'yes',
          l8_rows: [{ _key: 'c' }],
          l9_answer: 'yes',
          l9_rows: [{ _key: 'd' }],
          l11_answer: 'yes',
          l11_rows: [{ _key: 'e' }],
        }}
      />
    );
    const named = (legend: string, label: string) =>
      (within(row(legend)).getByLabelText(label) as HTMLInputElement).name;

    expect(named('Earlier address 1', formText.FORM_107_FROM)).toBe('l2_rows_0_from');
    expect(named('Earlier address 1', formText.FORM_107_TO)).toBe('l2_rows_0_to');
    expect(named('Earlier address 1', copy.AB_ADDRESS_LINE_2_LABEL)).toBe('l2_rows_0_street_2');
    expect(named('Earlier address 1', formText.CLAIM_STREET_LABEL)).toBe('l2_rows_0_street');
    expect(
      within(row('Earlier address 1')).getByRole('group', { name: formText.FORM_107_DATES_LIVED })
    ).toBeInTheDocument();

    expect(named('Creditor 1', formText.FORM_107_CREDITOR_NAME)).toBe('l6_rows_0_name');
    expect(named('Creditor 1', 'Payment date 1')).toBe('l6_rows_0_date_1');
    expect(named('Creditor 1', formText.FORM_107_COL_PAID)).toBe('l6_rows_0_paid');
    expect(named('Creditor 1', formText.FORM_107_COL_OWED)).toBe('l6_rows_0_owed');
    expect(named('Creditor 1', copy.AFFAIRS_PICK_LABEL)).toBe('l6_rows_0_pick');
    expect(
      (within(row('Creditor 1')).getByRole('checkbox', { name: 'Car' }) as HTMLInputElement).name
    ).toBe('l6_rows_0_car');
    expect(
      within(row('Creditor 1')).getByRole('group', { name: formText.FORM_107_PAID_FOR })
    ).toBeInTheDocument();

    expect(named('Payment 1', formText.FORM_107_INSIDER_NAME)).toBe('l8_rows_0_name');
    expect(named('Payment 1', formText.FORM_107_COL_REASON)).toBe('l8_rows_0_reason');
    expect(within(row('Payment 1')).getByText(formText.FORM_107_REASON_L8)).toBeInTheDocument();

    expect(named('Case 1', formText.FORM_107_COURT_NAME)).toBe('l9_rows_0_court_name');
    expect(named('Case 1', formText.FORM_107_COL_CASE_TITLE)).toBe('l9_rows_0_case_title');
    expect(within(row('Case 1')).queryByLabelText(copy.AB_ADDRESS_LINE_2_LABEL)).toBeNull();
    expect(
      within(row('Case 1')).getByRole('group', { name: formText.FORM_107_COL_COURT })
    ).toBeInTheDocument();
    expect(
      (within(row('Case 1')).getByRole('radio', { name: 'On appeal' }) as HTMLInputElement).name
    ).toBe('l9_rows_0_status');

    expect(named('Action 1', formText.FORM_107_CREDITOR_NAME)).toBe('l11_rows_0_name');
    expect(named('Action 1', formText.FORM_107_COL_LAST_4)).toBe('l11_rows_0_last_4');

    // A cleared state saves as a blank cell, never null
    await userEvent
      .setup()
      .selectOptions(within(row('Earlier address 1')).getByLabelText(formText.AB_STATE_LABEL), '');
    expect(lastAnswers(onAnswersChange).l2_rows![0].state).toBe('');
  });

  it("the form's instruction shows as a quotation with no lead-in", () => {
    render(<Harness />);
    const instruction = screen.getByText(formText.FORM_107_INSTRUCTION);
    expect(instruction.tagName).toBe('BLOCKQUOTE');
    expect(instruction.previousElementSibling?.textContent).not.toBe(copy.AFFAIRS_FORM_SAYS);
    const leads = screen.getAllByText(copy.AFFAIRS_FORM_SAYS);
    expect(leads).toHaveLength(2);
    expect(line(7)).toContainElement(leads[0]);
    expect(line(8)).toContainElement(leads[1]);
  });

  it("lines 7 and 8 set the form's insider sentence apart as a quotation under its lead, before the answer", () => {
    render(<Harness />);
    for (const [n, include] of [
      [7, formText.FORM_107_LINE_7_INCLUDE],
      [8, formText.FORM_107_LINE_8_INCLUDE],
    ] as const) {
      const lead = within(line(n)).getByText(copy.AFFAIRS_FORM_SAYS);
      // DigniFi's lead sits above the quotation, never inside it (4e-R7)
      expect(lead.closest('blockquote')).toBeNull();
      const quote = lead.nextElementSibling as HTMLElement;
      expect(quote.tagName).toBe('BLOCKQUOTE');
      expect(Array.from(quote.querySelectorAll('p')).map((p) => p.textContent)).toEqual([
        formText.FORM_107_INSIDERS,
        include,
      ]);
      // As on the form, the sentence comes before the answer
      const no = radio(`l${n}_answer`, 'no');
      expect(quote.compareDocumentPosition(no) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    }
  });

  it('line 6 after the debts answer changed shows the new question unanswered and the stored rows behind the hidden line', () => {
    render(<Harness initial={STALE} debtNature="business" />);
    expect(screen.getByText(formText.FORM_107_LINE_6_OTHER)).toBeInTheDocument();
    expect(radio('l6_answer', 'yes')).not.toBeChecked();
    expect(radio('l6_answer', 'no')).not.toBeChecked();
    expect(within(line(6)).getByText(copy.NOT_ANSWERED_YET)).toBeInTheDocument();
    expect(within(line(6)).getByText(copy.HIDDEN_ROWS_ONE)).toBeInTheDocument();
    expect(screen.queryByRole('group', { name: 'Creditor 1' })).toBeNull();
    // The hidden line's buttons are named by the question shown
    expect(
      within(line(6)).getByRole('button', {
        name: (name) =>
          name.startsWith(formText.FORM_107_LINE_6_OTHER) && name.endsWith(copy.SHOW_HIDDEN),
      })
    ).toBeInTheDocument();
  });

  it('a visit after the debts answer changed sends nothing', () => {
    const onAnswersChange = vi.fn();
    const held = vi.fn();
    // A copy, so a change made in place while the step shows can't pass for the load
    render(
      <Harness
        initial={structuredClone(STALE)}
        debtNature="business"
        onAnswersChange={onAnswersChange}
        onHeld={held}
      />
    );
    expect(onAnswersChange).not.toHaveBeenCalled();
    // What the step holds goes as it was loaded: the re-ask stays, and the save sends nothing new
    const body = affairsBody(held.mock.lastCall![0] as FinancialAffairs);
    expect(body).toEqual(affairsBody(STALE));
    expect(body.financial_affairs.l6_answer).toBe('yes');
    expect(body.financial_affairs.l6_branch).toBe('consumer');
  });

  it('answering line 6 under the new branch sends the answer with the branch shown', async () => {
    const onAnswersChange = vi.fn();
    render(<Harness initial={STALE} debtNature="business" onAnswersChange={onAnswersChange} />);
    await userEvent.setup().click(radio('l6_answer', 'no'));
    expect(onAnswersChange).toHaveBeenCalledTimes(1);
    expect(lastAnswers(onAnswersChange)).toMatchObject({ l6_answer: 'no', l6_branch: 'other' });
  });

  it('under a Yes to the new line 6 question, every stored row is open in the editor and none sits behind the hidden line', async () => {
    render(
      <Harness
        initial={{
          ...STALE,
          l6_rows: [
            { _key: 'a', name: 'Demo Card Bank', paid: '600.00' },
            { _key: 'b', name: 'Demo Auto Credit', paid: '900.00' },
          ],
        }}
        debtNature="business"
      />
    );
    await userEvent.setup().click(radio('l6_answer', 'yes'));
    expect(row('Creditor 1')).toBeInTheDocument();
    expect(row('Creditor 2')).toBeInTheDocument();
    expect(within(line(6)).queryByText(/saved rows? (is|are) hidden/)).toBeNull();
  });

  it('under a No to the new line 6 question the stored rows stay behind the hidden line', async () => {
    render(<Harness initial={STALE} debtNature="business" />);
    await userEvent.setup().click(radio('l6_answer', 'no'));
    expect(within(line(6)).getByText(copy.HIDDEN_ROWS_ONE)).toBeInTheDocument();
    expect(screen.queryByRole('group', { name: 'Creditor 1' })).toBeNull();
  });

  it('picking a creditor on line 6 or 7 copies its name and address and the amount owed when above zero, and the copy can be changed', async () => {
    const onAnswersChange = vi.fn();
    render(
      <Harness
        onAnswersChange={onAnswersChange}
        initial={{
          l6_answer: 'yes',
          l6_branch: 'consumer',
          l6_rows: [{ _key: 'a' }],
          l7_answer: 'yes',
          l7_rows: [{ _key: 'b', owed: '50' }],
        }}
      />
    );
    const user = userEvent.setup();
    await user.selectOptions(box('l6_rows_0_pick'), '7');
    expect(lastAnswers(onAnswersChange).l6_rows![0]).toMatchObject({
      debt_id: '7',
      name: 'Demo Card Bank',
      street: '1 Demo Way',
      street_2: '',
      city: 'Chicago',
      state: 'IL',
      zip: '60601',
      owed: '9800.00',
    });

    // A stored $0 is a blank box on Amounts Owed, so it is never copied
    await user.selectOptions(box('l7_rows_0_pick'), '8');
    expect(lastAnswers(onAnswersChange).l7_rows![0]).toMatchObject({
      debt_id: '8',
      name: 'Demo Clinic',
      city: 'Joliet',
      owed: '50',
    });

    await user.type(box('l6_rows_0_name'), ' East');
    expect(lastAnswers(onAnswersChange).l6_rows![0]).toMatchObject({
      name: 'Demo Card Bank East',
      debt_id: '7',
    });
  });

  it("a later pick of a debt with no amount owed never leaves the first creditor's amount beside the second, and keeps an amount the filer typed", async () => {
    const onAnswersChange = vi.fn();
    render(
      <Harness
        onAnswersChange={onAnswersChange}
        initial={{
          l6_answer: 'yes',
          l6_branch: 'consumer',
          l6_rows: [{ _key: 'a' }],
          l7_answer: 'yes',
          l7_rows: [{ _key: 'b' }],
        }}
      />
    );
    const user = userEvent.setup();
    await user.selectOptions(pickBox('l6_rows_0_pick'), '7');
    expect(lastAnswers(onAnswersChange).l6_rows![0].owed).toBe('9800.00');
    await user.selectOptions(pickBox('l6_rows_0_pick'), '8');
    expect(lastAnswers(onAnswersChange).l6_rows![0]).toMatchObject({
      debt_id: '8',
      name: 'Demo Clinic',
      owed: '',
    });
    expect(box('l6_rows_0_owed').value).toBe('');

    // An amount typed over the copy is the filer's, so a $0 pick leaves it
    await user.selectOptions(pickBox('l7_rows_0_pick'), '7');
    await user.clear(box('l7_rows_0_owed'));
    await user.type(box('l7_rows_0_owed'), '50');
    await user.selectOptions(pickBox('l7_rows_0_pick'), '8');
    expect(lastAnswers(onAnswersChange).l7_rows![0]).toMatchObject({
      debt_id: '8',
      name: 'Demo Clinic',
      owed: '50',
    });
  });

  it("a pick on line 8 keeps a reason already typed and never fills the insider's boxes or the amount owed", async () => {
    const onAnswersChange = vi.fn();
    const insider = {
      name: 'Demo Sister',
      street: '5 Demo Lane',
      city: 'Evanston',
      state: 'IL',
      zip: '60201',
      owed: '100',
    };
    render(
      <Harness
        onAnswersChange={onAnswersChange}
        initial={{
          l8_answer: 'yes',
          l8_rows: [
            { _key: 'a', ...insider, reason: 'Repaid my sister' },
            { _key: 'b', reason: '' },
          ],
        }}
      />
    );
    const user = userEvent.setup();
    await user.selectOptions(box('l8_rows_0_pick'), '7');
    const first = lastAnswers(onAnswersChange).l8_rows![0];
    expect(first.reason).toBe('Demo Card Bank\n1 Demo Way\nChicago, IL 60601\nRepaid my sister');
    expect(first).toMatchObject({ ...insider, debt_id: '7' });
    expect(first).not.toHaveProperty('street_2');
    expect(box('l8_rows_0_name').value).toBe('Demo Sister');

    // A blank reason takes just the creditor's lines
    await user.selectOptions(box('l8_rows_1_pick'), '7');
    const second = lastAnswers(onAnswersChange).l8_rows![1];
    expect(second.reason).toBe('Demo Card Bank\n1 Demo Way\nChicago, IL 60601');
    expect(second).not.toHaveProperty('name');
    expect(second).not.toHaveProperty('owed');
  });

  it("a second pick on line 8 replaces the first pick's lines and keeps the typed reason", async () => {
    const onAnswersChange = vi.fn();
    render(
      <Harness
        onAnswersChange={onAnswersChange}
        initial={{ l8_answer: 'yes', l8_rows: [{ _key: 'a', reason: 'Repaid my sister' }] }}
      />
    );
    const user = userEvent.setup();
    await user.selectOptions(box('l8_rows_0_pick'), '7');
    await user.selectOptions(box('l8_rows_0_pick'), '8');
    expect(lastAnswers(onAnswersChange).l8_rows![0]).toMatchObject({
      debt_id: '8',
      reason: 'Demo Clinic\n9 Demo Road\nJoliet, IL 60431\nRepaid my sister',
    });
  });

  it("a pick on line 8 never pushes the reason past the record's ceiling and keeps the filer's words", async () => {
    // More than 500 characters in one cell is a 400 for the whole step 10 save, and autosave would
    // send that same body again, so a pick that would pass it changes nothing
    const lines = 'Demo Card Bank\n1 Demo Way\nChicago, IL 60601';
    const fits = 'r'.repeat(500 - lines.length - 1);
    const tooLong = `${fits}r`;
    const onAnswersChange = vi.fn();
    render(
      <Harness
        onAnswersChange={onAnswersChange}
        initial={{
          l8_answer: 'yes',
          l8_rows: [
            { _key: 'a', reason: fits },
            { _key: 'b', reason: tooLong },
          ],
        }}
      />
    );
    const user = userEvent.setup();
    await user.selectOptions(box('l8_rows_0_pick'), '7');
    expect(lastAnswers(onAnswersChange).l8_rows![0].reason).toBe(`${lines}\n${fits}`);
    const calls = onAnswersChange.mock.calls.length;
    await user.selectOptions(box('l8_rows_1_pick'), '7');
    // Nothing changes, so the pick still shows no debt beside the reason as typed
    expect(onAnswersChange).toHaveBeenCalledTimes(calls);
    expect(pickBox('l8_rows_1_pick').value).toBe('');
    expect(box('l8_rows_1_reason').value).toBe(tooLong);
    const kept = lastAnswers(onAnswersChange).l8_rows![1];
    expect(kept).toEqual({ _key: 'b', reason: tooLong });
  });

  it('a second pick on line 8 that would pass the ceiling changes nothing, so the pick and the reason name one creditor', async () => {
    const cardLines = 'Demo Card Bank\n1 Demo Way\nChicago, IL 60601';
    const clinicLines = 'Demo Clinic\n9 Demo Road\nJoliet, IL 60431';
    // With the clinic's lines the reason is exactly 500; the card's longer lines would pass it
    const words = 'w'.repeat(500 - clinicLines.length - 1);
    expect(cardLines.length + 1 + words.length).toBeGreaterThan(500);
    const stored = {
      _key: 'a',
      debt_id: '8',
      _pickedReason: clinicLines,
      reason: `${clinicLines}\n${words}`,
    };
    const onAnswersChange = vi.fn();
    render(
      <Harness
        onAnswersChange={onAnswersChange}
        initial={{ l8_answer: 'yes', l8_rows: [stored] }}
      />
    );
    await userEvent.setup().selectOptions(pickBox('l8_rows_0_pick'), '7');
    expect(onAnswersChange).not.toHaveBeenCalled();
    // The pick still shows the clinic, whose lines the reason holds
    expect(pickBox('l8_rows_0_pick').value).toBe('8');
    expect(box('l8_rows_0_reason').value).toBe(`${clinicLines}\n${words}`);
  });

  // A loaded row never carries the browser's own copies (_pickedReason, _pickedOwed): the server
  // holds no `_` key, so after any reload a pick reads the last copy from the debt the row names
  // (FR-PICK-RELOAD)
  it("after a reload, a second pick on line 8 replaces the first creditor's lines and keeps the filer's words", async () => {
    const onAnswersChange = vi.fn();
    render(
      <Harness
        onAnswersChange={onAnswersChange}
        initial={{
          l8_answer: 'yes',
          l8_rows: [
            {
              _key: 'loaded-0',
              debt_id: '7',
              reason: 'Demo Card Bank\n1 Demo Way\nChicago, IL 60601\nRepaid my sister',
            },
          ],
        }}
      />
    );
    await userEvent.setup().selectOptions(pickBox('l8_rows_0_pick'), '8');
    expect(lastAnswers(onAnswersChange).l8_rows![0]).toMatchObject({
      debt_id: '8',
      reason: 'Demo Clinic\n9 Demo Road\nJoliet, IL 60431\nRepaid my sister',
    });
  });

  it('after a reload, a pick of a debt with no amount owed clears the amount the last pick copied, and keeps one the filer typed', async () => {
    const loaded = {
      debt_id: '7',
      name: 'Demo Card Bank',
      street: '1 Demo Way',
      city: 'Chicago',
      state: 'IL',
      zip: '60601',
      date_1: '09/01/2026',
      paid: '900.00',
    };
    const onAnswersChange = vi.fn();
    render(
      <Harness
        onAnswersChange={onAnswersChange}
        initial={{
          l6_answer: 'yes',
          l6_branch: 'consumer',
          l6_rows: [{ _key: 'loaded-0', ...loaded, owed: '9800.00' }],
          l7_answer: 'yes',
          l7_rows: [{ _key: 'loaded-0', ...loaded, owed: '5000.00' }],
        }}
      />
    );
    const user = userEvent.setup();
    await user.selectOptions(pickBox('l6_rows_0_pick'), '8');
    expect(lastAnswers(onAnswersChange).l6_rows![0]).toMatchObject({
      debt_id: '8',
      name: 'Demo Clinic',
      owed: '',
    });

    await user.selectOptions(pickBox('l7_rows_0_pick'), '8');
    expect(lastAnswers(onAnswersChange).l7_rows![0]).toMatchObject({
      debt_id: '8',
      name: 'Demo Clinic',
      owed: '5000.00',
    });
  });

  it('a line 8 pick of a debt with no name or address changes nothing while the reason holds the last pick, so the pick and the reason name one creditor', async () => {
    const blank: DebtRow = {
      _key: '9',
      id: 9,
      creditor_name: '',
      street_address: '',
      city: '',
      state: '',
      zip_code: '',
      amount_owed: '0.00' as unknown as number,
      debt_type: 'other',
      is_draft: false,
    };
    const reason = 'Demo Card Bank\n1 Demo Way\nChicago, IL 60601\nRepaid my sister';
    const onAnswersChange = vi.fn();
    render(
      <Harness
        onAnswersChange={onAnswersChange}
        debts={[card, blank]}
        initial={{ l8_answer: 'yes', l8_rows: [{ _key: 'loaded-0', debt_id: '7', reason }] }}
      />
    );
    await userEvent.setup().selectOptions(pickBox('l8_rows_0_pick'), '9');
    expect(onAnswersChange).not.toHaveBeenCalled();
    expect(pickBox('l8_rows_0_pick').value).toBe('7');
    expect(box('l8_rows_0_reason').value).toBe(reason);
  });

  it("nothing on line 6 is ticked from the debt's type", async () => {
    const onAnswersChange = vi.fn();
    render(
      <Harness
        onAnswersChange={onAnswersChange}
        initial={{ l6_answer: 'yes', l6_branch: 'consumer', l6_rows: [{ _key: 'a' }] }}
      />
    );
    await userEvent.setup().selectOptions(box('l6_rows_0_pick'), '7');
    for (const tick of within(row('Creditor 1')).getAllByRole('checkbox')) {
      expect(tick).not.toBeChecked();
    }
    for (const cell of ['mortgage', 'car', 'credit_card', 'loan', 'vendors', 'other']) {
      expect(lastAnswers(onAnswersChange).l6_rows![0]).not.toHaveProperty(cell);
    }
  });

  it("a pick that writes a name past its box's cap is named in the step's status region, as Review names it", async () => {
    // A typed name stops at its cap, but a pick copies Amounts Owed's name whole (FR-PICK-CAP)
    const longName = 'Illinois Department of Employment Security';
    expect(longName.length).toBe(AFFAIRS_TEXT_LIMITS['l6_rows.name'] + 1);
    render(
      <Harness
        debts={[{ ...card, creditor_name: longName }]}
        initial={{
          l6_answer: 'yes',
          l6_branch: 'consumer',
          l6_rows: [{ _key: 'a', date_1: '09/01/2026', paid: '900.00' }],
        }}
      />
    );
    const sentence = fill(copy.PETITION_DETAIL_TOO_LONG_ROW, {
      label: "line 6's creditor's name",
      noun: 'creditor',
      n: '1',
      forms: 'Form 107',
    });
    const status = screen.getByRole('status');
    expect(status).not.toHaveTextContent(sentence);

    await userEvent.setup().selectOptions(pickBox('l6_rows_0_pick'), '7');

    expect(box('l6_rows_0_name').value).toBe(longName);
    expect(status).toHaveTextContent(sentence);
  });

  it('a row whose picked debt is no longer listed shows nothing copied and no debt chosen', () => {
    const onAnswersChange = vi.fn();
    render(
      <Harness
        onAnswersChange={onAnswersChange}
        debts={[card]}
        initial={{
          l7_answer: 'yes',
          l7_rows: [{ _key: 'a', debt_id: '99', name: 'Demo Old Lender' }],
        }}
      />
    );
    const pick = box('l7_rows_0_pick') as unknown as HTMLSelectElement;
    expect(pick.value).toBe('');
    expect(pick.selectedOptions[0].textContent).toBe(copy.AFFAIRS_PICK_PLACEHOLDER);
    expect(
      (within(pick).getByRole('option', { name: 'Demo Card Bank' }) as HTMLOptionElement).selected
    ).toBe(false);
    // The stored id stays as it is, so a visit sends nothing new
    expect(onAnswersChange).not.toHaveBeenCalled();
  });

  it('an amount with a third decimal place says dollars and cents by its box and is still saved as typed', async () => {
    const onAnswersChange = vi.fn();
    render(
      <Harness
        onAnswersChange={onAnswersChange}
        initial={{ l5_answer: 'yes', l5_current_rows: [{ _key: 'a' }] }}
      />
    );
    await userEvent.setup().type(box('l5_current_rows_0_amount'), '12.345');
    expect(box('l5_current_rows_0_amount')).toHaveAccessibleDescription(copy.AMOUNT_DECIMALS);
    expect(lastAnswers(onAnswersChange).l5_current_rows![0].amount).toBe('12.345');
  });

  it('a negative amount says so by its box and is still saved as typed', async () => {
    const onAnswersChange = vi.fn();
    render(
      <Harness
        onAnswersChange={onAnswersChange}
        initial={{ l6_answer: 'yes', l6_branch: 'consumer', l6_rows: [{ _key: 'a' }] }}
      />
    );
    await userEvent.setup().type(box('l6_rows_0_paid'), '-24000');
    expect(box('l6_rows_0_paid')).toHaveAccessibleDescription(copy.AMOUNT_NEGATIVE);
    expect(lastAnswers(onAnswersChange).l6_rows![0].paid).toBe('-24000');
  });

  it('a too-large amount says so by its box and is still saved as typed', async () => {
    const onAnswersChange = vi.fn();
    render(<Harness onAnswersChange={onAnswersChange} initial={{ l4_answer: 'yes' }} />);
    await userEvent.setup().type(box('l4_last_wages'), '10000000000');
    expect(box('l4_last_wages')).toHaveAccessibleDescription(copy.AMOUNT_TOO_LARGE);
    expect(lastAnswers(onAnswersChange).l4_last_wages).toBe('10000000000');
  });

  it('zeros past the cents save as typed', async () => {
    const onAnswersChange = vi.fn();
    render(
      <Harness
        onAnswersChange={onAnswersChange}
        initial={{ l11_answer: 'yes', l11_rows: [{ _key: 'a' }] }}
      />
    );
    await userEvent.setup().type(box('l11_rows_0_amount'), '100.000');
    expect(lastAnswers(onAnswersChange).l11_rows![0].amount).toBe('100.000');
    // The form prints only two places, so the box says why this one prints blank
    expect(box('l11_rows_0_amount')).toHaveAccessibleDescription(copy.AMOUNT_DECIMALS);
  });

  it('a blank new row stays out of the save, so Add alone, or Add then Remove, sends nothing', async () => {
    const initial: FinancialAffairs = { l7_answer: 'yes' };
    const onAnswersChange = vi.fn();
    render(<Harness onAnswersChange={onAnswersChange} initial={initial} />);
    const user = userEvent.setup();
    await user.click(screen.getByRole('button', { name: copy.AFFAIRS_L7_ADD }));
    expect(row('Insider payment 1')).toBeInTheDocument();
    expect(lastAnswers(onAnswersChange).l7_rows).toHaveLength(1);
    // The body equals the loaded one, so autosave sends nothing and reopens nothing
    expect(affairsBody(lastAnswers(onAnswersChange))).toEqual(affairsBody(initial));
    await user.click(
      screen.getByRole('button', { name: fill(copy.AFFAIRS_L7_REMOVE, { n: '1' }) })
    );
    expect(lastAnswers(onAnswersChange).l7_rows).toEqual([]);
    expect(affairsBody(lastAnswers(onAnswersChange))).toEqual(affairsBody(initial));
  });

  it('a cleared row is left out', async () => {
    const onAnswersChange = vi.fn();
    render(
      <Harness
        onAnswersChange={onAnswersChange}
        initial={{ l7_answer: 'yes', l7_rows: [{ _key: 'a', name: 'Demo Sister' }] }}
      />
    );
    await userEvent.setup().clear(box('l7_rows_0_name'));
    expect(affairsBody(lastAnswers(onAnswersChange)).financial_affairs.l7_rows).toBeNull();
  });

  it('a box stops at its measured cap', async () => {
    const onAnswersChange = vi.fn();
    render(
      <Harness
        onAnswersChange={onAnswersChange}
        initial={{ l6_answer: 'yes', l6_branch: 'consumer', l6_rows: [{ _key: 'a' }] }}
      />
    );
    const cap = AFFAIRS_TEXT_LIMITS['l6_rows.name'];
    expect(box('l6_rows_0_name').maxLength).toBe(cap);
    const user = userEvent.setup();
    await user.click(box('l6_rows_0_name'));
    await user.paste('C'.repeat(cap + 20));
    expect(lastAnswers(onAnswersChange).l6_rows![0].name).toBe('C'.repeat(cap));
  });

  it('dates and ZIPs are masked', async () => {
    render(
      <Harness
        initial={{
          l6_answer: 'yes',
          l6_branch: 'consumer',
          l6_rows: [{ _key: 'a' }],
          l11_answer: 'yes',
          l11_rows: [{ _key: 'b' }],
        }}
      />
    );
    const user = userEvent.setup();
    await user.type(box('l6_rows_0_date_1'), '10022026');
    expect(box('l6_rows_0_date_1').value).toBe('10/02/2026');
    await user.type(box('l6_rows_0_zip'), '60601');
    expect(box('l6_rows_0_zip').value).toBe('60601');
    await user.type(box('l6_rows_0_zip'), '-1234567');
    expect(box('l6_rows_0_zip').value).toBe('606011234');
    await user.type(box('l11_rows_0_last_4'), '12a345');
    expect(box('l11_rows_0_last_4').value).toBe('1234');
  });

  it("the public-record notice names the clerk of the county's division, or none before a county is chosen", () => {
    const cook = render(<Harness county="Cook" />);
    expect(screen.getByRole('note')).toHaveTextContent(copy.CLERK_PHONE_EASTERN);
    cook.unmount();
    render(<Harness county={null} />);
    expect(screen.getByRole('note').textContent).toBe(copy.PUBLIC_RECORD_NOTICE);
  });

  it("each definition panel's summary is its own question and closes with the help-desk pointer", () => {
    render(<Harness />);
    const summaries = Array.from(document.querySelectorAll('summary'));
    expect(summaries.map((summary) => summary.textContent)).toEqual([
      copy.WHAT_DOES_GARNISHED_MEAN,
      copy.WHAT_DOES_CUSTODIAN_MEAN,
    ]);
    const [garnished, custodian] = summaries.map((summary) => summary.closest('details')!);
    expect(line(10)).toContainElement(garnished);
    expect(line(12)).toContainElement(custodian);
    const quoted = (panel: HTMLElement) =>
      Array.from(panel.querySelectorAll('blockquote p')).map((p) => p.textContent);
    const outside = (panel: HTMLElement) =>
      Array.from(panel.querySelectorAll(':scope > p')).map((p) => p.textContent);
    // The quotation holds only the instructions' own words; DigniFi's lead sits right above it,
    // inside the panel and outside the quotation (owner copy, 4e-R7)
    expect(quoted(garnished)).toEqual([formText.GARNISHMENT_GLOSSARY]);
    expect(outside(garnished)).toEqual([
      copy.AFFAIRS_GARNISHMENT_GLOSSARY_LEAD,
      formText.GARNISHMENT_GLOSSARY_CITATION,
      copy.PLANS_EFFECTS_HELP,
    ]);
    expect(garnished.querySelector('blockquote')!.previousElementSibling).toHaveTextContent(
      copy.AFFAIRS_GARNISHMENT_GLOSSARY_LEAD
    );
    expect(quoted(custodian)).toEqual(formText.STATUTE_101_11.split('\n'));
    expect(outside(custodian)).toEqual([formText.STATUTE_101_11_CITATION, copy.PLANS_EFFECTS_HELP]);
    for (const panel of [garnished, custodian]) expect(panel).not.toHaveAttribute('open');
  });

  it("line 6's Other box shows only while Other is ticked", async () => {
    render(
      <Harness initial={{ l6_answer: 'yes', l6_branch: 'consumer', l6_rows: [{ _key: 'a' }] }} />
    );
    const creditor = row('Creditor 1');
    expect(within(creditor).queryByRole('textbox', { name: 'Other' })).toBeNull();
    await userEvent.setup().click(within(creditor).getByRole('checkbox', { name: 'Other' }));
    expect(within(creditor).getByRole('textbox', { name: 'Other' })).toBeInTheDocument();
  });

  it('words kept under an unticked Other wait behind the hidden-answers line, and Show and Delete each do their part', async () => {
    const user = userEvent.setup();
    const kept: FinancialAffairs = {
      l6_answer: 'yes',
      l6_branch: 'consumer',
      l6_rows: [{ _key: 'a', name: 'Demo Union', other_text: 'Demo dues' }],
    };
    const shown = render(<Harness initial={kept} />);
    expect(within(row('Creditor 1')).getByText(copy.HIDDEN_ANSWERS)).toBeInTheDocument();
    expect(within(row('Creditor 1')).queryByRole('textbox', { name: 'Other' })).toBeNull();
    await user.click(screen.getByRole('button', { name: `Creditor 1 ${copy.SHOW_HIDDEN}` }));
    expect(
      (within(row('Creditor 1')).getByRole('textbox', { name: 'Other' }) as HTMLInputElement).value
    ).toBe('Demo dues');
    shown.unmount();

    const deleted = vi.fn();
    const second = render(<Harness initial={kept} onAnswersChange={deleted} />);
    await user.click(screen.getByRole('button', { name: `Creditor 1 ${copy.DELETE_HIDDEN}` }));
    expect(lastAnswers(deleted).l6_rows![0].other_text).toBe('');
    second.unmount();

    // Unticking Other never clears the words: they wait behind the line again
    const unticked = vi.fn();
    render(
      <Harness
        onAnswersChange={unticked}
        initial={{ ...kept, l6_rows: [{ _key: 'a', name: 'Demo Union', other: 'yes' }] }}
      />
    );
    await user.type(within(row('Creditor 1')).getByRole('textbox', { name: 'Other' }), 'Dues');
    await user.click(within(row('Creditor 1')).getByRole('checkbox', { name: 'Other' }));
    expect(lastAnswers(unticked).l6_rows![0].other_text).toBe('Dues');
    expect(within(row('Creditor 1')).getByText(copy.HIDDEN_ANSWERS)).toBeInTheDocument();
  });

  it("each hidden line's Show and Delete are named by their line, so no two buttons share a name", () => {
    render(
      <Harness
        initial={{
          l2_answer: 'no',
          l2_rows: [{ _key: 'a', street: '1 Demo Way' }],
          l4_answer: 'no',
          l4_current_wages: '1200',
          l6_answer: 'yes',
          l6_branch: 'consumer',
          l6_rows: [{ _key: 'b', name: 'Demo Union', other_text: 'Demo dues' }],
          l7_answer: 'no',
          l7_rows: [{ _key: 'c', name: 'Demo Sister' }],
          l8_answer: 'no',
          l8_rows: [{ _key: 'd', name: 'Demo Brother' }],
          l12_answer: 'no',
          l12_statement: [{ _key: 'e', text: 'A receiver held my car' }],
        }}
      />
    );
    const names: string[] = [];
    screen.getAllByRole('button', {
      name: (name) => {
        const hidden = SHOW.test(name) || DELETE.test(name);
        if (hidden) names.push(name);
        return hidden;
      },
    });
    // Lines 2, 4, 7, 8 and 12, and line 6's Other words: a Show and a Delete each
    expect(names).toHaveLength(12);
    expect(new Set(names).size).toBe(names.length);
    // One line's names: its question first, then the button's own word
    for (const word of [copy.SHOW_HIDDEN, copy.DELETE_HIDDEN]) {
      expect(
        within(line(7)).getByRole('button', {
          name: (name) => name.startsWith(formText.FORM_107_LINE_7) && name.endsWith(word),
        })
      ).toBeInTheDocument();
    }
  });

  it("a line's Show and Delete are named by its question alone, never its required mark", () => {
    // A screen reader reads the name whole: "required Show" would tell the filer the button is a
    // required answer
    render(
      <Harness initial={{ l7_answer: 'no', l7_rows: [{ _key: 'c', name: 'Demo Sister' }] }} />
    );
    for (const word of [copy.SHOW_HIDDEN, copy.DELETE_HIDDEN]) {
      expect(
        within(line(7)).getByRole('button', { name: `${formText.FORM_107_LINE_7} ${word}` })
      ).toBeInTheDocument();
    }
  });

  it("the step's open answers show in a polite status region", async () => {
    render(<Harness initial={{ l7_answer: 'yes' }} />);
    const status = screen.getByRole('status');
    expect(status).not.toHaveAttribute('aria-live', 'assertive');
    const sentences = () => Array.from(status.querySelectorAll('p')).map((p) => p.textContent);
    expect(sentences()[0]).toBe(copy.AFFAIRS_GATE_L2);
    expect(sentences()).toContain(copy.AFFAIRS_GATE_L6);
    expect(sentences()).not.toContain(copy.AFFAIRS_GATE_L7);
    expect(sentences()).toContain(copy.AFFAIRS_DETAIL_L7_NONE);
    await userEvent.setup().click(radio('l2_answer', 'no'));
    expect(sentences()).not.toContain(copy.AFFAIRS_GATE_L2);
  });

  it('the step has no axe violations', async () => {
    const { container } = render(
      <Harness
        l4Year={2025}
        initial={{
          l2_answer: 'yes',
          l2_rows: [{ _key: 'a', street: '1 Demo Way' }],
          l4_answer: 'yes',
          l4_current_wages: '12.345',
          l5_answer: 'yes',
          l5_current_rows: [{ _key: 'b', source: 'Demo pension', amount: '400' }],
          l6_answer: 'yes',
          l6_branch: 'consumer',
          l6_rows: [{ _key: 'c', other: 'yes', other_text: 'Demo dues' }],
          l7_answer: 'no',
          l7_rows: [{ _key: 'd', name: 'Demo Sister' }],
          l8_answer: 'yes',
          l8_rows: [{ _key: 'e' }],
          l9_answer: 'yes',
          l9_rows: [{ _key: 'f', status: 'pending' }],
          l10_answer: 'yes',
          l10_rows: [{ _key: 'g', garnished: 'yes' }],
          l11_answer: 'yes',
          l11_rows: [{ _key: 'h' }],
          l12_answer: 'yes',
          l12_statement: [{ _key: 'i', text: 'A receiver held my car' }],
        }}
      />
    );
    expect(await axe(container)).toHaveNoViolations();
    // axe walks every line opened with its rows, which takes longer than the 5 s default
  }, 20000);
});
