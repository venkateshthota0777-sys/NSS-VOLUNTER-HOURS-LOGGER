"""
certificate.py - PDF Certificate generation using ReportLab for eligible NSS volunteers.
"""

from datetime import date
from io import BytesIO
from typing import Optional
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph

from activities import TARGET_HOURS

# Professional blue, white, and green palette matching the web UI.
PRIMARY_BLUE = colors.HexColor("#1E3A8A")
ACCENT_BLUE = colors.HexColor("#2563EB")
ACCENT_GREEN = colors.HexColor("#059669")
LIGHT_BLUE_BG = colors.HexColor("#EFF6FF")
SLATE_TEXT = colors.HexColor("#1E293B")
MUTED_TEXT = colors.HexColor("#475569")
GOLD_ACCENT = colors.HexColor("#D97706")


def generate_certificate_pdf(
    student_name: str,
    college_name: str,
    total_hours: float,
    generated_date: Optional[date] = None,
    target_hours: float = TARGET_HOURS,
) -> bytes:
    """
    Generate a landscaped A4 NSS Volunteer Certificate PDF as bytes.

    Raises ValueError if total_hours is below target_hours or required names are empty.
    """
    clean_student = (student_name or "").strip()
    clean_college = (college_name or "").strip()

    if float(total_hours) < float(target_hours):
        raise ValueError(
            f"Certificate generation requires at least {int(target_hours)} completed hours."
        )
    if not clean_student:
        raise ValueError("Student name is required to generate the certificate.")
    if not clean_college:
        raise ValueError("College name is required to generate the certificate.")

    cert_date = generated_date or date.today()
    formatted_date = cert_date.strftime("%B %d, %Y")

    buffer = BytesIO()
    page_width, page_height = landscape(A4)
    pdf = canvas.Canvas(buffer, pagesize=landscape(A4))
    pdf.setTitle(f"NSS Volunteer Certificate - {clean_student}")
    pdf.setAuthor("NSS Volunteer Hours Logger")

    # White background base.
    pdf.setFillColor(colors.white)
    pdf.rect(0, 0, page_width, page_height, stroke=0, fill=1)

    # Outer navy blue border.
    outer_margin = 14 * mm
    pdf.setStrokeColor(PRIMARY_BLUE)
    pdf.setLineWidth(3.5)
    pdf.rect(
        outer_margin,
        outer_margin,
        page_width - 2 * outer_margin,
        page_height - 2 * outer_margin,
        stroke=1,
        fill=0,
    )

    # Inner green border.
    inner_margin = 18 * mm
    pdf.setStrokeColor(ACCENT_GREEN)
    pdf.setLineWidth(1.5)
    pdf.rect(
        inner_margin,
        inner_margin,
        page_width - 2 * inner_margin,
        page_height - 2 * inner_margin,
        stroke=1,
        fill=0,
    )

    # Corner decorative squares for a formal certificate look.
    corner_size = 5 * mm
    pdf.setFillColor(PRIMARY_BLUE)
    for cx, cy in [
        (inner_margin - 1 * mm, inner_margin - 1 * mm),
        (page_width - inner_margin - corner_size + 1 * mm, inner_margin - 1 * mm),
        (inner_margin - 1 * mm, page_height - inner_margin - corner_size + 1 * mm),
        (
            page_width - inner_margin - corner_size + 1 * mm,
            page_height - inner_margin - corner_size + 1 * mm,
        ),
    ]:
        pdf.rect(cx, cy, corner_size, corner_size, stroke=0, fill=1)

    # Top header band.
    band_height = 24 * mm
    band_y = page_height - inner_margin - band_height - 4 * mm
    pdf.setFillColor(LIGHT_BLUE_BG)
    pdf.rect(
        inner_margin + 4 * mm,
        band_y,
        page_width - 2 * (inner_margin + 4 * mm),
        band_height,
        stroke=0,
        fill=1,
    )

    center_x = page_width / 2.0

    # Organization banner text inside top band.
    pdf.setFillColor(PRIMARY_BLUE)
    pdf.setFont("Helvetica-Bold", 13)
    pdf.drawCentredString(center_x, band_y + 14.5 * mm, "NATIONAL SERVICE SCHEME (NSS)")

    pdf.setFillColor(ACCENT_GREEN)
    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawCentredString(center_x, band_y + 7 * mm, '"NOT ME BUT YOU"')

    # Main Certificate Heading.
    heading_y = band_y - 16 * mm
    pdf.setFillColor(PRIMARY_BLUE)
    pdf.setFont("Times-Bold", 30)
    pdf.drawCentredString(center_x, heading_y, "NSS Volunteer Certificate")

    # Decorative divider line under heading.
    pdf.setStrokeColor(GOLD_ACCENT)
    pdf.setLineWidth(1.8)
    pdf.line(center_x - 68 * mm, heading_y - 5 * mm, center_x + 68 * mm, heading_y - 5 * mm)

    # Subtitle.
    pdf.setFillColor(MUTED_TEXT)
    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawCentredString(
        center_x,
        heading_y - 14 * mm,
        "CERTIFICATE OF MERITORIOUS VOLUNTEER SERVICE",
    )

    # Intro line.
    pdf.setFillColor(SLATE_TEXT)
    pdf.setFont("Times-Roman", 14)
    pdf.drawCentredString(center_x, heading_y - 26 * mm, "This is proudly presented to")

    # Student Name.
    pdf.setFillColor(ACCENT_BLUE)
    pdf.setFont("Times-Bold", 24)
    pdf.drawCentredString(center_x, heading_y - 38 * mm, clean_student)

    # Underline below student name.
    pdf.setStrokeColor(colors.HexColor("#CBD5E1"))
    pdf.setLineWidth(0.9)
    pdf.line(center_x - 75 * mm, heading_y - 41 * mm, center_x + 75 * mm, heading_y - 41 * mm)

    # Wrapped body paragraph with college name, completed hours, and eligibility statement.
    body_style = ParagraphStyle(
        name="CertBody",
        fontName="Times-Roman",
        fontSize=13.5,
        leading=20,
        alignment=TA_CENTER,
        textColor=SLATE_TEXT,
    )
    body_html = (
        f"a student of <b>{escape(clean_college)}</b>, for successfully completing "
        f"<b><font color='#059669'>{float(total_hours):.1f} volunteer hours</font></b> "
        f"under the National Service Scheme (NSS). Having met and fulfilled the mandatory "
        f"{int(target_hours)}-hour community service requirement, the volunteer is hereby "
        "certified as <b>Eligible for the NSS Volunteer Certificate</b> in recognition of "
        "dedicated service, leadership, and social commitment."
    )
    paragraph = Paragraph(body_html, body_style)
    text_width = page_width - 2 * (inner_margin + 22 * mm)
    _, actual_height = paragraph.wrap(text_width, 60 * mm)
    paragraph.drawOn(pdf, inner_margin + 22 * mm, heading_y - 48 * mm - actual_height)

    # Date & Hours Summary Pill Box.
    meta_y = 48 * mm
    pdf.setFillColor(LIGHT_BLUE_BG)
    pdf.setStrokeColor(colors.HexColor("#BFDBFE"))
    pdf.setLineWidth(1)
    box_w = 135 * mm
    box_h = 12 * mm
    pdf.roundRect(center_x - box_w / 2, meta_y, box_w, box_h, 4, stroke=1, fill=1)

    pdf.setFillColor(PRIMARY_BLUE)
    pdf.setFont("Helvetica-Bold", 10.5)
    pdf.drawCentredString(
        center_x,
        meta_y + 4 * mm,
        f"Date of Issue: {formatted_date}    |    Total Completed Hours: {float(total_hours):.1f} hrs",
    )

    # Signature Placeholders (NSS Programme Officer & Principal).
    sig_line_y = 31 * mm
    left_sig_x = inner_margin + 52 * mm
    right_sig_x = page_width - inner_margin - 52 * mm
    sig_half_width = 34 * mm

    pdf.setStrokeColor(SLATE_TEXT)
    pdf.setLineWidth(1)
    pdf.line(left_sig_x - sig_half_width, sig_line_y, left_sig_x + sig_half_width, sig_line_y)
    pdf.line(right_sig_x - sig_half_width, sig_line_y, right_sig_x + sig_half_width, sig_line_y)

    pdf.setFillColor(SLATE_TEXT)
    pdf.setFont("Helvetica-Bold", 10.5)
    pdf.drawCentredString(left_sig_x, sig_line_y - 5.5 * mm, "NSS Programme Officer")
    pdf.drawCentredString(right_sig_x, sig_line_y - 5.5 * mm, "Principal")

    pdf.setFillColor(MUTED_TEXT)
    pdf.setFont("Helvetica", 8.5)
    pdf.drawCentredString(left_sig_x, sig_line_y - 10 * mm, "Signature & Seal")
    pdf.drawCentredString(right_sig_x, sig_line_y - 10 * mm, "Signature & Institution Seal")

    pdf.showPage()
    pdf.save()
    return buffer.getvalue()
