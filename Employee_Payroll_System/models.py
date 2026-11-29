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
