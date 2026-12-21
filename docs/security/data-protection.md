# Data Protection & Encryption

## PII Classification

### Highly Sensitive (Field-Level Encryption Required)

- Social Security Numbers (SSN)
- Income amounts and sources
- Debt amounts and creditor names
- Bank account numbers
- Asset values and descriptions
- Expense amounts

### Sensitive (Database-Level Encryption)

- Full names and aliases
- Addresses (current and previous)
- Phone numbers and email addresses
- Employer information
- Family member information

### Authentication Data

- Passwords (PBKDF2-SHA256 hashed via Django)
- Admin session IDs (database-backed, used by the Django admin and /metrics/; HttpOnly cookie, Secure in production)
- JWT tokens (short-lived, HttpOnly)

## Current Implementation

### Field-Level Encryption

**Technology:** Fernet symmetric encryption (AES-128-CBC + HMAC)

**Implementation:**

- `EncryptedCharField` and `EncryptedTextField` from `django-encrypted-model-fields`, plus a custom `EncryptedDecimalField` in `backend/apps/intake/fields.py`
- Encryption keys stored in environment variable `FIELD_ENCRYPTION_KEY`
- Never commit encryption keys to git

**Encrypted Models:**

- `DebtorInfo.ssn` - Social Security Number
- `AssetInfo.current_value`, `account_number` - Asset values and account numbers
- `DebtInfo.amount_owed`, `account_number`, `creditor_name`, `monthly_payment`, `notes`, `collateral_description`, `date_incurred` - Debt details
- `DebtInfo.street_address`, `street_2`, `city`, `state`, `zip_code`, `outside_us`, `home_payment_line`, `collateral_who`, `offset_answer`, `community_debt`, `lien`, `claim_status`, `notice_parties` - The creditor's address and the filer's answers on Schedules D and E/F (forms 3c3). The foreign key `secured_by` and the counter `next_notice_party_id` are plaintext. The status flags `is_contingent`, `is_unliquidated` and `is_disputed` are dropped (migration 0040)
- `ExecutoryContract.counterparty_name`, `description`, `street_address`, `street_2`, `city`, `state`, `zip_code`, `outside_us`, `lease_kind`, `monthly_payment`, `owes_now` - Contracts and leases (Schedule G). The foreign keys `vehicle_asset` and `owed_debt` are plaintext
- `Codebtor` - every answer: name, address (with `street_2` and `outside_us`), relationship and `links` (Schedule H)
- `ClaimAnswers.answers` - The filer's own answers on Schedules D, E/F, G and H beyond any one row (forms 3c3)
- `FilingFee` - every answer: how the filer will pay the fee (Form 101 line 8), and Form 103B lines 4, 5, 7 and 9
- `MeansTest.calculation_details` - Means test working
- `MeansTest.calculated_cmi`, `median_income_threshold` and `outcome` - from 3h1 (the five old above-median columns and `passes_means_test` were dropped in 4j)
- `MeansTestAnswers.answers` and `debts_answered_on` - the Means test step's answers (Form 122A-2's questions)
- `SecuredDebtAnswers` (every answer column) - each secured debt's Form 122A-2 answers
- `GeneratedForm.field_values` - Resolved form values
- `OCRResult.extracted_data` - Fields read from uploaded documents

