/**
 * The exempt property step (3g1 spec §5.4, wizard step 13). Business intent: the filer answers
 * Schedule C's line 1, line 3 and "not claiming" in the form's words, nothing is chosen for them,
 * Continue waits on the first gap, a save that fails never sends them on, and what the step shows
 * is what the server holds.
 */
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { act, fireEvent, renderHook, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { http, HttpResponse } from 'msw';
import { server } from '../../../../test/mocks/server';
import { renderEndpointStep } from '../../../../test/endpointStepHarness';
import { useExemptionsStep } from '../../../../hooks/useExemptionsStep';
import { ExemptionsStep } from '../ExemptionsStep';
import {
  EXEMPTIONS_LINE_1_QUESTION,
  EXEMPTIONS_LINE_1_WORDS,
  EXEMPTIONS_LINE_3_QUESTION,
  EXEMPTIONS_LINE_3_1_QUESTION,
  FORM_101_LINE_17,
} from '../../../../constants/formText';
import { AMOUNT_NEGATIVE, AMOUNT_NOT_A_NUMBER, AMOUNT_TOO_LARGE } from '../../../../constants/copy';
import { EXEMPTIONS_FAIR_MARKET_WORDS } from '../../../../constants/formText';
import {
  EXEMPTIONS_ADD_CLAIM,
  EXEMPTIONS_ANOTHER_LAW,
  EXEMPTIONS_AMOUNT_LABEL,
  EXEMPTIONS_CHOOSE_ONE,
  EXEMPTIONS_CLAIM_NUMBER,
  EXEMPTIONS_CLAIMS_HEADING,
  EXEMPTIONS_DESCRIPTION_DOESNT_FIT,
  EXEMPTIONS_INTRO,
  EXEMPTIONS_DOLLAR_AMOUNT,
  EXEMPTIONS_FEDERAL_LAWS,
  EXEMPTIONS_ILLINOIS_LAWS,
  EXEMPTIONS_LAWS_HEADING,
  EXEMPTIONS_LINE_17_GAP,
  EXEMPTIONS_LINE_17_LEAD,
  EXEMPTIONS_LAW_LABEL,
  EXEMPTIONS_NO_ITEMS,
  EXEMPTIONS_NO_TABLE,
  EXEMPTIONS_NOTE_12_1201,
  EXEMPTIONS_NOTE_DOMICILE,
  EXEMPTIONS_NOT_CLAIMING_BUTTON,
  EXEMPTIONS_OTHER_LAW_DOESNT_FIT,
  EXEMPTIONS_PROPERTY_LABEL,
  EXEMPTIONS_READ_FAILED,
  EXEMPTIONS_REMOVE_CLAIM,
  EXEMPTIONS_SAVE_FAILED,
  EXEMPTIONS_TITLE,
  EXEMPTIONS_TOTALS_HEADING,
  EXEMPTION_DESCRIPTION_TOO_LONG,
  EXEMPTION_GAP_CHOOSE_ITEM,
  EXEMPTION_GAP_ITEM_GONE,
  EXEMPTION_GAP_LINE_1,
  EXEMPTION_GAP_LINE_3,
  EXEMPTION_GAP_NO_ITEMS,
  EXEMPTION_ITEM_GONE,
  EXEMPTION_LAW_SUMMARIES,
  EXEMPTION_NO_LIMIT,
  EXEMPTION_TOTAL_FAIR_MARKET,
} from '../../../../constants/copy';
import { UPL_EXEMPTION_DISCLAIMER } from '../../../../constants/upl';
import type {
  ExemptionClaim,
  ExemptionItem,
  ExemptionLaw,
  Exemptions,
  ExemptState,
} from '../../../../types/api';

const URL = 'http://localhost:8000/api/intake/sessions/:id/exemptions/';

function record(overrides: Partial<Exemptions> = {}): Exemptions {
  return {
    line_1: null,
    line_3: null,
    line_3_1: null,
    funds_available: 'no',
    no_claims: false,
    claims: [],
    items: [],
    catalog: {
      effective_date: '2026-01-01',
      source_url: 'https://www.ilga.gov/',
      laws: [
        {
          key: 'il_735_5_12_1001_b',
          citation: '735 ILCS 5/12-1001(b)',
          jurisdiction: 'illinois',
          limit_text: 'Up to $4,000.',
        },
      ],
    },
    catalog_gap: null,
    intention_exempt: {},
    ...overrides,
  };
}

function serve(saved: Exemptions, putStatus = 200) {
  const sent: Record<string, unknown>[] = [];
  server.use(
    http.get(URL, () => HttpResponse.json(saved)),
    http.put(URL, async ({ request }) => {
      const body = (await request.json()) as Record<string, unknown>;
      sent.push(body);
      if (putStatus !== 200) {
        return HttpResponse.json({ detail: 'Bad request' }, { status: putStatus });
      }
      return HttpResponse.json({ ...saved, ...body });
    })
  );
  return sent;
}

// What reached the caller after each save: Your Plans shows these
let exemptStates: Record<string, ExemptState>[] = [];

function renderPage() {
  exemptStates = [];
  return renderEndpointStep(
    (sessionId: number | undefined, shown: boolean) =>
      useExemptionsStep(sessionId, shown, () => (states) => exemptStates.push(states)),
    ExemptionsStep
  );
}

// The loading sentence shows before the read returns, so wait for a line 1 radio first
const ready = () => screen.findByRole('radio', { name: EXEMPTIONS_LINE_1_WORDS.federal });
const group = (question: string) =>
  screen.getByRole('group', { name: (name) => name.startsWith(question) });
const radio = (question: string, name: string) =>
  within(group(question)).getByRole('radio', { name });
const pressContinue = () => userEvent.click(screen.getByRole('button', { name: 'Continue' }));

describe('ExemptionsStep', () => {
  it('shows nothing to answer until the saved answers are read, and offers Try again when the read fails', async () => {
    server.use(http.get(URL, () => HttpResponse.json({ detail: 'Bad request' }, { status: 400 })));
    renderPage();
    // Until the read answers, the heading and the loading sentence show, the sentence in the
    // step's one status so a screen reader hears the wait
    expect(screen.getByRole('heading', { level: 3, name: EXEMPTIONS_TITLE })).toBeInTheDocument();
    expect(screen.getAllByRole('status')).toHaveLength(1);
    expect(screen.getByRole('status')).toHaveTextContent('Loading your information...');
    expect(screen.queryByText(EXEMPTIONS_INTRO)).not.toBeInTheDocument();
    expect(await screen.findByText(EXEMPTIONS_INTRO)).toBeInTheDocument();
    expect(screen.queryByRole('radio')).not.toBeInTheDocument();
    expect(await screen.findByRole('alert')).toHaveTextContent(EXEMPTIONS_READ_FAILED);
    expect(screen.queryByText('Loading your information...')).not.toBeInTheDocument();

    serve(record());
    await userEvent.click(screen.getByRole('button', { name: 'Try again' }));
    expect(await ready()).toBeInTheDocument();
  });

  // Q-C, Q-D: the wizard pads and centres its own column, and the law list's h5s are as large as
  // the h3s they were
  it('draws no page column of its own, and sizes the law list headings as the h3 was', async () => {
    serve(record());
    const { container } = renderPage();
    await ready();
    expect(container.querySelector('.filing-fee-page')).toBeNull();
    const headings = Array.from(container.querySelectorAll('h5'));
    expect(headings).toHaveLength(2);
    for (const heading of headings) expect(heading).toHaveClass('law-list-heading');
    const css = readFileSync(resolve(__dirname, '../../../../styles/global.css'), 'utf8');
    expect(css).toMatch(
      /\.law-list-heading\s*\{[^}]*font-size:\s*var\(--text-h3\);[^}]*font-weight:\s*500;/
    );
  });

  it("asks line 1 in the form's words with neither choice selected", async () => {
    serve(record());
    renderPage();
    await ready();
    const radios = within(group(EXEMPTIONS_LINE_1_QUESTION)).getAllByRole('radio');
    expect(radios.map((r) => r.getAttribute('value'))).toEqual(['state_and_federal', 'federal']);
    for (const r of radios) {
      expect(r).not.toBeChecked();
      expect(r).toHaveAttribute('aria-required', 'true');
    }
    expect(
      radio(EXEMPTIONS_LINE_1_QUESTION, EXEMPTIONS_LINE_1_WORDS.state_and_federal)
    ).toBeTruthy();
  });

  it('shows both line 1 notes after both choices', async () => {
    serve(record());
    renderPage();
    const federal = await ready();
    for (const text of [EXEMPTIONS_NOTE_12_1201, EXEMPTIONS_NOTE_DOMICILE]) {
      const note = screen.getByText(text);
      expect(federal.compareDocumentPosition(note) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    }
  });

  it('shows the exemption disclaimer inline', async () => {
    serve(record());
    renderPage();
    await ready();
    expect(await screen.findByRole('note')).toHaveTextContent(UPL_EXEMPTION_DISCLAIMER);
  });

  it('presses and unpresses "not claiming"', async () => {
    serve(record());
    renderPage();
    await ready();
    const button = screen.getByRole('button', { name: EXEMPTIONS_NOT_CLAIMING_BUTTON });
    expect(button).toHaveAttribute('aria-pressed', 'false');
    await userEvent.click(button);
    expect(button).toHaveAttribute('aria-pressed', 'true');
    await userEvent.click(button);
    expect(button).toHaveAttribute('aria-pressed', 'false');
  });

  it("line 3's No hides and clears line 3-1", async () => {
    const sent = serve(record());
    renderPage();
    await ready();
    await userEvent.click(radio(EXEMPTIONS_LINE_1_QUESTION, EXEMPTIONS_LINE_1_WORDS.federal));
    await userEvent.click(screen.getByRole('button', { name: EXEMPTIONS_NOT_CLAIMING_BUTTON }));
    await userEvent.click(radio(EXEMPTIONS_LINE_3_QUESTION, 'Yes'));
    await userEvent.click(radio(EXEMPTIONS_LINE_3_1_QUESTION, 'Yes'));
    await userEvent.click(radio(EXEMPTIONS_LINE_3_QUESTION, 'No'));
    expect(
      screen.queryByRole('group', { name: (n) => n.startsWith(EXEMPTIONS_LINE_3_1_QUESTION) })
    ).not.toBeInTheDocument();
    await pressContinue();
    await screen.findByText('moved on');
    expect(sent[0].line_3_1).toBeNull();
  });

  it('asks line 3 with neither choice selected, and line 3-1 the same under Yes', async () => {
    serve(record());
    renderPage();
    await ready();
    const line3 = within(group(EXEMPTIONS_LINE_3_QUESTION)).getAllByRole('radio');
    expect(line3).toHaveLength(2);
    for (const r of line3) expect(r).not.toBeChecked();
    await userEvent.click(radio(EXEMPTIONS_LINE_3_QUESTION, 'Yes'));
    const line31 = within(group(EXEMPTIONS_LINE_3_1_QUESTION)).getAllByRole('radio');
    expect(line31).toHaveLength(2);
    for (const r of line31) expect(r).not.toBeChecked();
  });

  it('holds Continue while a gap stands and names the first gap in a status region, never an alert', async () => {
    serve(record());
    renderPage();
    await ready();
    await userEvent.click(radio(EXEMPTIONS_LINE_1_QUESTION, EXEMPTIONS_LINE_1_WORDS.federal));
    const status = screen.getByRole('status');
    expect(status).toHaveTextContent(EXEMPTION_GAP_NO_ITEMS);
    expect(screen.getByRole('button', { name: 'Continue' })).toBeDisabled();
    expect(screen.queryByRole('alert')).not.toBeInTheDocument();
  });

  it('names line 1 first when only "not claiming" is pressed', async () => {
    serve(record());
    renderPage();
    await ready();
    await userEvent.click(screen.getByRole('button', { name: EXEMPTIONS_NOT_CLAIMING_BUTTON }));
    expect(screen.getByRole('status')).toHaveTextContent(EXEMPTION_GAP_LINE_1);
  });

  it('continue_waits_for_line_17_and_sends_the_estimate', async () => {
    const sent = serve(
      record({
        line_1: 'federal',
        line_3: 'no',
        line_3_1: null,
        no_claims: true,
        funds_available: null,
        claims: [],
      })
    );
    renderPage();
    await ready();
    for (const r of document.querySelectorAll('input[name="exemptions_funds_available"]')) {
      expect(r).not.toBeChecked();
    }
    expect(screen.getByRole('button', { name: 'Continue' })).toBeDisabled();
    expect(screen.getByRole('status')).toHaveTextContent(EXEMPTIONS_LINE_17_GAP);
    await userEvent.click(
      document.querySelector('input[name="exemptions_funds_available"][value="no"]')!
    );
    expect(screen.getByRole('button', { name: 'Continue' })).toBeEnabled();
    await pressContinue();
    await screen.findByText('moved on');
    expect(sent[0]).toMatchObject({ funds_available: 'no' });
  });

  it('the_estimate_shows_no_totals_and_nothing_is_preselected', async () => {
    serve(record({ funds_available: null }));
    renderPage();
    await ready();
    // The accessible name includes the required mark, so match the legend by its start
    const line17 = screen.getByRole('group', { name: (name) => name.startsWith(FORM_101_LINE_17) });
    const radios = within(line17).getAllByRole('radio');
    expect(radios.map((r) => (r as HTMLInputElement).value)).toEqual(['no', 'yes']);
    for (const r of radios) expect(r).not.toBeChecked();
    expect(line17.textContent).not.toMatch(/[$\d]/);
    expect(screen.getByText(EXEMPTIONS_LINE_17_LEAD)).toBeInTheDocument();
    const position = screen.getByText(EXEMPTIONS_LINE_17_LEAD).compareDocumentPosition(line17);
    expect(position & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  });

  it('line_17s_reason_shows_after_the_pages_own_gaps', async () => {
    serve(record({ line_1: 'federal', line_3: null, funds_available: null, no_claims: true }));
    renderPage();
    await ready();
    const status = screen.getByRole('status');
    expect(status).toHaveTextContent(EXEMPTION_GAP_LINE_3);
    expect(status).not.toHaveTextContent(EXEMPTIONS_LINE_17_GAP);
  });

  it('a_reply_without_the_estimate_holds_continue', async () => {
    // R-38: an older reply has no such key
    const loaded = record({ line_1: 'federal', line_3: 'no', no_claims: true });
    delete (loaded as Partial<Exemptions>).funds_available;
    serve(loaded);
    renderPage();
    await ready();
    expect(screen.getByRole('button', { name: 'Continue' })).toBeDisabled();
    expect(screen.getByRole('status')).toHaveTextContent(EXEMPTIONS_LINE_17_GAP);
  });

  it('answering_line_17_first_starts_the_page', async () => {
    serve(record({ funds_available: null }));
    renderPage();
    await ready();
    expect(screen.getByRole('status')).toBeEmptyDOMElement();
    await userEvent.click(
      document.querySelector('input[name="exemptions_funds_available"][value="no"]')!
    );
    expect(screen.getByRole('status')).toHaveTextContent(EXEMPTION_GAP_LINE_1);
  });

  it('saves the answers and continues to the Form 122A-2 page', async () => {
    const sent = serve(record());
    renderPage();
    await ready();
    await userEvent.click(
      radio(EXEMPTIONS_LINE_1_QUESTION, EXEMPTIONS_LINE_1_WORDS.state_and_federal)
    );
    await userEvent.click(screen.getByRole('button', { name: EXEMPTIONS_NOT_CLAIMING_BUTTON }));
    await userEvent.click(radio(EXEMPTIONS_LINE_3_QUESTION, 'No'));
    await pressContinue();
    await screen.findByText('moved on');
    expect(sent).toEqual([
      {
        line_1: 'state_and_federal',
        line_3: 'no',
        line_3_1: null,
        funds_available: 'no',
        no_claims: true,
        claims: [],
      },
    ]);
  });

  it('keeps the filer on the page when the save fails', async () => {
    serve(record(), 400);
    renderPage();
    await ready();
    await userEvent.click(radio(EXEMPTIONS_LINE_1_QUESTION, EXEMPTIONS_LINE_1_WORDS.federal));
    await userEvent.click(screen.getByRole('button', { name: EXEMPTIONS_NOT_CLAIMING_BUTTON }));
    await userEvent.click(radio(EXEMPTIONS_LINE_3_QUESTION, 'No'));
    await pressContinue();
    expect(await screen.findByRole('alert')).toHaveTextContent(EXEMPTIONS_SAVE_FAILED);
    expect(screen.queryByText('moved on')).not.toBeInTheDocument();
    expect(screen.queryByText('Statement of Financial Affairs')).not.toBeInTheDocument();
  });

  it('says so in place of the laws when no list of laws is in force', async () => {
    serve(record({ catalog: null, catalog_gap: 'no_table' }));
    renderPage();
    await ready();
    expect(screen.getByText(EXEMPTIONS_NO_TABLE)).toBeInTheDocument();
  });
});

// ---------------------------------------------------------------------------------------------
// Claims, the law list and the totals (3g1 task 8)
// ---------------------------------------------------------------------------------------------

const ITEMS: ExemptionItem[] = [
  { id: 11, name: 'Kestrel car', line_label: '3.1', value: '4500.00', description_fits: true },
  { id: 12, name: 'JPMorgan Chase', line_label: '17.1', value: '800.00', description_fits: true },
  { id: 13, name: 'JPMorgan Chase', line_label: '17.3', value: '120.00', description_fits: true },
  { id: 14, name: 'Laptop', line_label: '7.1', value: '300.00', description_fits: true },
  { id: 15, name: 'Wedding ring', line_label: '12.1', value: null, description_fits: true },
];

const B = 'il_735_5_12_1001_b';
const C = 'il_735_5_12_1001_c';

function claimOf(overrides: Partial<ExemptionClaim>): ExemptionClaim {
  return {
    id: 1,
    asset: 11,
    law: B,
    other_law: '',
    amount_kind: 'dollars',
    amount: '100.00',
    short_description: null,
    ...overrides,
  };
}

function fullRecord(overrides: Partial<Exemptions> = {}): Exemptions {
  const base = record();
  return {
    ...base,
    items: ITEMS,
    catalog: { ...base.catalog!, laws: LAWS },
    ...overrides,
  };
}

const answerLines = async () => {
  await userEvent.click(radio(EXEMPTIONS_LINE_1_QUESTION, EXEMPTIONS_LINE_1_WORDS.federal));
  await userEvent.click(radio(EXEMPTIONS_LINE_3_QUESTION, 'No'));
};
const optionTexts = (select: HTMLElement) =>
  Array.from((select as HTMLSelectElement).options).map((option) => option.text);
const numbered = (template: string, n: number) => template.replace('{n}', String(n));

describe('ExemptionsStep claims', () => {
  it('lists every law once, Illinois then federal, with its summary and limit', async () => {
    serve(fullRecord());
    renderPage();
    await ready();
    const laws = within(screen.getByRole('region', { name: EXEMPTIONS_LAWS_HEADING }));
    const rows = laws.getAllByRole('listitem');
    expect(rows).toHaveLength(25);
    LAWS.forEach((law, index) => expect(rows[index]).toHaveTextContent(law.citation));
    // Each heading's own list holds its jurisdiction's laws and no others, in the catalog's order
    const citationsUnder = (heading: string) => {
      const list = laws.getByRole('heading', { name: heading }).nextElementSibling as HTMLElement;
      expect(list.tagName).toBe('UL');
      return within(list)
        .getAllByRole('listitem')
        .map((item) => item.querySelector('strong')?.textContent);
    };
    expect(citationsUnder('Illinois laws')).toEqual(
      LAWS.filter((law) => law.jurisdiction === 'illinois').map((law) => law.citation)
    );
    expect(citationsUnder('Federal laws')).toEqual(
      LAWS.filter((law) => law.jurisdiction === 'federal').map((law) => law.citation)
    );

    const vehicle = rows[LAWS.findIndex((law) => law.key === C)];
    expect(vehicle).toHaveTextContent(EXEMPTION_LAW_SUMMARIES[C]);
    expect(vehicle).toHaveTextContent('Up to $3,600 in one motor vehicle.');
    expect(vehicle).not.toHaveTextContent(EXEMPTION_NO_LIMIT);
    expect(rows[LAWS.findIndex((law) => law.key === 'il_735_5_12_1006')]).toHaveTextContent(
      EXEMPTION_NO_LIMIT
    );
  });

  it('gives every claim the same laws in the same order whatever its property', async () => {
    serve(
      fullRecord({
        claims: [
          claimOf({ id: 1, asset: 11, law: null, amount_kind: null, amount: null }),
          claimOf({ id: 2, asset: 12, law: null, amount_kind: null, amount: null }),
        ],
      })
    );
    renderPage();
    await ready();
    const selects = screen.getAllByLabelText(EXEMPTIONS_LAW_LABEL);
    expect(selects).toHaveLength(2);
    const expected = [
      EXEMPTIONS_CHOOSE_ONE,
      ...LAWS.map((law) => law.citation),
      EXEMPTIONS_ANOTHER_LAW,
    ];
    expect(optionTexts(selects[0])).toEqual(expected);
    expect(optionTexts(selects[1])).toEqual(expected);
  });

  it('starts a new claim with nothing chosen and asks for its property', async () => {
    serve(fullRecord());
    renderPage();
    await ready();
    await userEvent.click(radio(EXEMPTIONS_LINE_1_QUESTION, EXEMPTIONS_LINE_1_WORDS.federal));
    await userEvent.click(screen.getByRole('button', { name: EXEMPTIONS_ADD_CLAIM }));
    expect(screen.getByLabelText(EXEMPTIONS_PROPERTY_LABEL)).toHaveDisplayValue(
      EXEMPTIONS_CHOOSE_ONE
    );
    expect(screen.getByLabelText(EXEMPTIONS_LAW_LABEL)).toHaveDisplayValue(EXEMPTIONS_CHOOSE_ONE);
    for (const r of document.querySelectorAll('input[name="claim_0_amount_kind"]')) {
      expect(r).not.toBeChecked();
    }
    expect(screen.queryByText(EXEMPTION_ITEM_GONE)).not.toBeInTheDocument();
    expect(screen.getByRole('status')).toHaveTextContent(EXEMPTION_GAP_CHOOSE_ITEM);
  });

  it('clears "not claiming" when a claim is added and hides the button', async () => {
    serve(fullRecord());
    renderPage();
    await ready();
    const button = screen.getByRole('button', { name: EXEMPTIONS_NOT_CLAIMING_BUTTON });
    await userEvent.click(button);
    expect(button).toHaveAttribute('aria-pressed', 'true');
    await userEvent.click(screen.getByRole('button', { name: EXEMPTIONS_ADD_CLAIM }));
    expect(
      screen.queryByRole('button', { name: EXEMPTIONS_NOT_CLAIMING_BUTTON })
    ).not.toBeInTheDocument();
    await userEvent.click(
      screen.getByRole('button', { name: numbered(EXEMPTIONS_REMOVE_CLAIM, 1) })
    );
    expect(screen.getByRole('button', { name: EXEMPTIONS_NOT_CLAIMING_BUTTON })).toHaveAttribute(
      'aria-pressed',
      'false'
    );
  });

  it("asks for a shorter description when the property's name does not fit", async () => {
    const long = {
      ...ITEMS[3],
      name: 'Bed, couch, table, kitchenware (secondhand)',
      description_fits: false,
    };
    serve(
      fullRecord({
        items: [ITEMS[0], long],
        claims: [claimOf({ id: 1, asset: 11 }), claimOf({ id: 2, asset: 14 })],
      })
    );
    renderPage();
    await ready();
    await answerLines();
    expect(screen.getAllByText(EXEMPTION_DESCRIPTION_TOO_LONG)).toHaveLength(1);
    expect(document.querySelector('input[name="claim_0_short_description"]')).toBeNull();
    const box = document.querySelector('input[name="claim_1_short_description"]') as HTMLElement;
    expect(box).not.toBeNull();
    expect(screen.getByRole('button', { name: 'Continue' })).toBeDisabled();
    await userEvent.type(box, 'Bed, couch, table');
    expect(screen.getByRole('button', { name: 'Continue' })).toBeEnabled();
  });

  it('keeps the law and amount of a claim whose property left Schedule A/B, and says so', async () => {
    serve(fullRecord({ claims: [claimOf({ id: 5, asset: null, item_gone: true })] }));
    renderPage();
    await ready();
    expect(screen.getByText(EXEMPTION_ITEM_GONE)).toBeInTheDocument();
    expect(screen.getByLabelText(EXEMPTIONS_LAW_LABEL)).toHaveValue(B);
    expect(screen.getAllByLabelText(EXEMPTIONS_AMOUNT_LABEL)[0]).toHaveValue(100);
  });

  it('says no property is listed and offers no Add a claim when there is none', async () => {
    serve(fullRecord({ items: [] }));
    renderPage();
    await ready();
    expect(screen.getByText(EXEMPTIONS_NO_ITEMS)).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: EXEMPTIONS_ADD_CLAIM })).not.toBeInTheDocument();
  });

  it('tells two items with one name apart by their line', async () => {
    serve(fullRecord());
    renderPage();
    await ready();
    await userEvent.click(screen.getByRole('button', { name: EXEMPTIONS_ADD_CLAIM }));
    const options = optionTexts(screen.getByLabelText(EXEMPTIONS_PROPERTY_LABEL));
    expect(options).toContain('JPMorgan Chase (line 17.1)');
    expect(options).toContain('JPMorgan Chase (line 17.3)');
  });

  it('names each claim and its Remove by number, and Remove takes away only that claim', async () => {
    // Nine identical "Remove" buttons would let a screen-reader filer delete the wrong sworn claim
    const sent = serve(
      fullRecord({ claims: [claimOf({ id: 1, asset: 11 }), claimOf({ id: 2, asset: 12 })] })
    );
    renderPage();
    await ready();
    await answerLines();
    const first = screen.getByRole('group', { name: numbered(EXEMPTIONS_CLAIM_NUMBER, 1) });
    const second = screen.getByRole('group', { name: numbered(EXEMPTIONS_CLAIM_NUMBER, 2) });
    expect(
      within(first).getByRole('button', { name: numbered(EXEMPTIONS_REMOVE_CLAIM, 1) })
    ).toBeInTheDocument();
    await userEvent.click(
      within(second).getByRole('button', { name: numbered(EXEMPTIONS_REMOVE_CLAIM, 2) })
    );
    expect(
      screen.queryByRole('group', { name: numbered(EXEMPTIONS_CLAIM_NUMBER, 2) })
    ).not.toBeInTheDocument();
    expect(screen.getByLabelText(EXEMPTIONS_PROPERTY_LABEL)).toHaveValue('11');
    await pressContinue();
    await screen.findByText('moved on');
    expect((sent[0].claims as ExemptionClaim[]).map((claim) => claim.id)).toEqual([1]);
  });

  it('shows totals that look the same over and under a limit', async () => {
    serve(
      fullRecord({
        claims: [
          claimOf({ id: 1, asset: 11, law: B, amount: '5180.00' }),
          claimOf({ id: 2, asset: 12, law: C, amount: '3600.00' }),
        ],
      })
    );
    renderPage();
    await ready();
    const over = screen.getByText('Amounts entered under this law: $5,180.00').closest('li');
    const under = screen.getByText('Amounts entered under this law: $3,600.00').closest('li');
    // Every element, attribute and style alike once the words and figures are taken out
    const markup = (element: Element | null) => {
      const copy = element!.cloneNode(true) as Element;
      const walker = document.createTreeWalker(copy, NodeFilter.SHOW_TEXT);
      for (let node = walker.nextNode(); node; node = walker.nextNode()) node.textContent = '';
      return copy.outerHTML;
    };
    expect(markup(over)).toBe(markup(under));
    expect(screen.queryByRole('alert')).not.toBeInTheDocument();
  });

  it('counts 100% claims in words and shows a typed law with no limit line', async () => {
    serve(
      fullRecord({
        claims: [
          claimOf({ id: 1, asset: 11, law: B, amount_kind: 'fair_market_value', amount: null }),
          claimOf({ id: 2, asset: 12, law: null, other_law: 'Demo Law 5', amount: '10.00' }),
        ],
      })
    );
    renderPage();
    await ready();
    const totals = within(screen.getByRole('region', { name: EXEMPTIONS_TOTALS_HEADING }));
    expect(totals.getByText(EXEMPTION_TOTAL_FAIR_MARKET.replace('{n}', '1'))).toBeInTheDocument();
    const typed = totals.getByText('Demo Law 5').closest('li') as HTMLElement;
    expect(typed).toHaveTextContent('Amounts entered under this law: $10.00');
    expect(typed).not.toHaveTextContent(EXEMPTION_NO_LIMIT);
    // The same box also shows the law's own limit for the catalog law
    expect(totals.getByText('Up to $4,000.')).toBeInTheDocument();
  });

  it('says what is wrong with an amount the server would refuse, holds Continue and leaves it out of the total', async () => {
    serve(fullRecord({ claims: [claimOf({ id: 1, asset: 11, law: C, amount: '3600.00' })] }));
    renderPage();
    await ready();
    await answerLines();
    const box = screen.getByRole('spinbutton');
    const continueButton = screen.getByRole('button', { name: 'Continue' });
    expect(continueButton).toBeEnabled();

    fireEvent.change(box, { target: { value: '-5' } });
    expect(screen.getByText(AMOUNT_NEGATIVE)).toBeInTheDocument();
    expect(continueButton).toBeDisabled();
    expect(screen.queryByText(/\$-5/)).not.toBeInTheDocument();

    fireEvent.change(box, { target: { value: '10000000000' } });
    expect(screen.getByText(AMOUNT_TOO_LARGE)).toBeInTheDocument();
    expect(continueButton).toBeDisabled();

    fireEvent.change(box, { target: { value: '100.50' } });
    expect(screen.queryByText(AMOUNT_TOO_LARGE)).not.toBeInTheDocument();
    expect(continueButton).toBeEnabled();
  });

  it('sends every claim with its id, its property, and no amount under 100%', async () => {
    const sent = serve(
      fullRecord({
        claims: [
          claimOf({ id: 7, asset: 11, law: C, amount: '3600.00' }),
          claimOf({ id: 8, asset: 12, law: B, amount_kind: 'fair_market_value', amount: null }),
        ],
      })
    );
    renderPage();
    await ready();
    await answerLines();
    await pressContinue();
    await screen.findByText('moved on');
    expect(sent[0].claims).toEqual([
      {
        id: 7,
        asset: 11,
        law: C,
        other_law: '',
        amount_kind: 'dollars',
        amount: '3600.00',
        short_description: null,
      },
      {
        id: 8,
        asset: 12,
        law: B,
        other_law: '',
        amount_kind: 'fair_market_value',
        amount: null,
        short_description: null,
      },
    ]);
    expect(sent[0].no_claims).toBe(false);
  });

  it('keeps a stored claim in the save and hides "not claiming" while it stands', async () => {
    const sent = serve(fullRecord({ claims: [claimOf({ id: 9, asset: 14, law: C })] }));
    renderPage();
    await ready();
    expect(
      screen.queryByRole('button', { name: EXEMPTIONS_NOT_CLAIMING_BUTTON })
    ).not.toBeInTheDocument();
    expect(screen.getByRole('heading', { name: EXEMPTIONS_CLAIMS_HEADING })).toBeInTheDocument();
    await answerLines();
    await pressContinue();
    await screen.findByText('moved on');
    expect(sent[0].claims).toEqual([
      {
        id: 9,
        asset: 14,
        law: C,
        other_law: '',
        amount_kind: 'dollars',
        amount: '100.00',
        short_description: null,
      },
    ]);
  });

  it('sends no amount and adds no dollars once a dollar claim is switched to 100%', async () => {
    // A 100% claim is never given a figure, even one typed before the switch
    const sent = serve(
      fullRecord({ claims: [claimOf({ id: 3, asset: 11, law: C, amount: '3600.00' })] })
    );
    renderPage();
    await ready();
    await answerLines();
    await userEvent.click(screen.getByRole('radio', { name: EXEMPTIONS_FAIR_MARKET_WORDS }));
    const totals = within(screen.getByRole('region', { name: EXEMPTIONS_TOTALS_HEADING }));
    expect(totals.getByText('Amounts entered under this law: $0.00')).toBeInTheDocument();
    expect(totals.getByText(EXEMPTION_TOTAL_FAIR_MARKET.replace('{n}', '1'))).toBeInTheDocument();
    await pressContinue();
    await screen.findByText('moved on');
    expect((sent[0].claims as ExemptionClaim[])[0]).toMatchObject({
      amount_kind: 'fair_market_value',
      amount: null,
    });
  });

  it('calls a stored claim gone only when its property was gone as the page opened', async () => {
    serve(fullRecord({ claims: [claimOf({ id: 5, asset: null, item_gone: true })] }));
    renderPage();
    await ready();
    await userEvent.click(radio(EXEMPTIONS_LINE_1_QUESTION, EXEMPTIONS_LINE_1_WORDS.federal));
    expect(screen.getByText(EXEMPTION_ITEM_GONE)).toBeInTheDocument();
    expect(screen.getByRole('status')).toHaveTextContent(EXEMPTION_GAP_ITEM_GONE);
  });

  it('asks for the property, never calling it gone, when the filer clears a listed one', async () => {
    serve(fullRecord({ claims: [claimOf({ id: 6, asset: 11 })] }));
    renderPage();
    await ready();
    await userEvent.click(radio(EXEMPTIONS_LINE_1_QUESTION, EXEMPTIONS_LINE_1_WORDS.federal));
    await userEvent.selectOptions(screen.getByLabelText(EXEMPTIONS_PROPERTY_LABEL), '');
    expect(screen.queryByText(EXEMPTION_ITEM_GONE)).not.toBeInTheDocument();
    expect(screen.getByRole('status')).toHaveTextContent(EXEMPTION_GAP_CHOOSE_ITEM);
  });
});

