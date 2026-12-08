"""Prepara sensores ficticios de la flota demostrativa existente, sin alterar lecturas."""
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from fleet.models import Branch
from tracker.models import Truck
from monitoring.models import Sensor, SensorAssignment
from monitoring.services import assign_sensor


class Command(BaseCommand):
    help = "Asigna sedes y sensores ficticios a CAM-01 ... CAM-35. Solo para la demo."

    def add_arguments(self, parser):
        parser.add_argument("--demo", action="store_true", help="Confirma que los camiones son ficticios.")

    @transaction.atomic
    def handle(self, *args, **options):
        if not options["demo"]:
            raise CommandError("Ejecute con --demo únicamente sobre datos ficticios.")
        branches = []
        for code, name in (("PM", "Puerto Montt"), ("CA", "Castro"), ("PA", "Punta Arenas")):
            branch, _ = Branch.objects.get_or_create(code=code, defaults={"name": name, "city": name})
            branches.append(branch)
        count = 0
        for n in range(1, 36):
            truck = Truck.objects.filter(code=f"CAM-{n:02d}", is_active=True).first()
            if not truck:
                continue
            if truck.branch_id is None:
                truck.branch = branches[(n-1) % 3]
                truck.save(update_fields=["branch"])
            sensor, _ = Sensor.objects.get_or_create(code=f"S-DEMO-{n:02d}")
            assignment = SensorAssignment.objects.filter(sensor=sensor, ended_at__isnull=True).first()
            if assignment is None and sensor.status == Sensor.Status.ACTIVE:
                assign_sensor(sensor_id=sensor.pk, truck_id=truck.pk)
                count += 1
            elif assignment is not None and assignment.truck_id != truck.pk:
                self.stderr.write(f"{sensor.code}: ya asignado a otro camión; se conserva.")
        self.stdout.write(self.style.SUCCESS(f"{count} asignaciones nuevas; lecturas históricas sin cambios."))
