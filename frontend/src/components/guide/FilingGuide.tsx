import { Fragment, useId } from 'react';
import {
  CLERK_PHONE_EASTERN,
  CLERK_PHONE_WESTERN,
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
  GUIDE_COUNT_BACK,
  GUIDE_FORM_NAMES,
  GUIDE_FROM_THE_FORM,
  GUIDE_HEADING_COUNSELING,
  GUIDE_HEADING_SIGNING,
  GUIDE_INTRO,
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
  GUIDE_TITLE,
  GUIDE_WHEN_IN_PACKET,
  REVIEW_COUNSELING_LIST,
  REVIEW_COUNSELING_LIST_LINK,
  UST_COUNSELING_AGENCIES_URL,
} from '../../constants/copy';
import {
  FORM_101_LINE_15_NO_CERTIFICATE_NOTE,
  FORM_101_PAGE_8_HEADING,
  FORM_101_PART_7_HEADING,
  FORM_REVISIONS,
} from '../../constants/formText';
import type { FormType, GuideFacts } from '../../types/api';
import { formatIsoDate } from '../../utils/formatIsoDate';
import { fill } from '../wizard/steps/assets/assetGaps';
import { GUIDE_CONDITIONAL_FORMS } from './guideForms';
import { GUIDE_CITES, GUIDE_SOURCES, type SourceId } from './guideSources';

type Division = 'Eastern' | 'Western' | null;

export type FilingGuideProps =
  | { view: 'review'; facts: GuideFacts | null; division: Division; counselingNotYet: boolean }
  | { view: 'dashboard'; facts: GuideFacts | null; packet: readonly FormType[] | null };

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
        <p className="form-help-text">{FORM_101_LINE_15_NO_CERTIFICATE_NOTE}</p>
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
