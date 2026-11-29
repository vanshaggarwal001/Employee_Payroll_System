"""Login, logout and password change for both roles."""
from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required, login_user, logout_user

from extensions import db
from forms import ChangePasswordForm, CSRFOnlyForm, LoginForm
from models import Admin, Employee
from utils import is_safe_next_url

auth_bp = Blueprint("auth", __name__)


def _sign_in(account):
    session.clear()  # prevents session fixation
    session.permanent = True  # expires after PERMANENT_SESSION_LIFETIME of inactivity
    login_user(account)
    flash(f"Welcome, {account.name}.", "success")
    target = request.args.get("next")
    prefix = "/admin" if account.role == "admin" else "/employee"
    if is_safe_next_url(target) and target.startswith(prefix):
        return redirect(target)
    return redirect(url_for("index"))


@auth_bp.route("/login", methods=["GET", "POST"])
def admin_login():
    if current_user.is_authenticated:
        return redirect(url_for("index"))
    form = LoginForm()
    if form.validate_on_submit():
        admin = db.session.scalar(db.select(Admin).where(
            db.func.lower(Admin.username) == form.identifier.data.lower()))
        if admin and admin.check_password(form.password.data):
            return _sign_in(admin)
        flash("Invalid username or password.", "danger")
    return render_template("login.html", form=form, role="admin")


@auth_bp.route("/employee/login", methods=["GET", "POST"])
def employee_login():
    if current_user.is_authenticated:
        return redirect(url_for("index"))
    form = LoginForm()
    if form.validate_on_submit():
        identifier = form.identifier.data.lower()
        employee = db.session.scalar(db.select(Employee).where(db.or_(
            Employee.email == identifier,
            db.func.lower(Employee.employee_code) == identifier)))
        if employee and employee.is_active and employee.check_password(form.password.data):
            return _sign_in(employee)
        flash("Invalid credentials, or the account is inactive.", "danger")
    return render_template("login.html", form=form, role="employee")


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    if not CSRFOnlyForm().validate_on_submit():
        return redirect(url_for("index"))
    endpoint = "auth.employee_login" if current_user.role == "employee" else "auth.admin_login"
    logout_user()
    session.clear()
    flash("You have been signed out.", "info")
    return redirect(url_for(endpoint))


@auth_bp.route("/account/password", methods=["GET", "POST"])
@login_required
def change_password():
    form = ChangePasswordForm()
    if form.validate_on_submit():
        account = current_user._get_current_object()
        if not account.check_password(form.current_password.data):
            form.current_password.errors.append("Current password is incorrect.")
        else:
            account.set_password(form.new_password.data)
            db.session.commit()
            login_user(account)  # keep this session; all others are signed out
            flash("Password updated.", "success")
            return redirect(url_for("index"))
    return render_template("auth/change_password.html", form=form)
