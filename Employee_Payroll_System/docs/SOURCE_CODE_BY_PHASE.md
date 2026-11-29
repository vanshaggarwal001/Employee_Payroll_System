# Source code by development phase

Every project file, grouped by phase. See README.md for installation. The phases are a reading order: the application runs as a whole, with all files present. Third-party libraries in `static/vendor` are not listed.


## Phase 1: Architecture, dependencies, configuration and database models

- `requirements.txt`
- `config.py`
- `extensions.py`
- `models.py`
- `utils.py`
- `forms.py`
- `.gitignore`
- `pytest.ini`
- `.vscode/settings.json`
- `.vscode/launch.json`

## Phase 2: Authentication and admin dashboard

- `app.py`
- `routes/__init__.py`
- `routes/auth.py`
- `routes/admin.py`
- `templates/base.html`
- `templates/_macros.html`
- `templates/_flashes.html`
- `templates/login.html`
- `templates/auth/change_password.html`
- `templates/dashboard.html`
- `templates/errors/error.html`

## Phase 3: Employee management and attendance

- `routes/employees.py`
- `routes/attendance.py`
- `services/__init__.py`
- `services/attendance_service.py`
- `templates/employees/form.html`
- `templates/employees/list.html`
- `templates/employees/profile.html`
- `templates/attendance/mark.html`
- `templates/attendance/monthly.html`

## Phase 4: Leave management

- `routes/leaves.py`
- `services/leave_service.py`
- `templates/leaves/list.html`

## Phase 5: Payroll calculation and salary slips

- `services/salary_calculator.py`
- `services/payroll_service.py`
- `services/payslip_generator.py`
- `routes/payroll.py`
- `templates/payroll/detail.html`
- `templates/payroll/generate.html`
- `templates/payroll/list.html`
- `templates/payroll/rule_form.html`
- `templates/payroll/rules.html`

## Phase 6: Reports and employee portal

- `services/report_service.py`
- `routes/reports.py`
- `routes/employee_portal.py`
- `templates/reports/index.html`
- `templates/reports/report.html`
- `templates/employee/attendance.html`
- `templates/employee/dashboard.html`
- `templates/employee/leaves.html`
- `templates/employee/profile.html`
- `templates/employee/salary.html`
- `templates/employee/salary_detail.html`

## Phase 7: Styling, integration, testing and documentation

- `static/css/style.css`
- `static/js/script.js`
- `static/images/favicon.svg`
- `init_db.py`
- `tests/__init__.py`
- `tests/conftest.py`
- `tests/test_salary_calculator.py`
- `tests/test_app.py`

---

# Phase 1: Architecture, dependencies, configuration and database models


## `requirements.txt`

```text
# Python 3.11 or newer
Flask==3.1.3
Flask-SQLAlchemy==3.1.1
SQLAlchemy==2.1.9
Flask-Login==0.6.3
Flask-WTF==1.3.0
WTForms==3.2.1
email-validator==2.4.0
Werkzeug==3.1.9
reportlab==5.1.2

# Testing
pytest==9.2.0
pypdf==7.2.0
```


## `config.py`

```python
"""Application configuration.

Every business rule that differs between companies, states or financial years
lives here (or in the SalaryComponent table, editable from Payroll > Salary
Rules). The values below are DEMONSTRATION ASSUMPTIONS, not statutory rates.
"""
import os
import secrets
from datetime import date, timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
INSTANCE_DIR = BASE_DIR / "instance"


def _load_secret_key():
    """Use SECRET_KEY from the environment, or create a random local one."""
    if os.environ.get("SECRET_KEY"):
        return os.environ["SECRET_KEY"]
    INSTANCE_DIR.mkdir(exist_ok=True)
    key_file = INSTANCE_DIR / "secret_key"
    if not key_file.exists():
        key_file.write_text(secrets.token_hex(32), encoding="utf-8")
    return key_file.read_text(encoding="utf-8").strip()


class Config:
    SECRET_KEY = _load_secret_key()
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "PAYROLL_DATABASE_URL", "sqlite:///" + (INSTANCE_DIR / "payroll.db").as_posix()
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Sessions
    PERMANENT_SESSION_LIFETIME = timedelta(minutes=30)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    WTF_CSRF_TIME_LIMIT = None  # CSRF token lives as long as the session
    MAX_CONTENT_LENGTH = 1 * 1024 * 1024

    # Company details printed on salary slips
    COMPANY_NAME = "Your Company Pvt. Ltd."
    COMPANY_ADDRESS = "Office address line, City, State - PIN"
    COMPANY_EMAIL = "hr@example.com"
    # Put a PNG here to replace the logo placeholder on the payslip.
    COMPANY_LOGO_PATH = BASE_DIR / "static" / "images" / "logo.png"
    PAYSLIP_DIR = BASE_DIR / "payslips"

    CURRENCY_SYMBOL = "₹"  # shown in the web pages
    PDF_CURRENCY = "INR"        # built-in PDF fonts have no rupee glyph

    # Employee master data
    DEPARTMENTS = [
        "Engineering", "Human Resources", "Finance", "Marketing",
        "Sales", "Operations", "Support",
    ]
    ITEMS_PER_PAGE = 10

    # ---- Working calendar ------------------------------------------------
    WEEKLY_OFF_DAYS = (6,)  # Monday=0 ... Sunday=6
    HOLIDAYS = (            # company holidays; edit for your organisation
        date(2026, 1, 26),
        date(2026, 8, 15),
        date(2026, 10, 2),
        date(2027, 1, 26),
        date(2027, 8, 15),
        date(2027, 10, 2),
    )

    # ---- Payroll rules ---------------------------------------------------
    # What to do with a working day that has no attendance and no approved leave:
    #   "block"  - refuse to generate payroll until it is marked (safest)
    #   "paid"   - treat as paid
    #   "unpaid" - treat as loss of pay
    UNMARKED_DAY_POLICY = "block"
    MAX_LEAVE_DAYS_PER_REQUEST = 60
    LEAVE_BACKDATE_LIMIT_DAYS = 30

    # Initial salary rules, copied into the database by init_db.py.
    # calc_method: "percent" = % of basic salary, "fixed" = flat monthly amount.
    # Deduction percentages apply to basic salary actually earned in the month.
    DEFAULT_SALARY_COMPONENTS = [
        # code, label, kind, calc_method, value, max_amount
        ("HRA", "House Rent Allowance", "earning", "percent", "20", None),
        ("DA", "Dearness Allowance", "earning", "percent", "10", None),
        ("MEDICAL", "Medical Allowance", "earning", "fixed", "1250", None),
        ("TRAVEL", "Travel Allowance", "earning", "fixed", "1600", None),
        ("PF", "Provident Fund", "deduction", "percent", "12", "1800"),
        ("PT", "Professional Tax", "deduction", "fixed", "200", None),
    ]


class TestConfig(Config):
    TESTING = True
    SECRET_KEY = "test-only-key"
    SQLALCHEMY_DATABASE_URI = "sqlite://"
    WTF_CSRF_ENABLED = False
    HOLIDAYS = ()
```


## `extensions.py`

```python
"""Flask extension instances, created here to avoid circular imports."""
import sqlite3

from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import CSRFProtect
from sqlalchemy import event
from sqlalchemy.engine import Engine

db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()


@event.listens_for(Engine, "connect")
def enable_sqlite_foreign_keys(dbapi_connection, _record):
    """SQLite ignores foreign keys unless this is switched on per connection."""
    if isinstance(dbapi_connection, sqlite3.Connection):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()
```


## `models.py`

```python
"""Database models."""
import secrets
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal

from flask_login import UserMixin
from sqlalchemy.types import Integer, TypeDecorator
from werkzeug.security import check_password_hash, generate_password_hash

from extensions import db


class Money(TypeDecorator):
    """Store rupees as integer paise so SQLite never introduces float errors."""

    impl = Integer
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        paise = (Decimal(str(value)) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
        return int(paise)

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        return (Decimal(value) / 100).quantize(Decimal("0.01"))


def new_session_token():
    return secrets.token_hex(24)


class AccountMixin(UserMixin):
    """Password handling and session identity shared by both account types.

    The session cookie stores "<role>:<random token>". Changing a password
    rotates the token, which signs out every other session of that account.
    """

    role = None

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
        self.session_token = new_session_token()

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def get_id(self):
        return f"{self.role}:{self.session_token}"


class Admin(AccountMixin, db.Model):
    __tablename__ = "admins"
    role = "admin"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    full_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    session_token = db.Column(db.String(64), unique=True, nullable=False, default=new_session_token)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    @property
    def name(self):
        return self.full_name


class Employee(AccountMixin, db.Model):
    __tablename__ = "employees"
    # AUTOINCREMENT: a deleted employee's ID is never handed to someone else.
    __table_args__ = (
        db.CheckConstraint("basic_salary > 0", name="ck_employee_salary"),
        db.CheckConstraint("status IN ('active','inactive')", name="ck_employee_status"),
        {"sqlite_autoincrement": True},
    )
    role = "employee"

    id = db.Column(db.Integer, primary_key=True)
    employee_code = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    department = db.Column(db.String(60), nullable=False, index=True)
    designation = db.Column(db.String(80), nullable=False)
    joining_date = db.Column(db.Date, nullable=False)
    basic_salary = db.Column(Money, nullable=False)
    status = db.Column(db.String(10), nullable=False, default="active")
    password_hash = db.Column(db.String(256), nullable=False)
    session_token = db.Column(db.String(64), unique=True, nullable=False, default=new_session_token)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.now, onupdate=datetime.now)

    attendance_records = db.relationship(
        "Attendance", back_populates="employee",
        cascade="all, delete-orphan", passive_deletes=True)
    leave_requests = db.relationship(
        "LeaveRequest", back_populates="employee",
        cascade="all, delete-orphan", passive_deletes=True)
    payrolls = db.relationship(
        "Payroll", back_populates="employee",
        cascade="all, delete-orphan", passive_deletes=True)

    @property
    def is_active(self):
        """Flask-Login refuses to log in inactive employees."""
        return self.status == "active"


class Attendance(db.Model):
    __tablename__ = "attendance"
    __table_args__ = (
        db.UniqueConstraint("employee_id", "date", name="uq_attendance_employee_date"),
        db.CheckConstraint("status IN ('present','absent','half_day')", name="ck_attendance_status"),
    )

    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(
        db.Integer, db.ForeignKey("employees.id", ondelete="CASCADE"), nullable=False)
    date = db.Column(db.Date, nullable=False, index=True)
    status = db.Column(db.String(10), nullable=False)
    marked_at = db.Column(db.DateTime, nullable=False, default=datetime.now, onupdate=datetime.now)

    employee = db.relationship("Employee", back_populates="attendance_records")


class LeaveRequest(db.Model):
    __tablename__ = "leave_requests"
    __table_args__ = (
        db.CheckConstraint("end_date >= start_date", name="ck_leave_dates"),
        db.CheckConstraint(
            "status IN ('pending','approved','rejected','cancelled')", name="ck_leave_status"),
    )

    TYPES = {
        "casual": "Casual Leave",
        "sick": "Sick Leave",
        "earned": "Earned Leave",
        "unpaid": "Unpaid Leave",
    }

    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(
        db.Integer, db.ForeignKey("employees.id", ondelete="CASCADE"), nullable=False, index=True)
    leave_type = db.Column(db.String(10), nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    days = db.Column(db.Integer, nullable=False)  # working days covered
    reason = db.Column(db.String(500), nullable=False)
    status = db.Column(db.String(10), nullable=False, default="pending", index=True)
    admin_remarks = db.Column(db.String(300))
    reviewed_by_id = db.Column(db.Integer, db.ForeignKey("admins.id", ondelete="SET NULL"))
    reviewed_at = db.Column(db.DateTime)
    applied_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    employee = db.relationship("Employee", back_populates="leave_requests")
    reviewed_by = db.relationship("Admin")

    @property
    def type_label(self):
        return self.TYPES.get(self.leave_type, self.leave_type)


class SalaryComponent(db.Model):
    """A configurable allowance or deduction rule."""

    __tablename__ = "salary_components"
    __table_args__ = (
        db.CheckConstraint("kind IN ('earning','deduction')", name="ck_component_kind"),
        db.CheckConstraint("calc_method IN ('percent','fixed')", name="ck_component_method"),
        db.CheckConstraint("value >= 0", name="ck_component_value"),
    )

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False)
    label = db.Column(db.String(80), nullable=False)
    kind = db.Column(db.String(10), nullable=False)
    calc_method = db.Column(db.String(10), nullable=False)
    value = db.Column(Money, nullable=False)  # percentage or amount, 2 decimals
    max_amount = db.Column(Money)             # optional monthly ceiling
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    is_system = db.Column(db.Boolean, nullable=False, default=False)


class Payroll(db.Model):
    """One salary calculation. Employee details and amounts are snapshotted so
    later edits never change an already generated payslip."""

    __tablename__ = "payrolls"
    __table_args__ = (
        db.UniqueConstraint("employee_id", "month", "year", name="uq_payroll_employee_month"),
        db.CheckConstraint("month BETWEEN 1 AND 12", name="ck_payroll_month"),
        db.CheckConstraint("net_salary >= 0", name="ck_payroll_net"),
        db.CheckConstraint("status IN ('generated','paid')", name="ck_payroll_status"),
    )

    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(
        db.Integer, db.ForeignKey("employees.id", ondelete="CASCADE"), nullable=False, index=True)
    month = db.Column(db.Integer, nullable=False)
    year = db.Column(db.Integer, nullable=False)

    designation = db.Column(db.String(80), nullable=False)
    department = db.Column(db.String(60), nullable=False)

    working_days = db.Column(db.Integer, nullable=False)
    present_days = db.Column(db.Float, nullable=False)
    absent_days = db.Column(db.Float, nullable=False)
    half_days = db.Column(db.Integer, nullable=False)
    paid_leave_days = db.Column(db.Float, nullable=False)
    unpaid_leave_days = db.Column(db.Float, nullable=False)
    lop_days = db.Column(db.Float, nullable=False)

    basic_salary = db.Column(Money, nullable=False)
    bonus = db.Column(Money, nullable=False, default=0)
    gross_salary = db.Column(Money, nullable=False)
    total_deductions = db.Column(Money, nullable=False)
    net_salary = db.Column(Money, nullable=False)

    status = db.Column(db.String(10), nullable=False, default="generated")
    payment_date = db.Column(db.Date)
    generated_at = db.Column(db.DateTime, nullable=False, default=datetime.now)
    generated_by_id = db.Column(db.Integer, db.ForeignKey("admins.id", ondelete="SET NULL"))

    employee = db.relationship("Employee", back_populates="payrolls")
    generated_by = db.relationship("Admin")
    items = db.relationship(
        "PayrollItem", back_populates="payroll", order_by="PayrollItem.id",
        cascade="all, delete-orphan", passive_deletes=True)

    @property
    def earnings(self):
        return [item for item in self.items if item.kind == "earning"]

    @property
    def deductions(self):
        return [item for item in self.items if item.kind == "deduction"]


class PayrollItem(db.Model):
    """One line of a payslip."""

    __tablename__ = "payroll_items"

    id = db.Column(db.Integer, primary_key=True)
    payroll_id = db.Column(
        db.Integer, db.ForeignKey("payrolls.id", ondelete="CASCADE"), nullable=False, index=True)
    kind = db.Column(db.String(10), nullable=False)
    code = db.Column(db.String(20), nullable=False)
    label = db.Column(db.String(100), nullable=False)
    amount = db.Column(Money, nullable=False)

    payroll = db.relationship("Payroll", back_populates="items")


class ActivityLog(db.Model):
    __tablename__ = "activity_logs"

    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.Integer, db.ForeignKey("employees.id", ondelete="SET NULL"))
    category = db.Column(db.String(20), nullable=False)
    description = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now, index=True)
```


## `utils.py`

```python
"""Small helpers shared by several blueprints."""
import calendar
import csv
import io
from datetime import date, timedelta
from decimal import Decimal
from functools import wraps
from urllib.parse import urlsplit

from flask import Response, abort, current_app, request
from flask_login import current_user, login_required

from extensions import db
from models import ActivityLog


def role_required(role):
    """Require a logged-in user of the given role ("admin" or "employee")."""
    def decorator(view):
        @wraps(view)
        @login_required
        def wrapped(*args, **kwargs):
            if current_user.role != role:
                abort(403)
            return view(*args, **kwargs)
        return wrapped
    return decorator


admin_required = role_required("admin")
employee_required = role_required("employee")


def log_activity(category, description, employee=None):
    """Add an activity entry; it is saved with the caller's commit."""
    db.session.add(ActivityLog(
        category=category, description=description[:255],
        employee_id=employee.id if employee else None))


def month_bounds(year, month):
    return date(year, month, 1), date(year, month, calendar.monthrange(year, month)[1])


def date_range(start, end):
    current = start
    while current <= end:
        yield current
        current += timedelta(days=1)


def is_working_day(day):
    return (day.weekday() not in current_app.config["WEEKLY_OFF_DAYS"]
            and day not in current_app.config["HOLIDAYS"])


def working_days_between(start, end):
    return [day for day in date_range(start, end) if is_working_day(day)]


def previous_month(year, month, steps=1):
    index = year * 12 + (month - 1) - steps
    return index // 12, index % 12 + 1


def selected_period(default=None):
    """Read ?month=&year= from the URL, falling back to a safe default."""
    default = default or date.today()
    month = request.args.get("month", default.month, type=int)
    year = request.args.get("year", default.year, type=int)
    if not 1 <= month <= 12:
        month = default.month
    if not 2000 <= year <= 2100:
        year = default.year
    return year, month


def parse_date(text, default=None):
    try:
        return date.fromisoformat(text or "")
    except ValueError:
        return default


def format_money(value):
    """Indian digit grouping: 1234567.5 -> 12,34,567.50"""
    value = Decimal(str(value or 0)).quantize(Decimal("0.01"))
    sign = "-" if value < 0 else ""
    whole, fraction = f"{abs(value):.2f}".split(".")
    if len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        groups = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        groups.insert(0, head)
        whole = ",".join(groups) + "," + tail
    return f"{sign}{whole}.{fraction}"


def format_days(value):
    return f"{value:g}"


def is_safe_next_url(target):
    """Only allow redirects to paths on this site."""
    if not target or not target.startswith("/") or target.startswith("//") or "\\" in target:
        return False
    parts = urlsplit(target)
    return not parts.scheme and not parts.netloc


def _csv_safe(value):
    """Stop spreadsheet programs from running cell text as a formula."""
    if isinstance(value, str) and value.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + value
    return value


def csv_response(filename, headers, rows):
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(headers)
    writer.writerows([[_csv_safe(cell) for cell in row] for row in rows])
    # utf-8-sig lets Excel on Windows detect the encoding.
    return Response(
        buffer.getvalue().encode("utf-8-sig"), mimetype="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'})
```


## `forms.py`

