"""Pure salary arithmetic (no database or Flask code, so it is easy to test).

Rules (see README "Payroll assumptions"):
  * Gross salary      = basic + allowances + bonus
  * Loss of pay (LOP) = (basic + allowances) x LOP days / working days
  * Percentage deductions (e.g. PF) use the basic salary actually earned.
  * Fixed deductions are waived when the whole month is loss of pay.
  * Net salary        = gross salary - total deductions (never negative)
Every line is rounded to 2 decimals; totals are sums of the rounded lines.
"""
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal

ZERO = Decimal("0.00")
HUNDRED = Decimal("100")


class PayrollError(Exception):
    """A business rule prevents the payroll from being calculated."""


def money(value):
    return Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


@dataclass
class AttendanceSummary:
    """How each working day of one month was spent. Half days count as 0.5."""

    working_days: int = 0
    present_days: float = 0.0
    absent_days: float = 0.0
    half_days: int = 0
    paid_leave_days: float = 0.0
    unpaid_leave_days: float = 0.0
    not_employed_days: float = 0.0  # working days before the joining date
    unmarked_days: float = 0.0
    unmarked_policy: str = "block"

    @property
    def lop_days(self):
        total = self.absent_days + self.unpaid_leave_days + self.not_employed_days
        if self.unmarked_policy == "unpaid":
            total += self.unmarked_days
        return total


def summarise_attendance(working_days, joining_date, attendance, leaves, unmarked_policy="block"):
    """Classify each working day.

    working_days: list of dates
    attendance:   {date: "present" | "absent" | "half_day"}
    leaves:       iterable of (start_date, end_date, is_paid) for APPROVED leave

    Priority: worked time recorded in attendance, then approved leave, then
    the absent mark.
    """
    leaves = list(leaves)
    summary = AttendanceSummary(working_days=len(working_days), unmarked_policy=unmarked_policy)
    for day in working_days:
        if day < joining_date:
            summary.not_employed_days += 1
            continue
        status = attendance.get(day)
        leave_paid = next((paid for start, end, paid in leaves if start <= day <= end), None)

        if status == "present":
            summary.present_days += 1
        elif status == "half_day":
            summary.half_days += 1
            summary.present_days += 0.5
            if leave_paid is None:
                summary.absent_days += 0.5
            elif leave_paid:
                summary.paid_leave_days += 0.5
            else:
                summary.unpaid_leave_days += 0.5
        elif leave_paid is not None:
            if leave_paid:
                summary.paid_leave_days += 1
            else:
                summary.unpaid_leave_days += 1
        elif status == "absent":
            summary.absent_days += 1
        else:
            summary.unmarked_days += 1
    return summary


@dataclass
class SalaryLine:
    kind: str
    code: str
    label: str
    amount: Decimal


@dataclass
class SalaryResult:
    lines: list = field(default_factory=list)

    def _total(self, kind):
        return sum((line.amount for line in self.lines if line.kind == kind), ZERO)

    @property
    def gross_salary(self):
        return self._total("earning")

    @property
    def total_deductions(self):
        return self._total("deduction")

    @property
    def net_salary(self):
        return self.gross_salary - self.total_deductions

    def amount_of(self, code):
        return sum((line.amount for line in self.lines if line.code == code), ZERO)


def component_amount(rule, base):
    """Amount for one configurable rule (percent of base, or fixed)."""
    if rule.calc_method == "percent":
        amount = money(base * Decimal(str(rule.value)) / HUNDRED)
    else:
        amount = money(rule.value)
    if rule.max_amount is not None:
        amount = min(amount, money(rule.max_amount))
    return amount


def _line_label(rule):
    if rule.calc_method == "percent":
        return f"{rule.label} ({Decimal(str(rule.value)):f}% of basic)".replace(".00%", "%")
    return rule.label


def calculate_salary(basic_salary, rules, summary, bonus=ZERO, other_deduction=ZERO):
    """Return a SalaryResult for one employee and month.

    rules: objects with code, label, kind, calc_method, value, max_amount.
    """
    basic = money(basic_salary)
    bonus = money(bonus)
    other_deduction = money(other_deduction)
    if basic <= 0:
        raise PayrollError("Basic salary must be greater than zero.")
    if bonus < 0 or other_deduction < 0:
        raise PayrollError("Bonus and other deductions cannot be negative.")
    if summary.working_days <= 0:
        raise PayrollError("The month has no working days.")

    result = SalaryResult()
    result.lines.append(SalaryLine("earning", "BASIC", "Basic Salary", basic))
    for rule in rules:
        if rule.kind == "earning":
            amount = component_amount(rule, basic)
            if amount > 0:
                result.lines.append(SalaryLine("earning", rule.code, _line_label(rule), amount))
    fixed_pay = result.gross_salary  # basic + allowances
    if bonus > 0:
        result.lines.append(SalaryLine("earning", "BONUS", "Bonus", bonus))

    working = Decimal(summary.working_days)
    lop_days = min(Decimal(str(summary.lop_days)), working)
    lop_amount = money(fixed_pay * lop_days / working)
    if lop_amount > 0:
        result.lines.append(SalaryLine(
            "deduction", "LOP", f"Unpaid Leave / Loss of Pay ({summary.lop_days:g} days)", lop_amount))

    if lop_days < working:
        earned_basic = money(basic * (working - lop_days) / working)
        for rule in rules:
            if rule.kind == "deduction":
                amount = component_amount(rule, earned_basic)
                if amount > 0:
                    result.lines.append(
                        SalaryLine("deduction", rule.code, _line_label(rule), amount))
    if other_deduction > 0:
        result.lines.append(SalaryLine("deduction", "OTHER", "Other Deductions", other_deduction))

    if result.net_salary < 0:
        raise PayrollError("Total deductions exceed gross salary. Reduce the other deductions.")
    return result
