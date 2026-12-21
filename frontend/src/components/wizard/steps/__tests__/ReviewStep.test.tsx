import { fireEvent, render, screen, within } from '@testing-library/react';
import { vi } from 'vitest';
import { ReviewStep, laterIsoDate } from '../ReviewStep';
import { fill } from '../claims/claimNames';
import { mockGuide } from '../../../../test/mocks/handlers';
import {
  GUIDE_ADDRESS_EASTERN,
  GUIDE_ADDRESS_WESTERN,
  GUIDE_CERTIFICATE_CLERK,
  GUIDE_CERTIFICATE_CLERK_NO_DIVISION,
  GUIDE_COUNSELING_NOT_YET,
  GUIDE_SIGNING_SUPP,
  GUIDE_SIGNING_SUPP_REVIEW,
  GUIDE_TITLE,
  GUIDE_WHERE_BOTH,
  INTENTION_GAP_NONE,
  LEASE_GAP_UNDECIDED,
  REVIEW_ASSISTANCE,
  REVIEW_DEDUCTIONS,
  REVIEW_ENTRIES,
  REVIEW_GAPS_UNAVAILABLE,
  REVIEW_HOUSEHOLD_COUNT,
  REVIEW_LINE_3,
  REVIEW_LINKED_PAYMENTS,
  REVIEW_MONTHLY_TOTAL,
  REVIEW_DETAIL_COUNSELING,
  REVIEW_DETAIL_COUNSELING_NOT_YET,
  REVIEW_GATE_AWARE_CONSEQUENCES,
  REVIEW_GATE_AWARE_FRAUD,
  REVIEW_GATE_PAID_PREPARER,
  REVIEW_GATE_UPL_ACKNOWLEDGED,
  REVIEW_NOTHING_MISSING,
  REVIEW_PRINTS_ATTACHED_PAGES,
  REVIEW_PRINTS_BY_HAND,
  REVIEW_PRINTS_FORM_101_LINE,
  REVIEW_PRINTS_FORM_107,
  REVIEW_PRINTS_HEADING,
  REVIEW_PRINTS_LINE_17_NOTE,
  PRIORITY_NO,
  PRIORITY_NOT_SURE,
  REVIEW_NOW_DIFFERENT,
  REVIEW_PAST_DUE,
  REVIEW_RENT_OR_LOT_RENT,
  REVIEW_TYPED_TOTAL,
  REVIEW_SPOUSE_NOW_DIFFERENT,
  VALUE_UNKNOWN_HEADING,
  VENUE_DIVISION_EASTERN,
  VENUE_DIVISION_WESTERN,
} from '../../../../constants/copy';
import {
  FORM_101_LINE_13_NO,
  FORM_101_LINE_15,
  FORM_101_LINE_17_CHAPTER_7,
  FORM_101_LINE_7_CHAPTER_7,
  FORM_107_ATTACHED_PAGES,
  ILND_PACKET_MAIL_CHICAGO,
  ILND_PACKET_MAIL_ROCKFORD,
  MARRIAGE_ANSWER_WORDS,
  NONPRIORITY_AMOUNT_LABEL,
  PRIORITY_AMOUNT_LABEL,
  PRIORITY_TYPE_WORDS,
} from '../../../../constants/formText';
import type { PetitionAnswers } from '../../../../types/api';

// ReviewStep summarizes whatever the earlier steps captured. Assets and debts
// can arrive partially filled (a row the user started but never named), so the
// component must never render the raw `undefined`/`NaN` that an unguarded
// template literal would produce. These tests pin those null-guards.
// Review's answers, all given: no Review gate or detail is open, so a test about another part of
// Review sees the page it saw before Review asked them (R-39, PL-11)
const ANSWERED_REVIEW: PetitionAnswers = {
  credit_counseling: 'certificate',
  aware_consequences: 'yes',
  aware_fraud: 'yes',
  paid_preparer: 'no',
  upl_acknowledged: 'yes',
};

const baseProps = {
  petitionAnswers: ANSWERED_REVIEW,
  onPetitionChange: vi.fn(),
  debtorData: {},
  incomeData: {},
  expenseData: {},
  assetsData: [],
  debtsData: [],
  contractsData: [],
  codebtorsData: [],
  householdCount: null,
  county: null,
  spouseIncomeData: {},
  entries: null,
  spouseEntries: null,
  gaps: null,
  gapsStatus: 'loading' as const,
  guideFacts: mockGuide,
};

const value = (label: string) => screen.getByText(label).nextElementSibling;

