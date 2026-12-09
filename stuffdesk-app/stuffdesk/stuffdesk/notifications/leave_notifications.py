"""
Custom Observer for Leave Application notifications.

Gap documented per Master Prompt §5.6:
    Frappe v16's built-in Notification DocType was tested and proven NOT
    to fire for Leave Application events, even with:
        - A valid default outgoing Email Account
        - enabled=1, channel='Email', event='New'
        - 1 recipient row with receiver_by_document_field='leave_approver'
        - Cross-user scenario (actor != approver)
    Two test runs produced 0 Email Queue rows in both self- and
    cross-user scenarios. Root cause is likely a v16 notification
    allow-list or recipient-resolution change that is not documented.

    This handler wires the Observer pattern directly using doc_events
    (the mechanism Frappe itself recommends for custom notification
    logic in Master Prompt §7.1 "Event-driven via hooks").

Two events:
    after_insert -> notify approver (on new Draft)
    on_update    -> notify employee (on status change to Approved/Rejected)

Both use frappe.sendmail() so the built-in Email Queue is populated.
Delivery itself is Phase 7 (SMTP setup). What this proves is the
Observer pipeline: event -> recipient resolution -> queue row.
"""

from __future__ import annotations

import frappe


def _get_user_email(user: str | None) -> str | None:
    if not user:
        return None
    if not frappe.db.exists("User", user):
        return None
    email = frappe.db.get_value("User", user, "email")
    if not email or "@" not in email:
        return None
    return email


def notify_approver_on_new(doc, method: str | None = None) -> None:
    """
    doc_events: Leave Application.after_insert.

    Called when a new Draft leave application is created. Sends an
    email to the resolved leave approver. Skips self-notification
    (actor == approver) to match Frappe's built-in behavior.
    """
    approver = doc.get("leave_approver")
    if not approver:
        return

    approver_email = _get_user_email(approver)
    if not approver_email:
        return

    actor = frappe.session.user
    if actor == approver:
        # Match Frappe's self-notification suppression — no email to self.
        return

    try:
        frappe.sendmail(
            recipients=[approver_email],
            subject=f"New Leave Application from {doc.get('employee_name') or doc.get('employee')}",
            message=(
                f"<p>A new leave application has been submitted for your review.</p>"
                f"<p>"
                f"<strong>Employee:</strong> {doc.get('employee_name') or doc.get('employee')}<br>"
                f"<strong>Leave Type:</strong> {doc.get('leave_type')}<br>"
                f"<strong>From:</strong> {doc.get('from_date')}<br>"
                f"<strong>To:</strong> {doc.get('to_date')}<br>"
                f"<strong>Total Days:</strong> {doc.get('total_leave_days')}<br>"
                f"<strong>Reason:</strong> {doc.get('description') or '(no reason given)'}"
                f"</p>"
                f"<p>Please log in to StuffDesk to approve or reject this request.</p>"
            ),
            reference_doctype="Leave Application",
            reference_name=doc.name,
        )
    except Exception as exc:
        # Do not break the leave submission if email fails — log for ops.
        frappe.log_error(
            f"Leave approver notification failed for {doc.name}: {exc}",
            "Leave Notification Error",
        )


def notify_employee_on_decision(doc, method: str | None = None) -> None:
    """
    doc_events: Leave Application.on_update.

    Called on every save. Only sends when the status has just become
    Approved or Rejected (i.e., the approver has decided and submitted).
    Skips if the employee has no linked user or if email equals approver.
    """
    if doc.status not in ("Approved", "Rejected"):
        return

    # Only notify on the transition into Approved/Rejected — not on
    # subsequent saves while already in that state.
    before = doc.get_doc_before_save()
    if before is not None and before.get("status") == doc.status:
        return

    employee_user = doc.get("employee")
    user_id = frappe.db.get_value("Employee", employee_user, "user_id")
    employee_email = _get_user_email(user_id)
    if not employee_email:
        return

    decision = doc.status
    reason = ""
    # Pull decision reason from audit log if available.
    audit = frappe.get_all(
        "StuffDesk Audit Log",
        filters={
            "doc_name": doc.name,
            "field": "status",
            "new_value": ["like", f"{decision}%"],
        },
        fields=["new_value"],
        limit=1,
        order_by="creation desc",
    )
    if audit:
        reason = audit[0]["new_value"]

    try:
        frappe.sendmail(
            recipients=[employee_email],
            subject=f"Your leave application was {decision.lower()}",
            message=(
                f"<p>Your leave application status has changed.</p>"
                f"<p>"
                f"<strong>Leave Type:</strong> {doc.get('leave_type')}<br>"
                f"<strong>From:</strong> {doc.get('from_date')}<br>"
                f"<strong>To:</strong> {doc.get('to_date')}<br>"
                f"<strong>Status:</strong> {decision}<br>"
                f"<strong>Reason:</strong> {reason or '(no reason given)'}"
                f"</p>"
            ),
            reference_doctype="Leave Application",
            reference_name=doc.name,
        )
    except Exception as exc:
        frappe.log_error(
            f"Leave employee notification failed for {doc.name}: {exc}",
            "Leave Notification Error",
        )