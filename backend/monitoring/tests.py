from datetime import timedelta
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.test import TestCase
from django.utils import timezone
from fleet.models import Branch
from tracker.models import Route, Truck, TemperatureReading
from .models import Sensor, SensorAssignment
from .services import assign_sensor, close_assignment, register_reading


class MonitoringModelTests(TestCase):
    def setUp(self):
        self.driver = get_user_model().objects.create_user("model-driver")
        self.branch = Branch.objects.create(code="PM", name="Puerto Montt", city="Puerto Montt")
        self.truck = Truck.objects.create(code="M-01", plate="MODEL-01", city="Castro", branch=self.branch)
        self.other = Truck.objects.create(code="M-02", plate="MODEL-02", city="Castro")
        self.route = Route.objects.create(code="MODEL-R", name="Ruta", truck=self.truck, driver=self.driver)
        self.sensor = Sensor.objects.create(code="S-01")
        self.now = timezone.now()
        self.assignment = assign_sensor(sensor_id=self.sensor.pk, truck_id=self.truck.pk, started_at=self.now-timedelta(minutes=30))

    def read(self, **kwargs):
        values = dict(assignment_id=self.assignment.pk, route_id=self.route.pk, recorded_at=self.now, temperature_c=-20)
        values.update(kwargs)
        return register_reading(**values)

    def test_unique_sensor(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Sensor.objects.create(code=self.sensor.code)

    def test_single_active_assignment(self):
        with self.assertRaises(ValidationError):
            assign_sensor(sensor_id=self.sensor.pk, truck_id=self.other.pk)

    def test_reassignment_preserves_history(self):
        close_assignment(assignment_id=self.assignment.pk, ended_at=self.now)
        other = assign_sensor(sensor_id=self.sensor.pk, truck_id=self.other.pk, started_at=self.now)
        self.assertNotEqual(other.pk, self.assignment.pk)
        self.assignment.refresh_from_db()
        self.assertEqual(self.assignment.truck_id, self.truck.pk)
        self.assertIsNotNone(self.assignment.ended_at)

    def test_inactive_sensor(self):
        self.sensor.status = Sensor.Status.INACTIVE
        self.sensor.save(update_fields=["status"])
        with self.assertRaises(ValidationError):
            self.read()

    def test_sensor_vehicle_mismatch(self):
        route = Route.objects.create(code="OTHER-R", name="Otra ruta", truck=self.other, driver=self.driver)
        with self.assertRaises(ValidationError):
            self.read(route_id=route.pk)

    def test_temperature_out_of_range(self):
        with self.assertRaises(ValidationError):
            self.read(temperature_c=81)

    def test_reading_before_assignment(self):
        with self.assertRaises(ValidationError):
            self.read(recorded_at=self.now-timedelta(hours=1))

    def test_reading_is_immutable(self):
        reading = self.read()
        reading.temperature_c = -10
        with self.assertRaises(ValidationError):
            reading.save()
        with self.assertRaises(ValidationError):
            reading.delete()
        with self.assertRaises(ValidationError):
            TemperatureReading.objects.filter(pk=reading.pk).update(temperature_c=-10)
        reading.refresh_from_db()
        self.assertEqual(reading.temperature_c, -20)

    def test_repeated_uuid_never_overwrites(self):
        reading = self.read()
        with self.assertRaises(IntegrityError), transaction.atomic():
            TemperatureReading.objects.create(id=reading.pk, route=self.route, truck=self.truck,
                driver=self.driver, recorded_at=self.now, temperature_c=-11)
        reading.refresh_from_db()
        self.assertEqual(reading.temperature_c, -20)

    def test_assignment_protected_by_reading(self):
        self.read()
        with self.assertRaises(ProtectedError):
            self.sensor.delete()

    def test_duplicate_timestamp(self):
        self.read()
        with self.assertRaises(IntegrityError):
            self.read()

    def test_legacy_reading_not_falsely_attributed(self):
        reading = TemperatureReading.objects.create(route=self.route, truck=self.truck, driver=self.driver,
            recorded_at=self.now, temperature_c=-20)
        self.assertEqual(reading.source, TemperatureReading.Source.LEGACY)
        self.assertIsNone(reading.assignment_id)
