# CHAPTER 6: CODING

## 6.1 CORE DETECTION, VERIFICATION, AND ML PIPELINE (`backend/`)

The following implementation forms the core analytical and verification backend of **SENTINEL**. Unlike basic keyword-matching scripts, the pipeline integrates SSRF-safe network inspection, multi-modal text/document/OCR extraction, contextual negation-aware risk rules, an explainable heuristic evidence index, and a modular TF-IDF + Logistic Regression advisory classifier.

### 6.1.1 Project folder structure
```text
sentinel/
│
├── .vscode/
│   ├── launch.json
│   ├── settings.json
│   └── tasks.json
│
├── backend/
│   ├── alembic/
│   │   └── versions/0001_initial_schema.py
│   ├── app/
│   │   ├── api/routes/
│   │   │   ├── assessments.py
│   │   │   ├── dashboard.py
│   │   │   ├── datasets.py
│   │   │   ├── health.py
│   │   │   └── knowledge_base.py
│   │   ├── core/
│   │   │   ├── config.py
│   │   │   ├── database.py
│   │   │   ├── logging_config.py
│   │   │   └── security.py
│   │   ├── models/db_models.py
│   │   ├── schemas/
│   │   │   ├── assessment.py
│   │   │   ├── common.py
│   │   │   └── dataset.py
│   │   ├── services/
│   │   │   ├── extractors/
│   │   │   │   ├── document_extractor.py
│   │   │   │   ├── image_extractor.py
│   │   │   │   └── text_normalizer.py
│   │   │   ├── application_verifier.py
│   │   │   ├── company_verifier.py
│   │   │   ├── dataset_service.py
│   │   │   ├── guidance.py
│   │   │   ├── ml_classifier.py
│   │   │   ├── orchestrator.py
│   │   │   ├── risk_engine.py
│   │   │   ├── scoring.py
│   │   │   ├── seed_data.py
│   │   │   └── url_analyzer.py
│   │   └── main.py
│   ├── tests/
│   ├── Dockerfile
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   │   ├── api/client.ts
│   │   ├── components/
│   │   │   ├── Layout.tsx
│   │   │   ├── ProcessingOverlay.tsx
│   │   │   └── RiskBadge.tsx
│   │   ├── pages/
│   │   │   ├── AboutPage.tsx
│   │   │   ├── AnalyzePage.tsx
│   │   │   ├── DashboardPage.tsx
│   │   │   ├── DatasetExplorerPage.tsx
│   │   │   ├── HistoryPage.tsx
│   │   │   └── ResultsPage.tsx
│   │   ├── types/sentinel.ts
│   │   ├── App.tsx
│   │   └── main.tsx
│   ├── Dockerfile
│   ├── nginx.conf
│   └── package.json
│
├── samples/
│   ├── generate_samples.py
│   ├── legit_internship_notice.png
│   └── scam_internship_poster.png
│
├── docs/
│   ├── ARCHITECTURE.md
│   └── ML_MODEL_CARD.md
│
├── docker-compose.yml
└── sentinel.code-workspace
```

### 6.1.2 Environment setup and dependency installation
Creates a dedicated Python virtual environment inside `backend/`, installs the FastAPI, SQLAlchemy, document/OCR extraction, and Scikit-learn dependencies, and verifies installation.

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 6.1.3 SSRF-safe URL and upload security validation (`app/core/security.py`)
Validates user-supplied URLs prior to any external HTTP request or redirect hop, blocking private RFC1918 networks, loopback addresses, cloud metadata endpoints, embedded credentials, and non-HTTP schemes, while restricting uploaded evidence extensions.

