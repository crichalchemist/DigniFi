/**
 * The forms', statutes' and court's own words the signing and filing guide quotes (4i-iii, T5):
 * a closed list, so a quote can't arrive unlisted, and each new quote word for word. No court page
 * is in the repo, so a court quote is held against its source only by the sources record's re-read
 * and by counsel; the statutes are Cornell LII's text (11 U.S.C. § 521 [S10], § 362 [S25]).
 */

import { describe, expect, it } from 'vitest';
import {
  FORM_101_PART_7_HEADING,
  FORM_122A1_SUPP_INSTRUCTION,
  ILND_DROP_BOX_DAYS,
  ILND_DROP_BOX_LOCATION_EASTERN,
  ILND_DROP_BOX_LOCATION_WESTERN,
  ILND_GUIDE_DISCHARGE,
  ILND_PACKET_COUNTER_PAYMENTS,
  ILND_PACKET_FEE_ROUTES,
  ILND_PACKET_MAIL_CHICAGO,
  ILND_PACKET_MAIL_PAYMENT_LEAD,
  ILND_PACKET_MAIL_ROCKFORD,
  STATUTE_362_H,
  STATUTE_362_H_CITATION,
  STATUTE_521_A_2_B,
  STATUTE_521_A_2_B_CITATION,
  STATUTE_521_A_6,
  STATUTE_521_A_6_CITATION,
} from '../constants/formText';
import formText from '../constants/formText.ts?raw';

const CLOSED_LIST = [
  'ILND_DROP_BOX_DAYS',
  'ILND_DROP_BOX_LOCATION_EASTERN',
  'ILND_DROP_BOX_LOCATION_WESTERN',
  'ILND_GUIDE_DISCHARGE',
  'ILND_PACKET_COUNTER_PAYMENTS',
  'ILND_PACKET_FEE_ROUTES',
  'ILND_PACKET_MAIL_CHICAGO',
  'ILND_PACKET_MAIL_PAYMENT_LEAD',
  'ILND_PACKET_MAIL_ROCKFORD',
  'STATUTE_101_11',
  'STATUTE_101_11_CITATION',
  'STATUTE_362_H',
  'STATUTE_362_H_CITATION',
  'STATUTE_365_P_2',
  'STATUTE_365_P_2_CITATION',
  'STATUTE_521_A_2_A',
  'STATUTE_521_A_2_A_CITATION',
  'STATUTE_521_A_2_B',
  'STATUTE_521_A_2_B_CITATION',
  'STATUTE_521_A_6',
  'STATUTE_521_A_6_CITATION',
  'STATUTE_524_C',
  'STATUTE_524_C_CITATION',
  'STATUTE_722',
  'STATUTE_722_CITATION',
  'STATUTE_DISABLED_VETERAN',
  'STATUTE_DISABLED_VETERAN_CITATION',
  'STATUTE_HOMELAND_DEFENSE',
  'STATUTE_HOMELAND_DEFENSE_CITATION',
];

