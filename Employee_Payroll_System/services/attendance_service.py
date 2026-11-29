"""Attendance recording and monthly statistics."""
from datetime import date

from extensions import db
from models import Attendance, Employee, LeaveRequest
from services.payroll_service import locked_employee_ids
from utils import date_range, is_working_day, month_bounds

STATUSES = ("present", "absent", "half_day")


def approved_leave_ids_on(day):
    return set(db.session.scalars(db.select(LeaveRequest.employee_id).where(
        LeaveRequest.status == "approved",
        LeaveRequest.start_date <= day, LeaveRequest.end_date >= day)))


def active_employees_on(day):
    return db.session.scalars(
        db.select(Employee).where(Employee.status == "active", Employee.joining_date <= day)
        .order_by(Employee.name)).all()


def records_on(day):
    return {r.employee_id: r for r in db.session.scalars(
        db.select(Attendance).filter_by(date=day))}


def check_markable_date(day):
    """Return an error message, or None when attendance may be recorded."""
    if day > date.today():
        return "Attendance cannot be marked for a future date."
    if not is_working_day(day):
        return "This date is a weekly off or holiday."
    return None


def save_attendance(day, choices):
    """Create, update or clear one record per employee for a date.

    choices: {employee_id: status or ""}. Returns (changed, skipped_locked).
    There is never more than one record per employee and date.
    """
    error = check_markable_date(day)
    if error:
        raise ValueError(error)
    employees = {e.id: e for e in active_employees_on(day)}
    locked = locked_employee_ids(day.year, day.month)
    existing = records_on(day)
    changed = skipped = 0
    for employee_id, status in choices.items():
        if employee_id not in employees or status not in STATUSES + ("",):
            continue
        record = existing.get(employee_id)
        current = record.status if record else ""
        if status == current:
            continue
        if employee_id in locked:
            skipped += 1
            continue
        if not status:
            db.session.delete(record)
        elif record:
            record.status = status
        else:
            db.session.add(Attendance(employee_id=employee_id, date=day, status=status))
        changed += 1
    return changed, skipped


def fill_unmarked_as_present(year, month):
    """Mark every unmarked working day (up to today) present, except leave days."""
    start, end = month_bounds(year, month)
    created = 0
    for day in date_range(start, min(end, date.today())):
        if not is_working_day(day):
            continue
        on_leave = approved_leave_ids_on(day)
        marked = records_on(day)
        choices = {e.id: "present" for e in active_employees_on(day)
                   if e.id not in marked and e.id not in on_leave}
        created += save_attendance(day, choices)[0]
    return created


def monthly_sheet(employees, year, month):
    """Day-by-day grid and totals for the given employees."""
    start, end = month_bounds(year, month)
    days = list(date_range(start, end))
    ids = [e.id for e in employees]
    records = {}
    for r in db.session.scalars(db.select(Attendance).where(
            Attendance.employee_id.in_(ids), Attendance.date.between(start, end))):
        records[(r.employee_id, r.date)] = r.status
    leaves = db.session.scalars(db.select(LeaveRequest).where(
        LeaveRequest.employee_id.in_(ids), LeaveRequest.status == "approved",
        LeaveRequest.start_date <= end, LeaveRequest.end_date >= start)).all()
    leave_days = {(l.employee_id, d) for l in leaves
                  for d in date_range(l.start_date, l.end_date)}
    today = date.today()

    rows = []
    for employee in employees:
        row = {"employee": employee, "cells": [], "present": 0, "absent": 0,
               "half": 0, "leave": 0, "working": 0}
        for day in days:
            status = records.get((employee.id, day))
            if not is_working_day(day):
                code = "O"
            elif day < employee.joining_date or day > today:
                code = ""
            else:
                if status == "present":
                    code = "P"
                    row["present"] += 1
                elif status == "half_day":
                    code = "H"
                    row["half"] += 1
                elif (employee.id, day) in leave_days:
                    code = "L"
                    row["leave"] += 1
                elif status == "absent":
                    code = "A"
                    row["absent"] += 1
                else:
                    code = "-"
                # Today does not count against anyone until it is marked.
                if not (day == today and code == "-"):
                    row["working"] += 1
            row["cells"].append((day, code))
        attended = row["present"] + 0.5 * row["half"]
        row["attended"] = attended
        row["percentage"] = round(attended / row["working"] * 100, 1) if row["working"] else None
        rows.append(row)
    return days, rows
