"""Employee management (admin only)."""
import secrets
from datetime import date

from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for
from sqlalchemy.exc import IntegrityError

from extensions import db
from forms import CSRFOnlyForm, EmployeeForm
from models import Attendance, Employee, LeaveRequest, Payroll
from services.attendance_service import monthly_sheet
from services.payslip_generator import delete_payslip
from utils import admin_required, log_activity, selected_period

employees_bp = Blueprint("employees", __name__, url_prefix="/admin/employees")


@employees_bp.route("/")
@admin_required
def list_employees():
    search = request.args.get("q", "").strip()
    department = request.args.get("department", "")
    status = request.args.get("status", "")
    query = db.select(Employee)
    if search:
        query = query.where(db.or_(*[
            column.icontains(search, autoescape=True) for column in (
                Employee.name, Employee.employee_code, Employee.email,
                Employee.phone, Employee.designation)]))
    if department:
        query = query.where(Employee.department == department)
    if status in ("active", "inactive"):
        query = query.where(Employee.status == status)
    page = db.paginate(query.order_by(Employee.id),
                       per_page=current_app.config["ITEMS_PER_PAGE"], error_out=False)
    return render_template(
        "employees/list.html", page=page, q=search, department=department, status=status,
        departments=current_app.config["DEPARTMENTS"], delete_form=CSRFOnlyForm())


def _email_taken(email, employee_id=None):
    owner = db.session.scalar(db.select(Employee.id).filter_by(email=email))
    return owner is not None and owner != employee_id


def _copy_form(form, employee):
    for name in ("name", "email", "phone", "department", "designation", "joining_date",
                 "basic_salary", "status"):
        setattr(employee, name, getattr(form, name).data)


@employees_bp.route("/add", methods=["GET", "POST"])
@admin_required
def add_employee():
    form = EmployeeForm()
    if request.method == "GET":
        form.joining_date.data = date.today()
    if form.validate_on_submit():
        if not form.password.data:
            form.password.errors = ["Set an initial portal password."]
        elif _email_taken(form.email.data):
            form.email.errors.append("Another employee already uses this email.")
        else:
            employee = Employee(employee_code=f"NEW-{secrets.token_hex(6)}")
            _copy_form(form, employee)
            employee.set_password(form.password.data)
            db.session.add(employee)
            try:
                db.session.flush()  # assigns the database ID
                employee.employee_code = f"EMP{employee.id:04d}"
                log_activity("employee", f"{employee.name} joined as {employee.designation}", employee)
                db.session.commit()
            except IntegrityError:
                db.session.rollback()
                flash("The employee could not be saved (duplicate data).", "danger")
            else:
                flash(f"{employee.name} added with ID {employee.employee_code}.", "success")
                return redirect(url_for("employees.view_employee", employee_id=employee.id))
    return render_template("employees/form.html", form=form, employee=None)


@employees_bp.route("/<int:employee_id>")
@admin_required
def view_employee(employee_id):
    employee = db.get_or_404(Employee, employee_id)
    year, month = selected_period()
    _, rows = monthly_sheet([employee], year, month)
    payrolls = db.session.scalars(
        db.select(Payroll).filter_by(employee_id=employee.id)
        .order_by(Payroll.year.desc(), Payroll.month.desc())).all()
    leaves = db.session.scalars(
        db.select(LeaveRequest).filter_by(employee_id=employee.id)
        .order_by(LeaveRequest.start_date.desc()).limit(10)).all()
    return render_template(
        "employees/profile.html", employee=employee, attendance=rows[0], year=year,
        month=month, payrolls=payrolls, leaves=leaves, delete_form=CSRFOnlyForm())


@employees_bp.route("/<int:employee_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_employee(employee_id):
    employee = db.get_or_404(Employee, employee_id)
    form = EmployeeForm(obj=employee)
    if request.method == "GET":
        form.password.data = ""
    if form.validate_on_submit():
        first_record = db.session.scalar(
            db.select(db.func.min(Attendance.date)).filter_by(employee_id=employee.id))
        if _email_taken(form.email.data, employee.id):
            form.email.errors.append("Another employee already uses this email.")
        elif first_record and form.joining_date.data > first_record:
            form.joining_date.errors = [
                f"Attendance already exists from {first_record:%d %b %Y}."]
        else:
            _copy_form(form, employee)
            if form.password.data:
                employee.set_password(form.password.data)
            log_activity("employee", f"Details of {employee.name} updated", employee)
            db.session.commit()
            flash("Employee details saved.", "success")
            return redirect(url_for("employees.view_employee", employee_id=employee.id))
        db.session.rollback()
    return render_template("employees/form.html", form=form, employee=employee)


@employees_bp.route("/<int:employee_id>/delete", methods=["POST"])
@admin_required
def delete_employee(employee_id):
    employee = db.get_or_404(Employee, employee_id)
    if not CSRFOnlyForm().validate_on_submit():
        return redirect(url_for("employees.list_employees"))
    name = employee.name
    for payroll in employee.payrolls:
        delete_payslip(payroll, current_app.config)
    log_activity("employee", f"{name} ({employee.employee_code}) was deleted")
    db.session.delete(employee)
    db.session.commit()
    flash(f"{name} and all related records were deleted.", "success")
    return redirect(url_for("employees.list_employees"))