describe('ReviewStep null-safe rendering', () => {
  it('falls back to placeholders for old assets and debts missing a name or type', () => {
    render(
      <ReviewStep
        {...baseProps}
        assetsData={[
          {
            id: 1,
            ab_line: null,
            description: 'My House',
            asset_type: 'real_property',
            current_value: 250000,
          },
          { id: 2 }, // bare entry — no line, description, type or value (id only for the React key)
        ]}
        debtsData={[
          { id: 1, creditor_name: 'Visa', debt_type: 'credit_card', amount_owed: 4200 },
          { id: 3, creditor_name: 'Demo Clinic', debt_type: 'medical', amount_owed: 80 },
          { id: 2 }, // bare entry
        ]}
        onValidationChange={vi.fn()}
      />
    );

    // Named entries keep their label and a humanized type suffix.
    expect(screen.getByText(/My House/)).toHaveTextContent('(Real estate or home)');
    expect(screen.getByText(/Visa/)).toHaveTextContent('(Credit card)');
    expect(screen.getByText(/Demo Clinic/)).toHaveTextContent('(Medical bill)');

    // Bare entries get dignity-preserving placeholders, never blanks.
    expect(screen.getByText('One item')).toBeInTheDocument();
    expect(screen.getByText('Unnamed Creditor')).toBeInTheDocument();

    // The whole point: no `undefined` or `NaN` ever leaks into the summary,
    // even from the row the user left empty.
    expect(document.body.textContent).not.toMatch(/undefined|NaN/);
  });

  // DIG-166: the filer's last look before completing includes steps 7 and 8, so a lost or
  // doubled contract or codebtor shows here instead of only on Schedules G and H.
  it('lists the contracts and codebtors the filer saved, or says there are none', () => {
    const { rerender } = render(
      <ReviewStep
        {...baseProps}
        contractsData={[
          {
            id: 4,
            counterparty_name: 'Oak Street Apartments',
            contract_type: 'lease',
            description: 'Apartment lease',
          },
          {
            id: 5,
            counterparty_name: 'Demo Gym',
            contract_type: 'contract',
            description: 'Membership',
          },
        ]}
        codebtorsData={[
          {
            id: 3,
            name: 'Sam Doe',
            street_address: '',
            city: 'Chicago',
            state: 'IL',
            zip_code: '',
            relationship: 'former_spouse',
          },
          {
            id: 4,
            name: 'Demo Cosigner',
            street_address: '',
            city: '',
            state: '',
            zip_code: '',
            relationship: '',
          },
        ]}
        onValidationChange={vi.fn()}
      />
    );

    expect(screen.getByText('Contracts & Leases (2)')).toBeInTheDocument();
    expect(screen.getByText(/Oak Street Apartments/)).toHaveTextContent('(Lease)');
    expect(screen.getByText(/Demo Gym/)).toHaveTextContent('(Executory Contract)');
    expect(screen.getByText('Codebtors (2)')).toBeInTheDocument();
    expect(screen.getByText(/Sam Doe/)).toHaveTextContent('(Former Spouse)');
    expect(screen.getByText(/Demo Cosigner/)).toHaveTextContent(/^Demo Cosigner$/);
    expect(document.body.textContent).not.toMatch(
      /auto_loan|credit_card|former_spouse|undefined|NaN/
    );

    rerender(<ReviewStep {...baseProps} onValidationChange={vi.fn()} />);

    expect(screen.getByText('No contracts or leases listed.')).toBeInTheDocument();
    expect(screen.getByText('No codebtors listed.')).toBeInTheDocument();
  });

  it('names a row with no name in words', () => {
    render(
      <ReviewStep
        {...baseProps}
        contractsData={[{ id: 6, counterparty_name: '', contract_type: 'lease', description: '' }]}
        codebtorsData={[
          {
            id: 7,
            name: '',
            street_address: '',
            city: '',
            state: '',
            zip_code: '',
            relationship: '',
          },
        ]}
        onValidationChange={vi.fn()}
      />
    );

    expect(screen.getByText(/Unnamed contract/)).toHaveTextContent('Unnamed contract (Lease)');
    expect(screen.getByText('Unnamed codebtor')).toBeInTheDocument();
  });

  it('says the filer has no amounts owed when they pressed it', () => {
    const { rerender } = render(
      <ReviewStep
        {...baseProps}
        claimAnswers={{ no_debts: true }}
        debtsData={[]}
        onValidationChange={vi.fn()}
      />
    );
    expect(screen.getByText('You said you have no amounts owed.')).toBeInTheDocument();
    expect(screen.queryByText('No amounts owed listed.')).not.toBeInTheDocument();

    rerender(<ReviewStep {...baseProps} debtsData={[]} onValidationChange={vi.fn()} />);
    expect(screen.getByText('No amounts owed listed.')).toBeInTheDocument();

    rerender(
      <ReviewStep
        {...baseProps}
        claimAnswers={{ no_debts: true }}
        debtsData={[{ id: 1, creditor_name: 'Demo Bank', debt_type: 'credit_card' }]}
        onValidationChange={vi.fn()}
      />
    );
    expect(screen.queryByText('You said you have no amounts owed.')).not.toBeInTheDocument();
    expect(screen.getByText(/Demo Bank/)).toBeInTheDocument();
  });

  it('says the filer has no contracts or codebtors when they answered No', () => {
    const { rerender } = render(
      <ReviewStep
        {...baseProps}
        claimAnswers={{ contracts_answer: 'no', codebtors_answer: 'no' }}
        onValidationChange={vi.fn()}
      />
    );
    expect(screen.getByText('You said you have no contracts or leases.')).toBeInTheDocument();
    expect(screen.getByText('You said you have no codebtors.')).toBeInTheDocument();
    expect(screen.queryByText('No contracts or leases listed.')).not.toBeInTheDocument();
    expect(screen.queryByText('No codebtors listed.')).not.toBeInTheDocument();

    rerender(<ReviewStep {...baseProps} onValidationChange={vi.fn()} />);
    expect(screen.getByText('No contracts or leases listed.')).toBeInTheDocument();
    expect(screen.getByText('No codebtors listed.')).toBeInTheDocument();
  });

  // What the server's gap list does to Review (step 4a, 4a-R3): the list is information for the
  // filer; only a gate in a list that came back locks the button, since the server refuses a gate
  // anyway.
  describe('the server gap list', () => {
    const NO_INCOME = {
      message: 'Enter your income by source on the Income step.',
      step: 'income_info',
      kind: 'gate' as const,
    };
    const NO_ALIAS = {
      message: 'Say whether you have used another name.',
      step: 'debtor_info',
      kind: 'detail' as const,
    };

    it('is valid once the server lists no gate gap, and not while one stands', () => {
      const onValidationChange = vi.fn();
      const { rerender } = render(
        <ReviewStep
          {...baseProps}
          gaps={[]}
          gapsStatus="done"
          onValidationChange={onValidationChange}
        />
      );
      expect(onValidationChange).toHaveBeenLastCalledWith(true);

      rerender(
        <ReviewStep
          {...baseProps}
          gaps={[NO_INCOME]}
          gapsStatus="done"
          onValidationChange={onValidationChange}
        />
      );
      expect(onValidationChange).toHaveBeenLastCalledWith(false);
    });

    it('a detail gap never blocks Complete', () => {
      const onValidationChange = vi.fn();
      render(
        <ReviewStep
          {...baseProps}
          gaps={[NO_ALIAS]}
          gapsStatus="done"
          onValidationChange={onValidationChange}
        />
      );
      expect(onValidationChange).toHaveBeenLastCalledWith(true);
      expect(onValidationChange).not.toHaveBeenCalledWith(false);
    });

    it('says Nothing is missing with an empty list', () => {
      const { container } = render(
        <ReviewStep {...baseProps} gaps={[]} gapsStatus="done" onValidationChange={vi.fn()} />
      );
      expect(container.querySelector('.review-reasons')).toHaveTextContent(REVIEW_NOTHING_MISSING);
    });

    it('lists each gap with a way to its step', () => {
      const onGoToStep = vi.fn();
      render(
        <ReviewStep
          {...baseProps}
          gaps={[NO_INCOME, NO_ALIAS]}
          gapsStatus="done"
          onValidationChange={vi.fn()}
          onGoToStep={onGoToStep}
        />
      );
      expect(screen.getByText(NO_INCOME.message)).toBeInTheDocument();
      expect(screen.getByText(NO_ALIAS.message)).toBeInTheDocument();
      expect(screen.queryByText(REVIEW_NOTHING_MISSING)).not.toBeInTheDocument();

      fireEvent.click(screen.getByRole('button', { name: 'Go to Income' }));
      expect(onGoToStep).toHaveBeenCalledWith(2);
    });

    it("a gap on a step the wizard doesn't know shows its words and no button", () => {
      render(
        <ReviewStep
          {...baseProps}
          gaps={[
            {
              message: 'Tell us about the last few years.',
              step: 'not_a_step',
              kind: 'detail',
            },
          ]}
          gapsStatus="done"
          onValidationChange={vi.fn()}
        />
      );
      expect(screen.getByText('Tell us about the last few years.')).toBeInTheDocument();
      expect(screen.queryByRole('button', { name: /^Go to / })).not.toBeInTheDocument();
    });

    // Review lists step 9's open rows once, through its one gap list (R-REVIEW-ONCE): no second
    // section, and no heading of its own
    it('shows each open Form 108 choice once, with a link to Your Plans', () => {
      const onGoToStep = vi.fn();
      const open = [
        {
          message: fill(INTENTION_GAP_NONE, { name: 'Demo Auto Credit' }),
          step: 'plans',
          kind: 'detail' as const,
          forms: ['form_108'],
        },
        {
          message: fill(LEASE_GAP_UNDECIDED, { name: 'Demo Auto Leasing' }),
          step: 'plans',
          kind: 'detail' as const,
          forms: ['form_108'],
        },
      ];
      render(
        <ReviewStep
          {...baseProps}
          gaps={open}
          gapsStatus="done"
          onValidationChange={vi.fn()}
          onGoToStep={onGoToStep}
        />
      );
      for (const gap of open) expect(screen.getAllByText(gap.message)).toHaveLength(1);
      const links = screen.getAllByRole('button', { name: 'Go to Your Plans' });
      expect(links).toHaveLength(2);
      expect(screen.queryByText('Form 108 choices you left open')).not.toBeInTheDocument();

      fireEvent.click(links[0]);
      expect(onGoToStep).toHaveBeenCalledWith(9);
    });

    it('an unreachable check leaves Complete enabled and says so', () => {
      const onValidationChange = vi.fn();
      render(
        <ReviewStep
          {...baseProps}
          gaps={null}
          gapsStatus="failed"
          onValidationChange={onValidationChange}
        />
      );
      expect(onValidationChange).toHaveBeenLastCalledWith(true);
      expect(screen.getByText(REVIEW_GAPS_UNAVAILABLE)).toBeInTheDocument();
    });

    it('a failed check never says Nothing is missing, and an empty list never says it failed', () => {
      const { container, rerender } = render(
        <ReviewStep {...baseProps} gaps={null} gapsStatus="failed" onValidationChange={vi.fn()} />
      );
      expect(container.querySelector('.review-reasons')).toHaveTextContent(REVIEW_GAPS_UNAVAILABLE);
      expect(screen.queryByText(REVIEW_NOTHING_MISSING)).not.toBeInTheDocument();

      rerender(
        <ReviewStep {...baseProps} gaps={[]} gapsStatus="done" onValidationChange={vi.fn()} />
      );
      expect(container.querySelector('.review-reasons')).toHaveTextContent(REVIEW_NOTHING_MISSING);
      expect(screen.queryByText(REVIEW_GAPS_UNAVAILABLE)).not.toBeInTheDocument();
    });

    it('a failed check lists the reasons it was given, with a way to each step, in place of the failure sentence', () => {
      const onValidationChange = vi.fn();
      const onGoToStep = vi.fn();
      render(
        <ReviewStep
          {...baseProps}
          gaps={[NO_INCOME]}
          gapsStatus="failed"
          onValidationChange={onValidationChange}
          onGoToStep={onGoToStep}
        />
      );
      expect(screen.getByText(NO_INCOME.message)).toBeInTheDocument();
      expect(screen.queryByText(REVIEW_GAPS_UNAVAILABLE)).not.toBeInTheDocument();
      expect(screen.queryByText(REVIEW_NOTHING_MISSING)).not.toBeInTheDocument();
      fireEvent.click(screen.getByRole('button', { name: 'Go to Income' }));
      expect(onGoToStep).toHaveBeenCalledWith(2);
      // Only a list that came back locks Complete
      expect(onValidationChange).toHaveBeenLastCalledWith(true);
    });

    it('a check that has not answered leaves Complete enabled', () => {
      const onValidationChange = vi.fn();
      const { container } = render(
        <ReviewStep
          {...baseProps}
          gaps={null}
          gapsStatus="loading"
          onValidationChange={onValidationChange}
        />
      );
      expect(onValidationChange).toHaveBeenLastCalledWith(true);
      expect(container.querySelector('.review-reasons')).toBeEmptyDOMElement();
    });
  });
});

