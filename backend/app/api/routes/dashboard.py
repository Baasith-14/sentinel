from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import desc, func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.db_models import Assessment, DatasetRecord, Finding
from app.services.ml_classifier import ml_classifier

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/overview")
def dashboard_overview(db: Session = Depends(get_db)):
    """Return real database-derived metrics only (zero fabricated counts)."""
    total_assessments = db.query(func.count(Assessment.id)).scalar() or 0
    avg_score = db.query(func.avg(Assessment.risk_score)).scalar()
    avg_coverage = db.query(func.avg(Assessment.evidence_coverage)).scalar()
    total_findings = db.query(func.count(Finding.id)).scalar() or 0
    total_dataset_records = db.query(func.count(DatasetRecord.id)).scalar() or 0

    risk_distribution = {
        cat: count
        for cat, count in db.query(Assessment.risk_category, func.count(Assessment.id))
        .group_by(Assessment.risk_category)
        .all()
    }

    category_distribution = {
        cat: count
        for cat, count in db.query(Finding.category, func.count(Finding.id))
        .group_by(Finding.category)
        .all()
    }

    recent = db.query(Assessment).order_by(desc(Assessment.created_at)).limit(6).all()
    recent_items = [
        {
            "id": a.id,
            "created_at": a.created_at,
            "opportunity_title": a.opportunity_title,
            "company_name": a.company_name,
            "risk_score": a.risk_score,
            "risk_category": a.risk_category,
            "assessment_confidence": a.assessment_confidence,
            "evidence_coverage": a.evidence_coverage,
            "findings_count": len(a.result_payload.get("findings", [])),
        }
        for a in recent
    ]

    return {
        "total_assessments": total_assessments,
        "average_risk_score": round(float(avg_score), 1) if avg_score is not None else None,
        "average_evidence_coverage": round(float(avg_coverage), 2) if avg_coverage is not None else None,
        "total_findings": total_findings,
        "total_dataset_records": total_dataset_records,
        "ml_model_ready": ml_classifier.clf is not None,
        "risk_distribution": risk_distribution,
        "finding_category_distribution": category_distribution,
        "recent_assessments": recent_items,
    }