describe('ExemptionsStep new claims, from the controls to the request', () => {
  const claimBox = (name: string) =>
    document.querySelector(`[name="${name}"]`) as HTMLInputElement | HTMLSelectElement;

  it('sends a new claim with a listed law and its dollar amount to the cent', async () => {
    const sent = serve(fullRecord());
    renderPage();
    await ready();
    await answerLines();
    await userEvent.click(screen.getByRole('button', { name: EXEMPTIONS_ADD_CLAIM }));
    await userEvent.selectOptions(claimBox('claim_0_asset'), '11');
    await userEvent.selectOptions(claimBox('claim_0_law'), C);
    await userEvent.click(screen.getByRole('radio', { name: EXEMPTIONS_DOLLAR_AMOUNT }));
    await userEvent.type(claimBox('claim_0_amount'), '2500.5');
    await pressContinue();
    await screen.findByText('moved on');
    expect(sent[0].claims).toEqual([
      {
        id: null,
        asset: 11,
        law: C,
        other_law: '',
        amount_kind: 'dollars',
        amount: '2500.50',
        short_description: null,
      },
    ]);
  });

  it('drops the part-typed-number message when the amount box goes away and comes back', async () => {
    serve(fullRecord({ claims: [claimOf({ id: 1, asset: 11, amount: null })] }));
    renderPage();
    await ready();
    // jsdom never sets badInput, so the box reports it the way a browser does for a lone '-'
    const box = claimBox('claim_0_amount');
    Object.defineProperty(box, 'validity', { value: { badInput: true }, configurable: true });
    fireEvent.input(box);
    expect(screen.getByText(AMOUNT_NOT_A_NUMBER)).toBeInTheDocument();
    await userEvent.click(screen.getByRole('radio', { name: EXEMPTIONS_FAIR_MARKET_WORDS }));
    await userEvent.click(screen.getByRole('radio', { name: EXEMPTIONS_DOLLAR_AMOUNT }));
    expect(screen.queryByText(AMOUNT_NOT_A_NUMBER)).not.toBeInTheDocument();
  });

  it('sends a typed law with no catalog law, and no amount under 100%', async () => {
    const sent = serve(fullRecord());
    renderPage();
    await ready();
    await answerLines();
    await userEvent.click(screen.getByRole('button', { name: EXEMPTIONS_ADD_CLAIM }));
    await userEvent.selectOptions(claimBox('claim_0_asset'), '14');
    await userEvent.selectOptions(claimBox('claim_0_law'), '__other__');
    await userEvent.type(claimBox('claim_0_other_law'), '  Demo Law 5 ');
    await userEvent.click(screen.getByRole('radio', { name: EXEMPTIONS_FAIR_MARKET_WORDS }));
    await pressContinue();
    await screen.findByText('moved on');
    expect(sent[0].claims).toEqual([
      {
        id: null,
        asset: 14,
        law: null,
        other_law: 'Demo Law 5',
        amount_kind: 'fair_market_value',
        amount: null,
        short_description: null,
      },
    ]);
  });

  it('sends a typed amount to the cent, so extra zeros and a minus zero are never refused', async () => {
    // The server takes two places at most, and a sworn schedule must never print -0.00
    const sent = serve(
      fullRecord({
        claims: [
          claimOf({ id: 1, asset: 11, law: C, amount: '3600.00' }),
          claimOf({ id: 2, asset: 12, law: B, amount: '5.00' }),
        ],
      })
    );
    renderPage();
    await ready();
    await answerLines();
    const [first, second] = screen.getAllByRole('spinbutton') as HTMLInputElement[];
    fireEvent.change(first, { target: { value: '100.000' } });
    fireEvent.change(second, { target: { value: '-0' } });
    // jsdom keeps both as typed, as a browser's number box does
    expect([first.value, second.value]).toEqual(['100.000', '-0']);
    await pressContinue();
    await screen.findByText('moved on');
    const amounts = (sent[0].claims as ExemptionClaim[]).map((claim) => claim.amount);
    expect(amounts).toEqual(['100.00', '0.00']);
  });

  it('drops a shorter description typed for another property', async () => {
    const long = { ...ITEMS[3], name: 'Bed, couch, table, kitchenware (secondhand)' };
    const sent = serve(
      fullRecord({
        items: [ITEMS[0], { ...long, description_fits: false }],
        claims: [claimOf({ id: 4, asset: 14, short_description: 'Bed, couch' })],
      })
    );
    renderPage();
    await ready();
    await answerLines();
    await userEvent.selectOptions(claimBox('claim_0_asset'), '11');
    await pressContinue();
    await screen.findByText('moved on');
    expect((sent[0].claims as ExemptionClaim[])[0]).toMatchObject({
      asset: 11,
      short_description: null,
    });
  });

  it('drops a typed law once a listed law is chosen instead', async () => {
    const sent = serve(fullRecord());
    renderPage();
    await ready();
    await answerLines();
    await userEvent.click(screen.getByRole('button', { name: EXEMPTIONS_ADD_CLAIM }));
    await userEvent.selectOptions(claimBox('claim_0_asset'), '11');
    await userEvent.selectOptions(claimBox('claim_0_law'), '__other__');
    await userEvent.type(claimBox('claim_0_other_law'), 'Demo Law 5');
    await userEvent.selectOptions(claimBox('claim_0_law'), C);
    await userEvent.click(screen.getByRole('radio', { name: EXEMPTIONS_FAIR_MARKET_WORDS }));
    await pressContinue();
    await screen.findByText('moved on');
    expect((sent[0].claims as ExemptionClaim[])[0]).toMatchObject({ law: C, other_law: '' });
  });
});

