from __future__ import annotations

from collections import Counter
from typing import Dict, List

from app.schemas.assessment import (
    CompanyVerificationOut,
    EvidenceDistinctionOut,
    ExtractedEvidenceOut,
    FindingOut,
    OpportunityInput,
    RiskAssessmentOut,
    UrlVerificationOut,
)
from app.schemas.common import ConfidenceLevel, RiskCategory, SeverityLevel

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
    """
    Calculate normalized evidence coverage (0.0 to 1.0) reflecting how much
    verifiable context was supplied across text, identity, URL, and document signals.
    """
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


def assess_risk(
    opportunity: OpportunityInput,
    findings: List[FindingOut],
    negated_contexts: List[str],
    company_verification: CompanyVerificationOut,
    url_verifications: List[UrlVerificationOut],
    evidence_records: List[ExtractedEvidenceOut],
) -> RiskAssessmentOut:
    """
    Compute an explainable, evidence-driven risk assessment index (0-100).
    This index is NOT a statistically calibrated probability of fraud; it aggregates
    independent risk indicators, severity, evidence quality, and verification contradictions.
    """
    coverage = compute_evidence_coverage(opportunity, evidence_records, url_verifications)

    # Group findings by category so repeated keyword matches inside a single category
    # do not blindly inflate the overall score (diminishing returns per category).
    by_category: Dict[str, List[FindingOut]] = {}
    for f in findings:
        by_category.setdefault(f.category, []).append(f)

    category_breakdown: Dict[str, int] = {cat: len(items) for cat, items in by_category.items()}

    raw_score = 0.0
    for cat, items in by_category.items():
        sorted_items = sorted(
            items,
            key=lambda x: SEVERITY_BASE_WEIGHTS[x.severity] * CONFIDENCE_MULTIPLIER[x.confidence],
            reverse=True,
        )
        for idx, item in enumerate(sorted_items):
            decay = 1.0 if idx == 0 else (0.35 if idx == 1 else 0.15)
            raw_score += SEVERITY_BASE_WEIGHTS[item.severity] * CONFIDENCE_MULTIPLIER[item.confidence] * decay

    # Multi-category corroboration bonus (independent risk vectors occurring together)
    independent_categories = len(by_category)
    if independent_categories >= 3:
        raw_score += 8.0
    elif independent_categories == 2:
        raw_score += 4.0

    # Verification contradictions (only if not already captured by a finding)
    if company_verification.verification_status == "CONTRADICTORY" and raw_score < 25:
        raw_score += 18.0

    risk_score = round(min(100.0, raw_score), 1)

    has_critical = any(f.severity == SeverityLevel.CRITICAL for f in findings)
    has_high = any(f.severity == SeverityLevel.HIGH for f in findings)
    high_or_crit_count = sum(1 for f in findings if f.severity in {SeverityLevel.HIGH, SeverityLevel.CRITICAL})

    # Determine category with strict insufficient-information safeguards
    if coverage < 0.25 and not findings:
        risk_category = RiskCategory.INSUFFICIENT_INFORMATION
    elif has_critical and (risk_score >= 65 or high_or_crit_count >= 2):
        risk_category = RiskCategory.CRITICAL_WARNING
    elif risk_score >= 55 or (has_critical and risk_score >= 40) or high_or_crit_count >= 2:
        risk_category = RiskCategory.HIGH_CONCERN
    elif risk_score >= 22 or has_high or len(findings) >= 2:
        risk_category = RiskCategory.MODERATE_CONCERN
    elif coverage < 0.30:
        # Sparse evidence without strong indicators must NOT falsely claim LOW CONCERN
        risk_category = RiskCategory.INSUFFICIENT_INFORMATION
    else:
        risk_category = RiskCategory.LOW_CONCERN

    # Assessment confidence reflects evidence coverage and whether external checks succeeded
    accessible_urls = sum(1 for u in url_verifications if u.accessible)
    if coverage >= 0.60 and (accessible_urls > 0 or len(findings) >= 2):
        confidence = ConfidenceLevel.HIGH
    elif coverage >= 0.35 or len(findings) >= 1:
        confidence = ConfidenceLevel.MEDIUM
    else:
        confidence = ConfidenceLevel.LOW

    # Build strict distinction between suspicious evidence, inconsistencies, unverified, and missing
    suspicious_evidence = [f"[{f.severity.value}] {f.title} ({f.source})" for f in findings]
    confirmed_inconsistencies = list(company_verification.contradictory_information)
    for f in findings:
        if "contradict" in f.title.lower() or "mismatch" in f.title.lower():
            if f.evidence not in confirmed_inconsistencies:
                confirmed_inconsistencies.append(f.evidence)

    unverified_claims = list(company_verification.unverified_information)
    for uv in url_verifications:
        if not uv.accessible and uv.submitted_url:
            unverified_claims.append(
                f"URL '{uv.submitted_url}' ({uv.url_role}) could not be verified as accessible."
            )

    missing_info = list(company_verification.information_not_available)
    if not (opportunity.job_description or opportunity.message_text or opportunity.offer_letter_details):
        missing_info.append("Full recruitment text, message, or job description was not supplied.")
    if not opportunity.application_url:
        missing_info.append("Application portal URL was not supplied.")
    for ev in evidence_records:
        if ev.extraction_status in {"OCR_UNAVAILABLE", "NO_TEXT_FOUND", "FAILED"} and ev.limitations_note:
            missing_info.append(f"{ev.source_label}: {ev.limitations_note}")

    methodology_note = (
        "Heuristic Evidence Index (0–100): Aggregates finding severity, confidence, and independent risk categories "
        "with diminishing returns per category. This is NOT a statistically calibrated probability of fraud."
    )

    return RiskAssessmentOut(
        risk_score=risk_score,
        risk_category=risk_category,
        assessment_confidence=confidence,
        evidence_coverage=coverage,
        score_methodology_note=methodology_note,
        category_breakdown=category_breakdown,
        distinction=EvidenceDistinctionOut(
            suspicious_activity_evidence=suspicious_evidence,
            confirmed_factual_inconsistencies=confirmed_inconsistencies,
            unverified_claims=unverified_claims,
            missing_information=missing_info,
        ),
        negated_contexts_detected=negated_contexts,
    )
