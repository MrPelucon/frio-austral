"""Reglas puras compartidas entre el prototipo offline y Django."""
NORMAL_MIN = -22.0
NORMAL_MAX = -18.0
LIMITS = (("ALERTA_CRITICA", -15.0), ("RUPTURA_CADENA", -12.0))
MIN_DURATION_SECONDS = 900
MAX_GAP_SECONDS = 600


def normal(value):
    return NORMAL_MIN <= value <= NORMAL_MAX


def evaluate_samples(samples):
    """Recibe pares (datetime consciente, temperatura) de UN sensor, ordenados.
    Devuelve estado actual y umbrales confirmados con inicio y detección.
    Las muestras simultáneas se consolidan con el máximo; no añaden duración.
    """
    merged = {}
    for stamp, value in samples:
        merged[stamp] = max(value, merged.get(stamp, value))
    rows = sorted(merged.items())
    if not rows:
        return "SIN_DATOS", []
    end, current = rows[-1]
    state = "NORMAL" if normal(current) else "PRECAUCION"
    confirmed = []
    for kind, limit in LIMITS:
        start = None
        previous = None
        detected = None
        for stamp, value in rows:
            if value <= limit:
                start = previous = detected = None
                continue
            if previous is None or (stamp - previous).total_seconds() > MAX_GAP_SECONDS:
                start, detected = stamp, None
            previous = stamp
            if detected is None and (stamp - start).total_seconds() > MIN_DURATION_SECONDS:
                detected = stamp
        if detected is not None:
            confirmed.append((kind, start, detected))
            state = "CADENA_ROTA" if kind == "RUPTURA_CADENA" else "ALERTA_CRITICA"
    return state, confirmed


STATE_RANK = {"SIN_DATOS": 0, "NORMAL": 1, "PRECAUCION": 2, "ALERTA_CRITICA": 3, "CADENA_ROTA": 4}

def confirmed_episodes(samples):
    """Incluye rachas ya terminadas; permite detectar una llegada tardía."""
    merged = {}
    for stamp, value in samples:
        merged[stamp] = max(value, merged.get(stamp, value))
    rows = sorted(merged.items())
    events = []
    for kind, limit in LIMITS:
        start = previous = None
        emitted = False
        for stamp, value in rows:
            if value <= limit:
                start = previous = None
                emitted = False
                continue
            if previous is None or (stamp - previous).total_seconds() > MAX_GAP_SECONDS:
                start, emitted = stamp, False
            previous = stamp
            if not emitted and (stamp - start).total_seconds() > MIN_DURATION_SECONDS:
                events.append((kind, start, stamp))
                emitted = True
    return events

def route_episodes(streams, required_streams=None):
    """Agrupa umbrales por anomalía de ruta, sin mezclar rachas de sensores.
    La recuperación observada de todas las series cierra la ventana térmica,
    independientemente de que la incidencia administrativa siga abierta.
    Devuelve (eventos, recuperación); cada evento es (tipo, inicio, detección, serie).
    """
    timeline = {}
    for key, rows in streams.items():
        for stamp, temp in rows:
            at_time = timeline.setdefault(stamp, {})
            at_time[key] = max(temp, at_time.get(key, temp))
    required = set(streams) if required_streams is None else set(required_streams)
    latest = {}
    streaks = {}
    events = {}
    result = []
    for stamp, readings in sorted(timeline.items()):
        for key, temp in readings.items():
            latest[key] = (stamp, temp)
            for kind, limit in LIMITS:
                track = (key, kind)
                if temp <= limit:
                    streaks.pop(track, None)
                    continue
                start, previous = streaks.get(track, (stamp, stamp))
                if (stamp - previous).total_seconds() > MAX_GAP_SECONDS:
                    start = stamp
                streaks[track] = (start, stamp)
                if kind not in events and (stamp-start).total_seconds() > MIN_DURATION_SECONDS:
                    events[kind] = (kind, start, stamp, key)
        # La ausencia de una serie obligatoria o una muestra desactualizada
        # no acredita recuperación. Las series se evalúan sin mezclar rachas.
        if events and required and required.issubset(latest):
            detected_at = max(event[2] for event in events.values())
            if all(
                normal(latest[key][1]) and latest[key][0] > detected_at
                and (stamp-latest[key][0]).total_seconds() <= MAX_GAP_SECONDS
                for key in required
            ):
                result.append((list(events.values()), stamp))
                events = {}
                streaks.clear()
    if events:
        result.append((list(events.values()), None))
    return result


def average_temperature(values):
    """Media aritmética de las muestras disponibles, no promedio temporal."""
    from math import fsum
    from .security import validate_temperature
    valid = [validate_temperature(value) for value in values]
    if not valid:
        raise ValueError("No hay lecturas para calcular el promedio.")
    return fsum(valid) / len(valid)


def fresh_sample(stamp, now):
    """Una lectura futura o de más de 10 minutos no acredita monitoreo."""
    return 0 <= (now - stamp).total_seconds() <= MAX_GAP_SECONDS


def recovery_from_latest(latest, required, boundary, now):
    """Última lectura normal y vigente de TODOS los sensores requeridos."""
    required = set(required)
    if not required or not required.issubset(latest):
        return None
    rows = [latest[key] for key in required]
    if any(stamp <= boundary or not normal(value) or not fresh_sample(stamp, now)
           for stamp, value in rows):
        return None
    return max(stamp for stamp, _ in rows)


def preventive_warning(value, stamp, now):
    """Advertencia inmediata de exceso, independiente de la alerta confirmada."""
    return value > LIMITS[0][1] and fresh_sample(stamp, now)
