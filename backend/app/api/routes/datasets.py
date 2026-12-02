from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Response, UploadFile
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_admin_key
from app.schemas.dataset import (
    DatasetImportResultOut,
    DatasetRecordIn,
    DatasetRecordOut,
    DatasetStatsOut,
    DatasetVersionOut,
)
from app.services.dataset_service import (
    export_dataset_csv,
    export_dataset_json,
    get_dataset_stats,
    import_dataset_rows,
    list_dataset_records,
    list_dataset_versions,
    parse_uploaded_dataset,
)

router = APIRouter(prefix="/datasets", tags=["Datasets"])


@router.get("/stats", response_model=DatasetStatsOut)
def dataset_stats(db: Session = Depends(get_db)):
    return get_dataset_stats(db)


@router.get("/versions", response_model=List[DatasetVersionOut])
def dataset_versions(db: Session = Depends(get_db)):
    return list_dataset_versions(db)


@router.get("/records", response_model=List[DatasetRecordOut])
def dataset_records(
    origin: Optional[str] = Query(default=None),
    label: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    return list_dataset_records(db, origin=origin, label=label, category=category, search=search, limit=limit)


@router.post("/records", response_model=DatasetImportResultOut, dependencies=[Depends(require_admin_key)])
def add_single_record(
    record: DatasetRecordIn,
    version_tag: str = Query(default="v1.1-curated"),
    db: Session = Depends(get_db),
):
    return import_dataset_rows(
        db=db,
        rows=[record.model_dump()],
        version_tag=version_tag,
        dataset_name=f"Curated Dataset ({version_tag})",
        source=record.source_reference,
        license_name="Internal Curated",
        data_origin=record.data_origin.value,
    )


@router.post("/import", response_model=DatasetImportResultOut, dependencies=[Depends(require_admin_key)])
async def import_dataset_file(
    file: UploadFile = File(...),
    version_tag: str = Form(...),
    dataset_name: str = Form(...),
    source: str = Form(...),
    license_name: str = Form(default="Unspecified / Check Source"),
    data_origin: str = Form(default="USER_SUBMITTED_DATA"),
    processing_notes: Optional[str] = Form(default=None),
    db: Session = Depends(get_db),
):
    if data_origin not in {"REAL_DATA", "SYNTHETIC_DATA", "USER_SUBMITTED_DATA", "EXTERNAL_REFERENCE_DATA"}:
        raise HTTPException(status_code=400, detail="Invalid data_origin value.")

    raw = await file.read()
    try:
        rows = parse_uploaded_dataset(file.filename or "dataset.json", raw)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Failed to parse dataset file: {exc}")

    return import_dataset_rows(
        db=db,
        rows=rows,
        version_tag=version_tag,
        dataset_name=dataset_name,
        source=source,
        license_name=license_name,
        data_origin=data_origin,
        processing_notes=processing_notes,
    )


@router.get("/export")
def export_dataset(
    fmt: str = Query(default="json", pattern="^(json|csv)$"),
    db: Session = Depends(get_db),
):
    if fmt == "csv":
        content = export_dataset_csv(db)
        return Response(
            content=content,
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=sentinel_dataset.csv"},
        )
    content = export_dataset_json(db)
    return Response(
        content=content,
        media_type="application/json",
        headers={"Content-Disposition": "attachment; filename=sentinel_dataset.json"},
    )
