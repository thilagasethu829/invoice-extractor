"""
parser.py
---------
Pulls the four target fields out of raw invoice text using regular
expressions and a handful of reasonable heuristics:

    1. Vendor Name
    2. Invoice Number
    3. Date
    4. Total Amount Due

Invoices are not standardized documents, so this is intentionally written
to be forgiving: each field is tried against several patterns, in order
of confidence, and the first match wins. Anything that can't be found is
reported as "Not Found" rather than raising an exception, so a single bad
invoice doesn't take down a whole batch run.
"""

import re
from typing import Optional

from utils import clean_text, get_logger

logger = get_logger(__name__)

NOT_FOUND = "Not Found"

# ---------------------------------------------------------------------------
# Field-specific regex patterns (ordered roughly by specificity/confidence)
# ---------------------------------------------------------------------------

INVOICE_NUMBER_PATTERNS = [
    # Same-line only (no \n crossing) so "INVOICE\nNorthgate..." can't be
    # mistaken for "Invoice No: ...". Negative lookahead after "no"/"no."
    # stops it from matching inside words like "Northgate".
    r"invoice[ \t]*(?:number|no\.?|#)(?![a-zA-Z])[ \t]*[:\-]?[ \t]*([A-Za-z0-9][A-Za-z0-9\-\/]{2,})",
    r"\bINV-[A-Za-z0-9\-]{3,}\b",
]

_MONTH_DATE = (
    r"(?:January|February|March|April|May|June|July|August|September|"
    r"October|November|December)\s+\d{1,2},?\s+\d{4}"
)
_ISO_DATE = r"\d{4}-\d{2}-\d{2}"
_SLASH_DATE = r"\d{1,2}/\d{1,2}/\d{2,4}"
_ANY_DATE = f"(?:{_MONTH_DATE}|{_ISO_DATE}|{_SLASH_DATE})"

DATE_PATTERNS = [
    # Label-anchored: only capture an actual date-shaped token right after
    # the label, so trailing text on the same merged line (e.g. "Accounts
    # Payable Dept.") never gets swept into the match.
    rf"invoice\s*date\s*[:\-]?\s*({_ANY_DATE})",
    rf"\bdate\s*[:\-]?\s*({_ANY_DATE})",
    # Fall back to any date-shaped token anywhere in the document.
    rf"({_MONTH_DATE})",
    rf"({_ISO_DATE})",
    rf"({_SLASH_DATE})",
]

TOTAL_PATTERNS = [
    r"total\s*amount\s*due\s*[:\-]?\s*\$?\s*([\d,]+\.\d{2})",
    r"total\s*due\s*[:\-]?\s*\$?\s*([\d,]+\.\d{2})",
    r"balance\s*due\s*[:\-]?\s*\$?\s*([\d,]+\.\d{2})",
    r"^total\s*[:\-]?\s*\$?\s*([\d,]+\.\d{2})",
    r"\btotal\b[^\d\$]{0,15}\$?\s*([\d,]+\.\d{2})",
]

# Lines that are almost certainly NOT the vendor name, used to skip past
# boilerplate when guessing the vendor from the top of the document.
VENDOR_BLOCKLIST_KEYWORDS = (
    "invoice",
    "bill to",
    "ship to",
    "date",
    "page",
    "po box",
    "p.o. box",
)


def _first_match(patterns, text: str, flags=re.IGNORECASE) -> Optional[str]:
    for pattern in patterns:
        match = re.search(pattern, text, flags | re.MULTILINE)
        if match:
            value = match.group(1) if match.groups() else match.group(0)
            return value.strip().rstrip(".,")
    return None


def parse_invoice_number(text: str) -> str:
    result = _first_match(INVOICE_NUMBER_PATTERNS, text)
    return result if result else NOT_FOUND


def parse_date(text: str) -> str:
    result = _first_match(DATE_PATTERNS, text)
    return result if result else NOT_FOUND


def parse_total_amount(text: str) -> str:
    result = _first_match(TOTAL_PATTERNS, text)
    if result:
        # Normalize to a clean "$1,234.56" style string
        numeric = result.replace(",", "")
        try:
            return f"${float(numeric):,.2f}"
        except ValueError:
            return result
    return NOT_FOUND


def parse_vendor_name(text: str) -> str:
    """
    Heuristic: the vendor name is almost always one of the first few
    non-empty lines at the top of the document, before any "Invoice",
    "Bill To", or date-related boilerplate shows up.
    """
    lines = [line.strip() for line in text.splitlines() if line.strip()]

    for line in lines[:6]:
        lower = line.lower()
        if any(keyword in lower for keyword in VENDOR_BLOCKLIST_KEYWORDS):
            continue
        # Skip lines that are just numbers/dates/addresses (heuristically:
        # lines with a high proportion of digits are unlikely to be a name)
        digit_ratio = sum(c.isdigit() for c in line) / max(len(line), 1)
        if digit_ratio > 0.3:
            continue
        if len(line) < 3:
            continue
        return line

    return NOT_FOUND


def parse_invoice_fields(raw_text: str) -> dict:
    """Run all field parsers against raw OCR/PDF text and return a dict."""
    text = clean_text(raw_text)

    fields = {
        "Vendor Name": parse_vendor_name(text),
        "Invoice Number": parse_invoice_number(text),
        "Date": parse_date(text),
        "Total Amount Due": parse_total_amount(text),
    }

    for field, value in fields.items():
        if value == NOT_FOUND:
            logger.warning(f"Could not find '{field}' in document.")

    return fields
