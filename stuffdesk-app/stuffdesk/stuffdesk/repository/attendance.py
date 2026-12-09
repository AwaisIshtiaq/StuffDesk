"""
Repository for Employee Checkin reads.

All attendance-related database reads for the stuffdesk app live here.
The API layer (stuffdesk/api/attendance.py) never calls frappe.get_all
or frappe.db directly — it uses these methods. Repository pattern per
Master Prompt §7.3, so business logic stays unit-testable.

Field names verified against live HRMS v16 site on 2026-12-10:
    Employee Checkin fields in CHECKIN_FIELDS all exist with the types
    returned below. Note that Attendance DocType reads are NOT part of
    this module — they will be added when the API facade actually needs
    them (Rule 22: small changes only).

Do not add writes here. Check-in / check-out creation is the API
facade's job (stuffdesk/api/attendance.py), not the repository's.
"""

from __future__ import annotations

from datetime import date, datetime

import frappe
from frappe.utils import today


# Fields exposed by checkin reads. Deliberately minimal — the portal
# never shows device_id, skip_auto_attendance, or shift internals.
CHECKIN_FIELDS = (
    "name",
    "employee",
    "employee_name",
    "log_type",
    "time",
    "latitude",
    "longitude",
    "attendance",
)


def _day_bounds(day: str | date | datetime) -> tuple[str, str]:
    """Return (start, end) datetime strings for one calendar day."""
    day_str = str(day)[:10]
    return (f"{day_str} 00:00:00", f"{day_str} 23:59:59")


def find_checkins_for_employee_date(
    employee_name: str, on_date: str | date | datetime | None = None
) -> list[dict]:
    """
    Return all checkins for one employee on one day, sorted by time.

    Defaults to today if on_date is not supplied.
    """
    if not employee_name:
        return []
    day = on_date if on_date is not None else today()
    start, end = _day_bounds(day)
    return frappe.get_all(
        "Employee Checkin",
        filters={
            "employee": employee_name,
            "time": ["between", [start, end]],
        },
        fields=list(CHECKIN_FIELDS),
        order_by="time asc",
        limit=0,
    )


def find_last_checkin_for_employee(employee_name: str) -> dict | None:
    """Return the most recent checkin for one employee, or None."""
    if not employee_name:
        return None
    rows = frappe.get_all(
        "Employee Checkin",
        filters={"employee": employee_name},
        fields=list(CHECKIN_FIELDS),
        order_by="time desc",
        limit=1,
    )
    return rows[0] if rows else None


def find_checkins_in_range(
    employee_name: str,
    from_date: str | date,
    to_date: str | date,
) -> list[dict]:
    """Return checkins for one employee within an inclusive date range."""
    if not employee_name:
        return []
    start_day = str(from_date)[:10]
    end_day = str(to_date)[:10]
    return frappe.get_all(
        "Employee Checkin",
        filters={
            "employee": employee_name,
            "time": ["between", [f"{start_day} 00:00:00", f"{end_day} 23:59:59"]],
        },
        fields=list(CHECKIN_FIELDS),
        order_by="time asc",
        limit=0,
    )


def count_checkins_today(employee_name: str) -> int:
    """Return how many checkins exist today for the employee."""
    if not employee_name:
        return 0
    start, end = _day_bounds(today())
    return frappe.db.count(
        "Employee Checkin",
        filters={
            "employee": employee_name,
            "time": ["between", [start, end]],
        },
    )