it("Review shows the marriage answer in the form's words, the household count and the county", () => {
  const { rerender } = render(
    <ReviewStep
      {...baseProps}
      incomeData={{ marital_status: 'married_together' }}
      householdCount={4}
      county="Cook"
      onValidationChange={vi.fn()}
    />
  );
  expect(value('County')).toHaveTextContent('Cook');
  expect(value('Your marriage')).toHaveTextContent(
    'Married and your spouse is NOT filing with you. You and your spouse are: Living in the same household and are not legally separated'
  );
  expect(value('People in your home, counting you')).toHaveTextContent(/^4$/);
  rerender(
    <ReviewStep
      {...baseProps}
      incomeData={{ marital_status: 'not_married' }}
      householdCount={1}
      county="Kane"
      onValidationChange={vi.fn()}
    />
  );
  expect(value('Your marriage')).toHaveTextContent(/^Not married$/);
});

it('Review shows a count not worked out yet as not answered yet', () => {
  render(<ReviewStep {...baseProps} onValidationChange={vi.fn()} />);
  for (const label of ['County', 'Your marriage', 'People in your home, counting you']) {
    expect(value(label)).toHaveTextContent(/^Not answered yet$/);
  }
  expect(document.body.textContent).not.toMatch(/null|undefined|NaN/);
});

it("Review shows a spouse who is filing in that answer's own words, with no sub-answer in front", () => {
  render(
    <ReviewStep
      {...baseProps}
      incomeData={{ marital_status: 'married_spouse_filing' }}
      onValidationChange={vi.fn()}
    />
  );
  expect(value('Your marriage')).toHaveTextContent(
    new RegExp(`^${MARRIAGE_ANSWER_WORDS.married_spouse_filing}$`)
  );
});

