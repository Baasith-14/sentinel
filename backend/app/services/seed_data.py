from __future__ import annotations

import hashlib
from sqlalchemy.orm import Session

from app.models.db_models import (
    DatasetRecord,
    DatasetVersion,
    DetectionRule,
    SourceReference,
    VerifiedCompanyRecord,
)
from app.services.risk_engine import CONTEXTUAL_RULES

SYNTHETIC_SEED_VERSION = "v1.0-synthetic-seed"

SEED_DATASET_RECORDS = [
    {
        "external_id": "SYN-001",
        "data_origin": "SYNTHETIC_DATA",
        "label": "SUSPICIOUS",
        "category": "Recruitment Payment Risk",
        "title": "Upfront Registration Fee Internship Offer",
        "company_name": "Apex Global Tech Solutions",
        "domain": "apex-careers-portal.xyz",
        "content_text": (
            "Congratulations! You are selected for Software Engineering Intern without interview. "
            "Pay ₹2,500 registration fee within 12 hours to secure your internship position and receive your joining kit."
        ),
        "indicators": ["upfront_registration_fee", "no_interview", "artificial_urgency", "suspicious_tld"],
        "source_reference": "SENTINEL Synthetic Benchmark v1.0",
    },
    {
        "external_id": "SYN-002",
        "data_origin": "SYNTHETIC_DATA",
        "label": "SUSPICIOUS",
        "category": "Recruitment Payment Risk",
        "title": "Refundable Security Deposit for Remote Laptop",
        "company_name": "CloudWave Systems",
        "domain": "cloudwave-hr.club",
        "content_text": (
            "Your remote analyst offer is ready. Before onboarding, transfer a refundable security deposit of $150 "
            "for laptop shipping. Failure to pay today will result in offer cancellation."
        ),
        "indicators": ["refundable_deposit", "urgency_threat", "suspicious_tld"],
        "source_reference": "SENTINEL Synthetic Benchmark v1.0",
    },
    {
        "external_id": "SYN-003",
        "data_origin": "SYNTHETIC_DATA",
        "label": "IMPERSONATED",
        "category": "Identity and Impersonation Risk",
        "title": "Brand Impersonation via Free Webmail",
        "company_name": "Infosys",
        "domain": "infosys-hiring-desk.xyz",
        "content_text": (
            "Dear Candidate, Infosys HR Team (infosys.hr.careers2026@gmail.com) has shortlisted you for direct joining. "
            "Send your Aadhaar card, PAN card, and bank account details to complete verification."
        ),
        "indicators": ["free_webmail_impersonation", "domain_mismatch", "premature_pii"],
        "source_reference": "SENTINEL Synthetic Benchmark v1.0",
    },
    {
        "external_id": "SYN-004",
        "data_origin": "SYNTHETIC_DATA",
        "label": "IMPERSONATED",
        "category": "Identity and Impersonation Risk",
        "title": "Lookalike Domain Recruiter Outreach",
        "company_name": "Microsoft",
        "domain": "micros0ft-interns.top",
        "content_text": (
            "Official invite from Microsoft Student Recruiting. Visit http://micros0ft-interns.top/apply and submit "
            "a $45 background verification fee to unlock your internship portal."
        ),
        "indicators": ["typosquatting_domain", "non_https", "verification_fee"],
        "source_reference": "SENTINEL Synthetic Benchmark v1.0",
    },
    {
        "external_id": "SYN-005",
        "data_origin": "SYNTHETIC_DATA",
        "label": "SUSPICIOUS",
        "category": "Manipulation and Pressure Risk",
        "title": "WhatsApp-Only Onboarding with Countdown Pressure",
        "company_name": "BrightFuture Digital",
        "domain": None,
        "content_text": (
            "Urgent hiring! Only 2 slots left. Message our HR manager on WhatsApp immediately within 3 hours "
            "or you will lose your slot forever. Instant offer letter issued."
        ),
        "indicators": ["whatsapp_only", "artificial_urgency", "instant_offer"],
        "source_reference": "SENTINEL Synthetic Benchmark v1.0",
    },
    {
        "external_id": "SYN-006",
        "data_origin": "SYNTHETIC_DATA",
        "label": "SUSPICIOUS",
        "category": "Compensation and Opportunity Risk",
        "title": "Unrealistic Daily Typing Income Offer",
        "company_name": "FastEarn Associates",
        "domain": "bit.ly",
        "content_text": (
            "Earn ₹25,000 per day doing simple copy paste and form filling from home. No skills required. "
            "Pay ₹999 portal activation charge to start earning today."
        ),
        "indicators": ["unrealistic_pay", "shortened_url", "activation_charge"],
        "source_reference": "SENTINEL Synthetic Benchmark v1.0",
    },
    {
        "external_id": "SYN-007",
        "data_origin": "SYNTHETIC_DATA",
        "label": "CONTRADICTORY",
        "category": "Compensation and Opportunity Risk",
        "title": "Contradictory Stipend and Paid Certificate Requirement",
        "company_name": "NexaBridge Analytics",
        "domain": "nexabridge-interns.netlify.app",
        "content_text": (
            "This is an unpaid internship for 3 months, yet offers a monthly stipend of ₹30,000 upon joining. "
            "Mandatory paid certification fee of ₹1,800 before joining is a condition of employment."
        ),
        "indicators": ["contradictory_compensation", "paid_training_condition", "free_hosting"],
        "source_reference": "SENTINEL Synthetic Benchmark v1.0",
    },
    {
        "external_id": "SYN-008",
        "data_origin": "SYNTHETIC_DATA",
        "label": "SUSPICIOUS",
        "category": "Information and Privacy Risk",
        "title": "Premature Banking and Identity Document Harvesting",
        "company_name": "Veridian Staffing",
        "domain": "forms.gle",
        "content_text": (
            "Before scheduling any interview, upload front and back copies of your passport, SSN, bank account number, "
            "and debit card CVV via our Google Form link to confirm identity."
        ),
        "indicators": ["premature_pii", "banking_credential_request", "generic_form"],
        "source_reference": "SENTINEL Synthetic Benchmark v1.0",
    },
    {
        "external_id": "SYN-009",
        "data_origin": "SYNTHETIC_DATA",
        "label": "LEGITIMATE",
        "category": "Legitimate Benchmark",
        "title": "Corporate Software Engineering Intern with Anti-Scam Disclaimer",
        "company_name": "Stripe",
        "domain": "stripe.com",
        "content_text": (
            "Join our Backend Engineering Internship team. Candidates complete a coding assessment followed by "
            "two technical interviews. Applicants are not required to pay any registration fee at any stage. "
            "Beware of scammers asking for money — we never charge fees for interviews or onboarding."
        ),
        "indicators": ["negated_fee_statement", "structured_interview", "corporate_domain"],
        "source_reference": "SENTINEL Synthetic Benchmark v1.0",
    },
    {
        "external_id": "SYN-010",
        "data_origin": "SYNTHETIC_DATA",
        "label": "LEGITIMATE",
        "category": "Legitimate Benchmark",
        "title": "Small Local Studio Data Science Internship",
        "company_name": "Kestrel Civic Lab",
        "domain": "kestrelcivic.org",
        "content_text": (
            "We are a 12-person civic data studio hiring a summer Data Analysis Intern. Please submit your resume "
            "and GitHub portfolio via our careers page. Shortlisted applicants will have a 30-minute portfolio review "
            "and a technical conversation. Monthly stipend ₹18,000; zero fee is charged."
        ),
        "indicators": ["reasonable_stipend", "portfolio_interview", "negated_fee_statement"],
        "source_reference": "SENTINEL Synthetic Benchmark v1.0",
    },
    {
        "external_id": "SYN-011",
        "data_origin": "SYNTHETIC_DATA",
        "label": "LEGITIMATE",
        "category": "Legitimate Benchmark",
        "title": "University Research Assistant Posting",
        "company_name": "OpenSystems Research Group",
        "domain": "opensystems-lab.edu",
        "content_text": (
            "Applications are open for Undergraduate Research Interns in distributed systems. Submit a CV and "
            "transcripts. Selection includes faculty panel interview. Stipend funded by research grant; "
            "no application or deposit fee is required."
        ),
        "indicators": ["academic_process", "negated_fee_statement"],
        "source_reference": "SENTINEL Synthetic Benchmark v1.0",
    },
    {
        "external_id": "SYN-012",
        "data_origin": "SYNTHETIC_DATA",
        "label": "LEGITIMATE",
        "category": "Legitimate Benchmark",
        "title": "Standard Product Design Internship",
        "company_name": "Zoho",
        "domain": "zoho.com",
        "content_text": (
            "Product Design Intern role in Chennai. Responsibilities include wireframing, user research, and design "
            "systems collaboration. Hiring process involves portfolio screening, design assignment, and panel interview. "
            "We do not charge any fee for recruitment or training."
        ),
        "indicators": ["clear_responsibilities", "multi_stage_interview", "negated_fee_statement"],
        "source_reference": "SENTINEL Synthetic Benchmark v1.0",
    },
    {
        "external_id": "SYN-013",
        "data_origin": "SYNTHETIC_DATA",
        "label": "LEGITIMATE",
        "category": "Legitimate Benchmark",
        "title": "Short Unfamiliar Startup Role (Non-Fraudulent)",
        "company_name": "Banyan Route Logistics",
        "domain": None,
        "content_text": (
            "Looking for a Junior Operations Intern in Bengaluru for 3 months. Send resume to hr@banyanroute.in. "
            "Two interview rounds with the operations lead."
        ),
        "indicators": ["short_legitimate_post", "unfamiliar_small_business"],
        "source_reference": "SENTINEL Synthetic Benchmark v1.0",
    },
    {
        "external_id": "SYN-014",
        "data_origin": "SYNTHETIC_DATA",
        "label": "INSUFFICIENT_INFO",
        "category": "Insufficient Evidence",
        "title": "Minimal Ambiguous Message Without Context",
        "company_name": None,
        "domain": None,
        "content_text": "Internship opening available for CSE students. Interested candidates reply for details.",
        "indicators": ["missing_company", "missing_url", "missing_terms"],
        "source_reference": "SENTINEL Synthetic Benchmark v1.0",
    },
]

