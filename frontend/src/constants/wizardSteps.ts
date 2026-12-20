/**
 * The intake wizard's steps, in order. A refusal names the step that fixes it by its key, and
 * `/intake?step=<key>` opens that step.
 */
export const WIZARD_STEPS = [
  { number: 1, label: 'Your Information', key: 'debtor_info' },
  { number: 2, label: 'Income', key: 'income_info' },
  { number: 3, label: 'Take-home pay', key: 'take_home_pay' },
  { number: 4, label: 'Expenses', key: 'expense_info' },
  { number: 5, label: 'Assets', key: 'assets' },
  { number: 6, label: 'Amounts Owed', key: 'debts' },
  { number: 7, label: 'Contracts & Leases', key: 'contracts' },
  { number: 8, label: 'Codebtors', key: 'codebtors' },
  { number: 9, label: 'Your Plans', key: 'plans' },
  { number: 10, label: 'The last few years, part 1', key: 'last_few_years_1' },
  { number: 11, label: 'The last few years, part 2', key: 'last_few_years_2' },
  { number: 12, label: 'Filing fee', key: 'filing_fee' },
  { number: 13, label: 'Exempt property', key: 'exemptions' },
  { number: 14, label: 'Means test', key: 'means_test' },
  { number: 15, label: 'Review & Results', key: 'review' },
];
