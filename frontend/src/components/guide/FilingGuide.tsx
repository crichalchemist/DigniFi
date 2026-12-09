import { Fragment, useId } from 'react';
import {
  CLERK_PHONE_EASTERN,
  CLERK_PHONE_WESTERN,
  COURT_FORM_101B_URL,
  GUIDE_CERTIFICATE_CHECKLIST,
  GUIDE_CERTIFICATE_CLERK,
  GUIDE_CERTIFICATE_CLERK_NO_DIVISION,
  GUIDE_CERTIFICATE_DIFFER,
  GUIDE_CERTIFICATE_FORM_LEAD,
  GUIDE_CERTIFICATE_GUIDE,
  GUIDE_COPIES,
  GUIDE_COUNSELING_180,
  GUIDE_COUNSELING_EXCEPTIONS,
  GUIDE_COUNSELING_HOW,
  GUIDE_COUNSELING_NOT_YET,
  GUIDE_COUNSELING_PACKET_LIST,
  GUIDE_ADDRESS_EASTERN,
  GUIDE_ADDRESS_WESTERN,
  GUIDE_AT_FILING_ITEMS,
  GUIDE_AT_FILING_LEAD,
  GUIDE_AT_FILING_PAGE_9,
  GUIDE_AMEND_FEE,
  GUIDE_AMEND_FEE_NONE,
  GUIDE_AMEND_SERVE,
  GUIDE_COUNT_BACK,
  GUIDE_COURSE,
  GUIDE_COURSE_CERTIFICATE,
  GUIDE_COURSE_DISCHARGE,
  GUIDE_COURSE_LIST,
  GUIDE_COURSE_NOTICE,
  GUIDE_GUIDE_SAYS,
  GUIDE_HEADING_AFTER,
  GUIDE_MEETING,
  GUIDE_MEETING_OATH,
  GUIDE_MEETING_ZOOM,
  GUIDE_FORM_108_PERFORM,
  GUIDE_FORM_108_STATUTES,
  GUIDE_TRUSTEE_ITEMS,
  GUIDE_TRUSTEE_LEAD,
  GUIDE_TRUSTEE_PREFERENCES,
  GUIDE_TRUSTEE_TAX,
  PLANS_EFFECTS_HELP,
  GUIDE_DIVISION_NAMES,
  GUIDE_DROP_BOX_HOURS,
  GUIDE_DROP_BOX_LEAD,
  GUIDE_EDB_LIMITS,
  GUIDE_EDB_PETITION,
  GUIDE_ESR,
  GUIDE_ESR_DOCS,
  GUIDE_FEE,
  GUIDE_FEE_EDB_LEAD,
  GUIDE_FEE_LR_A,
  GUIDE_FEE_LR_C,
  GUIDE_FEE_NONE,
  GUIDE_FEE_WAIVER,
  GUIDE_FEE_WAIVER_TABLE,
  GUIDE_FORM_101A_BOXES_BLANK,
  GUIDE_FORM_101A_DEPOSIT,
  GUIDE_FORM_101A_FORM_101B_LINK,
  GUIDE_FORM_101A_LINE_11,
  GUIDE_FORM_108_COPIES,
  GUIDE_FORM_108_DIFFER,
  GUIDE_FORM_108_LAW,
  GUIDE_FORM_108_PACKET,
  GUIDE_FORM_NAMES,
  GUIDE_FROM_THE_FORM,
  GUIDE_HEADING_COUNSELING,
  GUIDE_HEADING_FILING,
  GUIDE_HEADING_SIGNING,
  GUIDE_INTRO,
  GUIDE_LABELS,
  GUIDE_OR_FORM,
  GUIDE_PACKET_SAYS,
  GUIDE_PAY_ADVICES,
  GUIDE_PHONE_LABEL,
  GUIDE_REST_ITEMS,
  GUIDE_REST_LATER,
  GUIDE_REST_LEAD,
  GUIDE_PAGE_LABEL,
  GUIDE_PHOTO_ID,
  GUIDE_REVISION_ITEM,
  GUIDE_REVISION_LIST_OF_CREDITORS,
  GUIDE_REVISIONS_LEAD,
  GUIDE_SIGN_PLACES,
  GUIDE_SIGNING_BLANK,
  GUIDE_SIGNING_BLANKS,
  GUIDE_SIGNING_DATE,
  GUIDE_SIGNING_FORMS_PACKET,
  GUIDE_SIGNING_FORMS_REVIEW,
  GUIDE_SIGNING_HAND,
  GUIDE_SIGNING_LINE_15,
  GUIDE_SIGNING_NONE,
  GUIDE_SIGNING_PAGE_8,
  GUIDE_SIGNING_SUPP,
  GUIDE_SIGNING_SUPP_REVIEW,
  GUIDE_SOURCE_READ,
  GUIDE_SOURCES_HEADING,
  GUIDE_SOURCES_NOTE,
  GUIDE_SUPP_TIMING,
  GUIDE_TITLE,
  GUIDE_WAYS_ITEMS,
  GUIDE_WAYS_LEAD,
  GUIDE_WHEN_IN_PACKET,
  GUIDE_WHERE_BOTH,
  GUIDE_WHERE_OFFICE,
  FEE_TERMS_FEES_PAGE,
  FEE_TERMS_JUDGE,
  FEE_TERMS_NOT_CHECKED,
  FEE_TERMS_RULE,
  FORM_101A_DEPOSIT,
  FORM_101A_DEPOSIT_WITH_CLERK,
  FORM_101B_NOT_PREPARED,
  FORM_101A_SAYS,
  FORM_103A_SAYS,
  PLANS_DEADLINE_LABEL,
  REVIEW_COUNSELING_LIST,
  REVIEW_COUNSELING_LIST_LINK,
  UST_COUNSELING_AGENCIES_URL,
  VENUE_DIVISION_EASTERN,
  VENUE_DIVISION_WESTERN,
} from '../../constants/copy';
import {
  FORM_101_LINE_11_NOTICE,
  FORM_101_LINE_15_NO_CERTIFICATE_NOTE,
  FORM_101_PAGE_8_HEADING,
  FORM_101_PART_7_HEADING,
  FORM_101A_GATE_SENTENCE,
  FORM_101A_SERVICE_CONDITIONS,
  FORM_101A_SERVICE_SENTENCE,
  FORM_101A_STAY_HEADING_B,
  FORM_101B_STAY_SENTENCE,
  FORM_103A_LINE_2_DEADLINE,
  FORM_108_DEADLINE,
  FORM_122A1_SUPP_INSTRUCTION,
  FORM_REVISIONS,
  ILND_DROP_BOX_DAYS,
  ILND_GUIDE_DISCHARGE,
  ILND_DROP_BOX_LOCATION_EASTERN,
  ILND_DROP_BOX_LOCATION_WESTERN,
  ILND_PACKET_COUNTER_PAYMENTS,
  ILND_PACKET_FEE_ROUTES,
  ILND_PACKET_MAIL_CHICAGO,
  ILND_PACKET_MAIL_PAYMENT_LEAD,
  ILND_PACKET_MAIL_ROCKFORD,
  STATUTE_521_A_2_A,
  STATUTE_521_A_2_A_CITATION,
  STATUTE_521_A_2_B,
  STATUTE_521_A_2_B_CITATION,
  STATUTE_362_H,
  STATUTE_362_H_CITATION,
  STATUTE_521_A_6,
  STATUTE_521_A_6_CITATION,
} from '../../constants/formText';
import type { FormType, GuideFacts } from '../../types/api';
import { cents, money } from '../../pages/filingFee/installmentGaps';
import { formatIsoDate } from '../../utils/formatIsoDate';
import { fill } from '../wizard/steps/assets/assetGaps';
import { WhatDoesThisMean } from '../wizard/WhatDoesThisMean';
import { GUIDE_CONDITIONAL_FORMS } from './guideForms';
import { GUIDE_CITES, GUIDE_SOURCES, type SourceId } from './guideSources';

