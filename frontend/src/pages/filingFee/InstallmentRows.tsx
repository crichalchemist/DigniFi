import { Link } from 'react-router-dom';
import { Button, FormField } from '../../components/common';
import {
  COURT_ADMIN_ORDERS_URL,
  COURT_FEES_URL,
  COURT_INSTALLMENT_INFO_URL,
  FEE_120_DAYS,
  FEE_AMOUNT,
  FEE_COURT_CLOSES,
  FEE_INSTALLMENT_ADD,
  FEE_INSTALLMENT_INTRO,
  FEE_INSTALLMENT_LATER,
  FEE_INSTALLMENT_REMOVE,
  FEE_INSTALLMENT_ROW,
  FEE_NO_FEE,
  FEE_PAST_DATE_FILED,
  FEE_ROW_DATE_PAST,
  FEE_TERMS_FEES_PAGE,
  FEE_TERMS_JUDGE,
  FEE_TERMS_NOT_CHECKED,
  FEE_TERMS_READ,
  FEE_TERMS_RULE,
  FORM_103A_SAYS,
} from '../../constants/copy';
import {
  FORM_101_DATE_FORMAT,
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
} from '../../constants/formText';
import type { FilingFeeAmount } from '../../types/api';
import { isPlainAmount } from '../../components/wizard/steps/affairs/affairsGaps';
import { fill } from '../../components/wizard/steps/assets/assetGaps';
import {
  cents,
  money,
  scheduleGaps,
  sentInstallments,
  type InstallmentRow,
} from './installmentGaps';

/**
 * The server's refusals from the last save's 400, built by the page: a row's by its `_key` (the
 * save's `keys` turn the server's index into the screen row), the whole schedule's apart. All of
 * it clears when the next save is sent; a row's also clears once that row changes (Ruling 4h-16).
 */
export type ServerGaps = { byKey: Record<string, string[]>; total: string[] };

interface InstallmentRowsProps {
  rows: InstallmentRow[];
  onRowsChange: (rows: InstallmentRow[]) => void;
  fee: FilingFeeAmount | null;
  // The server's day, ISO; the browser clock is never read (R-32)
  fillDate: string;
  serverGaps: ServerGaps;
  // Form 103A is filed and the schedule is as it loaded: no reason shows (FR-1 (c), H14)
  hideReasons?: boolean;
  // The schedule is the stored one, as it loaded: only then does a past date name Mark as Filed (R25)
  storedUnchanged?: boolean;
  newKey: () => string;
}

// Form 103A has four rows
const MAX_ROWS = 4;
const WITH_PETITION = 'with_petition';
// The past-date reason with any payment number, as the server fills it
const PAST_DATE_REASON = new RegExp(
  `^${FEE_ROW_DATE_PAST.replace(/[.*+?^$()|[\]\\]/g, '\\$&').replace('{n}', '\\d+')}$`
);
// The sentence's words that link the dashboard
const COURT_FORMS_PHRASE = 'Your Court Forms';

/** An approved sentence whose words `phrase` link its source, a court page (OC §2.2) */
function Linked({ sentence, phrase, href }: { sentence: string; phrase: string; href: string }) {
  const [before, after] = sentence.split(phrase);
  return (
    <p>
      {before}
      <a href={href} target="_blank" rel="noopener noreferrer">
        {phrase}
      </a>
      {after}
    </p>
  );
}

/**
 * Form 103A's payment schedule on the Filing fee step, under "installments" (R-33): the form's
 * words, each row with its first gap beside it, the total and the fee, the court's terms as
 * information (never compared with the rows, R-46), then the form's Part 2. The schedule is checked
 * on every render against the server's day and fee, as the server checks it (H3).
 */
