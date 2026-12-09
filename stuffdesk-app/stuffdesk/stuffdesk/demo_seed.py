"""
Demo seed for Phase 1 and Phase 2.

Materializes every data record Phase 1 and Phase 2 need:

Phase 1 (original):
    - Warehouse Types (Transit, Default) — ERPNext Company insert requires them
    - Gender records (Male, Female, Other)
    - Company "StuffDesk Demo" (Saudi Arabia, SAR)
    - Department "Engineering - SDD"
    - HR-EMP-00001 (Demo Employee, linked to Administrator)
    - 5 extra employees (HR-EMP-00003..00007) for depth-3 org chart

Phase 2 (added):
    - Holiday List "Saudi Arabia Holidays 2026" (4 real holidays)
    - Holiday List Assignment (Company-level, SUBMITTED — required by HRMS v16)
    - Email Account "StuffDesk Local Outgoing" (default outgoing, dummy SMTP)
    - HR Settings templates (both Leave notification template fields)
    - Leave Types (Annual, Sick, Casual — all include_holiday=1)
    - Leave Allocations per employee (20 Annual, 10 Sick, 5 Casual)
    - One sample approved leave (Test Employee approved by Administrator)

Idempotent: safe to run multiple times.

Documented system-level exception (Master Prompt §8):
    ignore_permissions=True is required because Administrator's permissions
    on these DocTypes vary with site config, and seed must succeed on a
    fresh site. This is a system-level setup script, not user-facing.
"""

from __future__ import annotations

import frappe


# ---- Phase 1 constants ----

COMPANY_NAME = "StuffDesk Demo"
COMPANY_ABBR = "SDD"
COMPANY_COUNTRY = "Saudi Arabia"
COMPANY_CURRENCY = "SAR"

DEPARTMENT_NAME = "Engineering"

EMPLOYEE_FIRST_NAME = "Demo"
EMPLOYEE_LAST_NAME = "Employee"
EMPLOYEE_GENDER = "Male"
EMPLOYEE_DOB = "1990-01-01"
EMPLOYEE_DOJ = "2024-01-01"
EMPLOYEE_USER = "Administrator"

WAREHOUSE_TYPES = ("Transit", "Default")

# Shape after full seed:
#   HR-EMP-00001 (Administrator)
#     ├── HR-EMP-00002 (Test Employee, from demo_seed_permissions.py)
#     ├── HR-EMP-00003 (Aisha Khan)
#     │     ├── HR-EMP-00005 (Layla Ahmed)
#     │     └── HR-EMP-00006 (Yusuf Ali)
#     └── HR-EMP-00004 (Omar Farooq)
#           └── HR-EMP-00007 (Fatima Hassan)
EXTRA_EMPLOYEES = (
    {
        "first_name": "Aisha",
        "last_name": "Khan",
        "gender": "Female",
        "date_of_birth": "1988-03-12",
        "date_of_joining": "2024-03-01",
        "reports_to": "HR-EMP-00001",
    },
    {
        "first_name": "Omar",
        "last_name": "Farooq",
        "gender": "Male",
        "date_of_birth": "1985-07-22",
        "date_of_joining": "2024-04-15",
        "reports_to": "HR-EMP-00001",
    },
    {
        "first_name": "Layla",
        "last_name": "Ahmed",
        "gender": "Female",
        "date_of_birth": "1993-11-05",
        "date_of_joining": "2025-01-10",
        "reports_to": None,  # patched to Aisha's name in second pass
    },
    {
        "first_name": "Yusuf",
        "last_name": "Ali",
        "gender": "Male",
        "date_of_birth": "1991-06-18",
        "date_of_joining": "2025-02-20",
        "reports_to": None,  # patched to Aisha's name
    },
    {
        "first_name": "Fatima",
        "last_name": "Hassan",
        "gender": "Female",
        "date_of_birth": "1994-09-30",
        "date_of_joining": "2025-03-05",
        "reports_to": None,  # patched to Omar's name
    },
)


# ---- Phase 2 constants ----

HOLIDAY_LIST_NAME = "Saudi Arabia Holidays 2026"
HOLIDAY_LIST_YEAR_START = "2026-01-01"
HOLIDAY_LIST_YEAR_END = "2026-12-31"
HOLIDAYS_2026 = (
    ("2026-02-22", "Founding Day"),
    ("2026-03-20", "Eid Al-Fitr (placeholder)"),
    ("2026-05-27", "Eid Al-Adha (placeholder)"),
    ("2026-09-23", "National Day"),
)

