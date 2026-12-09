"""Pruebas de integración Django; ejecutar python manage.py test tracker."""
import json
import uuid
from datetime import timedelta
from pathlib import Path
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from .models import Truck, Route, Delivery, TemperatureReading, ThermalAlert
from .security import mint_device_token
from monitoring.models import Sensor
from monitoring.services import assign_sensor


class IntegrationTests(TestCase):
    def setUp(self):
        U = get_user_model()
        self.manager = U.objects.create_user(username="manager", password="Segura12345!", first_name="Elena")
        self.driver = U.objects.create_user(username="driver", password="Segura12345!", first_name="Hernan")
        from accounts.roles import seed_roles
        seed_roles()
        manager_group = Group.objects.get(name="gerente")
        driver_group = Group.objects.get(name="conductor")
        self.manager.groups.add(manager_group)
        self.driver.groups.add(driver_group)
        self.truck = Truck.objects.create(code="CAM-T", plate="TEST-55", state="RUTA", city="Castro")
        self.route = Route.objects.create(code="RUTA-T", name="Ruta test", truck=self.truck, driver=self.driver)
        self.token = mint_device_token(self.driver)
        self.sensor = Sensor.objects.create(code='TRACKER-TEST-S')
        self.assignment = assign_sensor(sensor_id=self.sensor.pk, truck_id=self.truck.pk,
            started_at=timezone.now()-timedelta(hours=2))

    def test_driver_cannot_access_dashboard(self):
        self.client.force_login(self.driver)
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 403)

    def test_manager_sees_dashboard(self):
        self.client.force_login(self.manager)
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 200)

    def test_dashboard_contains_real_leaflet_map(self):
        self.client.force_login(self.manager)
        response = self.client.get(reverse("dashboard"))
        self.assertContains(response, 'id="fleet-map"')
        self.assertContains(response, "/static/vendor/leaflet/leaflet.css")
        self.assertContains(response, "/static/vendor/leaflet/leaflet.js")

    def test_dashboard_map_script_uses_public_esri_tiles(self):
        script = (Path(settings.BASE_DIR) / "static" / "js" / "dashboard.js").read_text(encoding="utf-8")
        self.assertIn("server.arcgisonline.com", script)

    def test_activity1_document_covers_cloud_rubric(self):
        activity1 = (Path(settings.REPO_DIR) / "docs" / "architecture" / "cloud.md").read_text(encoding="utf-8")
        for term in ("SaaS", "PaaS", "IaaS", "420", "302.400", "PostgreSQL", "dead-letter", "RTO", "RPO"):
            self.assertIn(term, activity1)

    def test_deployment_document_covers_resilient_topology(self):
        uml = (Path(settings.REPO_DIR) / "uml" / "despliegue.puml").read_text(encoding="utf-8")
        for term in ("Replica ingesta", "Dead-letter", "PostgreSQL HA", "Object Storage"):
            self.assertIn(term, uml)

    def test_simulate_fleet_advances_truck_and_delivery(self):
        call_command("simulate_fleet", steps=1, interval=1, deliveries=1)
        self.truck.refresh_from_db()
        self.assertIsNotNone(self.truck.latitude)
        self.assertIsNotNone(self.truck.longitude)
        self.assertEqual(Delivery.objects.filter(route=self.route).count(), 1)

    def test_unauthorized_device_rejected(self):
        response = self.client.post(reverse("ingest_api"), json.dumps({"id": str(uuid.uuid4())}), content_type="application/json")
        self.assertEqual(response.status_code, 401)

    def test_idempotent_reading(self):
        uid = str(uuid.uuid4())
        data = {"id": uid, "route_id": self.route.code, "driver_id": "driver", "truck_id": self.truck.code,
                "timestamp_utc": timezone.now().isoformat(), "temperature_c": -19.5, "gps_encrypted": "cipher"}
        headers = {"HTTP_AUTHORIZATION": f"Bearer {self.token}"}
        resp1 = self.client.post(reverse("ingest_api"), json.dumps(data), content_type="application/json", **headers)
        resp2 = self.client.post(reverse("ingest_api"), json.dumps(data), content_type="application/json", **headers)
        self.assertEqual(resp1.status_code, 201)
        self.assertEqual(resp2.status_code, 200)
        self.assertEqual(TemperatureReading.objects.count(), 1)

    def test_foreign_route_cannot_ingest(self):
        other = get_user_model().objects.create_user("intruder", password="Segura12345!")
        other.groups.add(Group.objects.get(name="conductor"))
        other_token = mint_device_token(other)
        data = {"id": str(uuid.uuid4()), "route_id": self.route.code, "driver_id": "intruder",
                "truck_id": self.truck.code, "timestamp_utc": timezone.now().isoformat(), "temperature_c": -20}
        resp = self.client.post(reverse("ingest_api"), json.dumps(data), content_type="application/json",
                                HTTP_AUTHORIZATION=f"Bearer {other_token}")
        self.assertEqual(resp.status_code, 403)

    def test_excess_temperature_after_more_than_fifteen_minutes(self):
        stamp = timezone.now() - timedelta(minutes=20)
        for i in range(5):
            TemperatureReading.objects.create(route=self.route, truck=self.truck, driver=self.driver,
                assignment=self.assignment, source=TemperatureReading.Source.SIMULATED,
                recorded_at=stamp + timedelta(minutes=i*5), temperature_c=-14.0)
        from .thermal import evaluate_route
        state, alerts = evaluate_route(self.route)
        self.assertEqual(state, "ALERTA_CRITICA")
        self.assertEqual(len(alerts), 1)
        state, alerts = evaluate_route(self.route)
        self.assertEqual(len(alerts), 0)

    def test_delivery_reject_requires_note(self):
        d = Delivery.objects.create(route=self.route, client="Hotel del Sur", address="Castro")
        self.client.force_login(self.driver)
        resp = self.client.post(reverse("update_delivery", args=[d.pk]), {"action": "RECHAZADO", "note": ""})
        d.refresh_from_db()
        self.assertEqual(d.state, "PENDIENTE")

    def test_certificate_requires_data(self):
        self.client.force_login(self.manager)
        resp = self.client.get(reverse("certificate_pdf", args=[self.route.pk]))
        self.assertEqual(resp.status_code, 400)


