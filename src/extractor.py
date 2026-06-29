"""
extractor.py
------------
Extracts raw text from an invoice file, regardless of whether it's a
"digital"/searchable PDF or a scanned image (PNG/JPG/etc.).

Strategy:
  - PDFs: try direct text extraction with pdfplumber first (fast, accurate,
    works for any PDF that already contains a text layer).
    If a PDF turns out to have no extractable text (i.e. it's actually a
    scan), we fall back to rasterizing each page and running OCR on it.
  - Images: run OCR (Tesseract via pytesseract) directly.
"""

from typing import List

import pdfplumber
import pytesseract
from PIL import Image
from pdf2image import convert_from_path

from utils import get_logger, file_extension, SUPPORTED_PDF_EXT, SUPPORTED_IMAGE_EXT

logger = get_logger(__name__)


class UnsupportedFileTypeError(Exception):
    """Raised when a file extension isn't a PDF or a supported image type."""


def extract_text(path: str) -> str:
    """
    Extract and return all text found in the given invoice file.

    Args:
        path: path to a .pdf, .jpg, .jpeg, .png, .tiff, or .bmp file.

    Returns:
        The extracted text as a single string (may span multiple lines).
    """
    ext = file_extension(path)

    if ext in SUPPORTED_PDF_EXT:
        return _extract_from_pdf(path)
    elif ext in SUPPORTED_IMAGE_EXT:
        return _extract_from_image(path)
    else:
        raise UnsupportedFileTypeError(
            f"'{ext}' is not supported. Supported types: "
            f"{sorted(SUPPORTED_PDF_EXT | SUPPORTED_IMAGE_EXT)}"
        )


def _extract_from_pdf(path: str) -> str:
    """Pull text out of a PDF, using OCR as a fallback for scanned PDFs."""
    text_chunks: List[str] = []

    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text() or ""
            text_chunks.append(page_text)

    combined = "\n".join(text_chunks).strip()

    if combined:
        logger.info(f"Extracted text directly from PDF: {path}")
        return combined

    # No text layer found -> this PDF is likely a scanned image. Fall back to OCR.
    logger.info(f"No text layer found in {path}; falling back to OCR on rasterized pages.")
    ocr_chunks = []
    pages = convert_from_path(path, dpi=300)
    for page_image in pages:
        ocr_chunks.append(pytesseract.image_to_string(page_image))
    return "\n".join(ocr_chunks).strip()


def _extract_from_image(path: str) -> str:
    """Run OCR on an image file using Tesseract."""
    logger.info(f"Running OCR on image: {path}")
    image = Image.open(path)
    return pytesseract.image_to_string(image)
