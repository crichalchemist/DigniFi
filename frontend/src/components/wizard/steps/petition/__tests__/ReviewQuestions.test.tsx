import { useState } from 'react';
import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { vi } from 'vitest';
import { axe } from 'vitest-axe';
import { ReviewQuestions } from '../ReviewQuestions';
import {
  DELETE_HIDDEN,
  FORM_101_SAYS,
  HIDDEN_ANSWERS,
  REVIEW_COUNSELING_180,
  REVIEW_COUNSELING_HEADING,
  REVIEW_COUNSELING_LIST,
  REVIEW_COUNSELING_LIST_LINK,
  REVIEW_COUNSELING_NOT_YET,
  REVIEW_COUNSELING_NOT_YET_NOTE,
  REVIEW_EXIGENT_SHEET,
  REVIEW_FRAUD_FRAMING,
  REVIEW_NOT_REQUIRED_FRAMING,
  REVIEW_PREPARER_PRINTS,
  SHOW_HIDDEN,
  UST_COUNSELING_AGENCIES_URL,
} from '../../../../../constants/copy';
import { UPL_FORM_GENERATION_CONFIRMATION } from '../../../../../constants/upl';
import {
  FORM_101_LINE_15,
  FORM_101_LINE_15_ACTIVE_DUTY,
  FORM_101_LINE_15_CERTIFICATE,
  FORM_101_LINE_15_CERTIFICATE_NOTE,
  FORM_101_LINE_15_DISABILITY,
  FORM_101_LINE_15_EXIGENT,
  FORM_101_LINE_15_EXIGENT_NOTE,
  FORM_101_LINE_15_EXIGENT_SHEET,
  FORM_101_LINE_15_INCAPACITY,
  FORM_101_LINE_15_LEAD,
  FORM_101_LINE_15_MOTION,
  FORM_101_LINE_15_NO_CERTIFICATE,
  FORM_101_LINE_15_NO_CERTIFICATE_NOTE,
  FORM_101_LINE_15_NOT_REQUIRED,
  FORM_101_PAGE_8_AWARE_CONSEQUENCES,
  FORM_101_PAGE_8_AWARE_FRAUD,
  FORM_101_PAGE_8_FORM_119,
  FORM_101_PAGE_8_HEADING,
  FORM_101_PAGE_8_PAID_PREPARER,
  FORM_101_PAGE_8_PREPARER_NAME,
} from '../../../../../constants/formText';
import { PETITION_TEXT_LIMITS } from '../../../../../constants/petitionLimits';
import type { PetitionAnswers } from '../../../../../types/api';

/** The block with the wizard's state around it, so pressing and typing behave as on Review */
function Harness({
  initial = {},
  onChange,
}: {
  initial?: PetitionAnswers;
  onChange?: (next: PetitionAnswers) => void;
}) {
  const [answers, setAnswers] = useState<PetitionAnswers>(initial);
  return (
    <main>
      <ReviewQuestions
        answers={answers}
        onChange={(next) => {
          onChange?.(next);
          setAnswers(next);
        }}
      />
    </main>
  );
}

const radio = (name: string, value: string) =>
  document.querySelector(`input[name="${name}"][value="${value}"]`) as HTMLInputElement;

const acknowledgmentBox = () =>
  document.querySelector(
    'input[type=checkbox][name="upl_acknowledged"][value="yes"]'
  ) as HTMLInputElement;

const allRadios = () =>
  Array.from(document.querySelectorAll<HTMLInputElement>('input[type=radio]'));

/** A fieldset by the start of its legend: the required mark adds words after the question */
const groupNamed = (question: string) =>
  screen.getByRole('group', { name: (name) => name.startsWith(question) });

/** True when `a` comes before `b` in the page */
const before = (a: Element, b: Element) =>
  Boolean(a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING);

/** The panel a choice's summary describes, found by the id its summary names */
const panelOf = (choiceText: string) => {
  const target = screen.getByText(choiceText);
  const summary = Array.from(document.querySelectorAll('summary')).find(
    (candidate) => candidate.getAttribute('aria-describedby') === target.id
  );
  return summary!.closest('details') as HTMLDetailsElement;
};

