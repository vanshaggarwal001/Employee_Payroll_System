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
    app.run(host="0.0.0.0", port=5000, debug=True)
