"""Estado operativo y flota actual de sensores; no cambia el historial."""
from datetime import timedelta
from unittest.mock import patch
from django.core.exceptions import ValidationError
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APITestCase
from accounts.roles import seed_roles
from monitoring.models import Sensor, SensorAssignment
from monitoring.services import assign_sensor, close_assignment, register_reading
from tracker.models import Truck, Route, TemperatureReading


class SensorCatalogTests(APITestCase):
    def setUp(self):
        seed_roles()
        User = get_user_model()
        self.operator = User.objects.create_user("sensor-catalog-operator")
        self.operator.groups.add(Group.objects.get(name="encargado_operaciones"))
        self.driver = User.objects.create_user("sensor-catalog-driver")
        self.driver.groups.add(Group.objects.get(name="conductor"))
        self.other = User.objects.create_user("sensor-catalog-other")
        self.truck = Truck.objects.create(code="SC-A",plate="SC-A",city="Castro")
        self.foreign = Truck.objects.create(code="SC-B",plate="SC-B",city="Castro")
        Route.objects.create(code="SC-R",name="Ruta A",truck=self.truck,driver=self.driver)
        Route.objects.create(code="SC-RB",name="Ruta B",truck=self.foreign,driver=self.other)
        self.sensor = Sensor.objects.create(code="SC-S")
        self.now = timezone.now()
        self.client.force_authenticate(self.operator)

    def detail(self, sensor=None):
        response = self.client.get(reverse("sensor-detail",args=[(sensor or self.sensor).pk]))
        self.assertEqual(response.status_code,200,response.data)
        return response.data

    def test_unassigned_sensor_is_operationally_inactive_but_available(self):
        data = self.detail()
        self.assertEqual(data["status"],"INACTIVO")
        self.assertEqual(data["device_status"],"ACTIVO")
        self.assertIsNone(data["assigned_truck_id"])
        self.assertIsNone(data["assigned_truck_code"])
        self.assertTrue(data["available_for_assignment"])
        rows = self.client.get(reverse("sensor-list"),{"status":"INACTIVO"}).data["results"]
        self.assertIn(self.sensor.pk,[row["id"] for row in rows])
        rows = self.client.get(reverse("sensor-list"),{"status":"ACTIVO"}).data["results"]
        self.assertNotIn(self.sensor.pk,[row["id"] for row in rows])

    def test_assignment_and_close_change_effective_status_without_losing_history(self):
        assignment = assign_sensor(sensor_id=self.sensor.pk,truck_id=self.truck.pk,
                                   started_at=self.now-timedelta(minutes=1))
        data = self.detail()
        self.assertEqual(data["assigned_truck_code"],self.truck.code)
        self.assertEqual(data["assigned_truck_id"],self.truck.pk)
        self.assertEqual(data["status"],"ACTIVO")
        self.assertFalse(data["available_for_assignment"])
        close_assignment(assignment_id=assignment.pk,ended_at=self.now)
        data = self.detail()
        self.assertEqual(data["status"],"INACTIVO")
        self.assertIsNone(data["assigned_truck_code"])
        self.assertTrue(data["available_for_assignment"])
        self.assertTrue(SensorAssignment.objects.filter(pk=assignment.pk,ended_at=self.now).exists())

    def test_assigned_sensor_can_be_disabled_or_in_maintenance(self):
        assign_sensor(sensor_id=self.sensor.pk,truck_id=self.truck.pk)
        for state in ("INACTIVO","MANTENIMIENTO"):
            response = self.client.patch(reverse("sensor-detail",args=[self.sensor.pk]),{"status":state},format="json")
            self.assertEqual(response.status_code,200,response.data)
            self.assertEqual(response.data["status"],state)
            self.assertEqual(response.data["assigned_truck_code"],self.truck.code)
            self.assertFalse(response.data["available_for_assignment"])

    def test_new_and_disabled_unassigned_sensor(self):
        response = self.client.post(reverse("sensor-list"),{"code":"SC-NEW"},format="json")
        self.assertEqual(response.status_code,201,response.data)
        self.assertEqual(response.data["status"],"INACTIVO")
        self.assertTrue(response.data["available_for_assignment"])
        response = self.client.patch(reverse("sensor-detail",args=[response.data["id"]]),{"status":"INACTIVO"},format="json")
        self.assertEqual(response.status_code,200,response.data)
        self.assertEqual(response.data["device_status"],"INACTIVO")
        self.assertFalse(response.data["available_for_assignment"])

    def test_driver_does_not_see_reassigned_sensor_of_another_truck(self):
        first = assign_sensor(sensor_id=self.sensor.pk,truck_id=self.truck.pk,
                              started_at=self.now-timedelta(minutes=2))
        close_assignment(assignment_id=first.pk,ended_at=self.now-timedelta(minutes=1))
        assign_sensor(sensor_id=self.sensor.pk,truck_id=self.foreign.pk,
                      started_at=self.now-timedelta(minutes=1))
        self.client.force_authenticate(self.driver)
        self.assertEqual(self.client.get(reverse("sensor-detail",args=[self.sensor.pk])).status_code,404)
        self.assertEqual(self.client.get(reverse("sensor-list")).data["count"],0)

    def change(self, truck, expected=None):
        return self.client.post(reverse("sensor-change-assignment",args=[self.sensor.pk]),
            {"truck_id":truck.pk if truck else None,"expected_assignment_id":expected},format="json")

    def test_create_with_initial_truck_is_atomic(self):
        response = self.client.post(reverse("sensor-list"),{"code":"SC-NEW-ASSIGNED",
            "initial_truck_id":self.truck.pk},format="json")
        self.assertEqual(response.status_code,201,response.data)
        self.assertEqual(response.data["assigned_truck_id"],self.truck.pk)
        self.assertEqual(response.data["status"],"ACTIVO")
        self.assertIsNotNone(response.data["current_assignment_id"])
        self.foreign.is_active=False
        self.foreign.save(update_fields=["is_active"])
        response = self.client.post(reverse("sensor-list"),{"code":"SC-BAD",
            "initial_truck_id":self.foreign.pk},format="json")
        self.assertEqual(response.status_code,400,response.data)
        self.assertFalse(Sensor.objects.filter(code="SC-BAD").exists())

    def test_assign_transfer_and_unassign_keep_original_readings(self):
        original = assign_sensor(sensor_id=self.sensor.pk,truck_id=self.truck.pk,
            started_at=self.now-timedelta(minutes=5))
        route = Route.objects.get(truck=self.truck)
        reading = register_reading(assignment_id=original.pk,route_id=route.pk,
            recorded_at=self.now,temperature_c=-20)
        response = self.change(self.foreign,original.pk)
        self.assertEqual(response.status_code,200,response.data)
        new_id = response.data["current_assignment_id"]
        self.assertNotEqual(new_id,original.pk)
        original.refresh_from_db()
        self.assertIsNotNone(original.ended_at)
        self.assertEqual(SensorAssignment.objects.get(pk=new_id).started_at,original.ended_at)
        self.assertEqual(TemperatureReading.objects.get(pk=reading.pk).assignment_id,original.pk)
        response = self.change(None,new_id)
        self.assertEqual(response.status_code,200,response.data)
        self.assertEqual(response.data["status"],"INACTIVO")
        self.assertIsNone(response.data["assigned_truck_id"])
        self.assertEqual(SensorAssignment.objects.filter(sensor=self.sensor).count(),2)

    def test_stale_assignment_cannot_overwrite_new_assignment(self):
        response = self.change(self.truck)
        self.assertEqual(response.status_code,200,response.data)
        current_id = response.data["current_assignment_id"]
        self.assertEqual(self.change(self.foreign).status_code,400)
        self.assertEqual(self.detail()["current_assignment_id"],current_id)

    def test_inactive_destination_and_failed_transfer_leave_original_open(self):
        original = assign_sensor(sensor_id=self.sensor.pk,truck_id=self.truck.pk,
            started_at=self.now-timedelta(minutes=1))
        self.foreign.is_active=False
        self.foreign.save(update_fields=["is_active"])
        self.assertEqual(self.change(self.foreign,original.pk).status_code,400)
        self.foreign.is_active=True
        self.foreign.save(update_fields=["is_active"])
        with patch("monitoring.services.assign_sensor",side_effect=ValidationError("Fallo simulado")):
            self.assertEqual(self.change(self.foreign,original.pk).status_code,400)
        original.refresh_from_db()
        self.assertIsNone(original.ended_at)
        self.assertEqual(self.detail()["assigned_truck_id"],self.truck.pk)

    def test_disabled_sensor_can_be_unassigned_but_not_moved(self):
        assignment=assign_sensor(sensor_id=self.sensor.pk,truck_id=self.truck.pk,
            started_at=self.now-timedelta(minutes=1))
        self.sensor.status=Sensor.Status.MAINTENANCE
        self.sensor.save(update_fields=["status"])
        self.assertEqual(self.change(self.foreign,assignment.pk).status_code,400)
        self.assertEqual(self.change(None,assignment.pk).status_code,200)
        self.assertFalse(self.detail()["available_for_assignment"])

    def test_driver_cannot_change_assignment(self):
        self.client.force_authenticate(self.driver)
        self.assertEqual(self.change(self.truck).status_code,403)
        self.assertFalse(SensorAssignment.objects.filter(sensor=self.sensor).exists())
