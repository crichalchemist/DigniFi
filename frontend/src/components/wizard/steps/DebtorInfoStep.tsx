/**
 * Debtor Info Step - Personal information collection
 *
 * Trauma-informed design:
 * - Clear explanation of why information is needed
 * - Privacy assurance messaging
 * - Dignity-preserving field labels
 * - Plain language help text
 */

import { useState, useEffect, useMemo } from 'react';
import { FormField, FormSelect } from '../../common';
import { useAuth } from '../../../context/AuthContext';
import { formatPhone } from '../../../utils/formatPhone';
import { ILND_COUNTIES } from '../../../constants/counties';
import {
  COUNSELING_REQUIREMENT_INTRO,
  COUNTY_NOT_CHOSEN,
  COUNTY_OUTSIDE_DISTRICT,
  HOME_ZIP_ERROR,
  SSN_SAVED,
} from '../../../constants/copy';
import type { DebtorInfo, PetitionAnswers } from '../../../types/api';
import { PetitionQuestions } from './petition/PetitionQuestions';
import { firstPetitionGap } from './petition/petitionGaps';
import { zipDigits } from './petition/masks';

interface DebtorInfoStepProps {
  initialData?: Partial<DebtorInfo>;
  onDataChange: (data: Partial<DebtorInfo>) => void;
  onValidationChange: (isValid: boolean) => void;
  // The wizard holds the county, because it saves under `household`, not `debtor_info`
  county: string | null;
  onCountyChange: (county: string | null) => void;
  // Form 101's questions, which the wizard holds and saves under `petition_answers` (4b)
  petition: PetitionAnswers;
  onPetitionChange: (next: PetitionAnswers) => void;
  pendingSecrets: { itin?: string; other_ssn?: string };
  onSecretChange: (key: 'itin' | 'other_ssn', value: string) => void;
  /** Removes a saved ITIN or other number on the server (F10) */
  onSecretDelete?: (key: 'itin' | 'other_ssn') => Promise<void>;
  division: 'Eastern' | 'Western' | null;
}

// US States for dropdown
const US_STATES = [
  { value: 'IL', label: 'Illinois' },
  { value: 'IN', label: 'Indiana' },
  { value: 'WI', label: 'Wisconsin' },
  // Add more states as needed for MVP
];

