import { useEffect, useState } from 'react';
import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { axe } from 'vitest-axe';
import { LastFewYears2Step } from '../LastFewYears2Step';
import { propertyBody } from '../affairs/propertyBody';
import { PROPERTY_LIST_CELLS, propertyGate } from '../affairs/propertyGaps';
import type { PropertyList } from '../affairs/affairsGaps';
import { fill } from '../assets/assetGaps';
import { hiddenRowsSentence } from '../affairs/stepHelpers';
import * as copy from '../../../../constants/copy';
import * as formText from '../../../../constants/formText';
import { AFFAIRS_CELL_LABELS, AFFAIRS_TEXT_LIMITS } from '../../../../constants/affairsLimits';
import { WIZARD_STEPS } from '../../../../constants/wizardSteps';
import type { AffairsRow, PropertyAffairs } from '../../../../types/api';

// Step 11 asks Form 107 lines 13-28 in the form's words and order, chooses nothing for the filer
// (line 27's first box included, G5), keeps what was typed under a No, shows the form's own words
// and no panel (G3, G4), and holds nothing a reload loses (R-37) (forms step 4g-ii).

interface HarnessProps {
  initial?: PropertyAffairs;
  county?: string | null;
  soleProprietor?: string | null;
  onAnswersChange?: (next: PropertyAffairs) => void;
  onValidationChange?: (valid: boolean) => void;
  /** Called after each render with the answers the wizard holds */
  onHeld?: (answers: PropertyAffairs) => void;
}

/** The wizard's part: it holds the answers */
function Harness({
  initial = {},
  county = 'Cook',
  soleProprietor = null,
  onAnswersChange = () => {},
  onValidationChange = () => {},
  onHeld,
}: HarnessProps) {
  const [answers, setAnswers] = useState<PropertyAffairs>(initial);
  useEffect(() => onHeld?.(answers));
  return (
    <LastFewYears2Step
      answers={answers}
      onAnswersChange={(next) => {
        setAnswers(next);
        onAnswersChange(next);
      }}
      county={county}
      soleProprietor={soleProprietor}
      onValidationChange={onValidationChange}
    />
  );
}

const LINES = Array.from({ length: 16 }, (_, i) => 13 + i);

const QUESTIONS: Record<number, string> = {
  13: formText.FORM_107_LINE_13,
  14: formText.FORM_107_LINE_14,
  15: formText.FORM_107_LINE_15,
  16: formText.FORM_107_LINE_16,
  17: formText.FORM_107_LINE_17,
  18: formText.FORM_107_LINE_18,
  19: formText.FORM_107_LINE_19,
  20: formText.FORM_107_LINE_20,
  21: formText.FORM_107_LINE_21,
  22: formText.FORM_107_LINE_22,
  23: formText.FORM_107_LINE_23,
  24: formText.FORM_107_LINE_24,
  25: formText.FORM_107_LINE_25,
  26: formText.FORM_107_LINE_26,
  27: formText.FORM_107_LINE_27,
  28: formText.FORM_107_LINE_28,
};

// One finished row of each list, each giving the boxes the line requires (G8), and the cell
// whose box the reload test reads back
const ROWS: Record<PropertyList, AffairsRow> = {
  l13_rows: {
    description: 'Demo bicycle',
    name: 'Demo Friend',
    relationship: 'Friend',
    date_1: '03/04/2025',
    value_1: '700',
  },
  l14_rows: {
    description: 'Demo clothes',
    name: 'Demo Shelter',
    date_1: '05/06/2025',
    value_1: '650',
  },
  l15_rows: { description: 'Demo laptop stolen from car', date: '02/03/2026', value: '800' },
  l16_rows: { name: 'Demo Credit Counseling', date_1: '09/25/2026', amount_1: '25' },
  l17_rows: { name: 'Demo Debt Help', date_1: '01/02/2026', amount_1: '40' },
  l18_rows: { name: 'Demo Buyer', description: 'Demo truck', date: '04/05/2025' },
  l19_rows: { trust: 'Demo Family Trust', description: 'Demo cabin', date: '06/07/2020' },
  l20_rows: { name: 'Demo Savings Bank', checking: 'yes', date: '07/08/2026', balance: '12.50' },
  l21_rows: { name: 'Demo Bank', contents: 'Demo papers', still_have: 'yes' },
  l22_rows: { name: 'Demo Storage', contents: 'Demo furniture', still_have: 'no' },
  l23_rows: { name: 'Demo Neighbor', description: 'Demo lawn mower', value: '150' },
  l24_rows: { site_name: 'Demo Lot', unit_name: 'Demo County Health', date: '08/09/2024' },
  l25_rows: { site_name: 'Demo Lot', unit_name: 'Demo County Health', date: '08/09/2024' },
  l26_rows: { case_title: 'Demo County v. Demo Filer', status: 'on_appeal' },
  l27_rows: { name: 'Demo Shop', from: '01/02/2020' },
  l28_rows: { name: 'Demo Bank', date: '03/04/2025' },
};
const FIRST_CELL: Partial<Record<PropertyList, string>> = {
  l15_rows: 'description',
  l19_rows: 'trust',
  l24_rows: 'site_name',
  l25_rows: 'site_name',
  l26_rows: 'case_title',
};