describe('ExemptionsStep refusals of a text Schedule C cannot hold', () => {
  function serveRefusal(saved: Exemptions, body: Record<string, unknown>) {
    server.use(
      http.get(URL, () => HttpResponse.json(saved)),
      http.put(URL, () => HttpResponse.json(body, { status: 400 }))
    );
  }
  const longItem: ExemptionItem = {
    ...ITEMS[3],
    name: 'Bed, couch, table, kitchenware (secondhand)',
    description_fits: false,
  };

  it('shows the description sentence beside that row’s box, and not the save-failed one', async () => {
    serveRefusal(
      fullRecord({
        items: [ITEMS[0], longItem],
        claims: [
          claimOf({ id: 1, asset: 11 }),
          claimOf({ id: 2, asset: 14, short_description: 'Bed, couch' }),
        ],
      }),
      { claims: { '1': { short_description: ["This description doesn't fit in its box."] } } }
    );
    renderPage();
    await ready();
    await answerLines();
    await pressContinue();
    const box = document.querySelector('input[name="claim_1_short_description"]') as HTMLElement;
    expect(await screen.findByText(EXEMPTIONS_DESCRIPTION_DOESNT_FIT)).toBeInTheDocument();
    expect(box).toHaveAccessibleDescription(EXEMPTIONS_DESCRIPTION_DOESNT_FIT);
    expect(screen.queryByText(EXEMPTIONS_SAVE_FAILED)).not.toBeInTheDocument();
    expect(screen.queryByText('moved on')).not.toBeInTheDocument();
    expect(screen.queryByText('Statement of Financial Affairs')).not.toBeInTheDocument();

    // Changing that box takes the sentence away
    await userEvent.type(box, 's');
    expect(screen.queryByText(EXEMPTIONS_DESCRIPTION_DOESNT_FIT)).not.toBeInTheDocument();
  });

  it('shows the law sentence beside the typed law of that row only', async () => {
    serveRefusal(
      fullRecord({
        claims: [
          claimOf({ id: 1, asset: 11, law: null, other_law: 'Demo Law 5' }),
          claimOf({ id: 2, asset: 14, law: null, other_law: 'Demo Law 6' }),
        ],
      }),
      { claims: { '0': { other_law: ["This law doesn't fit in its box on Schedule C."] } } }
    );
    renderPage();
    await ready();
    await answerLines();
    await pressContinue();
    expect(await screen.findAllByText(EXEMPTIONS_OTHER_LAW_DOESNT_FIT)).toHaveLength(1);
    expect(document.querySelector('input[name="claim_0_other_law"]')).toHaveAccessibleDescription(
      EXEMPTIONS_OTHER_LAW_DOESNT_FIT
    );
    expect(
      document.querySelector('input[name="claim_1_other_law"]')
    ).not.toHaveAccessibleDescription(EXEMPTIONS_OTHER_LAW_DOESNT_FIT);
    expect(screen.queryByText(EXEMPTIONS_SAVE_FAILED)).not.toBeInTheDocument();

    // Changing that box takes the sentence away
    await userEvent.type(document.querySelector('input[name="claim_0_other_law"]')!, 's');
    expect(screen.queryByText(EXEMPTIONS_OTHER_LAW_DOESNT_FIT)).not.toBeInTheDocument();
  });

  // Row 0's short description box shows (its name doesn't fit); row 1 has a listed law, so no
  // typed-law box
  it.each([
    {
      title: 'a refusal of another row',
      body: { claims: { '0': { short_description: ['x'] }, '1': { amount: ['x'] } } },
      fit: true,
    },
    {
      title: 'a refusal of another box on the same row',
      body: { claims: { '0': { short_description: ['x'], amount: ['x'] } } },
      fit: true,
    },
    {
      title: 'a refusal beside the claims',
      body: { non_field_errors: ['x'], claims: { '0': { short_description: ['x'] } } },
      fit: true,
    },
    {
      title: 'a typed-law refusal of a row showing no typed-law box',
      body: { claims: { '1': { other_law: ['x'] } } },
      fit: false,
    },
  ])('shows the save-failed sentence too for $title', async ({ body, fit }) => {
    serveRefusal(
      fullRecord({
        items: [longItem, ITEMS[0]],
        claims: [
          claimOf({ id: 1, asset: 14, short_description: 'Bed, couch' }),
          claimOf({ id: 2, asset: 11 }),
        ],
      }),
      body
    );
    renderPage();
    await ready();
    await answerLines();
    await pressContinue();
    // The box's own sentence is an alert too, so find the save-failed one by its words
    const failed = await screen.findByText(EXEMPTIONS_SAVE_FAILED);
    expect(failed.closest('[role="alert"]')).not.toBeNull();
    expect(screen.queryAllByText(EXEMPTIONS_DESCRIPTION_DOESNT_FIT)).toHaveLength(fit ? 1 : 0);
    expect(screen.queryByText(EXEMPTIONS_OTHER_LAW_DOESNT_FIT)).not.toBeInTheDocument();
  });

  it('keeps the save-failed sentence for any other 400', async () => {
    serveRefusal(fullRecord({ claims: [claimOf({ id: 1, asset: 11 })] }), {
      claims: { '0': { amount: ['A valid number is required.'] } },
    });
    renderPage();
    await ready();
    await answerLines();
    await pressContinue();
    expect(await screen.findByRole('alert')).toHaveTextContent(EXEMPTIONS_SAVE_FAILED);
    expect(screen.queryByText(EXEMPTIONS_DESCRIPTION_DOESNT_FIT)).not.toBeInTheDocument();
    expect(screen.queryByText(EXEMPTIONS_OTHER_LAW_DOESNT_FIT)).not.toBeInTheDocument();
  });

  // R20: a retry could land an older save after a newer one, and the older answers would stay
  it('sends a failed save once, never again by itself, and shows the sentence until an edit changes what would be sent or the next save goes out', async () => {
    const saved = fullRecord();
    let puts = 0;
    server.use(
      http.get(URL, () => HttpResponse.json(saved)),
      http.put(URL, async ({ request }) => {
        puts += 1;
        const body = (await request.json()) as Record<string, unknown>;
        return puts === 1
          ? HttpResponse.json({ detail: 'Demo' }, { status: 503 })
          : HttpResponse.json({ ...saved, ...body });
      })
    );
    renderPage();
    await ready();
    await answerLines();
    await pressContinue();
    expect(await screen.findByRole('alert')).toHaveTextContent(EXEMPTIONS_SAVE_FAILED);
    expect(puts).toBe(1);

    await userEvent.click(
      radio(EXEMPTIONS_LINE_1_QUESTION, EXEMPTIONS_LINE_1_WORDS.state_and_federal)
    );
    expect(screen.queryByText(EXEMPTIONS_SAVE_FAILED)).not.toBeInTheDocument();
    await pressContinue();
    await waitFor(() => expect(puts).toBe(2));
    expect(screen.queryByText(EXEMPTIONS_SAVE_FAILED)).not.toBeInTheDocument();
    // Longer than the first retry's backoff: no third PUT goes out
    await new Promise((resolve) => setTimeout(resolve, 1200));
    expect(puts).toBe(2);
  }, 15000);
});