```python
"""Flask-WTF forms: all user input is validated here."""
import re
from datetime import date
from decimal import Decimal

from flask import current_app
from flask_wtf import FlaskForm
from wtforms import (BooleanField, DateField, DecimalField, PasswordField,
                     SelectField, StringField, SubmitField, TextAreaField)
from wtforms.validators import (DataRequired, Email, EqualTo, InputRequired,
                                Length, NumberRange, Optional, Regexp,
                                ValidationError)

from models import LeaveRequest

MAX_MONEY = Decimal("10000000")


def strip(value):
    return value.strip() if isinstance(value, str) else value


def collapse_spaces(value):
    return " ".join(value.split()) if isinstance(value, str) else value


def lower(value):
    return value.strip().lower() if isinstance(value, str) else value


def strong_password(_form, field):
    value = field.data or ""
    if not (re.search(r"[A-Za-z]", value) and re.search(r"\d", value)):
        raise ValidationError("Password must contain at least one letter and one number.")


class CSRFOnlyForm(FlaskForm):
    """Used by buttons that POST without any other input."""


class LoginForm(FlaskForm):
    identifier = StringField("Username", validators=[DataRequired(), Length(max=120)], filters=[strip])
    password = PasswordField("Password", validators=[DataRequired(), Length(max=128)])
    submit = SubmitField("Sign in")


class ChangePasswordForm(FlaskForm):
    current_password = PasswordField("Current password", validators=[DataRequired(), Length(max=128)])
    new_password = PasswordField(
        "New password", validators=[DataRequired(), Length(min=8, max=128), strong_password])
    confirm_password = PasswordField(
        "Confirm new password",
        validators=[DataRequired(), EqualTo("new_password", "Passwords do not match.")])
    submit = SubmitField("Update password")


class EmployeeForm(FlaskForm):
    name = StringField("Full name", filters=[collapse_spaces], validators=[
        DataRequired(), Length(min=2, max=100),
        Regexp(r"^[A-Za-z][A-Za-z .'\-]*$",
               message="Use English letters, spaces, apostrophes, dots or hyphens.")])
    email = StringField("Email", filters=[lower], validators=[DataRequired(), Email(), Length(max=120)])
    phone = StringField("Phone", filters=[strip], validators=[
        DataRequired(),
        Regexp(r"^\+?[0-9][0-9 \-]{8,14}[0-9]$", message="Enter a valid phone number (10-16 digits).")])
    department = SelectField("Department", validators=[DataRequired()])
    designation = StringField(
        "Designation", filters=[collapse_spaces], validators=[DataRequired(), Length(min=2, max=80)])
    joining_date = DateField("Joining date", validators=[DataRequired()])
    basic_salary = DecimalField("Basic salary (monthly)", places=2, validators=[
        InputRequired(), NumberRange(min=1, max=MAX_MONEY, message="Enter a salary between 1 and 1,00,00,000.")])
    status = SelectField("Employment status", choices=[("active", "Active"), ("inactive", "Inactive")])
    password = PasswordField("Portal password", validators=[
        Optional(), Length(min=8, max=128), strong_password])
    submit = SubmitField("Save employee")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.department.choices = [(d, d) for d in current_app.config["DEPARTMENTS"]]

    def validate_joining_date(self, field):
        if field.data and not date(1970, 1, 1) <= field.data <= date.today():
            raise ValidationError("Joining date cannot be in the future or before 1970.")


class LeaveForm(FlaskForm):
    leave_type = SelectField("Leave type", choices=list(LeaveRequest.TYPES.items()))
    start_date = DateField("From", validators=[DataRequired()])
    end_date = DateField("To", validators=[DataRequired()])
    reason = TextAreaField("Reason", filters=[strip], validators=[DataRequired(), Length(min=5, max=500)])
    submit = SubmitField("Submit request")


class LeaveReviewForm(FlaskForm):
    action = SelectField("Action", choices=[("approve", "Approve"), ("reject", "Reject")])
    admin_remarks = StringField("Remarks", filters=[strip], validators=[Length(max=300)])


class SalaryComponentForm(FlaskForm):
    code = StringField("Code", filters=[lambda v: v.strip().upper() if v else v], validators=[
        DataRequired(), Regexp(r"^[A-Z][A-Z0-9_]{1,19}$", message="2-20 letters, digits or underscores.")])
    label = StringField("Name", filters=[collapse_spaces], validators=[DataRequired(), Length(min=2, max=80)])
    kind = SelectField("Type", choices=[("earning", "Earning"), ("deduction", "Deduction")])
    calc_method = SelectField(
        "Calculation", choices=[("percent", "Percent of basic"), ("fixed", "Fixed amount")])
    value = DecimalField("Value", places=2, validators=[InputRequired(), NumberRange(min=0, max=MAX_MONEY)])
    max_amount = DecimalField(
        "Monthly ceiling", places=2, validators=[Optional(), NumberRange(min=0, max=MAX_MONEY)])
    is_active = BooleanField("Active", default=True)
    submit = SubmitField("Save rule")

    def validate_code(self, field):
        if field.data in {"BASIC", "BONUS", "OTHER", "LOP"}:
            raise ValidationError("This code is reserved by the system.")

    def validate_value(self, field):
        if (self.calc_method.data == "percent" and field.data is not None
                and field.data.is_finite() and field.data > 100):
            raise ValidationError("A percentage cannot exceed 100.")


class MarkPaidForm(FlaskForm):
    payment_date = DateField("Payment date", validators=[DataRequired()])
    submit = SubmitField("Mark as paid")
```


## `.gitignore`

```text
venv/
__pycache__/
*.pyc
.pytest_cache/
instance/
payslips/*.pdf
```


## `pytest.ini`

```ini
[pytest]
testpaths = tests
pythonpath = .
```


## `.vscode/settings.json`

```json
{
    "python.defaultInterpreterPath": "${workspaceFolder}\\venv\\Scripts\\python.exe",
    "python.testing.pytestEnabled": true
}
```


## `.vscode/launch.json`

```json
{
    "version": "0.2.0",
    "configurations": [
        {
            "name": "Run Payroll System",
            "type": "debugpy",
            "request": "launch",
            "program": "${workspaceFolder}/app.py",
            "console": "integratedTerminal",
            "cwd": "${workspaceFolder}"
        }
    ]
}
```


---

# Phase 2: Authentication and admin dashboard


## `app.py`

```python
"""Application factory and entry point:  python app.py"""
import calendar
import os
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

from flask import Flask, flash, redirect, render_template, request, url_for
from flask_login import current_user
from flask_wtf.csrf import CSRFError
from sqlalchemy import inspect

from config import Config
from extensions import csrf, db, login_manager
from models import Admin, Employee, LeaveRequest
from utils import format_days, format_money


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)

    db.init_app(app)
    csrf.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "auth.admin_login"
    login_manager.login_message_category = "warning"
    login_manager.session_protection = "strong"

    register_blueprints(app)
    register_template_helpers(app)
    register_error_handlers(app)

    @app.route("/")
    def index():
        if not current_user.is_authenticated:
            return redirect(url_for("auth.admin_login"))
        endpoint = "admin.dashboard" if current_user.role == "admin" else "portal.dashboard"
        return redirect(url_for(endpoint))

    @app.after_request
    def security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
            "frame-ancestors 'none'; form-action 'self'")
        # Private pages must not be readable from the cache after logout.
        if request.endpoint != "static":
            response.headers["Cache-Control"] = "no-store"
        return response

    return app


def register_blueprints(app):
    from routes.admin import admin_bp
    from routes.attendance import attendance_bp
    from routes.auth import auth_bp
    from routes.employee_portal import portal_bp
    from routes.employees import employees_bp
    from routes.leaves import leaves_bp
    from routes.payroll import payroll_bp
    from routes.reports import reports_bp

    for blueprint in (auth_bp, admin_bp, employees_bp, attendance_bp, leaves_bp,
                      payroll_bp, reports_bp, portal_bp):
        app.register_blueprint(blueprint)


@login_manager.user_loader
def load_user(user_id):
    role, _, token = user_id.partition(":")
    model = {"admin": Admin, "employee": Employee}.get(role)
    if model is None or not token:
        return None
    account = db.session.scalar(db.select(model).filter_by(session_token=token))
    return account if account and account.is_active else None


@login_manager.unauthorized_handler
def unauthorized():
    flash("Please sign in to continue.", "warning")
    endpoint = "auth.employee_login" if request.path.startswith("/employee") else "auth.admin_login"
    target = request.full_path.rstrip("?") if request.method == "GET" else None
    return redirect(url_for(endpoint, next=target))


def register_template_helpers(app):
    app.jinja_env.filters["money"] = (
        lambda value: f"{app.config['CURRENCY_SYMBOL']}{format_money(value)}")
    app.jinja_env.filters["days"] = format_days
    app.jinja_env.tests["money_value"] = lambda value: isinstance(value, Decimal)
    app.jinja_env.filters["nice_date"] = lambda d: d.strftime("%d %b %Y") if d else "-"
    app.jinja_env.globals["month_names"] = list(calendar.month_name)
    app.jinja_env.globals["current_year"] = lambda: date.today().year

    def current_url(**changes):
        """The current page address with some query values replaced."""
        values = {key: value for key, value in request.args.items()
                  if key.isidentifier() and not key.startswith("_") and key != "endpoint"}
        values.update(request.view_args or {})
        values.update(changes)
        return url_for(request.endpoint, **values)

    app.jinja_env.globals["current_url"] = current_url

    @app.context_processor
    def common_values():
        pending = 0
        if current_user.is_authenticated and current_user.role == "admin":
            pending = db.session.scalar(
                db.select(db.func.count(LeaveRequest.id)).filter_by(status="pending"))
        return {"today": date.today(), "pending_leave_total": pending,
                "company_name": app.config["COMPANY_NAME"]}


def register_error_handlers(app):
    def error_page(code, title, message):
        return render_template("errors/error.html", code=code, title=title, message=message), code

    @app.errorhandler(CSRFError)
    def csrf_error(_error):
        return error_page(400, "Form expired",
                          "The security token was missing or expired. Go back, refresh and try again.")

    @app.errorhandler(OverflowError)  # absurdly large numbers typed into a URL
    @app.errorhandler(400)
    def bad_request(_error):
        return error_page(400, "Bad request", "The request could not be understood.")

    @app.errorhandler(403)
    def forbidden(_error):
        return error_page(403, "Access denied", "You do not have permission to view this page.")

    @app.errorhandler(404)
    def not_found(_error):
        return error_page(404, "Page not found", "The page or record you asked for does not exist.")

    @app.errorhandler(405)
    def not_allowed(_error):
        return error_page(405, "Method not allowed", "That action is not allowed on this address.")

    @app.errorhandler(413)
    def too_large(_error):
        return error_page(413, "Request too large", "The submitted data is too large.")

    @app.errorhandler(500)
    def server_error(_error):
        db.session.rollback()
        return error_page(500, "Something went wrong",
                          "An unexpected error occurred. Check the terminal for details.")


app = create_app()

if __name__ == "__main__":
    with app.app_context():
        if not inspect(db.engine).has_table("admins"):
            sys.exit("Database not found. Run this first:  python init_db.py")
    app.run(host="127.0.0.1", port=5000, debug=os.environ.get("FLASK_DEBUG") == "1")
```


## `routes/__init__.py`

*(empty file)*


## `routes/auth.py`

```python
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
```


## `routes/admin.py`

```python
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
```


## `templates/base.html`

```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{% block title %}Home{% endblock %} &middot; PayrollPro</title>
  <link rel="stylesheet" href="{{ url_for('static', filename='vendor/bootstrap.min.css') }}">
  <link rel="stylesheet" href="{{ url_for('static', filename='vendor/bootstrap-icons.min.css') }}">
  <link rel="stylesheet" href="{{ url_for('static', filename='css/style.css') }}">
  <link rel="icon" href="{{ url_for('static', filename='images/favicon.svg') }}">
</head>
<body>
{% macro nav(endpoint, icon, label, prefix=None, count=0) %}
  {% set active = request.endpoint == endpoint or (prefix and request.blueprint == prefix) %}
  <a class="nav-link {{ 'active' if active }}" href="{{ url_for(endpoint) }}">
    <i class="bi bi-{{ icon }}"></i><span>{{ label }}</span>
    {% if count %}<span class="badge bg-warning text-dark ms-auto">{{ count }}</span>{% endif %}
  </a>
{% endmacro %}

{% if current_user.is_authenticated %}
<div class="app-shell">
  <aside class="sidebar offcanvas-lg offcanvas-start" tabindex="-1" id="sidebar">
    <div class="brand">
      <span class="brand-mark"><i class="bi bi-wallet2"></i></span>
      <span>PayrollPro<small>{{ "Admin console" if current_user.role == "admin" else "Employee portal" }}</small></span>
      <button type="button" class="btn-close btn-close-white d-lg-none ms-auto" data-bs-dismiss="offcanvas" data-bs-target="#sidebar" aria-label="Close"></button>
    </div>
    <nav class="nav flex-column">
      {% if current_user.role == "admin" %}
        {{ nav("admin.dashboard", "grid-1x2", "Dashboard") }}
        {{ nav("employees.list_employees", "people", "Employees", "employees") }}
        {{ nav("attendance.mark", "calendar-check", "Mark attendance") }}
        {{ nav("attendance.monthly", "calendar3", "Monthly attendance") }}
        {{ nav("leaves.list_leaves", "envelope-paper", "Leave requests", "leaves", pending_leave_total) }}
        {{ nav("payroll.list_payrolls", "cash-stack", "Payroll", "payroll") }}
        {{ nav("reports.index", "bar-chart-line", "Reports", "reports") }}
      {% else %}
        {{ nav("portal.dashboard", "grid-1x2", "Dashboard") }}
        {{ nav("portal.profile", "person", "My profile") }}
        {{ nav("portal.attendance", "calendar3", "My attendance") }}
        {{ nav("portal.leaves", "envelope-paper", "My leave") }}
        {{ nav("portal.salary", "receipt", "Salary & payslips") }}
      {% endif %}
    </nav>
    <div class="sidebar-foot">{{ company_name }}</div>
  </aside>

  <div class="main">
    <header class="topbar">
      <button class="btn btn-light d-lg-none" type="button" data-bs-toggle="offcanvas" data-bs-target="#sidebar" aria-label="Menu"><i class="bi bi-list"></i></button>
      <div class="topbar-date d-none d-sm-block"><i class="bi bi-calendar-event me-2"></i>{{ today.strftime("%A, %d %B %Y") }}</div>
      <div class="dropdown ms-auto">
        <button class="btn user-button dropdown-toggle" data-bs-toggle="dropdown" type="button">
          <span class="avatar">{{ current_user.name[0]|upper }}</span>
          <span class="d-none d-sm-inline">{{ current_user.name }}</span>
        </button>
        <ul class="dropdown-menu dropdown-menu-end shadow-sm">
          <li><a class="dropdown-item" href="{{ url_for('auth.change_password') }}"><i class="bi bi-key me-2"></i>Change password</a></li>
          <li><hr class="dropdown-divider"></li>
          <li><form method="post" action="{{ url_for('auth.logout') }}">
            <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">
            <button class="dropdown-item text-danger" type="submit"><i class="bi bi-box-arrow-right me-2"></i>Sign out</button>
          </form></li>
        </ul>
      </div>
    </header>

    <main class="content">
      <div class="page-head">
        <div>
          <h1>{{ self.title() }}</h1>
          <p>{% block subtitle %}{% endblock %}</p>
        </div>
        <div class="page-actions">{% block actions %}{% endblock %}</div>
      </div>
      {% include "_flashes.html" %}
      {% block content %}{% endblock %}
    </main>
  </div>
</div>
{% else %}
  {% block public %}<main class="container py-5">{% include "_flashes.html" %}{{ self.content() }}</main>{% endblock %}
{% endif %}

<div class="modal fade" id="confirmModal" tabindex="-1" aria-hidden="true">
  <div class="modal-dialog modal-dialog-centered"><div class="modal-content">
    <div class="modal-header"><h5 class="modal-title"><i class="bi bi-exclamation-triangle text-warning me-2"></i>Please confirm</h5>
      <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button></div>
    <div class="modal-body" id="confirmMessage"></div>
    <div class="modal-footer">
      <button type="button" class="btn btn-light" data-bs-dismiss="modal">Cancel</button>
      <button type="button" class="btn btn-primary" id="confirmOk">Confirm</button>
    </div>
  </div></div>
</div>
<script src="{{ url_for('static', filename='vendor/bootstrap.bundle.min.js') }}"></script>
{% block scripts %}{% endblock %}
<script src="{{ url_for('static', filename='js/script.js') }}"></script>
</body>
</html>
```


## `templates/_macros.html`

```html
{% macro field(f, col="col-md-6", help=None) %}
<div class="{{ col }}">
  {% if f.type == "BooleanField" %}
    <div class="form-check form-switch mt-4">
      {{ f(class="form-check-input", **kwargs) }} {{ f.label(class="form-check-label") }}
    </div>
  {% else %}
    {{ f.label(class="form-label") }}
    {% set css = ("form-select" if f.type == "SelectField" else "form-control") ~ (" is-invalid" if f.errors else "") %}
    {% if f.type == "PasswordField" %}
      {{ f(class=css, autocomplete="new-password", **kwargs) }}
    {% elif f.type == "DecimalField" %}
      {{ f(class=css, type="number", step="0.01", min="0", **kwargs) }}
    {% else %}
      {{ f(class=css, **kwargs) }}
    {% endif %}
    {% for error in f.errors %}<div class="invalid-feedback d-block">{{ error }}</div>{% endfor %}
  {% endif %}
  {% if help %}<div class="form-text">{{ help }}</div>{% endif %}
</div>
{% endmacro %}

{% macro badge(status) %}
{% set styles = {"active": "success", "inactive": "secondary", "pending": "warning",
                 "approved": "success", "rejected": "danger", "cancelled": "secondary",
                 "generated": "info", "paid": "success"} %}
<span class="badge rounded-pill badge-soft-{{ styles.get(status, 'secondary') }}">{{ status|title }}</span>
{% endmacro %}

{% macro empty(message, icon="inbox") %}
<div class="empty-state"><i class="bi bi-{{ icon }}"></i><p class="mb-0">{{ message }}</p></div>
{% endmacro %}

{% macro stat(label, value, icon, tone="primary", note=None, href=None) %}
<div class="card stat-card h-100">
  <div class="card-body d-flex align-items-center gap-3">
    <div class="stat-icon tone-{{ tone }}"><i class="bi bi-{{ icon }}"></i></div>
    <div class="min-w-0">
      <div class="stat-label">{{ label }}</div>
      <div class="stat-value">{{ value }}</div>
      {% if note %}<div class="stat-note">{{ note }}</div>{% endif %}
    </div>
    {% if href %}<a href="{{ href }}" class="stretched-link" aria-label="Open {{ label }}"></a>{% endif %}
  </div>
</div>
{% endmacro %}

{% macro pagination(page) %}
{% if page.total %}
<div class="card-footer d-flex flex-wrap justify-content-between align-items-center gap-2">
  <small class="text-secondary">Showing {{ page.first }}&ndash;{{ page.last }} of {{ page.total }}</small>
  {% if page.pages > 1 %}
  <ul class="pagination pagination-sm mb-0">
    {% for number in page.iter_pages() %}
      {% if number %}
        <li class="page-item {{ 'active' if number == page.page }}">
          <a class="page-link" href="{{ current_url(page=number) }}">{{ number }}</a></li>
      {% else %}<li class="page-item disabled"><span class="page-link">&hellip;</span></li>{% endif %}
    {% endfor %}
  </ul>
  {% endif %}
</div>
{% endif %}
{% endmacro %}

{% macro month_select(selected, name="month", any_label=None) %}
<select class="form-select" name="{{ name }}" aria-label="Month">
  {% if any_label %}<option value="">{{ any_label }}</option>{% endif %}
  {% for number in range(1, 13) %}
  <option value="{{ number }}" {{ 'selected' if number == selected }}>{{ month_names[number] }}</option>
  {% endfor %}
</select>
{% endmacro %}

{% macro year_select(selected, name="year") %}
<select class="form-select" name="{{ name }}" aria-label="Year">
  {% set latest = current_year() %}
  {% for y in range(latest, latest - 6, -1) %}
  <option value="{{ y }}" {{ 'selected' if y == selected }}>{{ y }}</option>
  {% endfor %}
</select>
{% endmacro %}

{% macro attendance_calendar(row) %}
{% set names = {"P": "Present", "A": "Absent", "H": "Half day", "L": "On leave", "O": "Off", "-": "Not marked", "": ""} %}
<div class="calendar-grid">
  {% for label in ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"] %}<div class="calendar-head">{{ label }}</div>{% endfor %}
  {% for _ in range(row.cells[0][0].weekday()) %}<div></div>{% endfor %}
  {% for day, code in row.cells %}
  <div class="calendar-day att-{{ code if code not in ['-', ''] else ('N' if code == '-' else 'E') }}">
    <strong>{{ day.day }}</strong><small>{{ names[code] }}</small>
  </div>
  {% endfor %}
</div>
{% endmacro %}

{% macro attendance_summary(row) %}
<div class="row g-3 mb-3">
  {% for label, value in [("Working days so far", row.working), ("Present", row.present), ("Half days", row.half),
                          ("Absent", row.absent), ("On leave", row.leave),
                          ("Attendance", (row.percentage ~ "%") if row.percentage is not none else "-")] %}
  <div class="col-6 col-md-4 col-xl-2"><div class="mini-stat"><span>{{ label }}</span><strong>{{ value }}</strong></div></div>
  {% endfor %}
</div>
{% endmacro %}

{% macro payroll_breakdown(payroll) %}
<div class="row g-3 mb-3">
  {% for label, value in [("Working days", payroll.working_days), ("Present", payroll.present_days|days),
      ("Absent", payroll.absent_days|days), ("Paid leave", payroll.paid_leave_days|days),
      ("Unpaid leave", payroll.unpaid_leave_days|days), ("Loss of pay days", payroll.lop_days|days)] %}
  <div class="col-6 col-md-4 col-xl-2"><div class="mini-stat"><span>{{ label }}</span><strong>{{ value }}</strong></div></div>
  {% endfor %}
</div>
<div class="row g-3">
  {% for title, items, total_label, total in [("Earnings", payroll.earnings, "Gross salary", payroll.gross_salary),
      ("Deductions", payroll.deductions, "Total deductions", payroll.total_deductions)] %}
  <div class="col-lg-6"><div class="card h-100">
    <div class="card-header">{{ title }}</div>
    <table class="table mb-0">
      <tbody>
        {% for item in items %}<tr><td>{{ item.label }}</td><td class="text-end">{{ item.amount|money }}</td></tr>
        {% else %}<tr><td colspan="2" class="text-secondary">No {{ title|lower }}</td></tr>{% endfor %}
      </tbody>
      <tfoot><tr class="table-light fw-semibold"><td>{{ total_label }}</td><td class="text-end">{{ total|money }}</td></tr></tfoot>
    </table>
  </div></div>
  {% endfor %}
</div>
<div class="net-banner mt-3"><span>Net salary</span><strong>{{ payroll.net_salary|money }}</strong></div>
{% endmacro %}
```


