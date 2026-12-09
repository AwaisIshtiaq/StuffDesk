"""
Repository for Leave Allocation and Leave Application reads.

All leave-related database reads for the stuffdesk app live here.
The API layer (stuffdesk/api/leave.py) never touches frappe.get_all
or frappe.db directly — it calls these methods. Repository pattern
per Master Prompt §7.3.

Balance math (Master Prompt §11 Phase 2, verified against live schema
on 2026-12-10):
    Total allocated = SUM(Leave Allocation.total_leaves_allocated
                          WHERE docstatus=1
                            AND employee=X
                            AND leave_type=Y
                            AND today BETWEEN from_date AND to_date)
    Total taken     = SUM(Leave Application.total_leave_days
                          WHERE docstatus=1
                            AND status='Approved'
                            AND employee=X
                            AND leave_type=Y
                            AND from_date >= allocation.from_date)
    Balance         = Total allocated - Total taken

We deliberately do NOT use Leave Allocation.unused_leaves — that field
is a snapshot updated by HRMS background jobs and can be stale. The
computed value above is what the portal shows.
"""

from __future__ import annotations

from datetime import date

import frappe
from frappe.utils import today


# Fields exposed by Leave Allocation reads.
ALLOCATION_FIELDS = (
    "name",
    "employee",
    "employee_name",
    "leave_type",
    "from_date",
    "to_date",
    "total_leaves_allocated",
    "unused_leaves",
)

# Fields exposed by Leave Application reads.
APPLICATION_FIELDS = (
    "name",
    "employee",
    "employee_name",
    "leave_type",
    "from_date",
    "to_date",
    "total_leave_days",
    "status",
    "docstatus",
    "leave_approver",
    "leave_approver_name",
    "description",
    "posting_date",
    "half_day",
    "half_day_date",
)


def get_allocations_for_employee(
    employee_name: str, on_date: str | date | None = None
) -> list[dict]:
    """Return every active allocation for one employee on a given day."""
    if not employee_name:
        return []
    day = str(on_date if on_date is not None else today())[:10]
    return frappe.get_all(
        "Leave Allocation",
        filters={
            "employee": employee_name,
            "docstatus": 1,
            "from_date": ["<=", day],
            "to_date": [">=", day],
        },
        fields=list(ALLOCATION_FIELDS),
        order_by="leave_type asc",
        limit=0,
    )


def get_taken_days_for_employee(
    employee_name: str, leave_type: str, from_date: str | date
) -> float:
    """Return total approved leave days for one employee + type since from_date."""
    if not employee_name or not leave_type:
        return 0.0
    from_str = str(from_date)[:10]
    rows = frappe.get_all(
        "Leave Application",
        filters={
            "employee": employee_name,
            "leave_type": leave_type,
            "docstatus": 1,
            "status": "Approved",
            "from_date": [">=", from_str],
        },
        fields=["total_leave_days"],
        limit=0,
    )
    return sum(float(r.get("total_leave_days") or 0) for r in rows)


def compute_leave_balance(
    employee_name: str, on_date: str | date | None = None
) -> list[dict]:
    """
    Return one balance dict per leave type the employee currently holds.

    Each dict: leave_type, allocated, taken, balance.
    Only leave types with at least one active allocation appear.
    """
    if not employee_name:
        return []

    allocations = get_allocations_for_employee(employee_name, on_date)
    if not allocations:
        return []

    # Aggregate allocations by leave_type (an employee can hold more
    # than one allocation per type — e.g. mid-year adjustment).
    by_type: dict[str, dict] = {}
    for row in allocations:
        lt = row["leave_type"]
        entry = by_type.setdefault(
            lt,
            {
                "leave_type": lt,
                "allocated": 0.0,
                "from_date": row["from_date"],
            },
        )
        entry["allocated"] += float(row.get("total_leaves_allocated") or 0)

    result: list[dict] = []
    for lt, entry in by_type.items():
        taken = get_taken_days_for_employee(
            employee_name, lt, entry["from_date"]
        )
        result.append(
            {
                "leave_type": lt,
                "allocated": round(entry["allocated"], 2),
                "taken": round(taken, 2),
                "balance": round(entry["allocated"] - taken, 2),
            }
        )
    return sorted(result, key=lambda x: x["leave_type"])


def list_applications_for_employee(employee_name: str) -> list[dict]:
    """Return every leave application for one employee, newest first."""
    if not employee_name:
        return []
    return frappe.get_all(
        "Leave Application",
        filters={"employee": employee_name},
        fields=list(APPLICATION_FIELDS),
        order_by="from_date desc, creation desc",
        limit=0,
    )


def list_pending_approvals_for_user(user_email: str) -> list[dict]:
    """
    Return every Leave Application awaiting decision by this user.

    HRMS v16 pending state:
        docstatus = 0 (Draft)
        status    = 'Open'
        leave_approver = user_email

    Once decided, status becomes 'Approved'/'Rejected' AND docstatus
    becomes 1 (submitted) via .submit().
    """
    if not user_email or user_email == "Guest":
        return []
    return frappe.get_all(
        "Leave Application",
        filters={
            # HRMS v16: pending apps are DRAFTS (docstatus=0) with
            # status='Open'. They become docstatus=1 only after the
            # approver sets status and submits.
            "docstatus": 0,
            "status": "Open",
            "leave_approver": user_email,
        },
        fields=list(APPLICATION_FIELDS),
        order_by="posting_date asc, from_date asc",
        limit=0,
    )


def find_application(application_name: str) -> dict | None:
    """Return one leave application by name, or None if not found."""
    if not application_name:
        return None
    if not frappe.db.exists("Leave Application", application_name):
        return None
    return frappe.db.get_value(
        "Leave Application",
        application_name,
        list(APPLICATION_FIELDS),
        as_dict=True,
    )