// The 25 rows of districts 0007_exemption_catalog_2026's LAWS_2026
const LAWS: ExemptionLaw[] = [
  {
    key: 'il_40_5_4_135',
    citation: '40 ILCS 5/4-135',
    jurisdiction: 'illinois',
    limit_text: '',
  },
  {
    key: 'il_215_5_238',
    citation: '215 ILCS 5/238',
    jurisdiction: 'illinois',
    limit_text: '',
  },
  {
    key: 'il_305_5_11_3',
    citation: '305 ILCS 5/11-3',
    jurisdiction: 'illinois',
    limit_text: '',
  },
  {
    key: 'il_735_5_12_901',
    citation: '735 ILCS 5/12-901',
    jurisdiction: 'illinois',
    limit_text:
      'Up to $50,000 for each person. When 2 or more people own the home, each is limited to their share of $100,000, by percentage of ownership.',
  },
  {
    key: 'il_735_5_12_1001_a',
    citation: '735 ILCS 5/12-1001(a)',
    jurisdiction: 'illinois',
    limit_text:
      'No total limit. A creditor may ask the court to take any one item with a resale value over $5,000, unless another part of this section exempts it. One piece of jewelry is exempt up to $5,000.',
  },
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
  {
    key: 'il_735_5_12_1001_d',
    citation: '735 ILCS 5/12-1001(d)',
    jurisdiction: 'illinois',
    limit_text: 'Up to $2,250.',
  },
  {
    key: 'il_735_5_12_1001_e',
    citation: '735 ILCS 5/12-1001(e)',
    jurisdiction: 'illinois',
    limit_text: '',
  },
  {
    key: 'il_735_5_12_1001_f',
    citation: '735 ILCS 5/12-1001(f)',
    jurisdiction: 'illinois',
    limit_text: '',
  },
  {
    key: 'il_735_5_12_1001_g1',
    citation: '735 ILCS 5/12-1001(g)(1)',
    jurisdiction: 'illinois',
    limit_text: '',
  },
  {
    key: 'il_735_5_12_1001_g2',
    citation: '735 ILCS 5/12-1001(g)(2)',
    jurisdiction: 'illinois',
    limit_text: '',
  },
  {
    key: 'il_735_5_12_1001_g3',
    citation: '735 ILCS 5/12-1001(g)(3)',
    jurisdiction: 'illinois',
    limit_text: '',
  },
  {
    key: 'il_735_5_12_1001_g4',
    citation: '735 ILCS 5/12-1001(g)(4)',
    jurisdiction: 'illinois',
    limit_text: 'Only what the person and their dependents reasonably need to live on.',
  },
  {
    key: 'il_735_5_12_1001_h1',
    citation: '735 ILCS 5/12-1001(h)(1)',
    jurisdiction: 'illinois',
    limit_text:
      'The right to a payment is exempt for at most 2 years after the right accrues. Property traced to the payment is exempt for at most 5 years after the payment accrues, and only up to its amount.',
  },
  {
    key: 'il_735_5_12_1001_h2',
    citation: '735 ILCS 5/12-1001(h)(2)',
    jurisdiction: 'illinois',
    limit_text:
      'Only what the person reasonably needs to live on. The right to a payment is exempt for at most 2 years after the right accrues. Property traced to the payment is exempt for at most 5 years after the payment accrues, and only up to its amount.',
  },
  {
    key: 'il_735_5_12_1001_h3',
    citation: '735 ILCS 5/12-1001(h)(3)',
    jurisdiction: 'illinois',
    limit_text:
      'Only what the person and their dependents reasonably need to live on. The right to a payment is exempt for at most 2 years after the right accrues. Property traced to the payment is exempt for at most 5 years after the payment accrues, and only up to its amount.',
  },
  {
    key: 'il_735_5_12_1001_h4',
    citation: '735 ILCS 5/12-1001(h)(4)',
    jurisdiction: 'illinois',
    limit_text:
      'Up to $22,500. The right to a payment is exempt for at most 2 years after the right accrues. Property traced to the payment is exempt for at most 5 years after the payment accrues, and only up to its amount.',
  },
  {
    key: 'il_735_5_12_1001_h5',
    citation: '735 ILCS 5/12-1001(h)(5)',
    jurisdiction: 'illinois',
    limit_text:
      'The right to a payment is exempt for at most 2 years after the right accrues. Property traced to the payment is exempt for at most 5 years after the payment accrues, and only up to its amount.',
  },
  {
    key: 'il_735_5_12_1001_i',
    citation: '735 ILCS 5/12-1001(i)',
    jurisdiction: 'illinois',
    limit_text: '',
  },
  {
    key: 'il_735_5_12_1006',
    citation: '735 ILCS 5/12-1006',
    jurisdiction: 'illinois',
    limit_text: '',
  },
  {
    key: 'il_820_305_21',
    citation: '820 ILCS 305/21',
    jurisdiction: 'illinois',
    limit_text: '',
  },
  {
    key: 'us_11_522_b3c',
    citation: '11 U.S.C. § 522(b)(3)(C)',
    jurisdiction: 'federal',
    limit_text: '',
  },
  {
    key: 'us_38_5301',
    citation: '38 U.S.C. § 5301',
    jurisdiction: 'federal',
    limit_text: '',
  },
  {
    key: 'us_42_407',
    citation: '42 U.S.C. § 407',
    jurisdiction: 'federal',
    limit_text: '',
  },
];

