from datetime import timedelta
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from monitoring.live_simulation import LiveFleet
from monitoring.models import Sensor
from monitoring.services import assign_sensor
from tracker.models import Truck, Route, TemperatureReading
from unittest.mock import patch


class LiveFleetTests(TestCase):
    def setUp(self):
        self.now = timezone.now()
        self.driver = get_user_model().objects.create_user("live-driver")
        self.events = []
        self.worker = LiveFleet(lambda *entry:self.events.append(entry))

    def vehicle(self, code, plate, sensor_code, active=True):
        truck = Truck.objects.create(code=code,plate=plate,city="Castro",is_active=active)
        route = Route.objects.create(code="R-"+code,name="Ruta",truck=truck,driver=self.driver)
        sensor = Sensor.objects.create(code=sensor_code)
        if active:
            assign_sensor(sensor_id=sensor.pk,truck_id=truck.pk,started_at=self.now-timedelta(hours=1))
        return truck

    def test_normal_and_dropout_persist_only_actual_samples(self):
        normal = self.vehicle("CAM-01","FA-0001","S-DEMO-01")
        offline = self.vehicle("CAM-07","FA-0007","S-DEMO-07")
        self.vehicle("REAL","REAL","REAL-SENSOR")
        self.vehicle("CAM-02","FA-0002","S-DEMO-02",active=False)
        result = self.worker.cycle(0,now=self.now)
        self.assertEqual(result["vehicles"],2)
        self.assertEqual(result["readings"],1)
        self.assertEqual(result["offline"],1)
        self.assertEqual(TemperatureReading.objects.get().truck_id,normal.pk)
        self.assertEqual(TemperatureReading.objects.get().source,TemperatureReading.Source.SIMULATED)
        self.assertFalse(TemperatureReading.objects.filter(truck=offline).exists())
        self.assertTrue(any(e[0]=="SIN_SEÑAL" for e in self.events))

    def test_same_timestamp_does_not_duplicate(self):
        self.vehicle("CAM-01","FA-0001","S-DEMO-01")
        self.worker.cycle(0,now=self.now)
        result = self.worker.cycle(0,now=self.now)
        self.assertEqual(result["readings"],0)
        self.assertEqual(TemperatureReading.objects.count(),1)

    def test_sensor_inactive_or_non_demo_not_written(self):
        self.vehicle("CAM-01","FA-0001","S-DEMO-01")
        self.vehicle("CAM-02","FA-0002","REAL-SENSOR")
        Sensor.objects.filter(code="S-DEMO-01").update(status=Sensor.Status.INACTIVE)
        self.assertEqual(self.worker.cycle(0,now=self.now)["readings"],0)
        self.assertFalse(TemperatureReading.objects.exists())