it('Review shows a household count of 0 as 0, not as not answered yet', () => {
  render(
    <ReviewStep
      {...baseProps}
      incomeData={{ marital_status: 'not_married' }}
      householdCount={0}
      onValidationChange={vi.fn()}
    />
  );
  expect(value(REVIEW_HOUSEHOLD_COUNT)).toHaveTextContent(/^0$/);
});

it('Review shows each new answer, or not answered yet', () => {
  const { unmount } = render(
    <ReviewStep
      {...baseProps}
      incomeData={{
        marital_status: 'not_married',
        income_now_different: 'no',
        assistance_answer: 'yes',
      }}
      entries={[]}
      expenseData={{ expenses_include_others: 'yes' }}
      onValidationChange={vi.fn()}
    />
  );
  expect(value(REVIEW_NOW_DIFFERENT)).toHaveTextContent(/^No$/);
  expect(value(REVIEW_ASSISTANCE)).toHaveTextContent(/^Yes$/);
  expect(value(REVIEW_ENTRIES)).toHaveTextContent(/^None$/);
  expect(value(REVIEW_LINE_3)).toHaveTextContent(/^Yes$/);
  unmount();

  render(<ReviewStep {...baseProps} onValidationChange={vi.fn()} />);
  for (const label of [REVIEW_NOW_DIFFERENT, REVIEW_ASSISTANCE, REVIEW_ENTRIES, REVIEW_LINE_3]) {
    expect(value(label)).toHaveTextContent(/^Not answered yet$/);
  }
});

it('Review lists each business or property by its description', () => {
  render(
    <ReviewStep
      {...baseProps}
      entries={[
        {
          kind: 'business',
          description: 'Rideshare and delivery driving',
          gross: 1000,
          expenses: 200,
          current_gross: null,
          current_expenses: null,
        },
      ]}
      onValidationChange={vi.fn()}
    />
  );
  expect(value(REVIEW_ENTRIES)).toHaveTextContent('Rideshare and delivery driving');
});

it("Review shows the spouse's answers only for a spouse at home", () => {
  const { unmount } = render(
    <ReviewStep
      {...baseProps}
      incomeData={{ marital_status: 'married_together' }}
      spouseIncomeData={{ income_now_different: 'no' }}
      onValidationChange={vi.fn()}
    />
  );
  expect(value(REVIEW_SPOUSE_NOW_DIFFERENT)).toHaveTextContent(/^No$/);
  unmount();

  render(
    <ReviewStep
      {...baseProps}
      incomeData={{ marital_status: 'not_married' }}
      onValidationChange={vi.fn()}
    />
  );
  expect(screen.queryByText(REVIEW_SPOUSE_NOW_DIFFERENT)).toBeNull();
});

it('Review shows a Take-home pay section between Income and Monthly Expenses', () => {
  const first = render(
    <ReviewStep
      {...baseProps}
      incomeData={{ monthly_gross_wages: 3000, payroll_tax: 400 }}
      onValidationChange={vi.fn()}
    />
  );
  const titles = Array.from(document.querySelectorAll('.review-section-title')).map(
    (node) => node.textContent ?? ''
  );
  const among = titles.filter((t) => ['Income', 'Take-home pay', 'Monthly Expenses'].includes(t));
  expect(among).toEqual(['Income', 'Take-home pay', 'Monthly Expenses']);
  expect(value(REVIEW_DEDUCTIONS)).toHaveTextContent('$400.00');
  first.unmount();

  const second = render(
    <ReviewStep
      {...baseProps}
      incomeData={{ monthly_gross_wages: 3000 }}
      onValidationChange={vi.fn()}
    />
  );
  expect(value(REVIEW_DEDUCTIONS)).toHaveTextContent(/^Not answered yet$/);
  second.unmount();

  render(<ReviewStep {...baseProps} onValidationChange={vi.fn()} />);
  expect(value(REVIEW_DEDUCTIONS)).toHaveTextContent('$0.00');
});

