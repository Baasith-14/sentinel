# SENTINEL — Explainable Multi-Modal AI Framework for Detecting and Preventing Internship & Employment Scams

SENTINEL is an evidence-driven, explainable screening and threat-intelligence platform built to help students and job seekers evaluate internship and job opportunities before applying, sharing sensitive documents, or paying fees.

## Key Capabilities

- **Multi-Modal Input Processing**: Accepts structured fields (role, company, recruiter email, compensation, URLs, terms), raw chat/email/offer text, documents (`.pdf`, `.docx`, `.txt`), and recruitment screenshots (`.png`, `.jpg`, `.jpeg`, `.webp` via Pillow + Tesseract OCR where available, with explicit OCR limitation reporting).
- **SSRF-Safe Read-Only URL & Website Verification**: Inspects public HTTP(S) URLs hop-by-hop with strict private/loopback/metadata IP blocking, detects Punycode/lookalike domains, suspicious TLDs, URL shorteners, and generic form hosts, and verifies careers links without ever submitting forms or contacting recruiters.
- **5-Tier Company Verification Engine**: Separates `VERIFIED`, `PARTIALLY VERIFIED`, `UNVERIFIED`, `CONTRADICTORY`, and `INFORMATION NOT AVAILABLE` facts across reference company records, DNS MX lookups, public RDAP registration metadata, and website inspections. Never fabricates company data and never classifies unfamiliar small businesses as fraudulent solely due to unverified status.
- **Contextual & Negation-Aware Risk Engine**: Covers 8 recruitment risk categories (`Recruitment Payment Risk`, `Identity and Impersonation Risk`, `Recruitment Process Risk`, `Manipulation and Pressure Risk`, `Information and Privacy Risk`, `Compensation and Opportunity Risk`, `Technical and Digital Risk`, `Communication Risk`) while honoring negated statements such as *"Applicants are not required to pay any registration fee."*
- **Explainable Scoring & "Before You Proceed" Module**: Computes a transparent Heuristic Evidence Index (`0–100`) across `LOW CONCERN`, `MODERATE CONCERN`, `HIGH CONCERN`, `CRITICAL WARNING`, and `INSUFFICIENT INFORMATION`, paired with prioritized preventive checklists and dynamic monitoring warnings.
- **Dataset Management & Modular ML**: Supports versioned CSV/JSON import, validation, SHA-256 deduplication, provenance tagging (`SYNTHETIC_DATA`, `EXTERNAL_REFERENCE_DATA`, `USER_SUBMITTED_DATA`, `REAL_DATA`), and a modular Scikit-learn TF-IDF + LogisticRegression advisory classifier documented in [docs/ML_MODEL_CARD.md](docs/ML_MODEL_CARD.md).

## Architecture

- **Backend**: Python 3.12+, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, Scikit-learn, BeautifulSoup4, httpx, pypdf, python-docx, Pillow, pytesseract, dnspython
- **Database**: PostgreSQL 16 (Docker) or SQLite (local development default)
- **Frontend**: React 18, TypeScript, Vite, Tailwind CSS, Recharts, Lucide Icons

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for pipeline details.

## Quick Start (Docker Compose — Full Stack)

```bash
docker compose up --build
```

- Frontend UI: `http://localhost:3000`
- Backend API Docs (OpenAPI): `http://localhost:8000/docs`
- PostgreSQL: `localhost:5432` (internal service `db`)

## Local Development Setup

### 1. Backend
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate  |  Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`. Vite proxies `/api/*` requests to `http://127.0.0.1:8000`.

### 3. Run Automated Tests
```bash
cd backend
pytest -v
```

## Security & Responsible Analysis

- External verification is strictly read-only (`GET` only, bounded byte size, bounded redirects).
- SSRF protections reject loopback, RFC1918 private, link-local, cloud metadata, and non-HTTP(S) schemes before initial requests and at every redirect hop.
- Admin dataset mutation endpoints (`POST /api/v1/datasets/import`, `POST /api/v1/datasets/records`) require the `X-Admin-Key` header matching `ADMIN_API_KEY`.
- Sensitive user details like phone numbers are never logged in plaintext operational logs.