// ---------------------------------------------------------------------------------------------
// The step as the wizard times it (DIG-623)
// ---------------------------------------------------------------------------------------------

describe('the step as the wizard times it', () => {
  const hide = () => userEvent.click(screen.getByRole('button', { name: 'Hide step' }));
  const show = () => userEvent.click(screen.getByRole('button', { name: 'Show step' }));
  // Fake time that still ticks, so MSW and user-event keep working while the debounce is stepped
  const later = (ms: number) => act(() => vi.advanceTimersByTimeAsync(ms));
  const claimBox = (name: string) =>
    document.querySelector(`[name="${name}"]`) as HTMLInputElement | HTMLSelectElement;
  const claimGroups = () => screen.queryAllByRole('group', { name: /^Claim \d+$/ });

  beforeEach(() => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
  });
  afterEach(() => {
    vi.useRealTimers();
  });

  /** Serve `saved`; a PUT replies with the claims as sent, each new one given the next id */
  function serveIds(saved: Exemptions, states: Record<string, ExemptState> = {}) {
    const sent: Record<string, unknown>[] = [];
    let nextId = 100;
    server.use(
      http.get(URL, () => HttpResponse.json(saved)),
      http.put(URL, async ({ request }) => {
        const body = (await request.json()) as Record<string, unknown>;
        sent.push(body);
        const claims = (body.claims as ExemptionClaim[]).map((claim) => ({
          ...claim,
          id: claim.id ?? nextId++,
        }));
        return HttpResponse.json({ ...saved, ...body, claims, intention_exempt: states });
      })
    );
    return sent;
  }

  it('a half-filled claim saves and keeps one row', async () => {
    const sent = serveIds(fullRecord());
    renderPage();
    await ready();
    await userEvent.click(screen.getByRole('button', { name: EXEMPTIONS_ADD_CLAIM }));
    await userEvent.selectOptions(claimBox('claim_0_asset'), '11');
    await later(2500);
    await waitFor(() => expect(sent).toHaveLength(1));
    expect((sent[0].claims as ExemptionClaim[]).map((claim) => claim.id)).toEqual([null]);

    await userEvent.selectOptions(claimBox('claim_0_law'), C);
    await later(2500);
    await waitFor(() => expect(sent).toHaveLength(2));
    expect((sent[1].claims as ExemptionClaim[]).map((claim) => [claim.id, claim.law])).toEqual([
      [100, C],
    ]);
    expect(claimGroups()).toHaveLength(1);
    // What the reply gave is the saved copy: nothing more goes
    await later(3000);
    expect(sent).toHaveLength(2);
  });

  it('two saves of a new claim that overlap leave one row', async () => {
    // The first reply lands after the second and changes nothing: the second save sent the claim
    // with no id too, so the server replaced the row the first created
    const saved = fullRecord();
    const sent: Record<string, unknown>[] = [];
    let release!: () => void;
    const held = new Promise<void>((resolve) => (release = resolve));
    server.use(
      http.get(URL, () => HttpResponse.json(saved)),
      http.put(URL, async ({ request }) => {
        const body = (await request.json()) as Record<string, unknown>;
        sent.push(body);
        const first = sent.length === 1;
        if (first) await held;
        const claims = (body.claims as ExemptionClaim[]).map((claim) => ({
          ...claim,
          id: claim.id ?? (first ? 100 : 200),
        }));
        return HttpResponse.json({
          ...saved,
          ...body,
          claims,
          intention_exempt: { '1': first ? 'later' : 'listed' },
        });
      })
    );
    renderPage();
    await ready();
    await userEvent.click(screen.getByRole('button', { name: EXEMPTIONS_ADD_CLAIM }));
    await userEvent.selectOptions(claimBox('claim_0_asset'), '11');
    await later(2500);
    await waitFor(() => expect(sent).toHaveLength(1));
    await userEvent.selectOptions(claimBox('claim_0_law'), C);
    await later(2500);
    await waitFor(() => expect(sent).toHaveLength(2));
    await waitFor(() => expect(exemptStates).toEqual([{ '1': 'listed' }]));
    // The second save went out before the first reply: it carried no id
    expect((sent[1].claims as ExemptionClaim[]).map((claim) => claim.id)).toEqual([null]);

    release();
    await later(500);
    // Neither the older id nor the older states reached the step
    expect(exemptStates).toEqual([{ '1': 'listed' }]);
    await userEvent.click(screen.getByRole('radio', { name: EXEMPTIONS_DOLLAR_AMOUNT }));
    await later(2500);
    await waitFor(() => expect(sent).toHaveLength(3));
    expect((sent[2].claims as ExemptionClaim[]).map((claim) => claim.id)).toEqual([200]);
    expect(claimGroups()).toHaveLength(1);
  });

  it('an empty claim row is not sent', async () => {
    const sent = serveIds(fullRecord());
    renderPage();
    await ready();
    await userEvent.click(screen.getByRole('button', { name: EXEMPTIONS_ADD_CLAIM }));
    await userEvent.click(radio(EXEMPTIONS_LINE_1_QUESTION, EXEMPTIONS_LINE_1_WORDS.federal));
    await later(2500);
    await waitFor(() => expect(sent).toHaveLength(1));
    expect(sent[0].claims).toEqual([]);
    // The row is still on the screen, asking for its property
    expect(claimGroups()).toHaveLength(1);
    expect(screen.getByRole('status')).toHaveTextContent(EXEMPTION_GAP_CHOOSE_ITEM);
  });

  it('a stored claim stays in the body when its row is emptied', async () => {
    // The server deletes a stored claim that is missing from the list
    const sent = serveIds(
      fullRecord({ line_1: 'federal', claims: [claimOf({ id: 4, asset: 11, law: B })] })
    );
    renderPage();
    await ready();
    await userEvent.selectOptions(claimBox('claim_0_asset'), '');
    await userEvent.selectOptions(claimBox('claim_0_law'), '');
    await userEvent.click(screen.getByRole('radio', { name: EXEMPTIONS_FAIR_MARKET_WORDS }));
    await later(2500);
    await waitFor(() => expect(sent).toHaveLength(1));
    expect(sent[0].claims).toEqual([
      {
        id: 4,
        asset: null,
        law: null,
        other_law: '',
        amount_kind: 'fair_market_value',
        amount: null,
        short_description: null,
      },
    ]);
  });

  it('a claim saved before its property was chosen is asked for it, never called gone', async () => {
    // The server keeps what it was given: a claim never given a property reads back with none and
    // item_gone false, which is not the same as a property that left the list
    const stored: ExemptionClaim[] = [];
    server.use(
      http.get(URL, () => HttpResponse.json(fullRecord({ line_1: 'federal', claims: stored }))),
      http.put(URL, async ({ request }) => {
        const body = (await request.json()) as { claims: ExemptionClaim[] };
        stored.splice(
          0,
          stored.length,
          ...body.claims.map((claim) => ({ ...claim, id: claim.id ?? 100, item_gone: false }))
        );
        return HttpResponse.json(fullRecord({ line_1: 'federal', claims: [...stored] }));
      })
    );
    renderPage();
    await ready();
    await userEvent.click(screen.getByRole('button', { name: EXEMPTIONS_ADD_CLAIM }));
    await userEvent.selectOptions(claimBox('claim_0_law'), C);
    await later(2500);
    await waitFor(() => expect(stored).toHaveLength(1));
    await hide();
    await show();
    await ready();
    expect(claimGroups()).toHaveLength(1);
    expect(screen.queryByText(EXEMPTION_ITEM_GONE)).not.toBeInTheDocument();
    expect(screen.getByRole('status')).toHaveTextContent(EXEMPTION_GAP_CHOOSE_ITEM);
  });

  it('a reply that gave a row its id is not undone by an edit built from an older render', async () => {
    serveIds(fullRecord());
    const { result } = renderHook(() => useExemptionsStep(1, true, () => () => undefined));
    await waitFor(() => expect(result.current.read).toBe('done'));
    act(() => result.current.view.addClaim());
    const older = result.current.view.state!.claims[0];
    act(() => result.current.view.changeClaim({ ...older, asset: 11 }));
    await act(async () => {
      await result.current.save(result.current.body!);
    });
    expect(result.current.view.state!.claims[0].id).toBe(100);
    // An input event that was built before the reply landed still holds id null
    act(() => result.current.view.changeClaim({ ...older, asset: 11, law: C }));
    expect(result.current.view.state!.claims[0]).toMatchObject({ id: 100, law: C });
  });

  it('a box holding part of a number is forgotten when the step is read again', async () => {
    const sent = serveIds(
      fullRecord({ line_1: 'federal', claims: [claimOf({ id: 1, asset: 11, amount: '500.00' })] })
    );
    renderPage();
    await ready();
    const box = claimBox('claim_0_amount');
    Object.defineProperty(box, 'validity', { value: { badInput: true }, configurable: true });
    fireEvent.change(box, { target: { value: '' } });
    expect(screen.getByText(AMOUNT_NOT_A_NUMBER)).toBeInTheDocument();
    await later(3000);
    expect(sent).toEqual([]);
    await hide();
    await show();
    await ready();
    expect(screen.queryByText(AMOUNT_NOT_A_NUMBER)).not.toBeInTheDocument();
    // Nothing holds the save any more: the empty amount is sent as it stands
    await later(2500);
    await waitFor(() => expect(sent).toHaveLength(1));
  });

  it('a part-typed amount does not hold Continue after a visit whose read fails', async () => {
    const saved = fullRecord({
      line_1: 'federal',
      line_3: 'no',
      claims: [claimOf({ id: 1, asset: 11, law: C, amount: '500.00' })],
    });
    const sent = serveIds(saved);
    renderPage();
    await ready();
    const box = claimBox('claim_0_amount');
    Object.defineProperty(box, 'validity', { value: { badInput: true }, configurable: true });
    fireEvent.change(box, { target: { value: '' } });
    expect(screen.getByText(AMOUNT_NOT_A_NUMBER)).toBeInTheDocument();
    await hide();
    server.use(http.get(URL, () => HttpResponse.json({ detail: 'Bad request' }, { status: 400 })));
    await show();
    // The read fails; the step keeps what it held, and its box mounts afresh
    await later(4000);
    // The box mounted afresh: what it held is gone, and nothing holds the save
    expect(screen.queryByText(AMOUNT_NOT_A_NUMBER)).not.toBeInTheDocument();
    await later(2500);
    await waitFor(() => expect(sent).toHaveLength(1));
  });

  it('a read landing while the filer has just typed a minus does not release the hold', async () => {
    serveIds(fullRecord({ claims: [claimOf({ id: 1, asset: 11, amount: '500.00' })] }));
    const { result, rerender } = renderHook(
      ({ shown }) => useExemptionsStep(1, shown, () => () => undefined),
      { initialProps: { shown: true } }
    );
    await waitFor(() => expect(result.current.read).toBe('done'));
    act(() =>
      result.current.view.changeClaim({
        ...result.current.view.state!.claims[0],
        amount: '',
        amountPartial: true,
      })
    );
    rerender({ shown: false });
    rerender({ shown: true });
    await waitFor(() => expect(result.current.read).toBe('done'));
    await later(100);
    expect(result.current.view.state!.claims[0].amountPartial).toBe(true);
  });

  it('a claim with no id whose property left the list is asked for it, never called gone', async () => {
    serveIds(fullRecord());
    const { result, rerender } = renderHook(
      ({ shown }) => useExemptionsStep(1, shown, () => () => undefined),
      { initialProps: { shown: true } }
    );
    await waitFor(() => expect(result.current.read).toBe('done'));
    act(() => result.current.view.addClaim());
    act(() =>
      result.current.view.changeClaim({ ...result.current.view.state!.claims[0], asset: 11 })
    );
    serveIds(fullRecord({ items: ITEMS.slice(1) }));
    rerender({ shown: false });
    rerender({ shown: true });
    await waitFor(() => expect(result.current.view.state!.claims[0].asset).toBeNull());
    expect(result.current.view.state!.claims[0].itemGone).toBe(false);
  });

  it('a claim added while the first save is on its way waits for its own id', async () => {
    const saved = fullRecord();
    const sent: Record<string, unknown>[] = [];
    let release!: () => void;
    const held = new Promise<void>((resolve) => (release = resolve));
    server.use(
      http.get(URL, () => HttpResponse.json(saved)),
      http.put(URL, async ({ request }) => {
        const body = (await request.json()) as Record<string, unknown>;
        sent.push(body);
        if (sent.length === 1) await held;
        let next = 100;
        const claims = (body.claims as ExemptionClaim[]).map((claim) => ({
          ...claim,
          id: claim.id ?? next++,
        }));
        return HttpResponse.json({ ...saved, ...body, claims });
      })
    );
    renderPage();
    await ready();
    await userEvent.click(screen.getByRole('button', { name: EXEMPTIONS_ADD_CLAIM }));
    await userEvent.selectOptions(claimBox('claim_0_asset'), '11');
    await later(2500);
    await waitFor(() => expect(sent).toHaveLength(1));
    // The second claim is added before the debounce sends another save
    await userEvent.click(screen.getByRole('button', { name: EXEMPTIONS_ADD_CLAIM }));
    await userEvent.selectOptions(claimBox('claim_1_asset'), '12');
    release();
    await later(100);
    await later(2500);
    await waitFor(() => expect(sent).toHaveLength(2));
    expect((sent[1].claims as ExemptionClaim[]).map((claim) => claim.id)).toEqual([100, null]);
    expect(claimGroups()).toHaveLength(2);
  });

  it('draws its headings at the levels the wizard expects', async () => {
    serve(fullRecord({ claims: [claimOf({ id: 1, asset: 11 })] }));
    renderPage();
    await ready();
    for (const name of [
      EXEMPTIONS_LAWS_HEADING,
      EXEMPTIONS_CLAIMS_HEADING,
      EXEMPTIONS_TOTALS_HEADING,
    ]) {
      expect(screen.getByRole('heading', { level: 4, name })).toBeInTheDocument();
    }
    for (const name of [EXEMPTIONS_ILLINOIS_LAWS, EXEMPTIONS_FEDERAL_LAWS]) {
      expect(screen.getByRole('heading', { level: 5, name })).toBeInTheDocument();
    }
  });

  it('a claim whose property was removed shows its reason and the visit sends nothing', async () => {
    const sent = serveIds(
      fullRecord({ line_1: 'federal', claims: [claimOf({ id: 5, asset: null, item_gone: true })] })
    );
    renderPage();
    await ready();
    expect(screen.getByText(EXEMPTION_ITEM_GONE)).toBeInTheDocument();
    expect(screen.getByRole('status')).toHaveTextContent(EXEMPTION_GAP_ITEM_GONE);
    await later(3000);
    await hide();
    await show();
    await ready();
    await later(3000);
    expect(sent).toEqual([]);
  });

  it('nothing is sent when the read fails, however long the step shows', async () => {
    let puts = 0;
    server.use(
      http.get(URL, () => HttpResponse.json({ detail: 'Bad request' }, { status: 400 })),
      http.put(URL, () => {
        puts += 1;
        return HttpResponse.json({});
      })
    );
    renderPage();
    expect(await screen.findByRole('alert')).toHaveTextContent(EXEMPTIONS_READ_FAILED);
    await later(10000);
    expect(puts).toBe(0);
    expect(screen.getByRole('button', { name: 'Continue' })).toBeDisabled();
    expect(screen.queryByRole('radio')).not.toBeInTheDocument();
  });

  it('an edit made while a save is on its way is kept', async () => {
    const saved = fullRecord();
    const sent: Record<string, unknown>[] = [];
    let release!: () => void;
    const held = new Promise<void>((resolve) => (release = resolve));
    server.use(
      http.get(URL, () => HttpResponse.json(saved)),
      http.put(URL, async ({ request }) => {
        sent.push((await request.json()) as Record<string, unknown>);
        if (sent.length === 1) await held;
        return HttpResponse.json(saved);
      })
    );
    renderPage();
    await ready();
    await userEvent.click(radio(EXEMPTIONS_LINE_1_QUESTION, EXEMPTIONS_LINE_1_WORDS.federal));
    await later(2500);
    await waitFor(() => expect(sent).toHaveLength(1));
    // The reply below says line 3 is unanswered, but the filer has answered since
    await userEvent.click(radio(EXEMPTIONS_LINE_3_QUESTION, 'No'));
    release();
    await later(500);
    expect(radio(EXEMPTIONS_LINE_3_QUESTION, 'No')).toBeChecked();
    expect(radio(EXEMPTIONS_LINE_1_QUESTION, EXEMPTIONS_LINE_1_WORDS.federal)).toBeChecked();
    await later(2500);
    await waitFor(() => expect(sent).toHaveLength(2));
    expect(sent[1]).toMatchObject({ line_1: 'federal', line_3: 'no' });
  });

  it('the exempt states reach the caller after a save', async () => {
    serveIds(fullRecord({ line_1: 'federal', line_3: 'no', no_claims: true }), { '7': 'listed' });
    renderPage();
    await ready();
    await pressContinue();
    await screen.findByText('moved on');
    expect(exemptStates).toEqual([{ '7': 'listed' }]);
  });

  it('a claim whose property left the list while typing is kept and called gone', async () => {
    serveIds(fullRecord({ claims: [claimOf({ id: 3, asset: 11, law: B })] }));
    renderPage();
    await ready();
    await userEvent.click(radio(EXEMPTIONS_LINE_1_QUESTION, EXEMPTIONS_LINE_1_WORDS.federal));
    await hide();
    // The property is gone from Schedule A/B by the time the step shows again
    serveIds(fullRecord({ items: ITEMS.slice(1), claims: [claimOf({ id: 3, asset: null })] }));
    await show();
    await ready();
    expect(radio(EXEMPTIONS_LINE_1_QUESTION, EXEMPTIONS_LINE_1_WORDS.federal)).toBeChecked();
    expect(screen.getByText(EXEMPTION_ITEM_GONE)).toBeInTheDocument();
    expect(claimBox('claim_0_asset')).toHaveValue('');
  });

  it('a box holding part of a number holds Continue and sends nothing', async () => {
    const sent = serveIds(
      fullRecord({
        line_1: 'federal',
        line_3: 'no',
        claims: [claimOf({ id: 1, asset: 11, amount: null })],
      })
    );
    renderPage();
    await ready();
    const box = claimBox('claim_0_amount');
    Object.defineProperty(box, 'validity', { value: { badInput: true }, configurable: true });
    fireEvent.input(box);
    expect(screen.getByText(AMOUNT_NOT_A_NUMBER)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Continue' })).toBeDisabled();
    await later(5000);
    expect(sent).toEqual([]);
  });

  it('marks the reasons that hold Continue, for the wizard to focus', async () => {
    serveIds(fullRecord({ claims: [claimOf({ id: 1, asset: 11, law: C, amount: '3600.00' })] }));
    renderPage();
    await ready();
    await userEvent.click(radio(EXEMPTIONS_LINE_1_QUESTION, EXEMPTIONS_LINE_1_WORDS.federal));
    const gap = screen.getByRole('status').querySelector('[data-hold-reason]');
    expect(gap).toHaveAttribute('tabindex', '-1');
    expect(gap).toHaveTextContent(EXEMPTION_GAP_LINE_3);
    fireEvent.change(screen.getByRole('spinbutton'), { target: { value: '-5' } });
    const reason = screen.getByText(AMOUNT_NEGATIVE);
    expect(reason).toHaveAttribute('data-hold-reason');
    expect(reason).toHaveAttribute('tabindex', '-1');
  });

  it('keeps a refused description sentence off a claim whose words changed while the save was out', async () => {
    const saved = fullRecord({
      items: [
        ITEMS[0],
        { ...ITEMS[3], name: 'Bed, couch, table, kitchenware', description_fits: false },
      ],
      claims: [claimOf({ id: 2, asset: 14, short_description: 'Bed, couch' })],
    });
    let release!: () => void;
    const held = new Promise<void>((resolve) => (release = resolve));
    server.use(
      http.get(URL, () => HttpResponse.json(saved)),
      http.put(URL, async () => {
        await held;
        return HttpResponse.json(
          { claims: { '0': { short_description: ["This description doesn't fit in its box."] } } },
          { status: 400 }
        );
      })
    );
    renderPage();
    await ready();
    await userEvent.click(radio(EXEMPTIONS_LINE_1_QUESTION, EXEMPTIONS_LINE_1_WORDS.federal));
    await later(2500);
    await userEvent.type(claimBox('claim_0_short_description'), 's');
    release();
    await later(500);
    // The words changed, so the sentence about the old ones belongs nowhere: the save-failed
    // sentence says it failed, and the edit that followed has its own save to come
    expect(screen.queryByText(EXEMPTIONS_DESCRIPTION_DOESNT_FIT)).not.toBeInTheDocument();
  });
});
