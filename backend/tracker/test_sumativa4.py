"""Pruebas de aceptación del portal de frío, con cuentas y archivos de prueba."""
from datetime import timedelta
from io import BytesIO
from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from accounts.roles import seed_roles
from monitoring.models import Sensor
from monitoring.services import assign_sensor
from tracker.models import Delivery, Route, TemperatureReading, Truck


class PortalTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        seed_roles()
        cls.driver = get_user_model().objects.create_user("qa-conductor")
        cls.manager = get_user_model().objects.create_user("qa-admin")
        cls.driver.groups.add(Group.objects.get(name="conductor"))
        cls.manager.groups.add(Group.objects.get(name="administrador"))
        cls.truck = Truck.objects.create(code="CAM-Q", plate="QA-001")
        cls.route = Route.objects.create(code="RUTA-Z", truck=cls.truck, driver=cls.driver)
        for code in ("PUERTA", "FONDO"):
            sensor = Sensor.objects.create(code=code)
            assign_sensor(sensor_id=sensor.pk, truck_id=cls.truck.pk,
                          started_at=timezone.now()-timedelta(minutes=30))

    def test_d1_manual_identifica_sensor(self):
        self.client.force_login(self.driver)
        self.client.post(reverse("record_reading"), {"route_id": "RUTA-Z", "sensor_code": "FONDO", "temperature_c": "-19.5"})
        self.assertEqual(list(TemperatureReading.objects.values_list("assignment__sensor__code","temperature_c")), [("FONDO", -19.5)])
        self.assertContains(self.client.get(reverse("driver_home")), 'name="sensor_code"')

    def test_d2_retorno_a_ruta_seleccionada(self):
        Route.objects.create(code="RUTA-A", truck=self.truck, driver=self.driver)
        self.client.force_login(self.driver)
        delivery = Delivery.objects.create(route=self.route, client="Hotel", address="Castro")
        response = self.client.post(reverse("update_delivery", args=[delivery.pk]), {"action":"RECHAZADO","note":"Caja dañada"})
        self.assertEqual(response.url, reverse("driver_home") + "?ruta=RUTA-Z")
        self.assertEqual(self.client.get(response.url).context["route"].pk, self.route.pk)

    def test_d3_muestra_aislada_sin_alarma(self):
        assignment = self.truck.sensor_assignments.get(sensor__code="FONDO")
        TemperatureReading.objects.create(route=self.route, truck=self.truck, driver=self.driver,
            assignment=assignment, source="SENSOR", recorded_at=timezone.now(), temperature_c=-14)
        self.client.force_login(self.manager)
        rows = self.client.get(reverse("status_api")).json()["trucks"]
        self.assertEqual(rows[0]["severity"], "fuera_meta")

    def test_foto_almacenada_y_recuperable(self):
        stream = BytesIO()
        Image.new("RGB",(8,8),(30,80,120)).save(stream, format="PNG")
        photo = stream.getvalue()
        self.client.force_login(self.driver)
        delivery = Delivery.objects.create(route=self.route, client="Hotel", address="Castro")
        with TemporaryDirectory() as temp, self.settings(MEDIA_ROOT=temp):
            self.client.post(reverse("update_delivery", args=[delivery.pk]), {"action":"ENTREGADO",
                "evidence":SimpleUploadedFile("guia.png", photo, content_type="image/png")})
            delivery.refresh_from_db()
            self.assertEqual(delivery.state, "ENTREGADO")
            response = self.client.get(reverse("private_evidence", args=[delivery.pk]))
            self.assertEqual(response.status_code, 200)
            self.assertEqual(b"".join(response.streaming_content), photo)

    def test_catalogo_y_pedido(self):
        self.client.force_login(self.manager)
        url = reverse("orders")
        self.assertContains(self.client.get(url), "Salmón congelado")
        response = self.client.post(url, {"route":self.route.pk, "client":"Hotel Sur", "address":"Castro",
            "kg_SAL":12, "kg_CEN":4}, follow=True)
        self.assertContains(response, "Hotel Sur")
        order = Delivery.objects.get(client="Hotel Sur")
        self.assertEqual(order.state,"PENDIENTE")
        self.assertEqual(dict(order.lines.values_list("product","kg")), {"SAL":12,"CEN":4})

    def test_pedido_sin_cantidad_no_crea_entrega(self):
        self.client.force_login(self.manager)
        self.client.post(reverse("orders"), {"route":self.route.pk, "client":"Hotel", "address":"Castro","kg_SAL":0})
        self.assertFalse(Delivery.objects.exists())