export function InstallmentRows({
  rows,
  onRowsChange,
  fee,
  fillDate,
  serverGaps,
  hideReasons = false,
  storedUnchanged = false,
  newKey,
}: InstallmentRowsProps) {
  const { sent, keys } = sentInstallments(rows);
  const gaps = hideReasons ? [] : scheduleGaps(sent ?? [], fillDate, fee?.amount ?? null);
  // A row gap's index is the row sent; keys[i] names the screen row it came from (R-35)
  const rowGaps = new Map<string, string>();
  for (const gap of gaps) if (gap.row !== null) rowGaps.set(keys[gap.row], gap.message);
  // While no fee is in force its sentence already stands in the fee's place: shown once
  const wholeGaps = gaps
    .filter((gap) => gap.row === null && !(fee === null && gap.message === FEE_NO_FEE))
    .map((gap) => gap.message);
  // With no fee in force that sentence is the whole reason that holds the step, so it can take focus
  const noFeeHolds =
    fee === null && gaps.some((gap) => gap.row === null && gap.message === FEE_NO_FEE);
  const typed = (sent ?? []).map((row) => row.amount).filter((amount) => amount !== '');
  const total =
    typed.length > 0 && typed.every(isPlainAmount)
      ? typed.reduce((sum, amount) => sum + cents(amount), 0)
      : null;

  // The way out of a past date shows once, under the first payment whose reason is that one, and
  // only for the stored schedule, unchanged (R25). A server reason follows a sent schedule, which
  // ends that, so only this check's reasons are read.
  const pastIndex =
    hideReasons || !storedUnchanged
      ? -1
      : rows.findIndex((row) => PAST_DATE_REASON.test(rowGaps.get(row._key) ?? ''));
  const [filedBefore, filedAfter] = FEE_PAST_DATE_FILED.split(COURT_FORMS_PHRASE);

  const change = (index: number, changes: Partial<InstallmentRow>) =>
    onRowsChange(rows.map((row, i) => (i === index ? { ...row, ...changes } : row)));

  return (
    <section className="installment-schedule" aria-labelledby="installment-schedule-title">
      <h4 id="installment-schedule-title">{FORM_103A_TITLE}</h4>
      <p>{FORM_103A_PART_1}</p>
      <p>{FEE_INSTALLMENT_INTRO}</p>
      <p>{FEE_INSTALLMENT_LATER}</p>
      <p>{FORM_103A_LINE_2}</p>
      <Linked sentence={FEE_COURT_CLOSES} phrase="its orders" href={COURT_ADMIN_ORDERS_URL} />
      <p>{FORM_103A_LINE_2_DEADLINE}</p>

      <p className="form-label">{FORM_103A_YOU_PROPOSE}</p>
      {rows.map((row, index) => {
        const n = String(index + 1);
        const reasons = [rowGaps.get(row._key), ...(serverGaps.byKey[row._key] ?? [])].filter(
          (reason): reason is string => reason !== undefined
        );
        const reasonId = `installment_${index}_reason`;
        const reason = reasons.length > 0 ? reasonId : undefined;
        const dateName = `installment_${index}_date`;
        const dateHelp = `field-${dateName}-help`;
        // Payment 1's one "when" (R-11, H10): neither while `on` is left out
        const onPetition = index === 0 && row.on === WITH_PETITION;
        const dateChosen = index > 0 || (row.on !== undefined && !onPetition);
        return (
          <fieldset key={row._key} className="border rounded p-4 mb-4">
            <legend className="form-label">{fill(FEE_INSTALLMENT_ROW, { n })}</legend>
            {index === 0 &&
              (
                [
                  [WITH_PETITION, FORM_103A_WITH_PETITION],
                  ['date', FORM_103A_ON_OR_BEFORE],
                ] as const
              ).map(([value, words]) => (
                <label key={value} className="fee-waiver-checkbox">
                  <input
                    type="radio"
                    name="installment_0_on"
                    value={value}
                    checked={value === WITH_PETITION ? onPetition : dateChosen}
                    aria-describedby={reason}
                    // The petition replaces a typed date, and a date chosen again starts empty
                    onChange={() =>
                      change(index, { on: value === WITH_PETITION ? WITH_PETITION : '' })
                    }
                  />{' '}
                  {words}
                </label>
              ))}
            {dateChosen && (
              <div className="form-field">
                {index > 0 && (
                  <label htmlFor={`field-${dateName}`} className="form-label">
                    {FORM_103A_ON_OR_BEFORE}
                  </label>
                )}
                <input
                  id={`field-${dateName}`}
                  name={dateName}
                  type="text"
                  className="form-input"
                  autoComplete="off"
                  // Payment 1's box sits under its "On or before this date", which names it
                  aria-label={index === 0 ? FORM_103A_ON_OR_BEFORE : undefined}
                  aria-describedby={reason ? `${dateHelp} ${reason}` : dateHelp}
                  value={row.on ?? ''}
                  onChange={(e) => change(index, { on: e.target.value })}
                />
                <p id={dateHelp} className="form-help-text">
                  {FORM_101_DATE_FORMAT}
                </p>
              </div>
            )}
            <FormField
              label={FORM_103A_YOU_PROPOSE}
              name={`installment_${index}_amount`}
              type="text"
              inputMode="decimal"
              autoComplete="off"
              aria-describedby={reason}
              value={row.amount ?? ''}
              onChange={(e) => change(index, { amount: e.target.value })}
            />
            {reason && (
              <div
                id={reasonId}
                // A reason of the step's own check holds Continue, so it can take focus
                {...(rowGaps.has(row._key) ? { tabIndex: -1, 'data-hold-reason': true } : {})}
              >
                {reasons.map((words, i) => (
                  <p key={i} className="form-error">
                    {words}
                  </p>
                ))}
                {index === pastIndex && (
                  <p>
                    {filedBefore}
                    <Link to="/forms">{COURT_FORMS_PHRASE}</Link>
                    {filedAfter}
                  </p>
                )}
              </div>
            )}
            <Button
              variant="outline"
              size="sm"
              type="button"
              onClick={() => onRowsChange(rows.filter((_, i) => i !== index))}
            >
              {fill(FEE_INSTALLMENT_REMOVE, { n })}
            </Button>
          </fieldset>
        );
      })}
      {rows.length < MAX_ROWS && (
        <Button
          variant="outline"
          size="sm"
          type="button"
          onClick={() => onRowsChange([...rows, { _key: newKey() }])}
        >
          {FEE_INSTALLMENT_ADD}
        </Button>
      )}

      {total !== null && (
        <p>
          {FORM_103A_TOTAL}: <span>{money(total)}</span>
        </p>
      )}
      <p>{FORM_103A_TOTAL_NOTE}</p>
      {fee ? (
        <Linked
          sentence={fill(FEE_AMOUNT, { fee: money(cents(fee.amount)) })}
          phrase="fee schedule"
          href={fee.source_url}
        />
      ) : (
        <p {...(noFeeHolds ? { tabIndex: -1, 'data-hold-reason': true } : {})}>{FEE_NO_FEE}</p>
      )}
      {[...wholeGaps, ...serverGaps.total].map((words, i) => (
        <p
          key={i}
          className="form-error"
          {...(i < wholeGaps.length ? { tabIndex: -1, 'data-hold-reason': true } : {})}
        >
          {words}
        </p>
      ))}
      <p>{FEE_120_DAYS}</p>

      <p>{FEE_TERMS_RULE}</p>
      <Linked
        sentence={FEE_TERMS_JUDGE}
        phrase="Installment Information page"
        href={COURT_INSTALLMENT_INFO_URL}
      />
      <Linked sentence={FEE_TERMS_FEES_PAGE} phrase="Fees page" href={COURT_FEES_URL} />
      <p>{FEE_TERMS_READ}</p>
      <p>{FEE_TERMS_NOT_CHECKED}</p>

      <p>{FORM_103A_SAYS}</p>
      <blockquote>
        <p>{FORM_103A_PART_2_LEAD}</p>
        <ul>
          {FORM_103A_PART_2_BULLETS.map((bullet) => (
            <li key={bullet}>{bullet}</li>
          ))}
        </ul>
      </blockquote>
    </section>
  );
}
