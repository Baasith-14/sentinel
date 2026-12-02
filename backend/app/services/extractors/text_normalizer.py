from __future__ import annotations

import re
from typing import Dict, List, Tuple

from app.schemas.assessment import ExtractedEvidenceOut, OpportunityInput


def normalize_whitespace(value: str) -> str:
    return re.sub(r"[ \t]+", " ", re.sub(r"\r\n?", "\n", value)).strip()


def split_sentences(text: str) -> List[str]:
    """Split text into readable sentences/clauses while keeping exact substrings intact."""
    if not text:
        return []
    raw_lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    clauses: List[str] = []
    for line in raw_lines:
        parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9₹$€£\"'])", line)
        for part in parts:
            cleaned = part.strip()
            if cleaned:
                clauses.append(cleaned)
    return clauses


def build_text_evidence_segments(
    opportunity: OpportunityInput,
) -> Tuple[List[ExtractedEvidenceOut], Dict[str, str], int]:
    """
    Collect and label every textual field supplied by the user.
    Returns (evidence_records, labeled_text_map, non_empty_field_count).
    """
    field_specs = [
        ("job_title", "Job / Internship Title"),
        ("company_name", "Claimed Company Name"),
        ("job_description", "Job Description"),
        ("message_text", "Recruitment / Chat Message"),
        ("offer_letter_details", "Offer Letter Details"),
        ("application_requirements", "Application Requirements"),
        ("payment_requirements", "Payment Requirements"),
        ("compensation_info", "Salary / Stipend Information"),
        ("location", "Location"),
        ("recruiter_name", "Recruiter Name"),
        ("recruiter_email", "Recruiter Email"),
        ("recruitment_email", "Recruitment Email"),
        ("phone_number", "Phone Number"),
        ("website_url", "Website URL"),
        ("application_url", "Application URL"),
        ("social_url", "Social / Profile URL"),
    ]

    records: List[ExtractedEvidenceOut] = []
    labeled_texts: Dict[str, str] = {}
    provided_count = 0

    for attr, label in field_specs:
        raw = getattr(opportunity, attr, None)
        if raw and raw.strip():
            provided_count += 1
            cleaned = normalize_whitespace(raw)
            if attr in {
                "job_description",
                "message_text",
                "offer_letter_details",
                "application_requirements",
                "payment_requirements",
                "compensation_info",
                "job_title",
            }:
                labeled_texts[label] = cleaned
                records.append(
                    ExtractedEvidenceOut(
                        source_type="USER_TEXT",
                        source_label=label,
                        extracted_text=cleaned[:6000],
                        extraction_status="EXTRACTED",
                        limitations_note=None,
                        metadata={"char_length": len(cleaned)},
                    )
                )

    return records, labeled_texts, provided_count
