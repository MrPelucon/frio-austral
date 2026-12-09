"""Autorización central por acción; los querysets limitan propiedad."""
from rest_framework.permissions import BasePermission
from accounts.permissions import allowed


class BusinessPermission(BasePermission):
    def has_permission(self, request, view):
        codes = view.permission_map.get(getattr(view, "action", request.method), ())
        return any(allowed(request.user, code) for code in codes)
