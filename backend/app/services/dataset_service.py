from __future__ import annotations

import csv
import io
import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.db_models import (
    DatasetRecord,
    DatasetVersion,
    DetectionRule,
    VerifiedCompanyRecord,
)
from app.schemas.common import DataOrigin
from app.schemas.dataset import (
    DatasetImportResultOut,
    DatasetRecordIn,
    DatasetRecordOut,
    DatasetStatsOut,
    DatasetVersionOut,
)
from app.services.ml_classifier import ml_classifier
from app.services.seed_data import compute_content_hash

VALID_LABELS = {"LEGITIMATE", "SUSPICIOUS", "CONTRADICTORY", "IMPERSONATED", "INSUFFICIENT_INFO"}

CATEGORY_NORMALIZATION_MAP = {
    "payment": "Recruitment Payment Risk",
    "recruitment payment risk": "Recruitment Payment Risk",
    "impersonation": "Identity and Impersonation Risk",
    "identity and impersonation risk": "Identity and Impersonation Risk",
    "process": "Recruitment Process Risk",
    "recruitment process risk": "Recruitment Process Risk",
    "urgency": "Manipulation and Pressure Risk",
    "manipulation": "Manipulation and Pressure Risk",
    "manipulation and pressure risk": "Manipulation and Pressure Risk",
    "privacy": "Information and Privacy Risk",
    "information and privacy risk": "Information and Privacy Risk",
    "compensation": "Compensation and Opportunity Risk",
    "compensation and opportunity risk": "Compensation and Opportunity Risk",
    "technical": "Technical and Digital Risk",
    "technical and digital risk": "Technical and Digital Risk",
    "communication": "Communication Risk",
    "communication risk": "Communication Risk",
    "legitimate": "Legitimate Benchmark",
    "legitimate benchmark": "Legitimate Benchmark",
    "insufficient": "Insufficient Evidence",
    "insufficient evidence": "Insufficient Evidence",
}


def normalize_category(raw_cat: str) -> str:
    cleaned = " ".join((raw_cat or "").strip().split())
    return CATEGORY_NORMALIZATION_MAP.get(cleaned.lower(), cleaned or "Uncategorized")


def clean_record_fields(item: Dict[str, Any], default_origin: str, default_source: str) -> DatasetRecordIn:
    raw_label = str(item.get("label", "")).strip().upper().replace(" ", "_")
    raw_origin = str(item.get("data_origin") or default_origin).strip().upper()
    if raw_origin not in {e.value for e in DataOrigin}:
        raw_origin = default_origin

    indicators = item.get("indicators", [])
    if isinstance(indicators, str):
        indicators = [x.strip() for x in indicators.split(",") if x.strip()]

    return DatasetRecordIn(
        external_id=str(item["external_id"]).strip() if item.get("external_id") else None,
        data_origin=DataOrigin(raw_origin),
        label=raw_label,
        category=normalize_category(str(item.get("category", "Uncategorized"))),
        title=" ".join(str(item.get("title", "")).strip().split()),
        company_name=" ".join(str(item["company_name"]).strip().split()) if item.get("company_name") else None,
        domain=str(item["domain"]).strip().lower() if item.get("domain") else None,
        content_text=" ".join(str(item.get("content_text", "")).strip().split()),
        indicators=indicators,
        source_reference=str(item.get("source_reference") or default_source).strip(),
    )


def import_dataset_rows(
    db: Session,
    rows: List[Dict[str, Any]],
    version_tag: str,
    dataset_name: str,
    source: str,
    license_name: str,
    data_origin: str,
    processing_notes: Optional[str] = None,
) -> DatasetImportResultOut:
    """Validate, clean, deduplicate, and version-import dataset rows into the knowledge base."""
    existing_version = db.query(DatasetVersion).filter(DatasetVersion.version_tag == version_tag).first()
    if existing_version is None:
        existing_version = DatasetVersion(
            version_tag=version_tag,
            name=dataset_name,
            source=source,
            license=license_name,
            data_origin=data_origin,
            download_date=datetime.now(timezone.utc).strftime("%Y-%m-%d"),
            processing_notes=processing_notes or "Imported via SENTINEL dataset pipeline with validation and SHA-256 deduplication.",
            record_count=0,
        )
        db.add(existing_version)
        db.flush()

    inserted = 0
    duplicates_skipped = 0
    invalid_rows = 0
    errors: List[str] = []
    seen_hashes: set[str] = set()

    for idx, raw_row in enumerate(rows, start=1):
        try:
            cleaned = clean_record_fields(raw_row, default_origin=data_origin, default_source=source)
        except Exception as exc:
            invalid_rows += 1
            errors.append(f"Row {idx}: {exc}")
            continue

        c_hash = compute_content_hash(cleaned.title, cleaned.content_text, cleaned.label)
        if c_hash in seen_hashes:
            duplicates_skipped += 1
            continue
        dup = db.query(DatasetRecord).filter(DatasetRecord.content_hash == c_hash).first()
        if dup:
            seen_hashes.add(c_hash)
            duplicates_skipped += 1
            continue
        seen_hashes.add(c_hash)

        db.add(
            DatasetRecord(
                version_id=existing_version.id,
                external_id=cleaned.external_id,
                data_origin=cleaned.data_origin.value,
                label=cleaned.label,
                category=cleaned.category,
                title=cleaned.title,
                company_name=cleaned.company_name,
                domain=cleaned.domain,
                content_text=cleaned.content_text,
                indicators_json=cleaned.indicators,
                source_reference=cleaned.source_reference,
                content_hash=c_hash,
            )
        )
        inserted += 1

    existing_version.record_count = (existing_version.record_count or 0) + inserted
    db.commit()

    # Refresh modular ML classifier whenever dataset changes
    all_records = db.query(DatasetRecord).all()
    ml_classifier.train_from_records(all_records)

    return DatasetImportResultOut(
        version_tag=version_tag,
        total_submitted=len(rows),
        inserted=inserted,
        duplicates_skipped=duplicates_skipped,
        invalid_rows=invalid_rows,
        validation_errors=errors[:25],
    )


