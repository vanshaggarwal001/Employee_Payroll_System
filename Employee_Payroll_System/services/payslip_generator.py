"""Builds the PDF salary slip with ReportLab."""
import calendar
import io
import logging
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from utils import format_money

logger = logging.getLogger(__name__)

BLUE = colors.HexColor("#1d4ed8")
LIGHT = colors.HexColor("#f1f5f9")
BORDER = colors.HexColor("#cbd5e1")

ONES = ("Zero One Two Three Four Five Six Seven Eight Nine Ten Eleven Twelve Thirteen "
        "Fourteen Fifteen Sixteen Seventeen Eighteen Nineteen").split()
TENS = "x x Twenty Thirty Forty Fifty Sixty Seventy Eighty Ninety".split()


def _words(number):
    if number < 20:
        return ONES[number]
    if number < 100:
        return TENS[number // 10] + (f" {ONES[number % 10]}" if number % 10 else "")
    for size, name in ((10_000_000, "Crore"), (100_000, "Lakh"), (1000, "Thousand"), (100, "Hundred")):
        if number >= size:
            head, rest = divmod(number, size)
            return f"{_words(head)} {name}" + (f" {_words(rest)}" if rest else "")


def amount_in_words(amount):
    rupees, paise = divmod(int((Decimal(amount) * 100).to_integral_value()), 100)
    text = f"Rupees {_words(rupees)}"
    if paise:
        text += f" and {_words(paise)} Paise"
    return text + " Only"


def payslip_filename(payroll):
    return f"payslip_{payroll.employee.employee_code}_{payroll.year}_{payroll.month:02d}.pdf"


def _logo(config):
    path = Path(config["COMPANY_LOGO_PATH"])
    if path.is_file():
        return Image(str(path), width=28 * mm, height=18 * mm, kind="proportional")
    box = Table([["LOGO"]], colWidths=[28 * mm], rowHeights=[18 * mm])
    box.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 1, BLUE), ("TEXTCOLOR", (0, 0), (-1, -1), BLUE),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica-Bold")]))
    return box