```python
from __future__ import annotations

import ipaddress
import socket
from pathlib import Path
from typing import Optional, Tuple
from urllib.parse import urlparse

from fastapi import Header, HTTPException, status

ALLOWED_SCHEMES = {"http", "https"}
BLOCKED_HOSTNAMES = {
    "localhost",
    "localhost.localdomain",
    "ip6-localhost",
    "ip6-loopback",
    "metadata.google.internal",
    "metadata",
}
ALLOWED_UPLOAD_EXTENSIONS = {".pdf", ".txt", ".docx", ".png", ".jpg", ".jpeg", ".webp"}


class SSRFBlockedError(Exception):
    """Raised when a URL resolves to a disallowed or unsafe destination."""


def _is_disallowed_ip(ip_obj: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    return (
        ip_obj.is_private
        or ip_obj.is_loopback
        or ip_obj.is_link_local
        or ip_obj.is_multicast
        or ip_obj.is_reserved
        or ip_obj.is_unspecified
    )


def validate_public_http_url(raw_url: str, resolve_dns: bool = True) -> Tuple[str, list[str]]:
    if not raw_url or not isinstance(raw_url, str):
        raise SSRFBlockedError("Empty or invalid URL.")

    candidate = raw_url.strip()
    if len(candidate) > 2048:
        raise SSRFBlockedError("URL exceeds maximum allowed length (2048 chars).")

    if "://" not in candidate:
        candidate = f"https://{candidate}"

    parsed = urlparse(candidate)
    if parsed.scheme.lower() not in ALLOWED_SCHEMES:
        raise SSRFBlockedError(f"Disallowed URL scheme '{parsed.scheme}'. Only http and https are permitted.")

    if parsed.username or parsed.password:
        raise SSRFBlockedError("URLs containing embedded credentials are not permitted.")

    hostname = (parsed.hostname or "").strip().lower().rstrip(".")
    if not hostname:
        raise SSRFBlockedError("URL is missing a valid hostname.")

    if hostname in BLOCKED_HOSTNAMES or hostname.endswith(".local") or hostname.endswith(".internal"):
        raise SSRFBlockedError(f"Access to internal or reserved hostname '{hostname}' is blocked.")

    try:
        literal_ip = ipaddress.ip_address(hostname)
        if _is_disallowed_ip(literal_ip):
            raise SSRFBlockedError("Direct access to private, loopback, or reserved IP addresses is blocked.")
        return candidate, [str(literal_ip)]
    except ValueError:
        pass

    if "." not in hostname:
        raise SSRFBlockedError(f"Hostname '{hostname}' is not a valid public domain.")

    resolved_ips: list[str] = []
    if resolve_dns:
        try:
            addr_info = socket.getaddrinfo(hostname, None, type=socket.SOCK_STREAM)
        except socket.gaierror:
            return candidate, []

        for entry in addr_info:
            ip_str = entry[4][0]
            try:
                ip_obj = ipaddress.ip_address(ip_str)
            except ValueError:
                continue
            if _is_disallowed_ip(ip_obj):
                raise SSRFBlockedError(
                    f"Hostname '{hostname}' resolved to restricted IP range ({ip_str})."
                )
            if ip_str not in resolved_ips:
                resolved_ips.append(ip_str)

    return candidate, resolved_ips
```

### 6.1.4 Image validation and Tesseract OCR extraction (`app/services/extractors/image_extractor.py`)
Safely verifies uploaded screenshot files with Pillow, enforces a `12000×12000` pixel safety threshold, converts images to grayscale for Tesseract OCR when available, and explicitly logs OCR limitations without fabricating unextracted text.

```python
from __future__ import annotations

import io
import shutil
from PIL import Image, ImageOps, UnidentifiedImageError

from app.core.security import sanitize_filename
from app.schemas.assessment import ExtractedEvidenceOut

try:
    import pytesseract
except ImportError:
    pytesseract = None


def _is_tesseract_available() -> bool:
    if pytesseract is None:
        return False
    return shutil.which("tesseract") is not None


def extract_image_evidence(filename: str, content: bytes) -> ExtractedEvidenceOut:
    safe_name = sanitize_filename(filename)

    if not content:
        return ExtractedEvidenceOut(
            source_type="IMAGE",
            source_label=f"Uploaded Image ({safe_name})",
            extracted_text="",
            extraction_status="EMPTY_FILE",
            limitations_note="Uploaded image was empty (0 bytes).",
            metadata={"filename": safe_name, "size_bytes": 0},
        )

    try:
        with Image.open(io.BytesIO(content)) as img:
            img.verify()

        with Image.open(io.BytesIO(content)) as img:
            fmt = img.format or "UNKNOWN"
            width, height = img.size
            if width > 12000 or height > 12000:
                return ExtractedEvidenceOut(
                    source_type="IMAGE",
                    source_label=f"Uploaded Image ({safe_name})",
                    extracted_text="",
                    extraction_status="REJECTED_DIMENSIONS",
                    limitations_note="Image dimensions exceed safe analysis threshold (12000x12000 px).",
                    metadata={"filename": safe_name, "format": fmt, "width": width, "height": height},
                )

            if not _is_tesseract_available():
                return ExtractedEvidenceOut(
                    source_type="IMAGE",
                    source_label=f"Uploaded Image ({safe_name})",
                    extracted_text="",
                    extraction_status="OCR_UNAVAILABLE",
                    limitations_note=(
                        "Image validated successfully, but the Tesseract OCR binary is not installed in this "
                        "runtime environment. Paste screenshot text manually or run via Docker with Tesseract enabled."
                    ),
                    metadata={"filename": safe_name, "format": fmt, "width": width, "height": height, "ocr_engine": "unavailable"},
                )

            gray = ImageOps.grayscale(img)
            raw_text = pytesseract.image_to_string(gray)
            cleaned = raw_text.strip()
            limitation = (
                "OCR text may contain character recognition inaccuracies depending on screenshot resolution, "
                "fonts, or compression. Always verify quoted values against the original image."
            )
            if not cleaned:
                limitation = "OCR completed, but no readable text was detected in this image."

            return ExtractedEvidenceOut(
                source_type="IMAGE",
                source_label=f"Uploaded Image OCR ({safe_name})",
                extracted_text=cleaned,
                extraction_status="OCR_EXTRACTED" if cleaned else "NO_TEXT_FOUND",
                limitations_note=limitation,
                metadata={"filename": safe_name, "format": fmt, "width": width, "height": height, "ocr_engine": "tesseract"},
            )
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        return ExtractedEvidenceOut(
            source_type="IMAGE",
            source_label=f"Uploaded Image ({safe_name})",
            extracted_text="",
            extraction_status="INVALID_IMAGE",
            limitations_note=f"File could not be verified as a valid image: {type(exc).__name__}.",
            metadata={"filename": safe_name, "size_bytes": len(content)},
        )
```

