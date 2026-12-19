/**
 * Exempt property step (wizard step 13): Schedule C's line 1, the filer's claims, "not claiming",
 * line 3 and Form 101 line 17's estimate (3g1 spec §5.4). The filer answers every question;
 * nothing is chosen for them. The step's hook holds the answers and saves them; the wizard draws
 * the page's heading structure, Continue and the disclaimer.
 */

import { useMemo } from 'react';
import { Button } from '../../common';
import { UPLDisclaimer } from '../../compliance';
import { UPL_EXEMPTION_DISCLAIMER } from '../../../constants/upl';
import {
  FORM_101_LINE_17,
  EXEMPTIONS_LINE_1_QUESTION,
  EXEMPTIONS_LINE_1_WORDS,
  EXEMPTIONS_LINE_3_1_QUESTION,
  EXEMPTIONS_LINE_3_NOTE,
  EXEMPTIONS_LINE_3_QUESTION,
} from '../../../constants/formText';
import {
  EXEMPTIONS_ADD_CLAIM,
  EXEMPTIONS_DESCRIPTION_DOESNT_FIT,
  EXEMPTIONS_OTHER_LAW_DOESNT_FIT,
  EXEMPTIONS_CLAIMS_HEADING,
  EXEMPTIONS_FEDERAL_LAWS,
  EXEMPTIONS_ILLINOIS_LAWS,
  EXEMPTIONS_INTRO,
  EXEMPTIONS_LAWS_HEADING,
  EXEMPTIONS_LINE_17_LEAD,
  EXEMPTIONS_NO_ITEMS,
  EXEMPTIONS_NO_TABLE,
  EXEMPTIONS_NOTE_12_1201,
  EXEMPTIONS_NOTE_DOMICILE,
  EXEMPTIONS_NOT_CLAIMING_BUTTON,
  EXEMPTIONS_READ_FAILED,
  EXEMPTIONS_TITLE,
  EXEMPTIONS_TOTALS_HEADING,
  EXEMPTION_LAW_SUMMARIES,
  EXEMPTION_NO_LIMIT,
  EXEMPTION_TOTAL_DOLLARS,
  EXEMPTION_TOTAL_FAIR_MARKET,
  LOADING_YOUR_INFORMATION,
} from '../../../constants/copy';
import type { useExemptionsStep } from '../../../hooks/useExemptionsStep';
import { formatFigure } from './claims/linkedPayments';
import { REQUIRED_MARK } from './assets/AssetRowFields';
import { ClaimRowFields } from '../../../pages/exemptions/ClaimRowFields';
import { lawTotals } from '../../../pages/exemptions/lawTotals';
import type { ExemptionLaw, ExemptionLine1, YesNo } from '../../../types/api';

const LINE_1_CHOICES: ExemptionLine1[] = ['state_and_federal', 'federal'];
const YES_NO: YesNo[] = ['no', 'yes'];

function LawList({ title, laws }: { title: string; laws: ExemptionLaw[] }) {
  return (
    <>
      <h5 className="law-list-heading">{title}</h5>
      <ul>
        {laws.map((law) => (
          <li key={law.key}>
            <strong>{law.citation}</strong>
            {EXEMPTION_LAW_SUMMARIES[law.key] && <p>{EXEMPTION_LAW_SUMMARIES[law.key]}</p>}
            <p>{law.limit_text || EXEMPTION_NO_LIMIT}</p>
          </li>
        ))}
      </ul>
    </>
  );
}

interface ExemptionsStepProps {
  step: ReturnType<typeof useExemptionsStep>;
}

