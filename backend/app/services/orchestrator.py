from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import uuid

from sqlalchemy.orm import Session

from app.core.security import ALLOWED_UPLOAD_EXTENSIONS, sanitize_filename
from app.models.db_models import (
    Assessment,
    CompanyVerification,
    EvidenceRecord,
    Finding,
    SubmittedOpportunity,
    UrlVerification,
)
from app.schemas.assessment import (
    AssessmentReportOut,
    ExtractedEvidenceOut,
    OpportunityInput,
    UrlVerificationOut,
)
from app.services.application_verifier import verify_application_process
from app.services.company_verifier import verify_company
from app.services.extractors.document_extractor import extract_document_text
from app.services.extractors.image_extractor import extract_image_evidence
from app.services.extractors.text_normalizer import build_text_evidence_segments
from app.services.guidance import build_recommendations_and_guidance
from app.services.ml_classifier import ml_classifier
from app.services.risk_engine import run_contextual_detection
from app.services.scoring import assess_risk
from app.services.url_analyzer import analyze_url_safely

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}


def run_assessment_pipeline(
    opportunity: OpportunityInput,
    uploaded_files: Optional[List[Tuple[str, bytes]]] = None,
    db: Optional[Session] = None,
    allow_network: Optional[bool] = None,
    persist: bool = True,
) -> AssessmentReportOut:
    """
    Execute SENTINEL's end-to-end multi-modal assessment pipeline:
    1. Multi-modal input & document/OCR extraction
    2. SSRF-safe URL inspection
    3. Read-only Company Verification
    4. Application & Process Verification
    5. Contextual Negation-Aware Risk Detection
    6. Evidence-Based Risk Assessment & Scoring
    7. Advisory ML Text Signal (clearly separated & documented)
    8. Prioritized Actions & 'Before You Proceed' Guidance
    9. Transactional persistence in Database
    """
    evidence_records, labeled_texts, provided_count = build_text_evidence_segments(opportunity)

    # 1. Process uploaded documents & images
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

    # 2. Safe Read-Only URL Analysis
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

    # 3. Company Verification Engine
    company_verification = verify_company(
        opportunity=opportunity,
        url_verifications=url_verifications,
        db=db,
        allow_network=allow_network,
    )

    # 4. Application Verification
    combined_text = "\n".join(labeled_texts.values())
    application_verification = verify_application_process(
        opportunity=opportunity,
        combined_text=combined_text,
        url_verifications=url_verifications,
        company_verification=company_verification,
    )

    # 5. Contextual Risk Detection
    findings, negated_contexts = run_contextual_detection(
        opportunity=opportunity,
        labeled_texts=labeled_texts,
        url_verifications=url_verifications,
        company_verification=company_verification,
    )

    # 6. Explainable Risk Assessment & Scoring
    risk_assessment = assess_risk(
        opportunity=opportunity,
        findings=findings,
        negated_contexts=negated_contexts,
        company_verification=company_verification,
        url_verifications=url_verifications,
        evidence_records=evidence_records,
    )

    # 7. Advisory Modular ML Classifier
    ml_signal = ml_classifier.predict(combined_text, db=db)

    # 8. Recommended Actions & Before You Proceed
    recommended_actions, before_you_proceed, executive_summary = build_recommendations_and_guidance(
        opportunity=opportunity,
        findings=findings,
        risk_assessment=risk_assessment,
        company_verification=company_verification,
        application_verification=application_verification,
    )

    assessment_id = str(uuid.uuid4())
    created_at = datetime.now(timezone.utc)

    report = AssessmentReportOut(
        id=assessment_id,
        created_at=created_at,
        opportunity_title=opportunity.job_title,
        company_name=opportunity.company_name,
        executive_summary=executive_summary,
        risk_assessment=risk_assessment,
        findings=findings,
        company_verification=company_verification,
        application_verification=application_verification,
        url_verifications=url_verifications,
        evidence_records=evidence_records,
        recommended_actions=recommended_actions,
        before_you_proceed=before_you_proceed,
        ml_signal=ml_signal,
    )

    # 9. Persist to Database
    if persist and db is not None:
        db_assessment = Assessment(
            id=assessment_id,
            created_at=created_at,
            opportunity_title=opportunity.job_title,
            company_name=opportunity.company_name,
            risk_score=risk_assessment.risk_score,
            risk_category=risk_assessment.risk_category.value,
            assessment_confidence=risk_assessment.assessment_confidence.value,
            evidence_coverage=risk_assessment.evidence_coverage,
            executive_summary=executive_summary,
            result_payload=report.model_dump(mode="json"),
        )
        db.add(db_assessment)
        db.add(
            SubmittedOpportunity(
                assessment_id=assessment_id,
                job_title=opportunity.job_title,
                company_name=opportunity.company_name,
                job_description=opportunity.job_description,
                recruitment_email=opportunity.recruitment_email,
                recruiter_name=opportunity.recruiter_name,
                recruiter_email=opportunity.recruiter_email,
                phone_provided=bool(opportunity.phone_number and opportunity.phone_number.strip()),
                website_url=opportunity.website_url,
                application_url=opportunity.application_url,
                social_url=opportunity.social_url,
                compensation_info=opportunity.compensation_info,
                location=opportunity.location,
                application_requirements=opportunity.application_requirements,
                payment_requirements=opportunity.payment_requirements,
                message_text=opportunity.message_text,
                offer_letter_details=opportunity.offer_letter_details,
                provided_fields_count=provided_count,
            )
        )
        for ev in evidence_records:
            db.add(
                EvidenceRecord(
                    assessment_id=assessment_id,
                    source_type=ev.source_type,
                    source_label=ev.source_label,
                    extracted_text=ev.extracted_text[:10000],
                    extraction_status=ev.extraction_status,
                    limitations_note=ev.limitations_note,
                    metadata_json=ev.metadata,
                )
            )
        for f in findings:
            db.add(
                Finding(
                    assessment_id=assessment_id,
                    finding_code=f.finding_id,
                    category=f.category,
                    severity=f.severity.value,
                    title=f.title,
                    evidence_quote=f.evidence,
                    source=f.source,
                    explanation=f.explanation,
                    why_it_matters=f.why_it_matters,
                    confidence=f.confidence.value,
                    recommended_action=f.recommended_action,
                )
            )
        db.add(
            CompanyVerification(
                assessment_id=assessment_id,
                company_name=company_verification.company_name,
                official_domain=company_verification.official_domain,
                verification_status=company_verification.verification_status,
                summary_statement=company_verification.summary_statement,
                verified_items=company_verification.verified_information,
                partially_verified_items=company_verification.partially_verified_information,
                unverified_items=company_verification.unverified_information,
                contradictory_items=company_verification.contradictory_information,
                unavailable_items=company_verification.information_not_available,
                sources_checked=[s.model_dump() for s in company_verification.sources_checked],
            )
        )
        for uv in url_verifications:
            db.add(
                UrlVerification(
                    assessment_id=assessment_id,
                    url_role=uv.url_role,
                    submitted_url=uv.submitted_url,
                    normalized_url=uv.normalized_url,
                    domain=uv.domain,
                    https_available=uv.https_available,
                    accessible=uv.accessible,
                    status_code=uv.status_code,
                    redirect_chain=uv.redirect_chain,
                    domain_matches_company=uv.domain_matches_company,
                    careers_page_found=uv.careers_page_found,
                    technical_flags=uv.technical_flags,
                    error_note=uv.error_note,
                )
            )
        db.commit()

    return report