**Not encrypted (among others):** `IngestedAggregate.value` (pay-stub gross pay), `AdversaryProceeding.lender_name` and `loan_amount` (a plaintext copy of a student-loan debt's creditor name and balance, until step 5)

4i-ii dropped `form_answers` (whose `value` was plain text, DIG-168) and the three SOFA tables. A database backup taken before that release still holds their rows until the backup expires. Undoing intake `0056` (`migrate intake 0055`, run with 4i-ii's code) recreates the tables empty, so no row comes back that way. To roll code back to an older release, first migrate each app back to that release's leaf migrations, which `showmigrations` on that release's code lists, with the newer code still checked out; only then deploy the older code. On Heroku that is one `heroku run python manage.py migrate <app> <migration>` per app while the newer release is live, on a database without 4j's migrations (see the 4j paragraph below): `heroku releases:rollback` alone runs the older code's `migrate`, which leaves every newer migration applied, `0056` among them, so the tables stay dropped. The target is intake `0055` alone only when the older release is 4i-i's, and only on a database without 4j's migrations. Reversing earlier migrations carries its own losses, outside 4i-ii: undoing intake `0030`, for example, loses the typed fee-waiver answers.

4j's four migrations (districts `0016`, intake `0057`, eligibility `0008`, forms `0014`) dropped twelve retired columns. Their values survive only in a backup taken before the deploy, so back up first (D-12). Each migration writes one count row per column to `AuditLog`, holding only the table's row count. Undoing them is `migrate districts 0015`, `migrate intake 0056`, `migrate eligibility 0007` and `migrate forms 0013`, run with 4j's code under maintenance mode, then the older code goes out at once. Do not run them while the release is live. Between the two steps, 4j's code can't create a row of `districts_district`, `debt_info`, `asset_info`, `means_tests` or `generated_forms`: each dropped column comes back NOT NULL with no database default, all but `passes_means_test`. The undo brings each column back empty, with its default and never a stored value. After 4j's undo, `migrate intake 0055` and the other targets of an older release also run with 4j's code. Production (Heroku, release v31) is far behind 4j, so its first deploy of 4j runs every migration from its leaves up.

### Database Security

**Production Configuration:**

- PostgreSQL 15 with TLS connections
- Role-based access control (RBAC)
- Database credentials in environment variables
- Encrypted backups (pg_dump piped to gpg or cloud storage encryption)

**Development Configuration:**

- Local PostgreSQL instance in Docker
- No production data in development environments
- Synthetic test data only

### Transport Security

**HTTPS Enforcement:**

- All production traffic over TLS 1.3
- HSTS headers to prevent downgrade attacks
- Certificate pinning for mobile apps (future)

**API Security:**

- CORS restrictions (whitelist only)
- No credentials in URL parameters
- JWT tokens in Authorization header (not query string)

## Data Retention Policy

### User Data

**Retention Period:** 22 days after case filing or abandonment

**Auto-Deletion Triggers:**

- User marks case as "filed"
- User explicitly deletes account
- Session abandoned for 22 days (no activity)

**What Gets Deleted:**

- All intake session data
- Generated PDF forms
- Encrypted PII fields
- Asset/debt/income/expense records

### Audit Logs

**Retention Period:** 7 years (compliance requirement)

**What's Logged:**

- Form generation events
- PII access (who accessed what, when)
- Authentication events (login, logout, failures)
- API requests to sensitive endpoints

**Log Redaction:**

- No PII values in logs (only masked/hashed identifiers)
- Request rows hold method, path, status code and IP; the frontend's analytics events add session id, form type, step timings and survey answers (some free text). None of these events has an SSN or dollar-amount field.

## Encryption Key Management

### Current (MVP)

**Single Symmetric Key:**

- Stored in `FIELD_ENCRYPTION_KEY` environment variable
- 32-byte Fernet key (base64-encoded)
- Same key for all encrypted fields

**Generation:**

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

**Storage:**

- Development: `.env` file (gitignored)
- Production: Environment variables or secret manager (AWS Secrets Manager, HashiCorp Vault)

### Planned Improvements

**Key Rotation (6 months post-launch):**

- Multi-key envelope encryption
- Rotate data encryption keys quarterly
- Keep old keys for decryption of historical data
- Re-encrypt on access (lazy rotation)

**Hardware Security Module (12 months post-launch):**

- AWS CloudHSM or Azure Key Vault
- FIPS 140-2 Level 3 compliance
- Key generation and storage in HSM
- Application never has direct key access

## Backup Security

### Current (MVP)

**Local Backups:**

- Docker volume backups (filesystem encryption relies on host OS)
- Manual pg_dump for database snapshots
- Not encrypted at rest (MVP limitation)

### Production Requirements

**Encrypted Backups:**

- S3-compatible storage with server-side encryption (AES-256)
- Separate encryption keys for backups
- Automated daily backups with 7-year retention (audit logs)
- 30-day retention for user data backups (then purge)

**Backup Testing:**

- Quarterly restore drills
- Verify data integrity after restore
- Document restore procedures (disaster recovery runbook)

## Data Minimization

### What We Don't Collect

**Never Stored:**

- Credit card numbers (PCI DSS compliance)
- Bank account passwords
- Biometric data
- Location tracking data
- Browsing history outside the app

**Why:** Data not collected cannot be breached. Only collect what's legally required for bankruptcy forms.

### User Rights

**Right to Access:**

- Users can download all their data (JSON export)
- API endpoint: none yet (no export action exists)

**Right to Deletion:**

- Users can delete their account and all data
- API endpoint: `DELETE /api/intake/sessions/{id}/`
- Audit logs preserved (compliance requirement)

**Right to Correction:**

- Users can edit all intake data before form generation
- Intake data stays editable after forms are generated; a form marked filed keeps the answers it was filed with

## Compliance

### GLBA (Gramm-Leach-Bliley Act)

**Applicability:** May apply as a financial services platform

**Requirements:**

- Safeguards Rule: Implement data security program (✓ Field encryption, audit logs)
- Privacy Rule: Privacy policy explaining data use (⚠️ only a short privacy section in the Terms)
- Pretexting Rule: Prevent identity theft (✓ Authentication required for all access)

### CCPA/CPRA (California Privacy Rights)

**Applicability:** Users in California

**Requirements:**

- Right to know what data is collected (⚠️ not yet: the Terms do not list it)
- Right to deletion (⚠️ session delete API only; no account deletion yet)
- Right to opt-out of data sales (N/A - we don't sell data)
- Privacy policy disclosure (⚠️ only a short privacy section in the Terms)

### State Breach Notification Laws

**All 50 states have breach notification laws**

**Typical Requirements:**

- Notify affected users within 30-90 days
- Notify state attorney general (if > 500 residents affected)
- Provide credit monitoring (if SSNs compromised)
- Document breach in incident report

**DigniFi Response Plan:** See `docs/security/compliance.md#breach-notification`

## File Storage Security

### Generated PDFs (Current MVP)

**Storage Location:** none. Each form's values are kept encrypted in `GeneratedForm.field_values`, and the PDF is filled on each download.

**Security Limitations:**

- No generated PDF is stored; the form values are encrypted at rest (field-level)
- Each download is recorded in the audit log
- Suitable for internal clinic network only

**Deletion:** Auto-deleted after 22 days along with user data

### Planned: S3-Compatible Storage

**Encryption:**

- Server-side encryption (SSE-S3 or SSE-KMS)
- Separate bucket encryption keys
- Encryption at rest and in transit

**Access Control:**

- Pre-signed URLs with 15-minute expiration
- IAM roles for application access (no API keys)
- Bucket policies restrict by IP range

**Audit Logging:**

- S3 access logs to separate bucket
- CloudTrail for API calls
- Alert on unusual access patterns

---

**Last Updated:** March 2026
