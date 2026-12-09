"""
Demo seed data for Phase 1 testing.

Creates, if missing:
  - Warehouse Types "Transit" and "Default" (required by ERPNext's
    Company on_update hook; normally seeded by the setup wizard,
    which we intentionally skipped on a fresh site)
  - Gender records (Male, Female, Other)
  - Company "StuffDesk Demo" (Saudi Arabia, SAR)
  - Department "Engineering" under that Company
  - Employee "Demo Employee" linked to the Administrator user

Idempotent: safe to run multiple times; existing records are reused.

Note on ignore_permissions:
This is a system-level setup script executed via `bench execute` as
Administrator. It is not user-facing. ignore_permissions is required
here because Administrator permissions on these DocTypes vary with
site configuration, and the seed must succeed on a fresh site.
This is the documented system-level exception to Master Prompt §8.
"""

import frappe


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


# Extra employees added in Phase 1.8 so the org chart has real depth
# for Playwright testing. HR-EMP-00002 already exists from
# demo_seed_permissions — this list deliberately starts at 3.
# Shape (from top):
#   HR-EMP-00001 (Administrator)  ── root
#     ├── HR-EMP-00002 (Test Employee, from permissions seed)
#     ├── HR-EMP-00003 (Engineering Manager)
#     │     ├── HR-EMP-00005 (Engineer)
#     │     └── HR-EMP-00006 (Engineer)
#     └── HR-EMP-00004 (Engineering Manager)
#           └── HR-EMP-00007 (Engineer)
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
        "reports_to": None,  # patched to HR-EMP-00003 below
    },
    {
        "first_name": "Yusuf",
        "last_name": "Ali",
        "gender": "Male",
        "date_of_birth": "1991-06-18",
        "date_of_joining": "2025-02-20",
        "reports_to": None,  # patched to HR-EMP-00003 below
    },
    {
        "first_name": "Fatima",
        "last_name": "Hassan",
        "gender": "Female",
        "date_of_birth": "1994-09-30",
        "date_of_joining": "2025-03-05",
        "reports_to": None,  # patched to HR-EMP-00004 below
    },
)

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
    """Create the 6 Phase 1.8 demo employees. Idempotent per (name, company)."""
    created: list[str] = []

    # First pass: create the mid-level managers with their real reports_to.
    # (Layla/Yusuf need to point at Aisha's employee name, which only
    # exists after she is inserted — hence the two passes.)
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

    # Resolve Aisha's and Omar's employee names to patch the leaves.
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

    # Second pass: leaves whose reports_to depends on the managers.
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


def run() -> dict:
    frappe.set_user("Administrator")

    for wt in WAREHOUSE_TYPES:
        _ensure_warehouse_type(wt)

    for g in ("Male", "Female", "Other"):
        _ensure_gender(g)

    company = _ensure_company()
    department = _ensure_department(company)
    employee = _ensure_employee(company, department)
    extras = _ensure_extra_employees(company, department)

    return {
        "company": company,
        "department": department,
        "employee": employee,
        "extra_employees": extras,
    }