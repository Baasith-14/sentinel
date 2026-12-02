from __future__ import annotations

from typing import List, Optional, Tuple

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import validate_upload_extension
from app.models.db_models import Assessment, AssessmentFeedback
from app.schemas.assessment import (
    AssessmentReportOut,
    AssessmentSummaryItem,
    FeedbackIn,
    FeedbackOut,
    OpportunityInput,
)
from app.services.orchestrator import run_assessment_pipeline

router = APIRouter(prefix="/assessments", tags=["Assessments"])


def _has_any_meaningful_input(opportunity: OpportunityInput, files_count: int) -> bool:
    if files_count > 0:
        return True
    for field_name in OpportunityInput.model_fields:
        val = getattr(opportunity, field_name, None)
        if val and isinstance(val, str) and val.strip():
            return True
    return False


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


@router.post("/analyze-multimodal", response_model=AssessmentReportOut, status_code=status.HTTP_201_CREATED)
async def analyze_opportunity_multimodal(
    job_title: Optional[str] = Form(default=None),
    company_name: Optional[str] = Form(default=None),
    job_description: Optional[str] = Form(default=None),
    recruitment_email: Optional[str] = Form(default=None),
    recruiter_name: Optional[str] = Form(default=None),
    recruiter_email: Optional[str] = Form(default=None),
    phone_number: Optional[str] = Form(default=None),
    website_url: Optional[str] = Form(default=None),
    application_url: Optional[str] = Form(default=None),
    social_url: Optional[str] = Form(default=None),
    compensation_info: Optional[str] = Form(default=None),
    location: Optional[str] = Form(default=None),
    application_requirements: Optional[str] = Form(default=None),
    payment_requirements: Optional[str] = Form(default=None),
    message_text: Optional[str] = Form(default=None),
    offer_letter_details: Optional[str] = Form(default=None),
    files: List[UploadFile] = File(default=[]),
    db: Session = Depends(get_db),
):
    """Analyze multi-modal recruitment inputs including documents (PDF/TXT/DOCX) and screenshots (PNG/JPG/WEBP)."""
    settings = get_settings()
    opportunity = OpportunityInput(
        job_title=job_title,
        company_name=company_name,
        job_description=job_description,
        recruitment_email=recruitment_email,
        recruiter_name=recruiter_name,
        recruiter_email=recruiter_email,
        phone_number=phone_number,
        website_url=website_url,
        application_url=application_url,
        social_url=social_url,
        compensation_info=compensation_info,
        location=location,
        application_requirements=application_requirements,
        payment_requirements=payment_requirements,
        message_text=message_text,
        offer_letter_details=offer_letter_details,
    )

    if len(files) > 5:
        raise HTTPException(status_code=400, detail="Maximum 5 files can be uploaded per assessment.")

    parsed_files: List[Tuple[str, bytes]] = []
    for f in files:
        filename = f.filename or "upload"
        validate_upload_extension(filename)
        content = await f.read()
        if len(content) > settings.max_upload_bytes:
            raise HTTPException(
                status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                detail=f"File '{filename}' exceeds maximum allowed size of {settings.max_upload_size_mb} MB.",
            )
        parsed_files.append((filename, content))

    if not _has_any_meaningful_input(opportunity, len(parsed_files)):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide at least one recruitment detail or upload a document/screenshot to analyze.",
        )

    return run_assessment_pipeline(
        opportunity=opportunity,
        uploaded_files=parsed_files,
        db=db,
        persist=True,
    )


@router.get("", response_model=List[AssessmentSummaryItem])
def list_assessments(
    search: Optional[str] = Query(default=None),
    risk_category: Optional[str] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    query = db.query(Assessment)
    if risk_category:
        query = query.filter(Assessment.risk_category == risk_category)
    if search:
        like = f"%{search.strip()}%"
        query = query.filter(
            (Assessment.company_name.ilike(like))
            | (Assessment.opportunity_title.ilike(like))
            | (Assessment.executive_summary.ilike(like))
        )

    items = query.order_by(desc(Assessment.created_at)).limit(limit).all()
    return [
        AssessmentSummaryItem(
            id=a.id,
            created_at=a.created_at,
            opportunity_title=a.opportunity_title,
            company_name=a.company_name,
            risk_score=a.risk_score,
            risk_category=a.risk_category,
            assessment_confidence=a.assessment_confidence,
            evidence_coverage=a.evidence_coverage,
            findings_count=len(a.result_payload.get("findings", [])),
        )
        for a in items
    ]


@router.get("/{assessment_id}", response_model=AssessmentReportOut)
def get_assessment_report(assessment_id: str, db: Session = Depends(get_db)):
    row = db.query(Assessment).filter(Assessment.id == assessment_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Assessment report not found.")
    return AssessmentReportOut.model_validate(row.result_payload)


@router.delete("/{assessment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_assessment(assessment_id: str, db: Session = Depends(get_db)):
    row = db.query(Assessment).filter(Assessment.id == assessment_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Assessment report not found.")
    db.delete(row)
    db.commit()
    return None


@router.post("/{assessment_id}/feedback", response_model=FeedbackOut, status_code=status.HTTP_201_CREATED)
def submit_feedback(assessment_id: str, payload: FeedbackIn, db: Session = Depends(get_db)):
    row = db.query(Assessment).filter(Assessment.id == assessment_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Assessment report not found.")
    fb = AssessmentFeedback(
        assessment_id=assessment_id,
        verdict_accuracy=payload.verdict_accuracy,
        user_notes=payload.user_notes,
    )
    db.add(fb)
    db.commit()
    db.refresh(fb)
    return FeedbackOut(
        id=fb.id,
        assessment_id=fb.assessment_id,
        verdict_accuracy=fb.verdict_accuracy,
        user_notes=fb.user_notes,
        created_at=fb.created_at,
    )