describe('Review of Schedule A/B', () => {
  const street = { id: 1, ab_line: '1', current_value: 8000, details: { street: '1 Elm' } };
  const cash = { id: 2, ab_line: '16', current_value: 0, description: '', details: {} };
  const car = { id: 3, ab_line: '3', current_value: 500, details: { make: 'Ford' } };
  const shares = {
    id: 4,
    ab_line: '19',
    description: 'Oak Bakery',
    current_value: null,
    details: { value_unknown: true },
  };

  // The rows the filer's own answers made: the print note's four items (4i-i) and the guide's
  // (4i-iii) are the page's own words and are not among them
  const listItems = () => {
    const printNote = screen.getByRole('heading', { name: REVIEW_PRINTS_HEADING }).parentElement;
    return Array.from(document.querySelectorAll('.review-list-item'))
      .filter((item) => !printNote?.contains(item) && !item.closest('.filing-guide'))
      .map((item) => item.textContent);
  };

  it('lists the rows by Part with each line number, in the form order, whatever order they came in', () => {
    render(
      <ReviewStep
        {...baseProps}
        assetsData={[shares, cash, car, street]}
        onValidationChange={vi.fn()}
      />
    );

    const headings = Array.from(document.querySelectorAll('.ab-subheading')).map(
      (heading) => heading.textContent
    );
    expect(headings).toEqual([
      expect.stringMatching(/^Part 1/),
      expect.stringMatching(/^Part 2/),
      expect.stringMatching(/^Part 4/),
      VALUE_UNKNOWN_HEADING,
    ]);
    expect(listItems().slice(0, 4)).toEqual([
      expect.stringContaining('Line 1: 1 Elm'),
      expect.stringContaining('Line 3: Ford'),
      expect.stringContaining('Line 16: Cash'),
      expect.stringContaining('Line 19: Oak Bakery'),
    ]);
  });

  // A replacement string reads $ as a pattern, so Review would show something the filer never typed
  it.each(['TV $& stand', '$$', "$'", '$`'])('prints %s as the filer typed it', (typed) => {
    const row = {
      id: 1,
      ab_line: '6',
      description: typed,
      current_value: null,
      details: { value_unknown: true },
    };
    render(<ReviewStep {...baseProps} assetsData={[row]} onValidationChange={vi.fn()} />);

    expect(listItems()[0]).toContain(`Line 6: ${typed}`);
    expect(
      screen.getByRole('button', { name: `Go to Assets for Line 6: ${typed}` })
    ).toBeInTheDocument();
  });

  // The form prints a line's rows by id, so a filer checking Review against it finds the same order
  it('lists the rows of one line by id as the form prints them, an unsaved row last', () => {
    const row = (id: number | undefined, description: string) => ({
      id,
      ab_line: '6',
      description,
      current_value: 1,
      details: {},
    });
    render(
      <ReviewStep
        {...baseProps}
        assetsData={[row(undefined, 'Lamp'), row(9, 'Sofa'), row(4, 'Table')]}
        onValidationChange={vi.fn()}
      />
    );

    expect(listItems()).toEqual([
      expect.stringContaining('Table'),
      expect.stringContaining('Sofa'),
      expect.stringContaining('Lamp'),
    ]);
  });

  // A typed $0 is an answer, and a value the filer doesn't know is not a $0
  it('shows a $0 as $0.00 and an unknown value in words, never as $0.00', () => {
    render(<ReviewStep {...baseProps} assetsData={[cash, shares]} onValidationChange={vi.fn()} />);

    const [cashRow, sharesRow] = listItems();
    expect(cashRow).toContain('$0.00');
    expect(sharesRow).not.toContain('$0.00');
    expect(sharesRow).toContain("You don't know");
    expect(document.body.textContent).not.toMatch(/undefined|NaN/);
  });

  it('Review lists values the filer does not know, and omits the list when there are none', () => {
    const onGoToStep = vi.fn();
    const entireOnly = {
      id: 5,
      ab_line: '3',
      current_value: 500,
      details: { make: 'Honda', entire_unknown: true },
    };
    const { unmount } = render(
      <ReviewStep
        {...baseProps}
        assetsData={[shares, street, entireOnly]}
        onValidationChange={vi.fn()}
        onGoToStep={onGoToStep}
      />
    );

    const heading = screen.getByText(VALUE_UNKNOWN_HEADING);
    const list = within(heading.nextElementSibling as HTMLElement);
    expect(list.getAllByRole('listitem').map((item) => item.textContent)).toEqual([
      expect.stringContaining('Line 3: Honda'),
      expect.stringContaining('Line 19: Oak Bakery'),
    ]);
    // One button a row, and a screen reader's list of buttons tells them apart
    fireEvent.click(list.getByRole('button', { name: 'Go to Assets for Line 3: Honda' }));
    expect(onGoToStep).toHaveBeenCalledWith(5);
    expect(
      list.getByRole('button', { name: 'Go to Assets for Line 19: Oak Bakery' })
    ).toHaveTextContent(/^Go to Assets$/);
    unmount();

    render(<ReviewStep {...baseProps} assetsData={[street, cash]} onValidationChange={vi.fn()} />);
    expect(screen.queryByText(VALUE_UNKNOWN_HEADING)).toBeNull();
  });
});

