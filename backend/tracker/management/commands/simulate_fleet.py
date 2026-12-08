"""Simulación reproducible de avances de flota y despachos."""
import time

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from tracker.models import AuditEvent, Delivery, Route, Truck


CITIES = [
    ("Puerto Montt", -41.4717, -72.9365),
    ("Ancud", -41.8707, -73.8219),
    ("Castro", -42.4801, -73.7624),
    ("Chaitén", -42.9155, -72.7081),
    ("Coyhaique", -45.5712, -72.0683),
    ("Puerto Aysén", -45.4030, -72.6970),
    ("Puerto Natales", -51.7299, -72.5060),
    ("Punta Arenas", -53.1638, -70.9171),
]


class Command(BaseCommand):
    help = "Avanza los camiones por coordenadas reales y crea/actualiza entregas de demostración."

    def add_arguments(self, parser):
        parser.add_argument("--steps", type=int, default=1, help="Número de ciclos de simulación")
        parser.add_argument("--interval", type=float, default=20.0, help="Segundos entre ciclos")
        parser.add_argument("--deliveries", type=int, default=3, help="Entregas nuevas por ciclo")

    @transaction.atomic
    def run_step(self, step, deliveries_per_step):
        trucks = list(Truck.objects.all().order_by("pk"))
        for index, truck in enumerate(trucks, start=1):
            city_index = (index + step - 1) % len(CITIES)
            city, lat, lon = CITIES[city_index]
            if truck.state == Truck.State.BODEGA:
                truck.state = Truck.State.RUTA
            elif truck.state == Truck.State.RECHAZADO:
                truck.state = Truck.State.RUTA
            truck.city = city
            truck.latitude = round(lat + ((index % 7) * 0.008), 6)
            truck.longitude = round(lon + ((index % 5) * 0.006), 6)
            truck.save(update_fields=["state", "city", "latitude", "longitude"])

        pending = list(Delivery.objects.filter(
            state__in=[Delivery.State.PENDIENTE, Delivery.State.EN_RUTA]
        ).order_by("pk"))
        for delivery in pending[:max(1, len(pending) // 12 or 1)]:
            if (delivery.pk + step) % 4 == 0:
                delivery.state = Delivery.State.RECHAZADO
                delivery.note = "Simulación de recepción rechazada"
            else:
                delivery.state = Delivery.State.ENTREGADO
                delivery.completed_at = timezone.now()
            delivery.save(update_fields=["state", "note", "completed_at"])

        routes = list(Route.objects.filter(is_active=True).select_related("truck").order_by("pk"))
        for offset in range(deliveries_per_step):
            route = routes[(step + offset) % len(routes)] if routes else None
            if not route:
                break
            sequence = Delivery.objects.filter(route=route).count() + step + offset
            Delivery.objects.create(
                route=route,
                client=f"Cliente demostrativo {sequence:03d}",
                address=f"Punto operativo {step}-{offset} · {route.truck.city}",
                description="Despacho generado por simulación periódica",
                priority=max(1, offset + 1),
                state=Delivery.State.PENDIENTE,
            )
        AuditEvent.objects.create(
            action="SIMULACION_FLOTA",
            detail=f"Ciclo {step}: {len(trucks)} camiones avanzaron; entregas nuevas {min(deliveries_per_step, len(routes))}",
        )
        return len(trucks)

    def handle(self, *args, **options):
        steps = max(1, options["steps"])
        interval = max(1.0, options["interval"])
        deliveries = max(0, options["deliveries"])
        if not Truck.objects.exists():
            self.stderr.write(self.style.ERROR("No hay camiones. Ejecute primero: python manage.py seed_demo --password ..."))
            return

        for step in range(1, steps + 1):
            total = self.run_step(step, deliveries)
            self.stdout.write(self.style.SUCCESS(
                f"Ciclo {step}/{steps}: {total} camiones avanzaron y se actualizaron las entregas"
            ))
            if step < steps:
                time.sleep(interval)