export function ExemptionsStep({ step }: ExemptionsStepProps) {
  const { state, started, set, addClaim, changeClaim, removeClaim } = step.view;
  const claims = state?.claims;
  const catalog = state?.catalog ?? null;
  const laws = useMemo(() => catalog?.laws ?? [], [catalog]);
  const totals = useMemo(() => lawTotals(claims ?? [], laws), [claims, laws]);

  const yesNo = (
    question: string,
    name: string,
    value: YesNo | null,
    onChange: (next: YesNo) => void,
    note?: string
  ) => (
    <fieldset className="form-field fee-waiver-question">
      <legend className="form-label">
        {question}
        {REQUIRED_MARK}
      </legend>
      {note && <p className="form-help-text">{note}</p>}
      <div className="ab-yes-no">
        {YES_NO.map((choice) => (
          <label key={choice} className="ab-choice ab-answer">
            <input
              type="radio"
              name={name}
              value={choice}
              aria-required
              checked={value === choice}
              onChange={() => onChange(choice)}
            />
            {choice === 'yes' ? 'Yes' : 'No'}
          </label>
        ))}
      </div>
    </fieldset>
  );

  return (
    // Not `filing-fee-page`: that class is a page's own 640px column and padding, and the wizard
    // already pads and centres its column
    <div className="wizard-endpoint-step">
      <h3>{EXEMPTIONS_TITLE}</h3>
      {step.read !== 'pending' && (
        <>
          <p>{EXEMPTIONS_INTRO}</p>
          <UPLDisclaimer text={UPL_EXEMPTION_DISCLAIMER} variant="inline" />
        </>
      )}

      {step.read === 'failed' && (
        <div className="filing-fee-error">
          <p role="alert">{EXEMPTIONS_READ_FAILED}</p>
          <Button type="button" onClick={step.retry}>
            Try again
          </Button>
        </div>
      )}

      {step.read === 'done' && state && (
        <>
          <fieldset className="form-field fee-waiver-question">
            <legend className="form-label">
              {EXEMPTIONS_LINE_1_QUESTION}
              {REQUIRED_MARK}
            </legend>
            <div className="ab-yes-no">
              {LINE_1_CHOICES.map((choice) => (
                <label key={choice} className="ab-choice ab-answer">
                  <input
                    type="radio"
                    name="exemptions_line_1"
                    value={choice}
                    aria-required
                    checked={state.answers.line_1 === choice}
                    onChange={() => set('line_1', choice)}
                  />
                  {EXEMPTIONS_LINE_1_WORDS[choice]}
                </label>
              ))}
            </div>
            <div className="form-help-text">
              <p>{EXEMPTIONS_NOTE_12_1201}</p>
              <p>{EXEMPTIONS_NOTE_DOMICILE}</p>
            </div>
          </fieldset>

          {state.catalogGap === 'no_table' && <p>{EXEMPTIONS_NO_TABLE}</p>}

          {catalog && (
            <section aria-labelledby="exemptions-laws-heading">
              <h4 id="exemptions-laws-heading">{EXEMPTIONS_LAWS_HEADING}</h4>
              <LawList
                title={EXEMPTIONS_ILLINOIS_LAWS}
                laws={catalog.laws.filter((law) => law.jurisdiction === 'illinois')}
              />
              <LawList
                title={EXEMPTIONS_FEDERAL_LAWS}
                laws={catalog.laws.filter((law) => law.jurisdiction === 'federal')}
              />
            </section>
          )}

          <section aria-labelledby="exemptions-claims-heading">
            <h4 id="exemptions-claims-heading">{EXEMPTIONS_CLAIMS_HEADING}</h4>
            {state.claims.map((row, index) => (
              <ClaimRowFields
                key={row._key}
                index={index}
                row={row}
                items={state.items}
                laws={laws}
                descriptionError={
                  state.fitErrors[row._key]?.description
                    ? EXEMPTIONS_DESCRIPTION_DOESNT_FIT
                    : undefined
                }
                otherLawError={
                  state.fitErrors[row._key]?.otherLaw ? EXEMPTIONS_OTHER_LAW_DOESNT_FIT : undefined
                }
                onChange={changeClaim}
                onRemove={() => removeClaim(row._key)}
              />
            ))}
            {state.items.length === 0 ? (
              <p>{EXEMPTIONS_NO_ITEMS}</p>
            ) : (
              <Button type="button" variant="outline" onClick={addClaim}>
                {EXEMPTIONS_ADD_CLAIM}
              </Button>
            )}
          </section>

          {totals.length > 0 && (
            <section aria-labelledby="exemptions-totals-heading">
              <h4 id="exemptions-totals-heading">{EXEMPTIONS_TOTALS_HEADING}</h4>
              <ul>
                {totals.map((total) => (
                  <li key={`${total.limitText === null ? 'typed' : 'law'}:${total.label}`}>
                    <strong>{total.label}</strong>
                    <p className="exemption-total">
                      {EXEMPTION_TOTAL_DOLLARS.replace(
                        '{amount}',
                        `$${formatFigure(total.dollars)}`
                      )}
                    </p>
                    {total.fairMarketCount > 0 && (
                      <p className="exemption-total">
                        {EXEMPTION_TOTAL_FAIR_MARKET.replace('{n}', String(total.fairMarketCount))}
                      </p>
                    )}
                    {total.limitText !== null && (
                      <p className="exemption-total">{total.limitText || EXEMPTION_NO_LIMIT}</p>
                    )}
                  </li>
                ))}
              </ul>
            </section>
          )}

          {state.claims.length === 0 && (
            <Button
              variant="outline"
              name="no_exemptions"
              aria-pressed={state.answers.no_claims}
              onClick={() => set('no_claims', !state.answers.no_claims)}
            >
              {EXEMPTIONS_NOT_CLAIMING_BUTTON}
            </Button>
          )}

          {yesNo(
            EXEMPTIONS_LINE_3_QUESTION,
            'exemptions_line_3',
            state.answers.line_3,
            (next) => set('line_3', next),
            EXEMPTIONS_LINE_3_NOTE
          )}
          {state.answers.line_3 === 'yes' &&
            yesNo(
              EXEMPTIONS_LINE_3_1_QUESTION,
              'exemptions_line_3_1',
              state.answers.line_3_1,
              (next) => set('line_3_1', next)
            )}

          <p className="form-help-text">{EXEMPTIONS_LINE_17_LEAD}</p>
          {yesNo(
            FORM_101_LINE_17,
            'exemptions_funds_available',
            state.answers.funds_available,
            (next) => set('funds_available', next)
          )}

          {state.message && (
            <div className="filing-fee-error" role="alert">
              <p>{state.message}</p>
            </div>
          )}
        </>
      )}

      {/* A status, not an alert. It stays mounted because a screen reader may not read a status
          region that arrives with its text. The reason holds Continue, so it can take focus. */}
      <div role="status">
        {/* The wizard's own loading sentence while the answers are being read */}
        {step.read === 'pending' && <p>{LOADING_YOUR_INFORMATION}</p>}
        {step.read === 'done' && started && step.gate !== null && (
          <div className="info-box">
            <p className="info-message" tabIndex={-1} data-hold-reason>
              {step.gate}
            </p>
          </div>
        )}
      </div>
    </div>
  );
}
