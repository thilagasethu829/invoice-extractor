"""
main.py
-------
Entry point for the invoice extraction pipeline.

Usage:
    python main.py
    python main.py --input ../data --output ../output/extracted_invoices.xlsx

For every supported file (.pdf, .jpg, .jpeg, .png, .tiff, .bmp) found in the
input directory, this script:
    1. Extracts raw text (direct PDF text extraction, with OCR fallback
       for scans/images).
    2. Parses out Vendor Name, Invoice Number, Date, and Total Amount Due.
    3. Writes all results to a single .xlsx file.
"""

import argparse
import os
import sys

from extractor import extract_text, UnsupportedFileTypeError
from parser import parse_invoice_fields
from excel_writer import write_invoices_to_excel
from utils import get_logger, file_extension, SUPPORTED_PDF_EXT, SUPPORTED_IMAGE_EXT

logger = get_logger(__name__)

SUPPORTED_EXTENSIONS = SUPPORTED_PDF_EXT | SUPPORTED_IMAGE_EXT


def find_invoice_files(input_dir: str) -> list:
    """Return a sorted list of supported invoice file paths in input_dir."""
    if not os.path.isdir(input_dir):
        raise FileNotFoundError(f"Input directory not found: {input_dir}")

    files = []
    for name in sorted(os.listdir(input_dir)):
        path = os.path.join(input_dir, name)
        if os.path.isfile(path) and file_extension(path) in SUPPORTED_EXTENSIONS:
            files.append(path)
    return files


def process_file(path: str) -> dict:
    """Extract text from one invoice file and parse it into a record dict."""
    raw_text = extract_text(path)
    fields = parse_invoice_fields(raw_text)
    fields["Source File"] = os.path.basename(path)
    return fields


def main():
    parser_args = argparse.ArgumentParser(description="Extract key fields from invoice PDFs/images into an Excel sheet.")
    parser_args.add_argument(
        "--input", default=os.path.join(os.path.dirname(__file__), "..", "data"),
        help="Directory containing invoice PDF/image files (default: ../data)",
    )
    parser_args.add_argument(
        "--output", default=os.path.join(os.path.dirname(__file__), "..", "output", "extracted_invoices.xlsx"),
        help="Path to the output .xlsx file (default: ../output/extracted_invoices.xlsx)",
    )
    args = parser_args.parse_args()

    try:
        invoice_files = find_invoice_files(args.input)
    except FileNotFoundError as e:
        logger.error(str(e))
        sys.exit(1)

    if not invoice_files:
        logger.warning(f"No supported invoice files found in {args.input}")
        sys.exit(0)

    logger.info(f"Found {len(invoice_files)} file(s) to process.")

    records = []
    for path in invoice_files:
        logger.info(f"Processing: {os.path.basename(path)}")
        try:
            record = process_file(path)
            records.append(record)
        except UnsupportedFileTypeError as e:
            logger.warning(f"Skipping {path}: {e}")
        except Exception as e:
            logger.error(f"Failed to process {path}: {e}")

    output_dir = os.path.dirname(args.output)
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)
    write_invoices_to_excel(records, args.output)

    logger.info("Done.")
    os.startfile(os.path.abspath(args.output))


if __name__ == "__main__":
    main()