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
