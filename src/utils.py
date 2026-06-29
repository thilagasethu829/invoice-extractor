"""
utils.py
--------
Small shared helpers used across the extraction pipeline.
"""

import logging
import sys

SUPPORTED_PDF_EXT = {".pdf"}
SUPPORTED_IMAGE_EXT = {".jpg", ".jpeg", ".png", ".tiff", ".bmp"}


def get_logger(name: str = "invoice_extractor") -> logging.Logger:
    """Return a configured logger that prints to stdout."""
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        formatter = logging.Formatter("[%(levelname)s] %(message)s")
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
    return logger


def clean_text(text: str) -> str:
    """Normalize whitespace so regex patterns behave predictably."""
    if not text:
        return ""
    # Collapse repeated spaces but keep newlines (field parsing relies on line structure)
    lines = [" ".join(line.split()) for line in text.splitlines()]
    return "\n".join(line for line in lines if line.strip())


def file_extension(path: str) -> str:
    """Return the lowercase file extension, including the leading dot."""
    import os

    return os.path.splitext(path)[1].lower()
