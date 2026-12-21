# DigniFi — Trauma-Informed Bankruptcy Filing Platform

<p align="center">
  <img src="assets/img/landing-page.png" alt="DigniFi landing page — hero section with 'Take the first step toward financial relief' headline, Get Started / Sign In / Try Demo buttons, and three value cards: Free to Use, Private & Secure, Legal Information" width="700">
</p>

**Mission**: Democratize access to bankruptcy relief for low-income, pro se Americans by translating complex legal processes into plain-language guidance and auto-populated court forms.

> **CRITICAL**: This platform provides legal **INFORMATION**, never legal **ADVICE**. All development must respect UPL (Unauthorized Practice of Law) boundaries.

## Project Status

**MVP Complete & Deployed** — Full-stack application validated through AI persona testing and live on Heroku (June 2026)

|                    |                                        |
| ------------------ | -------------------------------------- |
| **Pilot District** | Northern District of Illinois (ILND)   |
| **MVP Scope**      | Chapter 7 bankruptcy filing assistance |
| **Next Milestone** | Public beta with coalition partners    |

### Test Results

| Suite                     | Count            | Status          |
| ------------------------- | ---------------- | --------------- |
| Backend (pytest)          | 2,096 (+1 xfail) | Passing         |
| Frontend (vitest)         | 358              | Passing         |
| E2E journeys (Playwright) | 8/8 journeys     | All steps green |

## Quick Start

### Prerequisites

- Docker & Docker Compose (or Colima on macOS)
- Python 3.11+ (for local development without Docker)
- Node.js 20.19+ or 22.12+ (for local development without Docker)

### Running with Docker (Recommended)

```bash
# 1. Copy environment file
cp .env.example .env

# 2. Generate encryption key
python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
# Add the output to FIELD_ENCRYPTION_KEY in .env

# 3. Start services
docker compose up -d

# 4. Run migrations
docker compose exec backend python manage.py migrate

# 5. Load ILND district data
docker compose exec backend python manage.py loaddata ilnd_2025_data

# 6. Seed demo personas (optional — for testing)
docker compose exec backend python manage.py seed_demo_data

# 7. Access the application
# - Frontend: http://localhost:5173
# - Backend API: http://localhost:8000/api
# - Admin: http://localhost:8000/admin
```

### Verify Everything Works

```bash
# Backend tests
docker compose exec backend pytest -q

# Frontend tests
cd frontend && npx vitest run

# Quick persona smoke test (requires Playwright)
python3 docs/testing/test_maria_quick.py
```

### Code Quality Setup (Recommended)

Set up automatic linting and formatting before every commit:

```bash
# One-time setup
pip install pre-commit
pre-commit install
```

This installs pre-commit hooks that automatically:

- Format code with Prettier (frontend) and Black (backend)
- Lint with ESLint (frontend) and Ruff (backend)
- Fix trailing whitespace and other issues

