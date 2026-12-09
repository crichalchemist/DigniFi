import {
  COURT_FEES_URL,
  COURT_INSTALLMENT_INFO_URL,
  UST_COUNSELING_AGENCIES_URL,
} from '../../constants/copy';
import { GUIDE_SOURCES_READ_ON } from './guideSourcesReadOn';

// The sources the signing and filing guide cites, each with the title the source gives itself, its
// link and the day every source was last read (guideSourcesReadOn.ts). S13, S22 and S23 are
// reserved and not used.
export type SourceId =
  | 'S1'
  | 'S2'
  | 'S3'
  | 'S4'
  | 'S5'
  | 'S6'
  | 'S7'
  | 'S8'
  | 'S9'
  | 'S10'
  | 'S11'
  | 'S12'
  | 'S14'
  | 'S15'
  | 'S16'
  | 'S17'
  | 'S18'
  | 'S19'
  | 'S20'
  | 'S21'
  | 'S24'
  | 'S25'
  | 'S26'
  | 'S27'
  | 'S28'
  | 'S29'
  | 'S30';

export interface GuideSource {
  id: SourceId;
  title: string;
  url: string;
  read: string;
  also?: { title: string; url: string };
}

const READ = GUIDE_SOURCES_READ_ON;

export const GUIDE_SOURCES: readonly GuideSource[] = [
  {
    id: 'S1',
    title: 'Instructions Packet for Filing Bankruptcy (Effective February 2026)',
    url: 'https://www.ilnb.uscourts.gov/sites/ilnb/files/InstructionsPacketforFilingBankruptcyEffectiveFebruary2026.pdf',
    read: READ,
  },
  {
    id: 'S2',
    title: 'Electronic Drop Box (eDB)',
    url: 'https://www.ilnb.uscourts.gov/electronic-drop-box-edb',
    read: READ,
  },
  {
    id: 'S3',
    title: 'Chapter 7 - Additional Documents',
    url: 'https://www.ilnb.uscourts.gov/sites/ilnb/files/Chapter7AdditionalDocuments_Dec1_2026.pdf',
    read: READ,
  },
  {
    id: 'S4',
    title: 'Chapter 7 Required Documents - 12/1/2026',
    url: 'https://www.ilnb.uscourts.gov/sites/ilnb/files/RequiredDocsCh7_2026DEC1.pdf',
    read: READ,
  },
  {
    id: 'S5',
    title: 'Local Rules (9/1/24)',
    url: 'https://www.ilnb.uscourts.gov/sites/ilnb/files/Local-Rules-9-1-2024.pdf',
    read: READ,
  },
  {
    id: 'S6',
    title: '11 U.S. Code § 109 - Who may be a debtor',
    url: 'https://www.law.cornell.edu/uscode/text/11/109',
    read: READ,
  },
  {
    id: 'S7',
    title: 'List of Credit Counseling Agencies Approved Pursuant to 11 U.S.C. § 111',
    url: UST_COUNSELING_AGENCIES_URL,
    read: READ,
  },
  {
    id: 'S8',
    title: 'Rule 1007. Lists, Schedules, Statements, and Other Documents; Time to File',
    url: 'https://www.law.cornell.edu/rules/frbp/rule_1007',
    read: READ,
  },
  {
    id: 'S9',
    title: 'Guide for Individuals Filing a Bankruptcy without an Attorney',
    url: 'https://www.ilnb.uscourts.gov/sites/ilnb/files/GuideforIndividualsFilingaBankruptcywithoutanAttorney2025NOVEMBER.pdf',
    read: READ,
  },
  {
    id: 'S10',
    title: '11 U.S. Code § 521 - Debtor’s duties',
    url: 'https://www.law.cornell.edu/uscode/text/11/521',
    read: READ,
  },
  {
    id: 'S11',
    title: "Clerk's Office Drop Box",
    url: 'https://www.ilnb.uscourts.gov/clerks-office-drop-box',
    read: READ,
  },
  {
    id: 'S12',
    title: 'Fee Schedule',
    url: 'https://www.ilnb.uscourts.gov/fee-schedule',
    read: READ,
  },
  {
    id: 'S14',
    title: 'Fee Schedule Changes 2026',
    url: 'https://www.ilnb.uscourts.gov/sites/ilnb/files/Rules-Fee-Schedule-Changes-2026.pdf',
    read: READ,
    also: {
      title:
        'Changes to Miscellaneous Bankruptcy Fees, the Federal Rules of Bankruptcy Procedure and Bankruptcy Forms, effective December 1, 2026',
      url: 'https://www.ilnb.uscourts.gov/news/changes-miscellaneous-bankruptcy-fees-federal-rules-bankruptcy-procedure-and-bankruptcy-forms',
    },
  },
  {
    id: 'S15',
    title: 'Installment Information',
    url: COURT_INSTALLMENT_INFO_URL,
    read: READ,
  },
  {
    id: 'S16',
    title: 'Rule 2003. Meeting of Creditors or Equity Security Holders',
    url: 'https://www.law.cornell.edu/rules/frbp/rule_2003',
    read: READ,
  },
  {
    id: 'S17',
    title: 'Trustee Meeting Remote/Zoom Information',
    url: 'https://www.ilnb.uscourts.gov/trustee-meeting-remotezoom-information',
    read: READ,
  },
  {
    id: 'S18',
    title: 'Section 341 Meeting of Creditors',
    url: 'https://www.justice.gov/ust/moc',
    read: READ,
  },
  {
    id: 'S19',
    title: 'Chapter 7 Trustee 341 Preferences',
    url: 'https://www.ilnb.uscourts.gov/chapter-7-trustee-341-preferences',
    read: READ,
  },
  {
    id: 'S20',
    title:
      'List of Approved Providers of Personal Financial Management Instructional Courses (Debtor Education) Pursuant to 11 U.S.C. § 111',
    url: 'https://www.justice.gov/ust/list-approved-providers-personal-financial-management-instructional-courses-debtor-education',
    read: READ,
  },
  {
    id: 'S21',
    title: 'Rule 4004. Granting or Denying a Discharge',
    url: 'https://www.law.cornell.edu/rules/frbp/rule_4004',
    read: READ,
  },
  {
    id: 'S24',
    title: '11 U.S. Code § 343 - Examination of the debtor',
    url: 'https://www.law.cornell.edu/uscode/text/11/343',
    read: READ,
  },
  {
    id: 'S25',
    title: '11 U.S. Code § 362 - Automatic stay',
    url: 'https://www.law.cornell.edu/uscode/text/11/362',
    read: READ,
  },
  {
    id: 'S26',
    title: 'Rule 5009. Closing a Chapter 7, 12, 13, or 15 Case; Declaring Liens Satisfied',
    url: 'https://www.law.cornell.edu/rules/frbp/rule_5009',
    read: READ,
  },
  {
    id: 'S27',
    title: 'Electronic Self-Representation (eSR)',
    url: 'https://www.ilnb.uscourts.gov/electronic-self-representation-esr',
    read: READ,
  },
  {
    id: 'S28',
    title: 'Chicago Bankruptcy Pro Se Help Desk',
    url: 'https://www.ilnb.uscourts.gov/chicago-bankruptcy-pro-se-help-desk',
    read: READ,
  },
  {
    id: 'S29',
    title: 'Fees',
    url: COURT_FEES_URL,
    read: READ,
  },
  {
    id: 'S30',
    title: 'Rule 1006. Filing Fee',
    url: 'https://www.law.cornell.edu/rules/frbp/rule_1006',
    read: READ,
  },
];

