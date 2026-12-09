"""
Repository for Employee reads.

All Employee queries used by the stuffdesk app live here. The API
layer (stuffdesk/api/me.py) never touches frappe.get_all or the
database directly — it calls these methods. This keeps business logic
unit-testable and ensures every query goes through one auditable path
(Repository pattern, Master Prompt §7.3).

Field names verified against the live HRMS v16 site on 2026-12-05:
    user_id     -> Link -> User
    reports_to  -> Link -> Employee
    company     -> Link -> Company
    department  -> Link -> Department
"""

from __future__ import annotations

import frappe


# Fields safe to expose in profile responses. Salary, bank details,
# and personal contact fields are intentionally excluded (Rule 21).
PROFILE_FIELDS = (
    "name",
    "employee_name",
    "first_name",
    "last_name",
    "company",
    "department",
    "designation",
    "reports_to",
    "user_id",
    "status",
    "date_of_joining",
    "image",
)

# Fields used when building the org-chart node. Kept deliberately
# minimal so org chart responses do not leak salary or personal data.
ORG_NODE_FIELDS = (
    "name",
    "employee_name",
    "designation",
    "department",
    "reports_to",
    "image",
)


def find_by_user_id(user_id: str) -> str | None:
    """
    Return the Employee name linked to the given Frappe user, or None.

    A user may have at most one active Employee record in this app's
    scope. If more than one is found, this raises rather than picking
    one silently — a silent pick would produce wrong data (Rule 14).
    """
    if not user_id or user_id == "Guest":
        return None

    matches = frappe.get_all(
        "Employee",
        filters={"user_id": user_id, "status": "Active"},
        pluck="name",
        limit=2,
    )

    if not matches:
        return None
    if len(matches) > 1:
        frappe.throw(
            f"Multiple active Employee records are linked to user "
            f"{user_id}. Fix the data before using the portal.",
            frappe.ValidationError,
        )
    return matches[0]


def get_employee(employee_name: str) -> dict | None:
    """
    Return the profile dict for one Employee, or None if not found.

    Only fields in PROFILE_FIELDS are returned. Child tables,
    salary, and bank fields are never loaded here.
    """
    if not employee_name:
        return None

    if not frappe.db.exists("Employee", employee_name):
        return None

    return frappe.db.get_value(
        "Employee",
        employee_name,
        list(PROFILE_FIELDS),
        as_dict=True,
    )


def find_direct_reports(employee_name: str) -> list[dict]:
    """
    Return the direct reports of the given Employee as a flat list.

    Each dict contains only fields from ORG_NODE_FIELDS. The caller
    is responsible for building the tree (Composite pattern lives in
    the API layer, not the repository).
    """
    if not employee_name:
        return []

    return frappe.get_all(
        "Employee",
        filters={
            "reports_to": employee_name,
            "status": "Active",
        },
        fields=list(ORG_NODE_FIELDS),
        order_by="employee_name asc",
        limit=0,
    )