type Division = 'Eastern' | 'Western' | null;

export type FilingGuideProps =
  | { view: 'review'; facts: GuideFacts | null; division: Division; counselingNotYet: boolean }
  | { view: 'dashboard'; facts: GuideFacts | null; packet: readonly FormType[] | null };

// divisionOf's words, as W keys its division records (PF-5)
const DIVISION_KEY: Record<'Eastern' | 'Western', 'eastern' | 'western'> = {
  Eastern: 'eastern',
  Western: 'western',
};
const DIVISIONS = ['Eastern', 'Western'] as const;
const DIVISION_FACTS = {
  Eastern: {
    venue: VENUE_DIVISION_EASTERN,
    phone: CLERK_PHONE_EASTERN,
    address: GUIDE_ADDRESS_EASTERN,
    dropBox: ILND_DROP_BOX_LOCATION_EASTERN,
    mail: ILND_PACKET_MAIL_CHICAGO,
  },
  Western: {
    venue: VENUE_DIVISION_WESTERN,
    phone: CLERK_PHONE_WESTERN,
    address: GUIDE_ADDRESS_WESTERN,
    dropBox: ILND_DROP_BOX_LOCATION_WESTERN,
    mail: ILND_PACKET_MAIL_ROCKFORD,
  },
} as const;

