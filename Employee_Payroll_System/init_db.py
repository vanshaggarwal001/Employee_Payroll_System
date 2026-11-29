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
