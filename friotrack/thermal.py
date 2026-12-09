"""Monitor offline: mismas reglas de umbrales que el servidor."""
from collections import defaultdict
from datetime import datetime
from .thermal_rules import evaluate_samples, route_episodes, STATE_RANK, MIN_DURATION_SECONDS, MAX_GAP_SECONDS

THRESHOLD_WARNING_C = -15.0
THRESHOLD_LOSS_C = -12.0
MIN_DURATION_SEC = MIN_DURATION_SECONDS
MAX_SAMPLE_GAP_SEC = MAX_GAP_SECONDS


class ThermalMonitor:
    def __init__(self, store):
        self.store = store

    def evaluate(self, route_id):
        readings = self.store.for_route(route_id)
        streams = defaultdict(list)
        for row in readings:
            stamp = datetime.fromisoformat(row["timestamp_utc"])
            streams[row["sensor_code"]].append((stamp, row["temperature_c"]))
        state = max((evaluate_samples(rows)[0] for rows in streams.values()),
                    key=STATE_RANK.get, default="SIN_DATOS")
        events = []
        for confirmed, _ in route_episodes(streams):
            for kind, start, detected, _sensor in confirmed:
                alert_id = self.store.register_alert(route_id, readings[-1]["driver_id"], kind,
                                                     start.isoformat(), detected.isoformat())
                if alert_id:
                    events.append({"id": alert_id, "type": kind, "duration_sec": (detected-start).total_seconds()})
        return {"state": state, "events": events}
