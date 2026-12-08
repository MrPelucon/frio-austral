"""Telemetría demo continua, con bloqueo de instancia y logs por sensor."""
import time
from hashlib import sha256
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, DatabaseError
from django.utils import timezone
from monitoring.live_simulation import LiveFleet


class Command(BaseCommand):
    help = "Simula en vivo exclusivamente camiones y sensores de demostración."

    def add_arguments(self, parser):
        parser.add_argument("--demo", action="store_true", help="Confirmación explícita de datos ficticios")
        parser.add_argument("--interval", type=int, default=300, help="Segundos entre capturas; 15 para demo visual")
        parser.add_argument("--cycles", type=int, default=0, help="0 = continuo hasta Ctrl+C")
        parser.add_argument("--truck", action="append", help="Código demo; repetir para seleccionar varios")
        parser.add_argument("--move", action="store_true", help="Posiciones GPS ficticias para camiones en ruta")

    def emit(self, phase, truck, sensor, detail):
        stamp = timezone.localtime().strftime("%H:%M:%S")
        self.stdout.write(f"[{stamp}] [{phase}] {truck} | {sensor} | {detail}")
        self.stdout.flush()

    def handle(self, *args, **options):
        if not settings.DEBUG or not options["demo"]:
            raise CommandError("Solo desarrollo DEBUG=1 y --demo. No usar con datos reales.")
        if settings.EMAIL_BACKEND != "django.core.mail.backends.console.EmailBackend":
            raise CommandError("Configure correo de consola demo antes de simular; no se enviarán avisos reales.")
        interval, cycles = options["interval"], options["cycles"]
        if not 5 <= interval <= 300 or cycles < 0:
            raise CommandError("Intervalo entre 5 y 300 segundos; ciclos >= 0.")
        if connection.vendor != "mysql":
            raise CommandError("La simulación continua requiere MySQL para el bloqueo exclusivo.")
        lock = "friotrack-live-" + sha256(str(connection.settings_dict["NAME"]).encode()).hexdigest()[:32]
        acquired = False
        try:
            with connection.cursor() as cur:
                cur.execute("SELECT GET_LOCK(%s, 0)", [lock])
                acquired = cur.fetchone()[0] == 1
            if not acquired:
                raise CommandError("Ya hay otro simulador activo en esta base de datos.")
            worker = LiveFleet(self.emit, selected=options["truck"], move=options["move"])
            start, cycle = time.monotonic(), 0
            self.stdout.write("=== SIMULACION EN VIVO | SOLO DEMO | Ctrl+C para detener ===")
            self.stdout.write(f"Intervalo {interval}s; umbrales térmicos y caducidad en tiempo real.")
            while not cycles or cycle < cycles:
                with connection.cursor() as cur:
                    cur.execute("SELECT IS_USED_LOCK(%s) = CONNECTION_ID()", [lock])
                    if cur.fetchone()[0] != 1:
                        raise CommandError("Se perdió el bloqueo del simulador; reinicie manualmente.")
                tick = time.monotonic()
                cycle += 1
                totals = worker.cycle(tick-start)
                self.emit("CICLO "+str(cycle), "FLOTA", "-", " | ".join(f"{key}={value}" for key,value in totals.items()))
                if not totals["vehicles"]:
                    raise CommandError("No hay vehículos demo activos seleccionados. Revise códigos y datos demo.")
                if cycles and cycle >= cycles:
                    break
                time.sleep(max(0, interval - (time.monotonic()-tick)))
        except KeyboardInterrupt:
            self.stdout.write("\nSimulación detenida. Lecturas registradas conservadas.")
        except DatabaseError as exc:
            raise CommandError("Conexión o escritura MySQL fallida; simulador detenido. Revise el servicio.") from exc
        finally:
            if acquired:
                try:
                    with connection.cursor() as cur:
                        cur.execute("SELECT RELEASE_LOCK(%s)", [lock])
                except DatabaseError:
                    pass