describe('ReviewQuestions', () => {
  it('nothing_is_preselected_and_line_15_carries_no_required_mark', () => {
    render(<Harness />);
    expect(allRadios().some((r) => r.checked)).toBe(false);
    for (const name of ['aware_consequences', 'aware_fraud', 'paid_preparer']) {
      for (const value of ['no', 'yes']) {
        expect(radio(name, value)).toHaveAttribute('aria-required', 'true');
      }
    }
    for (const value of ['certificate', 'no_certificate', 'exigent', 'not_required', 'not_yet']) {
      expect(radio('credit_counseling', value)).not.toHaveAttribute('aria-required');
    }
    expect(within(groupNamed(FORM_101_LINE_15)).queryByLabelText('required')).toBeNull();
  });

  it('the_exigent_choice_shows_the_forms_sheet_sentence_and_asks_nothing_more', () => {
    render(<Harness initial={{ credit_counseling: 'exigent' }} />);
    for (const sentence of [FORM_101_LINE_15_EXIGENT_SHEET, REVIEW_EXIGENT_SHEET]) {
      const shown = screen.getByText(sentence);
      expect(shown.closest('details')).toBeNull();
      expect(shown).toBeVisible();
    }
    expect(screen.queryByRole('textbox')).toBeNull();
  });

  it('a_reason_kept_under_another_choice_waits_behind_the_hidden_line_and_delete_clears_it', async () => {
    const onChange = vi.fn();
    const { unmount } = render(
      <Harness
        initial={{ credit_counseling: 'certificate', not_required_reason: 'incapacity' }}
        onChange={onChange}
      />
    );
    expect(screen.getByText(HIDDEN_ANSWERS)).toBeInTheDocument();
    expect(radio('not_required_reason', 'incapacity')).toBeNull();
    await userEvent.click(
      screen.getByRole('button', { name: `${FORM_101_LINE_15_NOT_REQUIRED} ${DELETE_HIDDEN}` })
    );
    expect(onChange).toHaveBeenLastCalledWith(
      expect.objectContaining({ credit_counseling: 'certificate', not_required_reason: null })
    );
    expect(screen.queryByText(HIDDEN_ANSWERS)).toBeNull();
    unmount();

    // With line 15 unanswered the reason is still not asked: it waits behind the same line
    render(<Harness initial={{ not_required_reason: 'incapacity' }} />);
    expect(screen.getByText(HIDDEN_ANSWERS)).toBeInTheDocument();
    expect(radio('not_required_reason', 'incapacity')).toBeNull();
  });

  it('a_name_kept_under_no_waits_behind_the_hidden_line_and_delete_clears_it_on_the_next_save', async () => {
    const onChange = vi.fn();
    const { unmount } = render(
      <Harness
        initial={{ paid_preparer: 'no', preparer_name: 'Demo Typing Service' }}
        onChange={onChange}
      />
    );
    expect(screen.getByText(HIDDEN_ANSWERS)).toBeInTheDocument();
    expect(screen.queryByRole('textbox')).toBeNull();
    await userEvent.click(
      screen.getByRole('button', { name: `${FORM_101_PAGE_8_PAID_PREPARER} ${DELETE_HIDDEN}` })
    );
    expect(onChange).toHaveBeenLastCalledWith(
      expect.objectContaining({ paid_preparer: 'no', preparer_name: null })
    );
    unmount();

    render(<Harness initial={{ preparer_name: 'Demo Typing Service' }} />);
    expect(screen.getByText(HIDDEN_ANSWERS)).toBeInTheDocument();
    expect(screen.queryByRole('textbox')).toBeNull();
  });

  it('show_keeps_a_hidden_block_open_for_the_visit', async () => {
    // The name under No: after Show the box shows, and emptying it never unmounts it mid-typing
    const { unmount } = render(
      <Harness initial={{ paid_preparer: 'no', preparer_name: 'Demo Typing Service' }} />
    );
    await userEvent.click(
      screen.getByRole('button', { name: `${FORM_101_PAGE_8_PAID_PREPARER} ${SHOW_HIDDEN}` })
    );
    const box = screen.getByRole('textbox', { name: FORM_101_PAGE_8_PREPARER_NAME });
    expect(box).toHaveValue('Demo Typing Service');
    // The Form 119 sentence stays under Yes only, even while Show keeps the box open (PL-16)
    expect(screen.queryByText(FORM_101_PAGE_8_FORM_119)).toBeNull();
    await userEvent.clear(box);
    expect(screen.getByRole('textbox', { name: FORM_101_PAGE_8_PREPARER_NAME })).toHaveValue('');
    unmount();

    // The reason under another choice: after Show the three reasons show, and stay when another
    // line 15 answer is chosen
    render(
      <Harness initial={{ credit_counseling: 'certificate', not_required_reason: 'incapacity' }} />
    );
    await userEvent.click(
      screen.getByRole('button', { name: `${FORM_101_LINE_15_NOT_REQUIRED} ${SHOW_HIDDEN}` })
    );
    expect(allRadios().filter((r) => r.name === 'not_required_reason')).toHaveLength(3);
    expect(radio('not_required_reason', 'incapacity')).toBeChecked();
    await userEvent.click(radio('credit_counseling', 'exigent'));
    expect(radio('credit_counseling', 'exigent')).toBeChecked();
    expect(allRadios().filter((r) => r.name === 'not_required_reason')).toHaveLength(3);
    expect(radio('not_required_reason', 'incapacity')).toBeChecked();
  });

  it('two_hidden_lines_name_their_show_and_delete_buttons_apart', () => {
    // Both kept answers wait at once: each button carries its own question's words, so a screen
    // reader can tell the two Shows and the two Deletes apart
    render(
      <Harness
        initial={{
          credit_counseling: 'certificate',
          not_required_reason: 'incapacity',
          paid_preparer: 'no',
          preparer_name: 'Demo Typing Service',
        }}
      />
    );
    expect(screen.getAllByText(HIDDEN_ANSWERS)).toHaveLength(2);
    for (const action of [SHOW_HIDDEN, DELETE_HIDDEN]) {
      const reason = screen.getByRole('button', {
        name: `${FORM_101_LINE_15_NOT_REQUIRED} ${action}`,
      });
      const name = screen.getByRole('button', {
        name: `${FORM_101_PAGE_8_PAID_PREPARER} ${action}`,
      });
      expect(reason).not.toBe(name);
      expect(reason).toHaveTextContent(action);
      expect(name).toHaveTextContent(action);
    }
  });

  it('each_form_101_says_panel_is_collapsed_and_holds_its_own_choices_note', () => {
    render(<Harness initial={{ credit_counseling: 'not_required' }} />);
    const summaries = Array.from(document.querySelectorAll('summary'));
    expect(summaries).toHaveLength(4);
    for (const summary of summaries) {
      expect(summary.closest('details')).not.toHaveAttribute('open');
      expect(summary).toHaveTextContent(FORM_101_SAYS);
    }
    const ids = summaries.map((summary) => summary.getAttribute('aria-describedby'));
    expect(new Set(ids).size).toBe(4);

    const body = (details: HTMLElement) => details.querySelector('blockquote')!;
    expect(body(panelOf(FORM_101_LINE_15_CERTIFICATE))).toHaveTextContent(
      FORM_101_LINE_15_CERTIFICATE_NOTE
    );
    expect(body(panelOf(FORM_101_LINE_15_NO_CERTIFICATE))).toHaveTextContent(
      FORM_101_LINE_15_NO_CERTIFICATE_NOTE
    );
    expect(
      Array.from(body(panelOf(FORM_101_LINE_15_EXIGENT)).querySelectorAll('p')).map(
        (p) => p.textContent
      )
    ).toEqual(FORM_101_LINE_15_EXIGENT_NOTE);
    const motion = panelOf(FORM_101_LINE_15_NOT_REQUIRED);
    expect(body(motion)).toHaveTextContent(FORM_101_LINE_15_MOTION);

    // The motion sentence sits below the three reasons, which read in the form's order
    const reasons = allRadios().filter((r) => r.name === 'not_required_reason');
    expect(reasons.map((r) => r.value)).toEqual(['incapacity', 'disability', 'active_duty']);
    expect(before(reasons[2], motion)).toBe(true);
    expect(reasons.map((r) => r.closest('label')!.textContent)).toEqual([
      FORM_101_LINE_15_INCAPACITY,
      FORM_101_LINE_15_DISABILITY,
      FORM_101_LINE_15_ACTIVE_DUTY,
    ]);
  });

  it('the_choices_carry_the_forms_words_in_the_forms_order', () => {
    render(<Harness initial={{ paid_preparer: 'yes' }} />);
    const line15 = groupNamed(FORM_101_LINE_15);
    const choices = within(line15)
      .getAllByRole('radio')
      .filter((r) => (r as HTMLInputElement).name === 'credit_counseling') as HTMLInputElement[];
    expect(choices.map((r) => r.value)).toEqual([
      'certificate',
      'no_certificate',
      'exigent',
      'not_required',
      'not_yet',
    ]);
    const words = [
      FORM_101_LINE_15_CERTIFICATE,
      FORM_101_LINE_15_NO_CERTIFICATE,
      FORM_101_LINE_15_EXIGENT,
      FORM_101_LINE_15_NOT_REQUIRED,
      REVIEW_COUNSELING_NOT_YET,
    ];
    choices.forEach((choice, index) => expect(choice).toHaveAccessibleName(words[index]));

    // The four form choices, then the group's one separator, then the app's own choice
    const separator = within(line15).getByRole('separator');
    expect(within(line15).getAllByRole('separator')).toHaveLength(1);
    expect(before(choices[3], separator)).toBe(true);
    expect(before(separator, choices[4])).toBe(true);

    for (const question of [
      FORM_101_PAGE_8_AWARE_CONSEQUENCES,
      FORM_101_PAGE_8_AWARE_FRAUD,
      FORM_101_PAGE_8_PAID_PREPARER,
    ]) {
      const [no, yes] = within(groupNamed(question)).getAllByRole('radio');
      expect(no).toHaveAccessibleName('No');
      expect(yes).toHaveAccessibleName('Yes');
      expect(before(no, yes)).toBe(true);
    }
    expect(screen.getByRole('textbox', { name: FORM_101_PAGE_8_PREPARER_NAME })).toHaveAttribute(
      'maxLength',
      String(PETITION_TEXT_LIMITS.preparer_name)
    );
  });

  it('the_block_shows_the_approved_words_in_page_order', async () => {
    const { unmount } = render(<Harness initial={{ credit_counseling: 'not_required' }} />);
    const heading = screen.getByRole('heading', { name: REVIEW_COUNSELING_HEADING });
    const info = [REVIEW_COUNSELING_180, REVIEW_COUNSELING_LIST].map((text) =>
      screen.getByText(text)
    );
    const link = screen.getByRole('link', { name: REVIEW_COUNSELING_LIST_LINK });
    expect(link).toHaveAttribute('href', UST_COUNSELING_AGENCIES_URL);
    // opens apart, so leaving for justice.gov never unmounts the wizard and drops an unsaved answer
    expect(link).toHaveAttribute('target', '_blank');
    expect(link).toHaveAttribute('rel', 'noopener noreferrer');
    // The first "Form 101 says:" is the paragraph above the lead; the other four are summaries
    const says = screen.getAllByText(FORM_101_SAYS)[0];
    expect(says.tagName).toBe('P');
    const lead = FORM_101_LINE_15_LEAD.map((text) => screen.getByText(text));
    const line15 = groupNamed(FORM_101_LINE_15);
    for (const earlier of [heading, ...info, link]) expect(before(earlier, says)).toBe(true);
    expect(before(says, lead[0])).toBe(true);
    expect(before(lead[0], lead[1])).toBe(true);
    expect(before(lead[1], line15)).toBe(true);
    expect(line15.contains(lead[1])).toBe(false);

    // The exigent sentences stay outside the panel; the framing sits directly above the reasons
    expect(screen.getByText(FORM_101_LINE_15_EXIGENT_SHEET).closest('details')).toBeNull();
    const framing = screen.getByText(REVIEW_NOT_REQUIRED_FRAMING);
    expect(framing.nextElementSibling).toContainElement(radio('not_required_reason', 'incapacity'));

    // not_yet follows the separator, with its note under it
    const notYet = radio('credit_counseling', 'not_yet');
    const note = screen.getByText(REVIEW_COUNSELING_NOT_YET_NOTE);
    expect(before(within(line15).getByRole('separator'), notYet)).toBe(true);
    expect(before(notYet, note)).toBe(true);

    // Page 8: its heading, then the fraud framing between the fraud and the preparer questions
    const page8 = screen.getByRole('heading', { name: FORM_101_PAGE_8_HEADING });
    const fraud = groupNamed(FORM_101_PAGE_8_AWARE_FRAUD);
    const paid = groupNamed(FORM_101_PAGE_8_PAID_PREPARER);
    const fraudFraming = screen.getByText(REVIEW_FRAUD_FRAMING);
    expect(before(line15, page8)).toBe(true);
    expect(before(page8, groupNamed(FORM_101_PAGE_8_AWARE_CONSEQUENCES))).toBe(true);
    expect(before(fraud, fraudFraming)).toBe(true);
    expect(before(fraudFraming, paid)).toBe(true);
    expect(fraud.contains(fraudFraming)).toBe(false);
    unmount();

    // The name box and the Form 119 sentence show under Yes only; the print fact shows whatever is
    // chosen, after the preparer's fieldset (PL-16)
    for (const [choice, shown] of [
      [undefined, false],
      ['no', false],
      ['yes', true],
    ] as const) {
      const { unmount: leave } = render(<Harness initial={{ paid_preparer: choice }} />);
      expect(!!screen.queryByRole('textbox', { name: FORM_101_PAGE_8_PREPARER_NAME })).toBe(shown);
      expect(!!screen.queryByText(FORM_101_PAGE_8_FORM_119)).toBe(shown);
      expect(
        before(groupNamed(FORM_101_PAGE_8_PAID_PREPARER), screen.getByText(REVIEW_PREPARER_PRINTS))
      ).toBe(true);
      expect(groupNamed(FORM_101_PAGE_8_PAID_PREPARER)).not.toContainElement(
        screen.getByText(REVIEW_PREPARER_PRINTS)
      );
      leave();
    }

    // The acknowledgment is the last block, after the preparer's print fact
    const { unmount: last } = render(<Harness />);
    expect(before(screen.getByText(REVIEW_PREPARER_PRINTS), acknowledgmentBox())).toBe(true);
    last();
  });

  it('no_sentence_says_dignifi_charges_or_prepares_form_119', () => {
    render(<Harness initial={{ paid_preparer: 'yes', credit_counseling: 'exigent' }} />);
    const text = document.body.textContent ?? '';
    expect(text).not.toMatch(/(does not|doesn['’]t|never) charge/i);
    expect(text).not.toMatch(
      /(does not|doesn['’]t|never) prepare(s)? (the )?(Form|Official Form) 119/i
    );
    expect(text).not.toMatch(/DigniFi (prepares|writes|fills out) (the |your )?(Form )?119/i);
  });

  it('has_no_axe_violations', async () => {
    const answered: PetitionAnswers = {
      credit_counseling: 'not_required',
      not_required_reason: 'disability',
      aware_consequences: 'yes',
      aware_fraud: 'no',
      paid_preparer: 'yes',
      preparer_name: 'Demo Typing Service',
      upl_acknowledged: 'yes',
    };
    for (const initial of [{}, answered]) {
      const { container, unmount } = render(<Harness initial={initial} />);
      expect(await axe(container)).toHaveNoViolations();
      unmount();
    }
  });

  it('the_acknowledgment_starts_unticked_and_is_required', () => {
    render(<Harness />);
    const box = screen.getByRole('checkbox', {
      name: (name) => name.startsWith(UPL_FORM_GENERATION_CONFIRMATION),
    });
    expect(box).toBe(acknowledgmentBox());
    expect(box).not.toBeChecked();
    expect(box).toHaveAttribute('aria-required', 'true');
  });

  it('ticking_and_unticking_the_acknowledgment', async () => {
    const onChange = vi.fn();
    render(<Harness initial={{ aware_fraud: 'no' }} onChange={onChange} />);
    await userEvent.click(acknowledgmentBox());
    expect(onChange).toHaveBeenLastCalledWith({ aware_fraud: 'no', upl_acknowledged: 'yes' });
    await userEvent.click(acknowledgmentBox());
    expect(onChange).toHaveBeenLastCalledWith({ aware_fraud: 'no', upl_acknowledged: null });
  });
});
