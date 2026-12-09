from datetime import timedelta
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone
from tracker.models import Route, Truck, TemperatureReading
from .models import Incident, CorrectiveAction
from .services import open_incident, attend_incident, add_action, resolve_incident


class IncidentModelTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("incident-user")
        self.truck = Truck.objects.create(code="I-01", plate="INC-01", city="Castro")
        self.route = Route.objects.create(code="INC-R", name="Ruta", truck=self.truck, driver=self.user)
        self.start = timezone.now()-timedelta(minutes=20)
        self.incident = open_incident(route_id=self.route.pk, started_at=self.start)

    def reading(self, value):
        return TemperatureReading.objects.create(route=self.route, truck=self.truck, driver=self.user,
            recorded_at=timezone.now(), temperature_c=value)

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