// 3c4 §8.2: Review shows what the filer typed, the payments linked on Amounts Owed and
// Contracts & Leases, and the sum the forms print, so a payment is never counted twice or lost.
describe('ReviewStep expense lines', () => {
  const james = {
    expenseData: { total_monthly_expenses: 2860, rent_or_mortgage: 1650 },
    assetsData: [{ id: 1, ab_line: '3' as const }],
    debtsData: [{ is_secured: true, secured_by: 1, monthly_payment: 350 }],
    contractsData: [
      {
        contract_type: 'lease',
        lease_kind: 'residential',
        vehicle_asset: 1,
        monthly_payment: 700,
      },
    ],
  };

  it("James's Review adds his linked car payment to what he typed", () => {
    render(
      <ReviewStep
        {...baseProps}
        {...(james as unknown as Partial<React.ComponentProps<typeof ReviewStep>>)}
        onValidationChange={vi.fn()}
      />
    );
    expect(value(REVIEW_TYPED_TOTAL)).toHaveTextContent('$2,860.00');
    // The residential lease kept its car link and must not count.
    expect(value(REVIEW_LINKED_PAYMENTS)).toHaveTextContent('$350.00');
    expect(value(REVIEW_MONTHLY_TOTAL)).toHaveTextContent('$3,210.00');
  });

  it("DeShawn's Review shows his rent or lot rent at $0 and his mortgage once", () => {
    render(
      <ReviewStep
        {...baseProps}
        expenseData={{ total_monthly_expenses: 1210, rent_or_mortgage: 0 }}
        assetsData={[{ id: 2, ab_line: '1', details: { lives_here: 'yes' } }]}
        debtsData={[
          {
            is_secured: true,
            secured_by: 2,
            home_payment_line: 'first',
            monthly_payment: 1200,
          },
        ]}
        onValidationChange={vi.fn()}
      />
    );
    expect(value(REVIEW_RENT_OR_LOT_RENT)).toHaveTextContent('$0.00');
    expect(value(REVIEW_TYPED_TOTAL)).toHaveTextContent('$1,210.00');
    expect(value(REVIEW_LINKED_PAYMENTS)).toHaveTextContent('$1,200.00');
    expect(value(REVIEW_MONTHLY_TOTAL)).toHaveTextContent('$2,410.00');
  });

  it("a scanned draft's payment counts on Review", () => {
    render(
      <ReviewStep
        {...baseProps}
        {...(james as unknown as Partial<React.ComponentProps<typeof ReviewStep>>)}
        debtsData={[{ is_secured: true, secured_by: 1, monthly_payment: 350, is_draft: true }]}
        onValidationChange={vi.fn()}
      />
    );
    expect(value(REVIEW_LINKED_PAYMENTS)).toHaveTextContent('$350.00');
  });

  it("lists each unsecured debt's priority answer and the figures given under a kind", () => {
    render(
      <ReviewStep
        {...baseProps}
        debtsData={[
          {
            id: 1,
            creditor_name: 'Demo Tax Office',
            debt_type: 'other',
            amount_owed: 3000,
            is_secured: false,
            priority_answer: 'taxes',
            priority_amount: 3000,
            nonpriority_amount: null,
            past_due_amount: 0,
          },
          {
            id: 2,
            creditor_name: 'Demo Tollway',
            debt_type: 'other',
            amount_owed: 380,
            is_secured: false,
            priority_answer: 'not_sure',
          },
          {
            id: 3,
            creditor_name: 'Demo Card Services',
            debt_type: 'credit_card',
            amount_owed: 500,
            is_secured: false,
            priority_answer: 'no',
          },
        ]}
        onValidationChange={vi.fn()}
      />
    );
    expect(screen.getByText(PRIORITY_TYPE_WORDS.taxes)).toBeInTheDocument();
    expect(
      screen.getByText(new RegExp(`${PRIORITY_AMOUNT_LABEL}.*\\$3,000\\.00`))
    ).toBeInTheDocument();
    expect(screen.getByText(new RegExp(`${REVIEW_PAST_DUE}.*\\$0\\.00`))).toBeInTheDocument();
    expect(screen.queryByText(new RegExp(NONPRIORITY_AMOUNT_LABEL))).not.toBeInTheDocument();
    expect(screen.getByText(PRIORITY_NOT_SURE)).toBeInTheDocument();
    expect(screen.getByText(PRIORITY_NO)).toBeInTheDocument();
    expect(document.body.textContent).not.toMatch(/undefined|NaN|null/);
  });

  it('adds nothing for a secured debt, whatever answer and figures a row carries', () => {
    render(
      <ReviewStep
        {...baseProps}
        debtsData={[
          {
            id: 1,
            creditor_name: 'Demo Auto Lender',
            debt_type: 'car_loan',
            amount_owed: 3000,
            is_secured: true,
            priority_answer: 'taxes',
            priority_amount: 1234,
            nonpriority_amount: 567,
            past_due_amount: 89,
          },
        ]}
        onValidationChange={vi.fn()}
      />
    );
    expect(screen.queryByText(PRIORITY_TYPE_WORDS.taxes)).not.toBeInTheDocument();
    expect(screen.queryByText(new RegExp(PRIORITY_AMOUNT_LABEL))).not.toBeInTheDocument();
    expect(screen.queryByText(new RegExp(NONPRIORITY_AMOUNT_LABEL))).not.toBeInTheDocument();
    expect(screen.queryByText(new RegExp(REVIEW_PAST_DUE))).not.toBeInTheDocument();
  });

  it.each([
    ['no', PRIORITY_NO],
    ['not_sure', PRIORITY_NOT_SURE],
  ] as const)(
    'shows no figure under %s, even when a row still carries stored figures',
    (answer, words) => {
      render(
        <ReviewStep
          {...baseProps}
          debtsData={[
            {
              id: 1,
              creditor_name: 'Demo Card Services',
              debt_type: 'credit_card',
              amount_owed: 500,
              is_secured: false,
              priority_answer: answer,
              priority_amount: 1234,
              nonpriority_amount: 567,
              past_due_amount: 89,
            },
          ]}
          onValidationChange={vi.fn()}
        />
      );
      expect(screen.getByText(words)).toBeInTheDocument();
      expect(screen.queryByText(new RegExp(PRIORITY_AMOUNT_LABEL))).not.toBeInTheDocument();
      expect(screen.queryByText(new RegExp(NONPRIORITY_AMOUNT_LABEL))).not.toBeInTheDocument();
      expect(screen.queryByText(new RegExp(REVIEW_PAST_DUE))).not.toBeInTheDocument();
    }
  );

  it("shows the filer's own Other words beside the option's words", () => {
    render(
      <ReviewStep
        {...baseProps}
        debtsData={[
          {
            id: 1,
            creditor_name: 'Demo Deposit Office',
            debt_type: 'other',
            amount_owed: 200,
            is_secured: false,
            priority_answer: 'other',
            priority_other: '  Demo deposit  ',
          },
        ]}
        onValidationChange={vi.fn()}
      />
    );
    expect(screen.getByText(`${PRIORITY_TYPE_WORDS.other}: Demo deposit`)).toBeInTheDocument();
  });
});

it('Review names the later day either of Form 107’s records changed', () => {
  // G6, R-32: the date beside steps 10 and 11's answers is the last day either record changed,
  // or the one day only one record holds; the wizard tests show the words Review prints
  expect(laterIsoDate('2026-10-02', '2026-10-15')).toBe('2026-10-15');
  expect(laterIsoDate('2026-10-15', '2026-10-02')).toBe('2026-10-15');
  expect(laterIsoDate('2026-10-15', '2026-10-15')).toBe('2026-10-15');
  expect(laterIsoDate('2026-09-30', '2026-10-01')).toBe('2026-10-01');
  expect(laterIsoDate('2026-10-02', null)).toBe('2026-10-02');
  expect(laterIsoDate(null, '2026-10-15')).toBe('2026-10-15');
  expect(laterIsoDate(null, null)).toBeNull();
});

