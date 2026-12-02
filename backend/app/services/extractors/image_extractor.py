from __future__ import annotations

import io
import shutil
from PIL import Image, ImageOps, UnidentifiedImageError

from app.core.security import sanitize_filename
from app.schemas.assessment import ExtractedEvidenceOut

try:
    import pytesseract
except ImportError:  # pragma: no cover
    pytesseract = None


def _is_tesseract_available() -> bool:
    if pytesseract is None:
        return False
    return shutil.which("tesseract") is not None


def extract_image_evidence(filename: str, content: bytes) -> ExtractedEvidenceOut:
    """
    Validate uploaded screenshot/image safely via Pillow and run OCR if Tesseract is available.
    Explicitly records OCR availability and accuracy limitations without fabricating text.
    """
    safe_name = sanitize_filename(filename)

    if not content:
        return ExtractedEvidenceOut(
            source_type="IMAGE",
            source_label=f"Uploaded Image ({safe_name})",
            extracted_text="",
            extraction_status="EMPTY_FILE",
            limitations_note="Uploaded image was empty (0 bytes).",
            metadata={"filename": safe_name, "size_bytes": 0},
        )

    try:
        with Image.open(io.BytesIO(content)) as img:
            img.verify()

        with Image.open(io.BytesIO(content)) as img:
            fmt = img.format or "UNKNOWN"
            width, height = img.size
            if width > 12000 or height > 12000:
                return ExtractedEvidenceOut(
                    source_type="IMAGE",
                    source_label=f"Uploaded Image ({safe_name})",
                    extracted_text="",
                    extraction_status="REJECTED_DIMENSIONS",
                    limitations_note="Image dimensions exceed safe analysis threshold (12000x12000 px).",
                    metadata={"filename": safe_name, "format": fmt, "width": width, "height": height},
                )

            if not _is_tesseract_available():
                return ExtractedEvidenceOut(
                    source_type="IMAGE",
                    source_label=f"Uploaded Image ({safe_name})",
                    extracted_text="",
                    extraction_status="OCR_UNAVAILABLE",
                    limitations_note=(
                        "Image validated successfully, but the Tesseract OCR binary is not installed in this "
                        "runtime environment. Paste screenshot text manually or run via Docker with Tesseract enabled."
                    ),
                    metadata={
                        "filename": safe_name,
                        "format": fmt,
                        "width": width,
                        "height": height,
                        "ocr_engine": "unavailable",
                    },
                )

            gray = ImageOps.grayscale(img)
            raw_text = pytesseract.image_to_string(gray)
            cleaned = raw_text.strip()
            limitation = (
                "OCR text may contain character recognition inaccuracies depending on screenshot resolution, "
                "fonts, or compression. Always verify quoted values against the original image."
            )
            if not cleaned:
                limitation = "OCR completed, but no readable text was detected in this image."

            return ExtractedEvidenceOut(
                source_type="IMAGE",
                source_label=f"Uploaded Image OCR ({safe_name})",
                extracted_text=cleaned,
                extraction_status="OCR_EXTRACTED" if cleaned else "NO_TEXT_FOUND",
                limitations_note=limitation,
                metadata={
                    "filename": safe_name,
                    "format": fmt,
                    "width": width,
                    "height": height,
                    "ocr_engine": "tesseract",
                },
            )
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        return ExtractedEvidenceOut(
            source_type="IMAGE",
            source_label=f"Uploaded Image ({safe_name})",
            extracted_text="",
            extraction_status="INVALID_IMAGE",
            limitations_note=f"File could not be verified as a valid image: {type(exc).__name__}.",
            metadata={"filename": safe_name, "size_bytes": len(content)},
        )
