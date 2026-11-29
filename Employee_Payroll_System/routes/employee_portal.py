"""Employee self-service. Every query is limited to the signed-in employee."""
import io

from flask import (Blueprint, current_app, flash, redirect, render_template, send_file,
                   url_for)
from flask_login import current_user

from extensions import db
from forms import CSRFOnlyForm, LeaveForm
from models import LeaveRequest, Payroll
from services.attendance_service import monthly_sheet
from services.leave_service import LeaveError, apply_leave, cancel_leave
from services.payslip_generator import payslip_filename, save_payslip
from utils import employee_required, selected_period

portal_bp = Blueprint("portal", __name__, url_prefix="/employee")


def _me():
    return current_user._get_current_object()


def _my_payrolls(limit=None):
    query = (db.select(Payroll).filter_by(employee_id=current_user.id)
             .order_by(Payroll.year.desc(), Payroll.month.desc()).limit(limit))
    return db.session.scalars(query).all()


def _my_leaves():
    return db.session.scalars(
        db.select(LeaveRequest).filter_by(employee_id=current_user.id)
        .order_by(LeaveRequest.applied_at.desc())).all()


def _my_record_or_404(model, record_id):
    """Other employees' records look exactly like records that do not exist."""
    return db.first_or_404(
        db.select(model).filter_by(id=record_id, employee_id=current_user.id))


@portal_bp.route("/")
@employee_required
def dashboard():
    year, month = selected_period()
    _, rows = monthly_sheet([_me()], year, month)
    leaves = _my_leaves()
    return render_template(
        "employee/dashboard.html", attendance=rows[0], year=year, month=month,
        payrolls=_my_payrolls(5), leaves=leaves[:5],
        pending=sum(l.status == "pending" for l in leaves),
        approved_days=sum(l.days for l in leaves
                          if l.status == "approved" and l.start_date.year == year))


@portal_bp.route("/profile")
@employee_required
def profile():
    return render_template("employee/profile.html")


@portal_bp.route("/attendance")
@employee_required
def attendance():
    year, month = selected_period()
    _, rows = monthly_sheet([_me()], year, month)
    return render_template("employee/attendance.html", attendance=rows[0],
                           year=year, month=month)


@portal_bp.route("/leaves", methods=["GET", "POST"])
@employee_required
def leaves():
    form = LeaveForm()
    if form.validate_on_submit():
        try:
            apply_leave(_me(), form.leave_type.data, form.start_date.data,
                        form.end_date.data, form.reason.data)
        except LeaveError as error:
            flash(str(error), "danger")
        else:
            flash("Leave request submitted for approval.", "success")
            return redirect(url_for("portal.leaves"))
    return render_template("employee/leaves.html", form=form, leaves=_my_leaves(),
                           cancel_form=CSRFOnlyForm())


@portal_bp.route("/leaves/<int:leave_id>/cancel", methods=["POST"])
@employee_required
def cancel(leave_id):
    leave = _my_record_or_404(LeaveRequest, leave_id)
    if CSRFOnlyForm().validate_on_submit():
        try:
            cancel_leave(leave)
        except LeaveError as error:
            flash(str(error), "danger")
        else:
            flash("Leave request cancelled.", "success")
    return redirect(url_for("portal.leaves"))


@portal_bp.route("/salary")
@employee_required
def salary():
    return render_template("employee/salary.html", payrolls=_my_payrolls())


@portal_bp.route("/salary/<int:payroll_id>")
@employee_required
def salary_detail(payroll_id):
    return render_template("employee/salary_detail.html",
                           payroll=_my_record_or_404(Payroll, payroll_id))


@portal_bp.route("/salary/<int:payroll_id>/payslip")
@employee_required
def payslip(payroll_id):
    payroll = _my_record_or_404(Payroll, payroll_id)
    data = save_payslip(payroll, current_app.config)
    return send_file(io.BytesIO(data), mimetype="application/pdf", as_attachment=True,
                     download_name=payslip_filename(payroll))
