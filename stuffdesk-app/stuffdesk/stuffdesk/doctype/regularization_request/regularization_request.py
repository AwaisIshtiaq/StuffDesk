"""
Controller for Regularization Request.

Lifecycle (mirrors the Leave Application v16 pattern):
    Employee creates Draft (docstatus=0, status='Open')
    Approver sets status='Approved'/'Rejected'
    Approver submits -> docstatus=1
    on_submit: if Approved, creates Employee Checkin with corrected time

Duplicates are rejected — a checkin at the same employee+log_type+time
cannot be created twice.
"""

from __future__ import annotations

import frappe
from frappe.model.document import Document
from frappe.utils import now_datetime


class RegularizationRequest(Document):
    def validate(self) -> None:
        # Auto-populate approved_by / approval_date when decided.
        if self.status in ("Approved", "Rejected") and not self.approved_by:
            self.approved_by = frappe.session.user
            self.approval_date = now_datetime()

        # Sanity: requested_time date must match the request's date field.
        if self.date and self.requested_time:
            requested_date = str(self.requested_time)[:10]
            if requested_date != str(self.date):
                frappe.throw(
                    f"Corrected punch time ({requested_date}) must be on the "
                    f"same day as the attendance date ({self.date}).",
                    frappe.ValidationError,
                )

    def on_submit(self) -> None:
        # Only create a checkin if the request was approved.
        if self.status != "Approved":
            return

        # Prevent duplicate checkins at the same employee+log_type+time.
        existing = frappe.db.exists(
            "Employee Checkin",
            {
                "employee": self.employee,
                "log_type": self.log_type,
                "time": self.requested_time,
            },
        )
        if existing:
            frappe.throw(
                f"An Employee Checkin ({self.log_type}) already exists at "
                f"{self.requested_time} for {self.employee}. "
                f"Cannot create a duplicate.",
                frappe.ValidationError,
            )

        # Create the corrected Employee Checkin.
        checkin = frappe.get_doc(
            {
                "doctype": "Employee Checkin",
                "employee": self.employee,
                "log_type": self.log_type,
                "time": self.requested_time,
            }
        )
        checkin.insert(ignore_permissions=True)

        # Record the created checkin name without re-triggering save.
        frappe.db.set_value(
            "Regularization Request",
            self.name,
            "created_checkin",
            checkin.name,
            update_modified=False,
        )

    def on_cancel(self) -> None:
        # If a checkin was created by this request, cancel/delete it.
        if not self.created_checkin:
            return
        if not frappe.db.exists("Employee Checkin", self.created_checkin):
            return

        checkin = frappe.get_doc("Employee Checkin", self.created_checkin)
        # Employee Checkin is not submittable, so delete directly.
        frappe.delete_doc(
            "Employee Checkin",
            checkin.name,
            force=True,
            ignore_permissions=True,
        )
        frappe.db.set_value(
            "Regularization Request",
            self.name,
            "created_checkin",
            None,
            update_modified=False,
        )