"""
Facade over HRMS Employee data for the "me" endpoints.

The Next.js BFF calls these two methods via
    /api/method/stuffdesk.stuffdesk.api.me.get_my_profile
    /api/method/stuffdesk.stuffdesk.api.me.get_my_org_chart

Both methods are whitelisted (callable) and role-gated (Decorator
pattern via @require_roles). Data access goes through the Repository
layer only — no direct frappe.get_all calls here (Master Prompt §7.4).

Master Prompt §8 permission model applied:
    - Employees see only their own data (self)
    - Managers see their direct and indirect reports (descendants)
    - Nobody sees peers or upward beyond their own reports_to field

The org chart is therefore rooted at the current user. A non-manager
receives a single-node tree (themselves), which is the correct and
compliant result.
"""

from __future__ import annotations

import frappe

from stuffdesk.stuffdesk.repository.employee import (
    find_by_user_id,
    find_direct_reports,
    get_employee,
)
from stuffdesk.stuffdesk.utils.permissions import require_roles


# Hard cap on tree depth to protect against malformed data (cycles,
# excessive nesting) producing runaway queries. Most real orgs are
# 4-6 levels; 5 is a safe MVP default.
MAX_ORG_DEPTH = 5


def _get_current_employee_name() -> str:
    """
    Resolve the Employee record linked to the current Frappe user.

    Raises a PermissionError with a clear message if the user has no
    Employee record. The BFF treats this as "not set up yet" and can
    show a friendly page.
    """
    user = frappe.session.user
    employee_name = find_by_user_id(user)
    if not employee_name:
        frappe.throw(
            "No Employee record is linked to your user account. "
            "Please contact HR.",
            frappe.PermissionError,
        )
    return employee_name


@frappe.whitelist()
@require_roles("Employee")
def get_my_profile() -> dict:
    """
    Return the current user's Employee profile.

    Fields are the PROFILE_FIELDS allowlist from the repository.
    Never includes salary, bank details, or personal contact data.
    """
    employee_name = _get_current_employee_name()
    profile = get_employee(employee_name)
    if profile is None:
        frappe.throw(
            "Employee record could not be loaded.",
            frappe.DoesNotExistError,
        )
    return profile


@frappe.whitelist()
@require_roles("Employee")
def get_my_org_chart() -> dict:
    """
    Return the org chart subtree rooted at the current user.

    The root node carries the full PROFILE_FIELDS set (the user's own
    data). Descendant nodes carry only ORG_NODE_FIELDS (name, title,
    department, image) — nothing sensitive.

    When MAX_ORG_DEPTH is reached, the node is marked
    `truncated: true` and its `reports` list is empty, so the UI can
    show "… more reports" affordance.
    """
    employee_name = _get_current_employee_name()
    root = get_employee(employee_name)
    if root is None:
        frappe.throw(
            "Employee record could not be loaded.",
            frappe.DoesNotExistError,
        )
    _attach_reports(root, depth=0)
    return root


def _attach_reports(node: dict, depth: int) -> None:
    """
    Recursively attach direct reports to a node, in place.

    Kept private to this module — it is a structural helper, not a
    public API method. Depth cap prevents runaway recursion if the
    reports_to field ever contains a cycle (defensive, not expected
    in valid data).
    """
    if depth >= MAX_ORG_DEPTH:
        node["reports"] = []
        node["truncated"] = True
        return

    children = find_direct_reports(node["name"])
    for child in children:
        _attach_reports(child, depth + 1)

    node["reports"] = children
    node["truncated"] = False