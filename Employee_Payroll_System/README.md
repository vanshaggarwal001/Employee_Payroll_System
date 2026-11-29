# PayrollPro: Employee Payroll Management System

A web application for managing employees, attendance, leave and monthly payroll,
with PDF salary slips, CSV reports and an employee self-service portal.

**Stack:** Python, Flask, Flask-SQLAlchemy (SQLite), Flask-Login, Flask-WTF,
ReportLab, Bootstrap 5, Chart.js. The front-end libraries are bundled in
`static/vendor`, so the application runs without internet once the Python
packages are installed.

---

## 1. Installation (Windows, VS Code)

Requires **Python 3.11 or newer** (tick *Add python.exe to PATH* when installing).
Extract the ZIP, open the `Employee_Payroll_System` folder in VS Code
(*File > Open Folder*), then open a PowerShell terminal (*Terminal > New Terminal*).

```powershell
# 1. Create the virtual environment
py -m venv venv

# 2. Allow the activation script for this terminal only, then activate
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\venv\Scripts\Activate.ps1

# 3. Install dependencies
python -m pip install -r requirements.txt

# 4. Create the database, default admin, salary rules and sample data
python init_db.py

# 5. Run the application
python app.py
```

Open <http://127.0.0.1:5000>. Press `Ctrl+C` in the terminal to stop.

Next time only steps 2 and 5 are needed.

| Command | Result |
|---|---|
| `python init_db.py` | Creates anything missing; never overwrites existing data |
| `python init_db.py --no-sample` | Admin and salary rules only (empty system) |
| `python init_db.py --reset` | **Deletes all data** and starts again |

## 2. Login details (local development only)

| Role | Address | Login | Password |
|---|---|---|---|
| Admin | `/login` | `admin` | `Admin@123` |
| Employee | `/employee/login` | `EMP0001` to `EMP0009`, or the email | `Employee@123` |

`EMP0010` is inactive on purpose, to demonstrate that inactive accounts cannot
sign in. Change these passwords (user menu > *Change password*) before any real use.
The sample people are fictional.

## 3. Five-minute demonstration script

The sample data covers the previous three months and the current month up to the
day you run `init_db.py`. Payroll already exists for the two older months; **the
last completed month is left for you to generate**.

1. Sign in as admin and show the dashboard.
2. *Employees > Add employee* (the ID is generated), then search and filter.
3. *Mark attendance*: change a status and save; show *Monthly attendance*.
4. In a private browser window sign in as `EMP0001` and apply for leave.
5. Back as admin, approve it under *Leave requests*.
6. *Payroll > Generate payroll*: type a bonus (the net updates live) and generate.
7. Open a record, download the PDF, then *Mark as paid*.
8. *Reports*: filter and *Export CSV*.
9. As the employee, view *Salary & payslips* and download the slip.
10. As the employee, open `/admin/dashboard` to show *Access denied*.

> A newly added employee needs attendance for the payroll month. Either set the
> joining date within that month and use *Monthly attendance > Fill unmarked as
> present*, or mark the days individually.
> To approve leave that falls in a month with existing payroll, delete that
> unpaid payroll first.

## 4. Payroll assumptions

**All rates are demonstration values, not statutory or universally applicable
rates.** Edit them in *Payroll > Salary rules* and verify the rules that apply to
your organisation, state and financial year. Income tax (TDS), ESI, gratuity and
overtime are not calculated; enter them as custom rules or "Other deductions".

| Component | Sample rule |
|---|---|
| House Rent Allowance | 20% of basic |
| Dearness Allowance | 10% of basic |
| Medical allowance | 1,250 fixed |
| Travel allowance | 1,600 fixed |
| Provident Fund | 12% of earned basic, ceiling 1,800 |
| Professional tax | 200 fixed |
| Bonus, other deductions | Entered per employee while generating |

The sample rules are first loaded from `config.py` into the database. After that,
change them in the web page (editing `config.py` has no effect until a reset).

```
Gross salary = Basic + Allowances + Bonus
Loss of pay  = (Basic + Allowances) x LOP days / Working days
Earned basic = Basic x (Working days - LOP days) / Working days
Net salary   = Gross salary - (Loss of pay + PF + Professional tax
                               + custom deductions + Other deductions)
```

**Attendance rules**

* Working days are all days of the month except weekly offs (Sunday) and the
  holidays listed in `config.py` (`WEEKLY_OFF_DAYS`, `HOLIDAYS`).
