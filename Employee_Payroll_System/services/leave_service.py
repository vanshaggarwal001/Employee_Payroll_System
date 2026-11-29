"""Leave request workflow: pending -> approved / rejected / cancelled."""
from datetime import date, datetime, timedelta

from flask import current_app

from extensions import db
from models import LeaveRequest
from services.payroll_service import find_payroll
from utils import date_range, log_activity, working_days_between


class LeaveError(Exception):
    pass


def _payrolled_month(employee_id, start, end):
    for year, month in sorted({(d.year, d.month) for d in date_range(start, end)}):
        if find_payroll(employee_id, year, month):
            return f"{month:02d}/{year}"
    return None


def apply_leave(employee, leave_type, start, end, reason):
    config = current_app.config
    if leave_type not in LeaveRequest.TYPES:
        raise LeaveError("Choose a valid leave type.")
    if end < start:
        raise LeaveError("The end date cannot be before the start date.")
    if (end - start).days + 1 > config["MAX_LEAVE_DAYS_PER_REQUEST"]:
        raise LeaveError(
            f"One request can cover at most {config['MAX_LEAVE_DAYS_PER_REQUEST']} days.")
    if start < date.today() - timedelta(days=config["LEAVE_BACKDATE_LIMIT_DAYS"]):
        raise LeaveError(
            f"Leave can be back-dated by at most {config['LEAVE_BACKDATE_LIMIT_DAYS']} days.")
    if start > date.today() + timedelta(days=365):
        raise LeaveError("Leave cannot be requested more than a year ahead.")
    if start < employee.joining_date:
        raise LeaveError("Leave cannot start before your joining date.")
    days = len(working_days_between(start, end))
    if days == 0:
        raise LeaveError("The selected dates contain no working days.")
    overlap = db.session.scalar(db.select(LeaveRequest.id).where(
        LeaveRequest.employee_id == employee.id,
        LeaveRequest.status.in_(("pending", "approved")),
        LeaveRequest.start_date <= end, LeaveRequest.end_date >= start).limit(1))
    if overlap:
        raise LeaveError("These dates overlap another pending or approved request.")
    locked = _payrolled_month(employee.id, start, end)
    if locked:
        raise LeaveError(f"Payroll for {locked} has already been generated.")
    leave = LeaveRequest(employee=employee, leave_type=leave_type, start_date=start,
                         end_date=end, days=days, reason=reason)
    db.session.add(leave)
    log_activity("leave", f"{employee.name} applied for {days} day(s) of leave", employee)
    db.session.commit()
    return leave


def review_leave(leave, approve, admin, remarks=""):
    if leave.status != "pending":
        raise LeaveError("Only pending requests can be reviewed.")
    if approve:
        locked = _payrolled_month(leave.employee_id, leave.start_date, leave.end_date)
        if locked:
            raise LeaveError(
                f"Payroll for {locked} already exists. Delete that unpaid payroll first, "
                "or reject the request.")
    leave.status = "approved" if approve else "rejected"
    leave.admin_remarks = remarks or None
    leave.reviewed_by = admin
    leave.reviewed_at = datetime.now()
    log_activity("leave", f"Leave of {leave.employee.name} {leave.status}", leave.employee)
    db.session.commit()


def cancel_leave(leave):
    if leave.status != "pending":
        raise LeaveError("Only pending requests can be cancelled.")
    leave.status = "cancelled"
    log_activity("leave", f"{leave.employee.name} cancelled a leave request", leave.employee)
    db.session.commit()
