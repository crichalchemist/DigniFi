/**
 * Step 10's two definitions (F2, R-29, E1, E2): one collapsed panel on line 10 (the national
 * instructions' Garnishment entry) and one on line 12 (11 U.S.C. § 101(11) whole), each named by
 * its own question and closed by the same neutral pointer to help. No other term gets a panel.
 */
import { WhatDoesThisMean } from '../../WhatDoesThisMean';
import {
  AFFAIRS_GARNISHMENT_GLOSSARY_LEAD,
  PLANS_EFFECTS_HELP,
  WHAT_DOES_CUSTODIAN_MEAN,
  WHAT_DOES_GARNISHED_MEAN,
} from '../../../../constants/copy';
import {
  GARNISHMENT_GLOSSARY,
  GARNISHMENT_GLOSSARY_CITATION,
  STATUTE_101_11,
  STATUTE_101_11_CITATION,
} from '../../../../constants/formText';

/** Line 10's panel */
export function GarnishmentDefinition() {
  return (
    <WhatDoesThisMean
      label={WHAT_DOES_GARNISHED_MEAN}
      citation={GARNISHMENT_GLOSSARY_CITATION}
      note={PLANS_EFFECTS_HELP}
    >
      <p>{AFFAIRS_GARNISHMENT_GLOSSARY_LEAD}</p>
      <p>{GARNISHMENT_GLOSSARY}</p>
    </WhatDoesThisMean>
  );
}

/** Line 12's panel: the statute's paragraphs, one line each, as the source sets them */
export function CustodianDefinition() {
  return (
    <WhatDoesThisMean
      label={WHAT_DOES_CUSTODIAN_MEAN}
      citation={STATUTE_101_11_CITATION}
      note={PLANS_EFFECTS_HELP}
    >
      {STATUTE_101_11.split('\n').map((line, index) => (
        <p key={index}>{line}</p>
      ))}
    </WhatDoesThisMean>
  );
}
