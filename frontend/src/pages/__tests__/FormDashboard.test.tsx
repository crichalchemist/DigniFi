import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, useLocation } from 'react-router-dom';
import { delay, http, HttpResponse } from 'msw';
import { server } from '../../test/mocks/server';
import { mockGeneratedForm, mockGuide, mockPacket } from '../../test/mocks/handlers';
import { IntakeProvider } from '../../context/IntakeContext';
import { FormDashboard } from '../FormDashboard';
import { fill } from '../../components/wizard/steps/assets/assetGaps';
import {
  AFFAIRS_DETAIL_L13_NONE,
  AFFAIRS_DETAIL_L2_NONE,
  DASHBOARD_ERROR,
  DASHBOARD_GATES_ONE,
  EXEMPTIONS_LINE_17_GAP,
  FEE_NO_FEE,
  GUIDE_FEE_WAIVER,
  GUIDE_REVISIONS_LEAD,
  GUIDE_SIGN_PLACES,
  GUIDE_SIGNING_FORMS_PACKET,
  GUIDE_SIGNING_FORMS_REVIEW,
  GUIDE_SIGNING_SUPP_REVIEW,
  GUIDE_TITLE,
  GUIDE_WHEN_IN_PACKET,
  PETITION_DETAIL_DUTY_ENDED,
  PETITION_DETAIL_DUTY_RELEASED,
  PETITION_DETAIL_LANDLORD,
  REVIEW_DETAIL_PREPARER_NAME,
  REVIEW_GATE_AWARE_CONSEQUENCES,
} from '../../constants/copy';
import {
  MEANS_DEBTS_STEP_PHRASE,
  MEANS_FILED_BEFORE_122A1,
  MEANS_FILED_BEFORE_122A2,
  MEANS_FILED_BOX_2_NOW_SUPP,
  MEANS_FILED_MISMATCH,
  MEANS_GAP_LINE_43,
  MEANS_LINE_MISSING,
  MEANS_LINE_43_LINK,
  MEANS_OUTCOME_ANSWER_DEBTS,
  MEANS_OUTCOME_ANSWER_PAGE,
  MEANS_OUTCOME_MILITARY,
  MEANS_OUTCOME_NOT_CONSUMER,
  MEANS_OUTCOME_NO_PRESUMPTION,
  MEANS_OUTCOME_PRESUMPTION,
  MEANS_OUTCOME_VETERAN,
  MEANS_PAGE_PHRASE,
  MEANS_PAIR_MARK_ALONE,
  MEANS_PAIR_MARK_BOTH,
  MEANS_PAIR_NOTICE,
  MEANS_STALE_ANSWERS,
  MEANS_SUPP_PAIR_NOTICE,
  MEANS_TABLE_MISSING,
} from '../../constants/copy';
import {
  FORM_122A1SUPP_AMENDED,
  LINE_8_INSTALLMENTS_ATTACH,
  PRESUMPTION_INSTRUCTIONS,
} from '../../constants/formText';
import { FORM_TYPE_METADATA } from '../../types/api';
import type { GuideFacts } from '../../types/api';
import dashboardSource from '../FormDashboard.tsx?raw';
import appSource from '../../App.tsx?raw';

/**
 * FormDashboard requires IntakeProvider with an active session.
 * We seed localStorage to trigger session loading on mount.
 */
function renderFormDashboard() {
  localStorage.setItem('current_session_id', '1');
  return render(
    <MemoryRouter>
      <IntakeProvider>
        <FormDashboard />
      </IntakeProvider>
    </MemoryRouter>
  );
}

/** The path and query the router is at, for a test that follows a button */
function WhereNow() {
  const { pathname, search } = useLocation();
  return <p data-testid="where-now">{pathname + search}</p>;
}

/** Forms are prepared only from an intake the server marked complete. */
const completedSession = {
  id: 1,
  user: 1,
  district: 1,
  current_step: 12,
  status: 'completed',
  created_at: '2026-01-20T10:00:00Z',
  updated_at: '2026-01-20T10:00:00Z',
  completed_at: '2026-01-20T11:00:00Z',
  debtor_info: null,
  income_info: null,
  expense_info: null,
  assets: [],
  debts: [],
  guide: mockGuide,
};

