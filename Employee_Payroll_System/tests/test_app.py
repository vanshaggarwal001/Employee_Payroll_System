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
