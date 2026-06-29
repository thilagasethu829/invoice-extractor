"""
excel_writer.py
----------------
Writes a list of extracted invoice records to a structured .xlsx file
using openpyxl, with light formatting so the output is pleasant to open
and hand off to accounting.
"""

from typing import List, Dict

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

from utils import get_logger

logger = get_logger(__name__)

COLUMNS = ["Source File", "Vendor Name", "Invoice Number", "Date", "Total Amount Due"]


def write_invoices_to_excel(records: List[Dict[str, str]], output_path: str) -> None:
    """
    Args:
        records: list of dicts, each containing keys matching COLUMNS.
        output_path: where to save the resulting .xlsx file.
    """
    wb = Workbook()
    ws = wb.active
    ws.title = "Extracted Invoices"

    # Header row
    header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")
    for col_idx, column_name in enumerate(COLUMNS, start=1):
        cell = ws.cell(row=1, column=col_idx, value=column_name)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")

    # Data rows
    not_found_font = Font(color="C00000", italic=True)
    for row_idx, record in enumerate(records, start=2):
        for col_idx, column_name in enumerate(COLUMNS, start=1):
            value = record.get(column_name, "")
            cell = ws.cell(row=row_idx, column=col_idx, value=value)
            if value == "Not Found":
                cell.font = not_found_font

    # Auto-size columns (rough heuristic based on max content width)
    for col_idx, column_name in enumerate(COLUMNS, start=1):
        max_len = len(column_name)
        for record in records:
            value = str(record.get(column_name, ""))
            max_len = max(max_len, len(value))
        ws.column_dimensions[get_column_letter(col_idx)].width = min(max_len + 4, 45)

    ws.freeze_panes = "A2"

    wb.save(output_path)
    logger.info(f"Saved {len(records)} record(s) to {output_path}")
