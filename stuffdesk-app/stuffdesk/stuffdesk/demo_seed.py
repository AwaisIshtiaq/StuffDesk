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


def run() -> dict:
    frappe.set_user("Administrator")

    # 1. Warehouse Types first — ERPNext Company.on_update requires them.
    for wt in WAREHOUSE_TYPES:
        _ensure_warehouse_type(wt)

    # 2. Gender records — Employee requires a valid Gender Link.
    for g in ("Male", "Female", "Other"):
        _ensure_gender(g)

    # 3. Company, Department, Employee.
    company = _ensure_company()
    department = _ensure_department(company)
    employee = _ensure_employee(company, department)

    return {
        "company": company,
        "department": department,
        "employee": employee,
    }