## `templates/_flashes.html`

```html
{% with messages = get_flashed_messages(with_categories=true) %}
  {% for category, message in messages %}
  <div class="alert alert-{{ category if category != 'message' else 'info' }} alert-dismissible fade show d-flex gap-2 {{ 'auto-dismiss' if category in ['success', 'info'] }}" role="alert">
    <i class="bi bi-{{ {'success': 'check-circle', 'danger': 'x-circle', 'warning': 'exclamation-triangle'}.get(category, 'info-circle') }}-fill"></i>
    <div>{{ message }}</div>
    <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
  </div>
  {% endfor %}
{% endwith %}
```


## `templates/login.html`

```html
{% extends "base.html" %}
{% block title %}{{ "Admin sign in" if role == "admin" else "Employee sign in" }}{% endblock %}
{% block public %}
<div class="login-page">
  <section class="login-hero">
    <div class="brand p-0"><span class="brand-mark"><i class="bi bi-wallet2"></i></span><span>PayrollPro<small>HR &amp; payroll suite</small></span></div>
    <div>
      <h1>People, attendance and payroll in one place.</h1>
      <ul>
        <li><i class="bi bi-check2-circle"></i>Employee records and attendance</li>
        <li><i class="bi bi-check2-circle"></i>Leave approval workflow</li>
        <li><i class="bi bi-check2-circle"></i>Automatic salary calculation and PDF payslips</li>
        <li><i class="bi bi-check2-circle"></i>Reports with CSV export</li>
      </ul>
    </div>
    <small>{{ company_name }}</small>
  </section>
  <section class="login-panel">
    <div class="login-box">
      <ul class="nav nav-pills nav-fill login-tabs mb-4">
        <li class="nav-item"><a class="nav-link {{ 'active' if role == 'admin' }}" href="{{ url_for('auth.admin_login') }}"><i class="bi bi-shield-lock me-1"></i>Admin</a></li>
        <li class="nav-item"><a class="nav-link {{ 'active' if role == 'employee' }}" href="{{ url_for('auth.employee_login') }}"><i class="bi bi-person-badge me-1"></i>Employee</a></li>
      </ul>
      <h2>Sign in</h2>
      <p class="text-secondary">{{ "Manage your organisation." if role == "admin" else "View your attendance, leave and payslips." }}</p>
      {% include "_flashes.html" %}
      <form method="post" novalidate>
        {{ form.hidden_tag() }}
        <label class="form-label" for="identifier">{{ "Username" if role == "admin" else "Email or employee ID" }}</label>
        <div class="input-group mb-3"><span class="input-group-text"><i class="bi bi-person"></i></span>
          {{ form.identifier(class="form-control", autofocus=true, required=true, autocomplete="username") }}</div>
        <label class="form-label" for="password">Password</label>
        <div class="input-group mb-4"><span class="input-group-text"><i class="bi bi-lock"></i></span>
          {{ form.password(class="form-control", required=true, autocomplete="current-password") }}
          <button class="btn btn-outline-secondary" type="button" data-toggle-password="password" aria-label="Show password"><i class="bi bi-eye"></i></button></div>
        <button class="btn btn-primary btn-lg w-100" type="submit">Sign in <i class="bi bi-arrow-right ms-1"></i></button>
      </form>
    </div>
  </section>
</div>
{% endblock %}
```


## `templates/auth/change_password.html`

```html
{% extends "base.html" %}
{% from "_macros.html" import field %}
{% block title %}Change password{% endblock %}
{% block subtitle %}Use at least 8 characters with a letter and a number.{% endblock %}
{% block content %}
<div class="card narrow"><div class="card-body">
  <form method="post" class="row g-3" novalidate>
    {{ form.hidden_tag() }}
    {{ field(form.current_password, "col-12") }}
    {{ field(form.new_password, "col-12") }}
    {{ field(form.confirm_password, "col-12") }}
    <div class="col-12"><button class="btn btn-primary" type="submit"><i class="bi bi-check-lg me-1"></i>Update password</button></div>
  </form>
</div></div>
{% endblock %}
```


## `templates/dashboard.html`

```html
{% extends "base.html" %}
{% from "_macros.html" import stat, empty %}
{% block title %}Dashboard{% endblock %}
{% block subtitle %}Overview of your workforce and payroll.{% endblock %}
{% block actions %}
<a class="btn btn-outline-primary" href="{{ url_for('attendance.mark') }}"><i class="bi bi-calendar-check me-1"></i>Mark attendance</a>
<a class="btn btn-primary" href="{{ url_for('employees.add_employee') }}"><i class="bi bi-person-plus me-1"></i>Add employee</a>
{% endblock %}
{% block content %}
<div class="row g-3 mb-3">
  <div class="col-sm-6 col-xl-3">{{ stat("Total employees", totals.employees, "people", "primary", href=url_for('employees.list_employees')) }}</div>
  <div class="col-sm-6 col-xl-3">{{ stat("Active employees", totals.active, "person-check", "success", href=url_for('employees.list_employees', status='active')) }}</div>
  <div class="col-sm-6 col-xl-3">{{ stat("Monthly payroll", payroll_total|money, "currency-rupee", "info", payroll_label, url_for('payroll.list_payrolls')) }}</div>
  <div class="col-sm-6 col-xl-3">{{ stat("Pending leave requests", totals.pending, "hourglass-split", "warning", href=url_for('leaves.list_leaves')) }}</div>
</div>

<div class="row g-3 mb-3">
  <div class="col-xl-8"><div class="card h-100">
    <div class="card-header">Monthly net payroll (last 6 months)</div>
    <div class="card-body"><div class="chart-box"><canvas data-chart="bar" data-source="payroll-data" data-label="Net payroll" data-money="1"></canvas></div></div>
  </div></div>
  <div class="col-xl-4"><div class="card h-100">
    <div class="card-header">Attendance &middot; {{ attendance_day|nice_date }}</div>
    <div class="card-body">
      {% if expected %}
      <div class="chart-box chart-small"><canvas data-chart="doughnut" data-source="attendance-data" data-colors="#16a34a,#f59e0b,#dc2626,#2563eb,#cbd5e1"></canvas></div>
      <div class="d-flex flex-wrap justify-content-center gap-3 mt-3 small">
        {% for label, value in stats.items() %}<span>{{ label }}: <strong>{{ value }}</strong></span>{% endfor %}
      </div>
      {% else %}{{ empty("No active employees to track yet.", "calendar-x") }}{% endif %}
    </div>
  </div></div>
</div>

<div class="row g-3">
  <div class="col-xl-4"><div class="card h-100">
    <div class="card-header">Employees by department</div>
    <div class="card-body">
      {% if department_chart["labels"] %}<div class="chart-box"><canvas data-chart="hbar" data-source="department-data" data-label="Employees"></canvas></div>
      {% else %}{{ empty("Add employees to see this chart.", "diagram-3") }}{% endif %}
    </div>
  </div></div>
  <div class="col-xl-4"><div class="card h-100">
    <div class="card-header d-flex justify-content-between">Pending leave <a href="{{ url_for('leaves.list_leaves') }}">View all</a></div>
    <ul class="list-group list-group-flush">
      {% for leave in pending_leaves %}
      <li class="list-group-item">
        <div class="fw-semibold">{{ leave.employee.name }}</div>
        <small class="text-secondary">{{ leave.type_label }} &middot; {{ leave.start_date|nice_date }} to {{ leave.end_date|nice_date }} ({{ leave.days }} day(s))</small>
      </li>
      {% endfor %}
    </ul>
    {% if not pending_leaves %}{{ empty("Nothing waiting for approval.", "check2-all") }}{% endif %}
  </div></div>
  <div class="col-xl-4"><div class="card h-100">
    <div class="card-header">Recent activity</div>
    <ul class="list-group list-group-flush activity">
      {% for item in activities %}
      <li class="list-group-item d-flex gap-3">
        <i class="bi bi-{{ {'employee': 'person', 'leave': 'envelope-paper', 'payroll': 'cash', 'attendance': 'calendar-check'}.get(item.category, 'dot') }}"></i>
        <div><div>{{ item.description }}</div><small class="text-secondary">{{ item.created_at.strftime("%d %b, %H:%M") }}</small></div>
      </li>
      {% endfor %}
    </ul>
    {% if not activities %}{{ empty("No activity yet.", "clock-history") }}{% endif %}
  </div></div>
</div>

<script type="application/json" id="payroll-data">{{ payroll_chart|tojson }}</script>
<script type="application/json" id="attendance-data">{{ attendance_chart|tojson }}</script>
<script type="application/json" id="department-data">{{ department_chart|tojson }}</script>
{% endblock %}
{% block scripts %}<script src="{{ url_for('static', filename='vendor/chart.umd.min.js') }}"></script>{% endblock %}
```


## `templates/errors/error.html`

```html
{% extends "base.html" %}
{% block title %}{{ title }}{% endblock %}
{% block content %}
<div class="card error-card mx-auto"><div class="card-body text-center py-5">
  <div class="error-code">{{ code }}</div>
  <h2 class="h4">{{ title }}</h2>
  <p class="text-secondary">{{ message }}</p>
  <a class="btn btn-primary" href="{{ url_for('index') }}"><i class="bi bi-house me-1"></i>Go to home</a>
</div></div>
{% endblock %}
```


---

# Phase 3: Employee management and attendance


## `routes/employees.py`

```python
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
```


## `routes/attendance.py`

```python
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
```


## `services/__init__.py`

*(empty file)*


## `services/attendance_service.py`

```python
"""Attendance recording and monthly statistics."""
from datetime import date

from extensions import db
from models import Attendance, Employee, LeaveRequest
from services.payroll_service import locked_employee_ids
from utils import date_range, is_working_day, month_bounds

STATUSES = ("present", "absent", "half_day")


def approved_leave_ids_on(day):
    return set(db.session.scalars(db.select(LeaveRequest.employee_id).where(
        LeaveRequest.status == "approved",
        LeaveRequest.start_date <= day, LeaveRequest.end_date >= day)))


def active_employees_on(day):
    return db.session.scalars(
        db.select(Employee).where(Employee.status == "active", Employee.joining_date <= day)
        .order_by(Employee.name)).all()


def records_on(day):
    return {r.employee_id: r for r in db.session.scalars(
        db.select(Attendance).filter_by(date=day))}


def check_markable_date(day):
    """Return an error message, or None when attendance may be recorded."""
    if day > date.today():
        return "Attendance cannot be marked for a future date."
    if not is_working_day(day):
        return "This date is a weekly off or holiday."
    return None


def save_attendance(day, choices):
    """Create, update or clear one record per employee for a date.

    choices: {employee_id: status or ""}. Returns (changed, skipped_locked).
    There is never more than one record per employee and date.
    """
    error = check_markable_date(day)
    if error:
        raise ValueError(error)
    employees = {e.id: e for e in active_employees_on(day)}
    locked = locked_employee_ids(day.year, day.month)
    existing = records_on(day)
    changed = skipped = 0
    for employee_id, status in choices.items():
        if employee_id not in employees or status not in STATUSES + ("",):
            continue
        record = existing.get(employee_id)
        current = record.status if record else ""
        if status == current:
            continue
        if employee_id in locked:
            skipped += 1
            continue
        if not status:
            db.session.delete(record)
        elif record:
            record.status = status
        else:
            db.session.add(Attendance(employee_id=employee_id, date=day, status=status))
        changed += 1
    return changed, skipped


def fill_unmarked_as_present(year, month):
    """Mark every unmarked working day (up to today) present, except leave days."""
    start, end = month_bounds(year, month)
    created = 0
    for day in date_range(start, min(end, date.today())):
        if not is_working_day(day):
            continue
        on_leave = approved_leave_ids_on(day)
        marked = records_on(day)
        choices = {e.id: "present" for e in active_employees_on(day)
                   if e.id not in marked and e.id not in on_leave}
        created += save_attendance(day, choices)[0]
    return created


def monthly_sheet(employees, year, month):
    """Day-by-day grid and totals for the given employees."""
    start, end = month_bounds(year, month)
    days = list(date_range(start, end))
    ids = [e.id for e in employees]
    records = {}
    for r in db.session.scalars(db.select(Attendance).where(
            Attendance.employee_id.in_(ids), Attendance.date.between(start, end))):
        records[(r.employee_id, r.date)] = r.status
    leaves = db.session.scalars(db.select(LeaveRequest).where(
        LeaveRequest.employee_id.in_(ids), LeaveRequest.status == "approved",
        LeaveRequest.start_date <= end, LeaveRequest.end_date >= start)).all()
    leave_days = {(l.employee_id, d) for l in leaves
                  for d in date_range(l.start_date, l.end_date)}
    today = date.today()

    rows = []
    for employee in employees:
        row = {"employee": employee, "cells": [], "present": 0, "absent": 0,
               "half": 0, "leave": 0, "working": 0}
        for day in days:
            status = records.get((employee.id, day))
            if not is_working_day(day):
                code = "O"
            elif day < employee.joining_date or day > today:
                code = ""
            else:
                if status == "present":
                    code = "P"
                    row["present"] += 1
                elif status == "half_day":
                    code = "H"
                    row["half"] += 1
                elif (employee.id, day) in leave_days:
                    code = "L"
                    row["leave"] += 1
                elif status == "absent":
                    code = "A"
                    row["absent"] += 1
                else:
                    code = "-"
                # Today does not count against anyone until it is marked.
                if not (day == today and code == "-"):
                    row["working"] += 1
            row["cells"].append((day, code))
        attended = row["present"] + 0.5 * row["half"]
        row["attended"] = attended
        row["percentage"] = round(attended / row["working"] * 100, 1) if row["working"] else None
        rows.append(row)
    return days, rows
```


## `templates/employees/form.html`

```html
{% extends "base.html" %}
{% from "_macros.html" import field %}
{% block title %}{{ "Edit employee" if employee else "Add employee" }}{% endblock %}
{% block subtitle %}{{ employee.employee_code ~ " · " ~ employee.name if employee else "The employee ID is generated automatically." }}{% endblock %}
{% block content %}
<div class="card"><div class="card-body">
  <form method="post" class="row g-3" novalidate>
    {{ form.hidden_tag() }}
    <div class="col-12 section-title">Personal details</div>
    {{ field(form.name, "col-md-4") }}
    {{ field(form.email, "col-md-4") }}
    {{ field(form.phone, "col-md-4", placeholder="9876543210") }}
    <div class="col-12 section-title">Employment</div>
    {{ field(form.department, "col-md-4") }}
    {{ field(form.designation, "col-md-4") }}
    {{ field(form.joining_date, "col-md-4") }}
    {{ field(form.basic_salary, "col-md-4") }}
    {{ field(form.status, "col-md-4") }}
    {{ field(form.password, "col-md-4", help="Leave blank to keep the current password." if employee else "At least 8 characters with a letter and a number.") }}
    <div class="col-12 d-flex gap-2">
      <button class="btn btn-primary" type="submit"><i class="bi bi-check-lg me-1"></i>Save employee</button>
      <a class="btn btn-light" href="{{ url_for('employees.view_employee', employee_id=employee.id) if employee else url_for('employees.list_employees') }}">Cancel</a>
    </div>
  </form>
</div></div>
{% endblock %}
```


## `templates/employees/list.html`

```html
{% extends "base.html" %}
{% from "_macros.html" import badge, empty, pagination %}
{% block title %}Employees{% endblock %}
{% block subtitle %}Search, filter and manage employee records.{% endblock %}
{% block actions %}<a class="btn btn-primary" href="{{ url_for('employees.add_employee') }}"><i class="bi bi-person-plus me-1"></i>Add employee</a>{% endblock %}
{% block content %}
<div class="card">
  <div class="card-body border-bottom">
    <form class="row g-2" method="get">
      <div class="col-lg-5"><div class="input-group"><span class="input-group-text"><i class="bi bi-search"></i></span>
        <input class="form-control" name="q" value="{{ q }}" placeholder="Name, ID, email, phone or designation"></div></div>
      <div class="col-sm-6 col-lg-3"><select class="form-select" name="department" aria-label="Department">
        <option value="">All departments</option>
        {% for d in departments %}<option {{ 'selected' if d == department }}>{{ d }}</option>{% endfor %}</select></div>
      <div class="col-sm-6 col-lg-2"><select class="form-select" name="status" aria-label="Status">
        <option value="">Any status</option>
        <option value="active" {{ 'selected' if status == 'active' }}>Active</option>
        <option value="inactive" {{ 'selected' if status == 'inactive' }}>Inactive</option></select></div>
      <div class="col-lg-2 d-flex gap-2"><button class="btn btn-primary flex-fill" type="submit">Filter</button>
        <a class="btn btn-light" href="{{ url_for('employees.list_employees') }}">Reset</a></div>
    </form>
  </div>
  {% if page.items %}
  <div class="table-responsive">
    <table class="table table-hover align-middle mb-0 sortable">
      <thead><tr><th>ID</th><th>Employee</th><th>Department</th><th>Joined</th><th class="text-end">Basic salary</th><th>Status</th><th class="text-end no-sort">Actions</th></tr></thead>
      <tbody>
      {% for e in page.items %}
        <tr>
          <td class="text-nowrap fw-semibold">{{ e.employee_code }}</td>
          <td data-value="{{ e.name }}"><div class="d-flex align-items-center gap-2"><span class="avatar">{{ e.name[0]|upper }}</span>
            <div><a href="{{ url_for('employees.view_employee', employee_id=e.id) }}" class="fw-semibold">{{ e.name }}</a><small class="d-block text-secondary">{{ e.email }}</small></div></div></td>
          <td>{{ e.department }}<small class="d-block text-secondary">{{ e.designation }}</small></td>
          <td class="text-nowrap" data-value="{{ e.joining_date.isoformat() }}">{{ e.joining_date|nice_date }}</td>
          <td class="text-end text-nowrap" data-value="{{ e.basic_salary }}">{{ e.basic_salary|money }}</td>
          <td>{{ badge(e.status) }}</td>
          <td class="text-end text-nowrap">
            <a class="btn btn-sm btn-light" href="{{ url_for('employees.view_employee', employee_id=e.id) }}" title="View"><i class="bi bi-eye"></i></a>
            <a class="btn btn-sm btn-light" href="{{ url_for('employees.edit_employee', employee_id=e.id) }}" title="Edit"><i class="bi bi-pencil"></i></a>
            <form method="post" class="d-inline" action="{{ url_for('employees.delete_employee', employee_id=e.id) }}"
                  data-confirm="Delete {{ e.name }} ({{ e.employee_code }})? Attendance, leave and payroll history will be permanently removed. To keep history, set the status to Inactive instead.">
              {{ delete_form.hidden_tag() }}
              <button class="btn btn-sm btn-light text-danger" type="submit" title="Delete"><i class="bi bi-trash"></i></button>
            </form>
          </td>
        </tr>
      {% endfor %}
      </tbody>
    </table>
  </div>
  {{ pagination(page) }}
  {% else %}{{ empty("No employees match. Adjust the filters or add an employee.", "people") }}{% endif %}
</div>
{% endblock %}
```


## `templates/employees/profile.html`

