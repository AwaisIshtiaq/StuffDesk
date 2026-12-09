"""
Facade for attendance operations on Employee Checkin.

Wraps repository reads + business logic. Only whitelisted methods
are callable over HTTP. Each is role-gated by @require_roles from
stuffdesk.utils.permissions. Employee is resolved from the session
user — never accepted from the client.

Business rules:
    - check_in:  creates Employee Checkin with log_type='IN'
    - check_out: creates Employee Checkin with log_type='OUT'
    - get_my_today_status: returns today's checkins + computed status

Timezone (Master Prompt §12): Phase 2 MVP uses now_datetime(), which
returns the site's configured timezone (Asia/Riyadh per Company).
Full UTC storage + per-user conversion is Phase 7 hardening,
documented as a known limitation in the Phase 2 completion report.
"""

from __future__ import annotations

import frappe
from frappe.utils import now_datetime

from stuffdesk.stuffdesk.repository.attendance import (
    find_checkins_for_employee_date,
)
from stuffdesk.stuffdesk.repository.employee import find_by_user_id
from stuffdesk.stuffdesk.utils.permissions import require_roles


def _get_current_employee_name() -> str:
    """Resolve the Employee linked to the current session user."""
    user = frappe.session.user
    employee_name = find_by_user_id(user)
    if not employee_name:
        frappe.throw(
            "No Employee record is linked to your user account. "
            "Please contact HR.",
            frappe.PermissionError,
        )
    return employee_name


def _create_checkin(
    log_type: str,
    latitude: float | None,
    longitude: float | None,
) -> dict:
    if log_type not in ("IN", "OUT"):
        frappe.throw("log_type must be IN or OUT", frappe.ValidationError)

    employee = _get_current_employee_name()

    doc = frappe.get_doc(
        {
            "doctype": "Employee Checkin",
            "employee": employee,
            "log_type": log_type,
            "time": now_datetime(),
            "latitude": latitude,
            "longitude": longitude,
        }
    )
    doc.insert(ignore_permissions=True)
    frappe.db.commit()

    return {
        "name": doc.name,
        "employee": employee,
        "log_type": log_type,
        "time": str(doc.time),
        "latitude": doc.latitude,
        "longitude": doc.longitude,
    }


@frappe.whitelist()
@require_roles("Employee")
def check_in(
    latitude: float | None = None, longitude: float | None = None
) -> dict:
    """Create an IN checkin for the current user with optional coordinates."""
    return _create_checkin("IN", latitude, longitude)


@frappe.whitelist()
@require_roles("Employee")
def check_out(
    latitude: float | None = None, longitude: float | None = None
) -> dict:
    """Create an OUT checkin for the current user with optional coordinates."""
    return _create_checkin("OUT", latitude, longitude)


@frappe.whitelist()
@require_roles("Employee")
def get_my_today_status() -> dict:
    """
    Return today's checkins for the current user with computed status.

    status:
        Not Started : zero checkins today
        Checked In  : latest checkin is IN
        Completed   : latest checkin is OUT
    """
    employee = _get_current_employee_name()
    checkins = find_checkins_for_employee_date(employee)

    if not checkins:
        status = "Not Started"
    else:
        latest_log_type = checkins[-1]["log_type"]
        status = "Checked In" if latest_log_type == "IN" else "Completed"

    return {
        "employee": employee,
        "status": status,
        "checkins": [
            {
                "name": c["name"],
                "log_type": c["log_type"],
                "time": str(c["time"]),
                "latitude": c.get("latitude"),
                "longitude": c.get("longitude"),
            }
            for c in checkins
        ],
        "last_checkin_time": str(checkins[-1]["time"]) if checkins else None,
    }