// Review's questions, the two regions that speak about them and the print note (4i-i, T5a2)
describe('ReviewStep step 12', () => {
  const STEP_12_GATE = {
    message: REVIEW_GATE_AWARE_FRAUD,
    step: 'review',
    kind: 'gate' as const,
    forms: [],
  };
  const OTHER_GATE = {
    message: 'Demo gate on another step',
    step: 'debts',
    kind: 'gate' as const,
    forms: [],
  };
  const OTHER_DETAIL = {
    message: 'Demo detail on another step',
    step: 'debts',
    kind: 'detail' as const,
    forms: [],
  };
  const LIVE: Record<'clean' | 'detail' | 'gate', PetitionAnswers> = {
    clean: ANSWERED_REVIEW,
    detail: { ...ANSWERED_REVIEW, credit_counseling: 'not_yet' },
    gate: {
      credit_counseling: 'certificate',
      aware_consequences: 'yes',
      paid_preparer: 'no',
      upl_acknowledged: 'yes',
    },
  };
  const LIVE_SENTENCE = {
    clean: [] as string[],
    detail: [REVIEW_DETAIL_COUNSELING_NOT_YET],
    gate: [REVIEW_GATE_AWARE_FRAUD],
  };

  type Row = {
    status: 'done' | 'failed' | 'loading';
    gaps: (typeof STEP_12_GATE | typeof OTHER_GATE | typeof OTHER_DETAIL)[] | null;
    live: keyof typeof LIVE;
    /** The other step's sentence the top region lists, with its Go to */
    top: string | null;
    unavailable: boolean;
    pair: boolean;
    /** onValidationChange's last value */
    valid: boolean;
  };
  const row = (
    status: Row['status'],
    gaps: Row['gaps'],
    live: Row['live'],
    top: Row['top'],
    unavailable: boolean,
    pair: boolean,
    valid: boolean
  ): Row => ({ status, gaps, live, top, unavailable, pair, valid });

  const rows: [string, Row][] = [
    ['done, [], clean', row('done', [], 'clean', null, false, true, true)],
    ['done, [], detail', row('done', [], 'detail', null, false, false, true)],
    ['done, [], gate', row('done', [], 'gate', null, false, false, true)],
    ['done, step 12 only, clean', row('done', [STEP_12_GATE], 'clean', null, false, false, true)],
    ['done, step 12 only, detail', row('done', [STEP_12_GATE], 'detail', null, false, false, true)],
    ['done, step 12 only, gate', row('done', [STEP_12_GATE], 'gate', null, false, false, true)],
    [
      'done, another step gate, clean',
      row('done', [OTHER_GATE], 'clean', OTHER_GATE.message, false, false, false),
    ],
    [
      'done, another step gate, detail',
      row('done', [OTHER_GATE], 'detail', OTHER_GATE.message, false, false, false),
    ],
    [
      'done, another step gate, gate',
      row('done', [OTHER_GATE], 'gate', OTHER_GATE.message, false, false, false),
    ],
    [
      'done, another step detail, clean',
      row('done', [OTHER_DETAIL], 'clean', OTHER_DETAIL.message, false, false, true),
    ],
    [
      'done, another step detail, detail',
      row('done', [OTHER_DETAIL], 'detail', OTHER_DETAIL.message, false, false, true),
    ],
    [
      'done, another step detail, gate',
      row('done', [OTHER_DETAIL], 'gate', OTHER_DETAIL.message, false, false, true),
    ],
    ['failed, null, clean', row('failed', null, 'clean', null, true, false, true)],
    ['failed, null, gate', row('failed', null, 'gate', null, true, false, true)],
    [
      'failed, step 12 only, clean',
      row('failed', [STEP_12_GATE], 'clean', null, true, false, true),
    ],
    [
      "failed, another step's detail kept by a read after a save, clean",
      row('failed', [OTHER_DETAIL], 'clean', OTHER_DETAIL.message, false, false, true),
    ],
    ['loading, null, clean', row('loading', null, 'clean', null, false, false, true)],
  ];

  it.each(rows)(
    'the_empty_state_and_the_two_regions_follow_the_server_list_and_the_live_answers: %s',
    (_name, expected) => {
      const onValidationChange = vi.fn();
      const { container } = render(
        <ReviewStep
          {...baseProps}
          petitionAnswers={LIVE[expected.live]}
          gaps={expected.gaps}
          gapsStatus={expected.status}
          onValidationChange={onValidationChange}
        />
      );
      const topRegion = container.querySelector('.review-reasons') as HTMLElement;
      const stepRegion = screen.getByRole('status');

      // The top region: the other step's sentence with its Go to, or the failure sentence, or nothing
      if (expected.top) {
        expect(within(topRegion).getByText(expected.top)).toBeInTheDocument();
        expect(
          within(topRegion).getByRole('button', { name: 'Go to Amounts Owed' })
        ).toBeInTheDocument();
      } else {
        expect(within(topRegion).queryByRole('button')).toBeNull();
      }
      expect(!!within(topRegion).queryByText(REVIEW_GAPS_UNAVAILABLE)).toBe(expected.unavailable);
      for (const sentence of [
        REVIEW_GATE_AWARE_FRAUD,
        REVIEW_DETAIL_COUNSELING_NOT_YET,
        REVIEW_DETAIL_COUNSELING,
      ]) {
        expect(within(topRegion).queryByText(sentence)).toBeNull();
      }
      if (expected.status === 'loading') expect(topRegion).toBeEmptyDOMElement();

      // Review's own region: the live gaps, or nothing
      expect(Array.from(stepRegion.querySelectorAll('li')).map((li) => li.textContent)).toEqual(
        LIVE_SENTENCE[expected.live]
      );

      // The empty state: the whole server list and the live answers both clean
      expect(!!screen.queryByText(REVIEW_NOTHING_MISSING)).toBe(expected.pair);

      expect(onValidationChange).toHaveBeenLastCalledWith(expected.valid);
    }
  );

  it('not_yet_shows_its_detail_and_never_nothing_is_missing', () => {
    render(
      <ReviewStep
        {...baseProps}
        petitionAnswers={{
          credit_counseling: 'not_yet',
          aware_consequences: 'yes',
          aware_fraud: 'yes',
          paid_preparer: 'no',
          upl_acknowledged: 'yes',
        }}
        gaps={[]}
        gapsStatus="done"
        onValidationChange={vi.fn()}
      />
    );
    expect(
      within(screen.getByRole('status')).getByText(REVIEW_DETAIL_COUNSELING_NOT_YET)
    ).toBeVisible();
    expect(screen.queryByText(REVIEW_NOTHING_MISSING)).toBeNull();
  });

  it('an_unticked_acknowledgment_shows_its_gate_and_never_nothing_is_missing', () => {
    const withoutTick: PetitionAnswers = { ...ANSWERED_REVIEW };
    delete withoutTick.upl_acknowledged;
    render(
      <ReviewStep
        {...baseProps}
        petitionAnswers={withoutTick}
        gaps={[]}
        gapsStatus="done"
        onValidationChange={vi.fn()}
      />
    );
    expect(
      within(screen.getByRole('status')).getByText(REVIEW_GATE_UPL_ACKNOWLEDGED)
    ).toBeVisible();
    expect(screen.queryByText(REVIEW_NOTHING_MISSING)).toBeNull();
  });

  it('the_print_note_shows_its_four_items_in_the_owners_words_and_order', () => {
    render(<ReviewStep {...baseProps} gaps={[]} gapsStatus="done" onValidationChange={vi.fn()} />);
    const heading = screen.getByRole('heading', { name: REVIEW_PRINTS_HEADING });
    const list = heading.nextElementSibling as HTMLElement;
    expect(list.tagName).toBe('UL');
    const items = within(list).getAllByRole('listitem');
    expect(items.map((item) => item.textContent?.replace(/\s+/g, ' ').trim())).toEqual([
      `${fill(REVIEW_PRINTS_FORM_101_LINE, { n: '7' })}: "${FORM_101_LINE_7_CHAPTER_7}"`,
      `${fill(REVIEW_PRINTS_FORM_101_LINE, { n: '13' })}: "${FORM_101_LINE_13_NO}"`,
      `${fill(REVIEW_PRINTS_FORM_101_LINE, { n: '17' })}: "${FORM_101_LINE_17_CHAPTER_7}" ${REVIEW_PRINTS_LINE_17_NOTE}`,
      `${REVIEW_PRINTS_FORM_107}: "${FORM_107_ATTACHED_PAGES}" ${REVIEW_PRINTS_ATTACHED_PAGES} ${REVIEW_PRINTS_BY_HAND}`,
    ]);
  });

  it('a_step_12_gap_from_the_server_shows_no_go_to_button_and_never_holds_complete', () => {
    const onValidationChange = vi.fn();
    render(
      <ReviewStep
        {...baseProps}
        gaps={[STEP_12_GATE]}
        gapsStatus="done"
        onValidationChange={onValidationChange}
      />
    );
    expect(screen.queryByRole('button', { name: 'Go to Review & Results' })).toBeNull();
    expect(screen.queryByText(REVIEW_NOTHING_MISSING)).toBeNull();
    expect(onValidationChange).toHaveBeenLastCalledWith(true);
    expect(onValidationChange).not.toHaveBeenCalledWith(false);
  });

  it('review_keeps_its_blocks_in_order', () => {
    const { container } = render(
      <ReviewStep
        {...baseProps}
        affairsAnsweredOn="2026-10-09"
        codebtorsData={[{ id: 1, name: 'Demo Codebtor' }]}
        gaps={[]}
        gapsStatus="done"
        onValidationChange={vi.fn()}
      />
    );
    const after = (a: Element, b: Element) =>
      Boolean(a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING);
    const top = container.querySelector('.review-reasons') as HTMLElement;
    expect(top).toHaveTextContent(REVIEW_NOTHING_MISSING);
    const codebtors = screen.getByRole('heading', { name: /^Codebtors/ });
    const answeredOn = screen.getByText(/October 9, 2026/);
    const line15 = screen.getByRole('group', { name: FORM_101_LINE_15 });
    const acknowledgment = container.querySelector('input[name="upl_acknowledged"]') as HTMLElement;
    const stepRegion = screen.getByRole('status');
    const guide = screen.getByRole('group', { name: GUIDE_TITLE });
    const prints = screen.getByRole('heading', { name: REVIEW_PRINTS_HEADING });
    const disclaimer = container.querySelector('[role="note"]') as HTMLElement;
    // The top region, the read-only sections, then the questions, the Review region, the signing
    // and filing guide, the print note and the disclaimer (R-23)
    const order = [
      top,
      codebtors,
      answeredOn,
      line15,
      acknowledgment,
      stepRegion,
      guide,
      prints,
      disclaimer,
    ];
    for (let i = 0; i < order.length - 1; i += 1) expect(after(order[i], order[i + 1])).toBe(true);
  });

  it('a_held_complete_always_shows_its_reason_even_when_the_gap_read_fails', () => {
    render(
      <ReviewStep
        {...baseProps}
        petitionAnswers={{}}
        gaps={null}
        gapsStatus="failed"
        onValidationChange={vi.fn()}
      />
    );
    const region = screen.getByRole('status');
    for (const sentence of [
      REVIEW_GATE_AWARE_CONSEQUENCES,
      REVIEW_GATE_AWARE_FRAUD,
      REVIEW_GATE_PAID_PREPARER,
      REVIEW_GATE_UPL_ACKNOWLEDGED,
      REVIEW_DETAIL_COUNSELING,
    ]) {
      expect(within(region).getByText(sentence)).toBeInTheDocument();
    }
  });
});

