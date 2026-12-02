from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.db_models import DetectionRule, SourceReference, VerifiedCompanyRecord
from app.schemas.dataset import DetectionRuleOut
from app.services.ml_classifier import ml_classifier

router = APIRouter(prefix="/knowledge-base", tags=["Knowledge Base"])


@router.get("/rules", response_model=List[DetectionRuleOut])
def list_detection_rules(db: Session = Depends(get_db)):
    rules = db.query(DetectionRule).order_by(DetectionRule.rule_code.asc()).all()
    return [
        DetectionRuleOut(
            rule_code=r.rule_code,
            category=r.category,
            name=r.name,
            description=r.description,
            severity=r.severity,
            negation_aware=r.negation_aware,
            explanation=r.explanation,
            why_it_matters=r.why_it_matters,
            recommended_action=r.recommended_action,
            is_active=r.is_active,
        )
        for r in rules
    ]


@router.get("/companies")
def list_reference_companies(db: Session = Depends(get_db)):
    companies = db.query(VerifiedCompanyRecord).order_by(VerifiedCompanyRecord.company_name.asc()).all()
    return [
        {
            "company_name": c.company_name,
            "canonical_domain": c.canonical_domain,
            "official_website": c.official_website,
            "careers_url": c.careers_url,
            "official_emails": c.official_emails,
            "registration_info": c.registration_info,
            "source_reference": c.source_reference,
            "data_origin": c.data_origin,
        }
        for c in companies
    ]


@router.get("/sources")
def list_source_references(db: Session = Depends(get_db)):
    refs = db.query(SourceReference).order_by(SourceReference.name.asc()).all()
    return [
        {
            "name": s.name,
            "url": s.url,
            "reference_type": s.reference_type,
            "license": s.license,
            "notes": s.notes,
        }
        for s in refs
    ]


@router.get("/ml-model-card")
def get_ml_model_card(db: Session = Depends(get_db)):
    ml_classifier.ensure_trained(db)
    meta = ml_classifier.metadata
    if not meta:
        return {
            "model_available": False,
            "model_version": ml_classifier.MODEL_VERSION,
            "limitations": "Model has not been trained yet (insufficient labeled records).",
        }
    return {
        "model_available": True,
        "model_version": meta.version,
        "architecture": "TF-IDF (1-2 ngrams) + Balanced Logistic Regression",
        "trained_on_records": meta.trained_on_records,
        "data_origins_used": meta.origins_used,
        "train_size": meta.train_size,
        "test_size": meta.test_size,
        "holdout_accuracy": meta.test_accuracy,
        "holdout_macro_f1": meta.test_macro_f1,
        "limitations": meta.limitations,
    }