### 6.1.5 Contextual negation-aware risk detection (`app/services/risk_engine.py`)
Evaluates sentence-level risk rules across eight recruitment fraud categories while inspecting local negation windows so protective statements (e.g., *"Applicants are not required to pay any registration fee"*) are honored rather than misclassified.

```python
NEGATION_PREFIX_RE = re.compile(
    r"\b(no|not|never|neither|nor|without|zero|none|free of|exempt from|does not|do not|don't|"
    r"will not|won't|never ask|not required|not charged|no charges|no hidden|beware of|do not pay)\b",
    re.I,
)


def _is_negated_clause(sentence: str, match_start: int, match_end: int) -> bool:
    """Inspect local context window around a match for negation or anti-scam disclaimer language."""
    window_start = max(0, match_start - 70)
    window_end = min(len(sentence), match_end + 45)
    local_slice = sentence[window_start:window_end]
    if NEGATION_PREFIX_RE.search(local_slice):
        return True
    if re.search(
        r"\b(does\s+not\s+charge|do\s+not\s+charge|never\s+ask|no\s+(fee|fees|payment|deposit)\s+(is|are)\s+(required|charged)|"
        r"beware\s+of\s+(fraud|scam|fake)|scam\s+alert)\b",
        sentence,
        re.I,
    ):
        return True
    return False
```

### 6.1.6 Explainable risk assessment and scoring (`app/services/scoring.py`)
Aggregates evidence-backed findings with per-category diminishing returns, computes normalized evidence coverage, enforces `INSUFFICIENT INFORMATION` safeguards on sparse inputs, and separates suspicious signals, contradictions, unverified claims, and missing data.

```python
SEVERITY_BASE_WEIGHTS = {
    SeverityLevel.LOW: 8.0,
    SeverityLevel.MEDIUM: 18.0,
    SeverityLevel.HIGH: 30.0,
    SeverityLevel.CRITICAL: 44.0,
}

CONFIDENCE_MULTIPLIER = {
    ConfidenceLevel.LOW: 0.65,
    ConfidenceLevel.MEDIUM: 0.85,
    ConfidenceLevel.HIGH: 1.0,
}


def compute_evidence_coverage(
    opportunity: OpportunityInput,
    evidence_records: List[ExtractedEvidenceOut],
    url_verifications: List[UrlVerificationOut],
) -> float:
    score = 0.0
    if opportunity.company_name and opportunity.company_name.strip():
        score += 0.14
    if opportunity.job_title and opportunity.job_title.strip():
        score += 0.08
    if (opportunity.job_description and len(opportunity.job_description.strip()) >= 80) or (
        opportunity.message_text and len(opportunity.message_text.strip()) >= 60
    ):
        score += 0.24
    elif opportunity.job_description or opportunity.message_text or opportunity.offer_letter_details:
        score += 0.12

    if opportunity.recruiter_email or opportunity.recruitment_email:
        score += 0.14
    if opportunity.website_url:
        score += 0.14
        web = next((u for u in url_verifications if u.url_role == "website_url"), None)
        if web and web.accessible:
            score += 0.08
    if opportunity.application_url:
        score += 0.10
    if opportunity.compensation_info or opportunity.location or opportunity.application_requirements:
        score += 0.08
    if any(ev.source_type in {"DOCUMENT", "IMAGE"} and ev.extracted_text for ev in evidence_records):
        score += 0.10

    return round(min(1.0, score), 2)
```

