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