const FORM_TYPES = Object.keys(GUIDE_FORM_NAMES) as FormType[];
const SIGN_PLACE_TYPES = Object.keys(GUIDE_SIGN_PLACES) as FormType[];

/** One link a source, after the sentence it supports, inside the sentence's own element */
function Tags({ name }: { name: string }) {
  const ids: readonly SourceId[] = GUIDE_CITES[name] ?? [];
  return (
    <>
      {ids.map((id) => {
        const source = GUIDE_SOURCES.find((s) => s.id === id)!;
        return (
          <Fragment key={id}>
            {' '}
            <a
              href={source.url}
              target="_blank"
              rel="noopener noreferrer"
              aria-label={`[${id}] ${source.title}`}
            >
              [{id}]
            </a>
          </Fragment>
        );
      })}
    </>
  );
}

/** A sentence in an element of its own, then its tags */
function Cited({ name, text }: { name: string; text: string }) {
  return (
    <p className="form-help-text">
      {text}
      <Tags name={name} />
    </p>
  );
}

/** A quote, one element a line */
function Lines({ lines }: { lines: readonly string[] }) {
  return (
    <>
      {lines.map((line, i) => (
        <p key={i} className="form-help-text">
          {line}
        </p>
      ))}
    </>
  );
}

/** A clerk pointer: the sentence, the division's number after a colon, or the sentence alone */
function clerkPointer(division: Division, withNumber: string, without: string): string {
  if (division === null) return without;
  const phone = division === 'Eastern' ? CLERK_PHONE_EASTERN : CLERK_PHONE_WESTERN;
  return `${withNumber} ${phone}.`;
}