const listOf = (n: number) => `l${n}_rows` as PropertyList;
/** Every line Yes, each with its one row */
const everyLineYes = (): PropertyAffairs =>
  Object.fromEntries(
    LINES.flatMap((n) => [
      [`l${n}_answer`, 'yes'],
      [listOf(n), [{ _key: 'loaded-0', ...ROWS[listOf(n)] }]],
    ])
  ) as PropertyAffairs;
const allNo = (): PropertyAffairs =>
  Object.fromEntries(LINES.map((n) => [`l${n}_answer`, 'no'])) as PropertyAffairs;

/** A line's fieldset, found by its radios' name */
const line = (n: number) =>
  document.querySelector(`input[name="l${n}_answer"]`)!.closest('fieldset') as HTMLElement;
const radio = (name: string, value: string) =>
  document.querySelector(`input[name="${name}"][value="${value}"]`) as HTMLInputElement;
const box = (name: string) => document.querySelector(`[name="${name}"]`) as HTMLInputElement;
/** A row's fieldset: named by its line's question, then its legend (OC §2.6) */
const row = (n: number, legend: string) =>
  screen.getByRole('group', { name: `${QUESTIONS[n]} ${legend}` });
const lastAnswers = (spy: ReturnType<typeof vi.fn>) => spy.mock.lastCall![0] as PropertyAffairs;
// A hidden line's buttons: each name ends with the button's own word, after the words naming it
const SHOW = new RegExp(`${copy.SHOW_HIDDEN}$`);
const DELETE = new RegExp(`${copy.DELETE_HIDDEN}$`);
const statusSentences = () =>
  Array.from(screen.getByRole('status').querySelectorAll('p')).map((p) => p.textContent);
const follows = (earlier: Node, later: Node) =>
  Boolean(earlier.compareDocumentPosition(later) & Node.DOCUMENT_POSITION_FOLLOWING);
/** Step 1's label, which the sole proprietor note names (4gii-7) */
const STEP_1 = WIZARD_STEPS.find((s) => s.key === 'debtor_info')!.label;
/**
 * The `copy` exports a filer reads as a sentence: five words or more, no placeholder, and the sole
 * proprietor note as the step fills it, with step 1's label
 */
const copySentences = () =>
  Object.entries(copy)
    .map(([name, words]): [string, unknown] =>
      name === 'AFFAIRS2_L27_SOLE' ? [name, fill(words as string, { step: STEP_1 })] : [name, words]
    )
    .filter(
      (entry): entry is [string, string] =>
        typeof entry[1] === 'string' && !entry[1].includes('{') && entry[1].split(/\s+/).length >= 5
    );
const TICK_KEYS = [
  'l27_sole_proprietor',
  'l27_llc',
  'l27_partner',
  'l27_officer',
  'l27_owner',
] as const;

