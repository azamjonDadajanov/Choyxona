from rest_framework.permissions import BasePermission, SAFE_METHODS

from apps.users.models import User


class RolePermission(BasePermission):
    """Allow access only to authenticated users with one of `view.allowed_roles`.

    Super admins always pass. If `allowed_roles` is missing, any authenticated user passes.
    """

    message = "You do not have permission to perform this action."

    def has_permission(self, request, view):
        user = request.user
        if not (user and user.is_authenticated):
            return False
        if user.is_superuser or user.role == User.Role.SUPER_ADMIN:
            return True
        allowed = getattr(view, "allowed_roles", None)
        if allowed is None:
            return True
        if isinstance(allowed, str):
            allowed = [allowed]
        return user.role in allowed


class ReadOnlyOrRolePermission(RolePermission):
    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return bool(request.user and request.user.is_authenticated)
        return super().has_permission(request, view)


class IsStaffMember(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and (user.is_staff_role or user.is_superuser))


class IsOwnerOrReadOnly(BasePermission):
    """Object-level check for customer-owned objects."""

    def has_object_permission(self, request, view, obj):
        if request.user.is_staff_role or request.user.is_superuser:
            return True
        owner = getattr(obj, "user", None) or getattr(obj, "customer", None) or getattr(obj, "created_by", None)
        return owner == request.user
