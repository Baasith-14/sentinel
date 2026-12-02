from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from app.schemas.common import ConfidenceLevel, RiskCategory, SeverityLevel


class OpportunityInput(BaseModel):
    """Structured and unstructured recruitment inputs (all optional individually)."""

    job_title: Optional[str] = Field(default=None, max_length=255)
    company_name: Optional[str] = Field(default=None, max_length=255)
    job_description: Optional[str] = Field(default=None, max_length=50_000)
    recruitment_email: Optional[str] = Field(default=None, max_length=255)
    recruiter_name: Optional[str] = Field(default=None, max_length=255)
    recruiter_email: Optional[str] = Field(default=None, max_length=255)
    phone_number: Optional[str] = Field(default=None, max_length=64)
    website_url: Optional[str] = Field(default=None, max_length=1024)
    application_url: Optional[str] = Field(default=None, max_length=1024)
    social_url: Optional[str] = Field(default=None, max_length=1024)
    compensation_info: Optional[str] = Field(default=None, max_length=512)
    location: Optional[str] = Field(default=None, max_length=255)
    application_requirements: Optional[str] = Field(default=None, max_length=10_000)
    payment_requirements: Optional[str] = Field(default=None, max_length=10_000)
    message_text: Optional[str] = Field(default=None, max_length=50_000)
    offer_letter_details: Optional[str] = Field(default=None, max_length=30_000)


class ExtractedEvidenceOut(BaseModel):
    source_type: str
    source_label: str
    extracted_text: str
    extraction_status: str
    limitations_note: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class FindingOut(BaseModel):
    finding_id: str
    category: str
    severity: SeverityLevel
    title: str
    evidence: str
    source: str
    explanation: str
    why_it_matters: str
    confidence: ConfidenceLevel
    recommended_action: str


class UrlVerificationOut(BaseModel):
    url_role: str
    submitted_url: str
    normalized_url: Optional[str] = None
    domain: Optional[str] = None
    https_available: bool = False
    https_note: str = "HTTPS indicates encrypted transport only, not legitimacy."
    accessible: bool = False
    status_code: Optional[int] = None
    redirect_chain: List[str] = Field(default_factory=list)
    domain_matches_company: Optional[bool] = None
    domain_similarity_score: Optional[float] = None
    careers_page_found: Optional[bool] = None
    extracted_title: Optional[str] = None
    extracted_emails: List[str] = Field(default_factory=list)
    technical_flags: List[str] = Field(default_factory=list)
    error_note: Optional[str] = None


class SourceCheckOut(BaseModel):
    source_name: str
    target: str
    status: str
    detail: str


class CompanyVerificationOut(BaseModel):
    company_name: Optional[str] = None
    official_domain: Optional[str] = None
    verification_status: str
    summary_statement: str
    verified_information: List[str] = Field(default_factory=list)
    partially_verified_information: List[str] = Field(default_factory=list)
    unverified_information: List[str] = Field(default_factory=list)
    contradictory_information: List[str] = Field(default_factory=list)
    information_not_available: List[str] = Field(default_factory=list)
    sources_checked: List[SourceCheckOut] = Field(default_factory=list)


class ApplicationVerificationOut(BaseModel):
    application_url: Optional[str] = None
    domain_association: str
    process_findings: List[str] = Field(default_factory=list)
    information_requested: List[str] = Field(default_factory=list)
    payment_flags: List[str] = Field(default_factory=list)
    contradictions: List[str] = Field(default_factory=list)
    verification_status: str
    read_only_guarantee: str = (
        "Analysis was performed strictly read-only. No forms were submitted, accounts created, or recruiters contacted."
    )


class EvidenceDistinctionOut(BaseModel):
    suspicious_activity_evidence: List[str] = Field(default_factory=list)
    confirmed_factual_inconsistencies: List[str] = Field(default_factory=list)
    unverified_claims: List[str] = Field(default_factory=list)
    missing_information: List[str] = Field(default_factory=list)


class RecommendedActionsOut(BaseModel):
    should_pause_application: bool
    pause_reason: str
    what_to_verify: List[str] = Field(default_factory=list)
    what_to_avoid: List[str] = Field(default_factory=list)
    what_to_ask_recruiter: List[str] = Field(default_factory=list)
    before_applying: List[str] = Field(default_factory=list)


class BeforeYouProceedItem(BaseModel):
    trigger: str
    guidance: str
    priority: str


class BeforeYouProceedOut(BaseModel):
    personalized_guidance: List[BeforeYouProceedItem] = Field(default_factory=list)
    future_risk_indicators: List[str] = Field(default_factory=list)
    mandatory_caution_notice: str = (
        "Even if this opportunity currently appears credible, its legitimacy is not guaranteed. "
        "If future communication introduces payment demands, identity inconsistencies, unusual document requests, "
        "suspicious links, or pressure tactics, stop and independently verify the request before proceeding."
    )


class MLSignalOut(BaseModel):
    model_available: bool
    model_version: str
    advisory_label: Optional[str] = None
    advisory_score: Optional[float] = None
    top_contributing_terms: List[str] = Field(default_factory=list)
    training_origin_notice: str
    limitation_note: str


class RiskAssessmentOut(BaseModel):
    risk_score: float
    risk_category: RiskCategory
    assessment_confidence: ConfidenceLevel
    evidence_coverage: float
    score_methodology_note: str
    category_breakdown: Dict[str, int] = Field(default_factory=dict)
    distinction: EvidenceDistinctionOut
    negated_contexts_detected: List[str] = Field(default_factory=list)


class AssessmentReportOut(BaseModel):
    id: str
    created_at: datetime
    opportunity_title: Optional[str] = None
    company_name: Optional[str] = None
    executive_summary: str
    risk_assessment: RiskAssessmentOut
    findings: List[FindingOut] = Field(default_factory=list)
    company_verification: CompanyVerificationOut
    application_verification: ApplicationVerificationOut
    url_verifications: List[UrlVerificationOut] = Field(default_factory=list)
    evidence_records: List[ExtractedEvidenceOut] = Field(default_factory=list)
    recommended_actions: RecommendedActionsOut
    before_you_proceed: BeforeYouProceedOut
    ml_signal: MLSignalOut


class AssessmentSummaryItem(BaseModel):
    id: str
    created_at: datetime
    opportunity_title: Optional[str] = None
    company_name: Optional[str] = None
    risk_score: float
    risk_category: RiskCategory
    assessment_confidence: ConfidenceLevel
    evidence_coverage: float
    findings_count: int


class FeedbackIn(BaseModel):
    verdict_accuracy: str = Field(..., pattern="^(ACCURATE|TOO_HIGH|TOO_LOW|UNCERTAIN)$")
    user_notes: Optional[str] = Field(default=None, max_length=2000)


class FeedbackOut(BaseModel):
    id: str
    assessment_id: str
    verdict_accuracy: str
    user_notes: Optional[str] = None
    created_at: datetime