export function FilingGuide(props: FilingGuideProps) {
  const headingId = useId();
  const packet = props.view === 'dashboard' ? props.packet : null;
  // Review, and a dashboard whose packet read was refused, name the conditional forms by rule
  const byRule = packet === null;
  const division: Division =
    props.view === 'review' ? props.division : (props.facts?.division ?? null);
  const shows = (form: FormType) => byRule || packet.includes(form);
  const named = (form: FormType, text: string) =>
    byRule && GUIDE_CONDITIONAL_FORMS.includes(form)
      ? fill(GUIDE_WHEN_IN_PACKET, { form: text })
      : text;

  const Sub = props.view === 'review' ? 'h5' : 'h3';
  const revisionForms = byRule ? FORM_TYPES : packet;
  const signPlaces = SIGN_PLACE_TYPES.filter(shows);

  const body = (
    <>
      <p className="form-help-text">{GUIDE_INTRO}</p>
      <p className="form-help-text">{GUIDE_COUNT_BACK}</p>
      <p className="form-help-text">{GUIDE_REVISIONS_LEAD}</p>
      <ul className="review-list">
        {revisionForms.map((form) => (
          <li key={form} className="review-list-item">
            {form === 'list_of_creditors'
              ? GUIDE_REVISION_LIST_OF_CREDITORS
              : named(
                  form,
                  fill(GUIDE_REVISION_ITEM, {
                    form: GUIDE_FORM_NAMES[form],
                    edition: FORM_REVISIONS[form],
                  })
                )}
          </li>
        ))}
      </ul>

      <div>
        <Sub>{GUIDE_HEADING_SIGNING}</Sub>
        <p className="form-help-text">
          {GUIDE_SIGNING_HAND}
          <Tags name="GUIDE_SIGNING_HAND" />
        </p>
        <p className="form-help-text">{GUIDE_SIGNING_BLANK}</p>
        <p className="form-help-text">
          {byRule ? GUIDE_SIGNING_FORMS_REVIEW : GUIDE_SIGNING_FORMS_PACKET}
          <Tags name={byRule ? 'GUIDE_SIGNING_FORMS_REVIEW' : 'GUIDE_SIGNING_FORMS_PACKET'} />
        </p>
        <ul className="review-list">
          {signPlaces.map((form) => (
            <li key={form} className="review-list-item">
              {named(form, GUIDE_SIGN_PLACES[form])}
              {form === 'form_101' && (
                <ul className="review-list">
                  <li className="review-list-item">
                    <span>{fill(GUIDE_PAGE_LABEL, { n: '7' })}</span>{' '}
                    <span>&quot;{FORM_101_PART_7_HEADING}&quot;</span>
                  </li>
                  <li className="review-list-item">
                    <span>{fill(GUIDE_PAGE_LABEL, { n: '8' })}</span>{' '}
                    <span>&quot;{FORM_101_PAGE_8_HEADING}&quot;</span>{' '}
                    <span>{GUIDE_SIGNING_PAGE_8}</span>
                  </li>
                </ul>
              )}
              {form === 'form_122a2' && (
                <>
                  {' '}
                  <span>{GUIDE_FROM_THE_FORM}</span>
                </>
              )}
            </li>
          ))}
        </ul>
        <p className="form-help-text">{GUIDE_SIGNING_DATE}</p>
        <p className="form-help-text">{GUIDE_SIGNING_LINE_15}</p>
        <p className="form-help-text">{GUIDE_SIGNING_NONE}</p>
        {shows('form_122a1_supp') && (
          <p className="form-help-text">
            {byRule ? GUIDE_SIGNING_SUPP_REVIEW : GUIDE_SIGNING_SUPP}{' '}
            <span>{GUIDE_FROM_THE_FORM}</span>
          </p>
        )}
        <p className="form-help-text">{GUIDE_SIGNING_BLANKS}</p>
        <p className="form-help-text">
          {GUIDE_COPIES}
          <Tags name="GUIDE_COPIES" />
        </p>
        <p className="form-help-text">
          {GUIDE_PHOTO_ID}
          <Tags name="GUIDE_PHOTO_ID" />
        </p>
      </div>

      <div>
        <Sub>{GUIDE_HEADING_COUNSELING}</Sub>
        <p className="form-help-text">
          {GUIDE_COUNSELING_180}
          <Tags name="GUIDE_COUNSELING_180" />
        </p>
        <p className="form-help-text">
          {GUIDE_COUNSELING_EXCEPTIONS}
          <Tags name="GUIDE_COUNSELING_EXCEPTIONS" />
        </p>
        <p className="form-help-text">
          {GUIDE_COUNSELING_HOW}
          <Tags name="GUIDE_COUNSELING_HOW" />
        </p>
        <p className="form-help-text">
          {REVIEW_COUNSELING_LIST}
          <Tags name="REVIEW_COUNSELING_LIST" />
        </p>
        <p className="form-help-text">
          <a href={UST_COUNSELING_AGENCIES_URL} target="_blank" rel="noopener noreferrer">
            {REVIEW_COUNSELING_LIST_LINK}
          </a>
        </p>
        <p className="form-help-text">
          {GUIDE_COUNSELING_PACKET_LIST}
          <Tags name="GUIDE_COUNSELING_PACKET_LIST" />
        </p>
        <p className="form-help-text">
          {GUIDE_CERTIFICATE_CHECKLIST}
          <Tags name="GUIDE_CERTIFICATE_CHECKLIST" />
        </p>
        <p className="form-help-text">{GUIDE_CERTIFICATE_FORM_LEAD}</p>
        <blockquote>
          <p className="form-help-text">{FORM_101_LINE_15_NO_CERTIFICATE_NOTE}</p>
        </blockquote>
        <p className="form-help-text">
          {GUIDE_CERTIFICATE_GUIDE}
          <Tags name="GUIDE_CERTIFICATE_GUIDE" />
        </p>
        <p className="form-help-text">
          {GUIDE_CERTIFICATE_DIFFER}
          <Tags name="GUIDE_CERTIFICATE_DIFFER" />
        </p>
        <p className="form-help-text">
          {clerkPointer(division, GUIDE_CERTIFICATE_CLERK, GUIDE_CERTIFICATE_CLERK_NO_DIVISION)}
        </p>
        {props.view === 'review' && props.counselingNotYet && (
          <p className="form-help-text">{GUIDE_COUNSELING_NOT_YET}</p>
        )}
      </div>

      <div>
        <Sub>{GUIDE_HEADING_FILING}</Sub>
        <p className="form-help-text">
          <strong>{GUIDE_LABELS.at_filing}</strong>
        </p>
        <Cited name="GUIDE_AT_FILING_LEAD" text={GUIDE_AT_FILING_LEAD} />
        <ul className="review-list">
          {GUIDE_AT_FILING_ITEMS.map((item) => (
            <li key={item} className="review-list-item">
              {item}
              {item === GUIDE_LABELS.fee && (shows('form_103a') || shows('form_103b')) && (
                <ul className="review-list">
                  {shows('form_103a') && (
                    <li className="review-list-item">
                      {fill(GUIDE_OR_FORM, {
                        form: named('form_103a', GUIDE_FORM_NAMES.form_103a),
                      })}
                    </li>
                  )}
                  {shows('form_103b') && (
                    <li className="review-list-item">
                      {fill(GUIDE_OR_FORM, {
                        form: named('form_103b', GUIDE_FORM_NAMES.form_103b),
                      })}
                    </li>
                  )}
                </ul>
              )}
            </li>
          ))}
        </ul>
        <Cited name="GUIDE_AT_FILING_PAGE_9" text={GUIDE_AT_FILING_PAGE_9} />
        {shows('form_122a1_supp') && (
          <ul className="review-list">
            <li className="review-list-item">
              <strong>{named('form_122a1_supp', GUIDE_FORM_NAMES.form_122a1_supp)}</strong>
              <Cited name="GUIDE_SUPP_TIMING" text={GUIDE_SUPP_TIMING} />
              <blockquote>
                <p className="form-help-text">{FORM_122A1_SUPP_INSTRUCTION}</p>
              </blockquote>
            </li>
          </ul>
        )}

        <p className="form-help-text">
          <strong>{GUIDE_LABELS.rest}</strong>
        </p>
        <Cited name="GUIDE_REST_LEAD" text={GUIDE_REST_LEAD} />
        <ul className="review-list">
          {GUIDE_REST_ITEMS.map((item) => (
            <li key={item} className="review-list-item">
              {item}
            </li>
          ))}
        </ul>
        <Cited name="GUIDE_REST_LATER" text={GUIDE_REST_LATER} />
        <Cited name="GUIDE_PAY_ADVICES" text={GUIDE_PAY_ADVICES} />

        {(shows('form_101a') || shows('form_108')) && (
          <ul className="review-list">
            {shows('form_101a') && (
              <li className="review-list-item">
                <strong>{named('form_101a', GUIDE_FORM_NAMES.form_101a)}</strong>
                <Cited name="GUIDE_FORM_101A_LINE_11" text={GUIDE_FORM_101A_LINE_11} />
                <blockquote>
                  <p className="form-help-text">{FORM_101_LINE_11_NOTICE}</p>
                </blockquote>
                <p className="form-help-text">{FORM_101A_SAYS}</p>
                <blockquote>
                  <p className="form-help-text">{FORM_101A_SERVICE_SENTENCE}</p>
                  <Lines lines={FORM_101A_SERVICE_CONDITIONS} />
                  <p className="form-help-text">{FORM_101A_GATE_SENTENCE}</p>
                </blockquote>
                <p className="form-help-text">{GUIDE_FORM_101A_BOXES_BLANK}</p>
                <Cited name="GUIDE_FORM_101A_DEPOSIT" text={GUIDE_FORM_101A_DEPOSIT} />
                <p className="form-help-text">
                  {division === null
                    ? FORM_101A_DEPOSIT
                    : `${FORM_101A_DEPOSIT_WITH_CLERK} ${DIVISION_FACTS[division].phone}.`}
                </p>
                <p className="form-help-text">{FORM_101A_SAYS}</p>
                <blockquote>
                  <p className="form-help-text">{FORM_101A_STAY_HEADING_B}</p>
                  <p className="form-help-text">{FORM_101B_STAY_SENTENCE}</p>
                </blockquote>
                <p className="form-help-text">
                  {FORM_101B_NOT_PREPARED}{' '}
                  <a href={COURT_FORM_101B_URL} target="_blank" rel="noopener noreferrer">
                    {GUIDE_FORM_101A_FORM_101B_LINK}
                  </a>
                </p>
              </li>
            )}
            {shows('form_108') && (
              <li className="review-list-item">
                <strong>{named('form_108', GUIDE_FORM_NAMES.form_108)}</strong>
                <p className="form-help-text">{PLANS_DEADLINE_LABEL}</p>
                <blockquote>
                  <p className="form-help-text">{FORM_108_DEADLINE}</p>
                </blockquote>
                <Cited name="GUIDE_FORM_108_LAW" text={GUIDE_FORM_108_LAW} />
                <blockquote>
                  <Lines lines={STATUTE_521_A_2_A.split('\n')} />
                </blockquote>
                <p className="form-help-text">{STATUTE_521_A_2_A_CITATION}</p>
                <Cited name="GUIDE_FORM_108_COPIES" text={GUIDE_FORM_108_COPIES} />
                <Cited name="GUIDE_FORM_108_PACKET" text={GUIDE_FORM_108_PACKET} />
                <p className="form-help-text">{GUIDE_FORM_108_DIFFER}</p>
              </li>
            )}
          </ul>
        )}

        <p className="form-help-text">
          <strong>{GUIDE_LABELS.ways}</strong>
        </p>
        <Cited name="GUIDE_WAYS_LEAD" text={GUIDE_WAYS_LEAD} />
        <ul className="review-list">
          {GUIDE_WAYS_ITEMS.map((item) => (
            <li key={item} className="review-list-item">
              {item}
            </li>
          ))}
        </ul>
        <Cited name="GUIDE_EDB_LIMITS" text={GUIDE_EDB_LIMITS} />
        <Cited name="GUIDE_EDB_PETITION" text={GUIDE_EDB_PETITION} />
        <Cited name="GUIDE_ESR" text={GUIDE_ESR} />
        <Cited name="GUIDE_ESR_DOCS" text={GUIDE_ESR_DOCS} />

        <p className="form-help-text">
          <strong>{GUIDE_LABELS.office}</strong>
        </p>
        {division === null ? (
          <Cited name="GUIDE_WHERE_BOTH" text={GUIDE_WHERE_BOTH} />
        ) : (
          <>
            <p className="form-help-text">{DIVISION_FACTS[division].venue}</p>
            <Cited name="GUIDE_WHERE_OFFICE" text={GUIDE_WHERE_OFFICE} />
          </>
        )}
        {(division === null ? DIVISIONS : [division]).map((div) => {
          const key = DIVISION_KEY[div];
          return (
            <div key={div}>
              <p className="form-help-text">
                <strong>{GUIDE_DIVISION_NAMES[key]}</strong>
              </p>
              <Lines lines={DIVISION_FACTS[div].address} />
              <p className="form-help-text">{`${GUIDE_PHONE_LABEL} ${DIVISION_FACTS[div].phone}`}</p>
              <Cited name="GUIDE_DROP_BOX_LEAD" text={GUIDE_DROP_BOX_LEAD} />
              <blockquote>
                <p className="form-help-text">{DIVISION_FACTS[div].dropBox}</p>
                <p className="form-help-text">{GUIDE_DROP_BOX_HOURS[key]}</p>
                <p className="form-help-text">{ILND_DROP_BOX_DAYS}</p>
              </blockquote>
            </div>
          );
        })}

        <p className="form-help-text">
          <strong>{GUIDE_LABELS.fee}</strong>
        </p>
        {props.facts !== null &&
          (props.facts.fee !== null ? (
            <Cited
              name="GUIDE_FEE"
              text={fill(GUIDE_FEE, { fee: money(cents(props.facts.fee.amount)) })}
            />
          ) : (
            <p className="form-help-text">{GUIDE_FEE_NONE}</p>
          ))}
        <Cited name="GUIDE_FEE_LR_A" text={GUIDE_FEE_LR_A} />
        <Cited name="GUIDE_FEE_LR_C" text={GUIDE_FEE_LR_C} />
        <Cited name="GUIDE_PACKET_SAYS" text={GUIDE_PACKET_SAYS} />
        <blockquote>
          <p className="form-help-text">{ILND_PACKET_COUNTER_PAYMENTS}</p>
        </blockquote>
        <Cited name="GUIDE_FEE_EDB_LEAD" text={GUIDE_FEE_EDB_LEAD} />
        <blockquote>
          <p className="form-help-text">{ILND_PACKET_FEE_ROUTES}</p>
          <p className="form-help-text">{ILND_PACKET_MAIL_PAYMENT_LEAD}</p>
          {(division === null ? DIVISIONS : [division]).map((div) => (
            <div key={div}>
              <Lines lines={DIVISION_FACTS[div].mail} />
            </div>
          ))}
        </blockquote>
        {shows('form_103a') && (
          <div>
            <strong>{named('form_103a', GUIDE_FORM_NAMES.form_103a)}</strong>
            <p className="form-help-text">{FORM_103A_SAYS}</p>
            <blockquote>
              <p className="form-help-text">{FORM_103A_LINE_2_DEADLINE}</p>
            </blockquote>
            <Cited name="FEE_TERMS_RULE" text={FEE_TERMS_RULE} />
            <Cited name="FEE_TERMS_JUDGE" text={FEE_TERMS_JUDGE} />
            <Cited name="FEE_TERMS_FEES_PAGE" text={FEE_TERMS_FEES_PAGE} />
            <p className="form-help-text">{FEE_TERMS_NOT_CHECKED}</p>
          </div>
        )}
        {shows('form_103b') && (
          <div>
            <strong>{named('form_103b', GUIDE_FORM_NAMES.form_103b)}</strong>
            <Cited name="GUIDE_FEE_WAIVER" text={GUIDE_FEE_WAIVER} />
            <Cited name="GUIDE_FEE_WAIVER_TABLE" text={GUIDE_FEE_WAIVER_TABLE} />
          </div>
        )}
      </div>

      <div>
        <Sub>{GUIDE_HEADING_AFTER}</Sub>
        <p className="form-help-text">
          <strong>{GUIDE_LABELS.meeting}</strong>
        </p>
        <Cited name="GUIDE_MEETING" text={GUIDE_MEETING} />
        <Cited name="GUIDE_MEETING_ZOOM" text={GUIDE_MEETING_ZOOM} />
        <Cited name="GUIDE_MEETING_OATH" text={GUIDE_MEETING_OATH} />

        <p className="form-help-text">
          <strong>{GUIDE_LABELS.trustee}</strong>
        </p>
        <Cited name="GUIDE_TRUSTEE_TAX" text={GUIDE_TRUSTEE_TAX} />
        <Cited name="GUIDE_TRUSTEE_LEAD" text={GUIDE_TRUSTEE_LEAD} />
        <ul className="review-list">
          {GUIDE_TRUSTEE_ITEMS.map((item) => (
            <li key={item} className="review-list-item">
              {item}
            </li>
          ))}
        </ul>
        <Cited name="GUIDE_TRUSTEE_PREFERENCES" text={GUIDE_TRUSTEE_PREFERENCES} />

        <p className="form-help-text">
          <strong>{GUIDE_LABELS.course}</strong>
        </p>
        <Cited name="GUIDE_COURSE" text={GUIDE_COURSE} />
        <Cited name="GUIDE_COURSE_LIST" text={GUIDE_COURSE_LIST} />
        <Cited name="GUIDE_GUIDE_SAYS" text={GUIDE_GUIDE_SAYS} />
        <blockquote>
          <p className="form-help-text">{ILND_GUIDE_DISCHARGE}</p>
        </blockquote>
        <Cited name="GUIDE_COURSE_DISCHARGE" text={GUIDE_COURSE_DISCHARGE} />
        <Cited name="GUIDE_COURSE_CERTIFICATE" text={GUIDE_COURSE_CERTIFICATE} />
        <Cited name="GUIDE_COURSE_NOTICE" text={GUIDE_COURSE_NOTICE} />

        {shows('form_108') && (
          <ul className="review-list">
            <li className="review-list-item">
              <strong>{named('form_108', GUIDE_FORM_NAMES.form_108)}</strong>
              <Cited name="GUIDE_FORM_108_PERFORM" text={GUIDE_FORM_108_PERFORM} />
              <blockquote>
                <Lines lines={STATUTE_521_A_2_B.split('\n')} />
              </blockquote>
              <p className="form-help-text">{STATUTE_521_A_2_B_CITATION}</p>
              <Cited name="GUIDE_FORM_108_STATUTES" text={GUIDE_FORM_108_STATUTES} />
              <WhatDoesThisMean label={STATUTE_362_H_CITATION}>
                <Lines lines={STATUTE_362_H.split('\n')} />
              </WhatDoesThisMean>
              <WhatDoesThisMean label={STATUTE_521_A_6_CITATION}>
                <Lines lines={STATUTE_521_A_6.split('\n')} />
              </WhatDoesThisMean>
            </li>
          </ul>
        )}

        <p className="form-help-text">
          <strong>{GUIDE_LABELS.amend}</strong>
        </p>
        {props.facts !== null &&
          (props.facts.amendment_fee !== null ? (
            <Cited
              name="GUIDE_AMEND_FEE"
              text={fill(GUIDE_AMEND_FEE, { fee: money(cents(props.facts.amendment_fee.amount)) })}
            />
          ) : (
            <Cited name="GUIDE_AMEND_FEE_NONE" text={GUIDE_AMEND_FEE_NONE} />
          ))}
        <Cited name="GUIDE_AMEND_SERVE" text={GUIDE_AMEND_SERVE} />

        <Cited name="PLANS_EFFECTS_HELP" text={PLANS_EFFECTS_HELP} />
      </div>

      <div>
        <Sub>{GUIDE_SOURCES_HEADING}</Sub>
        <p className="form-help-text">{GUIDE_SOURCES_NOTE}</p>
        <ol className="review-list">
          {GUIDE_SOURCES.map((source) => (
            <li key={source.id} className="review-list-item">
              <span>[{source.id}]</span>{' '}
              <a href={source.url} target="_blank" rel="noopener noreferrer">
                {source.title}
              </a>
              {source.also && (
                <>
                  {', '}
                  <a href={source.also.url} target="_blank" rel="noopener noreferrer">
                    {source.also.title}
                  </a>
                </>
              )}
              {', '}
              {fill(GUIDE_SOURCE_READ, { read_date: formatIsoDate(source.read) })}
            </li>
          ))}
        </ol>
      </div>
    </>
  );

  if (props.view === 'review') {
    return (
      <details className="review-section filing-guide" aria-labelledby={headingId}>
        <summary>
          <h4 id={headingId} className="review-section-title">
            {GUIDE_TITLE}
          </h4>
        </summary>
        {body}
      </details>
    );
  }
  return (
    <section className="filing-guide" aria-labelledby={headingId}>
      <h2 id={headingId}>{GUIDE_TITLE}</h2>
      {body}
    </section>
  );
}