```html
{% extends "base.html" %}
{% from "_macros.html" import badge, empty, month_select, year_select, attendance_calendar, attendance_summary %}
{% block title %}Employee profile{% endblock %}
{% block subtitle %}{{ employee.employee_code }}{% endblock %}
{% block actions %}
<a class="btn btn-light" href="{{ url_for('employees.list_employees') }}"><i class="bi bi-arrow-left me-1"></i>Back</a>
<a class="btn btn-primary" href="{{ url_for('employees.edit_employee', employee_id=employee.id) }}"><i class="bi bi-pencil me-1"></i>Edit</a>
<form method="post" action="{{ url_for('employees.delete_employee', employee_id=employee.id) }}"
      data-confirm="Delete {{ employee.name }}? Attendance, leave and payroll history will be permanently removed.">
  {{ delete_form.hidden_tag() }}<button class="btn btn-outline-danger" type="submit"><i class="bi bi-trash me-1"></i>Delete</button>
</form>
{% endblock %}
{% block content %}
<div class="card mb-3"><div class="card-body d-flex flex-wrap gap-4 align-items-center">
  <span class="avatar avatar-lg">{{ employee.name[0]|upper }}</span>
  <div><h2 class="h4 mb-1">{{ employee.name }} {{ badge(employee.status) }}</h2>
    <div class="text-secondary">{{ employee.designation }} &middot; {{ employee.department }}</div></div>
  <dl class="details ms-lg-auto">
    <div><dt>Email</dt><dd>{{ employee.email }}</dd></div>
    <div><dt>Phone</dt><dd>{{ employee.phone }}</dd></div>
    <div><dt>Joined</dt><dd>{{ employee.joining_date|nice_date }}</dd></div>
    <div><dt>Basic salary</dt><dd>{{ employee.basic_salary|money }}</dd></div>
  </dl>
</div></div>

<div class="card mb-3">
  <div class="card-header d-flex flex-wrap justify-content-between gap-2 align-items-center">Attendance
    <form method="get" class="d-flex gap-2">{{ month_select(month) }}{{ year_select(year) }}<button class="btn btn-outline-primary" type="submit">Show</button></form>
  </div>
  <div class="card-body">{{ attendance_summary(attendance) }}{{ attendance_calendar(attendance) }}</div>
</div>

<div class="row g-3">
  <div class="col-xl-6"><div class="card h-100"><div class="card-header">Salary history</div>
    {% if payrolls %}<div class="table-responsive"><table class="table table-hover mb-0">
      <thead><tr><th>Month</th><th class="text-end">Net salary</th><th>Status</th><th></th></tr></thead><tbody>
      {% for p in payrolls %}<tr><td>{{ month_names[p.month] }} {{ p.year }}</td><td class="text-end">{{ p.net_salary|money }}</td><td>{{ badge(p.status) }}</td>
        <td class="text-end"><a href="{{ url_for('payroll.view_payroll', payroll_id=p.id) }}">Open</a></td></tr>{% endfor %}
    </tbody></table></div>{% else %}{{ empty("No payroll generated yet.", "cash-stack") }}{% endif %}
  </div></div>
  <div class="col-xl-6"><div class="card h-100"><div class="card-header">Recent leave</div>
    {% if leaves %}<div class="table-responsive"><table class="table mb-0">
      <thead><tr><th>Type</th><th>Dates</th><th>Days</th><th>Status</th></tr></thead><tbody>
      {% for l in leaves %}<tr><td>{{ l.type_label }}</td><td>{{ l.start_date|nice_date }} &ndash; {{ l.end_date|nice_date }}</td><td>{{ l.days }}</td><td>{{ badge(l.status) }}</td></tr>{% endfor %}
    </tbody></table></div>{% else %}{{ empty("No leave requests.", "envelope-open") }}{% endif %}
  </div></div>
</div>
{% endblock %}
```


## `templates/attendance/mark.html`

```html
{% extends "base.html" %}
{% from "_macros.html" import empty %}
{% block title %}Mark attendance{% endblock %}
{% block subtitle %}One record per employee per day. Saving again updates the existing record.{% endblock %}
{% block actions %}<a class="btn btn-outline-primary" href="{{ url_for('attendance.monthly', month=day.month, year=day.year) }}"><i class="bi bi-calendar3 me-1"></i>Monthly view</a>{% endblock %}
{% block content %}
<div class="card mb-3"><div class="card-body">
  <form method="get" class="row g-2 align-items-end">
    <div class="col-sm-5 col-lg-3"><label class="form-label" for="date">Date</label>
      <input class="form-control" type="date" id="date" name="date" value="{{ day.isoformat() }}" max="{{ today.isoformat() }}"></div>
    <div class="col-auto"><button class="btn btn-outline-primary" type="submit">Load</button></div>
    <div class="col text-sm-end fw-semibold">{{ day.strftime("%A, %d %B %Y") }}</div>
  </form>
</div></div>

{% if error %}<div class="alert alert-warning"><i class="bi bi-info-circle me-2"></i>{{ error }}</div>
{% elif not employees %}<div class="card">{{ empty("No active employees had joined by this date.", "people") }}</div>
{% else %}
<div class="card">
  <div class="card-header d-flex flex-wrap gap-2 justify-content-between align-items-center">
    <input class="form-control search-small" type="search" placeholder="Search this list" data-table-filter="#attendance-table" aria-label="Search">
    <div class="d-flex gap-2">
      <button class="btn btn-sm btn-outline-success" type="button" data-mark-all="present">All present</button>
      <button class="btn btn-sm btn-outline-secondary" type="button" data-mark-all="">Clear all</button>
    </div>
  </div>
  <form method="post">
    {{ form.hidden_tag() }}
    <div class="table-responsive"><table class="table table-hover align-middle mb-0" id="attendance-table">
      <thead><tr><th>Employee</th><th>Department</th><th>Status</th></tr></thead>
      <tbody>
      {% for e in employees %}
        {% set current = records[e.id].status if e.id in records else "" %}
        <tr>
          <td><span class="fw-semibold">{{ e.name }}</span><small class="d-block text-secondary">{{ e.employee_code }}
            {% if e.id in on_leave %}<span class="badge badge-soft-info">On approved leave</span>{% endif %}
            {% if e.id in locked %}<span class="badge badge-soft-secondary"><i class="bi bi-lock"></i> Payroll generated</span>{% endif %}</small></td>
          <td>{{ e.department }}</td>
          <td><div class="btn-group btn-group-sm att-choice" role="group">
            {% for value, label, tone in [("present", "Present", "success"), ("half_day", "Half day", "warning"), ("absent", "Absent", "danger"), ("", "Not marked", "secondary")] %}
              <input type="radio" class="btn-check" name="status_{{ e.id }}" id="s{{ e.id }}_{{ value }}" value="{{ value }}"
                     {{ 'checked' if current == value }} {{ 'disabled' if e.id in locked }}>
              <label class="btn btn-outline-{{ tone }}" for="s{{ e.id }}_{{ value }}">{{ label }}</label>
            {% endfor %}
          </div></td>
        </tr>
      {% endfor %}
      </tbody>
    </table></div>
    <div class="card-footer text-end"><button class="btn btn-primary" type="submit"><i class="bi bi-save me-1"></i>Save attendance</button></div>
  </form>
</div>
{% endif %}
{% endblock %}
```


## `templates/attendance/monthly.html`

```html
{% extends "base.html" %}
{% from "_macros.html" import empty, month_select, year_select %}
{% block title %}Monthly attendance{% endblock %}
{% block subtitle %}{{ month_names[month] }} {{ year }}. Percentage = (present + half days &times; 0.5) &divide; working days so far.{% endblock %}
{% block actions %}
<form method="post" action="{{ url_for('attendance.fill_month', month=month, year=year) }}"
      data-confirm="Mark every unmarked working day of {{ month_names[month] }} {{ year }} (up to today) as Present for all active employees? Approved leave days are skipped.">
  {{ form.hidden_tag() }}<button class="btn btn-outline-success" type="submit"><i class="bi bi-check2-all me-1"></i>Fill unmarked as present</button>
</form>
<a class="btn btn-primary" href="{{ url_for('reports.show', kind='attendance', month=month, year=year, department=department, q=q, export='csv') }}"><i class="bi bi-download me-1"></i>CSV</a>
{% endblock %}
{% block content %}
<div class="card">
  <div class="card-body border-bottom">
    <form class="row g-2" method="get">
      <div class="col-6 col-lg-2">{{ month_select(month) }}</div>
      <div class="col-6 col-lg-2">{{ year_select(year) }}</div>
      <div class="col-sm-6 col-lg-3"><select class="form-select" name="department" aria-label="Department"><option value="">All departments</option>
        {% for d in departments %}<option {{ 'selected' if d == department }}>{{ d }}</option>{% endfor %}</select></div>
      <div class="col-sm-6 col-lg-3"><input class="form-control" name="q" value="{{ q }}" placeholder="Name or ID"></div>
      <div class="col-lg-2"><button class="btn btn-primary w-100" type="submit">Show</button></div>
    </form>
    <div class="legend mt-3"><span class="att-P">P</span> Present <span class="att-H">H</span> Half day <span class="att-A">A</span> Absent
      <span class="att-L">L</span> Leave <span class="att-O">O</span> Off <span class="att-N">-</span> Not marked</div>
  </div>
  {% if rows %}
  <div class="table-responsive"><table class="table table-sm align-middle mb-0 att-sheet sortable">
    <thead><tr><th class="sticky-col">Employee</th>
      <th class="text-end" title="Attendance percentage">%</th><th class="text-center" title="Present">P</th><th class="text-center" title="Half days">H</th><th class="text-center" title="Absent">A</th><th class="text-center total-end" title="Leave">L</th>
      {% for d in days %}<th class="text-center no-sort">{{ d.day }}</th>{% endfor %}</tr></thead>
    <tbody>
    {% for r in rows %}
      <tr><td class="sticky-col" data-value="{{ r.employee.name }}"><a href="{{ url_for('employees.view_employee', employee_id=r.employee.id, month=month, year=year) }}">{{ r.employee.name }}</a></td>
        <td class="text-end fw-semibold" data-value="{{ r.percentage if r.percentage is not none else -1 }}">{{ r.percentage ~ "%" if r.percentage is not none else "-" }}</td>
        <td class="text-center">{{ r.present }}</td><td class="text-center">{{ r.half }}</td><td class="text-center">{{ r.absent }}</td><td class="text-center total-end">{{ r.leave }}</td>
        {% for day, code in r.cells %}<td class="text-center"><a class="att-cell att-{{ 'N' if code == '-' else (code or 'E') }}" {% if code and code != 'O' %}href="{{ url_for('attendance.mark', date=day.isoformat()) }}"{% endif %} title="{{ day|nice_date }}">{{ code }}</a></td>{% endfor %}</tr>
    {% endfor %}
    </tbody>
  </table></div>
  {% else %}{{ empty("No employees to show for this month.", "calendar-x") }}{% endif %}
</div>
{% endblock %}
```


---

# Phase 4: Leave management


## `routes/leaves.py`

```python
"""Leave approval (admin only). Employees apply from the employee portal."""
from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user

from extensions import db
from forms import LeaveReviewForm
from models import Employee, LeaveRequest
from services.leave_service import LeaveError, review_leave
from utils import admin_required

leaves_bp = Blueprint("leaves", __name__, url_prefix="/admin/leaves")

TABS = ("pending", "approved", "rejected", "cancelled", "all")


@leaves_bp.route("/")
@admin_required
def list_leaves():
    status = request.args.get("status", "pending")
    if status not in TABS:
        status = "pending"
    search = request.args.get("q", "").strip()
    query = db.select(LeaveRequest).join(Employee)
    if status != "all":
        query = query.where(LeaveRequest.status == status)
    if search:
        query = query.where(db.or_(
            Employee.name.icontains(search, autoescape=True),
            Employee.employee_code.icontains(search, autoescape=True)))
    page = db.paginate(query.order_by(LeaveRequest.applied_at.desc()),
                       per_page=current_app.config["ITEMS_PER_PAGE"], error_out=False)
    return render_template("leaves/list.html", page=page, status=status, q=search,
                           tabs=TABS, form=LeaveReviewForm())


@leaves_bp.route("/<int:leave_id>/review", methods=["POST"])
@admin_required
def review(leave_id):
    leave = db.get_or_404(LeaveRequest, leave_id)
    form = LeaveReviewForm()
    if form.validate_on_submit():
        try:
            review_leave(leave, form.action.data == "approve",
                         current_user._get_current_object(), form.admin_remarks.data)
        except LeaveError as error:
            flash(str(error), "danger")
        else:
            flash(f"Leave request {leave.status}.", "success")
    else:
        flash("The review could not be submitted. Remarks are limited to 300 characters.", "danger")
    return redirect(url_for("leaves.list_leaves"))
```


## `services/leave_service.py`

```python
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
```


## `templates/leaves/list.html`

```html
{% extends "base.html" %}
{% from "_macros.html" import badge, empty, pagination %}
{% block title %}Leave requests{% endblock %}
{% block subtitle %}Approve or reject requests and review the full history.{% endblock %}
{% block content %}
<div class="card">
  <div class="card-header d-flex flex-wrap justify-content-between gap-2">
    <ul class="nav nav-pills">
      {% for tab in tabs %}<li class="nav-item"><a class="nav-link py-1 {{ 'active' if tab == status }}" href="{{ url_for('leaves.list_leaves', status=tab) }}">{{ tab|title }}</a></li>{% endfor %}
    </ul>
    <form method="get" class="d-flex gap-2"><input type="hidden" name="status" value="{{ status }}">
      <input class="form-control" name="q" value="{{ q }}" placeholder="Name or ID"><button class="btn btn-outline-primary" type="submit">Search</button></form>
  </div>
  {% if page.items %}
  <div class="table-responsive"><table class="table table-hover align-middle mb-0 sortable">
    <thead><tr><th>Employee</th><th>Leave</th><th>Dates</th><th>Days</th><th class="no-sort">Reason</th><th>Status</th><th class="no-sort">Decision</th></tr></thead>
    <tbody>
    {% for l in page.items %}
      <tr>
        <td data-value="{{ l.employee.name }}"><a href="{{ url_for('employees.view_employee', employee_id=l.employee_id) }}">{{ l.employee.name }}</a><small class="d-block text-secondary">{{ l.employee.employee_code }}</small></td>
        <td>{{ l.type_label }}<small class="d-block text-secondary">Applied {{ l.applied_at|nice_date }}</small></td>
        <td class="text-nowrap" data-value="{{ l.start_date.isoformat() }}">{{ l.start_date|nice_date }}<br>{{ l.end_date|nice_date }}</td>
        <td>{{ l.days }}</td>
        <td class="reason">{{ l.reason }}</td>
        <td>{{ badge(l.status) }}</td>
        <td>
          {% if l.status == "pending" %}
          <form method="post" action="{{ url_for('leaves.review', leave_id=l.id) }}" class="review-form">
            {{ form.csrf_token }}
            <input class="form-control form-control-sm" name="admin_remarks" maxlength="300" placeholder="Remarks (optional)">
            <div class="d-flex gap-1">
              <button class="btn btn-sm btn-success" name="action" value="approve" type="submit"><i class="bi bi-check-lg"></i> Approve</button>
              <button class="btn btn-sm btn-outline-danger" name="action" value="reject" type="submit"><i class="bi bi-x-lg"></i> Reject</button>
            </div>
          </form>
          {% else %}
          <small class="text-secondary">{% if l.reviewed_at %}{{ l.reviewed_by.full_name if l.reviewed_by else "Admin" }}, {{ l.reviewed_at|nice_date }}{% else %}&ndash;{% endif %}
            {% if l.admin_remarks %}<br>&ldquo;{{ l.admin_remarks }}&rdquo;{% endif %}</small>
          {% endif %}
        </td>
      </tr>
    {% endfor %}
    </tbody>
  </table></div>
  {{ pagination(page) }}
  {% else %}{{ empty("No " ~ ("" if status == "all" else status ~ " ") ~ "leave requests.", "envelope-open") }}{% endif %}
</div>
{% endblock %}
```


---

# Phase 5: Payroll calculation and salary slips


## `services/salary_calculator.py`

```python
"""Pure salary arithmetic (no database or Flask code, so it is easy to test).

Rules (see README "Payroll assumptions"):
  * Gross salary      = basic + allowances + bonus
  * Loss of pay (LOP) = (basic + allowances) x LOP days / working days
  * Percentage deductions (e.g. PF) use the basic salary actually earned.
  * Fixed deductions are waived when the whole month is loss of pay.
  * Net salary        = gross salary - total deductions (never negative)
Every line is rounded to 2 decimals; totals are sums of the rounded lines.
"""
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal

ZERO = Decimal("0.00")
HUNDRED = Decimal("100")


class PayrollError(Exception):
    """A business rule prevents the payroll from being calculated."""


def money(value):
    return Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


@dataclass
class AttendanceSummary:
    """How each working day of one month was spent. Half days count as 0.5."""

    working_days: int = 0
    present_days: float = 0.0
    absent_days: float = 0.0
    half_days: int = 0
    paid_leave_days: float = 0.0
    unpaid_leave_days: float = 0.0
    not_employed_days: float = 0.0  # working days before the joining date
    unmarked_days: float = 0.0
    unmarked_policy: str = "block"

    @property
    def lop_days(self):
        total = self.absent_days + self.unpaid_leave_days + self.not_employed_days
        if self.unmarked_policy == "unpaid":
            total += self.unmarked_days
        return total


def summarise_attendance(working_days, joining_date, attendance, leaves, unmarked_policy="block"):
    """Classify each working day.

    working_days: list of dates
    attendance:   {date: "present" | "absent" | "half_day"}
    leaves:       iterable of (start_date, end_date, is_paid) for APPROVED leave

    Priority: worked time recorded in attendance, then approved leave, then
    the absent mark.
    """
    leaves = list(leaves)
    summary = AttendanceSummary(working_days=len(working_days), unmarked_policy=unmarked_policy)
    for day in working_days:
        if day < joining_date:
            summary.not_employed_days += 1
            continue
        status = attendance.get(day)
        leave_paid = next((paid for start, end, paid in leaves if start <= day <= end), None)

        if status == "present":
            summary.present_days += 1
        elif status == "half_day":
            summary.half_days += 1
            summary.present_days += 0.5
            if leave_paid is None:
                summary.absent_days += 0.5
            elif leave_paid:
                summary.paid_leave_days += 0.5
            else:
                summary.unpaid_leave_days += 0.5
        elif leave_paid is not None:
            if leave_paid:
                summary.paid_leave_days += 1
            else:
                summary.unpaid_leave_days += 1
        elif status == "absent":
            summary.absent_days += 1
        else:
            summary.unmarked_days += 1
    return summary


@dataclass
class SalaryLine:
    kind: str
    code: str
    label: str
    amount: Decimal


@dataclass
class SalaryResult:
    lines: list = field(default_factory=list)

    def _total(self, kind):
        return sum((line.amount for line in self.lines if line.kind == kind), ZERO)

    @property
    def gross_salary(self):
        return self._total("earning")

    @property
    def total_deductions(self):
        return self._total("deduction")

    @property
    def net_salary(self):
        return self.gross_salary - self.total_deductions

    def amount_of(self, code):
        return sum((line.amount for line in self.lines if line.code == code), ZERO)


def component_amount(rule, base):
    """Amount for one configurable rule (percent of base, or fixed)."""
    if rule.calc_method == "percent":
        amount = money(base * Decimal(str(rule.value)) / HUNDRED)
    else:
        amount = money(rule.value)
    if rule.max_amount is not None:
        amount = min(amount, money(rule.max_amount))
    return amount


def _line_label(rule):
    if rule.calc_method == "percent":
        return f"{rule.label} ({Decimal(str(rule.value)):f}% of basic)".replace(".00%", "%")
    return rule.label


def calculate_salary(basic_salary, rules, summary, bonus=ZERO, other_deduction=ZERO):
    """Return a SalaryResult for one employee and month.

    rules: objects with code, label, kind, calc_method, value, max_amount.
    """
    basic = money(basic_salary)
    bonus = money(bonus)
    other_deduction = money(other_deduction)
    if basic <= 0:
        raise PayrollError("Basic salary must be greater than zero.")
    if bonus < 0 or other_deduction < 0:
        raise PayrollError("Bonus and other deductions cannot be negative.")
    if summary.working_days <= 0:
        raise PayrollError("The month has no working days.")

    result = SalaryResult()
    result.lines.append(SalaryLine("earning", "BASIC", "Basic Salary", basic))
    for rule in rules:
        if rule.kind == "earning":
            amount = component_amount(rule, basic)
            if amount > 0:
                result.lines.append(SalaryLine("earning", rule.code, _line_label(rule), amount))
    fixed_pay = result.gross_salary  # basic + allowances
    if bonus > 0:
        result.lines.append(SalaryLine("earning", "BONUS", "Bonus", bonus))

    working = Decimal(summary.working_days)
    lop_days = min(Decimal(str(summary.lop_days)), working)
    lop_amount = money(fixed_pay * lop_days / working)
    if lop_amount > 0:
        result.lines.append(SalaryLine(
            "deduction", "LOP", f"Unpaid Leave / Loss of Pay ({summary.lop_days:g} days)", lop_amount))

    if lop_days < working:
        earned_basic = money(basic * (working - lop_days) / working)
        for rule in rules:
            if rule.kind == "deduction":
                amount = component_amount(rule, earned_basic)
                if amount > 0:
                    result.lines.append(
                        SalaryLine("deduction", rule.code, _line_label(rule), amount))
    if other_deduction > 0:
        result.lines.append(SalaryLine("deduction", "OTHER", "Other Deductions", other_deduction))

    if result.net_salary < 0:
        raise PayrollError("Total deductions exceed gross salary. Reduce the other deductions.")
    return result
```


## `services/payroll_service.py`

```python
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
```


## `services/payslip_generator.py`

```python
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
```


## `routes/payroll.py`

```python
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
```


## `templates/payroll/detail.html`