### 6.1.7 Modular advisory NLP classifier (`app/services/ml_classifier.py`)
Trains a TF-IDF (`1–2` n-grams) + class-balanced Logistic Regression classifier on the labeled synthetic/reference dataset with stratified train/test evaluation and exposes top contributing terms as a replaceable advisory signal.

```python
class ModularNLPClassifier:
    MODEL_VERSION = "tfidf-logreg-v1.0-synthetic-advisory"

    def __init__(self) -> None:
        self.vectorizer: Optional[TfidfVectorizer] = None
        self.clf: Optional[LogisticRegression] = None
        self.metadata: Optional[ModelMetadata] = None

    def train_from_records(self, records: List[DatasetRecord]) -> Optional[ModelMetadata]:
        usable = [
            r for r in records
            if r.content_text and len(r.content_text.strip()) >= 15 and r.label in {
                "LEGITIMATE", "SUSPICIOUS", "CONTRADICTORY", "IMPERSONATED"
            }
        ]
        if len(usable) < 8:
            self.vectorizer = None
            self.clf = None
            self.metadata = None
            return None

        texts = [r.content_text for r in usable]
        labels = [0 if r.label == "LEGITIMATE" else 1 for r in usable]
        if len(set(labels)) < 2:
            return None

        origins = sorted({r.data_origin for r in usable})
        stratify_arg = labels if min(labels.count(0), labels.count(1)) >= 2 else None
        X_train, X_test, y_train, y_test = train_test_split(
            texts, labels, test_size=0.25, random_state=42, stratify=stratify_arg
        )

        vec = TfidfVectorizer(ngram_range=(1, 2), max_features=1500, stop_words="english")
        X_train_mat = vec.fit_transform(X_train)
        clf = LogisticRegression(max_iter=500, class_weight="balanced", random_state=42)
        clf.fit(X_train_mat, y_train)

        test_acc: Optional[float] = None
        test_f1: Optional[float] = None
        if len(X_test) >= 2 and len(set(y_test)) >= 1:
            preds = clf.predict(vec.transform(X_test))
            test_acc = round(float(accuracy_score(y_test, preds)), 3)
            test_f1 = round(float(f1_score(y_test, preds, average="macro", zero_division=0)), 3)

        self.vectorizer = vec
        self.clf = clf
        self.metadata = ModelMetadata(
            version=self.MODEL_VERSION,
            trained_on_records=len(usable),
            origins_used=origins,
            train_size=len(X_train),
            test_size=len(X_test),
            test_accuracy=test_acc,
            test_macro_f1=test_f1,
            limitations=(
                "Trained on a small synthetic and reference seed corpus for prototype demonstration. "
                "Advisory text score is NOT calibrated against real-world fraud prevalence."
            ),
        )
        return self.metadata
```

### 6.1.8 End-to-end assessment pipeline orchestrator (`app/services/orchestrator.py`)
Coordinates multi-modal extraction, read-only URL and company verification, contextual risk analysis, scoring, ML prediction, preventive guidance generation, and transactional database persistence. The pipeline flow is illustrated in Figure 6.1.

```text
Input (Text / URLs / PDF / DOCX / Image)
  ──► Multi-Modal Extractors (Text + Document + Tesseract OCR)
  ──► SSRF-Safe URL Analyzer & 5-Tier Company Verifier
  ──► Contextual Negation-Aware Risk Engine (8 Categories)
  ──► Explainable Evidence Index + Advisory TF-IDF Signal
  ──► "Before You Proceed" Guidance ──► PostgreSQL / SQLite
```
*Fig 6.1 End-to-end multi-modal assessment pipeline inside SENTINEL*

