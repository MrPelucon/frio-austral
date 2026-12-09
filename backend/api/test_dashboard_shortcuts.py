"""Accesos rápidos: disponibilidad y alertas térmicas independientes."""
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
from monitoring.services import assign_sensor, close_assignment, register_reading
from monitoring.availability import monitoring_gaps
from tracker.models import Truck, Route, TemperatureReading, ThermalAlert
from incidents.models import Incident


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class DashboardShortcutTests(APITestCase):
    def setUp(self):
        seed_roles()
        User = get_user_model()
        self.operator = User.objects.create_user("kpi-operator")
        self.driver = User.objects.create_user("kpi-driver")
        self.other = User.objects.create_user("kpi-other")
        for user, role in [(self.operator, "encargado_operaciones"), (self.driver, "conductor"), (self.other, "conductor")]:
            user.groups.add(Group.objects.get(name=role))
        self.branch = Branch.objects.create(code="KPI", name="Sede", city="Castro")
        self.truck = Truck.objects.create(code="KPI-A", plate="KPI-A", city="Castro", branch=self.branch)
        self.foreign = Truck.objects.create(code="KPI-B", plate="KPI-B", city="Castro", branch=self.branch)
        self.inactive = Truck.objects.create(code="KPI-OFF", plate="KPI-OFF", city="Castro", is_active=False)
        self.route = Route.objects.create(code="KPI-R", name="Ruta", truck=self.truck, driver=self.driver)
        self.other_route = Route.objects.create(code="KPI-RB", name="Ruta B", truck=self.foreign, driver=self.other)
        self.now = timezone.now()
        self.sensor = Sensor.objects.create(code="KPI-S")
        self.assignment = assign_sensor(sensor_id=self.sensor.pk, truck_id=self.truck.pk,
                                        started_at=self.now-timedelta(hours=2))
        self.client.force_authenticate(self.operator)

    def alerts(self, **filters):
        response = self.client.get(reverse("alert-list"), {"status":"ACTIVA", **filters})
        self.assertEqual(response.status_code, 200, response.data)
        return response.json()

    def record(self, minutes=0, value=-20, assignment=None):
        return register_reading(assignment_id=(assignment or self.assignment).pk, route_id=self.route.pk,
                                recorded_at=self.now-timedelta(minutes=minutes), temperature_c=value)

    def test_active_fleet_filter_matches_dashboard(self):
        dashboard = self.client.get(reverse("api_dashboard")).json()
        result = self.client.get(reverse("truck-list"), {"is_active":"true"}).json()
        self.assertEqual(result["count"], dashboard["vehicles_total"])
        self.assertEqual({r["id"] for r in result["results"]}, {self.truck.pk,self.foreign.pk})
        self.assertEqual(self.client.get(reverse("truck-list"), {"is_active":"invalid"}).status_code, 400)

    def test_missing_sensor_and_reading_do_not_generate_alerts(self):
        self.assertEqual(self.alerts()["count"], 0)
        self.assertEqual(self.client.get(reverse("alert-list")).data["count"], 0)
        dashboard = self.client.get(reverse("api_dashboard")).json()
        self.assertEqual(dashboard["active_alerts"], 0)
        self.assertEqual(dashboard["vehicles_unmonitored"], 2)
        self.assertFalse(ThermalAlert.objects.exists())
        self.assertFalse(Incident.objects.exists())

    def test_fresh_reading_recovers_without_creating_incident(self):
        self.record()
        self.assertEqual(self.alerts()["count"], 0)
        self.assertEqual(self.client.get(reverse("api_dashboard")).data["vehicles_unmonitored"], 1)
        self.assertFalse(Incident.objects.exists())

    def test_stale_threshold_and_legacy_reading(self):
        self.record(minutes=10)
        self.assertNotIn(self.truck.pk,{row["truck"] for row in monitoring_gaps(self.operator,now=self.now)})
        later = self.now+timedelta(seconds=1)
        self.assertIn(self.truck.pk,{row["truck"] for row in monitoring_gaps(self.operator,now=later)})
        TemperatureReading.objects.create(route=self.other_route, truck=self.foreign, driver=self.other,
                                           recorded_at=self.now, temperature_c=-20)
        self.assertEqual(self.alerts()["count"],0)
        self.assertIn(self.foreign.pk,{row["truck"] for row in monitoring_gaps(self.operator)})

    def test_multiple_sensors_count_as_one_unmonitored_vehicle(self):
        another = Sensor.objects.create(code="KPI-S2")
        assignment = assign_sensor(sensor_id=another.pk, truck_id=self.truck.pk, started_at=self.now-timedelta(hours=1))
        self.record()
        self.assertEqual(len(monitoring_gaps(self.operator,truck_id=self.truck.pk)),1)
        self.assertEqual(self.alerts()["count"],0)
        self.record(assignment=assignment)
        self.assertEqual(len(monitoring_gaps(self.operator,truck_id=self.truck.pk)),0)
        close_assignment(assignment_id=assignment.pk, ended_at=timezone.now())
        self.sensor.status = Sensor.Status.INACTIVE
        self.sensor.save(update_fields=["status"])
        self.assertEqual(len(monitoring_gaps(self.operator,truck_id=self.truck.pk)),1)
        self.assertEqual(self.alerts()["count"],0)

    def test_driver_cannot_see_foreign_monitoring_details(self):
        self.client.force_authenticate(self.driver)
        self.assertEqual(self.alerts()["count"],0)
        self.assertEqual({row["truck"] for row in monitoring_gaps(self.driver)},{self.truck.pk})
        self.assertEqual(self.client.get(reverse("truck-thermal",args=[self.foreign.pk])).status_code,404)

    def test_missing_route_is_only_monitoring_information(self):
        self.other_route.is_active=False
        self.other_route.save(update_fields=["is_active"])
        row = monitoring_gaps(self.operator,truck_id=self.foreign.pk)[0]
        self.assertIsNone(row["route"])
        self.assertIn("Sin ruta activa", row["detail"])
        self.assertEqual(self.alerts()["count"],0)
        self.assertEqual(self.alerts(start=(self.now-timedelta(days=1)).isoformat())["count"],0)

    def test_open_incidents_and_thermal_alerts_match_counts(self):
        for minute in (20,15,10,5,0):
            self.record(minute,-14)
        incident = Incident.objects.get(route=self.route)
        self.assertEqual(self.alerts()["count"],1)
        self.assertEqual(self.alerts(status="ALERTA_CRITICA")["count"],1)
        dashboard = self.client.get(reverse("api_dashboard")).json()
        self.assertEqual(dashboard["active_alerts"],1)
        self.assertEqual(dashboard["vehicles_unmonitored"],1)
        self.assertEqual(dashboard["active_incidents"],1)
        for expected in ("PENDIENTE","EN_ATENCION"):
            if expected=="EN_ATENCION":
                self.assertEqual(self.client.post(reverse("incident-attend",args=[incident.pk]),{},format="json").status_code,200)
            response = self.client.get(reverse("incident-list"),{"status":"ABIERTA"})
            self.assertEqual(response.status_code,200)
            self.assertEqual(response.json()["count"],1)
            self.assertEqual(response.json()["results"][0]["status"],expected)
        self.assertEqual(self.client.get(reverse("incident-list"),{"status":"RESUELTA"}).json()["count"],0)

    def test_confirmed_thermal_alert_is_not_erased_by_loss_of_monitoring(self):
        for minute in (40,35,30,25,20):
            self.record(minute,-14)
        self.assertEqual(self.alerts()["count"],1)
        dashboard = self.client.get(reverse("api_dashboard")).data
        self.assertEqual(dashboard["vehicles_unmonitored"],2)
        self.assertEqual(dashboard["active_alerts"],1)
        self.assertEqual(self.client.get(reverse("alert-list"),{"status":"SIN_MONITOREO"}).status_code,400)
        self.assertEqual(ThermalAlert.objects.count(),1)

    def test_unmonitored_vehicle_filter_matches_dashboard(self):
        dashboard = self.client.get(reverse("api_dashboard")).json()
        response = self.client.get(reverse("truck-list"), {"is_active":"true", "monitoring":"missing"})
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["count"], dashboard["vehicles_unmonitored"])
        rows = {row["id"]:row for row in response.data["results"]}
        self.assertEqual(set(rows), {self.truck.pk, self.foreign.pk})
        self.assertIn("sin lecturas", rows[self.truck.pk]["monitoring_detail"])
        self.assertIn("Sin sensor activo", rows[self.foreign.pk]["monitoring_detail"])
        self.record()
        response = self.client.get(reverse("truck-list"), {"monitoring":"missing"})
        self.assertEqual([row["id"] for row in response.data["results"]], [self.foreign.pk])
        self.assertEqual(self.client.get(reverse("api_dashboard")).data["vehicles_unmonitored"], 1)

    def test_unmonitored_filter_respects_scope_and_rejects_invalid_values(self):
        self.client.force_authenticate(self.driver)
        response = self.client.get(reverse("truck-list"), {"monitoring":"missing"})
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual([row["id"] for row in response.data["results"]], [self.truck.pk])
        self.assertEqual(self.client.get(reverse("truck-list"), {"monitoring":"invalid"}).status_code, 400)

    def test_vehicle_monitor_sensor_snapshot(self):
        self.record()
        another = Sensor.objects.create(code="KPI-SNAPSHOT")
        assign_sensor(sensor_id=another.pk, truck_id=self.truck.pk, started_at=self.now-timedelta(hours=1))
        response = self.client.get(reverse("truck-thermal",args=[self.truck.pk]))
        self.assertEqual(response.status_code,200)
        sensors = {row["code"]: row for row in response.data["sensors"]}
        self.assertEqual(sensors[self.sensor.code]["temperature_c"], -20)
        self.assertEqual(sensors[self.sensor.code]["source"], "SIMULADA")
        self.assertTrue(sensors[self.sensor.code]["monitoring_ok"])
        self.assertFalse(sensors[another.code]["monitoring_ok"])
        self.assertIsNone(sensors[another.code]["recorded_at"])

    def test_notifications_monitoring_is_informational_and_read_only(self):
        response = self.client.get(reverse("api_notifications"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Cache-Control"], "no-store")
        rows = response.data["items"]
        self.assertEqual({r["truck"] for r in rows}, {self.truck.pk, self.foreign.pk})
        self.assertTrue(all(r["severity"] == "info" for r in rows))
        self.assertFalse(ThermalAlert.objects.exists())
        self.assertFalse(Incident.objects.exists())
        self.assertEqual(self.client.get(reverse("api_dashboard")).data["active_alerts"], 0)

    def test_notifications_critical_scope_and_recovery(self):
        for minute in (20,15,10,5,0):
            self.record(minute,-14)
        response = self.client.get(reverse("api_notifications"))
        critical = [row for row in response.data["items"] if row["severity"] == "critical"]
        alert = ThermalAlert.objects.get(route=self.route)
        self.assertEqual([row["id"] for row in critical], ["thermal:"+str(alert.pk)])
        self.assertEqual(critical[0]["destination"],"alerts")
        self.client.force_authenticate(self.other)
        rows = self.client.get(reverse("api_notifications")).data["items"]
        self.assertTrue(all(row["truck"] == self.foreign.pk for row in rows))
        self.assertFalse(any(row["severity"] == "critical" for row in rows))
        self.client.force_authenticate(self.driver)
        self.assertEqual([row["id"] for row in self.client.get(reverse("api_notifications")).data["items"] if row["severity"]=="critical"],["thermal:"+str(alert.pk)])
        # Una recuperación normal posterior retira el aviso sin borrar la alerta.
        register_reading(assignment_id=self.assignment.pk, route_id=self.route.pk,
            recorded_at=timezone.now(), temperature_c=-20)
        rows = self.client.get(reverse("api_notifications")).data["items"]
        self.assertFalse(any(row["severity"] == "critical" for row in rows))
        self.assertTrue(ThermalAlert.objects.filter(pk=alert.pk,recovered_at__isnull=False).exists())

    def test_notifications_sensor_maintenance_is_warning(self):
        self.sensor.status = Sensor.Status.MAINTENANCE
        self.sensor.save(update_fields=["status"])
        rows = self.client.get(reverse("api_notifications")).data["items"]
        warning = [row for row in rows if row["kind"] == "MANTENIMIENTO"]
        self.assertEqual(len(warning),1)
        self.assertEqual(warning[0]["severity"],"warning")
        self.assertEqual(warning[0]["truck"],self.truck.pk)
        self.assertFalse(ThermalAlert.objects.exists())

    def test_notifications_requires_authorized_profile(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(reverse("api_notifications")).status_code,401)
        user = get_user_model().objects.create_user("no-notice-permissions")
        self.client.force_authenticate(user)
        self.assertEqual(self.client.get(reverse("api_notifications")).status_code,403)

    def test_vehicle_detail_uses_persisted_coordinates_and_route(self):
        self.truck.latitude = -42.48
        self.truck.longitude = -73.76
        self.truck.save(update_fields=["latitude", "longitude"])
        self.record()
        response = self.client.get(reverse("truck-thermal",args=[self.truck.pk]))
        self.assertEqual(response.status_code,200)
        data = response.data
        self.assertEqual(data["vehicle"]["code"],self.truck.code)
        self.assertEqual(data["vehicle"]["plate"],self.truck.plate)
        self.assertEqual(data["vehicle"]["latitude"],-42.48)
        self.assertEqual(data["vehicle"]["longitude"],-73.76)
        self.assertEqual(data["vehicle"]["branch"],self.branch.name)
        self.assertEqual(data["route_detail"]["code"],self.route.code)
        self.assertEqual(data["route_detail"]["driver"],self.driver.username)
        self.assertEqual(data["sensors"][0]["code"],self.sensor.code)
        self.assertEqual(data["active_alerts"],0)
        self.truck.latitude = -42.481
        self.truck.save(update_fields=["latitude"])
        self.assertEqual(self.client.get(reverse("truck-thermal",args=[self.truck.pk])).data["vehicle"]["latitude"],-42.481)

    def test_vehicle_detail_missing_position_and_own_scope(self):
        self.client.force_authenticate(self.driver)
        self.assertEqual(self.client.get(reverse("truck-thermal",args=[self.foreign.pk])).status_code,404)
        response = self.client.get(reverse("truck-thermal",args=[self.truck.pk]))
        self.assertEqual(response.status_code,200)
        self.assertIsNone(response.data["vehicle"]["latitude"])
        self.assertIsNone(response.data["vehicle"]["longitude"])
        self.assertEqual(response.data["route_detail"]["driver"],self.driver.username)
        self.assertEqual(response.data["active_alerts"],0)

    def test_monitored_and_unmonitored_partition_active_fleet(self):
        self.record()
        d = self.client.get(reverse("api_dashboard")).data
        self.assertEqual(d["vehicles_monitored"],1)
        self.assertEqual(d["vehicles_total"],d["vehicles_monitored"]+d["vehicles_unmonitored"])
        response = self.client.get(reverse("truck-list"),{"monitoring":"current"})
        self.assertEqual(response.status_code,200)
        self.assertEqual([row["id"] for row in response.data["results"]],[self.truck.pk])

    def test_preventive_notice_is_not_a_critical_alert(self):
        self.record(0,-14)
        notices = self.client.get(reverse("api_notifications")).data["items"]
        warning = [row for row in notices if row["kind"]=="AVISO_PREVENTIVO"]
        self.assertEqual(len(warning),1)
        self.assertEqual(warning[0]["severity"],"warning")
        self.assertTrue(self.client.get(reverse("truck-thermal",args=[self.truck.pk])).data["preventive_warning"])
        self.assertEqual(self.client.get(reverse("api_dashboard")).data["active_alerts"],0)
        self.assertFalse(Incident.objects.exists())
        self.client.force_authenticate(self.other)
        self.assertFalse(any(row["kind"]=="AVISO_PREVENTIVO" for row in self.client.get(reverse("api_notifications")).data["items"]))

    def test_stale_hot_sample_is_not_a_preventive_warning(self):
        self.record(11,-14)
        self.assertFalse(any(row["kind"]=="AVISO_PREVENTIVO" for row in self.client.get(reverse("api_notifications")).data["items"]))
        self.assertFalse(self.client.get(reverse("truck-thermal",args=[self.truck.pk])).data["preventive_warning"])
        self.assertEqual(self.client.get(reverse("api_dashboard")).data["vehicles_monitored"],0)

    def test_confirmed_critical_replaces_preventive_notice(self):
        for minute in (20,15,10,5,0):
            self.record(minute,-14)
        notices = self.client.get(reverse("api_notifications")).data["items"]
        self.assertFalse(any(row["kind"]=="AVISO_PREVENTIVO" for row in notices))
        self.assertEqual(sum(row["severity"]=="critical" for row in notices),1)
