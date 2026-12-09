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
from accounts.demo_credentials import DEMO_PASSWORD, demo_users, write_demo_credentials, check_demo_file
from fleet.models import Branch
from monitoring.models import Sensor, SensorAssignment
from tracker.models import Truck, Route
from monitoring.services import register_reading
from django.utils import timezone


def is_empty():
    return not any(model.objects.exists() for model in (get_user_model(), Group, Branch, Sensor, Truck))


def read_password(label, users):
    password = getpass(label + ": ")
    if len(password) < 10 or password != getpass("Repita la contrasena: "):
        raise CommandError("Use al menos 10 caracteres y confirme la misma contrasena.")
    try:
        for user in users:
            validate_password(password, user)
    except ValidationError as exc:
        raise CommandError("; ".join(exc.messages)) from exc
    return password


class Command(BaseCommand):
    help = "Prepara roles y administrador, con datos demo opcionales, solo en una base vacia."

    def add_arguments(self, parser):
        parser.add_argument("--actualizar-demo", action="store_true", help="Actualizar solo las claves de las dos cuentas demo existentes, con confirmacion.")

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("Solo se permite en desarrollo local (DEBUG=1).")
        if options["actualizar_demo"]:
            if not demo_users():
                raise CommandError("No se reconocieron ambas cuentas demo originales; no se modificaran usuarios.")
            if input("Restablecer solo las claves demo de gerencia y hernan? [s/N]: ").strip().lower() not in ("s", "si", "sí"):
                self.stdout.write("Actualizacion cancelada; cuentas intactas.")
                return
            check_demo_file()
            with transaction.atomic():
                users = demo_users()
                if not users:
                    raise CommandError("Las cuentas demo cambiaron; no se modificaran usuarios.")
                locked = list(get_user_model().objects.select_for_update().filter(pk__in=[u.pk for u in users]))
                if {u.pk for u in demo_users()} != {u.pk for u in locked}:
                    raise CommandError("Las cuentas demo cambiaron; no se modificaran usuarios.")
                for user in locked:
                    if not user.check_password(DEMO_PASSWORD):
                        user.set_password(DEMO_PASSWORD)
                        user.save(update_fields=["password"])
            if not write_demo_credentials():
                raise CommandError("No se pudieron verificar las credenciales demo.")
            self.stdout.write(self.style.SUCCESS("Cuentas demo actualizadas. Consulte credenciales demo.txt."))
            return
        if not is_empty():
            self.stdout.write("Base ya inicializada: se conservan usuarios, roles y datos.")
            if write_demo_credentials():
                self.stdout.write("Credenciales verificadas en credenciales demo.txt.")
            elif demo_users():
                self.stdout.write("Las claves demo existentes se conservan. El TXT anterior, si existe, no esta verificado. Para actualizar: python manage.py bootstrap_local --actualizar-demo")
            else:
                self.stdout.write("No se reconocieron las cuentas demo con sus permisos originales; no se modifican. El TXT anterior, si existe, no esta verificado.")
            self.stdout.write("Si falta un administrador, consulte la guia de aprovisionamiento manual.")
            return
        User = get_user_model()
        if input("Inicializar roles y administrador de negocio en la base vacia? [s/N]: ").strip().lower() not in ("s", "si", "sí"):
            self.stdout.write("Inicializacion de cuentas omitida. Consulte README antes de iniciar sesion.")
            return
        admin = User(username="administrador", first_name="Administrador")
        password = read_password("Contrasena para administrador", [admin])
        demo = input("Crear 35 camiones ficticios y cuentas gerencia / hernan? [s/N]: ").strip().lower() in ("s", "si", "sí")
        demo_password = DEMO_PASSWORD if demo else None
        if demo and password == demo_password:
            raise CommandError("Use una contrasena distinta para el administrador y las cuentas demo.")
        if demo:
            check_demo_file()
        with transaction.atomic():
            if not is_empty():
                raise CommandError("La base dejo de estar vacia; no se modificaron cuentas.")
            seed_roles()
            admin.set_password(password)
            admin.save()
            call_command("grant_access_admin", username=admin.username, confirm=True)
            if demo:
                call_command("seed_demo", password=demo_password)
                call_command("seed_monitoring", demo=True)
                # Crear una primera lectura identificada por sensor, sin retocar LEGACY.
                for assignment in SensorAssignment.objects.filter(ended_at__isnull=True).select_related("truck"):
                    route = Route.objects.get(truck=assignment.truck, is_active=True)
                    register_reading(assignment_id=assignment.pk, route_id=route.pk,
                                     recorded_at=timezone.now(), temperature_c=-20.0)
        self.stdout.write(self.style.SUCCESS("Administrador creado sin privilegios staff ni superuser."))
        if demo:
            if not write_demo_credentials():
                raise CommandError("No se pudieron verificar las credenciales demo.")
            self.stdout.write("Cuentas de demostracion: gerencia y hernan. Consulte credenciales demo.txt en la raiz.")