```python
def run_assessment_pipeline(
    opportunity: OpportunityInput,
    uploaded_files: Optional[List[Tuple[str, bytes]]] = None,
    db: Optional[Session] = None,
    allow_network: Optional[bool] = None,
    persist: bool = True,
) -> AssessmentReportOut:
    evidence_records, labeled_texts, provided_count = build_text_evidence_segments(opportunity)

    for filename, content in uploaded_files or []:
        safe_name = sanitize_filename(filename)
        ext = Path(safe_name).suffix.lower()
        if ext in IMAGE_EXTENSIONS:
            ev = extract_image_evidence(safe_name, content)
        elif ext in ALLOWED_UPLOAD_EXTENSIONS:
            ev = extract_document_text(safe_name, content)
        else:
            ev = ExtractedEvidenceOut(
                source_type="FILE",
                source_label=f"Uploaded File ({safe_name})",
                extracted_text="",
                extraction_status="UNSUPPORTED",
                limitations_note=f"Unsupported file extension '{ext}'.",
                metadata={"filename": safe_name},
            )
        evidence_records.append(ev)
        if ev.extracted_text:
            labeled_texts[ev.source_label] = ev.extracted_text

    url_verifications: List[UrlVerificationOut] = []
    for role, url_val in [
        ("website_url", opportunity.website_url),
        ("application_url", opportunity.application_url),
        ("social_url", opportunity.social_url),
    ]:
        if url_val and url_val.strip():
            uv, page_text = analyze_url_safely(
                url_role=role,
                raw_url=url_val.strip(),
                company_name=opportunity.company_name,
                allow_network=allow_network,
            )
            url_verifications.append(uv)
            if page_text:
                ev = ExtractedEvidenceOut(
                    source_type="WEB_PAGE",
                    source_label=f"Inspected Web Page ({uv.domain or role})",
                    extracted_text=page_text,
                    extraction_status="EXTRACTED",
                    limitations_note="Extracted strictly via read-only HTTP GET of visible HTML text.",
                    metadata={"url_role": role, "status_code": uv.status_code},
                )
                evidence_records.append(ev)
                labeled_texts[ev.source_label] = page_text

    company_verification = verify_company(
        opportunity=opportunity,
        url_verifications=url_verifications,
        db=db,
        allow_network=allow_network,
    )
    combined_text = "\n".join(labeled_texts.values())
    application_verification = verify_application_process(
        opportunity=opportunity,
        combined_text=combined_text,
        url_verifications=url_verifications,
        company_verification=company_verification,
    )
    findings, negated_contexts = run_contextual_detection(
        opportunity=opportunity,
        labeled_texts=labeled_texts,
        url_verifications=url_verifications,
        company_verification=company_verification,
    )
    risk_assessment = assess_risk(
        opportunity=opportunity,
        findings=findings,
        negated_contexts=negated_contexts,
        company_verification=company_verification,
        url_verifications=url_verifications,
        evidence_records=evidence_records,
    )
    ml_signal = ml_classifier.predict(combined_text, db=db)
    recommended_actions, before_you_proceed, executive_summary = build_recommendations_and_guidance(
        opportunity=opportunity,
        findings=findings,
        risk_assessment=risk_assessment,
        company_verification=company_verification,
        application_verification=application_verification,
    )
```

---

## 6.2 FASTAPI BACKEND APPLICATION AND TESTING

### 6.2.1 Application bootstrap and startup seeding (`app/main.py`)
Initializes database tables, idempotently populates the synthetic benchmark dataset and reference companies, trains the advisory NLP classifier on startup, applies CORS restrictions, and exposes versioned API routes under `/api/v1`.

```python
@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    configure_logging(settings.log_level)
    logger.info("Starting %s v%s (%s)", settings.app_name, settings.app_version, settings.app_env)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        ensure_seed_data(db)
        ml_classifier.ensure_trained(db)
    finally:
        db.close()
    yield
    logger.info("Shutting down %s", settings.app_name)


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="SENTINEL API",
        description="Explainable Multi-Modal AI Framework for Detecting and Preventing Internship & Employment Scams",
        version=settings.app_version,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=False,
        allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "X-Admin-Key"],
    )

    @app.exception_handler(Exception)
    async def safe_global_exception_handler(_request: Request, exc: Exception):
        logger.exception("Unhandled error during request: %s", type(exc).__name__)
        return JSONResponse(
            status_code=500,
            content={"detail": "An internal analysis error occurred. Please check inputs or try again."},
        )

    api_prefix = "/api/v1"
    app.include_router(health.router, prefix=api_prefix)
    app.include_router(assessments.router, prefix=api_prefix)
    app.include_router(datasets.router, prefix=api_prefix)
    app.include_router(knowledge_base.router, prefix=api_prefix)
    app.include_router(dashboard.router, prefix=api_prefix)
    return app
```

