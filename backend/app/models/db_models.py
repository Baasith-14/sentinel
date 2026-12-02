from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _uuid() -> str:
    return str(uuid.uuid4())


class Assessment(Base):
    __tablename__ = "assessments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)

    opportunity_title: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    company_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)

    risk_score: Mapped[float] = mapped_column(Float, nullable=False)
    risk_category: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    assessment_confidence: Mapped[str] = mapped_column(String(32), nullable=False)
    evidence_coverage: Mapped[float] = mapped_column(Float, nullable=False)

    executive_summary: Mapped[str] = mapped_column(Text, nullable=False)
    result_payload: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False)

    opportunity: Mapped[Optional["SubmittedOpportunity"]] = relationship(
        back_populates="assessment", cascade="all, delete-orphan", uselist=False
    )
    evidence_records: Mapped[List["EvidenceRecord"]] = relationship(
        back_populates="assessment", cascade="all, delete-orphan"
    )
    findings: Mapped[List["Finding"]] = relationship(
        back_populates="assessment", cascade="all, delete-orphan"
    )
    company_verification: Mapped[Optional["CompanyVerification"]] = relationship(
        back_populates="assessment", cascade="all, delete-orphan", uselist=False
    )
    url_verifications: Mapped[List["UrlVerification"]] = relationship(
        back_populates="assessment", cascade="all, delete-orphan"
    )
    feedback_items: Mapped[List["AssessmentFeedback"]] = relationship(
        back_populates="assessment", cascade="all, delete-orphan"
    )


class SubmittedOpportunity(Base):
    __tablename__ = "submitted_opportunities"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    assessment_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("assessments.id", ondelete="CASCADE"), unique=True, nullable=False
    )

    job_title: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    company_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    job_description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    recruitment_email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    recruiter_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    recruiter_email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    phone_provided: Mapped[bool] = mapped_column(Boolean, default=False)
    website_url: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    application_url: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    social_url: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    compensation_info: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    location: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    application_requirements: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    payment_requirements: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    message_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    offer_letter_details: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    provided_fields_count: Mapped[int] = mapped_column(Integer, default=0)

    assessment: Mapped["Assessment"] = relationship(back_populates="opportunity")


class EvidenceRecord(Base):
    __tablename__ = "evidence_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    assessment_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("assessments.id", ondelete="CASCADE"), nullable=False, index=True
    )
    source_type: Mapped[str] = mapped_column(String(64), nullable=False)
    source_label: Mapped[str] = mapped_column(String(255), nullable=False)
    extracted_text: Mapped[str] = mapped_column(Text, nullable=False)
    extraction_status: Mapped[str] = mapped_column(String(64), nullable=False)
    limitations_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    metadata_json: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)

    assessment: Mapped["Assessment"] = relationship(back_populates="evidence_records")


class Finding(Base):
    __tablename__ = "findings"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    assessment_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("assessments.id", ondelete="CASCADE"), nullable=False, index=True
    )
    finding_code: Mapped[str] = mapped_column(String(32), nullable=False)
    category: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    severity: Mapped[str] = mapped_column(String(32), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    evidence_quote: Mapped[str] = mapped_column(Text, nullable=False)
    source: Mapped[str] = mapped_column(String(255), nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    why_it_matters: Mapped[str] = mapped_column(Text, nullable=False)
    confidence: Mapped[str] = mapped_column(String(32), nullable=False)
    recommended_action: Mapped[str] = mapped_column(Text, nullable=False)

    assessment: Mapped["Assessment"] = relationship(back_populates="findings")


class CompanyVerification(Base):
    __tablename__ = "company_verifications"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    assessment_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("assessments.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    company_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    official_domain: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    verification_status: Mapped[str] = mapped_column(String(64), nullable=False)
    summary_statement: Mapped[str] = mapped_column(Text, nullable=False)
    verified_items: Mapped[List[str]] = mapped_column(JSON, default=list)
    partially_verified_items: Mapped[List[str]] = mapped_column(JSON, default=list)
    unverified_items: Mapped[List[str]] = mapped_column(JSON, default=list)
    contradictory_items: Mapped[List[str]] = mapped_column(JSON, default=list)
    unavailable_items: Mapped[List[str]] = mapped_column(JSON, default=list)
    sources_checked: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, default=list)

    assessment: Mapped["Assessment"] = relationship(back_populates="company_verification")


class UrlVerification(Base):
    __tablename__ = "url_verifications"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    assessment_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("assessments.id", ondelete="CASCADE"), nullable=False, index=True
    )
    url_role: Mapped[str] = mapped_column(String(64), nullable=False)
    submitted_url: Mapped[str] = mapped_column(String(1024), nullable=False)
    normalized_url: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    domain: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    https_available: Mapped[bool] = mapped_column(Boolean, default=False)
    accessible: Mapped[bool] = mapped_column(Boolean, default=False)
    status_code: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    redirect_chain: Mapped[List[str]] = mapped_column(JSON, default=list)
    domain_matches_company: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    careers_page_found: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    technical_flags: Mapped[List[str]] = mapped_column(JSON, default=list)
    error_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    assessment: Mapped["Assessment"] = relationship(back_populates="url_verifications")


class DatasetVersion(Base):
    __tablename__ = "dataset_versions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    version_tag: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    source: Mapped[str] = mapped_column(String(255), nullable=False)
    license: Mapped[str] = mapped_column(String(128), nullable=False)
    data_origin: Mapped[str] = mapped_column(String(64), nullable=False)
    download_date: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    processing_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    record_count: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    records: Mapped[List["DatasetRecord"]] = relationship(
        back_populates="version", cascade="all, delete-orphan"
    )


class DatasetRecord(Base):
    __tablename__ = "dataset_records"
    __table_args__ = (
        UniqueConstraint("content_hash", name="uq_dataset_records_content_hash"),
        Index("ix_dataset_records_origin_label", "data_origin", "label"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    version_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("dataset_versions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    external_id: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    data_origin: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    label: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    company_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    domain: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    content_text: Mapped[str] = mapped_column(Text, nullable=False)
    indicators_json: Mapped[List[str]] = mapped_column(JSON, default=list)
    source_reference: Mapped[str] = mapped_column(String(255), nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    version: Mapped["DatasetVersion"] = relationship(back_populates="records")


class DetectionRule(Base):
    __tablename__ = "detection_rules"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    rule_code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    category: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[str] = mapped_column(String(32), nullable=False)
    negation_aware: Mapped[bool] = mapped_column(Boolean, default=True)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    why_it_matters: Mapped[str] = mapped_column(Text, nullable=False)
    recommended_action: Mapped[str] = mapped_column(Text, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class VerifiedCompanyRecord(Base):
    __tablename__ = "verified_company_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    company_name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    canonical_domain: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    official_website: Mapped[str] = mapped_column(String(512), nullable=False)
    careers_url: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    official_emails: Mapped[List[str]] = mapped_column(JSON, default=list)
    registration_info: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    source_reference: Mapped[str] = mapped_column(String(255), nullable=False)
    data_origin: Mapped[str] = mapped_column(String(64), default="EXTERNAL_REFERENCE_DATA")


class SourceReference(Base):
    __tablename__ = "source_references"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    url: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    reference_type: Mapped[str] = mapped_column(String(64), nullable=False)
    license: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class AssessmentFeedback(Base):
    __tablename__ = "assessment_feedback"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    assessment_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("assessments.id", ondelete="CASCADE"), nullable=False, index=True
    )
    verdict_accuracy: Mapped[str] = mapped_column(String(64), nullable=False)
    user_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    assessment: Mapped["Assessment"] = relationship(back_populates="feedback_items")
