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
