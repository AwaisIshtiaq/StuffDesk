"""
Controller for the StuffDesk Audit Log DocType.

Intentionally empty. Immutability is enforced by:
  - in_create = 1 in JSON (only new rows can be inserted)
  - every field marked read_only = 1 in JSON
  - permissions allow read only (HR Manager) or read+create
    (System Manager) — no write or delete for anyone
  - observer handlers in stuffdesk.audit.employee_audit use
    ignore_permissions=True to insert rows

No custom logic here. If future needs require validation (e.g. row
size limits), it goes here — not in the JSON.
"""

from frappe.model.document import Document


class StuffDeskAuditLog(Document):
    pass