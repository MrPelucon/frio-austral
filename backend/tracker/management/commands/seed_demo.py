"""Datos simulados que reproducen los KPIs y el flujo del wireframe de la primera entrega."""
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand, CommandError
from django.conf import settings
from django.utils import timezone
from tracker.models import Truck, Route, Delivery


class Command(BaseCommand):
    help = "Crea 35 camiones ficticios, rutas y perfiles; use seed_monitoring para vincular sensores."
    def add_arguments(self, parser):
        parser.add_argument("--password", required=True, help="Contraseña inicial de los usuarios demo")

    def handle(self, *args, **opts):
        if not settings.DEBUG:
            raise CommandError("Los datos demo solo se permiten en desarrollo local (DEBUG=1).")
        password = opts["password"]
        if len(password) < 10:
            raise ValueError("Use una contraseña demo de al menos 10 caracteres")
        User = get_user_model()
        manager, _ = User.objects.get_or_create(username="gerencia", defaults={"first_name": "Elena", "last_name": "Valenzuela"})
        driver, _ = User.objects.get_or_create(username="hernan", defaults={"first_name": "Hernán", "last_name": "Castro"})
        for user, group_name in ((manager, "gerente"), (driver, "conductor")):
            user.set_password(password); user.save()
            group, _ = Group.objects.get_or_create(name=group_name)
            user.groups.add(group)
        Group.objects.get_or_create(name="operador_logistico")
        cities = [
            ("Puerto Montt", -41.4717, -72.9365),
            ("Castro", -42.4801, -73.7624),
            ("Chaitén", -42.9155, -72.7081),
            ("Coyhaique", -45.5712, -72.0683),
            ("Puerto Aysén", -45.403, -72.697),
            ("Puerto Natales", -51.7299, -72.506),
            ("Punta Arenas", -53.1638, -70.9171),
        ]
        today = timezone.localdate()
        for n in range(1, 36):
            # Cada vehículo tiene conductor asignado; Hernán solo puede ver RUTA-12.
            if n == 12:
                assigned_driver = driver
            else:
                assigned_driver, new_driver = User.objects.get_or_create(username=f"conductor_{n:02d}")
                if new_driver:
                    assigned_driver.set_unusable_password()
                    assigned_driver.save(update_fields=["password"])
                assigned_driver.groups.add(Group.objects.get(name="conductor"))
            # Distribución del mockup: 5 bodega, 18 en ruta, 11 entregados, 1 rechazado.
            state = "BODEGA" if n <= 5 else ("RUTA" if n <= 23 else ("ENTREGADO" if n <= 34 else "RECHAZADO"))
            city, lat, lon = cities[(n-1) % len(cities)]
            truck, _ = Truck.objects.update_or_create(
                code=f"CAM-{n:02d}", defaults={"plate": f"FA-{n:04d}", "state": state,
                    "city": city, "latitude": lat + n*.003, "longitude": lon+n*.002},
            )
            route, _ = Route.objects.update_or_create(
                code=f"RUTA-{n:02d}", defaults={"name": "Ruta Sur #12" if n==12 else f"Ruta Austral #{n}",
                    "truck": truck, "driver": assigned_driver, "date": today, "is_active": True},
            )
        focus = Route.objects.get(code="RUTA-12")
        stops = [
            ("Supermercado Austral", "Puerto Montt", "Entrega de productos del mar", 1, "ENTREGADO"),
            ("HOTEL DEL SUR", "Av. Costanera 1450, Castro", "80 kg centolla + 120 kg salmón premium", 2, "EN_RUTA"),
            ("Restaurante Mar & Hielo", "Av. Pedro Montt 420, Castro", "Entrega programada", 3, "PENDIENTE"),
        ]
        for client, address, description, priority, state in stops:
            d, created = Delivery.objects.get_or_create(route=focus, priority=priority,
               defaults={"client": client, "address": address, "description": description,
                         "state": state, "client_email": "cliente@example.invalid"})
        self.stdout.write(self.style.SUCCESS("Datos demo creados: 35 camiones, 35 rutas, dashboard y ruta conductor"))
        self.stdout.write("Usuarios: gerencia / hernan. Contraseña: la que indicó en --password.")
        self.stdout.write("Ubicaciones simuladas; para lecturas use sensores asignados y simulate_thermal o simulate_live.")
