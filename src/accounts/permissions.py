"""Reusable RBAC permission classes."""
from rest_framework import permissions


class RolePermission(permissions.BasePermission):
    """Allow only listed platform roles (set ``allowed_roles`` on the view)."""

    message = "Your role does not allow this operation."

    def has_permission(self, request, view):
        roles = getattr(view, "allowed_roles", None)
        if not roles:
            return True
        user = request.user
        return bool(user and user.is_authenticated and user.has_platform_role(*roles))


class IsOwnerOrAdmin(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        owner = getattr(obj, "user", None) or getattr(obj, "customer", None)
        return request.user.is_superuser or owner == request.user
