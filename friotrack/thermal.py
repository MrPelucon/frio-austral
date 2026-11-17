"""Módulo B: detección térmica por continuidad temporal e idempotencia."""
from datetime import datetime

THRESHOLD_WARNING_C = -15.0
THRESHOLD_LOSS_C = -12.0
MIN_DURATION_SEC = 15 * 60
MAX_SAMPLE_GAP_SEC = 10 * 60  # brecha superior significa evidencia insuficiente


class ThermalMonitor:
    def __init__(self, store):
        self.store = store

    def evaluate(self, route_id):
        readings = self.store.for_route(route_id)
        if not readings:
            return {"state": "SIN_DATOS", "events": []}
        latest = readings[-1]
        current_temp = latest["temperature_c"]
        events = []
        active_types = set()
        for kind, threshold in (("ALERTA_CRITICA", THRESHOLD_WARNING_C),
                                ("RUPTURA_CADENA", THRESHOLD_LOSS_C)):
            end = datetime.fromisoformat(latest["timestamp_utc"])
            if current_temp <= threshold:
                continue
            first = latest
            last_time = end
            for row in reversed(readings[:-1]):
                this_time = datetime.fromisoformat(row["timestamp_utc"])
                gap = (last_time - this_time).total_seconds()
                if row["temperature_c"] <= threshold or gap > MAX_SAMPLE_GAP_SEC or gap < 0:
                    break
                first = row
                last_time = this_time
            started = datetime.fromisoformat(first["timestamp_utc"])
            seconds = (end - started).total_seconds()
            # "Más de 15 minutos" significa > 900 segundos, no >=.
            if seconds > MIN_DURATION_SEC:
                active_types.add(kind)
                aid = self.store.register_alert(route_id, latest["driver_id"], kind,
                                               first["timestamp_utc"], latest["timestamp_utc"])
                if aid:
                    events.append({"id": aid, "type": kind, "duration_sec": seconds})
        if current_temp > THRESHOLD_LOSS_C:
            state = "RIESGO_RUPTURA"
        elif current_temp > THRESHOLD_WARNING_C:
            state = "PRECAUCION"
        else:
            state = "NORMAL"
        if "RUPTURA_CADENA" in active_types:
            state = "CADENA_ROTA"
        elif "ALERTA_CRITICA" in active_types:
            state = "ALERTA_CRITICA"
        return {"state": state, "events": events}
