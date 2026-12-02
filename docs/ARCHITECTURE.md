# SENTINEL System Architecture

## 1. End-to-End Pipeline

```
User Input (JSON / Multipart Files)
   │
   ├──► Text Normalizer & Evidence Segmenter
   ├──► Document Extractor (PDF / DOCX / TXT)
   ├──► Image Validator & OCR Extractor (Pillow + Tesseract)
   │
   ├──► SSRF-Safe URL Analyzer (validate_public_http_url -> hop-by-hop GET -> BeautifulSoup)
   │
   ├──► Company Verification Engine (Reference Registry + Website + Email Domain + DNS MX + RDAP)
   │        └── Separates: Verified | Partially Verified | Unverified | Contradictory | Unavailable
   │
   ├──► Application & Process Verification (Domain alignment, premature PII, payment flags)
   │
   ├──► Contextual Negation-Aware Risk Detection Engine (8 Risk Categories)
   │        └── Extracts exact verbatim evidence quotes + honors negated/anti-scam contexts
   │
   ├──► Explainable Risk Assessment & Evidence Index (0–100, non-calibrated)
   │        └── Distinguishes suspicious activity, inconsistencies, unverified claims, missing info
   │
   ├──► Modular Advisory NLP Signal (TF-IDF + LogisticRegression)
   │
   └──► Guidance Generator ("Before You Proceed" + Recommended Actions) ──► PostgreSQL / SQLite
```

## 2. Database Schema

Managed via SQLAlchemy 2.0 ORM (`backend/app/models/db_models.py`) and Alembic migrations (`backend/alembic/`):

- `assessments`: Master assessment summary, score, category, confidence, coverage, and full serialized report snapshot.
- `submitted_opportunities`: Normalized submitted fields (`phone_provided` boolean flag instead of storing raw phone numbers unnecessarily).
- `evidence_records`: Extracted text per modality along with extraction status and explicit limitations.
- `findings`: Individual evidence-backed findings with category, severity, verbatim quote, source, explanation, impact, and recommended action.
- `company_verifications`: 5-tier verification lists and sources checked.
- `url_verifications`: Per-URL technical flags, status codes, redirect chains, HTTPS status, and domain alignment.
- `dataset_versions` & `dataset_records`: Versioned dataset storage with `data_origin` provenance and `content_hash` deduplication constraint.
- `detection_rules`, `verified_company_records`, `source_references`, `assessment_feedback`.

## 3. Extensibility for Future Research

The ML layer (`app/services/ml_classifier.py`) exposes a clean `predict(text, db)` contract returning `MLSignalOut`. Future transformer encoders, cross-encoder company-claim verifiers, or visual offer-letter layout detectors can be plugged into `orchestrator.py` without modifying downstream scoring or frontend schemas.