```html
{% extends "base.html" %}
{% from "_macros.html" import badge, payroll_breakdown %}
{% block title %}Salary details{% endblock %}
{% block subtitle %}{{ payroll.employee.name }} ({{ payroll.employee.employee_code }}) &middot; {{ month_names[payroll.month] }} {{ payroll.year }}{% endblock %}
{% block actions %}
<a class="btn btn-light" href="{{ url_for('payroll.list_payrolls') }}"><i class="bi bi-arrow-left me-1"></i>Back</a>
<a class="btn btn-primary" href="{{ url_for('payroll.download_payslip', payroll_id=payroll.id) }}"><i class="bi bi-file-earmark-pdf me-1"></i>Download payslip</a>
{% endblock %}
{% block content %}
<div class="card mb-3"><div class="card-body d-flex flex-wrap justify-content-between align-items-center gap-3">
  <div>{{ badge(payroll.status) }} <span class="ms-2">{{ payroll.designation }}, {{ payroll.department }}</span>
    <small class="d-block text-secondary mt-1">Generated {{ payroll.generated_at|nice_date }}{% if payroll.payment_date %} &middot; Paid on {{ payroll.payment_date|nice_date }}{% endif %}</small></div>
  {% if payroll.status != "paid" %}
  <div class="d-flex flex-wrap gap-2">
    <form method="post" action="{{ url_for('payroll.mark_paid', payroll_id=payroll.id) }}" class="d-flex gap-2">
      {{ paid_form.hidden_tag() }}{{ paid_form.payment_date(class="form-control", max=today.isoformat(), required=true) }}
      <button class="btn btn-success text-nowrap" type="submit"><i class="bi bi-check2-circle me-1"></i>Mark as paid</button>
    </form>
    <form method="post" action="{{ url_for('payroll.delete_payroll', payroll_id=payroll.id) }}" data-confirm="Delete this unpaid payroll record so it can be generated again?">
      {{ delete_form.hidden_tag() }}<button class="btn btn-outline-danger" type="submit"><i class="bi bi-trash me-1"></i>Delete</button>
    </form>
  </div>
  {% endif %}
</div></div>
{{ payroll_breakdown(payroll) }}
{% endblock %}
```


## `templates/payroll/generate.html`

```html
{% extends "base.html" %}
{% from "_macros.html" import empty, month_select, year_select %}
{% block title %}Generate payroll{% endblock %}
{% block subtitle %}Review the calculation, add any bonus or extra deduction, then generate.{% endblock %}
{% block actions %}<a class="btn btn-light" href="{{ url_for('payroll.list_payrolls') }}"><i class="bi bi-arrow-left me-1"></i>Payroll list</a>{% endblock %}
{% block content %}
<div class="card mb-3"><div class="card-body">
  <form method="get" class="row g-2 align-items-end">
    <div class="col-6 col-md-3"><label class="form-label">Month</label>{{ month_select(month) }}</div>
    <div class="col-6 col-md-2"><label class="form-label">Year</label>{{ year_select(year) }}</div>
    <div class="col-auto"><button class="btn btn-outline-primary" type="submit">Preview</button></div>
    <div class="col text-md-end text-secondary">{{ done }} payroll record(s) already generated for {{ month_names[month] }} {{ year }}.</div>
  </form>
</div></div>

{% if rows %}
<div class="card">
  <form method="post" action="{{ url_for('payroll.generate', month=month, year=year) }}"
        data-confirm="Generate payroll for the selected employees for {{ month_names[month] }} {{ year }}? Attendance for this month will be locked for them.">
    {{ form.hidden_tag() }}
    <div class="table-responsive"><table class="table table-hover align-middle mb-0" id="generate-table">
      <thead><tr><th><input class="form-check-input" type="checkbox" data-check-all aria-label="Select all" checked></th><th>Employee</th><th>Days</th>
        <th class="text-end">Gross</th><th class="text-end">Deductions</th><th>Bonus</th><th>Other deduction</th><th class="text-end">Net</th></tr></thead>
      <tbody>
      {% for r in rows %}
        {% set e = r.employee %}
        {% if r.result %}
        <tr data-gross="{{ r.result.gross_salary }}" data-deductions="{{ r.result.total_deductions }}">
          <td><input class="form-check-input row-check" type="checkbox" name="employee_ids" value="{{ e.id }}" checked aria-label="Select {{ e.name }}"></td>
          <td><span class="fw-semibold">{{ e.name }}</span><small class="d-block text-secondary">{{ e.employee_code }}</small>
            {% if r.pending %}<span class="badge badge-soft-warning">{{ r.pending }} pending leave &ndash; review first</span>{% endif %}</td>
          <td><small>{{ r.summary.working_days }} working<br>{{ r.summary.lop_days|days }} loss of pay</small></td>
          <td class="text-end cell-gross">{{ r.result.gross_salary|money }}</td>
          <td class="text-end cell-deductions">{{ r.result.total_deductions|money }}</td>
          <td><input class="form-control form-control-sm amount bonus" type="number" min="0" step="0.01" name="bonus_{{ e.id }}" placeholder="0" aria-label="Bonus"></td>
          <td><input class="form-control form-control-sm amount other" type="number" min="0" step="0.01" name="other_{{ e.id }}" placeholder="0" aria-label="Other deduction"></td>
          <td class="text-end fw-semibold cell-net">{{ r.result.net_salary|money }}</td>
        </tr>
        {% else %}
        <tr class="table-warning-soft"><td><input class="form-check-input" type="checkbox" disabled aria-label="Not eligible"></td>
          <td><span class="fw-semibold">{{ e.name }}</span><small class="d-block text-secondary">{{ e.employee_code }}</small></td>
          <td colspan="6" class="text-danger"><i class="bi bi-exclamation-circle me-1"></i>{{ r.error }}
            <a href="{{ url_for('attendance.monthly', month=month, year=year, q=e.employee_code) }}">Check attendance</a></td></tr>
        {% endif %}
      {% endfor %}
      </tbody>
    </table></div>
    <div class="card-footer d-flex flex-wrap justify-content-between align-items-center gap-2">
      <div>Selected net total: <strong id="net-total" data-currency="{{ config.CURRENCY_SYMBOL }}">-</strong></div>
      <button class="btn btn-primary" type="submit"><i class="bi bi-calculator me-1"></i>Generate selected</button>
    </div>
  </form>
</div>
{% else %}<div class="card">{{ empty("Nothing left to generate: every eligible active employee already has payroll, or nobody had joined yet.", "check2-circle") }}</div>{% endif %}
{% endblock %}
```


## `templates/payroll/list.html`

```html
{% extends "base.html" %}
{% from "_macros.html" import badge, empty, pagination, month_select %}
{% block title %}Payroll{% endblock %}
{% block subtitle %}Generated salaries, payment status and payslips.{% endblock %}
{% block actions %}
<a class="btn btn-outline-primary" href="{{ url_for('payroll.rules') }}"><i class="bi bi-sliders me-1"></i>Salary rules</a>
<a class="btn btn-primary" href="{{ url_for('payroll.generate') }}"><i class="bi bi-calculator me-1"></i>Generate payroll</a>
{% endblock %}
{% block content %}
<div class="card">
  <div class="card-body border-bottom">
    <form class="row g-2" method="get">
      <div class="col-6 col-lg-2">{{ month_select(month, any_label="All months") }}</div>
      <div class="col-6 col-lg-2"><select class="form-select" name="year" aria-label="Year"><option value="">All years</option>
        {% for y in years %}<option {{ 'selected' if y == year }}>{{ y }}</option>{% endfor %}</select></div>
      <div class="col-sm-6 col-lg-2"><select class="form-select" name="status" aria-label="Status"><option value="">Any status</option>
        <option value="generated" {{ 'selected' if status == 'generated' }}>Generated</option><option value="paid" {{ 'selected' if status == 'paid' }}>Paid</option></select></div>
      <div class="col-sm-6 col-lg-4"><input class="form-control" name="q" value="{{ q }}" placeholder="Employee name or ID"></div>
      <div class="col-lg-2 d-flex gap-2"><button class="btn btn-primary flex-fill" type="submit">Filter</button><a class="btn btn-light" href="{{ url_for('payroll.list_payrolls') }}">Reset</a></div>
    </form>
  </div>
  {% if page.items %}
  <div class="table-responsive"><table class="table table-hover align-middle mb-0 sortable">
    <thead><tr><th>Employee</th><th>Month</th><th class="text-end">Gross</th><th class="text-end">Deductions</th><th class="text-end">Net</th><th>Status</th><th class="text-end no-sort">Actions</th></tr></thead>
    <tbody>
    {% for p in page.items %}
      <tr><td data-value="{{ p.employee.name }}"><span class="fw-semibold">{{ p.employee.name }}</span><small class="d-block text-secondary">{{ p.employee.employee_code }}</small></td>
        <td data-value="{{ p.year * 100 + p.month }}">{{ month_names[p.month] }} {{ p.year }}</td>
        <td class="text-end" data-value="{{ p.gross_salary }}">{{ p.gross_salary|money }}</td>
        <td class="text-end" data-value="{{ p.total_deductions }}">{{ p.total_deductions|money }}</td>
        <td class="text-end fw-semibold" data-value="{{ p.net_salary }}">{{ p.net_salary|money }}</td>
        <td>{{ badge(p.status) }}</td>
        <td class="text-end text-nowrap">
          <a class="btn btn-sm btn-light" href="{{ url_for('payroll.view_payroll', payroll_id=p.id) }}" title="View"><i class="bi bi-eye"></i></a>
          <a class="btn btn-sm btn-light" href="{{ url_for('payroll.download_payslip', payroll_id=p.id) }}" title="Download PDF"><i class="bi bi-file-earmark-pdf"></i></a></td></tr>
    {% endfor %}
    </tbody>
  </table></div>
  {{ pagination(page) }}
  {% else %}{{ empty("No payroll records found. Use Generate payroll to create them.", "cash-stack") }}{% endif %}
</div>
{% endblock %}
```


## `templates/payroll/rule_form.html`

```html
{% extends "base.html" %}
{% from "_macros.html" import field %}
{% block title %}{{ "Edit salary rule" if component else "Add salary rule" }}{% endblock %}
{% block subtitle %}Percentages are calculated on basic salary.{% endblock %}
{% block content %}
<div class="card narrow-lg"><div class="card-body">
  <form method="post" class="row g-3" novalidate>
    {{ form.hidden_tag() }}
    {% if component and component.is_system %}
      {{ field(form.code, readonly=true) }}
      {{ field(form.label) }}
      {{ field(form.kind, disabled=true) }}
    {% else %}
      {{ field(form.code, placeholder="e.g. SPECIAL") }}
      {{ field(form.label) }}
      {{ field(form.kind) }}
    {% endif %}
    {{ field(form.calc_method) }}
    {{ field(form.value, help="A percentage (0-100) or a monthly amount.") }}
    {{ field(form.max_amount, help="Optional. Leave blank for no limit.") }}
    {{ field(form.is_active) }}
    <div class="col-12 d-flex gap-2"><button class="btn btn-primary" type="submit">Save rule</button><a class="btn btn-light" href="{{ url_for('payroll.rules') }}">Cancel</a></div>
  </form>
</div></div>
{% endblock %}
```


## `templates/payroll/rules.html`

```html
{% extends "base.html" %}
{% from "_macros.html" import empty %}
{% block title %}Salary rules{% endblock %}
{% block subtitle %}Configure allowances and deductions. Changes affect only payroll generated afterwards.{% endblock %}
{% block actions %}
<a class="btn btn-light" href="{{ url_for('payroll.list_payrolls') }}"><i class="bi bi-arrow-left me-1"></i>Back</a>
<a class="btn btn-primary" href="{{ url_for('payroll.edit_rule') }}"><i class="bi bi-plus-lg me-1"></i>Add rule</a>
{% endblock %}
{% block content %}
<div class="alert alert-info"><i class="bi bi-info-circle me-2"></i>The sample rates are demonstration values only. Verify PF, professional tax and any other statutory rules for your organisation, state and financial year.</div>
<div class="card">
  {% if components %}
  <div class="table-responsive"><table class="table table-hover align-middle mb-0">
    <thead><tr><th>Rule</th><th>Type</th><th>Calculation</th><th class="text-end">Monthly ceiling</th><th>State</th><th class="text-end">Actions</th></tr></thead>
    <tbody>
    {% for c in components %}
      <tr><td><span class="fw-semibold">{{ c.label }}</span><small class="d-block text-secondary">{{ c.code }}{{ " · built in" if c.is_system }}</small></td>
        <td><span class="badge badge-soft-{{ 'success' if c.kind == 'earning' else 'danger' }}">{{ c.kind|title }}</span></td>
        <td>{{ (c.value|float|days) ~ "% of basic" if c.calc_method == "percent" else c.value|money }}</td>
        <td class="text-end">{{ c.max_amount|money if c.max_amount is not none else "-" }}</td>
        <td><span class="badge badge-soft-{{ 'success' if c.is_active else 'secondary' }}">{{ "Active" if c.is_active else "Disabled" }}</span></td>
        <td class="text-end text-nowrap">
          <a class="btn btn-sm btn-light" href="{{ url_for('payroll.edit_rule', component_id=c.id) }}" title="Edit"><i class="bi bi-pencil"></i></a>
          {% if not c.is_system %}
          <form method="post" class="d-inline" action="{{ url_for('payroll.delete_rule', component_id=c.id) }}" data-confirm="Delete the rule {{ c.label }}?">
            {{ delete_form.hidden_tag() }}<button class="btn btn-sm btn-light text-danger" type="submit" title="Delete"><i class="bi bi-trash"></i></button></form>
          {% endif %}</td></tr>
    {% endfor %}
    </tbody>
  </table></div>
  {% else %}{{ empty("No rules yet. Only basic salary and bonus will be paid.", "sliders") }}{% endif %}
</div>
{% endblock %}
```


---

# Phase 6: Reports and employee portal


## `services/report_service.py`

```python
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
```


## `routes/reports.py`

```python
"""Reports with filters and CSV export (admin only)."""
from datetime import date

from flask import Blueprint, abort, current_app, render_template, request

from extensions import db
from models import Employee, LeaveRequest
from services.report_service import REPORTS
from utils import admin_required, csv_response, parse_date, selected_period

reports_bp = Blueprint("reports", __name__, url_prefix="/admin/reports")


@reports_bp.route("/")
@admin_required
def index():
    return render_template("reports/index.html", reports=REPORTS)


@reports_bp.route("/<kind>")
@admin_required
def show(kind):
    if kind not in REPORTS:
        abort(404)
    title, builder, fields, _icon = REPORTS[kind]
    year, month = selected_period()
    filters = {
        "year": year, "month": month,
        "department": request.args.get("department", ""),
        "status": request.args.get("status", ""),
        "leave_type": request.args.get("leave_type", ""),
        "employee_id": request.args.get("employee_id", type=int),
        "q": request.args.get("q", "").strip(),
        "date_from": parse_date(request.args.get("date_from")),
        "date_to": parse_date(request.args.get("date_to")),
    }
    headers, rows = builder(filters)
    if request.args.get("export") == "csv":
        suffix = {"payroll": f"{year}_{month:02d}", "attendance": f"{year}_{month:02d}",
                  "salary": str(year)}.get(kind, date.today().isoformat())
        return csv_response(f"{kind}_report_{suffix}.csv", headers, rows)
    return render_template(
        "reports/report.html", kind=kind, title=title, fields=fields, filters=filters,
        headers=headers, rows=rows, departments=current_app.config["DEPARTMENTS"],
        leave_types=LeaveRequest.TYPES,
        employees=db.session.scalars(db.select(Employee).order_by(Employee.name)).all())
```


## `routes/employee_portal.py`

```python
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
```


## `templates/reports/index.html`

```html
{% extends "base.html" %}
{% block title %}Reports{% endblock %}
{% block subtitle %}Search, filter and export to CSV.{% endblock %}
{% block content %}
<div class="row g-3">
  {% for key, report in reports.items() %}
  <div class="col-sm-6 col-xl-3"><div class="card report-card h-100"><div class="card-body">
    <div class="stat-icon tone-primary mb-3"><i class="bi bi-{{ report[3] }}"></i></div>
    <h2 class="h6">{{ report[0] }}</h2>
    <a class="stretched-link" href="{{ url_for('reports.show', kind=key) }}">Open report <i class="bi bi-arrow-right"></i></a>
  </div></div></div>
  {% endfor %}
</div>
{% endblock %}
```


## `templates/reports/report.html`

```html
{% extends "base.html" %}
{% from "_macros.html" import empty, month_select, year_select %}
{% block title %}{{ title }}{% endblock %}
{% block subtitle %}{{ rows|length }} row(s){% endblock %}
{% block actions %}
<a class="btn btn-light" href="{{ url_for('reports.index') }}"><i class="bi bi-arrow-left me-1"></i>All reports</a>
<a class="btn btn-primary" href="{{ current_url(export='csv') }}"><i class="bi bi-filetype-csv me-1"></i>Export CSV</a>
{% endblock %}
{% block content %}
<div class="card mb-3"><div class="card-body">
  <form method="get" class="row g-2 align-items-end">
    {% if "period" in fields %}<div class="col-6 col-md-2"><label class="form-label">Month</label>{{ month_select(filters.month) }}</div>{% endif %}
    {% if "period" in fields or "year" in fields %}<div class="col-6 col-md-2"><label class="form-label">Year</label>{{ year_select(filters.year) }}</div>{% endif %}
    {% if "employee" in fields %}<div class="col-md-3"><label class="form-label">Employee</label><select class="form-select" name="employee_id"><option value="">All employees</option>
      {% for e in employees %}<option value="{{ e.id }}" {{ 'selected' if e.id == filters.employee_id }}>{{ e.name }} ({{ e.employee_code }})</option>{% endfor %}</select></div>{% endif %}
    {% if "dates" in fields %}
      <div class="col-6 col-md-2"><label class="form-label">From</label><input class="form-control" type="date" name="date_from" value="{{ filters.date_from or '' }}"></div>
      <div class="col-6 col-md-2"><label class="form-label">To</label><input class="form-control" type="date" name="date_to" value="{{ filters.date_to or '' }}"></div>{% endif %}
    {% if "leave_type" in fields %}<div class="col-md-2"><label class="form-label">Leave type</label><select class="form-select" name="leave_type"><option value="">All types</option>
      {% for k, v in leave_types.items() %}<option value="{{ k }}" {{ 'selected' if k == filters.leave_type }}>{{ v }}</option>{% endfor %}</select></div>{% endif %}
    {% if "leave_status" in fields %}<div class="col-md-2"><label class="form-label">Status</label><select class="form-select" name="status"><option value="">Any</option>
      {% for s in ["pending", "approved", "rejected", "cancelled"] %}<option value="{{ s }}" {{ 'selected' if s == filters.status }}>{{ s|title }}</option>{% endfor %}</select></div>{% endif %}
    {% if "status" in fields %}<div class="col-md-2"><label class="form-label">Status</label><select class="form-select" name="status"><option value="">Any</option>
      {% for s in ["generated", "paid"] %}<option value="{{ s }}" {{ 'selected' if s == filters.status }}>{{ s|title }}</option>{% endfor %}</select></div>{% endif %}
    <div class="col-md-2"><label class="form-label">Department</label><select class="form-select" name="department"><option value="">All</option>
      {% for d in departments %}<option {{ 'selected' if d == filters.department }}>{{ d }}</option>{% endfor %}</select></div>
    <div class="col-md-2"><label class="form-label">Search</label><input class="form-control" name="q" value="{{ filters.q }}" placeholder="Name or ID"></div>
    <div class="col-auto"><button class="btn btn-primary" type="submit">Apply</button> <a class="btn btn-light" href="{{ url_for('reports.show', kind=kind) }}">Reset</a></div>
  </form>
</div></div>
<div class="card">
  {% if rows %}
  <div class="table-responsive"><table class="table table-hover mb-0 sortable">
    <thead><tr>{% for h in headers %}<th>{{ h }}</th>{% endfor %}</tr></thead>
    <tbody>{% for row in rows %}<tr>{% for cell in row %}
      {%- if cell is money_value %}<td class="text-nowrap" data-value="{{ cell }}">{{ cell|money }}</td>
      {%- else %}<td>{{ cell }}</td>{% endif %}
    {%- endfor %}</tr>{% endfor %}</tbody>
    {% if kind in ["payroll", "salary"] %}
    <tfoot><tr class="table-light fw-semibold">{% for h in headers %}<td>{% if loop.first %}Total{% elif h in ["Gross", "Deductions", "Net", "Bonus"] %}{{ rows|sum(attribute=loop.index0|string)|money }}{% endif %}</td>{% endfor %}</tr></tfoot>
    {% endif %}
  </table></div>
  {% else %}{{ empty("No data for the selected filters.", "bar-chart") }}{% endif %}
</div>
{% endblock %}
```


## `templates/employee/attendance.html`

```html
{% extends "base.html" %}
{% from "_macros.html" import month_select, year_select, attendance_calendar, attendance_summary %}
{% block title %}My attendance{% endblock %}
{% block subtitle %}{{ month_names[month] }} {{ year }}{% endblock %}
{% block actions %}<form method="get" class="d-flex gap-2">{{ month_select(month) }}{{ year_select(year) }}<button class="btn btn-primary" type="submit">Show</button></form>{% endblock %}
{% block content %}
{{ attendance_summary(attendance) }}
<div class="card"><div class="card-body">{{ attendance_calendar(attendance) }}</div></div>
{% endblock %}
```


## `templates/employee/dashboard.html`