describe('FormDashboard', () => {
  beforeEach(() => {
    server.use(
      http.get('http://localhost:8000/api/intake/sessions/:id/', () =>
        HttpResponse.json(completedSession)
      )
    );
  });

  // ---------------------------------------------------------------------------
  // Loading and display
  // ---------------------------------------------------------------------------

  it('renders page after session loads', async () => {
    renderFormDashboard();

    // Session loads from localStorage → then forms load
    await waitFor(() => {
      expect(screen.getByText('Your Court Forms')).toBeInTheDocument();
    });
  });

  it('renders page title and UPL banner after loading', async () => {
    renderFormDashboard();

    await waitFor(() => {
      expect(screen.getByText('Your Court Forms')).toBeInTheDocument();
    });

    // UPL banner should be visible
    expect(screen.getByText('Legal Information Notice')).toBeInTheDocument();
  });

  it('renders form cards after loading', async () => {
    renderFormDashboard();

    await waitFor(() => {
      expect(screen.getByText('Form 101 - Voluntary Petition')).toBeInTheDocument();
    });
  });

  it('shows progress bar', async () => {
    renderFormDashboard();

    await waitFor(() => {
      expect(screen.getByRole('progressbar')).toBeInTheDocument();
    });
  });

  // ---------------------------------------------------------------------------
  // Empty session state
  // ---------------------------------------------------------------------------

  it('shows empty message when no session', async () => {
    localStorage.removeItem('current_session_id');

    render(
      <MemoryRouter>
        <IntakeProvider>
          <FormDashboard />
        </IntakeProvider>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText(/no active intake session/i)).toBeInTheDocument();
    });
  });

  // ---------------------------------------------------------------------------
  // An unfinished intake (forms step 2 §5.3)
  // ---------------------------------------------------------------------------

  it('asks the filer to finish their intake, with a link back, until it is complete', async () => {
    server.use(
      http.get('http://localhost:8000/api/intake/sessions/:id/', () =>
        HttpResponse.json({ ...completedSession, status: 'in_progress', completed_at: null })
      )
    );

    renderFormDashboard();

    await screen.findByText('Form 101 - Voluntary Petition');
    expect(screen.getByRole('link', { name: 'Finish your intake' })).toHaveAttribute(
      'href',
      '/intake'
    );
  });

  it('does not ask a filer whose intake is complete to finish it', async () => {
    renderFormDashboard();

    await screen.findByText('Form 101 - Voluntary Petition');
    expect(screen.queryByRole('link', { name: 'Finish your intake' })).not.toBeInTheDocument();
  });

  // ---------------------------------------------------------------------------
  // Error handling
  // ---------------------------------------------------------------------------

  it('shows error message when form loading fails', async () => {
    server.use(
      http.get('http://localhost:8000/api/forms/', () =>
        HttpResponse.json({ message: 'Server error' }, { status: 400 })
      )
    );

    renderFormDashboard();

    // The one sentence the app uses when the forms list can't load (W-6)
    await waitFor(() => {
      expect(screen.getByText('Unable to load your forms. Please try again.')).toBeInTheDocument();
    });

    // Retry button should be present
    expect(screen.getByRole('button', { name: /try again/i })).toBeInTheDocument();
  });

  // ---------------------------------------------------------------------------
  // What is still missing (forms step 4a)
  // ---------------------------------------------------------------------------

  describe('the gap notice', () => {
    function gapsAre(gaps: unknown[]) {
      server.use(
        http.get('http://localhost:8000/api/intake/sessions/:id/gaps/', () =>
          HttpResponse.json({ gaps })
        )
      );
    }

    it('names each missing answer above Generate All', async () => {
      gapsAre([
        { message: 'Enter your income by source.', step: 'income_info', kind: 'gate', forms: [] },
      ]);
      renderFormDashboard();

      const heading = await screen.findByText(DASHBOARD_GATES_ONE);
      expect(screen.getByText('Enter your income by source.')).toBeInTheDocument();
      expect(screen.getByRole('link', { name: 'Go to Income' })).toHaveAttribute(
        'href',
        '/intake?step=income_info'
      );
      const generateAll = screen.getByRole('button', { name: /generate all/i });
      expect(
        heading.compareDocumentPosition(generateAll) & Node.DOCUMENT_POSITION_FOLLOWING
      ).toBeTruthy();
    });

    // The notice is the packet's: it sits with the count, under the progress bar and above the button
    it('sits between the progress bar and Generate All', async () => {
      gapsAre([
        { message: 'Enter your income by source.', step: 'income_info', kind: 'gate', forms: [] },
      ]);
      renderFormDashboard();

      const heading = await screen.findByText(DASHBOARD_GATES_ONE);
      const progress = screen.getByRole('progressbar');
      const generateAll = screen.getByRole('button', { name: /generate all/i });
      expect(
        progress.compareDocumentPosition(heading) & Node.DOCUMENT_POSITION_FOLLOWING
      ).toBeTruthy();
      expect(
        heading.compareDocumentPosition(generateAll) & Node.DOCUMENT_POSITION_FOLLOWING
      ).toBeTruthy();
    });

    // The gap read can answer after the packet does; the region must already be on the page
    it('keeps its status region on the page before the gaps arrive', async () => {
      server.use(
        http.get('http://localhost:8000/api/intake/sessions/:id/gaps/', async () => {
          await delay(150);
          return HttpResponse.json({
            gaps: [
              {
                message: 'Enter your income by source.',
                step: 'income_info',
                kind: 'gate',
                forms: [],
              },
            ],
          });
        })
      );
      const { container } = renderFormDashboard();

      await screen.findByText('Form 101 - Voluntary Petition');
      const region = container.querySelector('.form-dashboard-gaps');
      expect(region).toBeEmptyDOMElement();

      await screen.findByText('Enter your income by source.');
      expect(container.querySelector('.form-dashboard-gaps')).toBe(region);
    });

    it('shows no gap notice when nothing is missing', async () => {
      gapsAre([]);
      renderFormDashboard();

      await screen.findByText('Form 101 - Voluntary Petition');
      expect(screen.queryByText(/still missing/)).not.toBeInTheDocument();
      expect(screen.queryByText(/blank on your forms/)).not.toBeInTheDocument();
    });

    // A detail repeats on the card of each form it concerns, so the filer sees it where it prints
    const DISTRICT = 'Choose why you are filing in this district.';

    it("a Form 101 detail shows on Form 101's card and on no other", async () => {
      gapsAre([{ message: DISTRICT, step: 'debtor_info', kind: 'detail', forms: ['form_101'] }]);
      renderFormDashboard();

      const card101 = await screen.findByRole('article', { name: 'Form 101 - Voluntary Petition' });
      expect(await within(card101).findByText(DISTRICT)).toBeInTheDocument();
      expect(within(card101).getByRole('link', { name: 'Go to Your Information' })).toHaveAttribute(
        'href',
        '/intake?step=debtor_info'
      );
      const card121 = screen.getByRole('article', { name: 'Form 121 - SSN Statement' });
      expect(within(card121).queryByText(DISTRICT)).not.toBeInTheDocument();
      // Once on the card, once in the notice
      expect(screen.getAllByText(DISTRICT)).toHaveLength(2);
    });

    it('an ITIN detail shows on Forms 101 and 121', async () => {
      const itin = 'Enter your ITIN.';
      gapsAre([
        { message: itin, step: 'debtor_info', kind: 'detail', forms: ['form_101', 'form_121'] },
      ]);
      renderFormDashboard();

      const card101 = await screen.findByRole('article', { name: 'Form 101 - Voluntary Petition' });
      const card121 = screen.getByRole('article', { name: 'Form 121 - SSN Statement' });
      expect(await within(card101).findByText(itin)).toBeInTheDocument();
      expect(within(card121).getByText(itin)).toBeInTheDocument();
      expect(screen.getAllByText(itin)).toHaveLength(3);
    });

    // FR-MINORS M18: Form 107 is asked on two steps, so its card carries each step's detail with
    // a link to that step, and neither detail shows on another form's card
    it('a step 10 and a step 11 detail both show on Form 107’s card, each with its own link', async () => {
      gapsAre([
        {
          message: AFFAIRS_DETAIL_L2_NONE,
          step: 'last_few_years_1',
          kind: 'detail',
          forms: ['form_107'],
        },
        {
          message: AFFAIRS_DETAIL_L13_NONE,
          step: 'last_few_years_2',
          kind: 'detail',
          forms: ['form_107'],
        },
      ]);
      renderFormDashboard();

      const card107 = await screen.findByRole('article', { name: 'Form 107 - Financial Affairs' });
      expect(await within(card107).findByText(AFFAIRS_DETAIL_L2_NONE)).toBeInTheDocument();
      expect(within(card107).getByText(AFFAIRS_DETAIL_L13_NONE)).toBeInTheDocument();
      expect(
        within(card107).getByRole('link', { name: 'Go to The last few years, part 1' })
      ).toHaveAttribute('href', '/intake?step=last_few_years_1');
      expect(
        within(card107).getByRole('link', { name: 'Go to The last few years, part 2' })
      ).toHaveAttribute('href', '/intake?step=last_few_years_2');
      const card101 = screen.getByRole('article', { name: 'Form 101 - Voluntary Petition' });
      expect(within(card101).queryByText(AFFAIRS_DETAIL_L13_NONE)).not.toBeInTheDocument();
      // Each once on the card and once in the notice
      expect(screen.getAllByText(AFFAIRS_DETAIL_L2_NONE)).toHaveLength(2);
      expect(screen.getAllByText(AFFAIRS_DETAIL_L13_NONE)).toHaveLength(2);
    });

    // 4i-i: the paid preparer's name prints on Form 101, Form 106Dec and Form 107, so its blank
    // detail shows on each of those cards and on no other
    it('the_blank_preparer_name_shows_on_the_101_106dec_and_107_cards', async () => {
      gapsAre([
        {
          message: REVIEW_DETAIL_PREPARER_NAME,
          step: 'review',
          kind: 'detail',
          forms: ['form_101', 'form_106dec', 'form_107'],
        },
      ]);
      renderFormDashboard();

      const labels = [
        'Form 101 - Voluntary Petition',
        'Form 106Dec - Declaration',
        'Form 107 - Financial Affairs',
      ];
      for (const label of labels) {
        const card = await screen.findByRole('article', { name: label });
        expect(await within(card).findByText(REVIEW_DETAIL_PREPARER_NAME)).toBeInTheDocument();
      }
      for (const card of screen.getAllByRole('article')) {
        const name = card.getAttribute('aria-label') ?? '';
        if (!labels.includes(name)) {
          expect(within(card).queryByText(REVIEW_DETAIL_PREPARER_NAME)).not.toBeInTheDocument();
        }
      }
      // Once on each of the three cards and once in the notice
      expect(screen.getAllByText(REVIEW_DETAIL_PREPARER_NAME)).toHaveLength(4);
    });

    it('a gate shows in the notice and on no card', async () => {
      gapsAre([
        { message: 'Enter your income by source.', step: 'income_info', kind: 'gate', forms: [] },
      ]);
      renderFormDashboard();

      await screen.findByText('Enter your income by source.');
      for (const card of screen.getAllByRole('article')) {
        expect(within(card).queryByText('Enter your income by source.')).not.toBeInTheDocument();
      }
      expect(screen.getAllByText('Enter your income by source.')).toHaveLength(1);
    });

    // A gate that names a form still stays off its card: only a detail repeats there
    it('a gate that names Form 101 shows in the notice and on no card', async () => {
      gapsAre([
        {
          message: 'Enter your income by source.',
          step: 'income_info',
          kind: 'gate',
          forms: ['form_101'],
        },
      ]);
      renderFormDashboard();

      await screen.findByText('Enter your income by source.');
      for (const card of screen.getAllByRole('article')) {
        expect(within(card).queryByText('Enter your income by source.')).not.toBeInTheDocument();
      }
      expect(screen.getAllByText('Enter your income by source.')).toHaveLength(1);
    });

    // A filed form prints what was filed (DIG-155): no answer given now changes it
    it('a filed Form 101 shows no detail line', async () => {
      server.use(
        http.get('http://localhost:8000/api/forms/', () =>
          HttpResponse.json([
            {
              id: 1,
              session: 1,
              form_type: 'form_101',
              form_type_display: 'Form 101',
              status: 'filed',
              status_display: 'Filed',
              pdf_file_path: null,
              generated_by: 1,
              generated_at: '2026-01-20T10:00:00Z',
              updated_at: '2026-01-20T10:00:00Z',
            },
          ])
        )
      );
      gapsAre([{ message: DISTRICT, step: 'debtor_info', kind: 'detail', forms: ['form_101'] }]);
      renderFormDashboard();

      const card101 = await screen.findByRole('article', { name: 'Form 101 - Voluntary Petition' });
      await screen.findByText(DISTRICT);
      expect(within(card101).queryByText(DISTRICT)).not.toBeInTheDocument();
    });

    it('a failed gaps check shows no notice and the forms still load', async () => {
      const logged = vi.spyOn(console, 'error').mockImplementation(() => {});
      try {
        server.use(
          http.get('http://localhost:8000/api/intake/sessions/:id/gaps/', () =>
            HttpResponse.json({ error: 'Server error' }, { status: 500 })
          )
        );
        renderFormDashboard();

        await screen.findByText('Form 101 - Voluntary Petition');
        // apiFetch retries a 5xx three times, backing off 0.5 + 1 + 2 s, before the read fails
        await waitFor(() => expect(logged).toHaveBeenCalledTimes(1), { timeout: 6000 });
        expect(screen.queryByText(/still missing/)).not.toBeInTheDocument();
        expect(
          screen.getByRole('article', { name: 'Form 121 - SSN Statement' })
        ).toBeInTheDocument();
      } finally {
        logged.mockRestore();
      }
    }, 10000);
  });

  // ---------------------------------------------------------------------------
  // Generate All
  // ---------------------------------------------------------------------------

  // Form 101A is in the packet of a renter with an eviction judgment only (4b2-R11: the default
  // packet stays the 15 forms, so these tests give their own)
  describe('Form 101A on the dashboard', () => {
    const CARD_101A = 'Form 101A - Eviction Judgment Statement';

    function withForm101A(gaps: unknown[] = []) {
      server.use(
        http.get('http://localhost:8000/api/forms/packet/', () =>
          HttpResponse.json({ session: 1, form_types: ['form_101', 'form_101a', 'form_121'] })
        ),
        http.get('http://localhost:8000/api/intake/sessions/:id/gaps/', () =>
          HttpResponse.json({ gaps })
        )
      );
    }

    const landlordGap = {
      message: PETITION_DETAIL_LANDLORD,
      step: 'contracts',
      kind: 'detail',
      forms: ['form_101a'],
    };

    it('the landlord detail shows on Form 101A’s card and on no other', async () => {
      withForm101A([landlordGap]);
      renderFormDashboard();

      const card101a = await screen.findByRole('article', { name: CARD_101A });
      expect(await within(card101a).findByText(PETITION_DETAIL_LANDLORD)).toBeInTheDocument();
      expect(
        within(card101a).getByRole('link', { name: 'Go to Contracts & Leases' })
      ).toHaveAttribute('href', '/intake?step=contracts');
      for (const name of ['Form 101 - Voluntary Petition', 'Form 121 - SSN Statement']) {
        const other = screen.getByRole('article', { name });
        expect(within(other).queryByText(PETITION_DETAIL_LANDLORD)).not.toBeInTheDocument();
      }
      // Once on the card, once in the notice
      expect(screen.getAllByText(PETITION_DETAIL_LANDLORD)).toHaveLength(2);
    });

    // The refusal is the same sentence: one sentence twice on one card reads as two problems
    it('a card refused in the detail’s own words shows the sentence once', async () => {
      withForm101A([landlordGap]);
      server.use(
        http.post('http://localhost:8000/api/forms/generate/', () =>
          HttpResponse.json(
            { form_type: 'form_101a', error: PETITION_DETAIL_LANDLORD, step: 'contracts' },
            { status: 422 }
          )
        )
      );
      renderFormDashboard();

      const card = await screen.findByRole('article', { name: CARD_101A });
      // The detail is on the card before any refusal, so a pass after the 422 means it was skipped
      expect(within(card).getAllByText(PETITION_DETAIL_LANDLORD)).toHaveLength(1);
      await userEvent.click(within(card).getByRole('button', { name: 'Generate' }));
      await userEvent.click(screen.getByRole('checkbox'));
      await userEvent.click(screen.getByRole('button', { name: /continue/i }));

      // A pending card's one way forward is its button, which the refusal brings: it can't pass
      // before the 422 lands
      expect(
        await within(card).findByRole('button', { name: /Contracts & Leases/ })
      ).toBeInTheDocument();
      expect(within(card).getAllByText(PETITION_DETAIL_LANDLORD)).toHaveLength(1);
      expect(within(card).getAllByRole('button', { name: /Contracts & Leases/ })).toHaveLength(1);
      expect(within(card).queryByRole('link')).not.toBeInTheDocument();
    });

    // Generate All clears every card's own refusal and lists its refusals apart, so the card has
    // none to match: it skips a detail equal to its own form's Generate All error (FR-W1)
    it('after Generate All refuses Form 101A for the missing landlord, the sentence shows twice, not three times', async () => {
      withForm101A([landlordGap]);
      server.use(
        http.post('http://localhost:8000/api/forms/generate_all/', () =>
          HttpResponse.json({
            generated: [],
            errors: [
              { form_type: 'form_101a', error: PETITION_DETAIL_LANDLORD, step: 'contracts' },
            ],
            total_generated: 0,
            total_errors: 1,
          })
        )
      );
      renderFormDashboard();

      const card = await screen.findByRole('article', { name: CARD_101A });
      // Before Generate All: once on the card and once in the notice
      expect(screen.getAllByText(PETITION_DETAIL_LANDLORD)).toHaveLength(2);
      await userEvent.click(await screen.findByRole('button', { name: /generate all/i }));
      await userEvent.click(screen.getByRole('checkbox'));
      await userEvent.click(screen.getByRole('button', { name: /continue/i }));

      const alert = await screen.findByRole('alert');
      expect(alert).toHaveTextContent(PETITION_DETAIL_LANDLORD);
      // The alert and the notice say it; the card says nothing more
      expect(within(card).queryByText(PETITION_DETAIL_LANDLORD)).not.toBeInTheDocument();
      expect(screen.getAllByText(PETITION_DETAIL_LANDLORD, { exact: false })).toHaveLength(2);
    });

    it('a pending Form 101A card’s Answer Questions goes to Contracts & Leases', async () => {
      withForm101A();
      localStorage.setItem('current_session_id', '1');
      render(
        <MemoryRouter>
          <IntakeProvider>
            <FormDashboard />
            <WhereNow />
          </IntakeProvider>
        </MemoryRouter>
      );

      const card = await screen.findByRole('article', { name: CARD_101A });
      await userEvent.click(within(card).getByRole('button', { name: 'Answer Questions' }));

      expect(screen.getByTestId('where-now')).toHaveTextContent('/intake?step=contracts');
    });
  });

  // Form 108 is in the packet of a filer with a secured debt or a personal property lease only
  // (4e), so the default packet stays the 15 forms and this test gives its own
  describe('Form 108 on the dashboard', () => {
    const CARD_108 = 'Form 108 - Statement of Intention';

    // Form 108's questions are on Your Plans: a refusal that names no step falls back to it (4e-R13)
    it('sends a refused Form 108 card’s Answer Questions to Your Plans', async () => {
      server.use(
        http.get('http://localhost:8000/api/forms/packet/', () =>
          HttpResponse.json({ session: 1, form_types: ['form_101', 'form_108', 'form_121'] })
        ),
        http.post('http://localhost:8000/api/forms/generate/', () =>
          HttpResponse.json(
            { form_type: 'form_108', error: 'Demo refusal with no step.' },
            { status: 422 }
          )
        )
      );
      localStorage.setItem('current_session_id', '1');
      render(
        <MemoryRouter>
          <IntakeProvider>
            <FormDashboard />
            <WhereNow />
          </IntakeProvider>
        </MemoryRouter>
      );

      const card = await screen.findByRole('article', { name: CARD_108 });
      await userEvent.click(within(card).getByRole('button', { name: 'Generate' }));
      await userEvent.click(screen.getByRole('checkbox'));
      await userEvent.click(screen.getByRole('button', { name: /continue/i }));
      expect(await within(card).findByText('Demo refusal with no step.')).toBeInTheDocument();
      await userEvent.click(within(card).getByRole('button', { name: 'Answer Questions' }));

      expect(screen.getByTestId('where-now')).toHaveTextContent('/intake?step=plans');
    });
  });

  // Form 107's questions are on steps 10 and 11 (R-33), so its pending card's one way forward is
  // the wizard's first step of the two
  it('Form 107’s pending card answers at step 10', async () => {
    localStorage.setItem('current_session_id', '1');
    render(
      <MemoryRouter>
        <IntakeProvider>
          <FormDashboard />
          <WhereNow />
        </IntakeProvider>
      </MemoryRouter>
    );

    const card = await screen.findByRole('article', { name: 'Form 107 - Financial Affairs' });
    await userEvent.click(within(card).getByRole('button', { name: 'Answer Questions' }));

    expect(screen.getByTestId('where-now')).toHaveTextContent('/intake?step=last_few_years_1');
  });

  // Form 103A is in the packet of a filer paying in installments only (4h); its schedule is asked
  // on the Filing fee step (R-27)
  describe('Form 103A on the dashboard', () => {
    // The card is named by its label (R-28)
    const card103A = () => FORM_TYPE_METADATA.form_103a.label;

    function packetWith103A() {
      server.use(
        http.get('http://localhost:8000/api/forms/packet/', () =>
          HttpResponse.json({ session: 1, form_types: ['form_101', 'form_103a', 'form_121'] })
        )
      );
    }

    /** Opens Generate All, or one card's Generate, and confirms it through the UPL notice */
    async function confirmed(button: HTMLElement) {
      await userEvent.click(button);
      await userEvent.click(screen.getByRole('checkbox'));
      await userEvent.click(screen.getByRole('button', { name: /continue/i }));
    }

    it("Form 103A's pending card answers on the Filing fee step", async () => {
      packetWith103A();
      localStorage.setItem('current_session_id', '1');
      render(
        <MemoryRouter>
          <IntakeProvider>
            <FormDashboard />
            <WhereNow />
          </IntakeProvider>
        </MemoryRouter>
      );

      const card = await screen.findByRole('article', { name: card103A() });
      await userEvent.click(within(card).getByRole('button', { name: 'Answer Questions' }));

      expect(screen.getByTestId('where-now')).toHaveTextContent('/intake?step=filing_fee');
    });

    it("labels Form 103A's card in the owner's approved words", () => {
      // OC §1.4, approved as written (H9): the form's own title, and DigniFi's twin of 103B's
      expect(FORM_TYPE_METADATA.form_103a.label).toBe(
        'Form 103A - Application for Individuals to Pay the Filing Fee in Installments'
      );
      expect(FORM_TYPE_METADATA.form_103a.description).toBe(
        'Request to pay the filing fee in installments'
      );
    });

    // Generate All lists its refusals above the cards and clears every card's own; a refusal sits
    // inside a card when that card's Generate is refused (R2-6)
    it("shows Form 103A's refusal on its card with the filing-fee link, and the no-fee refusal with none", async () => {
      const STALE = { form_type: 'form_103a', error: 'The date for payment 2 is before today.' };
      const GO_TO = 'Go to Filing fee';
      packetWith103A();
      server.use(
        http.post('http://localhost:8000/api/forms/generate_all/', () =>
          HttpResponse.json({
            generated: [],
            errors: [{ ...STALE, step: 'filing_fee' }],
            total_generated: 0,
            total_errors: 1,
          })
        )
      );
      const listed = renderFormDashboard();
      await confirmed(await screen.findByRole('button', { name: /generate all/i }));
      const entry = within(await screen.findByRole('alert')).getByRole('listitem');
      expect(entry).toHaveTextContent(`${card103A()}: ${STALE.error}`);
      expect(within(entry).getByRole('link', { name: GO_TO })).toHaveAttribute(
        'href',
        '/intake?step=filing_fee'
      );
      listed.unmount();

      const refuseGenerate = (body: Record<string, string>) =>
        server.use(
          http.post('http://localhost:8000/api/forms/generate/', () =>
            HttpResponse.json(body, { status: 422 })
          )
        );
      packetWith103A();
      refuseGenerate({ ...STALE, step: 'filing_fee' });
      const stale = renderFormDashboard();
      const card = await screen.findByRole('article', { name: card103A() });
      await confirmed(within(card).getByRole('button', { name: 'Generate' }));
      expect(await within(card).findByText(STALE.error)).toBeInTheDocument();
      expect(within(card).getByRole('button', { name: GO_TO })).toBeInTheDocument();
      stale.unmount();

      // No fee row in force names no fix the filer can make
      packetWith103A();
      refuseGenerate({ form_type: 'form_103a', error: FEE_NO_FEE });
      renderFormDashboard();
      const noFee = await screen.findByRole('article', { name: card103A() });
      await confirmed(within(noFee).getByRole('button', { name: 'Generate' }));
      expect(await within(noFee).findByText(FEE_NO_FEE)).toBeInTheDocument();
      expect(within(noFee).queryByRole('button', { name: GO_TO })).not.toBeInTheDocument();
      expect(within(noFee).queryByRole('link', { name: GO_TO })).not.toBeInTheDocument();
    }, 15000);
  });

  describe('the median table notice', () => {
    const aprilTable = {
      name: 'Census median income',
      effective_date: '2026-04-01',
      valid_through: '2026-10-31',
      source_url: 'https://www.justice.gov/ust/eo/bapcpa/20260401/bci_data/median_income_table.htm',
    };

    function packetWith(tables: unknown[]) {
      server.use(
        http.get('http://localhost:8000/api/forms/packet/', () =>
          HttpResponse.json({ session: 1, form_types: ['form_101', 'form_121'], tables })
        )
      );
    }

    it('tells the filer which figures the forms use and when to download again', async () => {
      packetWith([aprilTable]);
      renderFormDashboard();

      expect(
        await screen.findByText(
          'These forms use the median income figures the U.S. Trustee applies to cases filed on or after April 1, 2026. New figures are expected after October 31, 2026. If you file after that date, download your forms again.'
        )
      ).toBeInTheDocument();
    });

    it('says only what applies today when no newer figures are expected', async () => {
      packetWith([{ ...aprilTable, valid_through: null }]);
      renderFormDashboard();

      expect(
        await screen.findByText(
          'These forms use the median income figures the U.S. Trustee applies to cases filed on or after April 1, 2026.'
        )
      ).toBeInTheDocument();
      expect(screen.queryByText(/New figures are expected/)).not.toBeInTheDocument();
    });

    it('shows no notice when the forms used no dated table', async () => {
      packetWith([]);
      renderFormDashboard();

      await screen.findByText('Form 121 - SSN Statement');
      expect(screen.queryByText(/median income figures/)).not.toBeInTheDocument();
    });

    it('names the day the table starts, not the day before, for a filer west of UTC', async () => {
      // new Date('2026-04-01') is UTC midnight: March 31 in Chicago
      const savedTz = process.env.TZ;
      process.env.TZ = 'America/Chicago';
      try {
        packetWith([aprilTable]);
        renderFormDashboard();

        expect(await screen.findByText(/on or after April 1, 2026\./)).toBeInTheDocument();
        expect(screen.queryByText(/March 31/)).not.toBeInTheDocument();
        expect(screen.getByText(/after October 31, 2026\./)).toBeInTheDocument();
      } finally {
        if (savedTz === undefined) delete process.env.TZ;
        else process.env.TZ = savedTz;
      }
    });
  });

  describe('the income window notice', () => {
    const NOW = { start: '2026-05-01', end: '2026-10-31' };
    const MOVED =
      'Your income figures are your monthly average for April 1, 2026 through September 30, 2026. If you file now, the six months are May 1, 2026 through October 31, 2026. Check your income on the Income step.';

    function packetWith(incomePeriod?: unknown) {
      server.use(
        http.get('http://localhost:8000/api/forms/packet/', () =>
          HttpResponse.json({
            session: 1,
            form_types: ['form_101', 'form_121'],
            tables: [],
            ...(incomePeriod === undefined ? {} : { income_period: incomePeriod }),
          })
        )
      );
    }

    it('says when the six months have moved, in words, and links to the Income step', async () => {
      packetWith({ answered_for: { start: '2026-04-01', end: '2026-09-30' }, now: NOW });
      renderFormDashboard();

      expect(await screen.findByText(MOVED)).toBeInTheDocument();
      expect(screen.getByRole('link', { name: 'Go to Income' })).toHaveAttribute(
        'href',
        '/intake?step=income_info'
      );
    });

    it('shows no notice when the window has not moved', async () => {
      packetWith({ answered_for: NOW, now: NOW });
      renderFormDashboard();

      await screen.findByText('Form 121 - SSN Statement');
      expect(screen.queryByText(/monthly average for/)).not.toBeInTheDocument();
    });

    it('asks the filer to check a window never confirmed', async () => {
      packetWith({ answered_for: null, now: NOW });
      renderFormDashboard();

      expect(
        await screen.findByText(
          'Check that your income figures are your monthly average for May 1, 2026 through October 31, 2026.'
        )
      ).toBeInTheDocument();
    });

    it('shows no notice for a reply that carries no window', async () => {
      packetWith();
      renderFormDashboard();

      await screen.findByText('Form 121 - SSN Statement');
      expect(screen.queryByText(/monthly average for/)).not.toBeInTheDocument();
    });

    it('shows the refusal and not the notice when the packet is refused', async () => {
      server.use(
        http.get('http://localhost:8000/api/forms/packet/', () =>
          HttpResponse.json(
            { error: 'Enter your income by source on the Income step.', step: 'income_info' },
            { status: 422 }
          )
        )
      );
      renderFormDashboard();

      expect(
        await screen.findByText('Enter your income by source on the Income step.')
      ).toBeInTheDocument();
      expect(screen.queryByText(/monthly average for/)).not.toBeInTheDocument();
    });
  });

  describe('how the filer will pay the fee', () => {
    // Form 101 line 8's words, typed out (the field index's option_text for Check Box7)
    const PAY_IN_FULL = 'I will pay the entire fee when I file my petition.';
    const INSTALLMENTS = 'I need to pay the fee in installments.';
    const WAIVER = 'I request that my fee be waived';

    function packetWith(paymentChoice?: unknown) {
      server.use(
        http.get('http://localhost:8000/api/forms/packet/', () =>
          HttpResponse.json({
            session: 1,
            form_types: ['form_101', 'form_121'],
            tables: [],
            ...(paymentChoice === undefined ? {} : { payment_choice: paymentChoice }),
          })
        )
      );
    }

    async function answerBlock() {
      return screen.findByRole('region', { name: 'How you will pay the fee' });
    }

    it('shows the filer’s line 8 answer in the form’s words, with a link to change it', async () => {
      packetWith('pay_in_full');
      renderFormDashboard();

      const block = await answerBlock();
      expect(within(block).getByText(PAY_IN_FULL)).toBeInTheDocument();
      expect(
        within(block).getByRole('link', { name: 'Change how you will pay the fee' })
      ).toHaveAttribute('href', '/intake?step=filing_fee');
      expect(within(block).queryByRole('link', { name: /^Choose/ })).not.toBeInTheDocument();
    });

    it('asks a filer who has not answered line 8 to choose, and shows no answer', async () => {
      packetWith(null);
      renderFormDashboard();

      const block = await answerBlock();
      expect(
        within(block).getByRole('link', { name: 'Choose how you will pay the fee' })
      ).toHaveAttribute('href', '/intake?step=filing_fee');
      expect(within(block).queryByRole('link', { name: /^Change/ })).not.toBeInTheDocument();
      for (const words of [PAY_IN_FULL, INSTALLMENTS, WAIVER]) {
        expect(within(block).queryByText(words)).not.toBeInTheDocument();
      }
    });

    // H8: Form 101 line 8's own sentence, right after the answer it follows, replaces the notice
    it("under installments shows Form 101 line 8's own sentence", async () => {
      packetWith('installments');
      renderFormDashboard();

      const block = await answerBlock();
      const answer = within(block).getByText(INSTALLMENTS);
      const attach = within(block).getByText(LINE_8_INSTALLMENTS_ATTACH);
      expect(
        answer.compareDocumentPosition(attach) & Node.DOCUMENT_POSITION_FOLLOWING
      ).toBeTruthy();
      expect(within(block).queryByRole('link', { name: /Form 103A/ })).not.toBeInTheDocument();
      expect(
        within(block).getByRole('link', { name: 'Change how you will pay the fee' })
      ).toHaveAttribute('href', '/intake?step=filing_fee');
    });

    it.each([
      ['waiver', WAIVER],
      ['pay_in_full', PAY_IN_FULL],
    ])('shows no Form 103A notice for the answer %s', async (choice, words) => {
      packetWith(choice);
      renderFormDashboard();

      const block = await answerBlock();
      expect(within(block).getByText(words)).toBeInTheDocument();
      expect(screen.queryByText(/Form 103A/)).not.toBeInTheDocument();
    });

    // Guard (ruling R29): passes before the change; it keeps a block from showing beside a refusal
    it('shows no answer, and no link to choose, when the packet is refused', async () => {
      server.use(
        http.get('http://localhost:8000/api/forms/packet/', () =>
          HttpResponse.json(
            { error: 'Enter your income by source on the Income step.', step: 'income_info' },
            { status: 422 }
          )
        )
      );
      renderFormDashboard();

      await screen.findByText('Enter your income by source on the Income step.');
      expect(
        screen.queryByRole('region', { name: 'How you will pay the fee' })
      ).not.toBeInTheDocument();
      expect(
        screen.queryByRole('link', { name: /how you will pay the fee/ })
      ).not.toBeInTheDocument();
    });

    it('shows the answer the packet holds after Generate All reloads it', async () => {
      // The filer changed line 8 on the Filing fee step in another tab; Generate All reloads the packet
      let calls = 0;
      server.use(
        http.get('http://localhost:8000/api/forms/packet/', () => {
          calls += 1;
          return HttpResponse.json({
            session: 1,
            form_types: calls === 1 ? ['form_101', 'form_103b'] : ['form_101', 'form_121'],
            tables: [],
            payment_choice: calls === 1 ? 'waiver' : 'installments',
          });
        })
      );
      renderFormDashboard();
      expect(within(await answerBlock()).getByText(WAIVER)).toBeInTheDocument();

      await userEvent.click(await screen.findByRole('button', { name: /generate all/i }));
      await userEvent.click(screen.getByRole('checkbox'));
      await userEvent.click(screen.getByRole('button', { name: /continue/i }));

      expect(await within(await answerBlock()).findByText(INSTALLMENTS)).toBeInTheDocument();
      expect(screen.queryByText(WAIVER)).not.toBeInTheDocument();
    });
  });

  it('offers only the forms in the filer’s packet', async () => {
    // A stored form that no longer applies (122A-2 after income dropped) is neither shown nor counted
    server.use(
      http.get('http://localhost:8000/api/forms/packet/', () =>
        HttpResponse.json({ session: 1, form_types: ['form_101', 'form_121'] })
      ),
      http.get('http://localhost:8000/api/forms/', () =>
        HttpResponse.json([
          { id: 1, session: 1, form_type: 'form_101', status: 'generated' },
          { id: 2, session: 1, form_type: 'form_122a2', status: 'generated' },
        ])
      )
    );

    renderFormDashboard();

    await waitFor(() => {
      expect(screen.getByRole('button', { name: /generate all 2 forms/i })).toBeInTheDocument();
    });
    expect(screen.getByText('1 of 2 generated')).toBeInTheDocument();
    expect(screen.getByText('Form 121 - SSN Statement')).toBeInTheDocument();
    expect(screen.queryByText('Form 103B - Fee Waiver Application')).not.toBeInTheDocument();
    expect(screen.queryByText('Form 122A-2 - Means Test Expenses')).not.toBeInTheDocument();
  });

  it('a packet holding Form 101A shows its card under its label', async () => {
    // A renter with an eviction judgment: Form 101A follows Form 101 (4b2). The packet is this
    // test's own literal list, since the shared mockPacket stays the 15 forms every filer gets.
    server.use(
      http.get('http://localhost:8000/api/forms/packet/', () =>
        HttpResponse.json({
          session: 1,
          form_types: [
            'form_101',
            'form_101a',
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
          ],
        })
      ),
      http.get('http://localhost:8000/api/forms/', () => HttpResponse.json([]))
    );

    renderFormDashboard();

    expect(await screen.findByText('Form 101A - Eviction Judgment Statement')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /generate all 16 forms/i })).toBeInTheDocument();
  });

  it('keeps showing a filed form after it leaves the packet, and says so', async () => {
    // 122A-2 was filed, then income dropped below the median (forms step 2 §5.6, DIG-155)
    server.use(
      http.get('http://localhost:8000/api/forms/packet/', () =>
        HttpResponse.json({ session: 1, form_types: ['form_101', 'form_121'] })
      ),
      http.get('http://localhost:8000/api/forms/', () =>
        HttpResponse.json([
          { id: 1, session: 1, form_type: 'form_101', status: 'generated' },
          { id: 2, session: 1, form_type: 'form_121', status: 'filed' },
          { id: 3, session: 1, form_type: 'form_122a2', status: 'filed' },
          { id: 4, session: 1, form_type: 'form_103b', status: 'generated' },
        ])
      )
    );

    renderFormDashboard();
    await screen.findByText('Form 101 - Voluntary Petition');

    // Only the filed form outside the packet carries the note; filed 121 is in the packet
    const notes = screen.queryAllByText('Filed, no longer in your current packet');
    expect(notes).toHaveLength(1);
    const leftPacket = notes[0].closest('article') as HTMLElement;
    expect(leftPacket).toHaveAttribute('aria-label', 'Form 122A-2 - Means Test Expenses');
    expect(within(leftPacket).getByRole('button', { name: /download/i })).toBeInTheDocument();
    // A form that left the packet without being filed is neither shown nor counted
    expect(screen.queryByText('Form 103B - Fee Waiver Application')).not.toBeInTheDocument();
    expect(screen.getByText(/^2 of 2 generated/)).toBeInTheDocument();
  });

  // FR-1 (a), owner H14: a form Generate All refuses keeps the saved row it already had, as a
  // refused Generate or a reload does, so its card keeps Download and Mark as Filed
  describe('a form Generate All refuses', () => {
    const CARD_103A =
      'Form 103A - Application for Individuals to Pay the Filing Fee in Installments';
    const REFUSAL = 'The date for payment 2 is before today.';
    const PACKET = ['form_101', 'form_103a', 'form_121'];

    function packetAnd(
      rows: unknown[],
      generated: unknown[] = [],
      errors: unknown[] = [{ form_type: 'form_103a', error: REFUSAL, step: 'filing_fee' }]
    ) {
      server.use(
        http.get('http://localhost:8000/api/forms/packet/', () =>
          HttpResponse.json({ session: 1, form_types: PACKET })
        ),
        http.get('http://localhost:8000/api/forms/', () => HttpResponse.json(rows)),
        http.post('http://localhost:8000/api/forms/generate_all/', () =>
          HttpResponse.json({
            generated,
            errors,
            total_generated: generated.length,
            total_errors: errors.length,
          })
        )
      );
    }

    async function pressGenerateAll() {
      await userEvent.click(await screen.findByRole('button', { name: /generate all/i }));
      await userEvent.click(screen.getByRole('checkbox'));
      await userEvent.click(screen.getByRole('button', { name: /continue/i }));
    }

    const unfiled = (id: number, form_type: string) => ({
      id,
      session: 1,
      form_type,
      status: 'generated',
    });

    it('keeps the row it already had, with Download and Mark as Filed', async () => {
      packetAnd([unfiled(1, 'form_101'), unfiled(2, 'form_103a')], [unfiled(1, 'form_101')]);
      renderFormDashboard();
      const card = await screen.findByRole('article', { name: CARD_103A });
      expect(within(card).getByRole('button', { name: /download/i })).toBeInTheDocument();

      await pressGenerateAll();

      expect(await screen.findByRole('alert')).toHaveTextContent(REFUSAL);
      const after = screen.getByRole('article', { name: CARD_103A });
      expect(within(after).getByRole('button', { name: /download/i })).toBeInTheDocument();
      expect(within(after).getByRole('button', { name: /mark as filed/i })).toBeInTheDocument();
      expect(within(after).queryByRole('button', { name: /^generate$/i })).not.toBeInTheDocument();
    });

    it('with no earlier row stays pending', async () => {
      packetAnd([unfiled(1, 'form_101')], [unfiled(1, 'form_101')]);
      renderFormDashboard();
      await screen.findByRole('article', { name: CARD_103A });

      await pressGenerateAll();

      expect(await screen.findByRole('alert')).toHaveTextContent(REFUSAL);
      const after = screen.getByRole('article', { name: CARD_103A });
      expect(within(after).getByRole('button', { name: /generate/i })).toBeInTheDocument();
      expect(within(after).queryByRole('button', { name: /download/i })).not.toBeInTheDocument();
      expect(
        within(after).queryByRole('button', { name: /mark as filed/i })
      ).not.toBeInTheDocument();
    });

    it('is left out of the generated count, so the button stays', async () => {
      packetAnd([unfiled(1, 'form_101'), unfiled(2, 'form_103a')], [unfiled(1, 'form_101')]);
      renderFormDashboard();
      await screen.findByRole('article', { name: CARD_103A });
      expect(screen.getByText('2 of 3 generated')).toBeInTheDocument();

      await pressGenerateAll();

      expect(await screen.findByRole('alert')).toHaveTextContent(REFUSAL);
      expect(screen.getByText('1 of 3 generated')).toBeInTheDocument();
      expect(screen.getByRole('progressbar')).toHaveAttribute('aria-valuenow', '1');
      expect(screen.getByRole('progressbar')).toHaveAttribute(
        'aria-label',
        '1 of 3 forms generated'
      );
      expect(screen.getByRole('button', { name: /generate all 3 forms/i })).toBeInTheDocument();
      expect(screen.queryByText(/all 3 forms have been generated/i)).not.toBeInTheDocument();
    });

    it('takes a filed row from generated, never from before, and shows it once', async () => {
      const filed = { id: 2, session: 1, form_type: 'form_103a', status: 'filed' };
      packetAnd([unfiled(1, 'form_101'), unfiled(2, 'form_103a')], [unfiled(1, 'form_101'), filed]);
      renderFormDashboard();
      await screen.findByRole('article', { name: CARD_103A });

      await pressGenerateAll();

      expect(await screen.findByRole('alert')).toHaveTextContent(REFUSAL);
      expect(screen.getAllByRole('article', { name: CARD_103A })).toHaveLength(1);
      const after = screen.getByRole('article', { name: CARD_103A });
      expect(
        within(after).queryByRole('button', { name: /mark as filed/i })
      ).not.toBeInTheDocument();
    });

    // H15, Ruling 4h-FR1-4: a card's own success takes its form off Generate All's list, as its
    // own refusal stays until then
    describe('after that, the form’s own success', { timeout: 15_000 }, () => {
      const NOTE_121 = 'Another sentence about Form 121.';
      const filed103a = { id: 2, session: 1, form_type: 'form_103a', status: 'filed' };

      /** The list handler answers with these rows from now on, as the server holds them */
      function rowsNow(rows: unknown[]) {
        server.use(http.get('http://localhost:8000/api/forms/', () => HttpResponse.json(rows)));
      }

      function markFiledAnswers() {
        server.use(
          http.post('http://localhost:8000/api/forms/:id/mark_filed/', () =>
            HttpResponse.json({ message: 'Marked as filed' })
          )
        );
      }

      it('marking a kept form filed takes it off the list and back into the count', async () => {
        packetAnd([unfiled(1, 'form_101'), unfiled(2, 'form_103a')], [unfiled(1, 'form_101')]);
        renderFormDashboard();
        await screen.findByRole('article', { name: CARD_103A });
        await pressGenerateAll();
        expect(await screen.findByRole('alert')).toHaveTextContent(REFUSAL);
        expect(screen.getByText('1 of 3 generated')).toBeInTheDocument();
        markFiledAnswers();
        rowsNow([unfiled(1, 'form_101'), filed103a]);

        const card = screen.getByRole('article', { name: CARD_103A });
        await userEvent.click(within(card).getByRole('button', { name: 'Mark as Filed' }));

        expect(await screen.findByText(/^2 of 3 generated/)).toBeInTheDocument();
        expect(screen.getByRole('progressbar')).toHaveAttribute('aria-valuenow', '2');
        expect(screen.queryByText(/could not be generated/i)).not.toBeInTheDocument();
        expect(screen.queryByText(REFUSAL)).not.toBeInTheDocument();
      });

      it('a refused form whose own Generate succeeds leaves the list', async () => {
        packetAnd([unfiled(1, 'form_101')], [unfiled(1, 'form_101')]);
        renderFormDashboard();
        await screen.findByRole('article', { name: CARD_103A });
        await pressGenerateAll();
        expect(await screen.findByRole('alert')).toHaveTextContent(REFUSAL);
        expect(screen.getByText('1 of 3 generated')).toBeInTheDocument();
        server.use(
          http.post('http://localhost:8000/api/forms/generate/', () =>
            HttpResponse.json({ form: unfiled(2, 'form_103a'), message: 'Form generated.' })
          )
        );

        const card = screen.getByRole('article', { name: CARD_103A });
        await userEvent.click(within(card).getByRole('button', { name: 'Generate' }));
        await userEvent.click(screen.getByRole('checkbox'));
        await userEvent.click(screen.getByRole('button', { name: /continue/i }));

        expect(await screen.findByText('2 of 3 generated')).toBeInTheDocument();
        expect(screen.queryByText(REFUSAL)).not.toBeInTheDocument();
        expect(screen.queryByRole('alert')).not.toBeInTheDocument();
      });

      it('a refused form whose own download succeeds leaves the list', async () => {
        const objectUrls = {
          createObjectURL: URL.createObjectURL,
          revokeObjectURL: URL.revokeObjectURL,
        };
        URL.createObjectURL = () => 'blob:pdf';
        URL.revokeObjectURL = () => {};
        const click = vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {});
        try {
          packetAnd([unfiled(1, 'form_101'), unfiled(2, 'form_103a')], [unfiled(1, 'form_101')]);
          renderFormDashboard();
          await screen.findByRole('article', { name: CARD_103A });
          await pressGenerateAll();
          expect(await screen.findByRole('alert')).toHaveTextContent(REFUSAL);
          server.use(
            http.get(
              'http://localhost:8000/api/forms/:id/download/',
              () =>
                new HttpResponse(new Uint8Array([0x25, 0x50, 0x44, 0x46, 0x2d]), {
                  headers: { 'Content-Type': 'application/pdf' },
                })
            )
          );

          const card = screen.getByRole('article', { name: CARD_103A });
          await userEvent.click(within(card).getByRole('button', { name: 'Download' }));

          expect(await screen.findByText('2 of 3 generated')).toBeInTheDocument();
          expect(screen.queryByText(REFUSAL)).not.toBeInTheDocument();
          expect(screen.queryByRole('alert')).not.toBeInTheDocument();
        } finally {
          click.mockRestore();
          URL.createObjectURL = objectUrls.createObjectURL;
          URL.revokeObjectURL = objectUrls.revokeObjectURL;
        }
      });

      it('a refused download leaves the form on the list and out of the count', async () => {
        packetAnd([unfiled(1, 'form_101'), unfiled(2, 'form_103a')], [unfiled(1, 'form_101')]);
        renderFormDashboard();
        await screen.findByRole('article', { name: CARD_103A });
        await pressGenerateAll();
        expect(await screen.findByRole('alert')).toHaveTextContent(REFUSAL);
        server.use(
          http.get('http://localhost:8000/api/forms/:id/download/', () =>
            HttpResponse.json(
              { form_type: 'form_103a', error: REFUSAL, step: 'filing_fee' },
              { status: 422 }
            )
          )
        );

        const card = screen.getByRole('article', { name: CARD_103A });
        await userEvent.click(within(card).getByRole('button', { name: 'Download' }));

        await within(card).findByText(REFUSAL);
        expect(screen.getByRole('alert')).toHaveTextContent(REFUSAL);
        expect(screen.getByText('1 of 3 generated')).toBeInTheDocument();
      });

      it('one form’s success leaves every other form on the list', async () => {
        // Form 121 has no saved row, or all three would be generated and the button gone
        packetAnd(
          [unfiled(1, 'form_101'), unfiled(2, 'form_103a')],
          [unfiled(1, 'form_101')],
          [
            { form_type: 'form_103a', error: REFUSAL, step: 'filing_fee' },
            { form_type: 'form_121', error: NOTE_121 },
          ]
        );
        renderFormDashboard();
        await screen.findByRole('article', { name: CARD_103A });
        await pressGenerateAll();
        const alert = await screen.findByRole('alert');
        expect(alert).toHaveTextContent(/^2 forms could not be generated/);
        markFiledAnswers();
        rowsNow([unfiled(1, 'form_101'), filed103a]);

        const card = screen.getByRole('article', { name: CARD_103A });
        await userEvent.click(within(card).getByRole('button', { name: 'Mark as Filed' }));

        expect(await screen.findByText(/^2 of 3 generated/)).toBeInTheDocument();
        const after = screen.getByRole('alert');
        expect(after).toHaveTextContent(/^1 form could not be generated/);
        expect(after).toHaveTextContent(NOTE_121);
        expect(after).not.toHaveTextContent(REFUSAL);
      });
    });
  });

  it('shows error banner when generate_all returns partial failures', async () => {
    server.use(
      http.post('http://localhost:8000/api/forms/generate_all/', () =>
        HttpResponse.json({
          generated: [],
          errors: [{ form_type: 'form_101', error: 'Missing debtor name' }],
          total_generated: 0,
          total_errors: 1,
        })
      )
    );

    renderFormDashboard();
    await waitFor(() => expect(screen.getByText('Your Court Forms')).toBeInTheDocument());

    // Click "Generate All" (shown once the packet loads) — opens UPL confirmation modal
    const generateAllBtn = await screen.findByRole('button', { name: /generate all/i });
    await userEvent.click(generateAllBtn);

    // Acknowledge the UPL disclaimer checkbox, then confirm
    const checkbox = screen.getByRole('checkbox');
    await userEvent.click(checkbox);
    const continueBtn = screen.getByRole('button', { name: /continue/i });
    await userEvent.click(continueBtn);

    await waitFor(() => {
      expect(screen.getByRole('alert')).toBeInTheDocument();
      expect(screen.getByText(/1 form.*could not be generated/i)).toBeInTheDocument();
    });
    // The error names the form as its card does, never by its internal key
    const failure = within(screen.getByRole('alert')).getByRole('listitem');
    expect(failure).toHaveTextContent('Form 101 - Voluntary Petition: Missing debtor name');
    expect(failure).not.toHaveTextContent('form_101');
    // An error that names no fix leaves trying again as the filer's only move
    expect(
      screen.getByText(/You can try generating them individually below\./)
    ).toBeInTheDocument();
  });

  // The E2E journeys' generateAllForms reads `.form-dashboard-error li` to fail fast on a
  // refused form, so a Generate All refusal must land there (not on the card), with the form's
  // label and the server's sentence
  it('shows a Generate All refusal in the .form-dashboard-error list the journeys read', async () => {
    const SENTENCE = 'Type the payments you propose for Form 103A.';
    server.use(
      http.post('http://localhost:8000/api/forms/generate_all/', () =>
        HttpResponse.json({
          generated: [],
          errors: [{ form_type: 'form_103a', error: SENTENCE }],
          total_generated: 0,
          total_errors: 1,
        })
      )
    );

    const { container } = renderFormDashboard();
    await userEvent.click(await screen.findByRole('button', { name: /generate all/i }));
    await userEvent.click(screen.getByRole('checkbox'));
    await userEvent.click(screen.getByRole('button', { name: /continue/i }));

    await waitFor(() => {
      const item = container.querySelector('.form-dashboard-error li');
      expect(item).not.toBeNull();
      expect(item).toHaveTextContent(SENTENCE);
    });
    expect(container.querySelector('.form-dashboard-error li')).toHaveTextContent(
      FORM_TYPE_METADATA.form_103a.label
    );
  });

  // ---------------------------------------------------------------------------
  // The signing and filing guide (4i-iii): this filer's own packet and figures, from the packet
  // reply, once the forms list holds a generated form (I9, I20, R-7, R-9)
  // ---------------------------------------------------------------------------

  describe('the signing and filing guide', { timeout: 15_000 }, () => {
    const PACKET_URL = 'http://localhost:8000/api/forms/packet/';
    const guideRegion = () => screen.getByRole('region', { name: GUIDE_TITLE });

    it('a_waiver_filers_guide_names_form_103b_and_never_form_103a', async () => {
      server.use(
        http.get(PACKET_URL, () =>
          HttpResponse.json({
            session: 1,
            form_types: ['form_101', 'form_103b', ...mockPacket.filter((f) => f !== 'form_101')],
            payment_choice: 'waiver',
            guide: {
              fee: mockGuide.fee,
              amendment_fee: {
                amount: '38.00',
                source_url: 'https://www.ilnb.uscourts.gov/fee-schedule',
                effective_date: '2026-12-01',
              },
              division: 'Eastern',
            },
          })
        )
      );

      renderFormDashboard();

      const region = await screen.findByRole('region', { name: GUIDE_TITLE });
      const inRegion = within(region);
      expect(inRegion.getByText('Form 103B, Part 5').tagName).toBe('LI');
      expect(inRegion.getByText('Or Form 103B').tagName).toBe('LI');
      expect(inRegion.getByText(GUIDE_FEE_WAIVER)).toBeInTheDocument();
      expect(
        inRegion.getByText("The Chapter 7 filing fee on the court's fee schedule is $338.00.")
      ).toBeInTheDocument();
      expect(
        inRegion.getByText(
          "The court's fee schedule lists $38.00 for adding creditors after you file."
        )
      ).toBeInTheDocument();
      expect(region).toHaveTextContent('219 South Dearborn Street');
      expect(screen.queryByText(/Form 103A/)).toBeNull();
      expect(region.textContent).not.toMatch(/Rockford/);
    });

    it('the_guide_shows_once_the_forms_list_holds_a_row', async () => {
      server.use(http.get('http://localhost:8000/api/forms/', () => HttpResponse.json([])));
      const { unmount } = renderFormDashboard();
      // Settled: the packet's cards show with no generated row
      await screen.findByRole('article', { name: FORM_TYPE_METADATA.form_101.label });
      expect(screen.queryByRole('region', { name: GUIDE_TITLE })).toBeNull();
      unmount();

      server.use(
        http.get('http://localhost:8000/api/forms/', () => HttpResponse.json([mockGeneratedForm]))
      );
      renderFormDashboard();
      expect(await screen.findByRole('region', { name: GUIDE_TITLE })).toBeInTheDocument();
    });

    it('the_guide_follows_the_discharge_summary_and_never_sits_before_it', async () => {
      // FR-M1: the discharge panel always renders, so a guide mounted before it left the panel
      // reading as a sixth subsection of the guide
      renderFormDashboard();
      const region = await screen.findByRole('region', { name: GUIDE_TITLE });
      const discharge = screen.getByText(/Discharge Summary|No amounts owed to evaluate\./);
      expect(
        discharge.compareDocumentPosition(region) & Node.DOCUMENT_POSITION_FOLLOWING
      ).toBeTruthy();
      expect(region.contains(discharge)).toBe(false);
    });

    it('generate_all_takes_the_reloaded_packets_guide', async () => {
      let calls = 0;
      server.use(
        http.get(PACKET_URL, () => {
          calls += 1;
          return HttpResponse.json({
            session: 1,
            form_types: ['form_101', 'form_121'],
            guide: { ...mockGuide, division: calls === 1 ? 'Eastern' : 'Western' },
          });
        })
      );

      renderFormDashboard();
      expect(await screen.findByRole('region', { name: GUIDE_TITLE })).toHaveTextContent(
        '219 South Dearborn Street'
      );

      await userEvent.click(screen.getByRole('button', { name: /generate all/i }));
      await userEvent.click(screen.getByRole('checkbox'));
      await userEvent.click(screen.getByRole('button', { name: /continue/i }));

      await waitFor(() => expect(guideRegion()).toHaveTextContent('327 South Church Street'));
      expect(guideRegion()).not.toHaveTextContent('219 South Dearborn Street');
    });

    it('the_guide_takes_the_division_from_the_packet_reply', async () => {
      // The context's session says Eastern (completedSession's mockGuide); the packet says Western
      server.use(
        http.get(PACKET_URL, () =>
          HttpResponse.json({
            session: 1,
            form_types: ['form_101', 'form_121'],
            guide: { ...mockGuide, division: 'Western' },
          })
        )
      );

      renderFormDashboard();

      const region = await screen.findByRole('region', { name: GUIDE_TITLE });
      expect(region).toHaveTextContent('327 South Church Street');
      expect(region).not.toHaveTextContent('219 South Dearborn Street');
    });
  });

  // ---------------------------------------------------------------------------
  // A refusal of the whole call (forms step 2 §5.6, DIG-156)
  // ---------------------------------------------------------------------------

  describe('when Generate All or the packet list is refused', { timeout: 15_000 }, () => {
    const FINISH_INTAKE = 'Finish your intake before preparing your forms.';
    const INCOME_NOT_SPLIT = 'Enter your income by source on the Income step.';
    // The refusal as the server sends it, naming the wizard step that fixes it
    const NOT_SPLIT = { error: INCOME_NOT_SPLIT, step: 'income_info' };
    const NO_TABLE =
      "DigniFi doesn't have the income figures for today's date yet, so it can't prepare your forms. Please try again later.";
    // The server's sentence for a 500 speaks of one form, so the dashboard never shows it
    const SERVER_FAILURE = "This form couldn't be prepared. Please try again later.";
    const GENERIC =
      'Something went wrong. Your information is safe — please try again in a moment.';
    // A single form's refusals, as the server words them (step 3a2 spec §4.5)
    const LETTER =
      "The court form can't print the letter “ą” in “Last name”. Change it to a letter without the mark.";
    const TOO_LONG =
      '“Name of Financial Institution” is too long to fit on the court form, even in small print. Shorten it.';

    /** Open Generate All and tick the UPL notice; returns the notice's Continue button. */
    async function openGenerateAll() {
      await userEvent.click(await screen.findByRole('button', { name: /generate all/i }));
      await userEvent.click(screen.getByRole('checkbox'));
      return screen.getByRole('button', { name: /continue/i });
    }

    /** A packet that gains Form 122A-2 once the means test is worked out again. */
    function packetThatGains122a2() {
      let calls = 0;
      return http.get('http://localhost:8000/api/forms/packet/', () => {
        calls += 1;
        return HttpResponse.json({
          session: 1,
          form_types:
            calls === 1 ? ['form_101', 'form_121'] : ['form_101', 'form_121', 'form_122a2'],
        });
      });
    }

    it('shows the packet list’s refusal in its own words', async () => {
      server.use(
        http.get('http://localhost:8000/api/forms/packet/', () =>
          HttpResponse.json(NOT_SPLIT, { status: 422 })
        )
      );

      renderFormDashboard();

      expect(await screen.findByText(INCOME_NOT_SPLIT)).toBeInTheDocument();
      expect(screen.queryByText(/unable to load your forms/i)).not.toBeInTheDocument();
    });

    it('offers the step that fixes it, not a retry, when the packet list is refused', async () => {
      // A completed filer whose income isn't split gets the same refusal on every reload
      server.use(
        http.get('http://localhost:8000/api/forms/packet/', () =>
          HttpResponse.json(NOT_SPLIT, { status: 422 })
        )
      );

      renderFormDashboard();

      await screen.findByText(INCOME_NOT_SPLIT);
      expect(screen.getByRole('link', { name: 'Go to Income' })).toHaveAttribute(
        'href',
        '/intake?step=income_info'
      );
      expect(screen.queryByRole('button', { name: /try again/i })).not.toBeInTheDocument();
    });

    // Ruling R4-b: no step of the filer's fixes a missing median table (spec §4.3)
    it('offers neither the intake nor a retry when the packet list’s refusal names no fix', async () => {
      server.use(
        http.get('http://localhost:8000/api/forms/packet/', () =>
          HttpResponse.json({ error: NO_TABLE }, { status: 422 })
        )
      );

      renderFormDashboard();

      await screen.findByText(NO_TABLE);
      expect(screen.queryByRole('link', { name: 'Finish your intake' })).not.toBeInTheDocument();
      expect(screen.queryByRole('button', { name: /try again/i })).not.toBeInTheDocument();
    });

    it('shows generic words, never the server’s, when the packet list fails on the server', async () => {
      server.use(
        http.get('http://localhost:8000/api/forms/packet/', () =>
          HttpResponse.json({ error: SERVER_FAILURE }, { status: 500 })
        )
      );

      renderFormDashboard();

      // A 500 is tried three more times, 3.5 s of backoff, before the dashboard gives up
      expect(
        await screen.findByText(/unable to load your forms/i, {}, { timeout: 8000 })
      ).toBeInTheDocument();
      expect(screen.queryByText(SERVER_FAILURE)).not.toBeInTheDocument();
    });

    it('shows Generate All’s refusal in its own words', async () => {
      server.use(
        http.post('http://localhost:8000/api/forms/generate_all/', () =>
          HttpResponse.json({ error: FINISH_INTAKE }, { status: 422 })
        )
      );

      renderFormDashboard();
      await userEvent.click(await openGenerateAll());

      expect(await screen.findByText(FINISH_INTAKE)).toBeInTheDocument();
      expect(screen.queryByText(GENERIC)).not.toBeInTheDocument();
    });

    // A run repeated behind the filer's back can start four at once (step 3a2 spec §7)
    it('sends Generate All once, and shows generic words, never the server’s, when it fails on the server', async () => {
      let generateAllCalls = 0;
      server.use(
        http.post('http://localhost:8000/api/forms/generate_all/', () => {
          generateAllCalls += 1;
          return HttpResponse.json({ error: SERVER_FAILURE }, { status: 500 });
        })
      );

      renderFormDashboard();
      await userEvent.click(await openGenerateAll());

      expect(await screen.findByText(GENERIC)).toBeInTheDocument();
      expect(screen.queryByText(SERVER_FAILURE)).not.toBeInTheDocument();
      expect(generateAllCalls).toBe(1);
    });

    it('links a form Generate All refused to the step that fixes it, with no advice to retry', async () => {
      server.use(
        http.post('http://localhost:8000/api/forms/generate_all/', () =>
          HttpResponse.json({
            generated: [],
            errors: [{ form_type: 'form_101', error: LETTER, step: 'debtor_info' }],
            total_generated: 0,
            total_errors: 1,
          })
        )
      );

      renderFormDashboard();
      await userEvent.click(await openGenerateAll());

      const failure = within(await screen.findByRole('alert')).getByRole('listitem');
      expect(failure).toHaveTextContent(`Form 101 - Voluntary Petition: ${LETTER}`);
      expect(within(failure).getByRole('link', { name: 'Go to Your Information' })).toHaveAttribute(
        'href',
        '/intake?step=debtor_info'
      );
      expect(screen.queryByText(/try generating them individually/i)).not.toBeInTheDocument();
    });

    it('still suggests generating one at a time when any form Generate All refused names no fix', async () => {
      server.use(
        http.post('http://localhost:8000/api/forms/generate_all/', () =>
          HttpResponse.json({
            generated: [],
            errors: [
              { form_type: 'form_101', error: LETTER, step: 'debtor_info' },
              { form_type: 'form_121', error: SERVER_FAILURE },
            ],
            total_generated: 0,
            total_errors: 2,
          })
        )
      );

      renderFormDashboard();
      await userEvent.click(await openGenerateAll());

      const alert = await screen.findByRole('alert');
      expect(alert).toHaveTextContent(
        '2 forms could not be generated. You can try generating them individually below.'
      );
      const [letter, serverFailure] = within(alert).getAllByRole('listitem');
      expect(
        within(letter).getByRole('link', { name: 'Go to Your Information' })
      ).toBeInTheDocument();
      expect(within(serverFailure).queryByRole('link')).not.toBeInTheDocument();
    });

    // The words of each link go to the owner with the plan (ruling R22). Each page is one a
    // binding of that form can name: the filing-fee answers, the Exempt property step (the synthetic
    // Schedule D group's) and the pay stub's employer name.
    it('names each page that fixes a form Generate All refused', async () => {
      server.use(
        http.post('http://localhost:8000/api/forms/generate_all/', () =>
          HttpResponse.json({
            generated: [],
            errors: [
              { form_type: 'form_103b', error: TOO_LONG, step: 'filing_fee' },
              { form_type: 'schedule_d', error: TOO_LONG, step: 'exemptions' },
              { form_type: 'schedule_i', error: TOO_LONG, page: '/documents' },
            ],
            total_generated: 0,
            total_errors: 3,
          })
        )
      );

      renderFormDashboard();
      await userEvent.click(await openGenerateAll());

      const alert = await screen.findByRole('alert');
      const links = within(alert)
        .getAllByRole('link')
        .map((link) => [link.textContent, link.getAttribute('href')]);
      expect(links).toEqual([
        ['Go to Filing fee', '/intake?step=filing_fee'],
        ['Go to Exempt property', '/intake?step=exemptions'],
        ['Go to Upload your documents', '/documents'],
      ]);
      expect(screen.queryByText(/try generating them individually/i)).not.toBeInTheDocument();
    });

    it('no refusal links to a page the app no longer serves', () => {
      const block = dashboardSource.slice(dashboardSource.indexOf('const PAGE_LINK_LABELS'));
      const labels = block.slice(0, block.indexOf('};'));
      const pages = [...labels.matchAll(/'(\/[^']*)':/g)].map((m) => m[1]);
      expect(pages.length).toBeGreaterThan(0);
      for (const page of pages) expect(appSource).toContain(`path="${page}"`);
    });

    // Form 101's line 17 refusal (4i-i) rides the same link: the page asks the estimate.
    it.each([
      ['schedule_c', 'Choose which set of exemptions you are claiming.'],
      ['form_101', EXEMPTIONS_LINE_17_GAP],
    ])('links a %s refusal to the Exempt property step', async (formType, error) => {
      server.use(
        http.post('http://localhost:8000/api/forms/generate_all/', () =>
          HttpResponse.json({
            generated: [],
            errors: [{ form_type: formType, error, step: 'exemptions' }],
            total_generated: 0,
            total_errors: 1,
          })
        )
      );

      renderFormDashboard();
      await userEvent.click(await openGenerateAll());

      const alert = await screen.findByRole('alert');
      expect(alert).toHaveTextContent(error);
      expect(within(alert).getByRole('link', { name: 'Go to Exempt property' })).toHaveAttribute(
        'href',
        '/intake?step=exemptions'
      );
    });

    // A page is linked only by words this page has for it, never by a built-in property's name
    it.each(['/ask/form_107', '/ask/constructor'])(
      'offers no link for a page it has no words for, such as %s',
      async (page) => {
        server.use(
          http.post('http://localhost:8000/api/forms/generate_all/', () =>
            HttpResponse.json({
              generated: [],
              errors: [{ form_type: 'form_107', error: TOO_LONG, page }],
              total_generated: 0,
              total_errors: 1,
            })
          )
        );

        renderFormDashboard();
        await userEvent.click(await openGenerateAll());

        const alert = await screen.findByRole('alert');
        expect(within(alert).queryByRole('link')).not.toBeInTheDocument();
        expect(alert).toHaveTextContent('You can try generating them individually below.');
      }
    );

    it('links a refused Generate All to the step that fixes it', async () => {
      server.use(
        http.post('http://localhost:8000/api/forms/generate_all/', () =>
          HttpResponse.json(NOT_SPLIT, { status: 422 })
        )
      );

      renderFormDashboard();
      await userEvent.click(await openGenerateAll());

      const alert = await screen.findByRole('alert');
      expect(alert).toHaveTextContent(INCOME_NOT_SPLIT);
      expect(within(alert).getByRole('link', { name: 'Go to Income' })).toHaveAttribute(
        'href',
        '/intake?step=income_info'
      );
    });

    it('a_generate_all_refused_for_a_review_gate_links_to_review', async () => {
      server.use(
        http.post('http://localhost:8000/api/forms/generate_all/', () =>
          HttpResponse.json(
            { error: REVIEW_GATE_AWARE_CONSEQUENCES, step: 'review' },
            { status: 422 }
          )
        )
      );

      renderFormDashboard();
      await userEvent.click(await openGenerateAll());

      const alert = await screen.findByRole('alert');
      expect(alert).toHaveTextContent(REVIEW_GATE_AWARE_CONSEQUENCES);
      expect(within(alert).getByRole('link', { name: 'Go to Review & Results' })).toHaveAttribute(
        'href',
        '/intake?step=review'
      );
    });

    // One way forward per gap, as on the cards: the gap notice already links to the step
    it('adds no second link to the step when the gap notice lists it', async () => {
      server.use(
        http.get('http://localhost:8000/api/intake/sessions/:id/gaps/', () =>
          HttpResponse.json({
            gaps: [{ message: INCOME_NOT_SPLIT, step: 'income_info', kind: 'gate', forms: [] }],
          })
        ),
        http.post('http://localhost:8000/api/forms/generate_all/', () =>
          HttpResponse.json(NOT_SPLIT, { status: 422 })
        )
      );

      renderFormDashboard();
      await screen.findByText(DASHBOARD_GATES_ONE);
      await userEvent.click(await openGenerateAll());

      const alert = await screen.findByRole('alert');
      expect(alert).toHaveTextContent(INCOME_NOT_SPLIT);
      expect(within(alert).queryByRole('link')).not.toBeInTheDocument();
      expect(screen.getAllByRole('link', { name: 'Go to Income' })).toHaveLength(1);
    });

    it('keeps the link in a refusal whose step the gap notice does not list', async () => {
      server.use(
        http.get('http://localhost:8000/api/intake/sessions/:id/gaps/', () =>
          HttpResponse.json({
            gaps: [
              {
                message: 'Go through the Expenses step.',
                step: 'expense_info',
                kind: 'gate',
                forms: [],
              },
            ],
          })
        ),
        http.post('http://localhost:8000/api/forms/generate_all/', () =>
          HttpResponse.json(NOT_SPLIT, { status: 422 })
        )
      );

      renderFormDashboard();
      await screen.findByText(DASHBOARD_GATES_ONE);
      await userEvent.click(await openGenerateAll());

      const alert = await screen.findByRole('alert');
      expect(within(alert).getByRole('link', { name: 'Go to Income' })).toHaveAttribute(
        'href',
        '/intake?step=income_info'
      );
    });

    // The packet list's refusal is the page's own `error`, not Generate All's: it keeps its link.
    // The gap notice sits with the packet's count, so a refused packet list shows none, and the
    // alert's link is the one way to the step even when the gap list names it
    it('keeps the link on a refused packet list, where no gap notice shows', async () => {
      server.use(
        http.get('http://localhost:8000/api/intake/sessions/:id/gaps/', () =>
          HttpResponse.json({
            gaps: [{ message: INCOME_NOT_SPLIT, step: 'income_info', kind: 'gate', forms: [] }],
          })
        ),
        // The gaps answer first, so the notice would be on the page if anything showed it
        http.get('http://localhost:8000/api/forms/packet/', async () => {
          await delay(100);
          return HttpResponse.json(NOT_SPLIT, { status: 422 });
        })
      );

      const { container } = renderFormDashboard();

      const alert = await screen.findByRole('alert');
      expect(alert).toHaveTextContent(INCOME_NOT_SPLIT);
      expect(within(alert).getByRole('link', { name: 'Go to Income' })).toBeInTheDocument();
      expect(screen.queryByText(DASHBOARD_GATES_ONE)).not.toBeInTheDocument();
      expect(container.querySelector('.form-dashboard-gaps')).toBeNull();
      expect(screen.getAllByRole('link', { name: 'Go to Income' })).toHaveLength(1);
    });

    // The intake was reopened since this page loaded it as complete (step 3a1 spec §4.4)
    it('links a refused Generate All to the page that fixes it', async () => {
      server.use(
        http.post('http://localhost:8000/api/forms/generate_all/', () =>
          HttpResponse.json({ error: FINISH_INTAKE, page: '/intake' }, { status: 422 })
        )
      );

      renderFormDashboard();
      await userEvent.click(await openGenerateAll());

      await screen.findByText(FINISH_INTAKE);
      const links = screen.getAllByRole('link', { name: 'Finish your intake' });
      expect(links).toHaveLength(1);
      expect(links[0]).toHaveAttribute('href', '/intake');
    });

    // Ruling R4-a: the notice for an unfinished intake already links back to it
    it('adds no second link back to the intake when the dashboard already offers one', async () => {
      server.use(
        http.get('http://localhost:8000/api/intake/sessions/:id/', () =>
          HttpResponse.json({ ...completedSession, status: 'in_progress', completed_at: null })
        ),
        http.post('http://localhost:8000/api/forms/generate_all/', () =>
          HttpResponse.json({ error: FINISH_INTAKE, page: '/intake' }, { status: 422 })
        )
      );

      renderFormDashboard();
      await userEvent.click(await openGenerateAll());

      await screen.findByText(FINISH_INTAKE);
      expect(screen.getAllByRole('link', { name: 'Finish your intake' })).toHaveLength(1);
    });

    // This page loaded the intake as unfinished; it was completed since, elsewhere
    it('shows the words "Finish your intake" once when the packet list is refused while the unfinished-intake notice shows', async () => {
      server.use(
        http.get('http://localhost:8000/api/intake/sessions/:id/', () =>
          HttpResponse.json({ ...completedSession, status: 'in_progress', completed_at: null })
        ),
        http.get('http://localhost:8000/api/forms/packet/', () =>
          HttpResponse.json(NOT_SPLIT, { status: 422 })
        )
      );

      renderFormDashboard();

      await screen.findByText(INCOME_NOT_SPLIT);
      expect(screen.getAllByRole('link', { name: 'Finish your intake' })).toHaveLength(1);
    });

    // This page loaded the intake as complete; it was reopened since, elsewhere
    it('shows the words "Finish your intake" once when both the packet list and Generate All are refused', async () => {
      let packetCalls = 0;
      server.use(
        http.get('http://localhost:8000/api/forms/packet/', () => {
          packetCalls += 1;
          return packetCalls === 1
            ? HttpResponse.json({ session: 1, form_types: ['form_101', 'form_121'] })
            : HttpResponse.json(NOT_SPLIT, { status: 422 });
        }),
        http.post('http://localhost:8000/api/forms/generate_all/', () =>
          HttpResponse.json({ error: FINISH_INTAKE, page: '/intake' }, { status: 422 })
        )
      );

      renderFormDashboard();
      // Marking a form filed reloads the packet list, which is now refused
      await userEvent.click(await screen.findByRole('button', { name: /mark as filed/i }));
      await screen.findByText(INCOME_NOT_SPLIT);
      await userEvent.click(await openGenerateAll());

      await screen.findByText(FINISH_INTAKE);
      // Generate All reloads the packet list too, and it is refused again
      await waitFor(() => expect(packetCalls).toBe(3));
      expect(screen.getAllByRole('link', { name: 'Finish your intake' })).toHaveLength(1);
    });

    it('reloads the packet after Generate All succeeds', async () => {
      server.use(packetThatGains122a2());

      renderFormDashboard();
      const continueBtn = await openGenerateAll();
      expect(screen.queryByText('Form 122A-2 - Means Test Expenses')).not.toBeInTheDocument();
      await userEvent.click(continueBtn);

      expect(await screen.findByText('Form 122A-2 - Means Test Expenses')).toBeInTheDocument();
    });

    it('reloads the packet after Generate All is refused, and a later one that succeeds clears the refusal', async () => {
      let generateAllCalls = 0;
      server.use(
        packetThatGains122a2(),
        // Refused the first time; the next one succeeds
        http.post('http://localhost:8000/api/forms/generate_all/', () => {
          generateAllCalls += 1;
          return generateAllCalls === 1
            ? HttpResponse.json({ error: FINISH_INTAKE }, { status: 422 })
            : HttpResponse.json({ generated: [], errors: [], total_generated: 0, total_errors: 0 });
        })
      );
      const survey = { name: 'Feedback survey' };

      renderFormDashboard();
      const continueBtn = await openGenerateAll();
      expect(screen.queryByText('Form 122A-2 - Means Test Expenses')).not.toBeInTheDocument();
      await userEvent.click(continueBtn);

      expect(await screen.findByText('Form 122A-2 - Means Test Expenses')).toBeInTheDocument();
      expect(screen.getByText(FINISH_INTAKE)).toBeInTheDocument();
      // A refused Generate All prepared nothing, so it asks for no feedback
      expect(screen.queryByRole('form', survey)).not.toBeInTheDocument();

      await userEvent.click(await openGenerateAll());

      expect(await screen.findByRole('form', survey)).toBeInTheDocument();
      expect(screen.queryByText(FINISH_INTAKE)).not.toBeInTheDocument();
      expect(generateAllCalls).toBe(2);
    });

    it('shows the packet list’s refusal when it reloads after Generate All', async () => {
      let calls = 0;
      server.use(
        http.get('http://localhost:8000/api/forms/packet/', () => {
          calls += 1;
          return calls === 1
            ? HttpResponse.json({ session: 1, form_types: ['form_101', 'form_121'] })
            : HttpResponse.json(NOT_SPLIT, { status: 422 });
        })
      );

      renderFormDashboard();
      await userEvent.click(await openGenerateAll());

      expect(await screen.findByText(INCOME_NOT_SPLIT)).toBeInTheDocument();
      expect(screen.getByRole('link', { name: 'Go to Income' })).toHaveAttribute(
        'href',
        '/intake?step=income_info'
      );
      expect(screen.queryByRole('button', { name: /try again/i })).not.toBeInTheDocument();
    });

    it('still offers a retry when the reload after Generate All fails on the server', async () => {
      let calls = 0;
      server.use(
        http.get('http://localhost:8000/api/forms/packet/', () => {
          calls += 1;
          return calls === 1
            ? HttpResponse.json({ session: 1, form_types: ['form_101', 'form_121'] })
            : HttpResponse.json({ error: SERVER_FAILURE }, { status: 500 });
        })
      );

      renderFormDashboard();
      const continueBtn = await openGenerateAll();

      // The reload's 500 is tried three more times (0.5 s, 1 s, 2 s apart) before it gives up
      vi.useFakeTimers();
      try {
        fireEvent.click(continueBtn);
        for (let second = 0; second < 5; second += 1) {
          await act(async () => {
            await vi.advanceTimersByTimeAsync(1000);
          });
        }
      } finally {
        vi.useRealTimers();
      }

      expect(await screen.findByText(/unable to load your forms/i)).toBeInTheDocument();
      expect(screen.queryByText(SERVER_FAILURE)).not.toBeInTheDocument();
      expect(screen.getByRole('button', { name: /try again/i })).toBeInTheDocument();
    });

    it('clears a failed reload once a later reload after Generate All succeeds', async () => {
      let calls = 0;
      server.use(
        http.get('http://localhost:8000/api/forms/packet/', () => {
          calls += 1;
          return calls === 2
            ? HttpResponse.json(NOT_SPLIT, { status: 422 })
            : HttpResponse.json({ session: 1, form_types: ['form_101', 'form_121'] });
        })
      );

      renderFormDashboard();
      await userEvent.click(await openGenerateAll());
      await screen.findByText(INCOME_NOT_SPLIT);

      await userEvent.click(await openGenerateAll());

      await waitFor(() => expect(calls).toBe(3));
      await waitFor(() => expect(screen.queryByText(INCOME_NOT_SPLIT)).not.toBeInTheDocument());
      expect(screen.getByText('Form 121 - SSN Statement')).toBeInTheDocument();
    });

    // I20, PL-16: once a load has shown the cards, a refused packet read keeps them and shows the
    // guide by rule, with the figures of a session read the dashboard makes for it. Each test
    // starts from a good first load, since a refused first load shows no card (PL-17).
    describe('after a refused packet read', { timeout: 15_000 }, () => {
      const PACKET_OK = { session: 1, form_types: ['form_101', 'form_121'], guide: mockGuide };
      const REFUSED = { error: 'Finish your intake before preparing your forms.', page: '/intake' };
      // Tokens apart from mockGuide's (Eastern, $34.00), which the context's session carries
      const SESSION_GUIDE: GuideFacts = {
        fee: mockGuide.fee,
        amendment_fee: {
          amount: '38.00',
          source_url: 'https://www.ilnb.uscourts.gov/fee-schedule',
          effective_date: '2026-12-01',
        },
        division: 'Western',
      };
      const FORBIDDEN = { detail: 'You do not have permission to perform this action.' };
      const READ_FAILED = 'Failed to read the session for the filing guide';
      const card101 = () =>
        screen.getByRole('article', { name: FORM_TYPE_METADATA.form_101.label });

      /** The packet answers PACKET_OK on every read but the second, which is refused */
      function servePacketRefusedOnTheSecondRead() {
        let calls = 0;
        server.use(
          http.get('http://localhost:8000/api/forms/packet/', () => {
            calls += 1;
            return calls === 2
              ? HttpResponse.json(REFUSED, { status: 422 })
              : HttpResponse.json(PACKET_OK);
          })
        );
      }

      /**
       * The session read after a refusal, installed only once the first load's guide shows, so
       * the provider's own read keeps completedSession. `held` holds every reply until `release`.
       */
      function serveSessionRead({ fails = false, held = false } = {}) {
        let release = () => {};
        const gate = new Promise<void>((resolve) => {
          release = () => resolve();
        });
        const read = { count: 0, answered: false, release: () => release() };
        server.use(
          http.get('http://localhost:8000/api/intake/sessions/:id/', async () => {
            read.count += 1;
            if (held) await gate;
            read.answered = true;
            return fails
              ? HttpResponse.json(FORBIDDEN, { status: 403 })
              : HttpResponse.json({ id: 1, guide: SESSION_GUIDE });
          })
        );
        return read;
      }

      /** The first load: the guide from the packet reply, and the cards */
      async function firstLoad() {
        renderFormDashboard();
        const region = await screen.findByRole('region', { name: GUIDE_TITLE });
        expect(region).toHaveTextContent('219 South Dearborn Street');
        expect(within(region).getByText(GUIDE_SIGNING_FORMS_PACKET)).toBeInTheDocument();
        expect(within(card101()).getByRole('button', { name: 'Download' })).toBeInTheDocument();
      }

      /** A Download on the Form 101 card that succeeds, after which the dashboard reloads */
      async function downloadForm101() {
        server.use(
          http.get(
            'http://localhost:8000/api/forms/:id/download/',
            () =>
              new HttpResponse(new Uint8Array([0x25, 0x50, 0x44, 0x46, 0x2d]), {
                headers: { 'Content-Type': 'application/pdf' },
              })
          )
        );
        await userEvent.click(within(card101()).getByRole('button', { name: 'Download' }));
      }

      /** Runs a test with the browser's download calls stubbed, and puts them back after */
      async function withDownloads(run: () => Promise<void>) {
        const objectUrls = {
          createObjectURL: URL.createObjectURL,
          revokeObjectURL: URL.revokeObjectURL,
        };
        URL.createObjectURL = () => 'blob:pdf';
        URL.revokeObjectURL = () => {};
        const click = vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {});
        try {
          await run();
        } finally {
          click.mockRestore();
          URL.createObjectURL = objectUrls.createObjectURL;
          URL.revokeObjectURL = objectUrls.revokeObjectURL;
        }
      }

      /** The guide's list of editions: the list right after its lead */
      function editions(region: HTMLElement) {
        const list = within(region).getByText(GUIDE_REVISIONS_LEAD).nextElementSibling;
        expect(list?.tagName).toBe('UL');
        return Array.from(list?.children ?? []);
      }

      const regionHoldsThePacketsGuide = () =>
        waitFor(() => {
          const region = screen.getByRole('region', { name: GUIDE_TITLE });
          expect(region).toHaveTextContent('219 South Dearborn Street');
          expect(within(region).getByText(GUIDE_SIGNING_FORMS_PACKET)).toBeInTheDocument();
        });

      /** The guide by rule, with the session read's figures, beside the cards the refusal kept */
      async function expectTheGuideByRule() {
        await screen.findByText(REFUSED.error);
        await waitFor(() =>
          expect(screen.getByRole('region', { name: GUIDE_TITLE })).toHaveTextContent(
            '327 South Church Street'
          )
        );
        const region = screen.getByRole('region', { name: GUIDE_TITLE });
        const inRegion = within(region);
        expect(
          inRegion.getByText("The Chapter 7 filing fee on the court's fee schedule is $338.00.")
        ).toBeInTheDocument();
        expect(
          inRegion.getByText(
            "The court's fee schedule lists $38.00 for adding creditors after you file."
          )
        ).toBeInTheDocument();
        expect(region.textContent).not.toMatch(/\$34\.00/);
        expect(region).not.toHaveTextContent('219 South Dearborn Street');
        expect(inRegion.getByText(GUIDE_SIGNING_FORMS_REVIEW)).toBeInTheDocument();
        expect(inRegion.queryByText(GUIDE_SIGNING_FORMS_PACKET)).toBeNull();
        expect(
          inRegion.getByText(fill(GUIDE_WHEN_IN_PACKET, { form: GUIDE_SIGN_PLACES.form_103b }))
            .tagName
        ).toBe('LI');
        expect(inRegion.getByText('Or Form 103A, when it is in your packet').tagName).toBe('LI');
        expect(inRegion.getByText(GUIDE_SIGNING_SUPP_REVIEW)).toBeInTheDocument();
        // Every edition, as on Review, where PACKET_OK's own list holds two
        expect(editions(region)).toHaveLength(21);
        expect(within(card101()).getByRole('button', { name: 'Download' })).toBeInTheDocument();
      }

      it('a_refused_packet_reload_after_generate_all_shows_the_guide_from_a_session_read_by_rule', async () => {
        servePacketRefusedOnTheSecondRead();
        await firstLoad();
        serveSessionRead();

        await userEvent.click(await openGenerateAll());

        await expectTheGuideByRule();
      });

      it('a_refused_packet_read_after_a_download_shows_the_guide_from_a_session_read_by_rule', async () => {
        await withDownloads(async () => {
          servePacketRefusedOnTheSecondRead();
          await firstLoad();
          serveSessionRead();

          await downloadForm101();

          await expectTheGuideByRule();
        });
      });

      it('a_refused_packet_read_whose_session_read_fails_hides_the_guide_and_keeps_the_cards', async () => {
        const consoleError = vi.spyOn(console, 'error').mockImplementation(() => {});
        try {
          servePacketRefusedOnTheSecondRead();
          await firstLoad();
          const read = serveSessionRead({ fails: true });

          await userEvent.click(await openGenerateAll());

          await screen.findByText(REFUSED.error);
          await waitFor(() => expect(read.count).toBe(1));
          // No guide appears in the second after the read failed
          await expect(
            screen.findByRole('region', { name: GUIDE_TITLE }, { timeout: 1000 })
          ).rejects.toThrow();
          expect(consoleError.mock.calls.filter(([first]) => first === READ_FAILED)).toHaveLength(
            1
          );
          expect(within(card101()).getByRole('button', { name: 'Download' })).toBeInTheDocument();
        } finally {
          consoleError.mockRestore();
        }
      });

      it('a_later_successful_packet_read_replaces_the_by_rule_guide_with_the_packets_own', async () => {
        await withDownloads(async () => {
          servePacketRefusedOnTheSecondRead();
          await firstLoad();
          serveSessionRead();
          await userEvent.click(await openGenerateAll());
          await expectTheGuideByRule();

          await downloadForm101();

          await waitFor(() =>
            expect(screen.getByRole('region', { name: GUIDE_TITLE })).toHaveTextContent(
              '219 South Dearborn Street'
            )
          );
          const region = screen.getByRole('region', { name: GUIDE_TITLE });
          const inRegion = within(region);
          expect(inRegion.getByText(GUIDE_SIGNING_FORMS_PACKET)).toBeInTheDocument();
          expect(
            inRegion.getByText(
              "The court's fee schedule lists $34.00 for adding creditors after you file."
            )
          ).toBeInTheDocument();
          expect(inRegion.queryByText(GUIDE_SIGNING_FORMS_REVIEW)).toBeNull();
          expect(inRegion.queryByText(GUIDE_SIGNING_SUPP_REVIEW)).toBeNull();
          // The Western street prints twice (its office and its mail block), so counted, not queried
          expect(inRegion.queryAllByText('327 South Church Street')).toHaveLength(0);
          expect(region.textContent).not.toMatch(/when it is in your packet/);
          expect(editions(region)).toHaveLength(2);
        });
      });

      it('a_session_reply_landing_after_a_later_packet_read_changes_nothing', async () => {
        await withDownloads(async () => {
          servePacketRefusedOnTheSecondRead();
          await firstLoad();
          const read = serveSessionRead({ held: true });
          await userEvent.click(await openGenerateAll());
          await screen.findByText(REFUSED.error);
          expect(screen.queryByRole('region', { name: GUIDE_TITLE })).toBeNull();

          await downloadForm101();
          await regionHoldsThePacketsGuide();
          read.release();

          await waitFor(() => expect(read.answered).toBe(true));
          await expect(
            screen.findAllByText('327 South Church Street', {}, { timeout: 1000 })
          ).rejects.toThrow();
          const region = screen.getByRole('region', { name: GUIDE_TITLE });
          expect(within(region).getByText(GUIDE_SIGNING_FORMS_PACKET)).toBeInTheDocument();
          expect(region).toHaveTextContent('219 South Dearborn Street');
          // The refusal's read alone: a packet reply reads no session
          expect(read.count).toBe(1);
        });
      });

      it('a_session_read_failing_after_a_later_packet_read_changes_nothing', async () => {
        const consoleError = vi.spyOn(console, 'error').mockImplementation(() => {});
        try {
          await withDownloads(async () => {
            servePacketRefusedOnTheSecondRead();
            await firstLoad();
            const read = serveSessionRead({ fails: true, held: true });
            await userEvent.click(await openGenerateAll());
            await screen.findByText(REFUSED.error);
            expect(screen.queryByRole('region', { name: GUIDE_TITLE })).toBeNull();

            await downloadForm101();
            await regionHoldsThePacketsGuide();
            read.release();

            // The read's catch has run before anything is asserted
            await waitFor(() =>
              expect(consoleError).toHaveBeenCalledWith(READ_FAILED, expect.anything())
            );
            // The callback returns nothing, so a resolved waitFor prints plainly
            await expect(
              waitFor(
                () => {
                  expect(screen.queryByRole('region', { name: GUIDE_TITLE })).toBeNull();
                },
                { timeout: 1000 }
              )
            ).rejects.toThrow();
            const region = screen.getByRole('region', { name: GUIDE_TITLE });
            expect(within(region).getByText(GUIDE_SIGNING_FORMS_PACKET)).toBeInTheDocument();
            expect(region).toHaveTextContent('219 South Dearborn Street');
            expect(read.count).toBe(1);
          });
        } finally {
          consoleError.mockRestore();
        }
      });
    });
  });

  // ---------------------------------------------------------------------------
  // A single form refused on its card (step 3a2 spec §4.5)
  // ---------------------------------------------------------------------------

  describe('when a form’s Generate or Download is refused', { timeout: 15_000 }, () => {
    const LETTER =
      "The court form can't print the letter “ą” in “Last name”. Change it to a letter without the mark.";
    const TOO_LONG =
      '“Name of Financial Institution” is too long to fit on the court form, even in small print. Shorten it.';
    const FINISH_INTAKE = 'Finish your intake before preparing your forms.';
    const INCOME_NOT_SPLIT = 'Enter your income by source on the Income step.';
    const SERVER_FAILURE = "This form couldn't be prepared. Please try again later.";
    const GENERIC =
      'Something went wrong. Your information is safe — please try again in a moment.';
    // Form 101 is generated (id 1) and Form 121 is not, in the default handlers
    const GENERATED = 'Form 101 - Voluntary Petition';
    const PENDING = 'Form 121 - SSN Statement';

    /** The card of the form with this label, once the forms have loaded */
    async function cardOf(label: string) {
      return screen.findByRole('article', { name: label });
    }

    /** Answers each download of Form 101 in turn with these responses, the last one repeated */
    function downloads(...responses: Array<() => Response>) {
      let calls = 0;
      server.use(
        http.get('http://localhost:8000/api/forms/:id/download/', () => {
          calls += 1;
          return responses[Math.min(calls, responses.length) - 1]();
        })
      );
    }

    const refused =
      (body: Record<string, string>, status = 422) =>
      () =>
        HttpResponse.json(body, { status });

    /** Open Generate All and confirm it through the UPL notice */
    async function generateAll() {
      await userEvent.click(await screen.findByRole('button', { name: /generate all/i }));
      await userEvent.click(screen.getByRole('checkbox'));
      await userEvent.click(screen.getByRole('button', { name: /continue/i }));
    }

    /** Press one card's Generate and confirm it through the same UPL notice */
    async function generateOne(card: HTMLElement) {
      await userEvent.click(within(card).getByRole('button', { name: 'Generate' }));
      await userEvent.click(screen.getByRole('checkbox'));
      await userEvent.click(screen.getByRole('button', { name: /continue/i }));
    }

    // A pending card's Answer Questions button is its way to the fix (4a-R10)
    it('sends a pending form whose Generate was refused to the step that fixes it, by its button', async () => {
      server.use(
        http.post('http://localhost:8000/api/forms/generate/', () =>
          HttpResponse.json(
            { form_type: 'form_121', error: LETTER, step: 'debtor_info' },
            { status: 422 }
          )
        )
      );

      renderFormDashboard();
      const card = await cardOf(PENDING);
      await generateOne(card);

      expect(await within(card).findByText(LETTER)).toBeInTheDocument();
      expect(
        within(card).getByRole('button', { name: 'Go to Your Information' })
      ).toBeInTheDocument();
    });

    it('a pending card refused with no named fix shows the refusal and no button', async () => {
      server.use(
        http.post('http://localhost:8000/api/forms/generate/', () =>
          HttpResponse.json(
            { form_type: 'form_121', error: 'Demo refusal with no step.' },
            { status: 422 }
          )
        )
      );

      renderFormDashboard();
      const card = await cardOf(PENDING);
      await generateOne(card);

      expect(await within(card).findByText('Demo refusal with no step.')).toBeInTheDocument();
      expect(within(card).queryByRole('button', { name: 'Answer Questions' })).toBeNull();
      expect(within(card).getByRole('button', { name: 'Generate' })).toBeInTheDocument();
    });

    // An unfiled form's download works the means test out again, which needs income by source
    it('links a form whose download was refused to the step that fixes it', async () => {
      downloads(refused({ form_type: 'form_101', error: INCOME_NOT_SPLIT, step: 'income_info' }));

      renderFormDashboard();
      const card = await cardOf(GENERATED);
      await userEvent.click(within(card).getByRole('button', { name: 'Download' }));

      expect(await within(card).findByText(INCOME_NOT_SPLIT)).toBeInTheDocument();
      expect(within(card).getByRole('link', { name: 'Go to Income' })).toHaveAttribute(
        'href',
        '/intake?step=income_info'
      );
    });

    it('sends a pending form whose Generate was refused to the page that fixes it, by its button', async () => {
      // Line 7's "Identify who" is a filing-fee answer, which feeds Form 103B (Task 4)
      const WHO_TOO_LONG =
        '“Identify who” is too long to fit on the court form, even in small print. Shorten it.';
      server.use(
        http.get('http://localhost:8000/api/forms/packet/', () =>
          HttpResponse.json({ session: 1, form_types: ['form_101', 'form_103b'] })
        ),
        http.post('http://localhost:8000/api/forms/generate/', () =>
          HttpResponse.json(
            { form_type: 'form_103b', error: WHO_TOO_LONG, step: 'filing_fee' },
            { status: 422 }
          )
        )
      );

      renderFormDashboard();
      const card = await cardOf('Form 103B - Fee Waiver Application');
      await generateOne(card);

      expect(await within(card).findByText(WHO_TOO_LONG)).toBeInTheDocument();
      expect(within(card).getByRole('button', { name: 'Go to Filing fee' })).toBeInTheDocument();
    });

    // The context says the intake is complete, so no notice links to it; the server reopened it
    it('links a form’s refusal back to the intake when nothing above it does', async () => {
      downloads(refused({ form_type: 'form_101', error: FINISH_INTAKE, page: '/intake' }));

      renderFormDashboard();
      const card = await cardOf(GENERATED);
      await userEvent.click(within(card).getByRole('button', { name: 'Download' }));

      expect(await within(card).findByText(FINISH_INTAKE)).toBeInTheDocument();
      expect(within(card).getByRole('link', { name: 'Finish your intake' })).toHaveAttribute(
        'href',
        '/intake'
      );
      expect(screen.getAllByRole('link', { name: 'Finish your intake' })).toHaveLength(1);
    });

    // A live region announces only changes to a region already on the page
    it('shows why a download was refused, in a polite region that was on the card before it', async () => {
      // A refusal that names no fix, as a filed form's does (R46), here on a generated card
      downloads(refused({ form_type: 'form_101', error: TOO_LONG }));

      renderFormDashboard();
      const card = await cardOf(GENERATED);
      const politeRegionsBefore = Array.from(card.querySelectorAll('[aria-live="polite"]'));
      await userEvent.click(within(card).getByRole('button', { name: 'Download' }));

      const reason = await within(card).findByText(TOO_LONG);
      expect(politeRegionsBefore).toContain(reason.closest('[aria-live="polite"]'));
      expect(within(card).queryByRole('link')).not.toBeInTheDocument();
    });

    it('shows generic words, never the server’s, when a download fails on the server', async () => {
      downloads(refused({ error: SERVER_FAILURE }, 500));

      renderFormDashboard();
      const card = await cardOf(GENERATED);
      await userEvent.click(within(card).getByRole('button', { name: 'Download' }));

      expect(await within(card).findByText(GENERIC)).toBeInTheDocument();
      expect(screen.queryByText(SERVER_FAILURE)).not.toBeInTheDocument();
    });

    it('clears a form’s refusal once its Generate succeeds', async () => {
      let generateCalls = 0;
      server.use(
        http.post('http://localhost:8000/api/forms/generate/', () => {
          generateCalls += 1;
          return generateCalls === 1
            ? HttpResponse.json(
                { form_type: 'form_121', error: LETTER, step: 'debtor_info' },
                { status: 422 }
              )
            : HttpResponse.json({
                form: { id: 2, session: 1, form_type: 'form_121', status: 'generated' },
                message: 'Form generated.',
              });
        })
      );

      renderFormDashboard();
      const card = await cardOf(PENDING);
      await generateOne(card);
      await within(card).findByText(LETTER);

      await generateOne(card);

      expect(await within(card).findByRole('button', { name: 'Download' })).toBeInTheDocument();
      expect(within(card).queryByText(LETTER)).not.toBeInTheDocument();
      expect(within(card).queryByRole('link')).not.toBeInTheDocument();
    });

    it('clears a form’s refusal once its download succeeds', async () => {
      // jsdom has no object URLs and doesn't follow a download link
      const objectUrls = {
        createObjectURL: URL.createObjectURL,
        revokeObjectURL: URL.revokeObjectURL,
      };
      URL.createObjectURL = () => 'blob:pdf';
      URL.revokeObjectURL = () => {};
      const click = vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {});
      downloads(
        refused({ form_type: 'form_101', error: LETTER, step: 'debtor_info' }),
        () =>
          new HttpResponse(new Uint8Array([0x25, 0x50, 0x44, 0x46, 0x2d]), {
            headers: { 'Content-Type': 'application/pdf' },
          })
      );

      try {
        renderFormDashboard();
        const card = await cardOf(GENERATED);
        await userEvent.click(within(card).getByRole('button', { name: 'Download' }));
        await within(card).findByText(LETTER);

        await userEvent.click(within(card).getByRole('button', { name: 'Download' }));

        await waitFor(() => expect(click).toHaveBeenCalled());
        // The forms reload after a download, so the card is drawn again once they have
        await waitFor(() => {
          expect(screen.queryByText('Loading your forms...')).not.toBeInTheDocument();
          expect(screen.getByRole('article', { name: GENERATED })).toBeInTheDocument();
          expect(screen.queryByText(LETTER)).not.toBeInTheDocument();
        });
        expect(
          screen.queryByRole('link', { name: 'Go to Your Information' })
        ).not.toBeInTheDocument();
      } finally {
        click.mockRestore();
        Object.assign(URL, objectUrls);
      }
    });

    // Ruling R4-a: "Finish your intake" shows at most once, on the first block that offers it
    it('adds no second link back to the intake when a form’s refusal names it', async () => {
      server.use(
        http.get('http://localhost:8000/api/intake/sessions/:id/', () =>
          HttpResponse.json({ ...completedSession, status: 'in_progress', completed_at: null })
        )
      );
      downloads(refused({ form_type: 'form_101', error: FINISH_INTAKE, page: '/intake' }));

      renderFormDashboard();
      const card = await cardOf(GENERATED);
      await userEvent.click(within(card).getByRole('button', { name: 'Download' }));

      expect(await within(card).findByText(FINISH_INTAKE)).toBeInTheDocument();
      expect(screen.getAllByRole('link', { name: 'Finish your intake' })).toHaveLength(1);
    });

    // Ruling R4-a, in page order: Generate All's refusal sits above every card
    it('keeps "Finish your intake" on Generate All’s refusal, not on a card below it that names it too', async () => {
      server.use(
        http.post('http://localhost:8000/api/forms/generate_all/', () =>
          HttpResponse.json({ error: FINISH_INTAKE, page: '/intake' }, { status: 422 })
        )
      );
      downloads(refused({ form_type: 'form_101', error: FINISH_INTAKE, page: '/intake' }));

      renderFormDashboard();
      await generateAll();
      const wholeCall = await screen.findByRole('alert');
      const card = await cardOf(GENERATED);
      await userEvent.click(within(card).getByRole('button', { name: 'Download' }));
      await within(card).findByText(FINISH_INTAKE);

      expect(within(wholeCall).getByRole('link', { name: 'Finish your intake' })).toHaveAttribute(
        'href',
        '/intake'
      );
      expect(within(card).queryByRole('link')).not.toBeInTheDocument();
    });

    it('clears a form’s refusal once Generate All generates it', async () => {
      // The default Generate All prepares Form 101
      downloads(refused({ form_type: 'form_101', error: LETTER, step: 'debtor_info' }));

      renderFormDashboard();
      const card = await cardOf(GENERATED);
      await userEvent.click(within(card).getByRole('button', { name: 'Download' }));
      await within(card).findByText(LETTER);

      await generateAll();

      await waitFor(() => expect(within(card).queryByText(LETTER)).not.toBeInTheDocument());
      expect(within(card).queryByRole('link')).not.toBeInTheDocument();
    });

    it('shows a form’s refusal once, in Generate All’s list, when Generate All refuses it again', async () => {
      server.use(
        http.post('http://localhost:8000/api/forms/generate_all/', () =>
          HttpResponse.json({
            generated: [],
            errors: [{ form_type: 'form_101', error: LETTER, step: 'debtor_info' }],
            total_generated: 0,
            total_errors: 1,
          })
        )
      );
      downloads(refused({ form_type: 'form_101', error: LETTER, step: 'debtor_info' }));

      renderFormDashboard();
      const card = await cardOf(GENERATED);
      await userEvent.click(within(card).getByRole('button', { name: 'Download' }));
      await within(card).findByText(LETTER);

      await generateAll();
      await screen.findByText(/1 form could not be generated/);

      // A list item reads "<form>: <refusal>", so the words are matched within it
      const shown = screen.getAllByText(LETTER, { exact: false });
      expect(shown).toHaveLength(1);
      expect(shown[0].closest('li')).not.toBeNull();
      expect(screen.getAllByRole('link', { name: 'Go to Your Information' })).toHaveLength(1);
    });

    // A refusal of the whole call checked no form, so it says nothing about the card's
    it('keeps a form’s refusal when Generate All is refused as a whole', async () => {
      server.use(
        http.post('http://localhost:8000/api/forms/generate_all/', () =>
          HttpResponse.json({ error: INCOME_NOT_SPLIT, step: 'income_info' }, { status: 422 })
        )
      );
      downloads(refused({ form_type: 'form_101', error: LETTER, step: 'debtor_info' }));

      renderFormDashboard();
      const card = await cardOf(GENERATED);
      await userEvent.click(within(card).getByRole('button', { name: 'Download' }));
      await within(card).findByText(LETTER);

      await generateAll();

      const wholeCall = await screen.findByRole('alert');
      expect(within(wholeCall).getByText(INCOME_NOT_SPLIT)).toBeInTheDocument();
      expect(within(card).getByText(LETTER)).toBeInTheDocument();
      expect(within(card).getByRole('link', { name: 'Go to Your Information' })).toHaveAttribute(
        'href',
        '/intake?step=debtor_info'
      );
    });

    it('clears a form’s refusal once it is marked filed', async () => {
      downloads(refused({ form_type: 'form_101', error: LETTER, step: 'debtor_info' }));

      renderFormDashboard();
      const card = await cardOf(GENERATED);
      await userEvent.click(within(card).getByRole('button', { name: 'Download' }));
      await within(card).findByText(LETTER);

      await userEvent.click(within(card).getByRole('button', { name: 'Mark as Filed' }));

      // Marking a form filed reloads the forms, so the card is drawn again once they have
      await waitFor(() => {
        expect(screen.queryByText('Loading your forms...')).not.toBeInTheDocument();
        expect(screen.getByRole('article', { name: GENERATED })).toBeInTheDocument();
        expect(screen.queryByText(LETTER)).not.toBeInTheDocument();
      });
    });
  });

  describe('the income test on the dashboard', { timeout: 15_000 }, () => {
    const CLOSING = 'A court makes the final decision.';
    const PAIR = ['form_101', 'form_121', 'form_122a1', 'form_122a2'];
    const RESULT = 'Income test';
    const medianTable = {
      name: 'Census median income',
      effective_date: '2026-04-01',
      valid_through: '2027-03-31',
      source_url: 'https://www.justice.gov/ust/eo/bapcpa/20260401/bci_data/median_income_table.htm',
    };
    const standardsTable = {
      name: 'IRS expense standards',
      effective_date: '2026-07-15',
      valid_through: null,
      source_url: 'https://www.justice.gov/ust/means-testing/20260715',
    };
    const section104Table = {
      name: 'Bankruptcy Code dollar amounts',
      effective_date: '2025-04-01',
      valid_through: '2028-03-31',
      source_url: 'https://www.govinfo.gov/example',
    };

    /** The packet reply: the pair by default, with whatever the test adds */
    function packetWith(extra: Record<string, unknown>, formTypes: string[] = PAIR) {
      server.use(
        http.get('http://localhost:8000/api/forms/packet/', () =>
          HttpResponse.json({ session: 1, form_types: formTypes, tables: [], ...extra })
        )
      );
    }

    function storedForm(formType: string, id: number, extra: Record<string, unknown> = {}) {
      return {
        id,
        session: 1,
        form_type: formType,
        form_type_display: formType,
        status: 'generated',
        status_display: 'Generated',
        pdf_file_path: null,
        generated_by: 1,
        generated_at: '2026-01-20T10:00:00Z',
        updated_at: '2026-01-20T10:00:00Z',
        ...extra,
      };
    }

    function formsWith(...forms: unknown[]) {
      server.use(http.get('http://localhost:8000/api/forms/', () => HttpResponse.json(forms)));
    }

    /** The income test's notice, once the packet has loaded */
    function resultRegion() {
      return screen.queryByRole('status', { name: RESULT });
    }

    async function generateAll() {
      await userEvent.click(await screen.findByRole('button', { name: /generate all/i }));
      await userEvent.click(screen.getByRole('checkbox'));
      await userEvent.click(screen.getByRole('button', { name: /continue/i }));
    }

    it('names each table set in its own words', async () => {
      packetWith({ tables: [medianTable, standardsTable, section104Table] });
      renderFormDashboard();

      expect(
        await screen.findByText(
          'These forms use the median income figures the U.S. Trustee applies to cases filed on or after April 1, 2026. New figures are expected after March 31, 2027. If you file after that date, download your forms again.'
        )
      ).toBeInTheDocument();
      expect(
        screen.getByText(
          'These forms use the IRS expense standards the U.S. Trustee applies to cases filed on or after July 15, 2026.'
        )
      ).toBeInTheDocument();
      expect(
        screen.getByText(
          "These forms use the Bankruptcy Code's dollar amounts for cases filed on or after April 1, 2025. New figures are expected after March 31, 2028. If you file after that date, download your forms again."
        )
      ).toBeInTheDocument();
    });

    it('shows no sentence for a table it doesn’t know', async () => {
      packetWith({ tables: [{ ...medianTable, name: 'Some other table' }] });
      renderFormDashboard();

      await screen.findByText('Form 121 - SSN Statement');
      // UPL_FORM_DISCLAIMER also starts "These forms use", so only this notice's own words count
      expect(
        screen.queryByText(/the U\.S\. Trustee applies|dollar amounts for cases/)
      ).not.toBeInTheDocument();
    });

    it('shows the result and the pair notice when the packet holds Form 122A-2', async () => {
      packetWith({ outcome: 'presumption', family_size: 4, tables_gap: null });
      renderFormDashboard();

      await screen.findByText('Form 121 - SSN Statement');
      const region = await screen.findByRole('status', { name: RESULT });
      expect(within(region).getByText(MEANS_OUTCOME_PRESUMPTION)).toBeInTheDocument();
      expect(within(region).getByText(PRESUMPTION_INSTRUCTIONS)).toBeInTheDocument();
      expect(within(region).getAllByText(CLOSING)).toHaveLength(1);
      expect(within(region).getByText(MEANS_PAIR_NOTICE)).toBeInTheDocument();
      // The pair notice opens the block and the closing sentence ends it (H21): nothing follows it
      const paragraphs = [...region.querySelectorAll('p')].map((p) => p.textContent);
      expect(paragraphs[0]).toBe(MEANS_PAIR_NOTICE);
      expect(paragraphs[1]).toBe(MEANS_OUTCOME_PRESUMPTION);
      expect(paragraphs.at(-1)).toBe(CLOSING);
      const text = region.textContent!;
      expect(text.indexOf(CLOSING)).toBeGreaterThan(text.indexOf(PRESUMPTION_INSTRUCTIONS));
    });

    it('says the household size in the result for a result that can’t be worked out yet', async () => {
      packetWith({ outcome: 'cannot_work_out', family_size: 3, tables_gap: null });
      renderFormDashboard();

      const region = await screen.findByRole('status', { name: RESULT });
      expect(
        within(region).getByText(
          'Your income is above the median for a household of 3, so Form 122A-2 applies.'
        )
      ).toBeInTheDocument();
      expect(region).toHaveTextContent(
        "Its result can't be worked out until you answer the questions on the Form 122A-2 page."
      );
    });

    it("links the Form 122A-2 page inside the sentence when the result can't be worked out yet", async () => {
      packetWith({ outcome: 'cannot_work_out', family_size: 3, tables_gap: null });
      renderFormDashboard();

      const region = await screen.findByRole('status', { name: RESULT });
      const link = within(region).getByRole('link', { name: MEANS_PAGE_PHRASE });
      expect(link).toHaveAttribute('href', '/means-test');
      // The link is a part of the sentence, which reads whole
      expect(link.parentElement).toHaveTextContent(MEANS_OUTCOME_ANSWER_PAGE);
      expect(link.parentElement!.textContent).toBe(MEANS_OUTCOME_ANSWER_PAGE);
      // The pair notice comes before the outcome's sentences, and the closing sentence ends the block
      const paragraphs = [...region.querySelectorAll('p')].map((p) => p.textContent);
      expect(paragraphs[0]).toBe(MEANS_PAIR_NOTICE);
      expect(paragraphs.at(-1)).toBe(CLOSING);
      const text = region.textContent!;
      expect(text.indexOf(CLOSING)).toBeGreaterThan(text.indexOf(MEANS_OUTCOME_ANSWER_PAGE));
    });

    it('under a presumption, links to line 43 before the closing sentence', async () => {
      packetWith({ outcome: 'presumption', family_size: 4, tables_gap: null });
      renderFormDashboard();

      const region = await screen.findByRole('status', { name: RESULT });
      const link = within(region).getByRole('link', { name: MEANS_LINE_43_LINK });
      expect(link).toHaveAttribute('href', '/means-test#line-43');
      const text = region.textContent!;
      expect(text.indexOf(MEANS_LINE_43_LINK)).toBeGreaterThan(
        text.indexOf(PRESUMPTION_INSTRUCTIONS)
      );
      expect(text.indexOf(CLOSING)).toBeGreaterThan(text.indexOf(MEANS_LINE_43_LINK));
    });

    it.each(['cannot_work_out', 'no_presumption', 'at_or_below_median'])(
      'shows no line 43 link for any other result (%s)',
      async (outcome) => {
        packetWith({ outcome, family_size: 4, tables_gap: null });
        renderFormDashboard();

        const region = await screen.findByRole('status', { name: RESULT });
        expect(within(region).queryByRole('link', { name: MEANS_LINE_43_LINK })).toBeNull();
      }
    );

    describe('the stale-answers notice', () => {
      const LINK = 'Go to Form 122A-2: Chapter 7 Means Test Calculation';

      it('shows the stale-answers notice with a link when the answers are from an earlier month', async () => {
        packetWith({ means_debts_answered: { answered_on: '2026-09-30', now: '2026-10-16' } });
        renderFormDashboard();

        const notice = (await screen.findByText(/You answered the questions about your secured/))
          .parentElement!;
        expect(notice).toHaveTextContent(MEANS_STALE_ANSWERS.replace('{month}', 'September 2026'));
        expect(within(notice).getByRole('link', { name: LINK })).toHaveAttribute(
          'href',
          '/means-test'
        );
      });

      it.each([
        ['in the same month', { answered_on: '2026-10-01', now: '2026-10-16' }],
        ['with none', null],
      ])('shows no stale notice %s', async (_label, answered) => {
        packetWith({ means_debts_answered: answered });
        renderFormDashboard();

        await screen.findByText('Form 121 - SSN Statement');
        expect(screen.queryByText(/You answered the questions about your secured/)).toBeNull();
      });

      it('drops the stale notice when Generate All’s reload fails', async () => {
        packetThen({ means_debts_answered: { answered_on: '2026-09-30', now: '2026-10-16' } }, () =>
          HttpResponse.json({ detail: 'no' }, { status: 400 })
        );
        renderFormDashboard();
        await screen.findByText(/You answered the questions about your secured/);

        await generateAll();

        await waitFor(() => {
          expect(screen.queryByText(/You answered the questions about your secured/)).toBeNull();
        });
      });

      it('drops the stale notice when a reload after Mark as Filed fails', async () => {
        let reads = 0;
        formsWith(storedForm('form_101', 7));
        server.use(
          http.get('http://localhost:8000/api/forms/packet/', () => {
            reads += 1;
            if (reads === 1) {
              return HttpResponse.json({
                session: 1,
                form_types: PAIR,
                tables: [],
                means_debts_answered: { answered_on: '2026-09-30', now: '2026-10-16' },
              });
            }
            return HttpResponse.json({ detail: 'no' }, { status: 400 });
          }),
          http.post('http://localhost:8000/api/forms/:id/mark_filed/', () =>
            HttpResponse.json({ message: 'Marked as filed' })
          )
        );
        renderFormDashboard();
        await screen.findByText(/You answered the questions about your secured/);
        const card = await screen.findByRole('article', { name: /Form 101/ });

        await userEvent.click(within(card).getByRole('button', { name: 'Mark as Filed' }));

        await waitFor(() => {
          expect(reads).toBeGreaterThan(1);
          expect(screen.queryByText(/You answered the questions about your secured/)).toBeNull();
        });
        expect(screen.getByText(DASHBOARD_ERROR)).toBeInTheDocument();
      });
    });

    describe('where a pending card’s Answer Questions goes', () => {
      function Where() {
        const { pathname, search } = useLocation();
        return <p data-testid="where">{pathname + search}</p>;
      }

      function renderPacket(formTypes: string[], extra: Record<string, unknown> = {}) {
        packetWith({ outcome: 'cannot_work_out', family_size: 4, ...extra }, formTypes);
        formsWith();
        localStorage.setItem('current_session_id', '1');
        render(
          <MemoryRouter>
            <IntakeProvider>
              <FormDashboard />
              <Where />
            </IntakeProvider>
          </MemoryRouter>
        );
      }

      async function answerQuestionsOf(label: string, formTypes: string[]) {
        renderPacket(formTypes);
        const card = await screen.findByRole('article', { name: label });
        await userEvent.click(within(card).getByRole('button', { name: 'Answer Questions' }));
        return screen.getByTestId('where');
      }

      it("the pending 122A-2 card's Answer Questions goes to the Form 122A-2 page", async () => {
        expect(
          await answerQuestionsOf('Form 122A-2 - Means Test Expenses', PAIR)
        ).toHaveTextContent('/means-test');
      });

      it('the pending 122A-1 card goes to the Form 122A-2 page while 122A-2 is in the packet', async () => {
        expect(await answerQuestionsOf('Form 122A-1 - Means Test', PAIR)).toHaveTextContent(
          '/means-test'
        );
      });

      it('below the median the 122A-1 card offers Generate and no Answer Questions', async () => {
        renderPacket(['form_101', 'form_121', 'form_122a1']);
        const card = await screen.findByRole('article', { name: 'Form 122A-1 - Means Test' });
        expect(within(card).getByRole('button', { name: 'Generate' })).toBeInTheDocument();
        expect(within(card).queryByRole('button', { name: 'Answer Questions' })).toBeNull();
      });

      it('only the forms answerPathOf names offer Answer Questions on a pending card', async () => {
        const all = Object.keys(FORM_TYPE_METADATA);
        expect(all).toHaveLength(21);
        renderPacket(all);
        expect(await screen.findAllByRole('article')).toHaveLength(21);
        expect(screen.getAllByRole('button', { name: 'Generate' })).toHaveLength(21);
        const offering = screen
          .getAllByRole('article')
          .filter((card) => within(card).queryByRole('button', { name: 'Answer Questions' }))
          .map((card) => card.getAttribute('aria-label'));
        const expected = [
          'form_101a',
          'form_103a',
          'form_103b',
          'form_107',
          'form_108',
          'form_122a1',
          'form_122a1_supp',
          'form_122a2',
        ].map((t) => FORM_TYPE_METADATA[t as keyof typeof FORM_TYPE_METADATA].label);
        expect(new Set(offering)).toEqual(new Set(expected));
        expect(offering).toHaveLength(expected.length);
      });

      it('a 103B card answers on the Filing fee step', async () => {
        expect(
          await answerQuestionsOf('Form 103B - Fee Waiver Application', [...PAIR, 'form_103b'])
        ).toHaveTextContent('/intake?step=filing_fee');
      });
    });

    it('shows no result for a null outcome, and still shows the pair notice', async () => {
      packetWith({ outcome: null, family_size: null, tables_gap: null });
      renderFormDashboard();

      const region = await screen.findByRole('status', { name: RESULT });
      expect(within(region).getByText(MEANS_PAIR_NOTICE)).toBeInTheDocument();
      expect(within(region).queryByText(CLOSING)).not.toBeInTheDocument();
      expect(region.textContent).not.toMatch(/median|presumption/i);
    });

    // C8.2: a row saved before 3h1 has a family size but no outcome
    it('decides whether to show a result from the outcome alone, never from the family size', async () => {
      packetWith({ outcome: null, family_size: 4 });
      renderFormDashboard();

      const region = await screen.findByRole('status', { name: RESULT });
      expect(within(region).queryByText(CLOSING)).not.toBeInTheDocument();
      expect(region.textContent).not.toMatch(/household of 4/);
    });

    /** The packet reply: the first read says one thing, every later read another */
    function packetThen(first: Record<string, unknown>, later: () => Response) {
      let reads = 0;
      server.use(
        http.get('http://localhost:8000/api/forms/packet/', () => {
          reads += 1;
          if (reads === 1) {
            return HttpResponse.json({ session: 1, form_types: PAIR, tables: [], ...first });
          }
          return later();
        }),
        http.post('http://localhost:8000/api/forms/generate_all/', () =>
          HttpResponse.json({ generated: [], errors: [], total_generated: 0, total_errors: 0 })
        )
      );
    }

    it('replaces the result with the one Generate All’s reload reports', async () => {
      packetThen({ outcome: 'presumption', family_size: 4, tables_gap: null }, () =>
        HttpResponse.json({
          session: 1,
          form_types: PAIR,
          tables: [],
          outcome: 'cannot_work_out',
          family_size: 3,
          tables_gap: null,
        })
      );
      renderFormDashboard();
      const region = await screen.findByRole('status', { name: RESULT });
      expect(within(region).getByText(MEANS_OUTCOME_PRESUMPTION)).toBeInTheDocument();

      await generateAll();

      await waitFor(() => {
        expect(
          within(screen.getByRole('status', { name: RESULT })).getByText(
            'Your income is above the median for a household of 3, so Form 122A-2 applies.'
          )
        ).toBeInTheDocument();
      });
      const after = screen.getByRole('status', { name: RESULT });
      expect(within(after).queryByText(MEANS_OUTCOME_PRESUMPTION)).not.toBeInTheDocument();
      expect(within(after).getAllByText(CLOSING)).toHaveLength(1);
    });

    it('drops the result, and its closing sentence, when Generate All’s reload fails', async () => {
      packetThen({ outcome: 'presumption', family_size: 4, tables_gap: null }, () =>
        HttpResponse.json({ detail: 'no' }, { status: 400 })
      );
      renderFormDashboard();
      const region = await screen.findByRole('status', { name: RESULT });
      expect(within(region).getByText(MEANS_OUTCOME_PRESUMPTION)).toBeInTheDocument();

      await generateAll();

      await waitFor(() => {
        expect(screen.queryByText(MEANS_OUTCOME_PRESUMPTION)).not.toBeInTheDocument();
      });
      expect(screen.queryByText(CLOSING)).not.toBeInTheDocument();
      expect(screen.queryByText(PRESUMPTION_INSTRUCTIONS)).not.toBeInTheDocument();
      expect(screen.getByText(MEANS_PAIR_NOTICE)).toBeInTheDocument();
    });

    it('says a table is missing when Generate All’s reload finds one lapsed since the first read', async () => {
      packetThen({ outcome: 'cannot_work_out', family_size: 3, tables_gap: null }, () =>
        HttpResponse.json({
          session: 1,
          form_types: PAIR,
          tables: [],
          outcome: 'cannot_work_out',
          family_size: 3,
          tables_gap: 'IRS expense standards',
        })
      );
      renderFormDashboard();
      const region = await screen.findByRole('status', { name: RESULT });
      expect(region).toHaveTextContent(MEANS_OUTCOME_ANSWER_PAGE);

      await generateAll();

      await waitFor(() => {
        expect(
          within(screen.getByRole('status', { name: RESULT })).getByText(MEANS_TABLE_MISSING)
        ).toBeInTheDocument();
      });
      expect(screen.getByRole('status', { name: RESULT })).not.toHaveTextContent(
        MEANS_OUTCOME_ANSWER_PAGE
      );
    });

    it('drops the result, and its closing sentence, when a reload after Mark as Filed fails', async () => {
      let reads = 0;
      formsWith(storedForm('form_101', 7));
      server.use(
        http.get('http://localhost:8000/api/forms/packet/', () => {
          reads += 1;
          if (reads === 1) {
            return HttpResponse.json({
              session: 1,
              form_types: PAIR,
              tables: [],
              outcome: 'presumption',
              family_size: 4,
              tables_gap: null,
            });
          }
          return HttpResponse.json({ detail: 'no' }, { status: 400 });
        }),
        http.post('http://localhost:8000/api/forms/:id/mark_filed/', () =>
          HttpResponse.json({ message: 'Marked as filed' })
        )
      );
      renderFormDashboard();
      const region = await screen.findByRole('status', { name: RESULT });
      expect(within(region).getByText(MEANS_OUTCOME_PRESUMPTION)).toBeInTheDocument();
      const card = await screen.findByRole('article', { name: /Form 101/ });

      await userEvent.click(within(card).getByRole('button', { name: 'Mark as Filed' }));

      await waitFor(() => {
        expect(reads).toBeGreaterThan(1);
        expect(screen.queryByText(MEANS_OUTCOME_PRESUMPTION)).not.toBeInTheDocument();
      });
      expect(screen.queryByText(CLOSING)).not.toBeInTheDocument();
      expect(screen.queryByText(PRESUMPTION_INSTRUCTIONS)).not.toBeInTheDocument();
      expect(screen.getByText(DASHBOARD_ERROR)).toBeInTheDocument();
      expect(screen.getByText(MEANS_PAIR_NOTICE)).toBeInTheDocument();
    });

    it('shows neither the result nor the pair notice without Form 122A-2', async () => {
      packetWith({ outcome: 'at_or_below_median', family_size: 1 }, ['form_101', 'form_121']);
      renderFormDashboard();

      await screen.findByText('Form 121 - SSN Statement');
      expect(resultRegion()).toBeNull();
      expect(screen.queryByText(MEANS_PAIR_NOTICE)).not.toBeInTheDocument();
      expect(screen.queryByText(CLOSING)).not.toBeInTheDocument();
    });

    it('lists the pair’s Generate All refusals apart from the others, as information', async () => {
      const LETTER = 'The court form can’t print the letter “ą”. Change it.';
      packetWith({ outcome: 'cannot_work_out', family_size: 4 });
      server.use(
        http.post('http://localhost:8000/api/forms/generate_all/', () =>
          HttpResponse.json({
            generated: [],
            errors: [
              { form_type: 'form_122a1', error: MEANS_LINE_MISSING },
              { form_type: 'form_121', error: LETTER, step: 'debtor_info' },
              { form_type: 'form_122a2', error: MEANS_LINE_MISSING },
            ],
            total_generated: 0,
            total_errors: 3,
          })
        )
      );
      renderFormDashboard();
      await generateAll();

      const alert = await screen.findByRole('alert');
      expect(alert).toHaveTextContent(/^1 form could not be generated\./);
      expect(alert).toHaveTextContent(LETTER);
      expect(alert).not.toHaveTextContent(/Form 122A/);

      const pair = screen.getAllByText(MEANS_LINE_MISSING, { exact: false });
      expect(pair).toHaveLength(2);
      const block = pair[0].closest('[role="status"]')!;
      expect(block).toBe(pair[1].closest('[role="status"]'));
      expect(block).toHaveTextContent('Form 122A-1 - Means Test');
      expect(block).toHaveTextContent('Form 122A-2 - Means Test Expenses');
      expect(block).not.toHaveTextContent(LETTER);
    });

    it('shows no alert at all when only the pair was refused', async () => {
      packetWith({ outcome: 'cannot_work_out', family_size: 4 });
      server.use(
        http.post('http://localhost:8000/api/forms/generate_all/', () =>
          HttpResponse.json({
            generated: [],
            errors: [{ form_type: 'form_122a2', error: MEANS_LINE_MISSING }],
            total_generated: 0,
            total_errors: 1,
          })
        )
      );
      renderFormDashboard();
      await generateAll();

      await screen.findByText(MEANS_LINE_MISSING, { exact: false });
      expect(screen.queryByRole('alert')).not.toBeInTheDocument();
    });

    // A polite region inserted already holding its text isn't reliably read out, so the pair's
    // region is on the page, empty, from the start, as a card's refusal region is
    it('holds the pair’s status region on the page before Generate All runs', async () => {
      packetWith({ outcome: 'cannot_work_out', family_size: 4 });
      server.use(
        http.post('http://localhost:8000/api/forms/generate_all/', () =>
          HttpResponse.json({
            generated: [],
            errors: [{ form_type: 'form_122a2', error: MEANS_LINE_MISSING }],
            total_generated: 0,
            total_errors: 1,
          })
        )
      );
      const { container } = renderFormDashboard();
      await screen.findByText('Form 121 - SSN Statement');

      const region = container.querySelector('.form-dashboard-pair');
      expect(region).not.toBeNull();
      expect(region).toHaveAttribute('role', 'status');
      expect(region).toBeEmptyDOMElement();

      await generateAll();

      const refusal = await screen.findByText(MEANS_LINE_MISSING, { exact: false });
      // The same element, not a new one put in with the words already inside
      expect(refusal.closest('[role="status"]')).toBe(region);
    });

    // T7-R2: below the median 122A-1 has no partner, so its refusal is an error like any other
    it('puts a below-median 122A-1 refusal in the alert block, not the pair’s region', async () => {
      const LETTER = 'The court form can’t print the letter “ą”. Change it.';
      packetWith({ outcome: 'at_or_below_median', family_size: 4 }, [
        'form_101',
        'form_121',
        'form_122a1',
      ]);
      server.use(
        http.post('http://localhost:8000/api/forms/generate_all/', () =>
          HttpResponse.json({
            generated: [],
            errors: [{ form_type: 'form_122a1', error: LETTER, step: 'debtor_info' }],
            total_generated: 0,
            total_errors: 1,
          })
        )
      );
      const { container } = renderFormDashboard();
      await generateAll();

      const alert = await screen.findByRole('alert');
      expect(alert).toHaveTextContent(/^1 form could not be generated\./);
      expect(alert).toHaveTextContent('Form 122A-1 - Means Test');
      expect(alert).toHaveTextContent(LETTER);
      expect(container.querySelector('.form-dashboard-pair')).toBeEmptyDOMElement();
      expect(resultRegion()?.textContent ?? '').not.toContain(LETTER);
    });

    describe('marking the pair filed together', () => {
      const CARD_1 = 'Form 122A-1 - Means Test';
      const CARD_2 = 'Form 122A-2 - Means Test Expenses';
      const PAGE_LINK = 'Go to Form 122A-2: Chapter 7 Means Test Calculation';

      async function pressAndConfirmBoth(pressedCard: string) {
        const card = await screen.findByRole('article', { name: pressedCard });
        await userEvent.click(within(card).getByRole('button', { name: 'Mark as Filed' }));
        await userEvent.click(within(card).getByRole('button', { name: MEANS_PAIR_MARK_BOTH }));
      }

      // The body names the form whose own page or document is the gap (R10), which may be the
      // partner of the one pressed; the sentence and its link belong on that card
      it.each([
        ['form_122a2', 'form_122a1', CARD_2, CARD_1],
        ['form_122a1', 'form_122a2', CARD_1, CARD_2],
      ])(
        "the pair action's refusal shows on the card of the form it names (%s pressed, %s named)",
        async (_pressed, named, pressedCard, namedCard) => {
          packetWith({ outcome: 'cannot_work_out', family_size: 4 });
          formsWith(storedForm('form_122a1', 7), storedForm('form_122a2', 8));
          server.use(
            http.post('http://localhost:8000/api/forms/mark_pair_filed/', () =>
              HttpResponse.json(
                { form_type: named, error: MEANS_GAP_LINE_43, page: '/means-test' },
                { status: 422 }
              )
            )
          );
          renderFormDashboard();

          await pressAndConfirmBoth(pressedCard);

          const namedEl = screen.getByRole('article', { name: namedCard });
          expect(await within(namedEl).findByText(MEANS_GAP_LINE_43)).toBeInTheDocument();
          expect(within(namedEl).getByRole('link', { name: PAGE_LINK })).toHaveAttribute(
            'href',
            '/means-test'
          );
          const pressed = screen.getByRole('article', { name: pressedCard });
          expect(within(pressed).queryByText(MEANS_GAP_LINE_43)).not.toBeInTheDocument();
          expect(within(pressed).queryByRole('link')).not.toBeInTheDocument();
        }
      );

      it("a whole-call refusal shows on the card pressed, not the partner's", async () => {
        const UNFINISHED = 'Finish your intake before preparing your forms.';
        packetWith({ outcome: 'cannot_work_out', family_size: 4 });
        formsWith(storedForm('form_122a1', 7), storedForm('form_122a2', 8));
        server.use(
          http.post('http://localhost:8000/api/forms/mark_pair_filed/', () =>
            HttpResponse.json({ error: UNFINISHED }, { status: 422 })
          )
        );
        renderFormDashboard();

        await pressAndConfirmBoth(CARD_2);

        const pressed = screen.getByRole('article', { name: CARD_2 });
        expect(await within(pressed).findByText(UNFINISHED)).toBeInTheDocument();
        const partner = screen.getByRole('article', { name: CARD_1 });
        expect(within(partner).queryByText(UNFINISHED)).not.toBeInTheDocument();
      });

      // The second press succeeds, so both forms are filed; neither may keep the first press's
      // refusal or its link
      it('a pair press that succeeds clears the refusal an earlier press left on either card', async () => {
        let presses = 0;
        packetWith({ outcome: 'cannot_work_out', family_size: 4 });
        server.use(
          http.get('http://localhost:8000/api/forms/', () =>
            HttpResponse.json(
              presses >= 2
                ? [
                    storedForm('form_122a1', 7, { status: 'filed' }),
                    storedForm('form_122a2', 8, { status: 'filed' }),
                  ]
                : [storedForm('form_122a1', 7), storedForm('form_122a2', 8)]
            )
          ),
          http.post('http://localhost:8000/api/forms/mark_pair_filed/', () => {
            presses += 1;
            return presses === 1
              ? HttpResponse.json(
                  { form_type: 'form_122a2', error: MEANS_GAP_LINE_43, page: '/means-test' },
                  { status: 422 }
                )
              : HttpResponse.json({ forms: [], message: 'marked' });
          })
        );
        renderFormDashboard();

        await pressAndConfirmBoth(CARD_1);
        const named = screen.getByRole('article', { name: CARD_2 });
        expect(await within(named).findByText(MEANS_GAP_LINE_43)).toBeInTheDocument();

        await pressAndConfirmBoth(CARD_1);

        await waitFor(() => {
          for (const name of [CARD_1, CARD_2]) {
            const card = screen.getByRole('article', { name });
            expect(within(card).getByLabelText('Filed with court')).toBeInTheDocument();
            expect(within(card).queryByText(MEANS_GAP_LINE_43)).not.toBeInTheDocument();
            expect(within(card).queryByRole('link')).not.toBeInTheDocument();
          }
        });
      });

      it('marking the means pair filed together takes both forms off the pair’s list', async () => {
        packetWith({ outcome: 'cannot_work_out', family_size: 4 });
        formsWith(storedForm('form_122a1', 7), storedForm('form_122a2', 8));
        server.use(
          http.post('http://localhost:8000/api/forms/generate_all/', () =>
            HttpResponse.json({
              generated: [],
              errors: [
                { form_type: 'form_122a1', error: MEANS_GAP_LINE_43 },
                { form_type: 'form_122a2', error: MEANS_LINE_MISSING },
              ],
              total_generated: 0,
              total_errors: 2,
            })
          ),
          http.post('http://localhost:8000/api/forms/mark_pair_filed/', () =>
            HttpResponse.json({ forms: [], message: 'marked' })
          )
        );
        const { container } = renderFormDashboard();
        await generateAll();
        const block = container.querySelector('.form-dashboard-pair') as HTMLElement;
        await waitFor(() => expect(block).toHaveTextContent(MEANS_LINE_MISSING));
        expect(block).toHaveTextContent(MEANS_GAP_LINE_43);
        formsWith(
          storedForm('form_122a1', 7, { status: 'filed' }),
          storedForm('form_122a2', 8, { status: 'filed' })
        );

        await pressAndConfirmBoth(CARD_1);

        await waitFor(() => expect(block).toBeEmptyDOMElement());
        const filed = screen.getByRole('article', { name: CARD_2 });
        expect(within(filed).getByLabelText('Filed with court')).toBeInTheDocument();
      });

      it('a pair press refused again shows only the new refusal, not the earlier one on the partner', async () => {
        let presses = 0;
        packetWith({ outcome: 'cannot_work_out', family_size: 4 });
        formsWith(storedForm('form_122a1', 7), storedForm('form_122a2', 8));
        server.use(
          http.post('http://localhost:8000/api/forms/mark_pair_filed/', () => {
            presses += 1;
            return HttpResponse.json(
              {
                form_type: presses === 1 ? 'form_122a1' : 'form_122a2',
                error: presses === 1 ? MEANS_GAP_LINE_43 : MEANS_LINE_MISSING,
              },
              { status: 422 }
            );
          })
        );
        renderFormDashboard();

        await pressAndConfirmBoth(CARD_1);
        const first = screen.getByRole('article', { name: CARD_1 });
        expect(await within(first).findByText(MEANS_GAP_LINE_43)).toBeInTheDocument();

        await pressAndConfirmBoth(CARD_1);

        const second = screen.getByRole('article', { name: CARD_2 });
        expect(await within(second).findByText(MEANS_LINE_MISSING)).toBeInTheDocument();
        expect(within(first).queryByText(MEANS_GAP_LINE_43)).not.toBeInTheDocument();
      });

      it('marking both reloads the forms and shows both filed', async () => {
        let filed = false;
        packetWith({ outcome: 'cannot_work_out', family_size: 4 });
        server.use(
          http.get('http://localhost:8000/api/forms/', () =>
            HttpResponse.json(
              filed
                ? [
                    storedForm('form_122a1', 7, { status: 'filed' }),
                    storedForm('form_122a2', 8, { status: 'filed' }),
                  ]
                : [storedForm('form_122a1', 7), storedForm('form_122a2', 8)]
            )
          ),
          http.post('http://localhost:8000/api/forms/mark_pair_filed/', () => {
            filed = true;
            return HttpResponse.json({ forms: [], message: 'marked' });
          })
        );
        renderFormDashboard();

        await pressAndConfirmBoth(CARD_1);

        await waitFor(() => {
          for (const name of [CARD_1, CARD_2]) {
            const card = screen.getByRole('article', { name });
            expect(within(card).getByLabelText('Filed with court')).toBeInTheDocument();
          }
        });
      });

      // The one test that sees a wrong pairOf: the card's own test takes `pair` as a prop
      it('a filed partner that disagrees shows its notice before the card marks alone', async () => {
        let markFiledCalls = 0;
        let pairCalls = 0;
        packetWith({ outcome: 'cannot_work_out', family_size: 4 });
        formsWith(
          storedForm('form_122a1', 7),
          storedForm('form_122a2', 8, {
            status: 'filed',
            filed_before_means_test: true,
            form_type_display: 'Form 122A-2 - Chapter 7 Means Test Calculation',
          })
        );
        server.use(
          http.post('http://localhost:8000/api/forms/:id/mark_filed/', () => {
            markFiledCalls += 1;
            return HttpResponse.json({ message: 'Marked as filed.' });
          }),
          http.post('http://localhost:8000/api/forms/mark_pair_filed/', () => {
            pairCalls += 1;
            return HttpResponse.json({ forms: [], message: 'marked' });
          })
        );
        renderFormDashboard();

        const card = await screen.findByRole('article', { name: CARD_1 });
        await userEvent.click(within(card).getByRole('button', { name: 'Mark as Filed' }));

        // One name per form on the page: the partner is named as its own card is
        const group = within(card).getByRole('group', {
          name: `${CARD_2} ${MEANS_FILED_BEFORE_122A2}`,
        });
        expect(within(group).getByText(MEANS_FILED_BEFORE_122A2)).toBeInTheDocument();

        await userEvent.click(within(group).getByRole('button', { name: MEANS_PAIR_MARK_ALONE }));

        await waitFor(() => expect(markFiledCalls).toBe(1));
        expect(pairCalls).toBe(0);
      });
    });

    // The hold names no step or page: nothing the filer can do on any page lifts it (H32)
    it('a refused Mark as Filed shows on its card', async () => {
      packetWith({ outcome: 'cannot_work_out', family_size: 4 });
      // The partner is filed with no notice, so the card marks 122A-1 alone, with no confirm
      formsWith(storedForm('form_122a1', 7), storedForm('form_122a2', 8, { status: 'filed' }));
      server.use(
        http.post('http://localhost:8000/api/forms/:id/mark_filed/', () =>
          HttpResponse.json({ form_type: 'form_122a1', error: MEANS_LINE_MISSING }, { status: 422 })
        )
      );
      renderFormDashboard();

      const card = await screen.findByRole('article', { name: 'Form 122A-1 - Means Test' });
      await userEvent.click(within(card).getByRole('button', { name: 'Mark as Filed' }));

      expect(await within(card).findByText(MEANS_LINE_MISSING)).toBeInTheDocument();
      expect(within(card).queryByRole('link')).not.toBeInTheDocument();
      // Still unfiled
      expect(within(card).getByRole('button', { name: 'Mark as Filed' })).toBeInTheDocument();
      expect(within(card).queryByLabelText('Filed with court')).not.toBeInTheDocument();
    });

    // Mark as Filed on 122A-1 works the means test out again first, so the Income step's own
    // refusal can stop it, and that one names its fix
    it('a Mark as Filed refused with a fix links to it on the card', async () => {
      const NOT_SPLIT = 'Enter your income by source on the Income step.';
      packetWith({ outcome: 'cannot_work_out', family_size: 4 });
      formsWith(storedForm('form_122a1', 7), storedForm('form_122a2', 8, { status: 'filed' }));
      server.use(
        http.post('http://localhost:8000/api/forms/:id/mark_filed/', () =>
          HttpResponse.json(
            { form_type: 'form_122a1', error: NOT_SPLIT, step: 'income_info' },
            { status: 422 }
          )
        )
      );
      renderFormDashboard();

      const card = await screen.findByRole('article', { name: 'Form 122A-1 - Means Test' });
      await userEvent.click(within(card).getByRole('button', { name: 'Mark as Filed' }));

      expect(await within(card).findByText(NOT_SPLIT)).toBeInTheDocument();
      expect(within(card).getByRole('link', { name: 'Go to Income' })).toHaveAttribute(
        'href',
        '/intake?step=income_info'
      );
      expect(within(card).getByRole('button', { name: 'Mark as Filed' })).toBeInTheDocument();
    });

    it.each([
      ['form_122a2', 'Form 122A-2 - Means Test Expenses', MEANS_FILED_BEFORE_122A2],
      ['form_122a1', 'Form 122A-1 - Means Test', MEANS_FILED_BEFORE_122A1],
    ])('shows a card notice for %s filed before 3h', async (formType, label, sentence) => {
      packetWith({ outcome: 'cannot_work_out', family_size: 4 });
      formsWith(storedForm(formType, 7, { status: 'filed', filed_before_means_test: true }));
      renderFormDashboard();

      const card = await screen.findByRole('article', { name: label });
      const notice = within(card).getByText(sentence);
      expect(notice).toHaveAttribute('role', 'status');
    });

    describe('the mismatch notice', () => {
      const filed122a1 = (stored_box_2: boolean | null) =>
        storedForm('form_122a1', 7, {
          status: 'filed',
          filed_before_means_test: false,
          stored_box_2,
        });

      it('shows on a filed 122A-1 that stored box 1 while Form 122A-2 applies', async () => {
        packetWith({ outcome: 'cannot_work_out', family_size: 4 });
        formsWith(filed122a1(false));
        renderFormDashboard();

        const card = await screen.findByRole('article', { name: 'Form 122A-1 - Means Test' });
        expect(within(card).getByText(MEANS_FILED_MISMATCH)).toBeInTheDocument();
      });

      it.each([
        ['stored box 2', true],
        ['stored nothing', null],
      ])('does not show for a filed 122A-1 that %s', async (_, stored) => {
        packetWith({ outcome: 'cannot_work_out', family_size: 4 });
        formsWith(filed122a1(stored));
        renderFormDashboard();

        await screen.findByRole('article', { name: 'Form 122A-1 - Means Test' });
        expect(screen.queryByText(MEANS_FILED_MISMATCH)).not.toBeInTheDocument();
      });

      it('does not show when Form 122A-2 is not in the packet', async () => {
        packetWith({ outcome: 'at_or_below_median', family_size: 1 }, [
          'form_101',
          'form_121',
          'form_122a1',
        ]);
        formsWith(filed122a1(false));
        renderFormDashboard();

        await screen.findByRole('article', { name: 'Form 122A-1 - Means Test' });
        expect(screen.queryByText(MEANS_FILED_MISMATCH)).not.toBeInTheDocument();
      });

      it('does not show on a form filed before 3h, which has its own notice', async () => {
        packetWith({ outcome: 'cannot_work_out', family_size: 4 });
        formsWith(
          storedForm('form_122a1', 7, {
            status: 'filed',
            filed_before_means_test: true,
            stored_box_2: false,
          })
        );
        renderFormDashboard();

        const card = await screen.findByRole('article', { name: 'Form 122A-1 - Means Test' });
        expect(within(card).getByText(MEANS_FILED_BEFORE_122A1)).toBeInTheDocument();
        expect(within(card).queryByText(MEANS_FILED_MISMATCH)).not.toBeInTheDocument();
      });
    });

    it('links a pair refusal that names the Form 122A-2 page to it', async () => {
      packetWith({ outcome: 'cannot_work_out', family_size: 4 });
      server.use(
        http.post('http://localhost:8000/api/forms/generate_all/', () =>
          HttpResponse.json({
            generated: [],
            errors: [
              {
                form_type: 'form_122a2',
                error: 'Enter the amount for line 16. Enter 0 if you have none.',
                page: '/means-test',
              },
            ],
            total_generated: 0,
            total_errors: 1,
          })
        )
      );
      renderFormDashboard();
      await generateAll();

      const refusal = await screen.findByText(
        'Enter the amount for line 16. Enter 0 if you have none.',
        { exact: false }
      );
      const block = refusal.closest('[role="status"]') as HTMLElement;
      const link = within(block).getByRole('link', {
        name: 'Go to Form 122A-2: Chapter 7 Means Test Calculation',
      });
      expect(link).toHaveAttribute('href', '/means-test');
    });

    // Step 4d: Form 122A-1Supp takes Form 122A-2's place beside Form 122A-1 under the three
    // routes the Supp gives (D1), and the two are filed together (D4)
    describe('Form 122A-1 with the Supp', () => {
      const SUPP_PACKET = ['form_101', 'form_121', 'form_122a1', 'form_122a1_supp'];
      const CARD_1 = 'Form 122A-1 - Means Test';
      const SUPP_CARD = 'Form 122A-1Supp - Statement of Exemption from Presumption of Abuse';

      function renderWithWhere() {
        localStorage.setItem('current_session_id', '1');
        render(
          <MemoryRouter>
            <IntakeProvider>
              <FormDashboard />
              <WhereNow />
            </IntakeProvider>
          </MemoryRouter>
        );
      }

      async function pressAndConfirmBoth(pressedCard: string) {
        const card = await screen.findByRole('article', { name: pressedCard });
        await userEvent.click(within(card).getByRole('button', { name: 'Mark as Filed' }));
        await userEvent.click(within(card).getByRole('button', { name: MEANS_PAIR_MARK_BOTH }));
      }

      it('shows a not-consumer filer’s result and the Supp notice with no Form 122A-2', async () => {
        packetWith(
          { outcome: 'not_consumer', family_size: 4, tables_gap: null, open_on: null },
          SUPP_PACKET
        );
        renderFormDashboard();

        const region = await screen.findByRole('status', { name: RESULT });
        const paragraphs = [...region.querySelectorAll('p')].map((p) => p.textContent);
        expect(paragraphs).toEqual([MEANS_SUPP_PAIR_NOTICE, MEANS_OUTCOME_NOT_CONSUMER, CLOSING]);
        expect(within(region).queryByText(MEANS_PAIR_NOTICE)).not.toBeInTheDocument();
        expect(within(region).queryByRole('link')).not.toBeInTheDocument();
        expect(await screen.findByRole('article', { name: SUPP_CARD })).toBeInTheDocument();
        expect(screen.queryByText(/Form 122A-2/)).not.toBeInTheDocument();
      });

      it.each([
        ['veteran_exemption', [MEANS_OUTCOME_VETERAN]],
        ['military_exclusion', [MEANS_OUTCOME_MILITARY, FORM_122A1SUPP_AMENDED]],
      ])('shows the %s result under the Supp notice', async (outcome, sentences) => {
        packetWith({ outcome, family_size: 4, tables_gap: null, open_on: null }, SUPP_PACKET);
        renderFormDashboard();

        const region = await screen.findByRole('status', { name: RESULT });
        const paragraphs = [...region.querySelectorAll('p')].map((p) => p.textContent);
        expect(paragraphs).toEqual([MEANS_SUPP_PAIR_NOTICE, ...sentences, CLOSING]);
      });

      // The server ties the two (Task 6): a refusal lands on the form it names, and a press that
      // succeeds files both and clears what either card showed
      it('marks Form 122A-1 and the Supp together', async () => {
        let presses = 0;
        let markFiledCalls = 0;
        packetWith(
          { outcome: 'military_exclusion', family_size: 4, tables_gap: null, open_on: null },
          SUPP_PACKET
        );
        server.use(
          http.get('http://localhost:8000/api/forms/', () =>
            HttpResponse.json(
              presses >= 2
                ? [
                    storedForm('form_122a1', 7, { status: 'filed' }),
                    storedForm('form_122a1_supp', 9, { status: 'filed' }),
                  ]
                : [storedForm('form_122a1', 7), storedForm('form_122a1_supp', 9)]
            )
          ),
          http.post('http://localhost:8000/api/forms/:id/mark_filed/', () => {
            markFiledCalls += 1;
            return HttpResponse.json({ message: 'Marked as filed.' });
          }),
          http.post('http://localhost:8000/api/forms/mark_pair_filed/', () => {
            presses += 1;
            return presses === 1
              ? HttpResponse.json(
                  {
                    form_type: 'form_122a1_supp',
                    error: PETITION_DETAIL_DUTY_RELEASED,
                    step: 'debts',
                  },
                  { status: 422 }
                )
              : HttpResponse.json({ forms: [], message: 'marked' });
          })
        );
        renderFormDashboard();

        // Pressed on Form 122A-1, refused for the Supp's date: the sentence shows on the Supp
        await pressAndConfirmBoth(CARD_1);
        const supp = screen.getByRole('article', { name: SUPP_CARD });
        expect(await within(supp).findByText(PETITION_DETAIL_DUTY_RELEASED)).toBeInTheDocument();
        const first = screen.getByRole('article', { name: CARD_1 });
        expect(within(first).queryByText(PETITION_DETAIL_DUTY_RELEASED)).not.toBeInTheDocument();

        await pressAndConfirmBoth(SUPP_CARD);

        await waitFor(() => {
          for (const name of [CARD_1, SUPP_CARD]) {
            const card = screen.getByRole('article', { name });
            expect(within(card).getByLabelText('Filed with court')).toBeInTheDocument();
            expect(within(card).queryByText(PETITION_DETAIL_DUTY_RELEASED)).not.toBeInTheDocument();
          }
        });
        expect(presses).toBe(2);
        expect(markFiledCalls).toBe(0);
      });

      it('with the Supp as its partner, the 122A-1 card offers Generate and no Answer Questions', async () => {
        packetWith(
          { outcome: 'military_exclusion', family_size: 4, tables_gap: null, open_on: null },
          SUPP_PACKET
        );
        formsWith();
        renderWithWhere();

        const card = await screen.findByRole('article', { name: CARD_1 });
        expect(within(card).getByRole('button', { name: 'Generate' })).toBeInTheDocument();
        expect(within(card).queryByRole('button', { name: 'Answer Questions' })).toBeNull();
        const supp = screen.getByRole('article', { name: SUPP_CARD });
        expect(within(supp).getByRole('button', { name: 'Answer Questions' })).toBeInTheDocument();
      });

      // The Supp's questions are on the Amounts Owed step
      it('sends a pending Supp card’s Answer Questions to Amounts Owed', async () => {
        packetWith(
          { outcome: 'military_exclusion', family_size: 4, tables_gap: null, open_on: null },
          SUPP_PACKET
        );
        formsWith();
        renderWithWhere();

        const card = await screen.findByRole('article', { name: SUPP_CARD });
        await userEvent.click(within(card).getByRole('button', { name: 'Answer Questions' }));
        expect(screen.getByTestId('where-now')).toHaveTextContent('/intake?step=debts');
      });

      it('sends a refused Supp card to Amounts Owed', async () => {
        packetWith(
          { outcome: 'military_exclusion', family_size: 4, tables_gap: null, open_on: null },
          SUPP_PACKET
        );
        formsWith();
        server.use(
          http.post('http://localhost:8000/api/forms/generate/', () =>
            HttpResponse.json(
              { form_type: 'form_122a1_supp', error: PETITION_DETAIL_DUTY_ENDED, step: 'debts' },
              { status: 422 }
            )
          )
        );
        renderWithWhere();

        const card = await screen.findByRole('article', { name: SUPP_CARD });
        await userEvent.click(within(card).getByRole('button', { name: 'Generate' }));
        await userEvent.click(screen.getByRole('checkbox'));
        await userEvent.click(screen.getByRole('button', { name: /continue/i }));

        expect(await within(card).findByText(PETITION_DETAIL_DUTY_ENDED)).toBeInTheDocument();
        await userEvent.click(within(card).getByRole('button', { name: 'Go to Amounts Owed' }));
        expect(screen.getByTestId('where-now')).toHaveTextContent('/intake?step=debts');
      });

      it('keeps the 122A-2 pair’s notice unchanged', async () => {
        packetWith({ outcome: 'no_presumption', family_size: 4, tables_gap: null, open_on: null });
        renderFormDashboard();

        const region = await screen.findByRole('status', { name: RESULT });
        const paragraphs = [...region.querySelectorAll('p')].map((p) => p.textContent);
        expect(paragraphs).toEqual([MEANS_PAIR_NOTICE, MEANS_OUTCOME_NO_PRESUMPTION, CLOSING]);
        expect(within(region).queryByText(MEANS_SUPP_PAIR_NOTICE)).not.toBeInTheDocument();
      });

      // 4d-R27: an open answer on Amounts Owed holds the result; the Form 122A-2 page can't fix it
      it('sends a result that waits on Amounts Owed to that step', async () => {
        packetWith({
          outcome: 'cannot_work_out',
          family_size: 3,
          tables_gap: null,
          open_on: 'debts',
        });
        renderFormDashboard();

        const region = await screen.findByRole('status', { name: RESULT });
        const link = within(region).getByRole('link', { name: MEANS_DEBTS_STEP_PHRASE });
        expect(link).toHaveAttribute('href', '/intake?step=debts');
        // The link is a part of the sentence, which reads whole
        expect(link.parentElement!.textContent).toBe(MEANS_OUTCOME_ANSWER_DEBTS);
        expect(within(region).queryByText(MEANS_OUTCOME_ANSWER_PAGE)).not.toBeInTheDocument();
        for (const each of within(region).getAllByRole('link')) {
          expect(each).not.toHaveAttribute('href', '/means-test');
        }
        expect(within(region).getAllByRole('link')).toHaveLength(1);
      });

      // D11 (4d-R18): information, never a refusal
      it('tells a filed Form 122A-1 with box 2 that its partner is now the Supp', async () => {
        packetWith(
          { outcome: 'not_consumer', family_size: 4, tables_gap: null, open_on: null },
          SUPP_PACKET
        );
        formsWith(
          storedForm('form_122a1', 7, {
            status: 'filed',
            filed_before_means_test: false,
            stored_box_2: true,
          })
        );
        renderFormDashboard();

        const card = await screen.findByRole('article', { name: CARD_1 });
        expect(within(card).getByText(MEANS_FILED_BOX_2_NOW_SUPP)).toHaveAttribute(
          'role',
          'status'
        );
        expect(screen.queryByText(MEANS_FILED_MISMATCH)).not.toBeInTheDocument();
      });

      it.each([
        ['stored box 1', false, SUPP_PACKET, 'not_consumer'],
        ['while Form 122A-2 is the partner', true, PAIR, 'presumption'],
      ])(
        'tells a filed Form 122A-1 nothing about the Supp when it %s',
        async (_, stored, formTypes, outcome) => {
          packetWith({ outcome, family_size: 4, tables_gap: null, open_on: null }, formTypes);
          formsWith(
            storedForm('form_122a1', 7, {
              status: 'filed',
              filed_before_means_test: false,
              stored_box_2: stored,
            })
          );
          renderFormDashboard();

          await screen.findByRole('article', { name: CARD_1 });
          expect(screen.queryByText(MEANS_FILED_BOX_2_NOW_SUPP)).not.toBeInTheDocument();
        }
      );

      it('shows the filed-before notice instead when both apply', async () => {
        packetWith(
          { outcome: 'not_consumer', family_size: 4, tables_gap: null, open_on: null },
          SUPP_PACKET
        );
        formsWith(
          storedForm('form_122a1', 7, {
            status: 'filed',
            filed_before_means_test: true,
            stored_box_2: true,
          })
        );
        renderFormDashboard();

        const card = await screen.findByRole('article', { name: CARD_1 });
        expect(within(card).getByText(MEANS_FILED_BEFORE_122A1)).toBeInTheDocument();
        expect(within(card).queryByText(MEANS_FILED_BOX_2_NOW_SUPP)).not.toBeInTheDocument();
      });

      // T7-H1: the filed 122A-1's notice is shown on the Supp's card before it marks alone
      it('shows the box 2 notice before the Supp marks alone after a filed 122A-1', async () => {
        const markedIds: string[] = [];
        let pairCalls = 0;
        packetWith(
          { outcome: 'not_consumer', family_size: 4, tables_gap: null, open_on: null },
          SUPP_PACKET
        );
        formsWith(
          storedForm('form_122a1', 7, {
            status: 'filed',
            filed_before_means_test: false,
            stored_box_2: true,
          }),
          storedForm('form_122a1_supp', 9)
        );
        server.use(
          http.post('http://localhost:8000/api/forms/:id/mark_filed/', ({ params }) => {
            markedIds.push(String(params.id));
            return HttpResponse.json({ message: 'Marked as filed.' });
          }),
          http.post('http://localhost:8000/api/forms/mark_pair_filed/', () => {
            pairCalls += 1;
            return HttpResponse.json({ forms: [], message: 'marked' });
          })
        );
        renderFormDashboard();

        const card = await screen.findByRole('article', { name: SUPP_CARD });
        await userEvent.click(within(card).getByRole('button', { name: 'Mark as Filed' }));

        const group = within(card).getByRole('group', {
          name: `${CARD_1} ${MEANS_FILED_BOX_2_NOW_SUPP}`,
        });
        expect(within(group).getByText(MEANS_FILED_BOX_2_NOW_SUPP)).toBeInTheDocument();

        await userEvent.click(within(group).getByRole('button', { name: MEANS_PAIR_MARK_ALONE }));

        // The Supp (id 9) is marked, never the filed 122A-1 (id 7)
        await waitFor(() => expect(markedIds).toEqual(['9']));
        expect(pairCalls).toBe(0);
      });
    });
  });
});
