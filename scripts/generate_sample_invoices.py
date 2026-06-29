"""
One-off script to generate 3 dummy test invoices (2 PDFs + 1 JPG image)
into the data/ folder, simulating vendor invoices.
"""
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib.units import inch
from pdf2image import convert_from_path
import os

DATA_DIR = "data"
os.makedirs(DATA_DIR, exist_ok=True)

invoices = [
    {
        "file": "invoice1.pdf",
        "vendor": "Bright Horizon Supplies Inc.",
        "addr1": "1245 Maple Avenue, Suite 300",
        "addr2": "Austin, TX 78701",
        "invoice_no": "INV-2026-00417",
        "date": "June 12, 2026",
        "due_date": "July 12, 2026",
        "items": [
            ("Office Chairs (Ergonomic)", 4, 189.99),
            ("Standing Desk Converter", 2, 245.50),
            ("Shipping & Handling", 1, 65.00),
        ],
        "tax_rate": 0.0825,
    },
    {
        "file": "invoice2.pdf",
        "vendor": "Northgate IT Consulting LLC",
        "addr1": "88 Industrial Pkwy",
        "addr2": "Columbus, OH 43215",
        "invoice_no": "NGT-7782",
        "date": "05/22/2026",
        "due_date": "06/21/2026",
        "items": [
            ("Network Security Audit", 1, 1500.00),
            ("Firewall Configuration", 3, 220.00),
            ("On-site Support (hrs)", 6, 95.00),
        ],
        "tax_rate": 0.0,
    },
    {
        "file": "invoice3_source.pdf",  # will be rasterized to invoice3.jpg
        "vendor": "Coastal Paper & Print Co.",
        "addr1": "910 Harbor Blvd",
        "addr2": "San Diego, CA 92101",
        "invoice_no": "CPP-001239",
        "date": "2026-06-25",
        "due_date": "2026-07-25",
        "items": [
            ("A4 Premium Paper (500ct)", 20, 8.75),
            ("Business Card Printing (1000)", 2, 45.00),
            ("Custom Letterhead Design", 1, 120.00),
        ],
        "tax_rate": 0.075,
    },
]


def build_pdf(inv, path):
    c = canvas.Canvas(path, pagesize=letter)
    width, height = letter

    # Header
    c.setFont("Helvetica-Bold", 18)
    c.drawString(0.75 * inch, height - 1 * inch, inv["vendor"])
    c.setFont("Helvetica", 10)
    c.drawString(0.75 * inch, height - 1.2 * inch, inv["addr1"])
    c.drawString(0.75 * inch, height - 1.35 * inch, inv["addr2"])

    c.setFont("Helvetica-Bold", 22)
    c.drawRightString(width - 0.75 * inch, height - 1 * inch, "INVOICE")

    # Invoice meta
    c.setFont("Helvetica-Bold", 10)
    y = height - 1.8 * inch
    c.drawString(0.75 * inch, y, "Invoice Number:")
    c.drawString(0.75 * inch, y - 0.2 * inch, "Invoice Date:")
    c.drawString(0.75 * inch, y - 0.4 * inch, "Due Date:")
    c.setFont("Helvetica", 10)
    c.drawString(2.2 * inch, y, inv["invoice_no"])
    c.drawString(2.2 * inch, y - 0.2 * inch, inv["date"])
    c.drawString(2.2 * inch, y - 0.4 * inch, inv["due_date"])

    # Bill To
    c.setFont("Helvetica-Bold", 10)
    c.drawString(4.5 * inch, y, "Bill To:")
    c.setFont("Helvetica", 10)
    c.drawString(4.5 * inch, y - 0.2 * inch, "Accounts Payable Dept.")
    c.drawString(4.5 * inch, y - 0.4 * inch, "Acme Corporation")

    # Table header
    table_top = y - 0.9 * inch
    c.setFont("Helvetica-Bold", 10)
    c.drawString(0.75 * inch, table_top, "Description")
    c.drawString(4.7 * inch, table_top, "Qty")
    c.drawString(5.4 * inch, table_top, "Unit Price")
    c.drawString(6.6 * inch, table_top, "Amount")
    c.line(0.75 * inch, table_top - 0.08 * inch, width - 0.75 * inch, table_top - 0.08 * inch)

    c.setFont("Helvetica", 10)
    row_y = table_top - 0.3 * inch
    subtotal = 0.0
    for desc, qty, price in inv["items"]:
        amount = qty * price
        subtotal += amount
        c.drawString(0.75 * inch, row_y, desc)
        c.drawString(4.7 * inch, row_y, str(qty))
        c.drawString(5.4 * inch, row_y, f"${price:,.2f}")
        c.drawString(6.6 * inch, row_y, f"${amount:,.2f}")
        row_y -= 0.25 * inch

    tax = subtotal * inv["tax_rate"]
    total = subtotal + tax

    row_y -= 0.15 * inch
    c.line(4.0 * inch, row_y + 0.18 * inch, width - 0.75 * inch, row_y + 0.18 * inch)
    c.setFont("Helvetica", 10)
    c.drawString(4.0 * inch, row_y, "Subtotal:")
    c.drawRightString(width - 0.75 * inch, row_y, f"${subtotal:,.2f}")
    row_y -= 0.22 * inch
    c.drawString(4.0 * inch, row_y, f"Tax ({inv['tax_rate']*100:.2f}%):")
    c.drawRightString(width - 0.75 * inch, row_y, f"${tax:,.2f}")
    row_y -= 0.3 * inch
    c.setFont("Helvetica-Bold", 12)
    c.drawString(4.0 * inch, row_y, "Total Amount Due:")
    c.drawRightString(width - 0.75 * inch, row_y, f"${total:,.2f}")

    c.setFont("Helvetica-Oblique", 9)
    c.drawString(0.75 * inch, 0.75 * inch, "Thank you for your business! Payment is due within 30 days.")

    c.showPage()
    c.save()
    return total


for inv in invoices:
    path = os.path.join(DATA_DIR, inv["file"])
    total = build_pdf(inv, path)
    print(f"Built {path} -> total ${total:,.2f}")

# Convert the third PDF into a JPG image, then remove the intermediate PDF
src_pdf = os.path.join(DATA_DIR, "invoice3_source.pdf")
pages = convert_from_path(src_pdf, dpi=200)
pages[0].convert("RGB").save(os.path.join(DATA_DIR, "invoice3.jpg"), "JPEG", quality=90)
os.remove(src_pdf)
print("Built data/invoice3.jpg (rasterized from source PDF)")
