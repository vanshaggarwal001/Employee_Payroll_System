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
