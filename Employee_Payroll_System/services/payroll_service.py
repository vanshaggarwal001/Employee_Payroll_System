"""Connects the salary calculator to the database."""
from datetime import date

from flask import current_app
from sqlalchemy.exc import IntegrityError

from extensions import db
from models import Attendance, LeaveRequest, Payroll, PayrollItem, SalaryComponent
from services.salary_calculator import PayrollError, calculate_salary, summarise_attendance
from utils import log_activity, month_bounds, working_days_between


def active_rules():
    return db.session.scalars(
        db.select(SalaryComponent).where(SalaryComponent.is_active.is_(True))
        .order_by(SalaryComponent.id)).all()


def find_payroll(employee_id, year, month):
    return db.session.scalar(db.select(Payroll).filter_by(
        employee_id=employee_id, year=year, month=month))


def locked_employee_ids(year, month):
    """Employees whose payroll for this month already exists."""
    return set(db.session.scalars(
        db.select(Payroll.employee_id).filter_by(year=year, month=month)))


def month_summary(employee, year, month):
    start, end = month_bounds(year, month)
    records = db.session.scalars(db.select(Attendance).where(
        Attendance.employee_id == employee.id, Attendance.date.between(start, end)))
    leaves = db.session.scalars(db.select(LeaveRequest).where(
        LeaveRequest.employee_id == employee.id, LeaveRequest.status == "approved",
        LeaveRequest.start_date <= end, LeaveRequest.end_date >= start))
    return summarise_attendance(
        working_days_between(start, end), employee.joining_date,
        {record.date: record.status for record in records},
        [(leave.start_date, leave.end_date, leave.leave_type != "unpaid") for leave in leaves],
        current_app.config["UNMARKED_DAY_POLICY"])


def pending_leave_count(employee, year, month):
    start, end = month_bounds(year, month)
    return db.session.scalar(db.select(db.func.count(LeaveRequest.id)).where(
        LeaveRequest.employee_id == employee.id, LeaveRequest.status == "pending",
        LeaveRequest.start_date <= end, LeaveRequest.end_date >= start))


def preview_payroll(employee, year, month, bonus=0, other_deduction=0):
    """Return (summary, result); raise PayrollError if it cannot be generated."""
    start, end = month_bounds(year, month)
    if start > date.today():
        raise PayrollError("Payroll cannot be generated for a future month.")
    if employee.status != "active":
        raise PayrollError("Employee is inactive.")
    if employee.joining_date > end:
        raise PayrollError("Employee had not joined in this month.")
    if find_payroll(employee.id, year, month):
        raise PayrollError("Payroll already exists for this employee and month.")
    summary = month_summary(employee, year, month)
    if summary.unmarked_policy == "block" and summary.unmarked_days:
        raise PayrollError(
            f"Attendance is not marked for {summary.unmarked_days:g} working day(s).")
    result = calculate_salary(
        employee.basic_salary, active_rules(), summary, bonus, other_deduction)
    return summary, result


def generate_payroll(employee, year, month, bonus=0, other_deduction=0, admin=None):
    summary, result = preview_payroll(employee, year, month, bonus, other_deduction)
    payroll = Payroll(
        employee=employee, month=month, year=year,
        designation=employee.designation, department=employee.department,
        working_days=summary.working_days, present_days=summary.present_days,
        absent_days=summary.absent_days, half_days=summary.half_days,
        paid_leave_days=summary.paid_leave_days,
        unpaid_leave_days=summary.unpaid_leave_days, lop_days=summary.lop_days,
        basic_salary=employee.basic_salary, bonus=result.amount_of("BONUS"),
        gross_salary=result.gross_salary, total_deductions=result.total_deductions,
        net_salary=result.net_salary, generated_by=admin)
    payroll.items = [
        PayrollItem(kind=line.kind, code=line.code, label=line.label, amount=line.amount)
        for line in result.lines]
    db.session.add(payroll)
    log_activity("payroll", f"Payroll {month:02d}/{year} generated for {employee.name}", employee)
    try:
        db.session.commit()
    except IntegrityError:  # the unique constraint is the final duplicate guard
        db.session.rollback()
        raise PayrollError("Payroll already exists for this employee and month.")
    return payroll
