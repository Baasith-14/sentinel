from __future__ import annotations

from datetime import datetime
from typing import Dict, List, Optional

from pydantic import BaseModel, Field

from app.schemas.common import DataOrigin


class DatasetRecordIn(BaseModel):
    external_id: Optional[str] = Field(default=None, max_length=128)
    data_origin: DataOrigin = DataOrigin.USER_SUBMITTED_DATA
    label: str = Field(..., pattern="^(LEGITIMATE|SUSPICIOUS|CONTRADICTORY|IMPERSONATED|INSUFFICIENT_INFO)$")
    category: str = Field(..., min_length=2, max_length=64)
    title: str = Field(..., min_length=2, max_length=255)
    company_name: Optional[str] = Field(default=None, max_length=255)
    domain: Optional[str] = Field(default=None, max_length=255)
    content_text: str = Field(..., min_length=5, max_length=20_000)
    indicators: List[str] = Field(default_factory=list)
    source_reference: str = Field(..., min_length=2, max_length=255)


class DatasetRecordOut(BaseModel):
    id: str
    version_tag: str
    external_id: Optional[str] = None
    data_origin: str
    label: str
    category: str
    title: str
    company_name: Optional[str] = None
    domain: Optional[str] = None
    content_text: str
    indicators: List[str] = Field(default_factory=list)
    source_reference: str
    created_at: datetime


class DatasetVersionOut(BaseModel):
    id: str
    version_tag: str
    name: str
    source: str
    license: str
    data_origin: str
    download_date: Optional[str] = None
    processing_notes: Optional[str] = None
    record_count: int
    created_at: datetime


class DatasetStatsOut(BaseModel):
    total_records: int
    versions_count: int
    by_origin: Dict[str, int]
    by_label: Dict[str, int]
    by_category: Dict[str, int]
    verified_companies_count: int
    detection_rules_count: int


class DatasetImportResultOut(BaseModel):
    version_tag: str
    total_submitted: int
    inserted: int
    duplicates_skipped: int
    invalid_rows: int
    validation_errors: List[str] = Field(default_factory=list)


class DetectionRuleOut(BaseModel):
    rule_code: str
    category: str
    name: str
    description: str
    severity: str
    negation_aware: bool
    explanation: str
    why_it_matters: str
    recommended_action: str
    is_active: bool
