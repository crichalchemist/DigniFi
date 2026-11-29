/**
 * Form 107 line 4's six boxes (R-37, R-45): the three periods in the form's words, each with its
 * year beside it, and wages and business income under each. No total and no figure from the Income
 * step: the form's own totals print on the PDF only.
 */
import type { ReactNode } from 'react';
import { AFFAIRS_YEAR_SO_FAR } from '../../../../constants/copy';
import {
  FORM_107_BUSINESS,
  FORM_107_PERIOD_CURRENT,
  FORM_107_PERIOD_LAST,
  FORM_107_PERIOD_PRIOR,
  FORM_107_WAGES,
} from '../../../../constants/formText';
import type { FinancialAffairs } from '../../../../types/api';
import { fill } from '../assets/assetGaps';
import { AffairsAmount } from './AffairsRows';

export type Period = 'current' | 'last' | 'prior';

/**
 * Lines 4's and 5's three periods, each a fieldset headed by the form's words and its year: "{year}
 * so far" for this year, then the bare years before it. `year` is the stored label, or this year
 * before one is stored (l4Year ?? fillYear), never the browser clock's.
 */
export function PeriodGroups({
  year,
  children,
}: {
  year: number;
  children: (period: Period, year: number) => ReactNode;
}) {
  const periods: { period: Period; heading: string; year: number }[] = [
    {
      period: 'current',
      heading: `${FORM_107_PERIOD_CURRENT} ${fill(AFFAIRS_YEAR_SO_FAR, { year: String(year) })}`,
      year,
    },
    { period: 'last', heading: `${FORM_107_PERIOD_LAST} ${year - 1}`, year: year - 1 },
    { period: 'prior', heading: `${FORM_107_PERIOD_PRIOR} ${year - 2}`, year: year - 2 },
  ];
  return (
    <>
      {periods.map(({ period, heading, year: periodYear }) => (
        <fieldset key={period} className="form-field">
          <legend className="form-label">{heading}</legend>
          {children(period, periodYear)}
        </fieldset>
      ))}
    </>
  );
}

type AmountKey = `l4_${Period}_${'wages' | 'business'}`;

export function IncomeGrid({
  answers,
  year,
  onChange,
}: {
  answers: FinancialAffairs;
  year: number;
  onChange: (changes: Partial<FinancialAffairs>) => void;
}) {
  const box = (key: AmountKey, label: string) => (
    <AffairsAmount
      name={key}
      label={label}
      value={answers[key]}
      onChange={(value) => onChange({ [key]: value })}
    />
  );
  return (
    <PeriodGroups year={year}>
      {(period) => (
        <>
          {box(`l4_${period}_wages`, FORM_107_WAGES)}
          {box(`l4_${period}_business`, FORM_107_BUSINESS)}
        </>
      )}
    </PeriodGroups>
  );
}