### 6.2.2 Multi-modal assessment endpoints (`app/api/routes/assessments.py`)
Provides both JSON (`POST /api/v1/assessments/analyze`) and multipart file-upload (`POST /api/v1/assessments/analyze-multimodal`) endpoints, enforcing file count, extension allowlist, and upload byte limits before invoking the pipeline.

```python
@router.post("/analyze", response_model=AssessmentReportOut, status_code=status.HTTP_201_CREATED)
async def analyze_opportunity_json(
    payload: OpportunityInput,
    db: Session = Depends(get_db),
):
    """Analyze recruitment details submitted as structured JSON."""
    if not _has_any_meaningful_input(payload, 0):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide at least one recruitment detail (text, company name, URL, or file) to analyze.",
        )
    return run_assessment_pipeline(opportunity=payload, db=db, persist=True)
```

### 6.2.3 Automated verification test suite (`pytest`)
Executes 32 automated unit and integration tests covering contextual fee detection, negated fee handling, SSRF IP blocking, document/image extraction, dataset deduplication, and API error handling.

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

---

## 6.3 REACT + TYPESCRIPT FRONTEND AND DOCKER DEPLOYMENT

### 6.3.1 Blurred processing overlay with non-repeating awareness quotes (`frontend/src/components/ProcessingOverlay.tsx`)
Displays a full-viewport backdrop-blurred loading modal during assessment execution alongside a non-repeating shuffled queue of recruitment-safety awareness quotes in small italics.

```tsx
function pickNextUniqueQuote(): string {
  try {
    const last = localStorage.getItem(LAST_QUOTE_KEY);
    let queue: string[] = JSON.parse(localStorage.getItem(QUEUE_STORAGE_KEY) || "[]");
    if (!Array.isArray(queue) || queue.length === 0) {
      queue = [...AWARENESS_QUOTES].sort(() => Math.random() - 0.5);
      if (last && queue[0] === last && queue.length > 1) {
        [queue[0], queue[queue.length - 1]] = [queue[queue.length - 1], queue[0]];
      }
    }
    const next = queue.shift() || AWARENESS_QUOTES[0];
    localStorage.setItem(QUEUE_STORAGE_KEY, JSON.stringify(queue));
    localStorage.setItem(LAST_QUOTE_KEY, next);
    return next;
  } catch {
    return AWARENESS_QUOTES[Math.floor(Math.random() * AWARENESS_QUOTES.length)];
  }
}
```

### 6.3.2 Docker Compose full-stack orchestration (`docker-compose.yml`)
Packages PostgreSQL 16, the Tesseract-enabled FastAPI backend (running Alembic migrations on boot), and the production Nginx-served React frontend into a single reproducible deployment.

```yaml
services:
  db:
    image: postgres:16-alpine
    restart: unless-stopped
    environment:
      POSTGRES_DB: sentinel
      POSTGRES_USER: sentinel
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:-sentinel_dev_pass}
    volumes:
      - sentinel_pgdata:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U sentinel -d sentinel"]
      interval: 5s
      timeout: 5s
      retries: 10

  backend:
    build:
      context: ./backend
    restart: unless-stopped
    depends_on:
      db:
        condition: service_healthy
    environment:
      APP_ENV: production
      DATABASE_URL: postgresql+psycopg://sentinel:${POSTGRES_PASSWORD:-sentinel_dev_pass}@db:5432/sentinel
      CORS_ORIGINS: http://localhost:3000,http://localhost:5173
      EXTERNAL_VERIFICATION_ENABLED: ${EXTERNAL_VERIFICATION_ENABLED:-true}
      ADMIN_API_KEY: ${ADMIN_API_KEY:-change-me-in-production}
    ports:
      - "8000:8000"

  frontend:
    build:
      context: ./frontend
    restart: unless-stopped
    depends_on:
      - backend
    ports:
      - "3000:80"

volumes:
  sentinel_pgdata:
```

### 6.3.3 Run the full-stack application
```powershell
docker compose up -d --build
```
The web application opens at `http://localhost:3000`, backed by the FastAPI API at `http://localhost:8000` (`/docs` for interactive OpenAPI documentation) and PostgreSQL 16 for persistent assessment and dataset storage.