describe("the guide's quotes", () => {
  it('the_quotes_in_formText_are_a_closed_list', () => {
    const names = [...formText.matchAll(/^export const (ILND_\w*|STATUTE_\w*)/gm)].map((m) => m[1]);
    expect(names.sort()).toEqual([...CLOSED_LIST].sort());
    expect(CLOSED_LIST).toHaveLength(29);
  });

  it('holds the forms’ own words', () => {
    // Form 101 (12/26), form_b101.pdf, page 7
    expect(FORM_101_PART_7_HEADING).toBe('Part 7: Sign Below');
    // Form 122A-1 (12/19), b_122a-1.pdf, page 1
    expect(FORM_122A1_SUPP_INSTRUCTION).toBe(
      'If you believe that you are exempted from a presumption of abuse because you do not have primarily consumer debts or because of qualifying military service, complete and file Statement of Exemption from Presumption of Abuse Under § 707(b)(2) (Official Form 122A-1Supp) with this form.'
    );
  });

  it('holds the statutes’ own words (Cornell LII, § 521 [S10] and § 362 [S25])', () => {
    expect(STATUTE_521_A_2_B_CITATION).toBe('11 U.S.C. § 521(a)(2)(B)');
    expect(STATUTE_521_A_2_B).toBe(
      '(a) The debtor shall—\n[…]\n(2) if an individual debtor’s schedule of assets and liabilities includes debts which are secured by property of the estate—\n[…]\n(B) within 30 days after the first date set for the meeting of creditors under section 341(a), or within such additional time as the court, for cause, within such 30-day period fixes, perform his intention with respect to such property, as specified by subparagraph (A) of this paragraph;\n[…]'
    );
    expect(STATUTE_521_A_6_CITATION).toBe('11 U.S.C. § 521(a)(6)');
    expect(STATUTE_521_A_6).toBe(
      '(a) The debtor shall—\n[…]\n(6) in a case under chapter 7 of this title in which the debtor is an individual, not retain possession of personal property as to which a creditor has an allowed claim for the purchase price secured in whole or in part by an interest in such personal property unless the debtor, not later than 45 days after the first meeting of creditors under section 341(a), either—\n(A) enters into an agreement with the creditor pursuant to section 524(c) with respect to the claim secured by such property; or\n(B) redeems such property from the security interest pursuant to section 722; and\n[…]\nIf the debtor fails to so act within the 45-day period referred to in paragraph (6), the stay under section 362(a) is terminated with respect to the personal property of the estate or of the debtor which is affected, such property shall no longer be property of the estate, and the creditor may take whatever action as to such property as is permitted by applicable nonbankruptcy law, unless the court determines on the motion of the trustee filed before the expiration of such 45-day period, and after notice and a hearing, that such property is of consequential value or benefit to the estate, orders appropriate adequate protection of the creditor’s interest, and orders the debtor to deliver any collateral in the debtor’s possession to the trustee.'
    );
    expect(STATUTE_362_H_CITATION).toBe('11 U.S.C. § 362(h)');
    expect(STATUTE_362_H).toBe(
      '(h)(1) In a case in which the debtor is an individual, the stay provided by subsection (a) is terminated with respect to personal property of the estate or of the debtor securing in whole or in part a claim, or subject to an unexpired lease, and such personal property shall no longer be property of the estate if the debtor fails within the applicable time set by section 521(a)(2)—\n(A) to file timely any statement of intention required under section 521(a)(2) with respect to such personal property or to indicate in such statement that the debtor will either surrender such personal property or retain it and, if retaining such personal property, either redeem such personal property pursuant to section 722, enter into an agreement of the kind specified in section 524(c) applicable to the debt secured by such personal property, or assume such unexpired lease pursuant to section 365(p) if the trustee does not do so, as applicable; and\n(B) to take timely the action specified in such statement, as it may be amended before expiration of the period for taking action, unless such statement specifies the debtor’s intention to reaffirm such debt on the original contract terms and the creditor refuses to agree to the reaffirmation on such terms.\n(2) Paragraph (1) does not apply if the court determines, on the motion of the trustee filed before the expiration of the applicable time set by section 521(a)(2), after notice and a hearing, that such personal property is of consequential value or benefit to the estate, and orders appropriate adequate protection of the creditor’s interest, and orders the debtor to deliver any collateral in the debtor’s possession to the trustee. If the court does not so determine, the stay provided by subsection (a) shall terminate upon the conclusion of the hearing on the motion.'
    );
  });

  it('holds the court’s own words (ILND)', () => {
    // [S1] lines 43-45
    expect(ILND_PACKET_COUNTER_PAYMENTS).toBe(
      'Over the counter payments can be made with cash, cashier’s check, certified check, or money order made payable to “Clerk, U.S. Bankruptcy Court.” The Clerk’s Office does not accept personal checks.'
    );
    // [S1] lines 107-110
    expect(ILND_PACKET_FEE_ROUTES).toBe(
      "If the petition or document requires a filing fee, the fee must be sent to the Clerk by electronic payment online, mailing a certified check or money order payable to “Clerk, U.S. Bankruptcy Court” (no cash accepted by mail), or by utilizing the Clerk's Office Drop Box located in the building."
    );
    // [S1] line 111
    expect(ILND_PACKET_MAIL_PAYMENT_LEAD).toBe(
      'Please mail payment by money order or cashier’s check to:'
    );
    // [S1] lines 112-115
    expect(ILND_PACKET_MAIL_CHICAGO).toEqual([
      'Chicago Cases',
      'U.S. Bankruptcy Court, Northern District of Illinois',
      '219 S. Dearborn St, Room 710',
      'Chicago, Illinois 60604',
    ]);
    // [S1] lines 116-119
    expect(ILND_PACKET_MAIL_ROCKFORD).toEqual([
      'Rockford Cases',
      'U.S. Bankruptcy Court, Northern District of Illinois',
      '327 South Church Street',
      'Rockford, Illinois 61101',
    ]);
    // [S11]
    expect(ILND_DROP_BOX_LOCATION_EASTERN).toBe('7th Floor outside of the Intake Office');
    expect(ILND_DROP_BOX_LOCATION_WESTERN).toBe('1st Floor (Atrium) outside of the Intake Office');
    expect(ILND_DROP_BOX_DAYS).toBe('Monday through Friday, excluding federal holidays.');
    // [S9] p.4
    expect(ILND_GUIDE_DISCHARGE).toBe(
      'The bankruptcy discharge gets a debtor out of pre-bankruptcy debts unless an exception to discharge applies to a particular debt.'
    );
  });
});
