"""Payroll generation, payslips and salary rules (admin only)."""
import io
from datetime import date
from decimal import Decimal, InvalidOperation

from flask import (Blueprint, abort, current_app, flash, redirect, render_template,
                   request, send_file, url_for)
from flask_login import current_user
from sqlalchemy.exc import IntegrityError

from extensions import db
from forms import MAX_MONEY, CSRFOnlyForm, MarkPaidForm, SalaryComponentForm
from models import Employee, Payroll, SalaryComponent
from services.payroll_service import (generate_payroll, locked_employee_ids,
                                      pending_leave_count, preview_payroll)
from services.payslip_generator import delete_payslip, payslip_filename, save_payslip
from services.salary_calculator import PayrollError
from utils import admin_required, log_activity, month_bounds, previous_month, selected_period

payroll_bp = Blueprint("payroll", __name__, url_prefix="/admin/payroll")


def _last_month():
    year, month = previous_month(date.today().year, date.today().month)
    return date(year, month, 1)


@payroll_bp.route("/")
@admin_required
def list_payrolls():
    year = request.args.get("year", type=int)
    month = request.args.get("month", type=int)
    status = request.args.get("status", "")
    search = request.args.get("q", "").strip()
    query = db.select(Payroll).join(Employee)
    if year:
        query = query.where(Payroll.year == year)
    if month:
        query = query.where(Payroll.month == month)
    if status in ("generated", "paid"):
        query = query.where(Payroll.status == status)
    if search:
        query = query.where(db.or_(
            Employee.name.icontains(search, autoescape=True),
            Employee.employee_code.icontains(search, autoescape=True)))
    query = query.order_by(Payroll.year.desc(), Payroll.month.desc(), Employee.name)
    page = db.paginate(query, per_page=current_app.config["ITEMS_PER_PAGE"], error_out=False)
    years = db.session.scalars(
        db.select(Payroll.year).distinct().order_by(Payroll.year.desc())).all()
    return render_template("payroll/list.html", page=page, year=year, month=month,
                           status=status, q=search, years=years)


def _amount(field_name):
    text = request.form.get(field_name, "").strip() or "0"
    try:
        value = Decimal(text)
    except InvalidOperation:
        raise PayrollError(f"'{text[:20]}' is not a valid amount.")
    if not value.is_finite() or not 0 <= value <= MAX_MONEY:
        raise PayrollError("Amounts must be between 0 and 1,00,00,000.")
    return value


@payroll_bp.route("/generate", methods=["GET", "POST"])
@admin_required
def generate():
    year, month = selected_period(_last_month())
    form = CSRFOnlyForm()
    if form.validate_on_submit():
        ids = [int(v) for v in request.form.getlist("employee_ids") if v.isdigit()]
        if not ids:
            flash("Select at least one employee.", "warning")
        created = 0
        for employee_id in ids:
            employee = db.session.get(Employee, employee_id)
            if employee is None:
                continue
            try:
                generate_payroll(
                    employee, year, month, _amount(f"bonus_{employee_id}"),
                    _amount(f"other_{employee_id}"), current_user._get_current_object())
                created += 1
            except PayrollError as error:
                flash(f"{employee.name}: {error}", "danger")
        if created:
            flash(f"Payroll generated for {created} employee(s).", "success")
            return redirect(url_for("payroll.list_payrolls", year=year, month=month))
        return redirect(url_for("payroll.generate", year=year, month=month))

    _, end = month_bounds(year, month)
    done = locked_employee_ids(year, month)
    employees = db.session.scalars(
        db.select(Employee).where(Employee.status == "active", Employee.joining_date <= end)
        .order_by(Employee.name)).all()
    rows = []
    for employee in employees:
        if employee.id in done:
            continue
        row = {"employee": employee, "summary": None, "result": None, "error": None,
               "pending": pending_leave_count(employee, year, month)}
        try:
            row["summary"], row["result"] = preview_payroll(employee, year, month)
        except PayrollError as error:
            row["error"] = str(error)
        rows.append(row)
    return render_template("payroll/generate.html", rows=rows, year=year, month=month,
                           done=len(done), form=form)


