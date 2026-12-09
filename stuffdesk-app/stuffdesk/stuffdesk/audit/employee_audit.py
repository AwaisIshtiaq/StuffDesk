"""
Observer handlers for Employee change auditing.

Wired via `doc_events` in hooks.py:
    Employee.after_insert -> log_sensitive_insert
    Employee.on_update    -> log_sensitive_changes

Every change to a field in SENSITIVE_FIELDS becomes one row in the
StuffDesk Audit Log DocType. Fields outside the allowlist are never
logged (Rule 21: do not collect more than needed).

Pattern: Observer (Master Prompt 7.4 — Audit log).

Note on ignore_permissions=True:
The audit log is system-maintained. HR Users who edit an Employee
should not also need direct `create` permission on the audit DocType
in order for the audit trail to work. This is the documented
system-level exception per Master Prompt §8.
"""

from __future__ import annotations

import frappe
from frappe.utils import now_datetime


# Fields whose changes MUST be audited (Master Prompt §8).
# Extend only when a new sensitive Employee field is introduced.
SENSITIVE_FIELDS: tuple[str, ...] = (
    "designation",
    "reports_to",
    "user_id",
    "company",
    "department",
    "status",
)


def _create_audit_row(
    *,
    doc_name: str,
    field: str,
    old_value: str | None,
    new_value: str | None,
) -> None:
    """
    Insert one audit row for a single field change.

    `old_value` is None on inserts; `new_value` is None on deletes of
    a value (field cleared). Frappe stores NULL as empty string in
    Data fields, so we normalize None -> "" here for storage.
    """
    frappe.get_doc(
        {
            "doctype": "StuffDesk Audit Log",
            "user": frappe.session.user,
            "timestamp": now_datetime(),
            "doctype_name": "Employee",
            "doc_name": doc_name,
            "field": field,
            "old_value": old_value if old_value is not None else "",
            "new_value": new_value if new_value is not None else "",
        }
    ).insert(ignore_permissions=True)


def log_sensitive_insert(doc, method: str | None = None) -> None:
    """doc_events hook: Employee.after_insert.

    Records the initial value of every non-empty sensitive field as
    "new" (no old value). Gives us a baseline for future diffs.
    """
    for field in SENSITIVE_FIELDS:
        val = doc.get(field)
        if val:
            _create_audit_row(
                doc_name=doc.name,
                field=field,
                old_value=None,
                new_value=str(val),
            )


def log_sensitive_changes(doc, method: str | None = None) -> None:
    """doc_events hook: Employee.on_update.

    Diffs the saved doc against its pre-save state and writes one
    audit row for every sensitive field whose value changed.
    """
    before = doc.get_doc_before_save()
    if before is None:
        # Defensive: newly created doc that fired on_update without
        # after_insert having run. Log current state as the baseline.
        log_sensitive_insert(doc, method)
        return

    for field in SENSITIVE_FIELDS:
        old_val = before.get(field)
        new_val = doc.get(field)
        if old_val == new_val:
            continue
        _create_audit_row(
            doc_name=doc.name,
            field=field,
            old_value=str(old_val) if old_val else None,
            new_value=str(new_val) if new_val else None,
        )