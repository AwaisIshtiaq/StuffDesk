"""
Role-based access control decorator.

Wraps a frappe.whitelist() method so that only users with at least
one of the specified roles can execute it. The Decorator pattern is
applied here per Master Prompt 7.2 to keep permission checks out of
business logic — each API method declares its required roles at the
top, and the decorator enforces them uniformly.

Stack order matters:
    @frappe.whitelist()          <- outermost, registers the method
    @require_roles("HR Manager") <- inner, enforces the roles
    def my_api_method():
        ...

If @require_roles is placed above @frappe.whitelist, Frappe will
register the inner wrapper under the wrong name and calls will 404.
"""

import functools

import frappe


def require_roles(*roles: str):
    """
    Return a decorator enforcing role membership on a whitelisted method.

    A user passes if they hold AT LEAST ONE of the given roles.
    The Administrator user and any holder of the System Manager role
    always pass — this mirrors Frappe's own permission model, where
    those accounts are treated as super-users.
    """
    if not roles:
        raise ValueError(
            "require_roles() must be called with at least one role name"
        )

    allowed = frozenset(roles)

    def decorator(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            user = frappe.session.user

            if not user or user == "Guest":
                frappe.throw(
                    "Please log in to access this resource.",
                    frappe.PermissionError,
                )

            # The Administrator user is Frappe's system account and
            # always has full access (built-in behaviour, not invented).
            if user == "Administrator":
                return fn(*args, **kwargs)

            user_roles = frozenset(frappe.get_roles(user))

            # System Manager is Frappe's highest administrative role
            # and is treated as a super-role by the framework itself.
            if "System Manager" in user_roles:
                return fn(*args, **kwargs)

            if not (user_roles & allowed):
                frappe.throw(
                    "You do not have permission to access this resource.",
                    frappe.PermissionError,
                )

            return fn(*args, **kwargs)

        return wrapper

    return decorator