```html
{% extends "base.html" %}
{% from "_macros.html" import stat, badge, empty, attendance_summary %}
{% block title %}My dashboard{% endblock %}
{% block subtitle %}{{ current_user.designation }} &middot; {{ current_user.department }} &middot; {{ current_user.employee_code }}{% endblock %}
{% block actions %}<a class="btn btn-primary" href="{{ url_for('portal.leaves') }}"><i class="bi bi-send me-1"></i>Apply for leave</a>{% endblock %}
{% block content %}
<div class="row g-3 mb-3">
  <div class="col-sm-6 col-xl-3">{{ stat("Attendance this month", (attendance.percentage ~ "%") if attendance.percentage is not none else "-", "calendar-check", "success", href=url_for('portal.attendance')) }}</div>
  <div class="col-sm-6 col-xl-3">{{ stat("Latest net salary", payrolls[0].net_salary|money if payrolls else "-", "currency-rupee", "primary", (month_names[payrolls[0].month] ~ " " ~ payrolls[0].year) if payrolls else "No payslip yet", url_for('portal.salary')) }}</div>
  <div class="col-sm-6 col-xl-3">{{ stat("Pending requests", pending, "hourglass-split", "warning", href=url_for('portal.leaves')) }}</div>
  <div class="col-sm-6 col-xl-3">{{ stat("Approved leave days", approved_days, "umbrella", "info", "Requests starting in " ~ year) }}</div>
</div>
<div class="card mb-3"><div class="card-header">{{ month_names[month] }} {{ year }}</div><div class="card-body pb-0">{{ attendance_summary(attendance) }}</div></div>
<div class="row g-3">
  <div class="col-lg-6"><div class="card h-100"><div class="card-header">Recent payslips</div>
    <ul class="list-group list-group-flush">{% for p in payrolls %}<li class="list-group-item d-flex justify-content-between align-items-center">
      <a href="{{ url_for('portal.salary_detail', payroll_id=p.id) }}">{{ month_names[p.month] }} {{ p.year }}</a><span>{{ p.net_salary|money }}
      <a class="btn btn-sm btn-light ms-2" href="{{ url_for('portal.payslip', payroll_id=p.id) }}" title="Download PDF"><i class="bi bi-download"></i></a></span></li>{% endfor %}</ul>
    {% if not payrolls %}{{ empty("No salary generated yet.", "receipt") }}{% endif %}</div></div>
  <div class="col-lg-6"><div class="card h-100"><div class="card-header">Recent leave</div>
    <ul class="list-group list-group-flush">{% for l in leaves %}<li class="list-group-item d-flex justify-content-between align-items-center">
      <span>{{ l.type_label }}<small class="d-block text-secondary">{{ l.start_date|nice_date }} &ndash; {{ l.end_date|nice_date }}</small></span>{{ badge(l.status) }}</li>{% endfor %}</ul>
    {% if not leaves %}{{ empty("You have not applied for leave.", "envelope-open") }}{% endif %}</div></div>
</div>
{% endblock %}
```


## `templates/employee/leaves.html`

```html
{% extends "base.html" %}
{% from "_macros.html" import field, badge, empty %}
{% block title %}My leave{% endblock %}
{% block subtitle %}Apply for leave and track every request.{% endblock %}
{% block content %}
<div class="row g-3">
  <div class="col-xl-4"><div class="card"><div class="card-header">New request</div><div class="card-body">
    <form method="post" class="row g-3" novalidate>
      {{ form.hidden_tag() }}
      {{ field(form.leave_type, "col-12") }}
      {{ field(form.start_date, "col-6") }}
      {{ field(form.end_date, "col-6") }}
      {{ field(form.reason, "col-12", rows=3, maxlength=500) }}
      <div class="col-12"><button class="btn btn-primary w-100" type="submit"><i class="bi bi-send me-1"></i>Submit request</button></div>
    </form>
  </div></div></div>
  <div class="col-xl-8"><div class="card"><div class="card-header">Leave history</div>
    {% if leaves %}<div class="table-responsive"><table class="table table-hover align-middle mb-0 sortable">
      <thead><tr><th>Type</th><th>Dates</th><th>Days</th><th class="no-sort">Reason</th><th>Status</th><th class="no-sort"></th></tr></thead><tbody>
      {% for l in leaves %}<tr><td>{{ l.type_label }}</td><td class="text-nowrap" data-value="{{ l.start_date.isoformat() }}">{{ l.start_date|nice_date }}<br>{{ l.end_date|nice_date }}</td><td>{{ l.days }}</td>
        <td class="reason">{{ l.reason }}{% if l.admin_remarks %}<small class="d-block text-secondary">HR: {{ l.admin_remarks }}</small>{% endif %}</td><td>{{ badge(l.status) }}</td>
        <td>{% if l.status == "pending" %}<form method="post" action="{{ url_for('portal.cancel', leave_id=l.id) }}" data-confirm="Cancel this leave request?">{{ cancel_form.hidden_tag() }}<button class="btn btn-sm btn-outline-danger" type="submit">Cancel</button></form>{% endif %}</td></tr>{% endfor %}
    </tbody></table></div>{% else %}{{ empty("No leave requests yet.", "envelope-open") }}{% endif %}
  </div></div>
</div>
{% endblock %}
```


## `templates/employee/profile.html`

```html
{% extends "base.html" %}
{% from "_macros.html" import badge %}
{% block title %}My profile{% endblock %}
{% block subtitle %}Contact HR to correct any detail.{% endblock %}
{% block actions %}<a class="btn btn-outline-primary" href="{{ url_for('auth.change_password') }}"><i class="bi bi-key me-1"></i>Change password</a>{% endblock %}
{% block content %}
<div class="card narrow-lg"><div class="card-body">
  <div class="d-flex align-items-center gap-3 mb-4"><span class="avatar avatar-lg">{{ current_user.name[0]|upper }}</span>
    <div><h2 class="h4 mb-1">{{ current_user.name }}</h2>{{ badge(current_user.status) }}</div></div>
  <table class="table mb-0">
    {% for label, value in [("Employee ID", current_user.employee_code), ("Email", current_user.email), ("Phone", current_user.phone),
        ("Department", current_user.department), ("Designation", current_user.designation),
        ("Joining date", current_user.joining_date|nice_date), ("Basic salary", current_user.basic_salary|money)] %}
    <tr><th class="text-secondary fw-normal">{{ label }}</th><td>{{ value }}</td></tr>
    {% endfor %}
  </table>
</div></div>
{% endblock %}
```


## `templates/employee/salary.html`

```html
{% extends "base.html" %}
{% from "_macros.html" import badge, empty %}
{% block title %}Salary &amp; payslips{% endblock %}
{% block subtitle %}Your salary history.{% endblock %}
{% block content %}
<div class="card">
  {% if payrolls %}<div class="table-responsive"><table class="table table-hover align-middle mb-0 sortable">
    <thead><tr><th>Month</th><th class="text-end">Gross</th><th class="text-end">Deductions</th><th class="text-end">Net</th><th>Status</th><th class="text-end no-sort">Payslip</th></tr></thead><tbody>
    {% for p in payrolls %}<tr><td data-value="{{ p.year * 100 + p.month }}">{{ month_names[p.month] }} {{ p.year }}</td><td class="text-end" data-value="{{ p.gross_salary }}">{{ p.gross_salary|money }}</td>
      <td class="text-end" data-value="{{ p.total_deductions }}">{{ p.total_deductions|money }}</td><td class="text-end fw-semibold" data-value="{{ p.net_salary }}">{{ p.net_salary|money }}</td><td>{{ badge(p.status) }}</td>
      <td class="text-end text-nowrap"><a class="btn btn-sm btn-light" href="{{ url_for('portal.salary_detail', payroll_id=p.id) }}"><i class="bi bi-eye"></i> View</a>
        <a class="btn btn-sm btn-primary" href="{{ url_for('portal.payslip', payroll_id=p.id) }}"><i class="bi bi-download"></i> PDF</a></td></tr>{% endfor %}
  </tbody></table></div>{% else %}{{ empty("No salary has been generated for you yet.", "receipt") }}{% endif %}
</div>
{% endblock %}
```


## `templates/employee/salary_detail.html`

```html
{% extends "base.html" %}
{% from "_macros.html" import badge, payroll_breakdown %}
{% block title %}Salary details{% endblock %}
{% block subtitle %}{{ month_names[payroll.month] }} {{ payroll.year }} {{ badge(payroll.status) }}{% if payroll.payment_date %} Paid on {{ payroll.payment_date|nice_date }}{% endif %}{% endblock %}
{% block actions %}
<a class="btn btn-light" href="{{ url_for('portal.salary') }}"><i class="bi bi-arrow-left me-1"></i>Back</a>
<a class="btn btn-primary" href="{{ url_for('portal.payslip', payroll_id=payroll.id) }}"><i class="bi bi-download me-1"></i>Download payslip</a>
{% endblock %}
{% block content %}{{ payroll_breakdown(payroll) }}{% endblock %}
```


---

# Phase 7: Styling, integration, testing and documentation


## `static/css/style.css`

```css
:root {
  --blue: #1d4ed8;
  --blue-dark: #0f2a6b;
  --blue-soft: #e8efff;
  --bg: #f3f5f9;
  --text: #1e293b;
  --muted: #64748b;
  --border: #e2e8f0;
  --sidebar-width: 250px;
  --bs-primary: #1d4ed8;
  --bs-primary-rgb: 29, 78, 216;
  --bs-link-color: #1d4ed8;
  --bs-link-color-rgb: 29, 78, 216;
}

body { background: var(--bg); color: var(--text); font-family: "Segoe UI", system-ui, -apple-system, Roboto, sans-serif; font-size: .925rem; }
a { text-decoration: none; }
.min-w-0 { min-width: 0; }

.btn { border-radius: 8px; font-weight: 500; }
.btn-primary { --bs-btn-bg: var(--blue); --bs-btn-border-color: var(--blue); --bs-btn-hover-bg: #1e40af; --bs-btn-hover-border-color: #1e40af; --bs-btn-active-bg: #1e3a8a; --bs-btn-disabled-bg: var(--blue); }
.btn-outline-primary { --bs-btn-color: var(--blue); --bs-btn-border-color: var(--blue); --bs-btn-hover-bg: var(--blue); --bs-btn-hover-border-color: var(--blue); --bs-btn-active-bg: var(--blue); }
.btn-light { --bs-btn-bg: #eef2f7; --bs-btn-border-color: #eef2f7; }
.form-control, .form-select, .input-group-text { border-radius: 8px; border-color: #d5dce8; }
.form-label { font-weight: 600; font-size: .82rem; color: #475569; }
.nav-pills { --bs-nav-pills-link-active-bg: var(--blue); }
.pagination { --bs-pagination-active-bg: var(--blue); --bs-pagination-active-border-color: var(--blue); }

/* ---------- Layout ---------- */
.sidebar { background: linear-gradient(180deg, var(--blue-dark), #0b1d4a); color: #fff; }
.brand { display: flex; align-items: center; gap: .7rem; padding: 1.25rem 1.25rem 1rem; font-weight: 700; font-size: 1.15rem; line-height: 1.15; }
.brand small { display: block; font-weight: 400; font-size: .72rem; opacity: .7; }
.brand-mark { display: grid; place-items: center; width: 40px; height: 40px; border-radius: 11px; background: #3b82f6; color: #fff; font-size: 1.2rem; }
.sidebar nav { padding: .5rem .75rem; gap: 3px; }
.sidebar .nav-link { display: flex; align-items: center; gap: .75rem; color: #c3d0ee; border-radius: 9px; padding: .65rem .85rem; }
.sidebar .nav-link:hover { background: rgba(255, 255, 255, .08); color: #fff; }
.sidebar .nav-link.active { background: #2563eb; color: #fff; box-shadow: 0 6px 16px rgba(37, 99, 235, .35); }
.sidebar-foot { margin-top: auto; padding: 1rem 1.25rem; font-size: .75rem; color: #8da2d0; }

@media (min-width: 992px) {
  .sidebar { position: fixed; inset: 0 auto 0 0; width: var(--sidebar-width); display: flex; flex-direction: column; overflow-y: auto; }
  .main { margin-left: var(--sidebar-width); }
}
@media (max-width: 991.98px) { .sidebar.offcanvas-lg { width: 270px; background: var(--blue-dark); } }

.main { min-height: 100vh; display: flex; flex-direction: column; min-width: 0; }
.topbar { position: sticky; top: 0; z-index: 1020; display: flex; align-items: center; gap: 1rem; padding: .65rem 1.5rem; background: #fff; border-bottom: 1px solid var(--border); }
.topbar-date { color: var(--muted); }
.user-button { display: flex; align-items: center; gap: .55rem; border: 0; }
.content { padding: 1.5rem; flex: 1; }
.page-head { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end; gap: 1rem; margin-bottom: 1.25rem; }
.page-head h1 { font-size: 1.5rem; font-weight: 700; margin: 0; }
.page-head p { margin: .2rem 0 0; color: var(--muted); }
.page-actions { display: flex; flex-wrap: wrap; gap: .5rem; }
.card-header form .form-select, .page-actions .form-select { min-width: 140px; }

/* ---------- Components ---------- */
.card { border: 1px solid var(--border); border-radius: 14px; box-shadow: 0 1px 3px rgba(15, 23, 42, .05); overflow: hidden; }
.card-header { background: #fff; font-weight: 650; padding: .85rem 1.1rem; border-bottom: 1px solid var(--border); }
.card-footer { background: #fff; }
.narrow { max-width: 520px; }
.narrow-lg { max-width: 860px; }

.stat-card { transition: transform .15s, box-shadow .15s; }
.stat-card:hover { transform: translateY(-2px); box-shadow: 0 10px 24px rgba(15, 23, 42, .09); }
.stat-icon { display: grid; place-items: center; flex: 0 0 auto; width: 48px; height: 48px; border-radius: 13px; font-size: 1.4rem; }
.tone-primary { background: var(--blue-soft); color: var(--blue); }
.tone-success { background: #dcfce7; color: #15803d; }
.tone-info { background: #e0f2fe; color: #0369a1; }
.tone-warning { background: #fef3c7; color: #b45309; }
.stat-label { color: var(--muted); font-size: .82rem; }
.stat-value { font-size: clamp(1.15rem, 1.45vw, 1.5rem); font-weight: 700; line-height: 1.35; white-space: nowrap; }
.stat-note { font-size: .74rem; color: var(--muted); }

.mini-stat { background: #fff; border: 1px solid var(--border); border-radius: 11px; padding: .7rem .9rem; height: 100%; }
.mini-stat span { display: block; font-size: .75rem; color: var(--muted); }
.mini-stat strong { font-size: 1.2rem; }

.table { --bs-table-hover-bg: #f6f9ff; }
.table > thead th { background: #f8fafc; color: #475569; font-size: .75rem; text-transform: uppercase; letter-spacing: .03em; white-space: nowrap; padding-top: .75rem; padding-bottom: .75rem; }
.table td, .table th { padding-left: .9rem; padding-right: .9rem; }
.sortable thead th:not(.no-sort) { cursor: pointer; user-select: none; }
.sortable thead th[aria-sort="ascending"]::after { content: " \25B2"; font-size: .65rem; }
.sortable thead th[aria-sort="descending"]::after { content: " \25BC"; font-size: .65rem; }
.table-warning-soft { background: #fffbeb; }
.reason { max-width: 260px; overflow-wrap: anywhere; }
.review-form { display: flex; flex-direction: column; gap: .35rem; min-width: 200px; }
.amount { width: 115px; }
.search-small { max-width: 260px; }
.att-choice { flex-wrap: nowrap; white-space: nowrap; }

.avatar { display: inline-grid; place-items: center; flex: 0 0 auto; width: 36px; height: 36px; border-radius: 50%; background: var(--blue-soft); color: var(--blue); font-weight: 700; }
.avatar-lg { width: 68px; height: 68px; font-size: 1.6rem; }
.badge-soft-success { background: #dcfce7; color: #166534; }
.badge-soft-warning { background: #fef3c7; color: #92400e; }
.badge-soft-danger { background: #fee2e2; color: #991b1b; }
.badge-soft-info { background: #e0f2fe; color: #075985; }
.badge-soft-secondary { background: #e2e8f0; color: #475569; }

.empty-state { text-align: center; padding: 2.5rem 1rem; color: var(--muted); }
.empty-state i { display: block; font-size: 2.2rem; margin-bottom: .6rem; color: #94a3b8; }
.activity i { color: var(--blue); font-size: 1.1rem; }
.section-title { font-weight: 700; color: var(--blue); border-bottom: 1px solid var(--border); padding-bottom: .35rem; }
.details { display: grid; grid-template-columns: repeat(2, minmax(0, auto)); gap: .6rem 2rem; margin: 0; }
.details dt { font-size: .72rem; color: var(--muted); font-weight: 500; }
.details dd { margin: 0; font-weight: 600; overflow-wrap: anywhere; }
.net-banner { display: flex; justify-content: space-between; align-items: center; background: linear-gradient(90deg, var(--blue), #3b82f6); color: #fff; border-radius: 14px; padding: 1.1rem 1.5rem; }
.net-banner strong { font-size: 1.7rem; }
.chart-box { position: relative; height: 270px; }
.chart-small { height: 200px; }
.error-card { max-width: 520px; }
.error-code { font-size: 4rem; font-weight: 800; color: var(--blue); }

/* ---------- Attendance ---------- */
.att-P { background: #dcfce7; color: #166534; }
.att-H { background: #fef3c7; color: #92400e; }
.att-A { background: #fee2e2; color: #991b1b; }
.att-L { background: #dbeafe; color: #1e40af; }
.att-O { background: #eef2f7; color: #94a3b8; }
.att-N { background: #fff; color: #64748b; border: 1px dashed #cbd5e1; }
.att-E { background: transparent; color: #94a3b8; }
.legend { font-size: .8rem; color: var(--muted); }
.legend span, .att-cell { display: inline-grid; place-items: center; width: 24px; height: 24px; border-radius: 6px; font-size: .72rem; font-weight: 700; }
.legend span { margin: 0 .25rem 0 .75rem; }
.att-sheet td, .att-sheet th { padding-left: .15rem; padding-right: .15rem; white-space: nowrap; }
.att-sheet th:not(.sticky-col), .att-sheet td:not(.sticky-col) { min-width: 28px; }
.att-sheet .total-end { border-right: 2px solid var(--border); padding-right: .5rem; }
.att-sheet .sticky-col { position: sticky; left: 0; background: #fff; z-index: 1; padding-left: .9rem; padding-right: .75rem; }
.att-sheet thead .sticky-col { background: #f8fafc; }
.calendar-grid { display: grid; grid-template-columns: repeat(7, minmax(0, 1fr)); gap: 5px; }
.calendar-head { text-align: center; font-size: .72rem; font-weight: 700; color: var(--muted); }
.calendar-day { border-radius: 9px; padding: .4rem; min-height: 54px; display: flex; flex-direction: column; }
.calendar-day.att-E { border: 1px solid var(--border); }
.calendar-day small { font-size: .68rem; overflow: hidden; }
@media (max-width: 575.98px) { .calendar-day small { display: none; } .content { padding: 1rem; } .details { grid-template-columns: 1fr; } }

/* ---------- Login ---------- */
.login-page { display: grid; grid-template-columns: 1.1fr 1fr; min-height: 100vh; }
.login-hero { display: flex; flex-direction: column; justify-content: space-between; padding: 2.5rem 3.5rem; color: #fff; background: radial-gradient(circle at 85% 15%, rgba(96, 165, 250, .45), transparent 45%), linear-gradient(145deg, #0b1d4a, #1d4ed8); }
.login-hero h1 { font-weight: 750; font-size: 2.3rem; max-width: 520px; }
.login-hero ul { list-style: none; padding: 0; margin-top: 1.75rem; }
.login-hero li { display: flex; gap: .7rem; margin-bottom: .8rem; color: #dbe6ff; }
.login-panel { display: grid; place-items: center; padding: 2rem 1.25rem; background: #fff; }
.login-box { width: 100%; max-width: 400px; }
.login-box h2 { font-weight: 700; }
.login-tabs { background: var(--bg); padding: 5px; border-radius: 12px; }
@media (max-width: 900px) { .login-page { grid-template-columns: 1fr; } .login-hero { display: none; } }
```


## `static/js/script.js`

