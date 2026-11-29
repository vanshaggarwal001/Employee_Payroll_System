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