@payroll_bp.route("/<int:payroll_id>")
@admin_required
def view_payroll(payroll_id):
    payroll = db.get_or_404(Payroll, payroll_id)
    form = MarkPaidForm(payment_date=date.today())
    return render_template("payroll/detail.html", payroll=payroll, paid_form=form,
                           delete_form=CSRFOnlyForm())


@payroll_bp.route("/<int:payroll_id>/pay", methods=["POST"])
@admin_required
def mark_paid(payroll_id):
    payroll = db.get_or_404(Payroll, payroll_id)
    form = MarkPaidForm()
    if payroll.status == "paid":
        flash("This payroll is already marked as paid.", "warning")
    elif not form.validate_on_submit():
        flash("Choose a valid payment date.", "danger")
    elif not date(payroll.year, payroll.month, 1) <= form.payment_date.data <= date.today():
        flash("Payment date must be between the start of the payroll month and today.", "danger")
    else:
        payroll.status = "paid"
        payroll.payment_date = form.payment_date.data
        log_activity("payroll", f"Salary paid to {payroll.employee.name} "
                                f"({payroll.month:02d}/{payroll.year})", payroll.employee)
        db.session.commit()
        flash("Marked as paid.", "success")
    return redirect(url_for("payroll.view_payroll", payroll_id=payroll.id))


@payroll_bp.route("/<int:payroll_id>/delete", methods=["POST"])
@admin_required
def delete_payroll(payroll_id):
    payroll = db.get_or_404(Payroll, payroll_id)
    if not CSRFOnlyForm().validate_on_submit():
        abort(400)
    if payroll.status == "paid":
        flash("Paid payroll records cannot be deleted.", "danger")
        return redirect(url_for("payroll.view_payroll", payroll_id=payroll.id))
    delete_payslip(payroll, current_app.config)
    log_activity("payroll", f"Payroll {payroll.month:02d}/{payroll.year} of "
                            f"{payroll.employee.name} deleted", payroll.employee)
    year, month = payroll.year, payroll.month
    db.session.delete(payroll)
    db.session.commit()
    flash("Payroll deleted. You can now correct the data and generate it again.", "success")
    return redirect(url_for("payroll.generate", year=year, month=month))


@payroll_bp.route("/<int:payroll_id>/payslip")
@admin_required
def download_payslip(payroll_id):
    payroll = db.get_or_404(Payroll, payroll_id)
    data = save_payslip(payroll, current_app.config)
    return send_file(io.BytesIO(data), mimetype="application/pdf", as_attachment=True,
                     download_name=payslip_filename(payroll))


# ---- Configurable salary rules ---------------------------------------------

@payroll_bp.route("/rules")
@admin_required
def rules():
    components = db.session.scalars(
        db.select(SalaryComponent).order_by(SalaryComponent.kind.desc(), SalaryComponent.id)).all()
    return render_template("payroll/rules.html", components=components,
                           delete_form=CSRFOnlyForm())


@payroll_bp.route("/rules/new", methods=["GET", "POST"])
@payroll_bp.route("/rules/<int:component_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_rule(component_id=None):
    component = db.get_or_404(SalaryComponent, component_id) if component_id else None
    form = SalaryComponentForm(obj=component)
    if component and component.is_system and request.method == "POST":
        # Built-in rules keep their identity; only the numbers can change.
        form.code.data, form.kind.data = component.code, component.kind
    if form.validate_on_submit():
        target = component or SalaryComponent()
        form.populate_obj(target)
        db.session.add(target)
        log_activity("payroll", f"Salary rule {target.code} saved")
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            form.code.errors = ["A rule with this code already exists."]
        else:
            flash("Salary rule saved. It applies to payroll generated from now on.", "success")
            return redirect(url_for("payroll.rules"))
    return render_template("payroll/rule_form.html", form=form, component=component)


@payroll_bp.route("/rules/<int:component_id>/delete", methods=["POST"])
@admin_required
def delete_rule(component_id):
    component = db.get_or_404(SalaryComponent, component_id)
    if not CSRFOnlyForm().validate_on_submit():
        abort(400)
    if component.is_system:
        flash("Built-in rules cannot be deleted. Deactivate it instead.", "warning")
    else:
        log_activity("payroll", f"Salary rule {component.code} deleted")
        db.session.delete(component)
        db.session.commit()
        flash("Salary rule deleted.", "success")
    return redirect(url_for("payroll.rules"))
