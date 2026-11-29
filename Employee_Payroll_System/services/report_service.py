"""Report queries. Each returns (headers, rows) used by both HTML and CSV."""
import calendar

from extensions import db
from models import Employee, LeaveRequest, Payroll
from services.attendance_service import monthly_sheet
from utils import month_bounds


def _employee_filter(query, filters):
    if filters.get("q"):
        pattern = filters["q"]
        query = query.where(db.or_(
            Employee.name.icontains(pattern, autoescape=True),
            Employee.employee_code.icontains(pattern, autoescape=True)))
    return query


def payroll_report(filters):
    query = (db.select(Payroll).join(Employee)
             .where(Payroll.year == filters["year"], Payroll.month == filters["month"]))
    if filters.get("department"):
        query = query.where(Payroll.department == filters["department"])
    if filters.get("status") in ("generated", "paid"):
        query = query.where(Payroll.status == filters["status"])
    query = _employee_filter(query, filters).order_by(Employee.name)
    headers = ["Employee ID", "Name", "Department", "Basic", "Gross", "Deductions", "Net",
               "Status", "Payment Date"]
    rows = [[p.employee.employee_code, p.employee.name, p.department, p.basic_salary,
             p.gross_salary, p.total_deductions, p.net_salary, p.status.title(),
             p.payment_date.isoformat() if p.payment_date else ""]
            for p in db.session.scalars(query)]
    return headers, rows


def salary_report(filters):
    """Salary history per employee for one calendar year."""
    query = db.select(Payroll).join(Employee).where(Payroll.year == filters["year"])
    if filters.get("department"):
        query = query.where(Payroll.department == filters["department"])
    if filters.get("employee_id"):
        query = query.where(Payroll.employee_id == filters["employee_id"])
    query = _employee_filter(query, filters).order_by(Employee.name, Payroll.month)
    headers = ["Employee ID", "Name", "Month", "Designation", "Basic", "Bonus", "Gross",
               "Deductions", "Net", "Status"]
    rows = [[p.employee.employee_code, p.employee.name,
             f"{calendar.month_abbr[p.month]} {p.year}", p.designation, p.basic_salary,
             p.bonus, p.gross_salary, p.total_deductions, p.net_salary, p.status.title()]
            for p in db.session.scalars(query)]
    return headers, rows


def attendance_report(filters):
    _, end = month_bounds(filters["year"], filters["month"])
    query = db.select(Employee).where(Employee.joining_date <= end)
    if filters.get("department"):
        query = query.where(Employee.department == filters["department"])
    employees = db.session.scalars(_employee_filter(query, filters).order_by(Employee.name)).all()
    _, sheet = monthly_sheet(employees, filters["year"], filters["month"])
    headers = ["Employee ID", "Name", "Department", "Working Days So Far", "Present",
               "Half Days", "Absent", "Leave", "Attendance %"]
    rows = [[r["employee"].employee_code, r["employee"].name, r["employee"].department,
             r["working"], r["present"], r["half"], r["absent"], r["leave"],
             "" if r["percentage"] is None else r["percentage"]]
            for r in sheet]
    return headers, rows


def leave_report(filters):
    query = db.select(LeaveRequest).join(Employee)
    if filters.get("department"):
        query = query.where(Employee.department == filters["department"])
    if filters.get("status") in ("pending", "approved", "rejected", "cancelled"):
        query = query.where(LeaveRequest.status == filters["status"])
    if filters.get("leave_type") in LeaveRequest.TYPES:
        query = query.where(LeaveRequest.leave_type == filters["leave_type"])
    if filters.get("date_from"):
        query = query.where(LeaveRequest.end_date >= filters["date_from"])
    if filters.get("date_to"):
        query = query.where(LeaveRequest.start_date <= filters["date_to"])
    query = _employee_filter(query, filters).order_by(LeaveRequest.start_date.desc())
    headers = ["Employee ID", "Name", "Department", "Type", "From", "To", "Working Days",
               "Status", "Reason", "Admin Remarks"]
    rows = [[l.employee.employee_code, l.employee.name, l.employee.department, l.type_label,
             l.start_date.isoformat(), l.end_date.isoformat(), l.days, l.status.title(),
             l.reason, l.admin_remarks or ""]
            for l in db.session.scalars(query)]
    return headers, rows


REPORTS = {
    "payroll": ("Monthly Payroll Report", payroll_report,
                ("period", "department", "status", "q"), "cash-stack"),
    "salary": ("Employee Salary Report", salary_report,
               ("year", "employee", "department", "q"), "person-vcard"),
    "attendance": ("Attendance Report", attendance_report,
                   ("period", "department", "q"), "calendar-check"),
    "leave": ("Leave Report", leave_report,
              ("dates", "leave_type", "leave_status", "department", "q"), "calendar2-week"),
}
