"""Monitor offline: mismas reglas de umbrales que el servidor."""
from datetime import datetime
from .thermal_rules import evaluate_samples, MIN_DURATION_SECONDS, MAX_GAP_SECONDS

THRESHOLD_WARNING_C = -15.0
THRESHOLD_LOSS_C = -12.0
MIN_DURATION_SEC = MIN_DURATION_SECONDS
MAX_SAMPLE_GAP_SEC = MAX_GAP_SECONDS


class ThermalMonitor:
    def __init__(self, store):
        self.store = store

    def evaluate(self, route_id):
        readings = self.store.for_route(route_id)
        state, confirmed = evaluate_samples([
            (datetime.fromisoformat(row["timestamp_utc"]), row["temperature_c"])
            for row in readings
        ])
        events = []
        if readings:
            stamp_strings = {datetime.fromisoformat(row["timestamp_utc"]): row["timestamp_utc"] for row in readings}
            for kind, start, detected in confirmed:
                aid = self.store.register_alert(route_id, readings[-1]["driver_id"], kind,
                    stamp_strings[start], stamp_strings[detected])
                if aid:
                    events.append({"id": aid, "type": kind, "duration_sec": (detected-start).total_seconds()})
        return {"state": state, "events": events}