EMAIL_ACCOUNT_NAME = "StuffDesk Local Outgoing"
EMAIL_ACCOUNT_EMAIL = "noreply@stuffdesk.localhost"

LEAVE_STATUS_TEMPLATE = "Leave Status Notification"
LEAVE_APPROVAL_TEMPLATE = "Leave Approval Notification"

LEAVE_TYPES = (
    {"leave_type_name": "Annual", "max_leaves_allowed": 20},
    {"leave_type_name": "Sick", "max_leaves_allowed": 10},
    {"leave_type_name": "Casual", "max_leaves_allowed": 5},
)

SECOND_EMPLOYEE = "HR-EMP-00002"
SECOND_EMPLOYEE_USER = "test.employee@stuffdesk.localhost"
SAMPLE_LEAVE_TYPE = "Annual"
SAMPLE_LEAVE_FROM = "2026-04-15"
SAMPLE_LEAVE_TO = "2026-04-16"


# ========== Phase 1 helpers ==========


def _ensure_warehouse_type(name: str) -> None:
    if not frappe.db.exists("Warehouse Type", name):
        doc = frappe.new_doc("Warehouse Type")
        doc.name = name
        doc.insert(ignore_permissions=True)


def _ensure_gender(name: str) -> str:
    if not frappe.db.exists("Gender", name):
        frappe.get_doc({"doctype": "Gender", "gender": name}).insert(
            ignore_permissions=True
        )
    return name


def _ensure_company() -> str:
    if frappe.db.exists("Company", COMPANY_NAME):
        return COMPANY_NAME
    doc = frappe.get_doc(
        {
            "doctype": "Company",
            "company_name": COMPANY_NAME,
            "abbr": COMPANY_ABBR,
            "default_currency": COMPANY_CURRENCY,
            "country": COMPANY_COUNTRY,
            "valuation_method": "FIFO",
        }
    )
    doc.insert(ignore_permissions=True)
    return doc.name


def _ensure_department(company: str) -> str:
    existing = frappe.db.get_value(
        "Department",
        {"department_name": DEPARTMENT_NAME, "company": company},
        "name",
    )
    if existing:
        return existing
    doc = frappe.get_doc(
        {
            "doctype": "Department",
            "department_name": DEPARTMENT_NAME,
            "company": company,
        }
    )
    doc.insert(ignore_permissions=True)
    return doc.name


def _ensure_employee(company: str, department: str) -> str:
    existing = frappe.db.get_value(
        "Employee", {"user_id": EMPLOYEE_USER, "company": company}, "name"
    )
    if existing:
        return existing
    doc = frappe.get_doc(
        {
            "doctype": "Employee",
            "first_name": EMPLOYEE_FIRST_NAME,
            "last_name": EMPLOYEE_LAST_NAME,
            "gender": EMPLOYEE_GENDER,
            "date_of_birth": EMPLOYEE_DOB,
            "date_of_joining": EMPLOYEE_DOJ,
            "company": company,
            "department": department,
            "user_id": EMPLOYEE_USER,
            "status": "Active",
        }
    )
    doc.insert(ignore_permissions=True)
    return doc.name


def _ensure_extra_employees(company: str, department: str) -> list[str]:
    created: list[str] = []

    # First pass: mid-level managers with real reports_to
    for spec in EXTRA_EMPLOYEES:
        if spec["reports_to"] is None:
            continue
        existing = frappe.db.get_value(
            "Employee",
            {
                "first_name": spec["first_name"],
                "last_name": spec["last_name"],
                "company": company,
            },
            "name",
        )
        if existing:
            created.append(existing)
            continue
        doc = frappe.get_doc(
            {
                "doctype": "Employee",
                "first_name": spec["first_name"],
                "last_name": spec["last_name"],
                "gender": spec["gender"],
                "date_of_birth": spec["date_of_birth"],
                "date_of_joining": spec["date_of_joining"],
                "company": company,
                "department": department,
                "reports_to": spec["reports_to"],
                "status": "Active",
            }
        )
        doc.insert(ignore_permissions=True)
        created.append(doc.name)

    aisha = frappe.db.get_value(
        "Employee",
        {"first_name": "Aisha", "last_name": "Khan", "company": company},
        "name",
    )
    omar = frappe.db.get_value(
        "Employee",
        {"first_name": "Omar", "last_name": "Farooq", "company": company},
        "name",
    )

    leaf_reports_to = {
        ("Layla", "Ahmed"): aisha,
        ("Yusuf", "Ali"): aisha,
        ("Fatima", "Hassan"): omar,
    }

    for spec in EXTRA_EMPLOYEES:
        if spec["reports_to"] is not None:
            continue
        manager = leaf_reports_to.get((spec["first_name"], spec["last_name"]))
        if not manager:
            continue
        existing = frappe.db.get_value(
            "Employee",
            {
                "first_name": spec["first_name"],
                "last_name": spec["last_name"],
                "company": company,
            },
            "name",
        )
        if existing:
            created.append(existing)
            continue
        doc = frappe.get_doc(
            {
                "doctype": "Employee",
                "first_name": spec["first_name"],
                "last_name": spec["last_name"],
                "gender": spec["gender"],
                "date_of_birth": spec["date_of_birth"],
                "date_of_joining": spec["date_of_joining"],
                "company": company,
                "department": department,
                "reports_to": manager,
                "status": "Active",
            }
        )
        doc.insert(ignore_permissions=True)
        created.append(doc.name)

    return created