// The sources each sentence of the guide rests on, keyed by the copy.ts constant it renders from.
// A sentence not listed here renders no tag (GUIDE_FORM_108_DIFFER and GUIDE_FEE_NONE among them).
export const GUIDE_CITES: Readonly<Record<string, readonly SourceId[]>> = {
  GUIDE_SIGNING_HAND: ['S1', 'S2'],
  GUIDE_SIGNING_FORMS_REVIEW: ['S3', 'S4'],
  GUIDE_SIGNING_FORMS_PACKET: ['S3', 'S4'],
  GUIDE_COPIES: ['S1'],
  GUIDE_PHOTO_ID: ['S4'],
  GUIDE_COUNSELING_180: ['S6'],
  GUIDE_COUNSELING_EXCEPTIONS: ['S6'],
  GUIDE_COUNSELING_HOW: ['S4'],
  REVIEW_COUNSELING_LIST: ['S7'],
  GUIDE_COUNSELING_PACKET_LIST: ['S1'],
  GUIDE_CERTIFICATE_CHECKLIST: ['S4'],
  GUIDE_CERTIFICATE_GUIDE: ['S9'],
  GUIDE_CERTIFICATE_DIFFER: ['S4', 'S9'],
  GUIDE_AT_FILING_LEAD: ['S4'],
  GUIDE_AT_FILING_PAGE_9: ['S4'],
  GUIDE_SUPP_TIMING: ['S4'],
  GUIDE_REST_LEAD: ['S8', 'S9'],
  GUIDE_REST_LATER: ['S9'],
  GUIDE_PAY_ADVICES: ['S8', 'S10'],
  GUIDE_FORM_101A_LINE_11: ['S4'],
  GUIDE_FORM_101A_DEPOSIT: ['S1', 'S3', 'S4', 'S5', 'S9'],
  GUIDE_FORM_108_LAW: ['S10'],
  GUIDE_FORM_108_COPIES: ['S8'],
  GUIDE_FORM_108_PACKET: ['S1'],
  GUIDE_WAYS_LEAD: ['S9'],
  GUIDE_EDB_LIMITS: ['S2'],
  GUIDE_EDB_PETITION: ['S2'],
  GUIDE_ESR: ['S27'],
  GUIDE_ESR_DOCS: ['S27'],
  GUIDE_WHERE_OFFICE: ['S9'],
  GUIDE_WHERE_BOTH: ['S9'],
  GUIDE_DROP_BOX_LEAD: ['S11'],
  GUIDE_FEE: ['S12'],
  GUIDE_FEE_LR_A: ['S5', 'S30'],
  GUIDE_FEE_LR_C: ['S5'],
  GUIDE_PACKET_SAYS: ['S1'],
  GUIDE_FEE_EDB_LEAD: ['S1'],
  FEE_TERMS_RULE: ['S5'],
  FEE_TERMS_JUDGE: ['S15'],
  FEE_TERMS_FEES_PAGE: ['S29'],
  GUIDE_FEE_WAIVER: ['S9'],
  GUIDE_FEE_WAIVER_TABLE: ['S1'],
  GUIDE_MEETING: ['S9', 'S16'],
  GUIDE_MEETING_ZOOM: ['S9', 'S17'],
  GUIDE_MEETING_OATH: ['S24'],
  GUIDE_TRUSTEE_TAX: ['S10', 'S9'],
  GUIDE_TRUSTEE_LEAD: ['S9', 'S18'],
  GUIDE_TRUSTEE_PREFERENCES: ['S19'],
  GUIDE_COURSE: ['S9'],
  GUIDE_COURSE_LIST: ['S20'],
  GUIDE_GUIDE_SAYS: ['S9'],
  GUIDE_COURSE_DISCHARGE: ['S21'],
  GUIDE_COURSE_CERTIFICATE: ['S8'],
  GUIDE_COURSE_NOTICE: ['S26'],
  GUIDE_FORM_108_PERFORM: ['S10'],
  GUIDE_FORM_108_STATUTES: ['S25', 'S10'],
  GUIDE_AMEND_FEE: ['S12', 'S14'],
  GUIDE_AMEND_FEE_NONE: ['S12', 'S14'],
  GUIDE_AMEND_SERVE: ['S5'],
  PLANS_EFFECTS_HELP: ['S28', 'S9'],
};
