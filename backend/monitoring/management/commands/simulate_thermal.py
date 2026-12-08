"""Genera muestras ficticias separadas por cinco minutos, sin modificar el reloj."""
from datetime import timedelta
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from django.contrib.auth import get_user_model
from django.db import transaction
from uuid import uuid4
from fleet.models import Branch
from tracker.models import Truck
from monitoring.models import Sensor
from monitoring.services import assign_sensor
from tracker.models import Route, TemperatureReading
from monitoring.models import SensorAssignment
from monitoring.services import register_reading


class Command(BaseCommand):
    help = "Simula mediciones de una ruta demo; patrones normal, critica, perdida, recuperacion."

    def add_arguments(self, parser):
        parser.add_argument("--route")
        parser.add_argument("--new-demo", action="store_true", help="Crea ruta, camión y sensor ficticios independientes con intervalo histórico libre.")
        parser.add_argument("--driver", default="hernan")
        parser.add_argument("--pattern", choices=["normal", "desviacion", "critica", "perdida", "recuperacion"], required=True)
        parser.add_argument("--samples", type=int, default=5)
        parser.add_argument("--demo", action="store_true")

    @transaction.atomic
    def handle(self, *args, **options):
        if not options["demo"] or not 1 <= options["samples"] <= 288:
            raise CommandError("Use --demo y entre 1 y 288 muestras, solo sobre datos ficticios.")
        if bool(options["route"]) == bool(options["new_demo"]):
            raise CommandError("Seleccione --route o --new-demo, no ambos.")
        now = timezone.now()
        if options["new_demo"]:
            driver = get_user_model().objects.filter(username=options["driver"], is_active=True).first()
            if driver is None:
                raise CommandError("Conductor no encontrado.")
            suffix = uuid4().hex[:8].upper()
            branch, _ = Branch.objects.get_or_create(code="SIM", defaults={"name": "Sede simulación", "city": "Castro"})
            truck = Truck.objects.create(code="SIM-"+suffix, plate="S"+suffix, city="Castro", branch=branch)
            start = now-timedelta(minutes=5*options["samples"])
            route = Route.objects.create(code="SIM-"+suffix, name="Ruta de simulación aislada", truck=truck,
                driver=driver, started_at=start, date=timezone.localdate(start))
            sensor = Sensor.objects.create(code="SIM-"+suffix)
            assign_sensor(sensor_id=sensor.pk, truck_id=truck.pk, started_at=start)
        else:
            route = Route.objects.filter(code=options["route"], is_active=True).first()
        if not route:
            raise CommandError("Ruta activa no encontrada.")
        assignments = list(SensorAssignment.objects.filter(truck=route.truck, ended_at__isnull=True, sensor__status="ACTIVO"))
        if not assignments:
            raise CommandError("Ejecute seed_monitoring --demo o configure sensores activos.")
        stamps = [now-timedelta(minutes=5*i) for i in reversed(range(options["samples"]))]
        for assignment in assignments:
            latest = assignment.readings.order_by("-recorded_at").first()
            if stamps[0] < assignment.started_at or (latest and stamps[0] <= latest.recorded_at):
                raise CommandError("No hay ventana histórica libre suficiente para este patrón. Espere el intervalo real o use una asignación demo nueva.")
        value = {"normal": -20, "desviacion": -17, "critica": -14, "perdida": -11, "recuperacion": -20}[options["pattern"]]
        total = 0
        for stamp in stamps:
            for assignment in assignments:
                register_reading(assignment_id=assignment.pk, route_id=route.pk,
                    recorded_at=stamp, temperature_c=value, source=TemperatureReading.Source.SIMULATED)
                total += 1
        self.stdout.write(self.style.SUCCESS(f"{total} lecturas simuladas registradas en {route.code}."))
