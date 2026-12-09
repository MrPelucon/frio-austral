"""Pruebas de seguridad e integración sobre la API real y la BD de pruebas."""
import json
import tempfile
from datetime import timedelta
from pathlib import Path
from uuid import uuid4
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APITestCase
from accounts.roles import seed_roles
from accounts.sessions import start_session
from monitoring.models import Sensor
from monitoring.services import assign_sensor
from tracker.models import Truck, Route, TemperatureReading
from tracker.security import mint_device_token
from friotrack.security import CryptoBox
from friotrack.storage import LocalStore
from friotrack.sync import SyncManager


@override_settings(SECURE_SSL_REDIRECT=False)
class QualitySecurityTests(APITestCase):
    def setUp(self):
        seed_roles()
        User = get_user_model()
        self.driver = User.objects.create_user("qa-driver", password="Demo-Segura-94!")
        self.other = User.objects.create_user("qa-other", password="Demo-Segura-94!")
        self.driver.groups.add(Group.objects.get(name="conductor"))
        self.other.groups.add(Group.objects.get(name="conductor"))
        self.truck = Truck.objects.create(code="QA-T",plate="QA-T",city="Castro")
        self.route = Route.objects.create(code="QA-R",name="Ruta QA",truck=self.truck,driver=self.driver)
        self.other_route = Route.objects.create(code="QA-OTHER",name="Ajena",truck=self.truck,driver=self.other)
        self.token = mint_device_token(self.driver)

    def post_device(self, data, endpoint="ingest_api"):
        return self.client.post(reverse(endpoint), json.dumps(data),content_type="application/json",
                                HTTP_AUTHORIZATION="Bearer "+self.token)

    def test_qa_s01_authentication_bypass(self):
        self.assertEqual(self.client.get(reverse("api_dashboard")).status_code,401)
        self.assertEqual(self.client.get(reverse("api_routes"), HTTP_AUTHORIZATION="Bearer "+self.token).status_code,401)
        self.client.credentials(HTTP_AUTHORIZATION='Bearer '+str(start_session(self.driver).access_token))
        self.assertEqual(self.client.get(reverse("api_dashboard")).status_code,403)
        self.assertEqual(self.client.get(reverse("api_route_detail",args=[self.other_route.pk])).status_code,403)

    def test_qa_s02_injection_filter(self):
        self.client.force_authenticate(self.driver)
        response = self.client.get(reverse("reading-list"), {"truck":"1' OR '1'='1"})
        self.assertEqual(response.status_code,400)
        self.assertEqual(Route.objects.count(),2)

    def test_device_rejects_nonobject_and_oversize(self):
        self.assertEqual(self.post_device([], "alert_api").status_code,400)
        self.assertEqual(self.post_device({"padding":"x"*17000}).status_code,413)
        self.assertEqual(TemperatureReading.objects.count(),0)

    def test_large_temperature_returns_400(self):
        data={"id":str(uuid4()),"route_id":self.route.code,"driver_id":self.driver.username,
              "truck_id":self.truck.code,"timestamp_utc":timezone.now().isoformat(),"temperature_c":10**400}
        self.assertEqual(self.post_device(data).status_code,400)

    def test_qa_i01_sqlite_to_django_with_ack(self):
        # Adaptador HTTP de prueba: atraviesa URL, middleware, vista, ORM y DB,
        # no abre sockets ni usa una nube desplegada.
        sensor = Sensor.objects.create(code='QA-S')
        assignment = assign_sensor(sensor_id=sensor.pk,truck_id=self.truck.pk,started_at=timezone.now()-timedelta(hours=1))
        second = Sensor.objects.create(code="QA-S2")
        assign_sensor(sensor_id=second.pk, truck_id=self.truck.pk, started_at=timezone.now()-timedelta(hours=1))
        client=self.client
        class TestTransport:
            online=False
            def ping(self):
                return self.online
            def send_reading(self,record,token):
                response=client.post(reverse("ingest_api"),json.dumps(record),content_type="application/json",
                                     HTTP_AUTHORIZATION="Bearer "+token)
                if response.status_code not in (200,201):
                    raise ConnectionError("Ingesta no confirmada")
                return response.json()
            def send_alert(self,record,token):
                raise AssertionError("No se esperan alertas en esta prueba")
        with tempfile.TemporaryDirectory() as directory:
            local=LocalStore(Path(directory)/"local.sqlite",CryptoBox(b"t"*32))
            try:
                uid=local.add_reading(self.route.code,self.driver.username,self.truck.code,
                                      timezone.now(),-20,-42,-73, sensor_code=sensor.code)
                transport=TestTransport()
                manager=SyncManager(local,transport,self.token)
                self.assertEqual(manager.sync_once()["pending"],1)
                self.assertFalse(TemperatureReading.objects.exists())
                transport.online=True
                self.assertEqual(manager.sync_once()["readings"],1)
                self.assertTrue(TemperatureReading.objects.filter(pk=uid,temperature_c=-20,assignment=assignment).exists())
                self.assertEqual(manager.sync_once()["pending"],0)
                self.assertEqual(TemperatureReading.objects.count(),1)
            finally:
                local.db.close()


    def test_new_offline_record_requires_sensor_assignment(self):
        response = self.post_device({"id": str(uuid4()), "route_id": self.route.code,
            "driver_id": self.driver.username, "truck_id": self.truck.code,
            "timestamp_utc": timezone.now().isoformat(), "temperature_c": -20})
        self.assertEqual(response.status_code, 400)
        self.assertFalse(TemperatureReading.objects.exists())

    def test_driver_lists_and_reads_only_todays_active_route(self):
        previous = Route.objects.create(code="QA-AYER", name="Ruta anterior", truck=self.truck,
            driver=self.driver, date=timezone.localdate()-timedelta(days=1))
        self.client.force_authenticate(self.driver)
        listing = self.client.get(reverse("api_routes")).json()
        self.assertEqual([row["id"] for row in listing["results"]], [self.route.pk])
        self.assertEqual(self.client.get(reverse("api_route_detail", args=[self.route.pk])).status_code, 200)
        self.assertEqual(self.client.get(reverse("api_route_detail", args=[previous.pk])).status_code, 403)

    def test_web_rejects_boolean_temperature(self):
        self.client.force_authenticate(self.driver)
        response=self.client.post(reverse("reading-list"),{"route_id":self.route.pk,"assignment_id":1,
            "recorded_at":timezone.now().isoformat(),"temperature_c":True},format="json")
        self.assertEqual(response.status_code,400)
        self.assertFalse(TemperatureReading.objects.exists())
