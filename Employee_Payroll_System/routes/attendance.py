"""Attendance management (admin only)."""
from datetime import date

from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for
from sqlalchemy.exc import IntegrityError

from extensions import db
from forms import CSRFOnlyForm
from models import Employee
from services.attendance_service import (active_employees_on, approved_leave_ids_on,
                                         check_markable_date, fill_unmarked_as_present,
                                         monthly_sheet, records_on, save_attendance)
from services.payroll_service import locked_employee_ids
from utils import admin_required, log_activity, month_bounds, parse_date, selected_period

attendance_bp = Blueprint("attendance", __name__, url_prefix="/admin/attendance")


@attendance_bp.route("/mark", methods=["GET", "POST"])
@admin_required
def mark():
    day = parse_date(request.args.get("date"), date.today())
    if day.year < 2000:
        day = date.today()
    form = CSRFOnlyForm()
    if form.validate_on_submit():
        choices = {int(key[7:]): value for key, value in request.form.items()
                   if key.startswith("status_") and key[7:].isdigit()}
        try:
            changed, skipped = save_attendance(day, choices)
            if changed:
                log_activity("attendance",
                             f"Attendance for {day:%d %b %Y} saved ({changed} change(s))")
            db.session.commit()
        except ValueError as error:
            flash(str(error), "danger")
        except IntegrityError:
            db.session.rollback()
            flash("Attendance was changed by someone else. Please try again.", "danger")
        else:
            flash(f"Attendance saved. {changed} record(s) changed.", "success")
            if skipped:
                flash(f"{skipped} record(s) are locked because payroll exists.", "warning")
        return redirect(url_for("attendance.mark", date=day.isoformat()))
    return render_template(
        "attendance/mark.html", form=form, day=day, error=check_markable_date(day),
        employees=active_employees_on(day), records=records_on(day),
        on_leave=approved_leave_ids_on(day), locked=locked_employee_ids(day.year, day.month))


@attendance_bp.route("/monthly")
@admin_required
def monthly():
    year, month = selected_period()
    department = request.args.get("department", "")
    search = request.args.get("q", "").strip()
    _, end = month_bounds(year, month)
    query = db.select(Employee).where(Employee.joining_date <= end)
    if department:
        query = query.where(Employee.department == department)
    if search:
        query = query.where(db.or_(
            Employee.name.icontains(search, autoescape=True),
            Employee.employee_code.icontains(search, autoescape=True)))
    employees = db.session.scalars(query.order_by(Employee.name)).all()
    days, rows = monthly_sheet(employees, year, month)
    return render_template(
        "attendance/monthly.html", days=days, rows=rows, year=year, month=month,
        department=department, q=search, departments=current_app.config["DEPARTMENTS"],
        form=CSRFOnlyForm())


@attendance_bp.route("/fill", methods=["POST"])
@admin_required
def fill_month():
    year, month = selected_period()
    if CSRFOnlyForm().validate_on_submit():
        created = fill_unmarked_as_present(year, month)
        if created:
            log_activity("attendance", f"{created} unmarked day(s) in {month:02d}/{year} marked present")
        db.session.commit()
        flash(f"{created} unmarked record(s) marked present.", "success")
    return redirect(url_for("attendance.monthly", year=year, month=month))