describe('The last few years, part 2', () => {
  it("asks the sixteen questions in the form's order with nothing chosen", () => {
    render(<Harness />);
    const questions = LINES.map((n) => screen.getByText(QUESTIONS[n]));
    questions.slice(1).forEach((question, i) => expect(follows(questions[i], question)).toBe(true));
    // Line 19's question keeps its asset-protection parenthetical (G3)
    expect(formText.FORM_107_LINE_19).toMatch(
      /\(These are often called asset-protection devices\.\)$/
    );
    const radios = screen.getAllByRole('radio') as HTMLInputElement[];
    expect(radios).toHaveLength(32);
    for (const choice of radios) expect(choice).not.toBeChecked();
    for (const n of LINES) {
      expect(follows(radio(`l${n}_answer`, 'no'), radio(`l${n}_answer`, 'yes'))).toBe(true);
    }
    for (const tick of screen.getAllByRole('checkbox')) expect(tick).not.toBeChecked();
  });

  it('shows no DigniFi sentence but the approved ones', () => {
    const { container } = render(<Harness initial={allNo()} county="Cook" soleProprietor="yes" />);
    const step = WIZARD_STEPS.find((s) => s.key === 'debtor_info')!.label;
    const text = container.textContent ?? '';
    const shown = copySentences()
      .filter(([, words]) => text.includes(words))
      .map(([name]) => name);
    expect(text).toContain(fill(copy.AFFAIRS2_L27_SOLE, { step }));
    expect(shown.sort()).toEqual(
      [
        'AFFAIRS2_TITLE',
        'AFFAIRS2_INTRO',
        'AFFAIRS2_SHEET_INFO',
        'AFFAIRS2_L27_SOLE',
        'AFFAIRS2_L15_FRAMING',
        'AFFAIRS_COUNT_BACK',
        'PUBLIC_RECORD_NOTICE_WITH_CLERK',
      ].sort()
    );
    // Step 10 shows the form's instruction; step 11 doesn't repeat it (OC §2.1)
    expect(text).not.toContain(formText.FORM_107_INSTRUCTION);
  });

  it('shows the public-record notice once, with the division’s clerk number for a county and the plain notice without one', () => {
    const cook = render(<Harness county="Cook" />);
    expect(screen.getAllByRole('note')).toHaveLength(1);
    expect(screen.getByRole('note').textContent).toBe(
      `${copy.PUBLIC_RECORD_NOTICE_WITH_CLERK} ${copy.CLERK_PHONE_EASTERN}.`
    );
    cook.unmount();
    render(<Harness county={null} />);
    expect(screen.getAllByRole('note')).toHaveLength(1);
    expect(screen.getByRole('note').textContent).toBe(copy.PUBLIC_RECORD_NOTICE);
  });

  it("opens a line's rows only under its Yes, and keeps rows under a No behind Show and Delete named by the line", async () => {
    const user = userEvent.setup();
    render(
      <Harness
        initial={{
          l13_answer: 'yes',
          l13_rows: [{ _key: 'a', ...ROWS.l13_rows }],
          l14_answer: 'no',
          l14_rows: [{ _key: 'b', ...ROWS.l14_rows }],
          // An unanswered line shows no rows and no hidden line
          l15_rows: [{ _key: 'c', ...ROWS.l15_rows }],
        }}
      />
    );
    expect(row(13, 'Gift 1')).toBeInTheDocument();
    expect(screen.queryByRole('group', { name: `${QUESTIONS[14]} Gift 1` })).toBeNull();
    expect(within(line(14)).getByText(copy.HIDDEN_ROWS_ONE)).toBeInTheDocument();
    for (const word of [copy.SHOW_HIDDEN, copy.DELETE_HIDDEN]) {
      expect(
        within(line(14)).getByRole('button', { name: `${QUESTIONS[14]} ${word}` })
      ).toBeInTheDocument();
    }
    expect(screen.queryByRole('group', { name: `${QUESTIONS[15]} Loss 1` })).toBeNull();
    expect(within(line(15)).queryByRole('button', { name: SHOW })).toBeNull();

    await user.click(within(line(14)).getByRole('button', { name: SHOW }));
    expect(row(14, 'Gift 1')).toBeInTheDocument();
    await user.click(radio('l15_answer', 'yes'));
    expect(row(15, 'Loss 1')).toBeInTheDocument();
  });

  it("line 27's ticked boxes sit behind the hidden line under a No", () => {
    render(<Harness initial={{ l27_answer: 'no', l27_llc: 'yes' }} />);
    expect(screen.queryAllByRole('checkbox')).toHaveLength(0);
    expect(within(line(27)).getByText(copy.HIDDEN_ANSWERS)).toBeInTheDocument();
    expect(
      within(line(27)).getByRole('button', { name: `${QUESTIONS[27]} ${copy.SHOW_HIDDEN}` })
    ).toBeInTheDocument();
  });

  it("line 27's kept rows under a No say how many, Show opens them and Delete leaves the boxes as held", async () => {
    const user = userEvent.setup();
    const rowsOnly: PropertyAffairs = {
      l27_answer: 'no',
      l27_rows: [{ _key: 'a', ...ROWS.l27_rows }],
    };
    const first = render(<Harness initial={rowsOnly} />);
    expect(within(line(27)).getByText(hiddenRowsSentence(1))).toBeInTheDocument();
    expect(within(line(27)).queryByText(copy.HIDDEN_ANSWERS)).toBeNull();
    await user.click(within(line(27)).getByRole('button', { name: SHOW }));
    expect(row(27, 'Business 1')).toBeInTheDocument();
    first.unmount();

    const held = vi.fn();
    render(<Harness initial={rowsOnly} onAnswersChange={held} />);
    await user.click(within(line(27)).getByRole('button', { name: DELETE }));
    expect(lastAnswers(held).l27_rows).toBeNull();
    for (const key of TICK_KEYS) expect(lastAnswers(held)[key]).toBeUndefined();
  });

  it("line 27's ticks and rows under a No share one hidden line, and Delete clears both", async () => {
    const user = userEvent.setup();
    const held = vi.fn();
    render(
      <Harness
        initial={{
          l27_answer: 'no',
          l27_llc: 'yes',
          l27_rows: [{ _key: 'a', ...ROWS.l27_rows }],
        }}
        onAnswersChange={held}
      />
    );
    expect(within(line(27)).getByText(copy.HIDDEN_ANSWERS)).toBeInTheDocument();
    await user.click(within(line(27)).getByRole('button', { name: DELETE }));
    const sent = propertyBody(lastAnswers(held)).property_affairs;
    expect(sent.l27_rows).toBeNull();
    for (const key of TICK_KEYS) {
      expect(lastAnswers(held)[key]).toBeNull();
      expect(sent[key]).toBeNull();
    }
  });

  it('Delete clears what sits behind a No, and the next body sends the nulls', async () => {
    const user = userEvent.setup();
    const rows = vi.fn();
    const first = render(
      <Harness
        initial={{ l13_answer: 'no', l13_rows: [{ _key: 'a', ...ROWS.l13_rows }] }}
        onAnswersChange={rows}
      />
    );
    await user.click(within(line(13)).getByRole('button', { name: DELETE }));
    expect(lastAnswers(rows).l13_rows).toBeNull();
    expect(propertyBody(lastAnswers(rows)).property_affairs.l13_rows).toBeNull();
    expect(within(line(13)).queryByText(copy.HIDDEN_ROWS_ONE)).toBeNull();
    first.unmount();

    const ticks = vi.fn();
    const second = render(
      <Harness
        initial={{ l27_answer: 'no', l27_llc: 'yes', l27_owner: 'yes' }}
        onAnswersChange={ticks}
      />
    );
    await user.click(within(line(27)).getByRole('button', { name: DELETE }));
    const sent = propertyBody(lastAnswers(ticks)).property_affairs;
    for (const key of TICK_KEYS) {
      expect(lastAnswers(ticks)[key]).toBeNull();
      expect(sent[key]).toBeNull();
    }
    second.unmount();

    const words = vi.fn();
    render(
      <Harness
        initial={{
          l20_answer: 'yes',
          l20_rows: [{ _key: 'a', name: 'Demo Savings Bank', other_text: 'Trust account' }],
        }}
        onAnswersChange={words}
      />
    );
    await user.click(screen.getByRole('button', { name: `Account 1 ${copy.DELETE_HIDDEN}` }));
    // The cleared words leave the request, as an untick does, so the server keeps none
    const body = JSON.parse(JSON.stringify(propertyBody(lastAnswers(words)))) as {
      property_affairs: { l20_rows: AffairsRow[] };
    };
    expect(body.property_affairs.l20_rows).toEqual([{ _key: 'a', name: 'Demo Savings Bank' }]);
  });

  it('Show keeps a hidden block mounted while its last box is cleared', async () => {
    const user = userEvent.setup();
    render(
      <Harness
        initial={{
          l13_answer: 'no',
          l13_rows: [{ _key: 'a', name: 'Demo Friend' }],
          l27_answer: 'no',
          l27_llc: 'yes',
        }}
      />
    );
    await user.click(within(line(13)).getByRole('button', { name: SHOW }));
    await user.clear(box('l13_rows_0_name'));
    expect(row(13, 'Gift 1')).toBeInTheDocument();
    expect(within(line(13)).queryByRole('button', { name: SHOW })).toBeNull();

    await user.click(within(line(27)).getByRole('button', { name: SHOW }));
    await user.click(screen.getByRole('checkbox', { name: formText.FORM_107_L27_CONNECTIONS[1] }));
    expect(screen.getAllByRole('checkbox')).toHaveLength(5);
  });

  it('numbers a gap by counted rows and a legend by the rows on screen', () => {
    // G16 (a): a legend numbers the rows the filer holds, so it never jumps while they type; the
    // gap sentence numbers counted rows, as Review and the printed form do (DIG-560, R-28)
    const name = 'Demo Kettleby Family Holdings Limited Liability Company';
    expect(name.length).toBeGreaterThan(AFFAIRS_TEXT_LIMITS['l13_rows.name']);
    render(
      <Harness
        initial={{
          l13_answer: 'yes',
          l13_rows: [
            { _key: 'a', name: '  ' },
            { _key: 'b', ...ROWS.l13_rows, name },
          ],
        }}
      />
    );
    expect(within(row(13, 'Gift 2')).getByDisplayValue(name)).toBeInTheDocument();
    const sentence = fill(copy.PETITION_DETAIL_TOO_LONG_ROW, {
      label: AFFAIRS_CELL_LABELS['l13_rows.name'],
      noun: 'gift',
      n: '1',
      forms: 'Form 107',
    });
    expect(statusSentences()).toContain(sentence);
  });

  it("never pre-ticks a line 27 box, and shows the sole proprietor note only under Form 101 line 12's Yes", () => {
    const step = WIZARD_STEPS.find((s) => s.key === 'debtor_info')!.label;
    const note = fill(copy.AFFAIRS2_L27_SOLE, { step });
    // The note shown is built from the label, never the constant as written (4gii-7)
    expect(note).not.toBe(copy.AFFAIRS2_L27_SOLE);
    const yes = render(<Harness soleProprietor="yes" />);
    expect(within(line(27)).getByText(note)).toBeInTheDocument();
    const boxes = screen.getAllByRole('checkbox');
    expect(boxes).toHaveLength(5);
    for (const tick of boxes) expect(tick).not.toBeChecked();
    yes.unmount();
    for (const answer of ['no', null]) {
      const shown = render(<Harness soleProprietor={answer} />);
      expect(screen.queryByText(note)).toBeNull();
      shown.unmount();
    }
  });

  it('names each line 27 box by its own words', () => {
    render(<Harness />);
    for (const words of formText.FORM_107_L27_CONNECTIONS) {
      expect(within(line(27)).getByRole('checkbox', { name: words })).toBeInTheDocument();
    }
  });

  it('each line 27 box sets its own key', async () => {
    // R2-4: a crossed pair would swear to an LLC as a partnership
    const user = userEvent.setup();
    for (const [i, key] of TICK_KEYS.entries()) {
      const spy = vi.fn();
      const shown = render(<Harness onAnswersChange={spy} />);
      await user.click(
        screen.getByRole('checkbox', { name: formText.FORM_107_L27_CONNECTIONS[i] })
      );
      const held = lastAnswers(spy);
      expect(TICK_KEYS.filter((k) => held[k] != null)).toEqual([key]);
      const body = propertyBody(held).property_affairs;
      expect(Object.fromEntries(TICK_KEYS.map((k) => [k, body[k]]))).toEqual(
        Object.fromEntries(TICK_KEYS.map((k) => [k, k === key ? 'yes' : null]))
      );
      shown.unmount();
    }
  });

  it('each line 26 status radio sets its own status', async () => {
    const user = userEvent.setup();
    const values = ['pending', 'on_appeal', 'concluded'];
    for (const [i, words] of formText.FORM_107_L26_STATUSES.entries()) {
      const spy = vi.fn();
      const shown = render(
        <Harness initial={{ l26_answer: 'yes', l26_rows: [{ _key: 'a' }] }} onAnswersChange={spy} />
      );
      const status = within(row(26, 'Case 1')).getByRole('radio', { name: words });
      expect(status).toHaveAttribute('name', 'l26_rows_0_status');
      await user.click(status);
      expect(lastAnswers(spy).l26_rows![0].status).toBe(values[i]);
      shown.unmount();
    }
  });

  // One test a case: each renders the whole step, and three in one test passed vitest's 5 s limit (DIG-639)
  it("shows line 20's Other box only while Other is ticked", async () => {
    const user = userEvent.setup();
    render(<Harness initial={{ l20_answer: 'yes', l20_rows: [{ _key: 'a' }] }} />);
    const account = row(20, 'Account 1');
    for (const [i, words] of formText.FORM_107_L20_KINDS.entries()) {
      const tick = within(account).getByRole('checkbox', { name: words });
      expect(tick).toHaveAttribute(
        'name',
        `l20_rows_0_${['checking', 'savings', 'money_market', 'brokerage', 'other'][i]}`
      );
      expect(tick).not.toBeChecked();
    }
    expect(within(account).queryByRole('textbox', { name: 'Other' })).toBeNull();
    await user.click(within(account).getByRole('checkbox', { name: 'Other' }));
    expect(within(account).getByRole('textbox', { name: 'Other' })).toBeInTheDocument();
  });

  it("keeps line 20's Other words behind one line, and Show keeps the box while they are cleared", async () => {
    const user = userEvent.setup();
    render(
      <Harness
        initial={{
          l20_answer: 'yes',
          l20_rows: [{ _key: 'a', name: 'Demo Savings Bank', other_text: 'Trust account' }],
        }}
      />
    );
    expect(within(row(20, 'Account 1')).getByText(copy.HIDDEN_ANSWERS)).toBeInTheDocument();
    expect(within(row(20, 'Account 1')).queryByRole('textbox', { name: 'Other' })).toBeNull();
    await user.click(screen.getByRole('button', { name: `Account 1 ${copy.SHOW_HIDDEN}` }));
    const other = within(row(20, 'Account 1')).getByRole('textbox', { name: 'Other' });
    expect((other as HTMLInputElement).value).toBe('Trust account');
    // Show keeps the box while its words are cleared (4d-R15)
    await user.clear(other);
    expect(
      within(row(20, 'Account 1')).getByRole('textbox', { name: 'Other' })
    ).toBeInTheDocument();
  });

  // Unticking Other never clears the words: they wait behind the line again (T5-OTHER)
  it("keeps line 20's Other words when Other is unticked", async () => {
    const user = userEvent.setup();
    const unticked = vi.fn();
    render(
      <Harness
        onAnswersChange={unticked}
        initial={{ l20_answer: 'yes', l20_rows: [{ _key: 'a', name: 'Demo Bank', other: 'yes' }] }}
      />
    );
    await user.type(within(row(20, 'Account 1')).getByRole('textbox', { name: 'Other' }), 'Trust');
    await user.click(within(row(20, 'Account 1')).getByRole('checkbox', { name: 'Other' }));
    expect(lastAnswers(unticked).l20_rows![0].other_text).toBe('Trust');
    expect(within(row(20, 'Account 1')).getByText(copy.HIDDEN_ANSWERS)).toBeInTheDocument();
  });

  it("asks lines 21 and 22's still-have question with nothing chosen", () => {
    render(
      <Harness
        initial={{
          l21_answer: 'yes',
          l21_rows: [{ _key: 'a', name: 'Demo Bank' }],
          l22_answer: 'yes',
          l22_rows: [{ _key: 'b', name: 'Demo Storage' }],
        }}
      />
    );
    for (const [n, legend] of [
      [21, 'Safe deposit box 1'],
      [22, 'Storage unit 1'],
    ] as const) {
      const question = within(row(n, legend)).getByRole('group', {
        name: formText.FORM_107_STILL_HAVE,
      });
      const [no, yes] = within(question).getAllByRole('radio') as HTMLInputElement[];
      expect([no.value, yes.value]).toEqual(['no', 'yes']);
      expect(no).toHaveAttribute('name', `l${n}_rows_0_still_have`);
      expect(no).not.toBeChecked();
      expect(yes).not.toBeChecked();
      // Each value sits under its own word, so pressing Yes stores Yes (FR-MINORS M12)
      expect(within(question).getByRole('radio', { name: 'No' })).toHaveAttribute('value', 'no');
      expect(within(question).getByRole('radio', { name: 'Yes' })).toHaveAttribute('value', 'yes');
    }
  });

  it('shows one box for each cell a list stores, and no box for a cell it does not', () => {
    // FR-TESTS: the server refuses a whole save holding a cell it doesn't know, and a cell with
    // no box is a question the form asks that the step never does
    render(
      <Harness
        initial={{
          ...everyLineYes(),
          l20_rows: [{ _key: 'loaded-0', ...ROWS.l20_rows, other: 'yes' }],
        }}
      />
    );
    const shown: Partial<Record<PropertyList, Set<string>>> = {};
    for (const control of document.querySelectorAll('[name]')) {
      const found = /^(l(?:1[3-9]|2[0-8])_rows)_0_(.+)$/.exec(control.getAttribute('name')!);
      if (found) (shown[found[1] as PropertyList] ??= new Set()).add(found[2]);
    }
    for (const n of LINES) {
      const list = listOf(n);
      expect([...(shown[list] ?? [])].sort(), list).toEqual([...PROPERTY_LIST_CELLS[list]].sort());
    }
  });

  it("groups lines 24 and 25's two addresses under the form's heads, so their boxes are told apart", () => {
    // FR-MINORS M9: the site's and the governmental unit's boxes share their labels, so each block
    // is a group named by the form's own words, and a box is found by its group, never by order
    render(<Harness initial={everyLineYes()} />);
    for (const n of [24, 25]) {
      const blocks = [
        [formText.FORM_107_SITE_NAME, 'site'],
        [formText.FORM_107_GOVERNMENTAL_UNIT, 'unit'],
      ] as const;
      for (const [head, prefix] of blocks) {
        const block = within(row(n, 'Site 1')).getByRole('group', { name: head });
        for (const [label, part] of [
          [formText.CLAIM_STREET_LABEL, 'street'],
          [formText.AB_CITY_LABEL, 'city'],
        ] as const) {
          expect(within(block).getByRole('textbox', { name: label })).toHaveAttribute(
            'name',
            `l${n}_rows_0_${prefix}_${part}`
          );
        }
      }
    }
  });

  it("describes the EIN box with the form's warning", () => {
    render(<Harness initial={{ l27_answer: 'yes', l27_rows: [{ _key: 'a' }] }} />);
    const ein = within(row(27, 'Business 1')).getByRole('textbox', { name: formText.FORM_107_EIN });
    expect(ein).toHaveAttribute('name', 'l27_rows_0_ein');
    expect(ein).toHaveAccessibleDescription(formText.FORM_107_EIN_WARNING);
  });

  it('masks the EIN, the last 4 and the dates as typed', async () => {
    const user = userEvent.setup();
    render(
      <Harness
        initial={{
          l20_answer: 'yes',
          l20_rows: [{ _key: 'a' }],
          l27_answer: 'yes',
          l27_rows: [{ _key: 'b' }],
        }}
      />
    );
    await user.type(box('l27_rows_0_ein'), '12a3456789');
    expect(box('l27_rows_0_ein').value).toBe('12-3456789');
    await user.type(box('l20_rows_0_last_4'), '9x87654');
    expect(box('l20_rows_0_last_4').value).toBe('9876');
    await user.type(box('l27_rows_0_from'), '01022020');
    expect(box('l27_rows_0_from').value).toBe('01/02/2020');
  });

  it("line 13's description box takes 500 characters, the server's ceiling, where its cap is larger", () => {
    expect(AFFAIRS_TEXT_LIMITS['l13_rows.description']).toBeGreaterThan(500);
    render(<Harness initial={{ l13_answer: 'yes', l13_rows: [{ _key: 'a' }] }} />);
    expect(box('l13_rows_0_description')).toHaveAttribute('maxLength', '500');
    expect(box('l13_rows_0_name')).toHaveAttribute(
      'maxLength',
      String(AFFAIRS_TEXT_LIMITS['l13_rows.name'])
    );
  });

  it('shows the count-back note under Parts 5, 7, 8 and 11 only', () => {
    render(<Harness />);
    const notes = screen.getAllByText(copy.AFFAIRS_COUNT_BACK);
    expect(notes).toHaveLength(4);
    expect(notes.map((note) => note.closest('section')!.querySelector('h3')!.textContent)).toEqual([
      formText.FORM_107_PART_5,
      formText.FORM_107_PART_7,
      formText.FORM_107_PART_8,
      formText.FORM_107_PART_11,
    ]);
  });

  it('shows Part 10’s words once above line 24, and no panel anywhere', () => {
    render(<Harness initial={everyLineYes()} />);
    const part10 = screen
      .getByRole('heading', { name: formText.FORM_107_PART_10 })
      .closest('section')!;
    const line24 = screen.getByText(QUESTIONS[24]);
    for (const words of [
      copy.AFFAIRS_FORM_SAYS,
      formText.FORM_107_PART_10_LEAD,
      formText.FORM_107_DEF_ENVIRONMENTAL_LAW,
      formText.FORM_107_DEF_SITE,
      formText.FORM_107_DEF_HAZARDOUS,
      formText.FORM_107_PART_10_REPORT,
    ]) {
      const found = within(part10).getAllByText(words);
      expect(found).toHaveLength(1);
      expect(follows(found[0], line24)).toBe(true);
    }
    expect(document.querySelector('details')).toBeNull();
    expect(screen.queryByText(copy.WHAT_DOES_THIS_MEAN)).toBeNull();
  });

  it('shows one framing line, under line 15', () => {
    render(<Harness />);
    const framing = screen.getAllByText(copy.AFFAIRS2_L15_FRAMING);
    expect(framing).toHaveLength(1);
    expect(follows(screen.getByText(QUESTIONS[15]), framing[0])).toBe(true);
    expect(follows(framing[0], screen.getByText(QUESTIONS[16]))).toBe(true);
  });

  it("shows line 16's form sentence and no sentence of DigniFi's beside it", () => {
    render(<Harness />);
    const block = line(16);
    const says = within(block).getByText(copy.AFFAIRS_FORM_SAYS);
    const include = within(block).getByText(formText.FORM_107_LINE_16_INCLUDE);
    expect(follows(says, include)).toBe(true);
    const text = block.textContent ?? '';
    expect(copySentences().filter(([, words]) => text.includes(words))).toEqual([]);
  });

  it("labels each paired box by the form's head and its number", () => {
    render(
      <Harness
        initial={{
          l13_answer: 'yes',
          l13_rows: [{ _key: 'a' }],
          l14_answer: 'yes',
          l14_rows: [{ _key: 'b' }],
          l16_answer: 'yes',
          l16_rows: [{ _key: 'c' }],
          l17_answer: 'yes',
          l17_rows: [{ _key: 'd' }],
        }}
      />
    );
    const pairs: [number, string, string, string][] = [
      [13, 'Gift 1', formText.FORM_107_COL_GIFT_DATES, formText.FORM_107_VALUE],
      [14, 'Gift 1', formText.FORM_107_COL_CONTRIBUTED_DATE, formText.FORM_107_VALUE],
      [16, 'Payment 1', formText.FORM_107_COL_PAYMENT_DATE, formText.FORM_107_COL_PAYMENT_AMOUNT],
      [17, 'Payment 1', formText.FORM_107_COL_PAYMENT_DATE, formText.FORM_107_COL_PAYMENT_AMOUNT],
    ];
    expect(formText.FORM_107_COL_GIFT_DATES).toBe('Dates you gave the gifts');
    for (const [n, legend, dateHead, amountHead] of pairs) {
      for (const number of [1, 2]) {
        for (const head of [dateHead, amountHead]) {
          const input = within(row(n, legend)).getByRole('textbox', { name: `${head} ${number}` });
          // The visible label is the form's head alone, and starts the name (WCAG 2.5.3)
          expect(document.querySelector(`label[for="${input.id}"]`)!.textContent).toBe(head);
        }
      }
    }
  });

  it('renders and sends the same after a reload, for every list', async () => {
    // R-37, R2-23: everything step 11 shows is worked out from the stored answers, so the same
    // read renders, offers and sends the same; values the form can't print show as stored
    const stored: PropertyAffairs = {
      ...everyLineYes(),
      l13_rows: [{ _key: 'loaded-0', ...ROWS.l13_rows, date_1: '13/40/2026' }],
      l14_rows: [{ _key: 'loaded-0', ...ROWS.l14_rows, value_1: '12.345' }],
      l20_rows: [
        { _key: 'loaded-0', ...ROWS.l20_rows, last_4: '12a4', other_text: 'Trust account' },
        { _key: 'loaded-1', savings: 'yes' },
      ],
      l25_answer: 'no',
      l27_llc: 'yes',
      l27_rows: [{ _key: 'loaded-0', ...ROWS.l27_rows, ein: 'ab123456789' }],
    };
    const user = userEvent.setup();
    const visit = async () => {
      let held: PropertyAffairs = {};
      const shown = render(
        <Harness
          initial={stored}
          onHeld={(answers) => {
            held = answers;
          }}
        />
      );
      const dom = shown.container.innerHTML;
      const hidden = screen
        .getAllByRole('button', { name: (name) => SHOW.test(name) || DELETE.test(name) })
        .map((button) => button.getAttribute('aria-labelledby'));
      for (const n of LINES) {
        const list = listOf(n);
        const cell = FIRST_CELL[list] ?? 'name';
        if (n === 25) expect(within(line(25)).getByText(copy.HIDDEN_ROWS_ONE)).toBeInTheDocument();
        else expect(box(`${list}_0_${cell}`).value).toBe(ROWS[list][cell]);
      }
      expect(box('l13_rows_0_date_1').value).toBe('13/40/2026');
      expect(box('l14_rows_0_value_1').value).toBe('12.345');
      expect(box('l20_rows_0_last_4').value).toBe('12a4');
      expect(box('l27_rows_0_ein').value).toBe('ab123456789');
      expect(radio('l21_rows_0_still_have', 'yes')).toBeChecked();
      expect(radio('l22_rows_0_still_have', 'no')).toBeChecked();
      expect(radio('l26_rows_0_status', 'on_appeal')).toBeChecked();
      expect(box('l20_rows_1_savings')).toBeChecked();
      const sentences = statusSentences();
      for (const detail of [
        fill(copy.AFFAIRS_DETAIL_DATE, { line: '13' }),
        fill(copy.AFFAIRS_DETAIL_AMOUNT, { line: '14' }),
        copy.AFFAIRS_DETAIL_L20_LAST_4,
        copy.AFFAIRS_DETAIL_L27_EIN,
      ]) {
        expect(sentences).toContain(detail);
      }
      const body = propertyBody(held);
      await user.click(within(line(25)).getByRole('button', { name: SHOW }));
      await user.click(screen.getByRole('button', { name: `Account 1 ${copy.SHOW_HIDDEN}` }));
      const opened = shown.container.innerHTML;
      shown.unmount();
      return { dom, hidden, body, opened };
    };

    const before = await visit();
    const after = await visit();

    expect(after).toEqual(before);
    expect(before.body).toEqual(propertyBody(stored));
    expect(before.hidden).toEqual([
      'l20_rows_0_legend l20_rows_0_legend-show',
      'l20_rows_0_legend l20_rows_0_legend-delete',
      'l25_legend l25_legend-show',
      'l25_legend l25_legend-delete',
    ]);
    // A value the form can't print is a detail, never a gate, so Continue isn't held
    expect(propertyGate(stored)).toBeNull();
  }, 20000);

  it('has no detectable accessibility violations', async () => {
    const answers: PropertyAffairs = {
      ...everyLineYes(),
      l14_rows: [{ _key: 'loaded-0', ...ROWS.l14_rows, value_1: '12.345' }],
      l20_rows: [{ _key: 'loaded-0', ...ROWS.l20_rows, other: 'yes', other_text: 'Trust' }],
      l25_answer: 'no',
      l27_owner: 'yes',
    };
    const { container } = render(<Harness initial={answers} soleProprietor="yes" />);
    expect(await axe(container)).toHaveNoViolations();
    // axe walks every line opened with its rows, which takes longer than the 5 s default
  }, 30000);
});