```javascript
/* PayrollPro front-end behaviour (no inline scripts, so CSP stays strict). */
(function () {
  "use strict";

  const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));

  /* Confirmation dialog for any <form data-confirm="..."> */
  const modalElement = document.getElementById("confirmModal");
  let pending = null;
  document.addEventListener("submit", (event) => {
    const form = event.target;
    if (!form.dataset.confirm || form.dataset.confirmed === "1") return;
    event.preventDefault();
    pending = { form, submitter: event.submitter };
    document.getElementById("confirmMessage").textContent = form.dataset.confirm;
    bootstrap.Modal.getOrCreateInstance(modalElement).show();
  });
  document.getElementById("confirmOk").addEventListener("click", () => {
    if (!pending) return;
    const { form, submitter } = pending;
    pending = null;
    bootstrap.Modal.getInstance(modalElement).hide();
    form.dataset.confirmed = "1";
    form.requestSubmit(submitter || undefined);
  });

  /* Success notifications fade away */
  $$(".alert.auto-dismiss").forEach((alert) => {
    setTimeout(() => bootstrap.Alert.getOrCreateInstance(alert).close(), 6000);
  });

  /* Show / hide password */
  $$("[data-toggle-password]").forEach((button) => {
    button.addEventListener("click", () => {
      const input = document.getElementById(button.dataset.togglePassword);
      const show = input.type === "password";
      input.type = show ? "text" : "password";
      button.querySelector("i").className = show ? "bi bi-eye-slash" : "bi bi-eye";
    });
  });

  /* Click a column heading to sort the rows on screen */
  $$("table.sortable").forEach((table) => {
    const headers = $$("thead th", table);
    headers.forEach((header, index) => {
      if (header.classList.contains("no-sort")) return;
      header.addEventListener("click", () => {
        const ascending = header.getAttribute("aria-sort") !== "ascending";
        headers.forEach((h) => h.removeAttribute("aria-sort"));
        header.setAttribute("aria-sort", ascending ? "ascending" : "descending");
        const value = (row) => {
          const cell = row.cells[index];
          return (cell.dataset.value ?? cell.textContent).trim();
        };
        const body = table.tBodies[0];
        Array.from(body.rows)
          .sort((a, b) => value(a).localeCompare(value(b), undefined, { numeric: true }) * (ascending ? 1 : -1))
          .forEach((row) => body.appendChild(row));
      });
    });
  });

  /* Instant search inside a table */
  $$("[data-table-filter]").forEach((input) => {
    input.addEventListener("input", () => {
      const term = input.value.trim().toLowerCase();
      $$(input.dataset.tableFilter + " tbody tr").forEach((row) => {
        row.hidden = !row.textContent.toLowerCase().includes(term);
      });
    });
  });

  /* Attendance: mark all visible rows at once */
  $$("[data-mark-all]").forEach((button) => {
    button.addEventListener("click", () => {
      $$(".att-choice input[type=radio]").forEach((radio) => {
        if (!radio.disabled && !radio.closest("tr").hidden && radio.value === button.dataset.markAll) {
          radio.checked = true;
        }
      });
    });
  });

  /* Payroll generation: live net salary preview */
  const generateTable = document.getElementById("generate-table");
  if (generateTable) {
    const total = document.getElementById("net-total");
    const format = (value) => total.dataset.currency +
      value.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    const recalculate = () => {
      let sum = 0;
      $$("tbody tr[data-gross]", generateTable).forEach((row) => {
        const bonus = parseFloat(row.querySelector(".bonus").value) || 0;
        const other = parseFloat(row.querySelector(".other").value) || 0;
        const gross = parseFloat(row.dataset.gross) + bonus;
        const deductions = parseFloat(row.dataset.deductions) + other;
        row.querySelector(".cell-gross").textContent = format(gross);
        row.querySelector(".cell-deductions").textContent = format(deductions);
        row.querySelector(".cell-net").textContent = format(gross - deductions);
        row.querySelector(".cell-net").classList.toggle("text-danger", gross < deductions);
        if (row.querySelector(".row-check").checked) sum += gross - deductions;
      });
      total.textContent = format(sum);
    };
    const checkAll = generateTable.querySelector("[data-check-all]");
    checkAll.addEventListener("change", () => {
      $$(".row-check", generateTable).forEach((box) => { box.checked = checkAll.checked; });
      recalculate();
    });
    generateTable.addEventListener("input", recalculate);
    generateTable.addEventListener("change", recalculate);
    recalculate();
  }

  /* Charts: <canvas data-chart="bar|hbar|doughnut" data-source="id-of-json"> */
  if (window.Chart) {
    Chart.defaults.font.family = '"Segoe UI", system-ui, sans-serif';
    Chart.defaults.color = "#64748b";
    $$("canvas[data-chart]").forEach((canvas) => {
      const data = JSON.parse(document.getElementById(canvas.dataset.source).textContent);
      const kind = canvas.dataset.chart;
      const doughnut = kind === "doughnut";
      const rupees = (v) => "₹" + Number(v).toLocaleString("en-IN");
      const valueAxis = {
        beginAtZero: true,
        ticks: canvas.dataset.money ? { callback: rupees } : { precision: 0 },
      };
      const categoryAxis = { grid: { display: false } };
      new Chart(canvas, {
        type: doughnut ? "doughnut" : "bar",
        data: {
          labels: data.labels,
          datasets: [{
            label: canvas.dataset.label || "",
            data: data.values,
            backgroundColor: doughnut ? canvas.dataset.colors.split(",") : "#3b6fe0",
            borderRadius: doughnut ? 0 : 6,
            maxBarThickness: 46,
          }],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          indexAxis: kind === "hbar" ? "y" : "x",
          cutout: doughnut ? "68%" : undefined,
          plugins: {
            legend: { display: false },
            tooltip: canvas.dataset.money
              ? { callbacks: { label: (ctx) => rupees(ctx.parsed.y) } } : {},
          },
          scales: doughnut ? {} : kind === "hbar"
            ? { x: valueAxis, y: categoryAxis } : { x: categoryAxis, y: valueAxis },
        },
      });
    });
  }
})();
```


## `static/images/favicon.svg`

```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="7" fill="#1d4ed8"/><path d="M7 10h16a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H9a2 2 0 0 1-2-2z" fill="#fff"/><circle cx="21" cy="17" r="2" fill="#1d4ed8"/></svg>
```


## `init_db.py`

```python
"""Create the database, the default admin and demonstration data.

    python init_db.py               create tables, admin, rules and sample data
    python init_db.py --no-sample   only tables, admin and salary rules
    python init_db.py --reset       delete everything first, then initialise
"""
import argparse
import random
from datetime import date, datetime, timedelta
from decimal import Decimal

from app import create_app
from extensions import db
from models import ActivityLog, Admin, Attendance, Employee, LeaveRequest, SalaryComponent
from services.payroll_service import generate_payroll
from utils import date_range, month_bounds, previous_month, working_days_between

DEFAULT_ADMIN = {"username": "admin", "password": "Admin@123",
                 "full_name": "System Administrator", "email": "admin@example.com"}
SAMPLE_PASSWORD = "Employee@123"

# name, department, designation, basic salary, months since joining, status
SAMPLE_EMPLOYEES = [
    ("Aarav Sharma", "Engineering", "Software Engineer", 42000, 26, "active"),
    ("Diya Patel", "Human Resources", "HR Executive", 32000, 20, "active"),
    ("Rohan Verma", "Finance", "Accountant", 35000, 31, "active"),
    ("Ananya Iyer", "Engineering", "Senior Developer", 68000, 40, "active"),
    ("Kabir Singh", "Marketing", "Marketing Specialist", 30000, 14, "active"),
    ("Meera Nair", "Sales", "Sales Executive", 28000, 11, "active"),
    ("Arjun Mehta", "Operations", "Operations Manager", 55000, 36, "active"),
    ("Sneha Reddy", "Support", "Support Engineer", 26000, 9, "active"),
    ("Vikram Joshi", "Engineering", "QA Analyst", 34000, 17, "active"),
    ("Priya Das", "Marketing", "Content Writer", 24000, 22, "inactive"),
]


def create_admin():
    if db.session.scalar(db.select(Admin.id).limit(1)):
        return False
    admin = Admin(username=DEFAULT_ADMIN["username"], full_name=DEFAULT_ADMIN["full_name"],
                  email=DEFAULT_ADMIN["email"])
    admin.set_password(DEFAULT_ADMIN["password"])
    db.session.add(admin)
    db.session.commit()
    return True


def create_salary_rules(app):
    if db.session.scalar(db.select(SalaryComponent.id).limit(1)):
        return
    for code, label, kind, method, value, ceiling in app.config["DEFAULT_SALARY_COMPONENTS"]:
        db.session.add(SalaryComponent(
            code=code, label=label, kind=kind, calc_method=method, value=Decimal(value),
            max_amount=Decimal(ceiling) if ceiling else None, is_system=True))
    db.session.commit()


def create_sample_data():
    """Three completed months plus the current month up to today.

    Payroll is generated (and paid) for the two older months. The most recent
    completed month is left for you to generate during the demonstration.
    """
    if db.session.scalar(db.select(Employee.id).limit(1)):
        return False
    rng = random.Random(42)
    today = date.today()
    admin = db.session.scalar(db.select(Admin).limit(1))

    employees = []
    for number, (name, dept, role, basic, months, status) in enumerate(SAMPLE_EMPLOYEES, 1):
        year, month = previous_month(today.year, today.month, months)
        employee = Employee(
            employee_code=f"EMP{number:04d}", name=name,
            email=name.lower().replace(" ", ".") + "@example.com",
            phone=f"90000000{number:02d}", department=dept, designation=role,
            joining_date=date(year, month, 1), basic_salary=Decimal(basic), status="active")
        employee.set_password(SAMPLE_PASSWORD)
        db.session.add(employee)
        employees.append(employee)
    db.session.flush()

    start = date(*previous_month(today.year, today.month, 3), 1)
    last_year, last_month = previous_month(today.year, today.month)
    _, last_end = month_bounds(last_year, last_month)

    # One approved leave per selected employee, inside past months.
    leave_days = {}
    past_working = working_days_between(start, last_end)
    for index, kind in ((0, "casual"), (2, "sick"), (4, "unpaid"), (6, "earned")):
        employee = employees[index]
        first = rng.randrange(0, len(past_working) - 1)
        begin, end = past_working[first], past_working[first + 1]
        covered = working_days_between(begin, end)
        db.session.add(LeaveRequest(
            employee=employee, leave_type=kind, start_date=begin, end_date=end,
            days=len(covered), reason="Personal work (sample record)", status="approved",
            reviewed_by=admin, reviewed_at=datetime.combine(begin, datetime.min.time()),
            applied_at=datetime.combine(begin - timedelta(days=5), datetime.min.time())))
        leave_days[employee.id] = set(date_range(begin, end))

    for employee in employees:
        for day in working_days_between(start, today):
            if day in leave_days.get(employee.id, ()):
                continue
            status = rng.choices(("present", "half_day", "absent"), weights=(92, 4, 4))[0]
            db.session.add(Attendance(employee=employee, date=day, status=status))

    # Pending requests for the approval screen.
    upcoming = [d for d in working_days_between(today + timedelta(days=7),
                                                today + timedelta(days=30))]
    for offset, (index, kind, reason) in enumerate((
            (1, "casual", "Family function in my home town"),
            (3, "earned", "Planned vacation"),
            (7, "sick", "Scheduled personal appointment"))):
        day = upcoming[offset * 2]
        db.session.add(LeaveRequest(
            employee=employees[index], leave_type=kind, start_date=day, end_date=day,
            days=1, reason=reason))
        db.session.add(ActivityLog(
            employee_id=employees[index].id, category="leave",
            description=f"{employees[index].name} applied for 1 day(s) of leave"))
    db.session.commit()

    for steps in (3, 2):
        year, month = previous_month(today.year, today.month, steps)
        pay_date = month_bounds(year, month)[1]
        for employee in employees:
            payroll = generate_payroll(
                employee, year, month, bonus=2000 if employee.department == "Sales" else 0,
                admin=admin)
            payroll.status = "paid"
            payroll.payment_date = pay_date
        db.session.commit()

    for employee, sample in zip(employees, SAMPLE_EMPLOYEES):
        employee.status = sample[5]
    db.session.add(ActivityLog(category="employee", description="Sample data was loaded"))
    db.session.commit()
    return True


def initialise(app, sample=True, reset=False):
    with app.app_context():
        if reset:
            db.drop_all()
        db.create_all()
        created_admin = create_admin()
        create_salary_rules(app)
        created_sample = create_sample_data() if sample else False
    return created_admin, created_sample


def main():
    parser = argparse.ArgumentParser(description="Initialise the payroll database.")
    parser.add_argument("--no-sample", action="store_true", help="skip demonstration records")
    parser.add_argument("--reset", action="store_true", help="DELETE all data first")
    args = parser.parse_args()
    created_admin, created_sample = initialise(create_app(), not args.no_sample, args.reset)

    print("Database is ready.")
    if created_admin:
        print(f"Default admin  ->  username: {DEFAULT_ADMIN['username']}   "
              f"password: {DEFAULT_ADMIN['password']}")
    else:
        print("An admin account already exists; it was not changed.")
    if created_sample:
        print(f"Sample employees  ->  EMP0001 ... EMP0009   password: {SAMPLE_PASSWORD}")
    print("Start the application with:  python app.py")


if __name__ == "__main__":
    main()
```


## `tests/__init__.py`

*(empty file)*


## `tests/conftest.py`

```python
"""Shared fixtures. Tests use an in-memory database, never instance/payroll.db."""
from datetime import date, timedelta
from decimal import Decimal

import pytest

from app import create_app
from config import TestConfig
from extensions import db
from init_db import create_admin, create_salary_rules
from models import Attendance, Employee
from utils import month_bounds, previous_month, working_days_between

PASSWORD = "Employee@123"


@pytest.fixture
def app(tmp_path):
    class LocalConfig(TestConfig):
        PAYSLIP_DIR = tmp_path / "payslips"

    app = create_app(LocalConfig)
    with app.app_context():
        db.create_all()
        create_admin()
        create_salary_rules(app)
    yield app
    with app.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture
def last_month():
    return previous_month(date.today().year, date.today().month)


@pytest.fixture
def make_employee(app):
    def factory(number=1, **overrides):
        with app.app_context():
            values = dict(
                employee_code=f"EMP{number:04d}", name=f"Test Person {chr(64 + number)}",
                email=f"person{number}@example.com", phone="9876543210",
                department="Engineering", designation="Developer",
                joining_date=date.today() - timedelta(days=400),
                basic_salary=Decimal("30000"), status="active")
            values.update(overrides)
            employee = Employee(**values)
            employee.set_password(PASSWORD)
            db.session.add(employee)
            db.session.commit()
            return employee.id
    return factory


@pytest.fixture
def mark_month(app):
    """Mark every working day of a month; `special` maps day index to status."""
    def factory(employee_id, year, month, special=None):
        with app.app_context():
            days = working_days_between(*month_bounds(year, month))
            for index, day in enumerate(days):
                db.session.add(Attendance(
                    employee_id=employee_id, date=day,
                    status=(special or {}).get(index, "present")))
            db.session.commit()
            return days
    return factory


@pytest.fixture
def admin_client(app):
    client = app.test_client()
    response = client.post("/login", data={"identifier": "admin", "password": "Admin@123"})
    assert response.status_code == 302
    return client


@pytest.fixture
def employee_client(app):
    def factory(identifier="EMP0001", password=PASSWORD):
        client = app.test_client()
        client.post("/employee/login", data={"identifier": identifier, "password": password})
        return client
    return factory
```


## `tests/test_salary_calculator.py`

```python
"""Hand-calculated salary examples."""
from datetime import date, timedelta
from decimal import Decimal
from types import SimpleNamespace

import pytest

from services.payslip_generator import amount_in_words
from services.salary_calculator import (AttendanceSummary, PayrollError, calculate_salary,
                                        summarise_attendance)
from utils import format_money


def rule(code, kind, method, value, ceiling=None):
    return SimpleNamespace(code=code, label=code, kind=kind, calc_method=method,
                           value=Decimal(value),
                           max_amount=Decimal(ceiling) if ceiling else None)


RULES = [
    rule("HRA", "earning", "percent", "20"), rule("DA", "earning", "percent", "10"),
    rule("MEDICAL", "earning", "fixed", "1250"), rule("TRAVEL", "earning", "fixed", "1600"),
    rule("PF", "deduction", "percent", "12", "1800"), rule("PT", "deduction", "fixed", "200"),
]


def test_full_month():
    # 30000 + 6000 + 3000 + 1250 + 1600 = 41850; PF capped at 1800; PT 200
    result = calculate_salary(30000, RULES, AttendanceSummary(working_days=26))
    assert result.gross_salary == Decimal("41850.00")
    assert result.total_deductions == Decimal("2000.00")
    assert result.net_salary == Decimal("39850.00")


def test_bonus_and_other_deduction():
    result = calculate_salary(30000, RULES, AttendanceSummary(working_days=26),
                              bonus=5000, other_deduction=Decimal("750.50"))
    assert result.gross_salary == Decimal("46850.00")
    assert result.net_salary == Decimal("44099.50")


def test_loss_of_pay_and_prorated_pf():
    summary = AttendanceSummary(working_days=25, unpaid_leave_days=2, absent_days=0.5)
    result = calculate_salary(10000, RULES, summary)
    # fixed pay = 10000+2000+1000+1250+1600 = 15850; LOP = 15850*2.5/25 = 1585
    assert result.amount_of("LOP") == Decimal("1585.00")
    # earned basic = 10000*22.5/25 = 9000; PF = 1080
    assert result.amount_of("PF") == Decimal("1080.00")
    assert result.net_salary == Decimal("15850") - 1585 - 1080 - 200


def test_bonus_is_not_reduced_by_loss_of_pay():
    summary = AttendanceSummary(working_days=20, absent_days=20)
    result = calculate_salary(20000, RULES, summary, bonus=1000)
    assert result.net_salary == Decimal("1000.00")  # fixed deductions waived
    assert result.amount_of("PT") == 0


def test_whole_month_unpaid_gives_zero_not_negative():
    summary = AttendanceSummary(working_days=26, unpaid_leave_days=26)
    assert calculate_salary(33333, RULES, summary).net_salary == Decimal("0.00")


def test_rounding_half_up():
    result = calculate_salary("10000.05", [rule("HRA", "earning", "percent", "10")],
                              AttendanceSummary(working_days=26))
    assert result.amount_of("HRA") == Decimal("1000.01")


@pytest.mark.parametrize("kwargs", [
    {"bonus": -1}, {"other_deduction": -1}, {"other_deduction": 10_00_000}])
def test_invalid_amounts_rejected(kwargs):
    with pytest.raises(PayrollError):
        calculate_salary(30000, RULES, AttendanceSummary(working_days=26), **kwargs)


def test_zero_working_days_rejected():
    with pytest.raises(PayrollError):
        calculate_salary(30000, RULES, AttendanceSummary(working_days=0))


def test_attendance_classification_adds_up():
    days = [date(2026, 3, 2) + timedelta(days=i) for i in range(9)]
    attendance = {days[1]: "present", days[2]: "half_day", days[3]: "absent",
                  days[4]: "absent", days[6]: "half_day", days[7]: "present"}
    leaves = [(days[4], days[5], True), (days[6], days[7], False)]
    s = summarise_attendance(days, days[1], attendance, leaves, "unpaid")
    assert s.not_employed_days == 1
    assert s.present_days == 3       # 1 + 0.5 + 0.5 + 1 (work beats leave)
    assert s.absent_days == 1.5      # one absence + unexplained half
    assert s.paid_leave_days == 2    # leave overrides an absent mark
    assert s.unpaid_leave_days == 0.5
    assert s.unmarked_days == 1
    total = (s.present_days + s.absent_days + s.paid_leave_days + s.unpaid_leave_days
             + s.not_employed_days + s.unmarked_days)
    assert total == s.working_days == 9
    assert s.lop_days == 1.5 + 0.5 + 1 + 1


def test_formatting():
    assert format_money(Decimal("12345678.5")) == "1,23,45,678.50"
    assert format_money(999) == "999.00"
    assert amount_in_words(Decimal("39850.00")) == (
        "Rupees Thirty Nine Thousand Eight Hundred Fifty Only")
    assert amount_in_words(Decimal("100000.25")) == "Rupees One Lakh and Twenty Five Paise Only"
    assert amount_in_words(0) == "Rupees Zero Only"
```


## `tests/test_app.py`