# ========== Phase 2 helpers ==========


def _ensure_holiday_list() -> str:
    """Holiday List for the demo company. Required by HRMS v16 Leave Application submit."""
    if frappe.db.exists("Holiday List", HOLIDAY_LIST_NAME):
        return HOLIDAY_LIST_NAME
    doc = frappe.get_doc(
        {
            "doctype": "Holiday List",
            "holiday_list_name": HOLIDAY_LIST_NAME,
            "from_date": HOLIDAY_LIST_YEAR_START,
            "to_date": HOLIDAY_LIST_YEAR_END,
            "weekly_off": "Friday",
            "country": COMPANY_COUNTRY,
        }
    )
    for date, description in HOLIDAYS_2026:
        doc.append("holidays", {"holiday_date": date, "description": description})
    doc.insert(ignore_permissions=True)
    return doc.name


def _ensure_holiday_list_assignment() -> str | None:
    """
    Assign the holiday list to the demo Company.

    HRMS v16 requires a SUBMITTED Holiday List Assignment before any
    Leave Application submit can succeed. This is the single most
    common reason leave submit fails on a fresh HRMS site.
    """
    existing = frappe.db.get_value(
        "Holiday List Assignment",
        {
            "applicable_for": "Company",
            "assigned_to": COMPANY_NAME,
            "holiday_list": HOLIDAY_LIST_NAME,
        },
        "name",
    )
    if existing:
        doc = frappe.get_doc("Holiday List Assignment", existing)
        if doc.docstatus == 0:
            doc.submit()
        return existing
    doc = frappe.get_doc(
        {
            "doctype": "Holiday List Assignment",
            "applicable_for": "Company",
            "assigned_to": COMPANY_NAME,
            "holiday_list": HOLIDAY_LIST_NAME,
            "from_date": HOLIDAY_LIST_YEAR_START,
        }
    )
    doc.insert(ignore_permissions=True)
    doc.submit()
    return doc.name


def _ensure_email_account() -> str:
    """
    Default outgoing Email Account for local development.

    Without this, frappe.sendmail() throws OutgoingEmailError before
    writing any queue row — the Observer notification pipeline cannot
    be verified and no leave notification will be sent.

    Uses in_patch=True to skip the SMTP connection check on insert
    (documented pattern from frappe/frappe, CRM repo).
    """
    if frappe.db.exists("Email Account", EMAIL_ACCOUNT_NAME):
        return EMAIL_ACCOUNT_NAME
    prev_patch = frappe.flags.in_patch
    frappe.flags.in_patch = True
    try:
        frappe.get_doc(
            {
                "doctype": "Email Account",
                "email_account_name": EMAIL_ACCOUNT_NAME,
                "email_id": EMAIL_ACCOUNT_EMAIL,
                "smtp_server": "localhost",
                "smtp_port": 25,
                "enable_outgoing": 1,
                "default_outgoing": 1,
                "no_smtp_authentication": 1,
            }
        ).insert(ignore_permissions=True)
    finally:
        frappe.flags.in_patch = prev_patch
    return EMAIL_ACCOUNT_NAME


def _ensure_hr_settings_templates() -> None:
    """
    Set the two HR Settings template fields.

    HRMS's notify_employee() reads leave_status_notification_template
    on every approve/reject; if it is empty, notify_employee() throws a
    warning and returns without queueing. Setting it enables the
    built-in employee notification path.
    """
    frappe.db.set_single_value(
        "HR Settings",
        "leave_status_notification_template",
        LEAVE_STATUS_TEMPLATE,
    )
    frappe.db.set_single_value(
        "HR Settings",
        "leave_approval_notification_template",
        LEAVE_APPROVAL_TEMPLATE,
    )