REFERENCE_COMPANIES = [
    {
        "company_name": "Google",
        "canonical_domain": "google.com",
        "official_website": "https://about.google",
        "careers_url": "https://www.google.com/about/careers/applications/",
        "official_emails": ["google.com"],
        "registration_info": "Publicly traded corporation (Alphabet Inc., NASDAQ: GOOGL).",
        "source_reference": "Public Corporate Careers Directory",
    },
    {
        "company_name": "Microsoft",
        "canonical_domain": "microsoft.com",
        "official_website": "https://www.microsoft.com",
        "careers_url": "https://careers.microsoft.com",
        "official_emails": ["microsoft.com"],
        "registration_info": "Publicly traded corporation (Microsoft Corporation, NASDAQ: MSFT).",
        "source_reference": "Public Corporate Careers Directory",
    },
    {
        "company_name": "Infosys",
        "canonical_domain": "infosys.com",
        "official_website": "https://www.infosys.com",
        "careers_url": "https://www.infosys.com/careers/",
        "official_emails": ["infosys.com"],
        "registration_info": "Publicly listed IT services company (Infosys Limited, NSE: INFY / NYSE: INFY).",
        "source_reference": "Public Corporate Careers Directory",
    },
    {
        "company_name": "TCS",
        "canonical_domain": "tcs.com",
        "official_website": "https://www.tcs.com",
        "careers_url": "https://www.tcs.com/careers",
        "official_emails": ["tcs.com"],
        "registration_info": "Publicly listed IT services company (Tata Consultancy Services Limited, NSE: TCS).",
        "source_reference": "Public Corporate Careers Directory",
    },
    {
        "company_name": "Stripe",
        "canonical_domain": "stripe.com",
        "official_website": "https://stripe.com",
        "careers_url": "https://stripe.com/jobs",
        "official_emails": ["stripe.com"],
        "registration_info": "Stripe, Inc. — financial infrastructure platform.",
        "source_reference": "Public Corporate Careers Directory",
    },
    {
        "company_name": "Zoho",
        "canonical_domain": "zoho.com",
        "official_website": "https://www.zoho.com",
        "careers_url": "https://www.zoho.com/careers/",
        "official_emails": ["zoho.com", "zohocorp.com"],
        "registration_info": "Zoho Corporation Pvt. Ltd.",
        "source_reference": "Public Corporate Careers Directory",
    },
    {
        "company_name": "GitHub",
        "canonical_domain": "github.com",
        "official_website": "https://github.com",
        "careers_url": "https://github.com/about/careers",
        "official_emails": ["github.com"],
        "registration_info": "GitHub, Inc.",
        "source_reference": "Public Corporate Careers Directory",
    },
]