class ExtendedIntegrationTests(TestCase):
    """Regresiones de interfaz y seguridad después de integrar los prototipos."""
    setUp = IntegrationTests.setUp

    def test_driver_page_renders_without_template_syntax_error(self):
        self.client.force_login(self.driver)
        response = self.client.get(reverse('driver_home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Habilitar sonido de alarmas')

    def test_driver_status_api_is_private(self):
        url = reverse('driver_status_api') + '?ruta=' + self.route.code
        self.client.force_login(self.manager)
        self.assertEqual(self.client.get(url).status_code, 403)
        self.client.force_login(self.driver)
        data = self.client.get(url)
        self.assertEqual(data.status_code, 200)
        self.assertEqual(data.json()['state'], 'SIN_DATOS')

    def test_driver_status_api_blocks_unassigned_route(self):
        self.client.force_login(self.driver)
        response = self.client.get(reverse('driver_status_api') + '?ruta=RUTA-OTRA')
        self.assertEqual(response.status_code, 404)

    def test_cannot_mutate_same_uuid(self):
        reading_id = str(uuid.uuid4())
        entry = {'id': reading_id, 'route_id': self.route.code, 'driver_id': self.driver.username,
                 'truck_id': self.truck.code, 'timestamp_utc': timezone.now().isoformat(),
                 'temperature_c': -19.0, 'gps_encrypted': 'enc-demo'}
        options = {'HTTP_AUTHORIZATION': f'Bearer {self.token}'}
        self.assertEqual(self.client.post(reverse('ingest_api'), json.dumps(entry),
                                          content_type='application/json', **options).status_code, 201)
        entry['temperature_c'] = -7.0
        self.assertEqual(self.client.post(reverse('ingest_api'), json.dumps(entry),
                                          content_type='application/json', **options).status_code, 403)
        self.assertEqual(TemperatureReading.objects.get(id=reading_id).temperature_c, -19.0)

    def test_exactly_fifteen_minutes_not_critical(self):
        from .thermal import evaluate_route
        base = timezone.now() - timedelta(minutes=15)
        for n in range(4):
            TemperatureReading.objects.create(route=self.route, truck=self.truck,
                driver=self.driver, recorded_at=base+timedelta(minutes=n*5), temperature_c=-14)
        state, alerts = evaluate_route(self.route)
        self.assertEqual(state, 'PRECAUCION')
        self.assertEqual(len(alerts), 0)

    def test_gap_does_not_trigger_critical(self):
        from .thermal import evaluate_route
        base = timezone.now() - timedelta(minutes=51)
        for minutes in (0, 5, 30, 35, 40):
            TemperatureReading.objects.create(route=self.route, truck=self.truck,
                driver=self.driver, recorded_at=base+timedelta(minutes=minutes), temperature_c=-14)
        state, alerts = evaluate_route(self.route)
        self.assertEqual(state, 'SIN_DATOS')
        self.assertEqual(len(alerts), 0)

    def test_pdf_generated_when_route_has_reading(self):
        TemperatureReading.objects.create(route=self.route, truck=self.truck, driver=self.driver,
                assignment=self.assignment, source=TemperatureReading.Source.SIMULATED,
              recorded_at=timezone.now(), temperature_c=-20)
        self.client.force_login(self.manager)
        response = self.client.get(reverse('certificate_pdf', args=[self.route.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.content.startswith(b'%PDF-'))

    def test_critical_alert_writes_email_to_demo_backend(self):
        from django.test import override_settings
        from django.core import mail
        t0 = timezone.now() - timedelta(minutes=20)
        with override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend'):
            with self.captureOnCommitCallbacks(execute=True):
                for n in range(5):
                    entry = {'id': str(uuid.uuid4()), 'route_id': self.route.code,
                             'driver_id': self.driver.username, 'truck_id': self.truck.code,
                             'timestamp_utc': (t0+timedelta(minutes=n*5)).isoformat(),
                             'temperature_c': -14.0}
                    response = self.client.post(reverse('ingest_api'), json.dumps(entry),
                        content_type='application/json', HTTP_AUTHORIZATION=f'Bearer {self.token}')
                    self.assertEqual(response.status_code, 201)
            self.assertEqual(ThermalAlert.objects.count(), 1)
            self.assertEqual(len(mail.outbox), 1)
            alert = ThermalAlert.objects.get()
            self.assertIsNotNone(alert.notified_at)

    def test_driver_cannot_see_another_persons_evidence(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        other = get_user_model().objects.create_user('otro', password='Segura12345!')
        other.groups.add(Group.objects.get(name='conductor'))
        d = Delivery.objects.create(route=self.route, client='Hotel del Sur', address='Puerto Montt',
            evidence=SimpleUploadedFile('foto.jpg', b'\xff\xd8\xff\x00\x01', content_type='image/jpeg'))
        self.client.force_login(other)
        self.assertEqual(self.client.get(reverse('private_evidence', args=[d.pk])).status_code, 403)

    def test_ingest_without_assignment_is_rejected_but_legacy_ack_is_preserved(self):
        truck = Truck.objects.create(code="LEGACY-T",plate="LEGACY-T",city="Castro")
        route = Route.objects.create(code="LEGACY-R",name="Ruta sin sensor",truck=truck,driver=self.driver)
        stamp = timezone.now()
        entry = {"id":str(uuid.uuid4()),"route_id":route.code,
            "driver_id":self.driver.username,"truck_id":truck.code,
            "timestamp_utc":stamp.isoformat(),"temperature_c":-20}
        headers = {"HTTP_AUTHORIZATION":f"Bearer {self.token}"}
        self.assertEqual(self.client.post(reverse("ingest_api"),json.dumps(entry),
            content_type="application/json",**headers).status_code,400)
        self.assertFalse(TemperatureReading.objects.exists())
        # Simula un registro histórico existente, no una nueva captura por API.
        TemperatureReading.objects.create(id=entry["id"],route=route,
            truck=truck,driver=self.driver,recorded_at=stamp,temperature_c=-20)
        self.assertEqual(self.client.post(reverse("ingest_api"),json.dumps(entry),
            content_type="application/json",**headers).status_code,200)
        self.assertEqual(TemperatureReading.objects.count(),1)
