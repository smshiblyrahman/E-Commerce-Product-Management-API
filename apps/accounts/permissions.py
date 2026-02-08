# apps/accounts/permissions.py

from rest_framework.permissions import BasePermission


class IsAdmin(BasePermission):
    """Only users with 'admin' role can access."""
    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role == "admin"
        )


class IsManagerOrAdmin(BasePermission):
    """Users with 'admin' or 'manager' role can access."""
    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role in ["admin", "manager"]
        )


class IsOwnerOrAdmin(BasePermission):
    """
    Object-level permission: allow access if user is the object owner
    or an admin.
    """
    def has_object_permission(self, request, view, obj):
        if request.user.role == "admin":
            return True
        return obj == request.user