def compute_content_hash(title: str, content_text: str, label: str) -> str:
    norm = f"{title.strip().lower()}|{' '.join(content_text.lower().split())}|{label.strip().upper()}"
    return hashlib.sha256(norm.encode("utf-8")).hexdigest()


def ensure_seed_data(db: Session) -> None:
    """Idempotently populate synthetic benchmark dataset, detection rules, and reference companies."""
    version = db.query(DatasetVersion).filter(DatasetVersion.version_tag == SYNTHETIC_SEED_VERSION).first()
    if version is None:
        version = DatasetVersion(
            version_tag=SYNTHETIC_SEED_VERSION,
            name="SENTINEL Synthetic Recruitment Benchmark v1.0",
            source="SENTINEL Internal Research Benchmark (Synthetic Scenarios)",
            license="CC-BY-4.0 (Synthetic Prototype Data)",
            data_origin="SYNTHETIC_DATA",
            download_date="2026-11-29",
            processing_notes=(
                "Clearly labeled synthetic benchmark covering payment scams, brand impersonation, "
                "negated anti-scam disclaimers, contradictory offers, legitimate roles, and sparse inputs."
            ),
            record_count=0,
        )
        db.add(version)
        db.flush()

        inserted = 0
        for item in SEED_DATASET_RECORDS:
            c_hash = compute_content_hash(item["title"], item["content_text"], item["label"])
            exists = db.query(DatasetRecord).filter(DatasetRecord.content_hash == c_hash).first()
            if exists:
                continue
            db.add(
                DatasetRecord(
                    version_id=version.id,
                    external_id=item["external_id"],
                    data_origin=item["data_origin"],
                    label=item["label"],
                    category=item["category"],
                    title=item["title"],
                    company_name=item["company_name"],
                    domain=item["domain"],
                    content_text=item["content_text"],
                    indicators_json=item["indicators"],
                    source_reference=item["source_reference"],
                    content_hash=c_hash,
                )
            )
            inserted += 1
        version.record_count = inserted

    # Seed detection rule catalog
    for rule in CONTEXTUAL_RULES:
        exists = db.query(DetectionRule).filter(DetectionRule.rule_code == rule.code).first()
        if not exists:
            db.add(
                DetectionRule(
                    rule_code=rule.code,
                    category=rule.category.value,
                    name=rule.title,
                    description=rule.explanation,
                    severity=rule.severity.value,
                    negation_aware=rule.negation_sensitive,
                    explanation=rule.explanation,
                    why_it_matters=rule.why_it_matters,
                    recommended_action=rule.recommended_action,
                    is_active=True,
                )
            )

    # Seed reference company records
    for comp in REFERENCE_COMPANIES:
        exists = (
            db.query(VerifiedCompanyRecord)
            .filter(VerifiedCompanyRecord.canonical_domain == comp["canonical_domain"])
            .first()
        )
        if not exists:
            db.add(
                VerifiedCompanyRecord(
                    company_name=comp["company_name"],
                    canonical_domain=comp["canonical_domain"],
                    official_website=comp["official_website"],
                    careers_url=comp["careers_url"],
                    official_emails=comp["official_emails"],
                    registration_info=comp["registration_info"],
                    source_reference=comp["source_reference"],
                    data_origin="EXTERNAL_REFERENCE_DATA",
                )
            )

    # Seed source references
    refs = [
        {
            "name": "SENTINEL Synthetic Benchmark v1.0",
            "url": None,
            "reference_type": "SYNTHETIC_DATA",
            "license": "CC-BY-4.0",
            "notes": "Synthetic scenarios created strictly for pipeline testing and explainability validation; not real-world incident logs.",
        },
        {
            "name": "Public Corporate Careers Directory",
            "url": None,
            "reference_type": "EXTERNAL_REFERENCE_DATA",
            "license": "Public Domain Metadata",
            "notes": "Canonical corporate domains used to test domain-impersonation cross-checks.",
        },
        {
            "name": "RDAP Domain Registration Protocol",
            "url": "https://rdap.org",
            "reference_type": "LIVE_READONLY_VERIFICATION",
            "license": "ICANN / IETF RFC 9083",
            "notes": "Read-only public domain registration lookup when external verification is enabled.",
        },
    ]
    for ref in refs:
        if not db.query(SourceReference).filter(SourceReference.name == ref["name"]).first():
            db.add(SourceReference(**ref))

    db.commit()