* LOP days = absences + unpaid leave + working days before joining.
  A half day counts as 0.5 worked.
* Casual, sick and earned leave are paid; *Unpaid Leave* is deducted.
* Priority for a day: recorded work (present / half day), then approved leave,
  then the absent mark.
* `UNMARKED_DAY_POLICY = "block"` refuses payroll while a working day has neither
  attendance nor approved leave. It can be set to `"paid"` or `"unpaid"`.
  With `"block"`, the current month can only be processed once every working day
  in it has been marked.
* Bonus is not reduced by loss of pay. Fixed deductions are waived if the whole
  month is loss of pay. Net salary can never be negative.
* Every line is rounded to 2 decimals (half up); money is stored as whole paise.
* One payroll per employee per month. Attendance and leave approval for that
  month are then locked. Unpaid payroll can be deleted and regenerated; paid
  payroll cannot.
* Payslips keep a snapshot of amounts, department and designation. Name, email
  and joining date are read from the current employee record.
* Only active employees are included in payroll generation.

**Worked example** (basic 30,000; 26 working days; 2 days unpaid leave)

| Earnings | Amount | Deductions | Amount |
|---|---:|---|---:|
| Basic | 30,000.00 | Loss of pay (41,850 x 2/26) | 3,219.23 |
| HRA | 6,000.00 | PF (12% of 27,692.31, capped) | 1,800.00 |
| DA | 3,000.00 | Professional tax | 200.00 |
| Medical | 1,250.00 | | |
| Travel | 1,600.00 | | |
| **Gross** | **41,850.00** | **Total deductions** | **5,219.23** |
| | | **Net salary** | **36,630.77** |

**Attendance percentage** = (present + 0.5 x half days) / working days so far
(from the joining date up to today; today is ignored until marked). Leave days
are not counted as attended.

## 5. Project structure

```
Employee_Payroll_System/
├── app.py                 Application factory, error handlers, security headers
├── config.py              Settings, calendar and payroll defaults
├── extensions.py          SQLAlchemy, LoginManager, CSRF
├── models.py              Database models
├── forms.py               Validated forms
├── utils.py               Role decorators, dates, money format, CSV
├── init_db.py             Database initialisation and sample data
├── requirements.txt
├── routes/                One blueprint per module
│   ├── auth.py  admin.py  employees.py  attendance.py
│   └── leaves.py  payroll.py  reports.py  employee_portal.py
├── services/              Business logic
│   ├── salary_calculator.py    Pure salary arithmetic
│   ├── payroll_service.py      Eligibility and saving payroll
│   ├── attendance_service.py   Recording and monthly sheets
│   ├── leave_service.py        Leave workflow
│   ├── payslip_generator.py    ReportLab PDF
│   └── report_service.py       Report queries
├── templates/             base.html, login.html, dashboard.html and one folder per module
├── static/                css/, js/, images/, vendor/
├── tests/                 Automated tests
├── docs/                  All source code listed phase by phase
├── instance/              payroll.db and secret_key (created automatically)
└── payslips/              Copies of downloaded PDF slips
```

## 6. Modules

| Module | What it does | Main files |
|---|---|---|
| Authentication | Separate admin and employee login, hashed passwords, 30-minute idle timeout, password change | `routes/auth.py`, `models.py` |
| Dashboard | Headcount, latest net payroll, pending leave, attendance and department charts, activity | `routes/admin.py` |
| Employees | Create, view, edit, delete, search, filter, paginate; automatic IDs | `routes/employees.py` |
| Attendance | Daily marking, monthly sheet, percentages, bulk fill | `routes/attendance.py`, `services/attendance_service.py` |
| Leave | Apply, cancel, approve, reject, history, overlap checks | `routes/leaves.py`, `services/leave_service.py` |
| Payroll | Configurable rules, preview, generate, pay, delete unpaid | `routes/payroll.py`, `services/salary_calculator.py` |
| Salary slips | One-page PDF with logo placeholder and amount in words | `services/payslip_generator.py` |
| Reports | Payroll, salary, attendance and leave with filters and CSV | `routes/reports.py`, `services/report_service.py` |
| Employee portal | Own profile, attendance, leave, salary and payslips only | `routes/employee_portal.py` |

## 7. Database design