// Review shows the signing and filing guide before Complete: the filer's own county picks the
// office, whatever the session read's facts say, and the forms only some packets hold are named
// by rule, since no packet exists yet (I9, R-7)
describe('ReviewStep the signing and filing guide', () => {
  const guide = () => screen.getByRole('group', { name: GUIDE_TITLE });

  it('review_shows_the_filers_own_division_and_names_conditional_forms_by_rule', () => {
    render(
      <ReviewStep
        {...baseProps}
        county="Winnebago"
        petitionAnswers={{ credit_counseling: 'not_yet' }}
        guideFacts={{ ...mockGuide, division: 'Eastern' }}
        onValidationChange={vi.fn()}
      />
    );
    const group = guide();
    const inGroup = within(group);
    expect(inGroup.getByText(VENUE_DIVISION_WESTERN)).toBeInTheDocument();
    expect(group).toHaveTextContent('327 South Church Street');
    expect(inGroup.getByText('Rockford, IL 61101')).toBeInTheDocument();
    expect(inGroup.getByText(`${GUIDE_CERTIFICATE_CLERK} (815) 987-4350.`)).toBeInTheDocument();
    expect(inGroup.getByText(GUIDE_COUNSELING_NOT_YET)).toBeInTheDocument();
    // The place to sign and the bullet's label (PF-8)
    expect(inGroup.getAllByText('Form 101A, when it is in your packet')).toHaveLength(2);
    expect(inGroup.getByText('Form 103B, Part 5, when it is in your packet')).toBeInTheDocument();
    expect(inGroup.getByText(GUIDE_SIGNING_SUPP_REVIEW)).toBeInTheDocument();
    expect(group).not.toHaveTextContent('219 South Dearborn Street');
    expect(inGroup.queryByText(GUIDE_SIGNING_SUPP)).toBeNull();
  });

  it('review_with_no_county_shows_both_offices', () => {
    // The facts name the Eastern Division (baseProps' mockGuide); Review reads only the county
    render(<ReviewStep {...baseProps} county="" onValidationChange={vi.fn()} />);
    const group = guide();
    const inGroup = within(group);
    expect(inGroup.getByText(GUIDE_WHERE_BOTH)).toBeInTheDocument();
    for (const line of [
      ...GUIDE_ADDRESS_EASTERN,
      ...GUIDE_ADDRESS_WESTERN,
      ...ILND_PACKET_MAIL_CHICAGO,
      ...ILND_PACKET_MAIL_ROCKFORD,
    ]) {
      expect(group).toHaveTextContent(line);
    }
    expect(inGroup.getByText(GUIDE_CERTIFICATE_CLERK_NO_DIVISION)).toBeInTheDocument();
    expect(inGroup.queryByText(VENUE_DIVISION_EASTERN)).toBeNull();
    expect(inGroup.queryByText(VENUE_DIVISION_WESTERN)).toBeNull();
  });

  it('review_shows_the_guide_closed_under_its_title', () => {
    render(<ReviewStep {...baseProps} onValidationChange={vi.fn()} />);
    const group = guide();
    expect(group.tagName).toBe('DETAILS');
    expect((group as HTMLDetailsElement).open).toBe(false);
  });
});