def parse_uploaded_dataset(filename: str, raw_bytes: bytes) -> List[Dict[str, Any]]:
    """Parse CSV or JSON dataset upload into row dictionaries."""
    lower = filename.lower()
    text = raw_bytes.decode("utf-8-sig")
    if lower.endswith(".json"):
        payload = json.loads(text)
        if isinstance(payload, dict) and "records" in payload:
            payload = payload["records"]
        if not isinstance(payload, list):
            raise ValueError("JSON dataset must be a list of objects or contain a 'records' list.")
        return payload
    if lower.endswith(".csv"):
        reader = csv.DictReader(io.StringIO(text))
        return [dict(row) for row in reader]
    raise ValueError("Unsupported dataset format. Upload a .csv or .json file.")


def get_dataset_stats(db: Session) -> DatasetStatsOut:
    total = db.query(func.count(DatasetRecord.id)).scalar() or 0
    versions_count = db.query(func.count(DatasetVersion.id)).scalar() or 0
    verified_companies = db.query(func.count(VerifiedCompanyRecord.id)).scalar() or 0
    rules_count = db.query(func.count(DetectionRule.id)).scalar() or 0

    by_origin = {
        origin: count
        for origin, count in db.query(DatasetRecord.data_origin, func.count(DatasetRecord.id))
        .group_by(DatasetRecord.data_origin)
        .all()
    }
    by_label = {
        label: count
        for label, count in db.query(DatasetRecord.label, func.count(DatasetRecord.id))
        .group_by(DatasetRecord.label)
        .all()
    }
    by_category = {
        cat: count
        for cat, count in db.query(DatasetRecord.category, func.count(DatasetRecord.id))
        .group_by(DatasetRecord.category)
        .all()
    }

    return DatasetStatsOut(
        total_records=total,
        versions_count=versions_count,
        by_origin=by_origin,
        by_label=by_label,
        by_category=by_category,
        verified_companies_count=verified_companies,
        detection_rules_count=rules_count,
    )


def list_dataset_records(
    db: Session,
    origin: Optional[str] = None,
    label: Optional[str] = None,
    category: Optional[str] = None,
    search: Optional[str] = None,
    limit: int = 100,
) -> List[DatasetRecordOut]:
    query = db.query(DatasetRecord).join(DatasetVersion)
    if origin:
        query = query.filter(DatasetRecord.data_origin == origin)
    if label:
        query = query.filter(DatasetRecord.label == label)
    if category:
        query = query.filter(DatasetRecord.category == category)
    if search:
        like = f"%{search.strip()}%"
        query = query.filter(
            (DatasetRecord.title.ilike(like))
            | (DatasetRecord.content_text.ilike(like))
            | (DatasetRecord.company_name.ilike(like))
        )
    rows = query.order_by(DatasetRecord.created_at.desc()).limit(limit).all()
    return [
        DatasetRecordOut(
            id=r.id,
            version_tag=r.version.version_tag,
            external_id=r.external_id,
            data_origin=r.data_origin,
            label=r.label,
            category=r.category,
            title=r.title,
            company_name=r.company_name,
            domain=r.domain,
            content_text=r.content_text,
            indicators=r.indicators_json or [],
            source_reference=r.source_reference,
            created_at=r.created_at,
        )
        for r in rows
    ]


def list_dataset_versions(db: Session) -> List[DatasetVersionOut]:
    versions = db.query(DatasetVersion).order_by(DatasetVersion.created_at.desc()).all()
    return [
        DatasetVersionOut(
            id=v.id,
            version_tag=v.version_tag,
            name=v.name,
            source=v.source,
            license=v.license,
            data_origin=v.data_origin,
            download_date=v.download_date,
            processing_notes=v.processing_notes,
            record_count=v.record_count,
            created_at=v.created_at,
        )
        for v in versions
    ]


def export_dataset_csv(db: Session) -> str:
    records = db.query(DatasetRecord).order_by(DatasetRecord.created_at.asc()).all()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "id", "external_id", "data_origin", "label", "category", "title",
            "company_name", "domain", "content_text", "indicators", "source_reference",
        ]
    )
    for r in records:
        writer.writerow(
            [
                r.id,
                r.external_id or "",
                r.data_origin,
                r.label,
                r.category,
                r.title,
                r.company_name or "",
                r.domain or "",
                r.content_text,
                ",".join(r.indicators_json or []),
                r.source_reference,
            ]
        )
    return output.getvalue()


def export_dataset_json(db: Session) -> str:
    records = list_dataset_records(db, limit=1000)
    return json.dumps([r.model_dump(mode="json") for r in records], indent=2)