export function DebtorInfoStep({
  initialData,
  onDataChange,
  onValidationChange,
  county,
  onCountyChange,
  petition,
  onPetitionChange,
  pendingSecrets,
  onSecretChange,
  onSecretDelete,
  division,
}: DebtorInfoStepProps) {
  const [formData, setFormData] = useState<Partial<DebtorInfo>>(initialData || {});
  const { user } = useAuth();

  // Date-of-birth bounds for the native picker: at least 18, at most 110.
  const { minDob, maxDob } = useMemo(() => {
    const now = new Date();
    const iso = (yearsAgo: number) =>
      new Date(now.getFullYear() - yearsAgo, now.getMonth(), now.getDate())
        .toISOString()
        .split('T')[0];
    return { maxDob: iso(18), minDob: iso(110) };
  }, []);

  // Lock the contact email to the address chosen at registration — the user
  // can't change their sign-in identity mid-intake. Depend only on the auth
  // email; the functional updater no-ops when it already matches, so we don't
  // need formData.email in the dependency array (which would re-fire on its own
  // write). Keeping the effect (vs. seeding state) backfills if the user object
  // resolves after this step mounts.
  useEffect(() => {
    if (!user?.email) return;
    setFormData((prev) => (prev.email === user.email ? prev : { ...prev, email: user.email }));
  }, [user?.email]);

  const errors = useMemo<Record<string, string>>(() => {
    const newErrors: Record<string, string> = {};

    // Required fields validation
    if (!formData.first_name?.trim()) {
      newErrors.first_name = 'Please enter your first name';
    }

    if (!formData.last_name?.trim()) {
      newErrors.last_name = 'Please enter your last name';
    }

    if (!formData.date_of_birth) {
      newErrors.date_of_birth = 'Please enter your date of birth';
    } else {
      // Validate age: at least 18, and no older than 110 (likely a typo).
      const dob = new Date(formData.date_of_birth);
      const today = new Date();
      const age = today.getFullYear() - dob.getFullYear();
      if (age < 18) {
        newErrors.date_of_birth = 'You must be 18 or older to file for bankruptcy';
      } else if (age > 110) {
        newErrors.date_of_birth = 'Please check this date — it would make you over 110';
      }
    }

    // A saved SSN counts as given until the filer types a new one (owner ruling Q3)
    if (!formData.ssn?.trim()) {
      if (!formData.ssn_saved) newErrors.ssn = 'Please enter your Social Security Number';
    } else if (!/^\d{3}-?\d{2}-?\d{4}$/.test(formData.ssn)) {
      newErrors.ssn = 'Please enter a valid Social Security Number (XXX-XX-XXXX)';
    }

    if (!formData.street_address?.trim()) {
      newErrors.street_address = 'Please enter your street address';
    }

    if (!formData.city?.trim()) {
      newErrors.city = 'Please enter your city';
    }

    if (!formData.state) {
      newErrors.state = 'Please select your state';
    }

    if (!formData.zip_code?.trim()) {
      newErrors.zip_code = 'Please enter your ZIP code';
    } else if (!/^(\d{5}|\d{9})$/.test(formData.zip_code.replace(/\D/g, ''))) {
      // Judged on its digits, so a stored ZIP+4 loads valid; typing is masked to digits and
      // Form 101 line 5 prints nine (owner ruling Q1)
      newErrors.zip_code = HOME_ZIP_ERROR;
    }

    if (!formData.email?.trim()) {
      newErrors.email = 'Please enter your email address';
    } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(formData.email)) {
      newErrors.email = 'Please enter a valid email address';
    }

    if (!formData.phone?.trim()) {
      newErrors.phone = 'Please enter your phone number';
    } else if (!/^\d{3}-?\d{3}-?\d{4}$/.test(formData.phone)) {
      newErrors.phone = 'Please enter a valid phone number (XXX-XXX-XXXX)';
    }

    if (!county) newErrors.county = COUNTY_NOT_CHOSEN;

    return newErrors;
  }, [formData, county]);

  // Continue waits for every field above and every Form 101 yes/no below; a detail never holds it
  const isValid = Object.keys(errors).length === 0 && firstPetitionGap(petition) === null;

  // Update parent when form data changes
  useEffect(() => {
    onDataChange(formData);
    onValidationChange(isValid);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [formData, isValid]);

  const handleChange = (field: keyof DebtorInfo, value: string) => {
    setFormData((prev) => ({ ...prev, [field]: value }));
  };

  return (
    <div className="debtor-info-step">
      {/* The one requirement the wizard can't meet for the filer, as information (spec §6.1) */}
      <div className="section-intro">
        <p className="section-description">{COUNSELING_REQUIREMENT_INTRO}</p>
      </div>

      {/* Privacy assurance */}
      <div className="info-box">
        <svg className="info-icon" viewBox="0 0 20 20" fill="currentColor" aria-hidden="true">
          <path
            fillRule="evenodd"
            d="M5 9V7a5 5 0 0110 0v2a2 2 0 012 2v5a2 2 0 01-2 2H5a2 2 0 01-2-2v-5a2 2 0 012-2zm8-2v2H7V7a3 3 0 016 0z"
            clipRule="evenodd"
          />
        </svg>
        <div>
          <h3 className="info-title">Your information is secure</h3>
          <p className="info-message">
            All personal information is encrypted and stored securely. We only collect what's
            required for bankruptcy forms.
          </p>
        </div>
      </div>

      {/* Personal Information */}
      <section className="form-section">
        <h3 className="section-title">Personal Information</h3>

        <div className="form-row">
          <FormField
            label="First Name"
            name="first_name"
            type="text"
            value={formData.first_name || ''}
            onChange={(e) => handleChange('first_name', e.target.value)}
            error={errors.first_name}
            required
            autoComplete="given-name"
          />

          <FormField
            label="Middle Name"
            name="middle_name"
            type="text"
            value={formData.middle_name || ''}
            onChange={(e) => handleChange('middle_name', e.target.value)}
            autoComplete="additional-name"
            helpText="Optional"
          />

          <FormField
            label="Last Name"
            name="last_name"
            type="text"
            value={formData.last_name || ''}
            onChange={(e) => handleChange('last_name', e.target.value)}
            error={errors.last_name}
            required
            autoComplete="family-name"
          />
        </div>

        <div className="form-row">
          <FormField
            label="Date of Birth"
            name="date_of_birth"
            type="date"
            value={formData.date_of_birth || ''}
            onChange={(e) => handleChange('date_of_birth', e.target.value)}
            error={errors.date_of_birth}
            required
            autoComplete="bday"
            min={minDob}
            max={maxDob}
            helpText="Must be 18 or older"
          />

          <FormField
            label="Social Security Number"
            name="ssn"
            type="text"
            value={formData.ssn || ''}
            onChange={(e) => handleChange('ssn', e.target.value)}
            error={errors.ssn}
            required
            autoComplete="off"
            placeholder="XXX-XX-XXXX"
            helpText={
              formData.ssn_saved && !formData.ssn
                ? SSN_SAVED
                : '🔒 Required for bankruptcy filing. Your SSN is encrypted and never shared.'
            }
          />
        </div>
      </section>

      {/* Contact Information */}
      <section className="form-section">
        <h3 className="section-title">Contact Information</h3>

        <FormField
          label="Street Address"
          name="street_address"
          type="text"
          value={formData.street_address || ''}
          onChange={(e) => handleChange('street_address', e.target.value)}
          error={errors.street_address}
          required
          autoComplete="street-address"
        />

        <div className="form-row">
          <FormField
            label="City"
            name="city"
            type="text"
            value={formData.city || ''}
            onChange={(e) => handleChange('city', e.target.value)}
            error={errors.city}
            required
            autoComplete="address-level2"
          />

          <FormSelect
            label="State"
            name="state"
            options={US_STATES}
            value={formData.state || ''}
            onChange={(value) => handleChange('state', value)}
            error={errors.state}
            required
          />

          <FormField
            label="ZIP Code"
            name="zip_code"
            type="text"
            inputMode="numeric"
            value={formData.zip_code || ''}
            // Digits only, at most nine, applied before any length limit (owner ruling Q1)
            onChange={(e) => handleChange('zip_code', zipDigits(e.target.value))}
            error={errors.zip_code}
            required
            autoComplete="postal-code"
            placeholder="XXXXX"
          />
        </div>

        <div className="form-row">
          <FormSelect
            label="County"
            name="county"
            options={ILND_COUNTIES.map((name) => ({ value: name, label: name }))}
            value={county ?? ''}
            onChange={(value) => onCountyChange(value || null)}
            error={errors.county}
            required
            helpText={COUNTY_OUTSIDE_DISTRICT}
          />
        </div>

        <div className="form-row">
          <FormField
            label="Email Address"
            name="email"
            type="email"
            value={formData.email || ''}
            onChange={(e) => handleChange('email', e.target.value)}
            error={errors.email}
            readOnly
            required
            autoComplete="email"
            helpText="From your account — this is where we'll send important updates"
          />

          <FormField
            label="Phone Number"
            name="phone"
            type="tel"
            inputMode="numeric"
            maxLength={12}
            value={formData.phone || ''}
            onChange={(e) => handleChange('phone', formatPhone(e.target.value))}
            error={errors.phone}
            required
            autoComplete="tel"
            placeholder="XXX-XXX-XXXX"
          />
        </div>
      </section>

      <PetitionQuestions
        answers={petition}
        onChange={onPetitionChange}
        pendingSecrets={pendingSecrets}
        onSecretChange={onSecretChange}
        onSecretDelete={onSecretDelete}
        division={division}
        fieldsAboveComplete={Object.keys(errors).length === 0}
      />
    </div>
  );
}

export default DebtorInfoStep;
