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
