"""Perfiles iniciales; los nombres solo identifican grupos de configuración."""
from django.contrib.auth.models import Group, Permission
from django.db import transaction

ALL_PERMISSIONS = ["manage_access","view_fleet","view_all_routes","view_own_routes","operate_own_routes","manage_fleet","manage_monitoring","register_readings","manage_incidents","add_incident_action","request_assistance"]
OPERATIONAL_PERMISSIONS = set(ALL_PERMISSIONS) - {"manage_access"}

DRIVER = {"view_own_routes", "operate_own_routes", "register_readings", "add_incident_action"}
OPERATIONS = {"view_fleet", "view_all_routes", "manage_monitoring", "register_readings",
              "manage_incidents", "add_incident_action", "request_assistance"}
DEFAULT_ROLES = {
    "administrador": set(ALL_PERMISSIONS),
    "encargado_operaciones": OPERATIONS,
    "conductor": DRIVER,
    # Los usuarios existentes conservan sus grupos y su acceso legítimo.
    "gerente": OPERATIONS,
    "operador_logistico": OPERATIONS,
}


def permission_catalog():
    return Permission.objects.filter(content_type__app_label="accounts",
        content_type__model="accesssession", codename__in=ALL_PERMISSIONS)


@transaction.atomic
def seed_roles():
    for name, codes in DEFAULT_ROLES.items():
        group, _ = Group.objects.get_or_create(name=name)
        group.permissions.add(*permission_catalog().filter(codename__in=codes))
