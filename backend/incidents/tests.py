from datetime import timedelta
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone
from tracker.models import Route, Truck, TemperatureReading
from .models import Incident, CorrectiveAction
from monitoring.models import Sensor
from monitoring.services import assign_sensor, close_assignment
from .services import open_incident, attend_incident, add_action, resolve_incident


class IncidentModelTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("incident-user")
        self.truck = Truck.objects.create(code="I-01", plate="INC-01", city="Castro")
        self.route = Route.objects.create(code="INC-R", name="Ruta", truck=self.truck, driver=self.user)
        self.start = timezone.now()-timedelta(minutes=20)
        self.sensor = Sensor.objects.create(code='INC-S')
        self.assignment = assign_sensor(sensor_id=self.sensor.pk, truck_id=self.truck.pk,
            started_at=self.start-timedelta(minutes=10))
        self.incident = open_incident(route_id=self.route.pk, started_at=self.start)

    def reading(self, value, minutes=0, assignment=None):
        return TemperatureReading.objects.create(route=self.route, truck=self.truck, driver=self.user,
            assignment=assignment or self.assignment, source=TemperatureReading.Source.SIMULATED,
            recorded_at=timezone.now()-timedelta(minutes=minutes), temperature_c=value)

    def test_active_incident_is_reused_and_escalated(self):
        other = open_incident(route_id=self.route.pk, started_at=self.start, severity=Incident.Severity.LOSS)
        self.assertEqual(other.pk, self.incident.pk)
        self.assertEqual(other.severity, Incident.Severity.LOSS)
        self.assertEqual(Incident.objects.count(), 1)

    def test_cannot_skip_attention(self):
        with self.assertRaises(ValidationError):
            resolve_incident(incident_id=self.incident.pk, actor=self.user)

    def test_cannot_resolve_without_action(self):
        attend_incident(incident_id=self.incident.pk)
        self.reading(-20)
        with self.assertRaises(ValidationError):
            resolve_incident(incident_id=self.incident.pk, actor=self.user)

    def test_cannot_resolve_without_recovery(self):
        attend_incident(incident_id=self.incident.pk)
        add_action(incident_id=self.incident.pk, actor=self.user, description="Revisar refrigeración")
        self.reading(-14)
        with self.assertRaises(ValidationError):
            resolve_incident(incident_id=self.incident.pk, actor=self.user)

    def test_resolve_and_new_incident(self):
        attend_incident(incident_id=self.incident.pk)
        action = add_action(incident_id=self.incident.pk, actor=self.user, description="Reparar refrigeración")
        self.reading(-20)
        closed = resolve_incident(incident_id=self.incident.pk, actor=self.user)
        self.assertEqual(closed.status, Incident.Status.RESOLVED)
        self.assertIsNone(closed.active_slot)
        with self.assertRaises(ValidationError):
            closed.save()
        with self.assertRaises(ValidationError):
            action.delete()
        other = open_incident(route_id=self.route.pk, started_at=timezone.now())
        self.assertNotEqual(other.pk, closed.pk)

    def test_stale_recovery_refused_until_fresh_normal_reading(self):
        attend_incident(incident_id=self.incident.pk)
        add_action(incident_id=self.incident.pk, actor=self.user, description="Reparación")
        self.reading(-20, minutes=11)
        with self.assertRaises(ValidationError):
            resolve_incident(incident_id=self.incident.pk, actor=self.user)
        self.reading(-20)
        self.assertEqual(resolve_incident(incident_id=self.incident.pk, actor=self.user).status,Incident.Status.RESOLVED)

    def test_all_active_sensors_required_for_recovery(self):
        attend_incident(incident_id=self.incident.pk)
        add_action(incident_id=self.incident.pk, actor=self.user, description="Reparación")
        other = Sensor.objects.create(code="INC-S2")
        assignment = assign_sensor(sensor_id=other.pk, truck_id=self.truck.pk)
        self.reading(-20)
        with self.assertRaises(ValidationError):
            resolve_incident(incident_id=self.incident.pk, actor=self.user)
        self.reading(-20, assignment=assignment)
        self.assertEqual(resolve_incident(incident_id=self.incident.pk, actor=self.user).status, Incident.Status.RESOLVED)

    def test_no_active_sensor_cannot_resolve(self):
        attend_incident(incident_id=self.incident.pk)
        add_action(incident_id=self.incident.pk, actor=self.user, description="Reparación")
        self.reading(-20)
        close_assignment(assignment_id=self.assignment.pk)
        with self.assertRaises(ValidationError):
            resolve_incident(incident_id=self.incident.pk, actor=self.user)
