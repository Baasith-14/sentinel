from __future__ import annotations

import io
from docx import Document
from PIL import Image

from app.services.extractors.document_extractor import extract_document_text
from app.services.extractors.image_extractor import extract_image_evidence


def test_txt_extraction_preserves_content():
    ev = extract_document_text("offer.txt", b"Pay Rs 2000 registration fee today.")
    assert ev.extraction_status == "EXTRACTED"
    assert "Pay Rs 2000" in ev.extracted_text


def test_docx_extraction_reads_paragraphs_and_tables():
    doc = Document()
    doc.add_paragraph("Internship Offer Letter")
    tbl = doc.add_table(rows=1, cols=2)
    tbl.rows[0].cells[0].text = "Security Deposit"
    tbl.rows[0].cells[1].text = "INR 1500"
    buf = io.BytesIO()
    doc.save(buf)

    ev = extract_document_text("offer.docx", buf.getvalue())
    assert ev.extraction_status == "EXTRACTED"
    assert "Internship Offer Letter" in ev.extracted_text
    assert "Security Deposit | INR 1500" in ev.extracted_text


def test_corrupt_pdf_handled_safely():
    ev = extract_document_text("bad.pdf", b"%PDF-1.4 corrupted-garbage-bytes")
    assert ev.extraction_status in {"FAILED", "NO_TEXT_FOUND"}
    assert ev.limitations_note is not None


def test_valid_image_reports_ocr_status_without_fabricating_text():
    img = Image.new("RGB", (120, 40), color=(255, 255, 255))
    buf = io.BytesIO()
    img.save(buf, format="PNG")

    ev = extract_image_evidence("screenshot.png", buf.getvalue())
    assert ev.extraction_status in {"OCR_UNAVAILABLE", "NO_TEXT_FOUND", "OCR_EXTRACTED"}
    assert ev.metadata["format"] == "PNG"


def test_invalid_image_rejected_safely():
    ev = extract_image_evidence("fake.png", b"not-an-image-payload")
    assert ev.extraction_status == "INVALID_IMAGE"
