from __future__ import annotations

import io
from pathlib import Path

from docx import Document
from pypdf import PdfReader

from app.core.security import sanitize_filename
from app.schemas.assessment import ExtractedEvidenceOut


def extract_document_text(filename: str, content: bytes) -> ExtractedEvidenceOut:
    """
    Safely extract text from TXT, PDF, or DOCX bytes without executing embedded content.
    Preserves the distinction between extracted raw text and downstream interpretation.
    """
    safe_name = sanitize_filename(filename)
    ext = Path(safe_name).suffix.lower()

    if not content:
        return ExtractedEvidenceOut(
            source_type="DOCUMENT",
            source_label=f"Uploaded Document ({safe_name})",
            extracted_text="",
            extraction_status="EMPTY_FILE",
            limitations_note="Uploaded file was empty (0 bytes).",
            metadata={"filename": safe_name, "extension": ext, "size_bytes": 0},
        )

    if ext == ".txt":
        for encoding in ("utf-8", "utf-16", "latin-1"):
            try:
                text = content.decode(encoding).strip()
                return ExtractedEvidenceOut(
                    source_type="DOCUMENT",
                    source_label=f"Uploaded TXT ({safe_name})",
                    extracted_text=text,
                    extraction_status="EXTRACTED" if text else "NO_TEXT_FOUND",
                    limitations_note=None if text else "Text file contained only whitespace.",
                    metadata={"filename": safe_name, "encoding": encoding, "size_bytes": len(content)},
                )
            except UnicodeDecodeError:
                continue
        return ExtractedEvidenceOut(
            source_type="DOCUMENT",
            source_label=f"Uploaded TXT ({safe_name})",
            extracted_text="",
            extraction_status="FAILED",
            limitations_note="Unable to decode text file with UTF-8, UTF-16, or Latin-1.",
            metadata={"filename": safe_name, "size_bytes": len(content)},
        )

    if ext == ".pdf":
        try:
            reader = PdfReader(io.BytesIO(content), strict=False)
            page_texts = []
            for idx, page in enumerate(reader.pages[:30], start=1):
                txt = (page.extract_text() or "").strip()
                if txt:
                    page_texts.append(f"[Page {idx}]\n{txt}")
            combined = "\n\n".join(page_texts).strip()
            total_pages = len(reader.pages)
            limitation = None
            if total_pages > 30:
                limitation = f"Extracted first 30 of {total_pages} pages for safety limits."
            elif not combined:
                limitation = (
                    "No selectable text could be extracted from this PDF. "
                    "It may be a scanned/image-only PDF requiring OCR."
                )
            return ExtractedEvidenceOut(
                source_type="DOCUMENT",
                source_label=f"Uploaded PDF ({safe_name})",
                extracted_text=combined,
                extraction_status="EXTRACTED" if combined else "NO_TEXT_FOUND",
                limitations_note=limitation,
                metadata={"filename": safe_name, "pages": total_pages, "size_bytes": len(content)},
            )
        except Exception as exc:
            return ExtractedEvidenceOut(
                source_type="DOCUMENT",
                source_label=f"Uploaded PDF ({safe_name})",
                extracted_text="",
                extraction_status="FAILED",
                limitations_note=f"PDF parsing failed safely: {type(exc).__name__}.",
                metadata={"filename": safe_name, "size_bytes": len(content)},
            )

    if ext == ".docx":
        try:
            doc = Document(io.BytesIO(content))
            chunks = [p.text.strip() for p in doc.paragraphs if p.text and p.text.strip()]
            for table in doc.tables:
                for row in table.rows:
                    row_cells = [c.text.strip() for c in row.cells if c.text and c.text.strip()]
                    if row_cells:
                        chunks.append(" | ".join(row_cells))
            combined = "\n".join(chunks).strip()
            return ExtractedEvidenceOut(
                source_type="DOCUMENT",
                source_label=f"Uploaded DOCX ({safe_name})",
                extracted_text=combined,
                extraction_status="EXTRACTED" if combined else "NO_TEXT_FOUND",
                limitations_note=None if combined else "DOCX document contained no readable paragraph or table text.",
                metadata={
                    "filename": safe_name,
                    "paragraphs": len(doc.paragraphs),
                    "tables": len(doc.tables),
                    "size_bytes": len(content),
                },
            )
        except Exception as exc:
            return ExtractedEvidenceOut(
                source_type="DOCUMENT",
                source_label=f"Uploaded DOCX ({safe_name})",
                extracted_text="",
                extraction_status="FAILED",
                limitations_note=f"DOCX parsing failed safely: {type(exc).__name__}.",
                metadata={"filename": safe_name, "size_bytes": len(content)},
            )

    return ExtractedEvidenceOut(
        source_type="DOCUMENT",
        source_label=f"Uploaded File ({safe_name})",
        extracted_text="",
        extraction_status="UNSUPPORTED",
        limitations_note=f"Unsupported document extension '{ext}'.",
        metadata={"filename": safe_name, "size_bytes": len(content)},
    )
