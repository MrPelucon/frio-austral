"""Inicializacion interactiva de una BD local nueva, sin modificar cuentas existentes."""
from getpass import getpass
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from accounts.roles import seed_roles
from fleet.models import Branch
from monitoring.models import Sensor, SensorAssignment
from tracker.models import Truck, Route
from monitoring.services import register_reading
from django.utils import timezone


def is_empty():
    return not any(model.objects.exists() for model in (get_user_model(), Group, Branch, Sensor, Truck))


def read_password(label, users):
    while True:
        password = getpass(label + " (mínimo 10 caracteres): ")
        if len(password) < 10:
            print("La contraseña debe tener al menos 10 caracteres. Inténtelo nuevamente.")
            continue
        if password != getpass("Repita la contraseña: "):
            print("Las contraseñas no coinciden. Inténtelo nuevamente.")
            continue
        try:
            for user in users:
                validate_password(password, user)
        except ValidationError as exc:
            print("Contraseña rechazada: " + "; ".join(exc.messages))
            continue
        return password


def initialize_accounts(password, demo_password=None, driver_password=None):
    with transaction.atomic():
        if not is_empty():
            raise CommandError("La base dejo de estar vacia; no se modificaron cuentas.")
        admin = get_user_model()(username="administrador", first_name="Administrador")
        seed_roles()
        admin.set_password(password)
        admin.save()
        call_command("grant_access_admin", username=admin.username, confirm=True)
        if demo_password:
            # Un solo argumento conserva la contraseña aunque empiece con guion.
            call_command("seed_demo", f"--password={demo_password}", driver_password=driver_password)
            call_command("seed_monitoring", demo=True)
            # Crear una primera lectura identificada por sensor, sin retocar LEGACY.
            for assignment in SensorAssignment.objects.filter(ended_at__isnull=True).select_related("truck"):
                route = Route.objects.get(truck=assignment.truck, is_active=True)
                register_reading(assignment_id=assignment.pk, route_id=route.pk,
                                 recorded_at=timezone.now(), temperature_c=-20.0)


class Command(BaseCommand):
    help = "Prepara roles y administrador, con datos demo opcionales, solo en una base vacia."

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("Solo se permite en desarrollo local (DEBUG=1).")
        if not is_empty():
            self.stdout.write("Base ya inicializada: se conservan usuarios, roles y datos.")
            self.stdout.write("Si falta un administrador, consulte la guia de aprovisionamiento manual.")
            return
        User = get_user_model()
        if input("Inicializar roles y administrador de negocio en la base vacia? [s/N]: ").strip().lower() not in ("s", "si", "sí"):
            self.stdout.write("Inicializacion de cuentas omitida. Consulte README antes de iniciar sesion.")
            return
        admin = User(username="administrador", first_name="Administrador")
        password = read_password("Contrasena para administrador", [admin])
        demo = input("Crear 35 camiones ficticios y cuentas gerencia / hernan? [s/N]: ").strip().lower() in ("s", "si", "sí")
        demo_password = read_password("Contrasena compartida SOLO de las cuentas demo",
            [User(username="gerencia"), User(username="hernan")]) if demo else None
        if demo and password == demo_password:
            raise CommandError("Use una contrasena distinta para el administrador y las cuentas demo.")
        initialize_accounts(password, demo_password)
        self.stdout.write(self.style.SUCCESS("Administrador creado sin privilegios staff ni superuser."))
        if demo:
            self.stdout.write("Cuentas de demostracion: gerencia y hernan. Use la clave que eligio.")
