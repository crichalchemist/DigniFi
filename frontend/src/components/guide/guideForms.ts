import type { FormType } from '../../types/api';

// The six forms a packet holds only by rule, in filing order. The backend test
// test_guide_layout_facts.py holds this list to the registry's forms that don't always apply.
export const GUIDE_CONDITIONAL_FORMS: readonly FormType[] = [
  'form_101a',
  'form_103a',
  'form_103b',
  'form_108',
  'form_122a1_supp',
  'form_122a2',
];
