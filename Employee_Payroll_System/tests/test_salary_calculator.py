"""Hand-calculated salary examples."""
from datetime import date, timedelta
from decimal import Decimal
from types import SimpleNamespace

import pytest

from services.payslip_generator import amount_in_words
from services.salary_calculator import (AttendanceSummary, PayrollError, calculate_salary,
                                        summarise_attendance)
from utils import format_money


def rule(code, kind, method, value, ceiling=None):
    return SimpleNamespace(code=code, label=code, kind=kind, calc_method=method,
                           value=Decimal(value),
                           max_amount=Decimal(ceiling) if ceiling else None)


RULES = [
    rule("HRA", "earning", "percent", "20"), rule("DA", "earning", "percent", "10"),
    rule("MEDICAL", "earning", "fixed", "1250"), rule("TRAVEL", "earning", "fixed", "1600"),
    rule("PF", "deduction", "percent", "12", "1800"), rule("PT", "deduction", "fixed", "200"),
]


def test_full_month():
    # 30000 + 6000 + 3000 + 1250 + 1600 = 41850; PF capped at 1800; PT 200
    result = calculate_salary(30000, RULES, AttendanceSummary(working_days=26))
    assert result.gross_salary == Decimal("41850.00")
    assert result.total_deductions == Decimal("2000.00")
    assert result.net_salary == Decimal("39850.00")


def test_bonus_and_other_deduction():
    result = calculate_salary(30000, RULES, AttendanceSummary(working_days=26),
                              bonus=5000, other_deduction=Decimal("750.50"))
    assert result.gross_salary == Decimal("46850.00")
    assert result.net_salary == Decimal("44099.50")


def test_loss_of_pay_and_prorated_pf():
    summary = AttendanceSummary(working_days=25, unpaid_leave_days=2, absent_days=0.5)
    result = calculate_salary(10000, RULES, summary)
    # fixed pay = 10000+2000+1000+1250+1600 = 15850; LOP = 15850*2.5/25 = 1585
    assert result.amount_of("LOP") == Decimal("1585.00")
    # earned basic = 10000*22.5/25 = 9000; PF = 1080
    assert result.amount_of("PF") == Decimal("1080.00")
    assert result.net_salary == Decimal("15850") - 1585 - 1080 - 200


def test_bonus_is_not_reduced_by_loss_of_pay():
    summary = AttendanceSummary(working_days=20, absent_days=20)
    result = calculate_salary(20000, RULES, summary, bonus=1000)
    assert result.net_salary == Decimal("1000.00")  # fixed deductions waived
    assert result.amount_of("PT") == 0


def test_whole_month_unpaid_gives_zero_not_negative():
    summary = AttendanceSummary(working_days=26, unpaid_leave_days=26)
    assert calculate_salary(33333, RULES, summary).net_salary == Decimal("0.00")


def test_rounding_half_up():
    result = calculate_salary("10000.05", [rule("HRA", "earning", "percent", "10")],
                              AttendanceSummary(working_days=26))
    assert result.amount_of("HRA") == Decimal("1000.01")


@pytest.mark.parametrize("kwargs", [
    {"bonus": -1}, {"other_deduction": -1}, {"other_deduction": 10_00_000}])
def test_invalid_amounts_rejected(kwargs):
    with pytest.raises(PayrollError):
        calculate_salary(30000, RULES, AttendanceSummary(working_days=26), **kwargs)


def test_zero_working_days_rejected():
    with pytest.raises(PayrollError):
        calculate_salary(30000, RULES, AttendanceSummary(working_days=0))


def test_attendance_classification_adds_up():
    days = [date(2026, 3, 2) + timedelta(days=i) for i in range(9)]
    attendance = {days[1]: "present", days[2]: "half_day", days[3]: "absent",
                  days[4]: "absent", days[6]: "half_day", days[7]: "present"}
    leaves = [(days[4], days[5], True), (days[6], days[7], False)]
    s = summarise_attendance(days, days[1], attendance, leaves, "unpaid")
    assert s.not_employed_days == 1
    assert s.present_days == 3       # 1 + 0.5 + 0.5 + 1 (work beats leave)
    assert s.absent_days == 1.5      # one absence + unexplained half
    assert s.paid_leave_days == 2    # leave overrides an absent mark
    assert s.unpaid_leave_days == 0.5
    assert s.unmarked_days == 1
    total = (s.present_days + s.absent_days + s.paid_leave_days + s.unpaid_leave_days
             + s.not_employed_days + s.unmarked_days)
    assert total == s.working_days == 9
    assert s.lop_days == 1.5 + 0.5 + 1 + 1


def test_formatting():
    assert format_money(Decimal("12345678.5")) == "1,23,45,678.50"
    assert format_money(999) == "999.00"
    assert amount_in_words(Decimal("39850.00")) == (
        "Rupees Thirty Nine Thousand Eight Hundred Fifty Only")
    assert amount_in_words(Decimal("100000.25")) == "Rupees One Lakh and Twenty Five Paise Only"
    assert amount_in_words(0) == "Rupees Zero Only"
