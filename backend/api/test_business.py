"""Integración de API de negocio, permisos y reglas temporales."""
from datetime import timedelta
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APITestCase
from accounts.roles import seed_roles
from fleet.models import Branch
from monitoring.models import Sensor
from monitoring.services import assign_sensor, register_reading
from tracker.models import Truck, Route, TemperatureReading, ThermalAlert
from tracker.thermal import current_route_state
from incidents.models import Incident
from friotrack.thermal_rules import evaluate_samples


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class BusinessAPITests(APITestCase):
    def setUp(self):
        seed_roles()
        User = get_user_model()
        self.admin = User.objects.create_user("business-admin")
        self.operator = User.objects.create_user("business-operator")
        self.driver = User.objects.create_user("business-driver")
        self.other = User.objects.create_user("business-other")
        for user, role in ((self.admin, "administrador"), (self.operator, "encargado_operaciones"),
                           (self.driver, "conductor"), (self.other, "conductor")):
            user.groups.add(Group.objects.get(name=role))
        self.branch = Branch.objects.create(code="B1", name="Sede 1", city="Castro")
        self.truck = Truck.objects.create(code="BTR1", plate="BTR1", city="Castro", branch=self.branch)
        self.other_truck = Truck.objects.create(code="BTR2", plate="BTR2", city="Castro", branch=self.branch)
        self.route = Route.objects.create(code="BR1", name="Ruta 1", truck=self.truck, driver=self.driver)
        self.other_route = Route.objects.create(code="BR2", name="Ruta 2", truck=self.other_truck, driver=self.other)
        self.sensor = Sensor.objects.create(code="BS1")
        self.now = timezone.now()
        self.assignment = assign_sensor(sensor_id=self.sensor.pk, truck_id=self.truck.pk,
            started_at=self.now-timedelta(hours=2))
        self.client.force_authenticate(self.operator)

    def record(self, value, minutes_ago):
        return register_reading(assignment_id=self.assignment.pk, route_id=self.route.pk,
            recorded_at=self.now-timedelta(minutes=minutes_ago), temperature_c=value)

    def payload(self, **changes):
        data = {"assignment_id": self.assignment.pk, "route_id": self.route.pk,
                "recorded_at": self.now.isoformat(), "temperature_c": -20}
        data.update(changes)
        return data

    def test_normal_range_inclusive(self):
        for value, state in [(-22, "NORMAL"), (-18, "NORMAL"), (-22.1, "PRECAUCION"), (-17, "PRECAUCION"), (-11, "PRECAUCION")]:
            self.assertEqual(evaluate_samples([(self.now, value)])[0], state)

    def test_strict_duration_and_critical(self):
        for minute in (25, 20, 15, 10):
            self.record(-14, minute)
        self.assertFalse(ThermalAlert.objects.exists())
        self.record(-14, 5)
        self.assertEqual(current_route_state(self.route), "ALERTA_CRITICA")
        self.assertEqual(ThermalAlert.objects.count(), 1)
        self.assertEqual(Incident.objects.count(), 1)
        self.record(-14, 0)
        self.assertEqual(ThermalAlert.objects.count(), 1)

    def test_escalation_same_incident(self):
        for minute in (45, 40, 35, 30, 25):
            self.record(-14, minute)
        for minute in (20, 15, 10, 5, 0):
            self.record(-11, minute)
        self.assertEqual(Incident.objects.count(), 1)
        self.assertEqual(Incident.objects.get().severity, Incident.Severity.LOSS)
        self.assertEqual(ThermalAlert.objects.count(), 2)
        self.assertEqual(current_route_state(self.route), "CADENA_ROTA")

    def test_gap_prevents_alert(self):
        for minute in (60, 55, 25, 20):
            self.record(-14, minute)
        self.assertFalse(Incident.objects.exists())

    def test_late_measurement_completes_historical_episode(self):
        for minute in (30, 25, 10, 5):
            self.record(-14, minute)
        self.record(-20, 0)
        self.assertFalse(Incident.objects.exists())
        self.record(-14, 20)
        self.assertEqual(Incident.objects.count(), 1)

    def test_driver_cannot_create_sensor_or_truck(self):
        self.client.force_authenticate(self.driver)
        self.assertEqual(self.client.post(reverse("sensor-list"), {"code": "NO"}, format="json").status_code, 403)
        self.assertEqual(self.client.post(reverse("truck-list"), {}, format="json").status_code, 403)

    def test_admin_creates_branch_and_truck(self):
        self.client.force_authenticate(self.admin)
        branch = self.client.post(reverse("branch-list"), {"code": "NEW", "name": "Nueva", "city": "Castro"}, format="json")
        self.assertEqual(branch.status_code, 201)
        response = self.client.post(reverse("truck-list"), {"code": "NEWTR", "plate": "NEWTR", "city": "Castro", "branch": branch.json()["id"]}, format="json")
        self.assertEqual(response.status_code, 201, response.content)

    def test_sensor_delete_is_soft(self):
        response = self.client.delete(reverse("sensor-detail", args=[self.sensor.pk]))
        self.assertEqual(response.status_code, 204)
        self.sensor.refresh_from_db()
        self.assertEqual(self.sensor.status, Sensor.Status.INACTIVE)

    def test_driver_cannot_register_foreign_route(self):
        self.client.force_authenticate(self.driver)
        response = self.client.post(reverse("reading-list"), self.payload(route_id=self.other_route.pk), format="json")
        self.assertEqual(response.status_code, 403)

    def test_reading_create_and_read_only(self):
        response = self.client.post(reverse("reading-list"), self.payload(), format="json")
        self.assertEqual(response.status_code, 201, response.content)
        pk = response.json()["id"]
        self.assertIn(self.client.patch(reverse("reading-detail", args=[pk]), {"temperature_c": -11}, format="json").status_code, (403, 405))
        self.assertEqual(TemperatureReading.objects.get(pk=pk).temperature_c, -20)

    def test_reading_filter_by_sensor_and_state(self):
        self.record(-20, 5)
        self.record(-23, 0)
        response = self.client.get(reverse("reading-list"), {"sensor": self.sensor.pk, "status": "DESVIACION"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["count"], 1)
        self.assertEqual(response.json()["results"][0]["temperature_c"], -23)

    def test_invalid_filter_rejected(self):
        self.assertEqual(self.client.get(reverse("reading-list"), {"sensor": "' OR 1=1"}).status_code, 400)

    def test_future_reading_rejected(self):
        response = self.client.post(reverse("reading-list"), self.payload(recorded_at=(self.now+timedelta(hours=1)).isoformat()), format="json")
        self.assertEqual(response.status_code, 400)

    def test_duplicate_timestamp_conflict(self):
        self.record(-20, 0)
        response = self.client.post(reverse("reading-list"), self.payload(), format="json")
        self.assertEqual(response.status_code, 409)

    def test_assignment_catalog_excludes_yesterdays_truck(self):
        Route.objects.create(code="BR-AYER", name="Viaje anterior", truck=self.other_truck,
                             driver=self.driver, date=timezone.localdate()-timedelta(days=1))
        sensor = Sensor.objects.create(code="BS-AYER")
        previous = assign_sensor(sensor_id=sensor.pk, truck_id=self.other_truck.pk)
        self.client.force_authenticate(self.driver)
        listing = self.client.get(reverse("assignment-list"))
        self.assertEqual(listing.status_code, 200)
        self.assertEqual([row["id"] for row in listing.json()["results"]], [self.assignment.pk])
        self.assertEqual(self.client.get(reverse("assignment-detail", args=[previous.pk])).status_code, 404)

    def test_dashboard_ignores_newer_reading_from_closed_route(self):
        self.record(-20, 1)
        previous = Route.objects.create(code="BR-CERRADA", name="Otro viaje", truck=self.truck,
                                        driver=self.other)
        register_reading(assignment_id=self.assignment.pk, route_id=previous.pk,
                         recorded_at=self.now, temperature_c=-11)
        previous.is_active = False
        previous.save(update_fields=["is_active"])
        row = next(item for item in self.client.get(reverse("api_dashboard")).json()["fleet"]
                   if item["id"] == self.truck.pk)
        self.assertEqual((row["route_id"], row["temperature_c"], row["thermal_state"]),
                         (self.route.pk, -20, "NORMAL"))

    def test_dashboard_uses_database(self):
        self.record(-20, 0)
        response = self.client.get(reverse("api_dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["vehicles_total"], 2)
        self.assertEqual(response.json()["vehicles_monitored"], 1)
        self.assertEqual(response.json()["thermal_distribution"]["NORMAL"], 1)
        self.client.force_authenticate(self.driver)
        self.assertEqual(self.client.get(reverse("api_dashboard")).status_code, 403)

    def test_incident_actions_and_resolution(self):
        for minute in (50, 45, 40, 35, 30):
            self.record(-14, minute)
        incident = Incident.objects.get()
        self.assertEqual(self.client.post(reverse("incident-resolve", args=[incident.pk]), {}, format="json").status_code, 400)
        self.assertEqual(self.client.post(reverse("incident-attend", args=[incident.pk]), {}, format="json").status_code, 200)
        self.assertEqual(self.client.post(reverse("incident-actions", args=[incident.pk]),
            {"kind": "ACCION_CORRECTIVA", "description": "Refrigeración ajustada"}, format="json").status_code, 201)
        self.record(-20, 25)
        self.assertEqual(self.client.post(reverse("incident-resolve", args=[incident.pk]), {}, format="json").status_code, 200)
        for minute in (20, 15, 10, 5, 0):
            self.record(-14, minute)
        self.assertEqual(Incident.objects.count(), 2)

    def test_other_driver_cannot_see_incident(self):
        for minute in (25, 20, 15, 10, 5):
            self.record(-14, minute)
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get(reverse("incident-list")).json()["count"], 0)

    def test_normal_sensor_does_not_hide_critical_sensor(self):
        another = Sensor.objects.create(code="BS2")
        assignment = assign_sensor(sensor_id=another.pk, truck_id=self.truck.pk, started_at=self.now-timedelta(hours=2))
        for minute in (20, 10, 0):
            self.record(-14, minute)
        # A normal reading in another sensor must not clear a confirmed critical state.
        register_reading(assignment_id=assignment.pk, route_id=self.route.pk, recorded_at=self.now,
                         temperature_c=-20)
        self.assertEqual(current_route_state(self.route), "ALERTA_CRITICA")


    def test_new_alert_after_recovery_before_administrative_resolution(self):
        for minute in (60, 55, 50, 45, 40):
            self.record(-14, minute)
        self.record(-20, 35)
        self.assertIsNotNone(ThermalAlert.objects.get().recovered_at)
        for minute in (30, 25, 20, 15, 10):
            self.record(-14, minute)
        self.assertEqual(Incident.objects.count(), 1)
        self.assertEqual(ThermalAlert.objects.count(), 2)
        self.assertEqual(ThermalAlert.objects.filter(recovered_at__isnull=True).count(), 1)

    def test_simulation_batch_without_waiting(self):
        response = self.client.post(reverse("reading-simulate"), {
            "assignment_id": self.assignment.pk, "route_id": self.route.pk,
            "pattern": "critica", "samples": 5, "end_at": self.now.isoformat(),
        }, format="json")
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(response.json()["count"], 5)
        self.assertEqual(ThermalAlert.objects.count(), 1)


    def test_driver_current_vehicle_thermal(self):
        self.record(-20, 0)
        self.client.force_authenticate(self.driver)
        response = self.client.get(reverse("truck-thermal", args=[self.truck.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["thermal_state"], "NORMAL")
        self.assertEqual(self.client.get(reverse("truck-thermal", args=[self.other_truck.pk])).status_code, 404)

    def test_batch_rolls_back_if_invalid(self):
        response = self.client.post(reverse("reading-simulate"), {
            "assignment_id": self.assignment.pk, "route_id": self.route.pk,
            "pattern": "critica", "samples": 30, "end_at": self.now.isoformat(),
        }, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertFalse(TemperatureReading.objects.exists())
