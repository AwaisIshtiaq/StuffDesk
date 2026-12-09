"""
Facade for leave operations. Wraps repository reads + HRMS writes.

HRMS v16 lifecycle (the flow our API must respect):
    1. apply  -> create DRAFT (docstatus=0, status='Open')
    2. decide -> set status='Approved'/'Rejected', then SUBMIT (docstatus=1)
    HRMS rejects submit with status='Open'/'Cancelled'.

Every method is role-gated. Every write uses HRMS's standard DocType
methods (insert/submit/save) so doc_events, notifications, and HRMS's
own validation all fire.

Approve/reject implement Command pattern per Master Prompt §7.4.
"""

from __future__ import annotations

import frappe
from frappe.utils import nowdate

from stuffdesk.stuffdesk.repository.employee import find_by_user_id
from stuffdesk.stuffdesk.repository.leave import (
    compute_leave_balance,
    list_applications_for_employee,
    list_pending_approvals_for_user,
)
from stuffdesk.stuffdesk.utils.permissions import require_roles


def _get_current_employee_name() -> str:
    user = frappe.session.user
    employee_name = find_by_user_id(user)
    if not employee_name:
        frappe.throw(
            "No Employee record is linked to your user account. "
            "Please contact HR.",
            frappe.PermissionError,
        )
    return employee_name


def _write_audit(
    application_name: str, action: str, reason: str | None
) -> None:
    """Write one StuffDesk Audit Log row for an approve/reject action."""
    frappe.get_doc(
        {
            "doctype": "StuffDesk Audit Log",
            "user": frappe.session.user,
            "timestamp": frappe.utils.now_datetime(),
            "doctype_name": "Leave Application",
            "doc_name": application_name,
            "field": "status",
            "old_value": "Open",
            "new_value": f"{action} — {reason or '(no reason given)'}",
        }
    ).insert(ignore_permissions=True)


@frappe.whitelist()
@require_roles("Employee")
def apply_leave(
    leave_type: str,
    from_date: str,
    to_date: str,
    reason: str | None = None,
) -> dict:
    """
    Create a Draft leave application for the current user.

    HRMS v16 requires Draft state first. The approver transitions
    status to Approved/Rejected and submits in one step.
    """
    employee = _get_current_employee_name()

    if not leave_type or not from_date or not to_date:
        frappe.throw(
            "leave_type, from_date, and to_date are required",
            frappe.ValidationError,
        )

    emp = frappe.db.get_value(
        "Employee", employee, ["company", "reports_to"], as_dict=True
    )
    if not emp or not emp.get("company"):
        frappe.throw(
            "Employee is missing a company assignment. Contact HR.",
            frappe.ValidationError,
        )

    manager_employee = emp.get("reports_to")
    leave_approver = "Administrator"
    if manager_employee:
        manager_user = frappe.db.get_value(
            "Employee", manager_employee, "user_id"
        )
        if manager_user:
            leave_approver = manager_user

    doc = frappe.get_doc(
        {
            "doctype": "Leave Application",
            "employee": employee,
            "leave_type": leave_type,
            "company": emp["company"],
            "from_date": from_date,
            "to_date": to_date,
            "description": reason or "",
            "leave_approver": leave_approver,
            "posting_date": nowdate(),
        }
    )
    # Insert only — do NOT submit. HRMS rejects submit with status='Open'.
    doc.insert(ignore_permissions=True)
    frappe.db.commit()

    return {
        "name": doc.name,
        "status": doc.status,
        "docstatus": doc.docstatus,
        "total_leave_days": doc.total_leave_days,
        "leave_approver": doc.leave_approver,
    }


@frappe.whitelist()
@require_roles("Employee")
def list_my_leave() -> list[dict]:
    """Return every leave application for the current user."""
    employee = _get_current_employee_name()
    return list_applications_for_employee(employee)


@frappe.whitelist()
@require_roles("Employee")
def get_my_balances() -> list[dict]:
    """Return current user's computed leave balance per leave type."""
    employee = _get_current_employee_name()
    return compute_leave_balance(employee)


@frappe.whitelist()
@require_roles("Employee", "Leave Approver", "HR Manager")
def list_pending_approvals() -> list[dict]:
    """Return draft leave applications where the current user is approver."""
    return list_pending_approvals_for_user(frappe.session.user)


def _decide_leave(
    application_name: str,
    decision: str,
    reason: str | None,
) -> dict:
    """
    Shared approve/reject logic (Command pattern — audited).

    v16 flow: validate state -> set status -> submit -> audit.
    """
    if decision not in ("Approved", "Rejected"):
        frappe.throw(
            "decision must be 'Approved' or 'Rejected'",
            frappe.ValidationError,
        )

    doc = frappe.get_doc("Leave Application", application_name)

    if doc.docstatus != 0:
        frappe.throw(
            f"Cannot decide on {application_name}: docstatus is "
            f"{doc.docstatus}, must be 0 (Draft). Cancelled or already-"
            f"submitted applications cannot be decided.",
            frappe.ValidationError,
        )
    if doc.status != "Open":
        frappe.throw(
            f"Application {application_name} is already {doc.status}",
            frappe.ValidationError,
        )

    is_assigned_approver = doc.leave_approver == frappe.session.user
    has_hr_role = "HR Manager" in frappe.get_roles(frappe.session.user)
    if not (is_assigned_approver or has_hr_role):
        frappe.throw(
            "You are not the assigned approver for this application",
            frappe.PermissionError,
        )

    old_status = doc.status
    doc.status = decision
    # Submit fires HRMS on_submit -> ledger entry (Approved only).
    doc.submit()
    frappe.db.commit()

    _write_audit(application_name, decision, reason)

    return {
        "name": doc.name,
        "old_status": old_status,
        "new_status": doc.status,
        "docstatus": doc.docstatus,
        "decided_by": frappe.session.user,
        "reason": reason or "",
    }


@frappe.whitelist()
@require_roles("Employee", "Leave Approver", "HR Manager")
def approve_leave(
    application_name: str, reason: str | None = None
) -> dict:
    """Approve a draft leave application. Command pattern — audited."""
    return _decide_leave(application_name, "Approved", reason)


@frappe.whitelist()
@require_roles("Employee", "Leave Approver", "HR Manager")
def reject_leave(
    application_name: str, reason: str | None = None
) -> dict:
    """Reject a draft leave application. Command pattern — audited."""
    return _decide_leave(application_name, "Rejected", reason)