def build_payslip(payroll, config):
    """Return the salary slip as PDF bytes."""
    styles = getSampleStyleSheet()
    normal = ParagraphStyle("body", parent=styles["Normal"], fontSize=9, leading=12)
    right = ParagraphStyle("right", parent=normal, alignment=TA_RIGHT)
    title = ParagraphStyle("company", parent=styles["Title"], fontSize=15, leading=19,
                           alignment=0, spaceAfter=2, textColor=BLUE)
    employee = payroll.employee
    period = f"{calendar.month_name[payroll.month]} {payroll.year}"
    currency = config["PDF_CURRENCY"]

    def text(value, style=normal):
        return Paragraph(escape(str(value)), style)

    buffer = io.BytesIO()
    document = SimpleDocTemplate(
        buffer, pagesize=A4, leftMargin=16 * mm, rightMargin=16 * mm,
        topMargin=14 * mm, bottomMargin=14 * mm, title=f"Salary Slip - {employee.name} - {period}",
        author=config["COMPANY_NAME"])
    width = document.width

    header = Table([[
        _logo(config),
        [Paragraph(escape(config["COMPANY_NAME"]), title), text(config["COMPANY_ADDRESS"]),
         text(config["COMPANY_EMAIL"])],
        [Paragraph("<b>SALARY SLIP</b>", right), text(period, right)],
    ]], colWidths=[34 * mm, width - 74 * mm, 40 * mm])
    header.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LINEBELOW", (0, 0), (-1, -1), 1.5, BLUE),
        ("LEFTPADDING", (0, 0), (0, 0), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 10)]))

    paid_on = payroll.payment_date.strftime("%d %b %Y") if payroll.payment_date else "Pending"
    details = [
        ("Employee ID", employee.employee_code, "Payroll month", period),
        ("Name", employee.name, "Payment date", paid_on),
        ("Department", payroll.department, "Payment status",
         "Paid" if payroll.status == "paid" else "Generated (unpaid)"),
        ("Designation", payroll.designation, "Joining date",
         employee.joining_date.strftime("%d %b %Y")),
        ("Email", employee.email, "Generated on", payroll.generated_at.strftime("%d %b %Y")),
    ]
    detail_table = Table(
        [[text(a), text(b), text(c), text(d)] for a, b, c, d in details],
        colWidths=[width * .17, width * .36, width * .20, width * .27])
    detail_table.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), .5, BORDER), ("BACKGROUND", (0, 0), (0, -1), LIGHT),
        ("BACKGROUND", (2, 0), (2, -1), LIGHT), ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))

    attendance = Table([
        ["Working days", "Present", "Absent", "Paid leave", "Unpaid leave", "LOP days"],
        [f"{v:g}" for v in (payroll.working_days, payroll.present_days, payroll.absent_days,
                            payroll.paid_leave_days, payroll.unpaid_leave_days, payroll.lop_days)],
    ], colWidths=[width / 6] * 6)
    attendance.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), .5, BORDER), ("BACKGROUND", (0, 0), (-1, 0), LIGHT),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"), ("FONTSIZE", (0, 0), (-1, -1), 9)]))

    earnings, deductions = payroll.earnings, payroll.deductions
    rows = [["Earnings", f"Amount ({currency})", "Deductions", f"Amount ({currency})"]]
    for index in range(max(len(earnings), len(deductions), 1)):
        row = []
        for items in (earnings, deductions):
            if index < len(items):
                row += [text(items[index].label), text(format_money(items[index].amount), right)]
            else:
                row += ["", ""]
        rows.append(row)
    rows.append(["Total Earnings (Gross)", format_money(payroll.gross_salary),
                 "Total Deductions", format_money(payroll.total_deductions)])
    salary = Table(rows, colWidths=[width * .32, width * .18, width * .32, width * .18])
    salary.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), .5, BORDER), ("BACKGROUND", (0, 0), (-1, 0), BLUE),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white), ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("BACKGROUND", (0, -1), (-1, -1), LIGHT), ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
        ("ALIGN", (1, 0), (1, -1), "RIGHT"), ("ALIGN", (3, 0), (3, -1), "RIGHT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))

    net = Table([
        [Paragraph("<font color='white' size='12'><b>NET SALARY</b></font>", normal),
         Paragraph(f"<font color='white' size='13'><b>{currency} "
                   f"{format_money(payroll.net_salary)}</b></font>", right)],
        [text(amount_in_words(payroll.net_salary)), ""],
    ], colWidths=[width / 2] * 2)
    net.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), BLUE), ("SPAN", (0, 1), (1, 1)),
        ("BOX", (0, 0), (-1, -1), .5, BORDER), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7)]))

    gap = Spacer(1, 6 * mm)
    document.build([
        header, gap, detail_table, gap, attendance, gap, salary, gap, net, Spacer(1, 12 * mm),
        text("This is a computer-generated salary slip and does not require a signature. "
             f"Printed on {datetime.now():%d %b %Y, %H:%M}."),
    ])
    return buffer.getvalue()


def save_payslip(payroll, config):
    """Generate the PDF, keep a copy in payslips/ and return its bytes."""
    data = build_payslip(payroll, config)
    folder = Path(config["PAYSLIP_DIR"])
    try:
        folder.mkdir(parents=True, exist_ok=True)
        (folder / payslip_filename(payroll)).write_bytes(data)
    except OSError as error:  # e.g. the old copy is open in a PDF viewer on Windows
        logger.warning("Could not save a copy of the payslip: %s", error)
    return data


def delete_payslip(payroll, config):
    try:
        (Path(config["PAYSLIP_DIR"]) / payslip_filename(payroll)).unlink(missing_ok=True)
    except OSError as error:
        logger.warning("Could not remove the payslip copy: %s", error)