```
Admin 1 ──< LeaveRequest (reviewed_by)        Admin 1 ──< Payroll (generated_by)

Employee 1 ──< Attendance      UNIQUE (employee_id, date)
Employee 1 ──< LeaveRequest
Employee 1 ──< Payroll         UNIQUE (employee_id, month, year)
Payroll  1 ──< PayrollItem     one row per payslip line
Employee 1 ──< ActivityLog     kept (link cleared) when the employee is deleted

SalaryComponent                configurable allowance and deduction rules
```

| Table | Key columns |
|---|---|
| `admins` | username (unique), email (unique), password_hash |
| `employees` | employee_code (unique), name, email (unique), phone, department, designation, joining_date, basic_salary, status |
| `attendance` | employee_id (FK), date, status |
| `leave_requests` | employee_id (FK), leave_type, start_date, end_date, days, reason, status, reviewed_by_id (FK) |
| `salary_components` | code (unique), kind, calc_method, value, max_amount, is_active |
| `payrolls` | employee_id (FK), month, year, day counts, gross, deductions, net, status, payment_date |
| `payroll_items` | payroll_id (FK), kind, code, label, amount |
| `activity_logs` | employee_id (FK), category, description |

Deleting an employee removes their attendance, leave and payroll (foreign key
cascade). To keep history, set the status to *Inactive* instead.

## 8. Security

* Salted password hashes (Werkzeug); no plain-text storage.
* CSRF protection on every POST; logout is POST only.
* Role checks on every private route; employees get 403 on admin pages and 404
  on other employees' records.
* ORM queries (no string-built SQL), server-side validation, auto-escaped HTML.
* HttpOnly, SameSite cookies; session reset at login; password change signs out
  other sessions.
* Content-Security-Policy, anti-framing and no-store headers.
* CSV cells that could run as spreadsheet formulas are neutralised.
* Random secret key generated in `instance/secret_key`.

This is a **local academic project**. Before deploying it: use HTTPS and set
`SESSION_COOKIE_SECURE`, run behind a production server (for example Waitress),
change all default passwords, add login rate limiting and an audit trail, and
set up database backups.

## 9. Testing

```powershell
python -m pytest -v
```

The tests use a temporary in-memory database, so your data is untouched. They
cover salary arithmetic, empty-database pages, authentication, role isolation,
CSRF, employee CRUD and validation, duplicate attendance, the leave workflow,
the payroll life cycle, PDF output, salary rules, reports and CSV.

**Manual checklist**

| Test | Expected |
|---|---|
| Open `/admin/dashboard` while signed out | Redirect to login |
| Employee opens `/admin/employees/` | Access denied (403) |
| Employee changes the ID in a payslip address to another's | Page not found (404) |
| Save attendance twice for one date | Record updated, not duplicated |
| Generate the same month twice | Employee no longer listed |
| Generate the current, incomplete month | Blocked with the number of unmarked days |
| Apply for overlapping leave | Rejected with a message |
| Delete a paid payroll | Not allowed |

## 10. Customisation

* Company name, address and email: `config.py`.
* Logo: save a PNG as `static/images/logo.png`.
* Departments, holidays, weekly offs, leave limits: `config.py`.
* The PDF shows `INR` because ReportLab's built-in fonts have no rupee symbol,
  and employee names are limited to English letters for the same reason.

## 11. Troubleshooting

| Problem | Fix |
|---|---|
| `py` is not recognised | Use `python`, or reinstall Python with the PATH option |
| Activation is blocked | Run the `Set-ExecutionPolicy` line in the same terminal |
| `ModuleNotFoundError` | Activate `venv`, reinstall requirements; in VS Code choose *Python: Select Interpreter* > `venv` |
| `Database not found` | Run `python init_db.py` |
| Port 5000 already in use | Close the other program, or change `port=5000` in `app.py` |
| Database errors after editing `models.py` | `python init_db.py --reset` (erases data) |
| Debug mode | `$env:FLASK_DEBUG="1"; python app.py` (never on a shared network) |

## 12. Future enhancements

* Leave balances and yearly quotas per leave type
* Income tax (TDS), ESI and state-wise professional tax slabs
* Multiple admin roles (HR, finance) and an approval step before payment
* Email delivery of payslips and password reset
* Login rate limiting and two-factor authentication
* Biometric or face-recognition attendance
* Holiday calendar managed in the web interface
* Database migrations (Flask-Migrate) and PostgreSQL
* REST API and a mobile app

Third-party front-end licences are in `static/vendor/LICENSES.txt`.
