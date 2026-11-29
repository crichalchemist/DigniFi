/**
 * The two definitions step 10 shows under "What does … mean on this form?" (forms step 4f-ii, F2,
 * R-29), pinned word for word to the sources fetched on 2026-11-28 (COV-11): 11 U.S.C. § 101(11)
 * from uscode.house.gov, and the Garnishment entry of the court's Instructions for Bankruptcy
 * Forms for Individuals (Rev. April 2025). Paragraph (11) is normalized by 4e's rule (U+2060
 * removed, an enumerator's U+00A0 and space read as one space, one line per paragraph).
 */

import { describe, expect, it } from 'vitest';
import {
  GARNISHMENT_GLOSSARY,
  GARNISHMENT_GLOSSARY_CITATION,
  STATUTE_101_11,
  STATUTE_101_11_CITATION,
} from '../constants/formText';

const PARAGRAPH_11 = [
  '(11) The term “custodian” means—',
  '(A) receiver or trustee of any of the property of the debtor, appointed in a case or proceeding not under this title;',
  '(B) assignee under a general assignment for the benefit of the debtor’s creditors; or',
  '(C) trustee, receiver, or agent under applicable law, or under a contract, that is appointed or authorized to take charge of property of the debtor for the purpose of enforcing a lien against such property, or for the purpose of general administration of such property for the benefit of the debtor’s creditors.',
].join('\n');

describe('the definitions step 10 shows are the sources’ own words', () => {
  it('shows 11 U.S.C. § 101(11) whole, one line a paragraph', () => {
    expect(STATUTE_101_11).toBe(PARAGRAPH_11);
    expect(STATUTE_101_11_CITATION).toBe('11 U.S.C. § 101(11)');
  });

  it('shows the instructions’ Garnishment entry whole, as printed', () => {
    // Both of the entry's sentences (FR-GARNISH): the second is the one that names wages and a
    // bank account
    expect(GARNISHMENT_GLOSSARY).toBe(
      'A procedure by which a creditor can reach money of yours that is in the hands of a third party to satisfy a debt. Garnishments are sometimes used by creditors to obtain money from your wages or bank account.'
    );
    expect(GARNISHMENT_GLOSSARY_CITATION).toBe(
      'Instructions for Bankruptcy Forms for Individuals, Glossary, page 42'
    );
  });
});