```python
"""End-to-end tests through the web pages."""
import csv
import io
import re
from datetime import date, timedelta
from decimal import Decimal

import pytest
from pypdf import PdfReader

from app import create_app
from config import TestConfig
from extensions import db
from init_db import initialise
from models import (Attendance, Employee, LeaveRequest, Payroll, PayrollItem,
                    SalaryComponent)
from utils import date_range, is_working_day

ADMIN_PAGES = [
    "/admin/dashboard", "/admin/employees/", "/admin/employees/add", "/admin/attendance/mark",
    "/admin/attendance/monthly", "/admin/leaves/", "/admin/leaves/?status=all",
    "/admin/payroll/", "/admin/payroll/generate", "/admin/payroll/rules",
    "/admin/payroll/rules/new", "/admin/reports/", "/admin/reports/payroll",
    "/admin/reports/salary", "/admin/reports/attendance", "/admin/reports/leave",
    "/account/password",
]
EMPLOYEE_PAGES = ["/employee/", "/employee/profile", "/employee/attendance",
                  "/employee/leaves", "/employee/salary", "/account/password"]

NEW_EMPLOYEE = {
    "name": "Neha Kapoor", "email": "Neha@Example.com", "phone": "9812345678",
    "department": "Finance", "designation": "Analyst", "joining_date": "2025-01-15",
    "basic_salary": "25000", "status": "active", "password": "Welcome@123",
}


def query(app, statement):
    with app.app_context():
        return db.session.scalars(statement).all()


def get_one(app, model, record_id):
    with app.app_context():
        return db.session.get(model, record_id)


def next_working_day(app, start):
    with app.app_context():
        while not is_working_day(start):
            start += timedelta(days=1)
    return start


# ---------- empty database ------------------------------------------------

def test_every_admin_page_works_with_empty_database(admin_client):
    for url in ADMIN_PAGES:
        assert admin_client.get(url).status_code == 200, url
    for kind in ("payroll", "salary", "attendance", "leave"):
        assert admin_client.get(f"/admin/reports/{kind}?export=csv").status_code == 200


def test_every_employee_page_works_without_records(make_employee, employee_client):
    make_employee(1)
    client = employee_client()
    for url in EMPLOYEE_PAGES:
        assert client.get(url).status_code == 200, url


def test_sample_data(tmp_path):
    class SeedConfig(TestConfig):
        PAYSLIP_DIR = tmp_path

    app = create_app(SeedConfig)
    assert initialise(app) == (True, True)
    assert initialise(app) == (False, False)  # safe to run twice
    client = app.test_client()
    client.post("/login", data={"identifier": "admin", "password": "Admin@123"})
    for url in ADMIN_PAGES + ["/admin/employees/1", "/admin/payroll/1", "/admin/payroll/1/payslip"]:
        assert client.get(url).status_code == 200, url
    # The previous month is ready to be generated for all nine active employees.
    page = client.get("/admin/payroll/generate").get_data(as_text=True)
    ids = re.findall(r'name="employee_ids" value="(\d+)"', page)
    assert len(ids) == 9


# ---------- authentication and access control ------------------------------

def test_passwords_are_hashed(app, make_employee):
    make_employee(1)
    with app.app_context():
        employee = db.session.scalar(db.select(Employee))
        assert employee.password_hash != "Employee@123"
        assert employee.check_password("Employee@123")


def test_anonymous_users_are_redirected(app):
    client = app.test_client()
    for url in ADMIN_PAGES + EMPLOYEE_PAGES:
        response = client.get(url)
        assert response.status_code == 302 and "login" in response.location, url


def test_roles_are_separated(admin_client, make_employee, employee_client):
    make_employee(1)
    client = employee_client()
    for url in ADMIN_PAGES[:-1]:
        assert client.get(url).status_code == 403, url
    assert client.post("/admin/employees/1/delete").status_code == 403
    for url in EMPLOYEE_PAGES[:-1]:
        assert admin_client.get(url).status_code == 403, url


def test_wrong_password_and_inactive_account(app, make_employee, employee_client):
    client = app.test_client()
    page = client.post("/login", data={"identifier": "admin", "password": "nope"})
    assert b"Invalid username or password" in page.data
    make_employee(1, status="inactive")
    assert employee_client().get("/employee/").status_code == 302


def test_deactivation_ends_open_session(app, make_employee, employee_client):
    employee_id = make_employee(1)
    client = employee_client()
    assert client.get("/employee/").status_code == 200
    with app.app_context():
        db.session.get(Employee, employee_id).status = "inactive"
        db.session.commit()
    assert client.get("/employee/").status_code == 302


def test_logout_requires_post_and_ends_session(admin_client):
    assert admin_client.get("/logout").status_code == 405
    admin_client.post("/logout")
    assert admin_client.get("/admin/dashboard").status_code == 302


def test_open_redirect_blocked(app):
    for target in ("https://evil.example", "//evil.example", "/\\evil.example"):
        response = app.test_client().post(
            "/login", query_string={"next": target},
            data={"identifier": "admin", "password": "Admin@123"})
        assert response.location == "/", target


def test_password_change_signs_out_other_sessions(app, make_employee, employee_client):
    make_employee(1)
    first, second = employee_client(), employee_client()
    response = first.post("/account/password", data={
        "current_password": "Employee@123", "new_password": "Changed@456",
        "confirm_password": "Changed@456"})
    assert response.status_code == 302
    assert first.get("/employee/").status_code == 200
    assert second.get("/employee/").status_code == 302
    assert employee_client(password="Changed@456").get("/employee/").status_code == 200


def test_csrf_is_enforced(tmp_path):
    class CsrfConfig(TestConfig):
        WTF_CSRF_ENABLED = True

    app = create_app(CsrfConfig)
    initialise(app, sample=False)
    client = app.test_client()
    data = {"identifier": "admin", "password": "Admin@123"}
    assert client.post("/login", data=data).status_code == 400
    page = client.get("/login").get_data(as_text=True)
    data["csrf_token"] = re.search(r'name="csrf_token" type="hidden" value="([^"]+)"', page)[1]
    assert client.post("/login", data=data).status_code == 302
    assert client.post("/admin/payroll/generate", data={}).status_code == 400


def test_security_headers_and_404(admin_client):
    response = admin_client.get("/admin/dashboard")
    assert response.headers["Cache-Control"] == "no-store"
    assert "default-src 'self'" in response.headers["Content-Security-Policy"]
    assert admin_client.get("/admin/employees/999").status_code == 404
    assert admin_client.get("/admin/reports/unknown").status_code == 404


# ---------- employees --------------------------------------------------------

def test_employee_crud_and_search(app, admin_client):
    response = admin_client.post("/admin/employees/add", data=NEW_EMPLOYEE)
    assert response.status_code == 302
    employee = query(app, db.select(Employee))[0]
    assert employee.employee_code == "EMP0001" and employee.email == "neha@example.com"
    assert employee.basic_salary == Decimal("25000.00")

    changed = {**NEW_EMPLOYEE, "designation": "Senior Analyst", "password": ""}
    assert admin_client.post("/admin/employees/1/edit", data=changed).status_code == 302
    updated = get_one(app, Employee, 1)
    assert updated.designation == "Senior Analyst"
    assert updated.password_hash == employee.password_hash

    assert b"Neha Kapoor" in admin_client.get("/admin/employees/?q=neha&department=Finance").data
    assert b"Neha Kapoor" not in admin_client.get("/admin/employees/?q=%25").data
    assert b"Neha Kapoor" not in admin_client.get("/admin/employees/?status=inactive").data

    assert admin_client.post("/admin/employees/1/delete").status_code == 302
    assert query(app, db.select(Employee)) == []
    # IDs are never reused.
    admin_client.post("/admin/employees/add", data=NEW_EMPLOYEE)
    assert query(app, db.select(Employee.employee_code)) == ["EMP0002"]


@pytest.mark.parametrize("field,value", [
    ("name", "<script>"), ("email", "not-an-email"), ("phone", "12ab"),
    ("department", "Nowhere"), ("basic_salary", "-5"), ("basic_salary", "NaN"),
    ("joining_date", "2999-01-01"), ("password", "short"), ("password", ""),
])
def test_employee_validation(app, admin_client, field, value):
    response = admin_client.post("/admin/employees/add", data={**NEW_EMPLOYEE, field: value})
    assert response.status_code == 200
    assert query(app, db.select(Employee)) == []


def test_duplicate_email_rejected(app, admin_client):
    admin_client.post("/admin/employees/add", data=NEW_EMPLOYEE)
    response = admin_client.post("/admin/employees/add", data=NEW_EMPLOYEE)
    assert b"already uses this email" in response.data
    assert len(query(app, db.select(Employee))) == 1


# ---------- attendance -------------------------------------------------------

def test_attendance_is_never_duplicated(app, admin_client, make_employee):
    make_employee(1)
    day = next_working_day(app, date.today() - timedelta(days=10))
    url = f"/admin/attendance/mark?date={day}"
    admin_client.post(url, data={"status_1": "present"})
    admin_client.post(url, data={"status_1": "half_day"})
    assert query(app, db.select(Attendance.status)) == ["half_day"]
    admin_client.post(url, data={"status_1": ""})
    assert query(app, db.select(Attendance)) == []


def test_database_rejects_duplicate_attendance(app, make_employee):
    make_employee(1)
    with app.app_context():
        for _ in range(2):
            db.session.add(Attendance(employee_id=1, date=date(2026, 1, 5), status="present"))
        with pytest.raises(Exception, match="UNIQUE"):
            db.session.commit()


def test_future_and_invalid_attendance_ignored(app, admin_client, make_employee):
    make_employee(1)
    future = date.today() + timedelta(days=3)
    admin_client.post(f"/admin/attendance/mark?date={future}", data={"status_1": "present"})
    day = next_working_day(app, date.today() - timedelta(days=10))
    admin_client.post(f"/admin/attendance/mark?date={day}",
                      data={"status_1": "sleeping", "status_99": "present"})
    assert query(app, db.select(Attendance)) == []


def test_fill_month(app, admin_client, make_employee, last_month):
    make_employee(1)
    year, month = last_month
    admin_client.post(f"/admin/attendance/fill?year={year}&month={month}")
    first = len(query(app, db.select(Attendance)))
    admin_client.post(f"/admin/attendance/fill?year={year}&month={month}")
    assert first >= 23 and len(query(app, db.select(Attendance))) == first


# ---------- leave ------------------------------------------------------------

def apply(client, start, end, kind="casual"):
    return client.post("/employee/leaves", data={
        "leave_type": kind, "start_date": start.isoformat(), "end_date": end.isoformat(),
        "reason": "Family function"}, follow_redirects=True)


def test_leave_workflow(app, admin_client, make_employee, employee_client):
    make_employee(1)
    client = employee_client()
    day = next_working_day(app, date.today() + timedelta(days=5))
    assert b"submitted for approval" in apply(client, day, day).data
    assert b"overlap" in apply(client, day, day).data
    assert b"before the start date" in apply(client, day, day - timedelta(days=1)).data
    assert b"Test Person A" in admin_client.get("/admin/leaves/").data

    admin_client.post("/admin/leaves/1/review",
                      data={"action": "approve", "admin_remarks": "Enjoy"})
    leave = get_one(app, LeaveRequest, 1)
    assert leave.status == "approved" and leave.admin_remarks == "Enjoy"
    # A decided request cannot be changed again.
    admin_client.post("/admin/leaves/1/review", data={"action": "reject"})
    client.post("/employee/leaves/1/cancel")
    assert get_one(app, LeaveRequest, 1).status == "approved"


def test_leave_reject_and_cancel(app, admin_client, make_employee, employee_client):
    make_employee(1)
    client = employee_client()
    first = next_working_day(app, date.today() + timedelta(days=5))
    second = next_working_day(app, first + timedelta(days=3))
    apply(client, first, first)
    apply(client, second, second)
    admin_client.post("/admin/leaves/1/review", data={"action": "reject"})
    client.post("/employee/leaves/2/cancel")
    assert query(app, db.select(LeaveRequest.status).order_by(LeaveRequest.id)) == [
        "rejected", "cancelled"]


# ---------- payroll ------------------------------------------------------------

def generate(client, year, month, **extra):
    return client.post(f"/admin/payroll/generate?year={year}&month={month}",
                       data={"employee_ids": ["1"], **extra}, follow_redirects=True)


def test_payroll_blocked_until_attendance_complete(app, admin_client, make_employee, last_month):
    make_employee(1)
    response = generate(admin_client, *last_month)
    assert b"Attendance is not marked" in response.data
    assert query(app, db.select(Payroll)) == []


def test_future_month_blocked(app, admin_client, make_employee):
    make_employee(1)
    response = generate(admin_client, date.today().year + 1, 1)
    assert b"future month" in response.data


def test_payroll_lifecycle(app, admin_client, make_employee, mark_month, last_month,
                           employee_client):
    make_employee(1)
    year, month = last_month
    days = mark_month(1, year, month, {0: "absent", 1: "half_day"})
    generate(admin_client, year, month, bonus_1="1000", other_1="100")
    payroll = query(app, db.select(Payroll))[0]
    fixed = Decimal("41850")
    lop = (fixed * Decimal("1.5") / len(days)).quantize(Decimal("0.01"))
    assert payroll.lop_days == 1.5
    assert payroll.gross_salary == fixed + 1000
    assert payroll.net_salary == payroll.gross_salary - payroll.total_deductions
    assert payroll.total_deductions == lop + Decimal("1800") + 200 + 100

    # duplicates are refused
    assert b"already exists" in generate(admin_client, year, month).data
    assert len(query(app, db.select(Payroll))) == 1

    # attendance and leave for a payrolled month are locked
    admin_client.post(f"/admin/attendance/mark?date={days[0]}", data={"status_1": "present"})
    assert query(app, db.select(Attendance.status).filter_by(date=days[0])) == ["absent"]
    if days[-1] >= date.today() - timedelta(days=30):
        page = apply(employee_client(), days[-1], days[-1])
        assert b"already been generated" in page.data

    # later changes to salary or rules do not rewrite history
    with app.app_context():
        db.session.get(Employee, 1).basic_salary = Decimal("99999")
        db.session.commit()
    assert get_one(app, Payroll, 1).net_salary == payroll.net_salary

    admin_client.post("/admin/payroll/1/pay", data={"payment_date": date.today().isoformat()})
    assert get_one(app, Payroll, 1).status == "paid"
    admin_client.post("/admin/payroll/1/delete")
    assert get_one(app, Payroll, 1) is not None  # paid records are protected

    response = admin_client.get("/admin/payroll/1/payslip")
    assert response.mimetype == "application/pdf"
    reader = PdfReader(io.BytesIO(response.data))
    assert len(reader.pages) == 1
    text = reader.pages[0].extract_text()
    for expected in ("SALARY SLIP", "Your Company", "LOGO", "EMP0001", "NET SALARY",
                     "Total Deductions", "Payment date"):
        assert expected in text, expected
    assert list(app.config["PAYSLIP_DIR"].glob("*.pdf"))


def test_delete_unpaid_payroll_and_cascade(app, admin_client, make_employee, mark_month, last_month):
    make_employee(1)
    mark_month(1, *last_month)
    generate(admin_client, *last_month)
    admin_client.post("/admin/payroll/1/delete")
    assert query(app, db.select(Payroll)) == [] and query(app, db.select(PayrollItem)) == []
    generate(admin_client, *last_month)
    admin_client.get("/admin/payroll/1/payslip")
    admin_client.post("/admin/employees/1/delete")
    for model in (Payroll, PayrollItem, Attendance):
        assert query(app, db.select(model)) == []
    assert not list(app.config["PAYSLIP_DIR"].glob("*.pdf"))


@pytest.mark.parametrize("bonus", ["abc", "-1", "NaN", "Infinity", "999999999"])
def test_bad_bonus_rejected(app, admin_client, make_employee, mark_month, last_month, bonus):
    make_employee(1)
    mark_month(1, *last_month)
    assert generate(admin_client, *last_month, bonus_1=bonus).status_code == 200
    assert query(app, db.select(Payroll)) == []


def test_unpaid_leave_reduces_salary(app, admin_client, make_employee, last_month, mark_month):
    make_employee(1)
    year, month = last_month
    days = mark_month(1, year, month)
    with app.app_context():
        db.session.execute(db.delete(Attendance).where(Attendance.date == days[2]))
        db.session.add(LeaveRequest(employee_id=1, leave_type="unpaid", start_date=days[2],
                                    end_date=days[2], days=1, reason="Personal",
                                    status="approved"))
        db.session.commit()
    generate(admin_client, year, month)
    payroll = query(app, db.select(Payroll))[0]
    assert payroll.unpaid_leave_days == 1 and payroll.lop_days == 1


def test_salary_rules_crud(app, admin_client):
    data = {"code": "special", "label": "Special Allowance", "kind": "earning",
            "calc_method": "fixed", "value": "500", "max_amount": "", "is_active": "y"}
    assert admin_client.post("/admin/payroll/rules/new", data=data).status_code == 302
    assert b"already exists" in admin_client.post("/admin/payroll/rules/new", data=data).data
    new_id = query(app, db.select(SalaryComponent.id).filter_by(code="SPECIAL"))[0]
    admin_client.post(f"/admin/payroll/rules/{new_id}/edit", data={**data, "value": "700"})
    assert get_one(app, SalaryComponent, new_id).value == Decimal("700.00")
    admin_client.post(f"/admin/payroll/rules/{new_id}/delete")
    assert get_one(app, SalaryComponent, new_id) is None

    # Built-in rules: numbers editable, identity fixed, deletion refused.
    admin_client.post("/admin/payroll/rules/1/edit", data={
        "code": "HACK", "label": "HRA", "calc_method": "percent", "value": "25"})
    hra = get_one(app, SalaryComponent, 1)
    assert (hra.code, hra.kind, hra.value, hra.is_active) == ("HRA", "earning", 25, False)
    admin_client.post("/admin/payroll/rules/1/delete")
    assert get_one(app, SalaryComponent, 1) is not None
    too_high = {**data, "code": "BIG", "calc_method": "percent", "value": "150"}
    assert b"cannot exceed 100" in admin_client.post("/admin/payroll/rules/new", data=too_high).data


# ---------- employee isolation and reports ------------------------------------

def test_employee_cannot_reach_others(app, admin_client, make_employee, mark_month,
                                      last_month, employee_client):
    make_employee(1)
    make_employee(2)
    mark_month(2, *last_month)
    admin_client.post("/admin/payroll/generate?year=%d&month=%d" % last_month,
                      data={"employee_ids": ["2"]})
    day = next_working_day(app, date.today() + timedelta(days=5))
    apply(employee_client("EMP0002"), day, day)

    intruder = employee_client("EMP0001")
    assert intruder.get("/employee/salary/1").status_code == 404
    assert intruder.get("/employee/salary/1/payslip").status_code == 404
    assert intruder.post("/employee/leaves/1/cancel").status_code == 404
    assert intruder.get("/admin/payroll/1/payslip").status_code == 403
    for url in EMPLOYEE_PAGES:
        assert b"person2@example.com" not in intruder.get(url).data

    owner = employee_client("person2@example.com")
    assert owner.get("/employee/salary/1").status_code == 200
    assert owner.get("/employee/salary/1/payslip").mimetype == "application/pdf"


def test_reports_filter_and_csv(app, admin_client, make_employee, mark_month, last_month):
    make_employee(1, name="Asha Rao")
    make_employee(2, name="Bina Roy", department="Sales")
    year, month = last_month
    mark_month(1, year, month)
    mark_month(2, year, month)
    admin_client.post(f"/admin/payroll/generate?year={year}&month={month}",
                      data={"employee_ids": ["1", "2"]})
    for kind in ("payroll", "salary", "attendance"):
        url = f"/admin/reports/{kind}?year={year}&month={month}&department=Sales"
        page = admin_client.get(url).get_data(as_text=True)
        assert "<td>Bina Roy</td>" in page and "<td>Asha Rao</td>" not in page
        response = admin_client.get(url + "&export=csv")
        rows = list(csv.reader(io.StringIO(response.data.decode("utf-8-sig"))))
        assert response.mimetype == "text/csv" and len(rows) == 2 and rows[1][1] == "Bina Roy"
    assert "Total" in admin_client.get(
        f"/admin/reports/payroll?year={year}&month={month}").get_data(as_text=True)


def test_odd_query_strings_and_pagination(admin_client, make_employee):
    for number in range(1, 13):
        make_employee(number)
    junk = "?_method=x&endpoint=y&a-b=1&_external=1"
    for url in ("/admin/employees/", "/admin/reports/payroll", "/admin/leaves/"):
        assert admin_client.get(url + junk).status_code == 200, url
    second = admin_client.get("/admin/employees/?q=Test&page=2").data
    assert b"Showing 11" in second and b"q=Test&amp;page=1" in second


def test_extreme_input_never_crashes(admin_client):
    huge = "9" * 25
    for url in (f"/admin/employees/{huge}", f"/admin/payroll/?year={huge}"):
        assert admin_client.get(url).status_code in (400, 404), url
    response = admin_client.post("/admin/payroll/rules/new", data={
        "code": "ODD", "label": "Odd rule", "kind": "earning", "calc_method": "percent",
        "value": "NaN"})
    assert response.status_code == 200


def test_payslip_with_company_logo(app, admin_client, make_employee, mark_month,
                                   last_month, tmp_path):
    from PIL import Image

    logo = tmp_path / "logo.png"
    Image.new("RGB", (120, 60), "navy").save(logo)
    app.config["COMPANY_LOGO_PATH"] = logo
    make_employee(1, name="Anne O'Neil-Rao")
    mark_month(1, *last_month)
    generate(admin_client, *last_month)
    response = admin_client.get("/admin/payroll/1/payslip")
    page = PdfReader(io.BytesIO(response.data)).pages[0]
    assert "LOGO" not in page.extract_text() and len(page.images) == 1


def test_csv_formula_injection_neutralised(app, admin_client, make_employee):
    make_employee(1)
    with app.app_context():
        db.session.add(LeaveRequest(
            employee_id=1, leave_type="casual", start_date=date.today(), end_date=date.today(),
            days=1, reason='=HYPERLINK("http://bad")'))
        db.session.commit()
    data = admin_client.get("/admin/reports/leave?export=csv").data.decode("utf-8-sig")
    assert "'=HYPERLINK" in data
```
