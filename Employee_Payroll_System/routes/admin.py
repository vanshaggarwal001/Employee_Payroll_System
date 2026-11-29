"""Admin dashboard."""
import calendar
from datetime import date

from flask import Blueprint, render_template

from extensions import db
from models import ActivityLog, Attendance, Employee, LeaveRequest, Payroll
from services.attendance_service import active_employees_on, approved_leave_ids_on, records_on
from utils import admin_required, is_working_day, previous_month

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def _count(model, *conditions):
    return db.session.scalar(db.select(db.func.count(model.id)).where(*conditions))


@admin_bp.route("/dashboard")
@admin_required
def dashboard():
    today = date.today()
    totals = {
        "employees": _count(Employee),
        "active": _count(Employee, Employee.status == "active"),
        "pending": _count(LeaveRequest, LeaveRequest.status == "pending"),
    }

    # Latest month that has payroll data.
    latest = db.session.execute(
        db.select(Payroll.year, Payroll.month)
        .order_by(Payroll.year.desc(), Payroll.month.desc()).limit(1)).first()
    payroll_total, payroll_label = 0, "No payroll generated yet"
    if latest:
        payroll_total = db.session.scalar(db.select(db.func.sum(Payroll.net_salary)).where(
            Payroll.year == latest.year, Payroll.month == latest.month))
        payroll_label = f"Net pay, {calendar.month_name[latest.month]} {latest.year}"

    # Net payroll for the last six months.
    chart_labels, chart_values = [], []
    for steps in range(5, -1, -1):
        year, month = previous_month(today.year, today.month, steps)
        total = db.session.scalar(db.select(db.func.sum(Payroll.net_salary)).where(
            Payroll.year == year, Payroll.month == month))
        chart_labels.append(f"{calendar.month_abbr[month]} {year}")
        chart_values.append(float(total or 0))

    # Attendance on the most recent day that has records (today if marked).
    attendance_day = db.session.scalar(
        db.select(db.func.max(Attendance.date)).where(Attendance.date <= today)) or today
    expected = {e.id for e in active_employees_on(attendance_day)}
    records = records_on(attendance_day)
    on_leave = approved_leave_ids_on(attendance_day)
    stats = {"Present": 0, "Half day": 0, "Absent": 0, "On leave": 0, "Not marked": 0}
    for employee_id in expected:
        status = records[employee_id].status if employee_id in records else None
        if status == "present":
            stats["Present"] += 1
        elif status == "half_day":
            stats["Half day"] += 1
        elif employee_id in on_leave and is_working_day(attendance_day):
            stats["On leave"] += 1
        elif status == "absent":
            stats["Absent"] += 1
        else:
            stats["Not marked"] += 1

    departments = db.session.execute(
        db.select(Employee.department, db.func.count(Employee.id))
        .where(Employee.status == "active")
        .group_by(Employee.department).order_by(db.func.count(Employee.id).desc())).all()

    return render_template(
        "dashboard.html", totals=totals, payroll_total=payroll_total or 0,
        payroll_label=payroll_label, attendance_day=attendance_day, stats=stats,
        expected=len(expected),
        payroll_chart={"labels": chart_labels, "values": chart_values},
        attendance_chart={"labels": list(stats), "values": list(stats.values())},
        department_chart={"labels": [d[0] for d in departments],
                          "values": [d[1] for d in departments]},
        pending_leaves=db.session.scalars(
            db.select(LeaveRequest).filter_by(status="pending")
            .order_by(LeaveRequest.applied_at).limit(5)).all(),
        activities=db.session.scalars(
            db.select(ActivityLog)
            .order_by(ActivityLog.created_at.desc(), ActivityLog.id.desc()).limit(8)).all())
