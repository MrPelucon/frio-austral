"""Reintenta las notificaciones pendientes de alertas térmicas."""
from django.core.management.base import BaseCommand
from tracker.models import ThermalAlert
from tracker.thermal import notify_alert

class Command(BaseCommand):
    help = "Reenvía correos no aceptados por el backend SMTP (o consola demo)."

    def handle(self, *args, **options):
        sent = 0
        pending = list(ThermalAlert.objects.filter(notified_at__isnull=True).select_related("route"))
        for alert in pending:
            sent += bool(notify_alert(alert))
        self.stdout.write(f"Alertas pendientes iniciales: {len(pending)}; backend aceptó: {sent}")
