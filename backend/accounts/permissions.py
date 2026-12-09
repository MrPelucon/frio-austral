"""Autorización consultada en la BD; nunca se confía en roles de un JWT."""
from django.utils import timezone
from rest_framework.permissions import BasePermission


def allowed(user, codename):
    return bool(user.is_authenticated and user.is_active and user.has_perm("accounts." + codename))


def can_view_route(user, route):
    return allowed(user, "view_all_routes") or (
        allowed(user, "view_own_routes") and route.driver_id == user.pk
        and route.date == timezone.localdate()
        and route.is_active
        and route.truck.is_active
    )


def can_operate_route(user, route):
    return (
        allowed(user, "operate_own_routes")
        and route.driver_id == user.pk
        and route.is_active
        and route.truck.is_active
        and route.date == timezone.localdate()
    )


def visible_routes(user, queryset):
    if allowed(user, "view_all_routes"):
        return queryset
    if allowed(user, "view_own_routes"):
        return queryset.filter(driver_id=user.pk, date=timezone.localdate(), is_active=True, truck__is_active=True)
    return queryset.none()


class CanManageAccess(BasePermission):
    def has_permission(self, request, view):
        return allowed(request.user, "manage_access")


class CanViewRoutes(BasePermission):
    def has_permission(self, request, view):
        return allowed(request.user, "view_all_routes") or allowed(request.user, "view_own_routes")

    def has_object_permission(self, request, view, obj):
        return can_view_route(request.user, obj)
