"""Completa únicamente registros de la flota ficticia creada por seed_demo."""
from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone
from tracker.models import Delivery, OrderLine, Route


@transaction.atomic
def complete_demo_manifest():
    users = get_user_model().objects
    for username in ("administrador", "gerencia", "hernan"):
        users.filter(username=username, email="").update(email=f"{username}@demo.invalid")
    given = ["Paula", "Tomás", "Elena", "Gabriel", "Sofía", "Matías", "Camila"]
    family = ["Vidal", "Soto", "Vargas", "Muñoz", "Leiva"]
    products = list(OrderLine.Product)
    for index in range(1, 36):
        username = "hernan" if index == 12 else f"conductor_{index:02d}"
        route = Route.objects.select_related("driver", "truck").filter(code=f"RUTA-{index:02d}",
            truck__code=f"CAM-{index:02d}", driver__username=username).first()
        if not route:
            continue
        if index != 12:
            users.filter(pk=route.driver_id, first_name="", last_name="").update(
                first_name=given[(index-1) % 7], last_name=family[(index-1) // 7])
            users.filter(pk=route.driver_id, email="").update(email=f"{username}@demo.invalid")
        if not route.deliveries.exists():
            state = {"RUTA": "EN_RUTA", "ENTREGADO": "ENTREGADO", "RECHAZADO": "RECHAZADO"}.get(route.truck.state, "PENDIENTE")
            delivery = Delivery.objects.create(route=route, priority=1, client=f"Distribución Austral {index:02d}",
                address=f"Centro de distribución de {route.truck.city}", state=state, description="Despacho de demostración")
            OrderLine.objects.create(delivery=delivery, product=products[(index-1) % 3], kg=20+5*index)
        if index == 12:
            for client, lines in (("HOTEL DEL SUR", [("CEN",80),("SAL",120)]),
                                  ("Supermercado Austral", [("MER",60)]), ("Restaurante Mar & Hielo", [("SAL",25)])):
                delivery = route.deliveries.filter(client=client).first()
                if delivery and not delivery.lines.exists():
                    OrderLine.objects.bulk_create([OrderLine(delivery=delivery, product=p, kg=q) for p,q in lines])


@transaction.atomic
def ensure_driver_demo_today():
    """En instalaciones abiertas otro día, conserva las rutas pasadas y crea un despacho de muestra."""
    today = timezone.localdate()
    base = Route.objects.select_for_update().select_related("truck", "driver").filter(
        code="RUTA-12", truck__code="CAM-12", truck__plate="FA-0012", driver__username="hernan",
        driver__is_active=True, truck__is_active=True, is_active=True, ended_at__isnull=True, date__lt=today
    ).first()
    if not base or Route.objects.filter(truck=base.truck,date=today).exists() or Route.objects.filter(driver=base.driver,date=today).exists():
        return
    route, created = Route.objects.get_or_create(code="DEMO-12-"+today.isoformat(), defaults={
        "name":"Ruta Sur de demostración","truck":base.truck,"driver":base.driver,"date":today})
    if created:
        stop = Delivery.objects.create(route=route,client="HOTEL DEL SUR",address="Av. Costanera 1450, Castro",
            description="Despacho diario de demostración",state=Delivery.State.EN_RUTA)
        OrderLine.objects.bulk_create([OrderLine(delivery=stop,product="SAL",kg=120),OrderLine(delivery=stop,product="CEN",kg=80)])
        base.truck.state = "RUTA"
        base.truck.save(update_fields=["state","updated_at"])