def _ensure_leave_types() -> list[str]:
    """
    Create the three demo leave types.

    include_holiday=1 makes HRMS skip its Holiday List validation on
    Leave Application.submit() for these types — but we still set up
    Holiday List + Assignment (above) because other leave types (real
    production ones) will rely on them.
    """
    created = []
    for spec in LEAVE_TYPES:
        name = spec["leave_type_name"]
        if frappe.db.exists("Leave Type", name):
            created.append(name)
            continue
        doc = frappe.get_doc(
            {
                "doctype": "Leave Type",
                "leave_type_name": name,
                "is_lwp": 0,
                "include_holiday": 1,
            }
        )
        doc.insert(ignore_permissions=True)
        created.append(name)
    return created


def _ensure_leave_allocations(company: str) -> dict:
    """Give every employee an allocation for each demo leave type."""
    allocations: dict[str, dict[str, str]] = {}
    employees = frappe.get_all(
        "Employee", filters={"company": company, "status": "Active"}, pluck="name"
    )
    for emp in employees:
        allocations[emp] = {}
        for spec in LEAVE_TYPES:
            lt = spec["leave_type_name"]
            max_leaves = spec["max_leaves_allowed"]
            existing = frappe.db.get_value(
                "Leave Allocation",
                {
                    "employee": emp,
                    "leave_type": lt,
                    "docstatus": 1,
                    "from_date": ["<=", "2026-12-31"],
                    "to_date": [">=", "2026-01-01"],
                },
                "name",
            )
            if existing:
                allocations[emp][lt] = existing
                continue
            doc = frappe.get_doc(
                {
                    "doctype": "Leave Allocation",
                    "employee": emp,
                    "leave_type": lt,
                    "from_date": "2026-01-01",
                    "to_date": "2026-12-31",
                    "new_leaves_allocated": max_leaves,
                    "total_leaves_allocated": max_leaves,
                }
            )
            doc.insert(ignore_permissions=True)
            doc.submit()
            allocations[emp][lt] = doc.name
    return allocations


def _ensure_sample_leave() -> str | None:
    """
    One approved leave for the demo UI to show a decided record.

    HRMS v16 flow: insert Draft (status='Open'), set status='Approved',
    then submit. Setting status before submit is mandatory — HRMS
    on_submit rejects status='Open'.
    """
    if not frappe.db.exists("Employee", SECOND_EMPLOYEE):
        return None
    if not frappe.db.exists("Leave Type", SAMPLE_LEAVE_TYPE):
        return None
    existing = frappe.db.get_value(
        "Leave Application",
        {
            "employee": SECOND_EMPLOYEE,
            "leave_type": SAMPLE_LEAVE_TYPE,
            "from_date": SAMPLE_LEAVE_FROM,
            "docstatus": 1,
        },
        "name",
    )
    if existing:
        return existing
    doc = frappe.get_doc(
        {
            "doctype": "Leave Application",
            "employee": SECOND_EMPLOYEE,
            "leave_type": SAMPLE_LEAVE_TYPE,
            "company": COMPANY_NAME,
            "from_date": SAMPLE_LEAVE_FROM,
            "to_date": SAMPLE_LEAVE_TO,
            "description": "Sample approved leave (seeded for demo UI)",
            "leave_approver": EMPLOYEE_USER,
            "posting_date": "2026-04-01",
        }
    )
    doc.insert(ignore_permissions=True)
    doc.status = "Approved"
    doc.submit()
    return doc.name


# ========== Entry point ==========


def run() -> dict:
    frappe.set_user("Administrator")

    # Phase 1: Warehouse Types first (ERPNext Company insert needs them)
    for wt in WAREHOUSE_TYPES:
        _ensure_warehouse_type(wt)

    for g in ("Male", "Female", "Other"):
        _ensure_gender(g)

    company = _ensure_company()
    department = _ensure_department(company)
    employee = _ensure_employee(company, department)
    extras = _ensure_extra_employees(company, department)

    # Phase 2
    holiday_list = _ensure_holiday_list()
    holiday_assignment = _ensure_holiday_list_assignment()
    email_account = _ensure_email_account()
    _ensure_hr_settings_templates()
    leave_types = _ensure_leave_types()
    leave_allocations = _ensure_leave_allocations(company)
    sample_leave = _ensure_sample_leave()

    frappe.db.commit()

    return {
        "company": company,
        "department": department,
        "employee": employee,
        "extra_employees": extras,
        "holiday_list": holiday_list,
        "holiday_list_assignment": holiday_assignment,
        "email_account": email_account,
        "leave_types": leave_types,
        "leave_allocations_employees": len(leave_allocations),
        "sample_leave": sample_leave,
    }