See [CONTRIBUTING.md](CONTRIBUTING.md#code-quality--formatting) for details.

### Local Development (Without Docker)

**Backend:**

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements/development.txt
cp .env.example ../.env
# Edit ../.env with your local database settings
python manage.py migrate
python manage.py runserver
```

**Frontend:**

```bash
cd frontend
npm install
npm run dev
```

## Project Structure

```text
dignifi/
├── backend/                 # Django REST API
│   ├── apps/
│   │   ├── users/          # Authentication & profiles
│   │   ├── audit/          # UPL compliance + analytics logging
│   │   ├── districts/      # District-specific rules & data
│   │   ├── intake/         # Data collection (15-step wizard)
│   │   ├── eligibility/    # Means test calculator
│   │   ├── documents/      # Document scanning pipeline (OCR → draft debts)
│   │   └── forms/          # 21 court forms: registry, fill engine, PDF filler
│   ├── config/             # Django settings (base, dev, prod)
│   └── requirements/       # Python dependencies
├── frontend/               # React 19 + TypeScript SPA
│   ├── src/
│   │   ├── components/     # UI components (wizard, forms, compliance, survey)
│   │   ├── pages/          # IntakeWizard, FormDashboard, Login, Register
│   │   ├── context/        # AuthContext, IntakeContext
│   │   ├── api/            # Typed API client
│   │   └── utils/          # Analytics, helpers
│   └── e2e/                # Playwright page objects & journey specs
├── data/forms/pdfs/        # 69 official AO court PDF templates
└── docs/                   # Reference documentation
    ├── internal/           # PRD, briefs, architecture analysis
    ├── testing/            # Persona briefs, test scripts, run protocol
    ├── reports/            # Usability test reports
    └── superpowers/        # Implementation plans and specs
```

## Technology Stack

- **Backend**: Python 3.11, Django 5.0, Django REST Framework, PostgreSQL 15
- **Frontend**: React 19, Vite 7, TypeScript (Context API for state management)
- **PDF Generation**: pypdf 6.x — 21 form schemas fill the court's templates (20 official AO forms and ILND's own List of Creditors)
- **Authentication**: JWT (djangorestframework-simplejwt) with silent refresh
- **Encryption**: django-encrypted-model-fields (Fernet) for PII
- **Testing**: pytest, vitest, Playwright, vitest-axe (accessibility)
- **CI/CD**: GitHub Actions (lint, backend tests, frontend tests, E2E)
- **Document Scanning**: OpenAI GPT-4o by default, or Gemini 2.0 Flash (chosen by `OCR_PROVIDER`; `OCR_MODEL` overrides the model), opendataloader-pdf, pymupdf
- **Line 43 AI polish**: an optional rewrite of a filer's own explanation, after consent. Anthropic, chosen by `AI_POLISH_PROVIDER` and keyed by `AI_POLISH_API_KEY`; `AI_POLISH_MODEL` overrides the model
- **Infrastructure**: Docker, Docker Compose (dev); Heroku Container Stack (production)

## Core Features

- Document scanning (v2): drag-and-drop upload → OCR by the configured provider (OpenAI GPT-4o by default) → credit reports extract tradelines into debt drafts (with "From scan" badge); a pay stub fills the employer's name on Schedule I
- User authentication with JWT (access in memory, refresh in localStorage)
- 15-step intake wizard: Your Information → Income → Take-home pay → Expenses → Assets → Amounts Owed → Contracts & Leases → Codebtors → Your Plans → The last few years, part 1 → The last few years, part 2 → Filing fee → Exempt property → Means test → Review & Results
- Chapter 7 means test calculator (11 U.S.C. § 707(b) — annualized CMI vs. Census median by household size)
- Filing fee (Form 101 line 8): the filer chooses how to pay. An installments answer adds Form 103A, filled from the payment schedule the filer types on the Filing fee step of the intake wizard. A waiver request adds Form 103B, filled from the intake. The court's limit (150% of the HHS poverty guideline) and the filer's own Form 103B figure are shown as information (28 U.S.C. § 1930(f)).
- 21 court forms (Form 101 through Schedules A/B–J, and the court's List of Creditors); each filer's packet holds 15–19 of them
- PDF download — each form's schema fills its official AO court template via pypdf
- A UPL acknowledgment on the Review step, which Complete waits for, comes before any form is generated
- Post-task usability survey (3 Likert + 2 open text)
- Fire-and-forget analytics via AuditLog API
- WCAG 2.1 AA accessibility (ARIA labels, keyboard nav, skip links)
- Trauma-informed language throughout ("amounts owed" not "debt")

## Development Guidelines

### UPL Compliance (CRITICAL)

**Never use these phrases:**

- "You should file Chapter 7"
- "I recommend..."
- "Based on your situation, file X"

**Always use information-only language:**

- "You may be eligible for Chapter 7 if..."
- "Chapter 7 typically requires..."
- "This information is not legal advice"

See `docs/UPL_COMPLIANCE.md` for complete guidelines.

### Plain Language

- Target 6th-8th grade reading level (Flesch-Kincaid)
- Define legal terms on first use
- Use trauma-informed language (see `docs/TRAUMA_INFORMED_DESIGN.md`)

### Data Security

- **Encrypt all PII** (SSN, income data, creditor information)
- Never log PII in error messages
- Use HTTPS in production
- JWT access tokens expire after 30 minutes
- Synthetic SSNs for testing use IRS-reserved 900-xx range

## Testing

```bash
# Backend (2,096 tests + 1 xfail)
docker compose exec backend pytest -q

# Frontend (358 tests)
cd frontend && npx vitest run

# Full E2E (8 Playwright journeys; backend running and seeded)
cd frontend && npm run e2e

# Quick smoke test (Maria only)
python3 docs/testing/test_maria_quick.py
```

## API Documentation

Key endpoints:

| Method | Path                                              | Description                             |
| ------ | ------------------------------------------------- | --------------------------------------- |
| POST   | `/api/token/obtain/`                              | JWT login                               |
| POST   | `/api/token/refresh/`                             | Refresh access token                    |
| POST   | `/api/intake/sessions/`                           | Create intake session                   |
| PATCH  | `/api/intake/sessions/{id}/`                      | Update session data (nested serializer) |
| POST   | `/api/intake/sessions/{id}/complete/`             | Finalize intake                         |
| POST   | `/api/intake/sessions/{id}/calculate_means_test/` | Run means test                          |
| POST   | `/api/forms/generate_all/`                        | Generate every form in the packet       |
| GET    | `/api/forms/?session={id}`                        | List generated forms                    |

## Contributing

1. Review `docs/UPL_COMPLIANCE.md` — UPL boundaries are non-negotiable
2. Follow plain-language guidelines (`docs/PLAIN_LANGUAGE_GUIDE.md`)
3. Use trauma-informed design principles (`docs/TRAUMA_INFORMED_DESIGN.md`)
4. Open PRs against `develop`; `develop` is promoted to `main`, and `main` to `prod`, by fast-forward (see `CONTRIBUTING.md`)
5. All PRs must pass CI (lint, security scan, backend tests, frontend tests, E2E)
6. Keep backend coverage at 90%+ (CI fails below it)

## Deployment

**Production checklist:**

- [ ] Generate new `DJANGO_SECRET_KEY`
- [ ] Generate new `FIELD_ENCRYPTION_KEY`
- [ ] Set `DEBUG=False`
- [ ] Configure HTTPS/SSL
- [ ] Set up database backups
- [ ] Configure email service
- [ ] Review security settings in `config/settings/production.py`

Production runs on Heroku from the `prod` branch. A deploy fast-forwards `prod` to `main`, then runs `git push heroku prod:main`. Only the owner deploys.

## License

This project is licensed under the [GNU Affero General Public License v3.0 or later (AGPL-3.0-or-later)](LICENSE).

You may use, modify, and share it, and run it as a service. If you share a modified version, or let people use one over a network, you must offer them its complete source under the same license. See `LICENSE` for full terms.

## Contact

**Project Lead**: Courtney Richardson
**Organization**: DigniFi (Social Impact Startup)

---

**Legal Disclaimer**: This software provides legal information only and does not constitute legal advice. Users should consult a licensed attorney for legal advice specific to their situation.
