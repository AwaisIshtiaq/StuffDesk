"""
Permission-test seed: second user + second employee.

Run AFTER demo_seed.py (depends on Company, Department, HR-EMP-00001).
Adds:
  - User test.employee@stuffdesk.localhost (Employee role only)
  - Employee HR-EMP-00002 (Test Employee) reporting to HR-EMP-00001

Used in Phase 1.7d to prove:
  - Second user sees ONLY their own profile
  - Manager (HR-EMP-00001 / Administrator) sees HR-EMP-00002 in their
    org chart as a direct report
  - Anonymous caller gets 401

Idempotent. Password is a local dev demo value, not a real secret.
"""

import frappe


SECOND_USER_EMAIL = "test.employee@stuffdesk.localhost"
SECOND_USER_FIRST_NAME = "Test"
SECOND_USER_LAST_NAME = "Employee"
SECOND_USER_PASSWORD = "TestEmp@2025!StuffDesk"

SECOND_EMPLOYEE_FIRST_NAME = "Test"
SECOND_EMPLOYEE_LAST_NAME = "Employee"
SECOND_EMPLOYEE_GENDER = "Male"
SECOND_EMPLOYEE_DOB = "1995-05-15"
SECOND_EMPLOYEE_DOJ = "2025-01-01"
SECOND_EMPLOYEE_REPORTS_TO = "HR-EMP-00001"
SECOND_EMPLOYEE_COMPANY = "StuffDesk Demo"
SECOND_EMPLOYEE_DEPARTMENT = "Engineering - SDD"


def _ensure_user() -> str:
    if frappe.db.exists("User", SECOND_USER_EMAIL):
        return SECOND_USER_EMAIL

    user = frappe.get_doc(
        {
            "doctype": "User",
            "email": SECOND_USER_EMAIL,
            "first_name": SECOND_USER_FIRST_NAME,
            "last_name": SECOND_USER_LAST_NAME,
            "send_welcome_email": 0,
            "user_type": "System User",
            "new_password": SECOND_USER_PASSWORD,
        }
    )
    user.append("roles", {"role": "Employee"})
    user.insert(ignore_permissions=True)
    return user.name


def _ensure_employee(user_email: str) -> str:
    existing = frappe.db.get_value(
        "Employee",
        {"user_id": user_email, "company": SECOND_EMPLOYEE_COMPANY},
        "name",
    )
    if existing:
        return existing

    doc = frappe.get_doc(
        {
            "doctype": "Employee",
            "first_name": SECOND_EMPLOYEE_FIRST_NAME,
            "last_name": SECOND_EMPLOYEE_LAST_NAME,
            "gender": SECOND_EMPLOYEE_GENDER,
            "date_of_birth": SECOND_EMPLOYEE_DOB,
            "date_of_joining": SECOND_EMPLOYEE_DOJ,
            "company": SECOND_EMPLOYEE_COMPANY,
            "department": SECOND_EMPLOYEE_DEPARTMENT,
            "user_id": user_email,
            "reports_to": SECOND_EMPLOYEE_REPORTS_TO,
            "status": "Active",
        }
    )
    doc.insert(ignore_permissions=True)
    return doc.name


def run() -> dict:
    frappe.set_user("Administrator")

    if not frappe.db.exists("Employee", SECOND_EMPLOYEE_REPORTS_TO):
        raise Exception(
            f"Prerequisite missing: {SECOND_EMPLOYEE_REPORTS_TO}. "
            "Run demo_seed.run() first."
        )

    user = _ensure_user()
    employee = _ensure_employee(user)

    return {
        "user": user,
        "employee": employee,
        "login_email": SECOND_USER_EMAIL,
        "login_password": SECOND_USER_PASSWORD,
    }