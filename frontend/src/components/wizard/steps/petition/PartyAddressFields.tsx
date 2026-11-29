/**
 * A name and an address in Form 101's words (spec §6.0's party-and-address block): name where the
 * block has one, street, P.O. Box where it has one, city, state and ZIP. A second street line where
 * the caller names a key for one (Form 107's rows); Form 101's blocks have none, and step 1's street
 * label says to include the unit (F-9). Each box's name is its key, passed in (PF2-T8-5), or what
 * `nameOf` makes of it.
 */
import { FormField, FormSelect } from '../../../common';
import { AB_ADDRESS_LINE_2_LABEL } from '../../../../constants/copy';
import {
  AB_CITY_LABEL,
  AB_STATE_LABEL,
  AB_ZIP_LABEL,
  CLAIM_STREET_LABEL,
  FORM_101_PO_BOX,
} from '../../../../constants/formText';
import { PETITION_TEXT_LIMITS } from '../../../../constants/petitionLimits';
import { zipDigits } from './masks';
import { US_STATES_AND_TERRITORIES } from './usStates';

/** The keys of `T` whose values are text */
type TextKey<T> = {
  [K in keyof T]-?: T[K] extends string | null | undefined ? K : never;
}[keyof T] &
  string;

interface PartyAddressFieldsProps<T extends object> {
  answers: T;
  onChange: (changes: Partial<T>) => void;
  /** The name box and its label, where the block has one */
  name?: { key: TextKey<T>; label: string };
  streetKey: TextKey<T>;
  /** The second street line, where the record has a key for one */
  street2Key?: TextKey<T>;
  poBoxKey?: TextKey<T>;
  cityKey: TextKey<T>;
  stateKey: TextKey<T>;
  zipKey: TextKey<T>;
  /** Each text box's cap by its key (default: Form 101's and 101A's) */
  limits?: Partial<Record<string, number>>;
  /** Each control's name from its key (default: the key) */
  nameOf?: (key: string) => string;
  /** What a cleared state select writes: null removes a PetitionAnswers key (the default) */
  emptyState?: null | '';
}

export function PartyAddressFields<T extends object>({
  answers,
  onChange,
  name,
  streetKey,
  street2Key,
  poBoxKey,
  cityKey,
  stateKey,
  zipKey,
  limits = PETITION_TEXT_LIMITS,
  nameOf = (key) => key,
  emptyState = null,
}: PartyAddressFieldsProps<T>) {
  const valueOf = (key: TextKey<T>) => (answers[key] as string | null | undefined) ?? '';
  const change = (key: TextKey<T>, value: string | null) =>
    onChange({ [key]: value } as Partial<T>);

  const text = (key: TextKey<T>, label: string) => (
    <FormField
      label={label}
      name={nameOf(key)}
      type="text"
      maxLength={limits[key]}
      value={valueOf(key)}
      onChange={(e) => change(key, e.target.value)}
    />
  );

  return (
    <div className="address-fields">
      {name && text(name.key, name.label)}
      {text(streetKey, CLAIM_STREET_LABEL)}
      {street2Key && text(street2Key, AB_ADDRESS_LINE_2_LABEL)}
      {poBoxKey && text(poBoxKey, FORM_101_PO_BOX)}
      {text(cityKey, AB_CITY_LABEL)}
      <div className="form-row">
        <FormSelect
          label={AB_STATE_LABEL}
          name={nameOf(stateKey)}
          options={US_STATES_AND_TERRITORIES}
          value={valueOf(stateKey)}
          onChange={(value) => change(stateKey, value || emptyState)}
        />
        {/* Digits only, applied before any length limit, so no native maxLength (Q1, PF2-4) */}
        <FormField
          label={AB_ZIP_LABEL}
          name={nameOf(zipKey)}
          type="text"
          inputMode="numeric"
          autoComplete="off"
          value={valueOf(zipKey)}
          onChange={(e) => change(zipKey, zipDigits(e.target.value))}
        />
      </div>
    </div>
  );
}
