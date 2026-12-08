"""Comportamientos ficticios reproducibles, independientes del ORM y del reloj."""
import math
import re
from hashlib import sha256


def demo_vehicle(code, plate):
    match = re.fullmatch(r"CAM-(\d{2})", code)
    if match:
        number = int(match.group(1))
        return 1 <= number <= 35 and plate == f"FA-{number:04d}"
    return bool(re.fullmatch(r"SIM-[0-9A-F]{8}", code) and plate == "S" + code[4:])


def demo_sensor(code):
    return bool(re.fullmatch(r"S-DEMO-(?:0[1-9]|[12][0-9]|3[0-5])|SIM-[0-9A-F]{8}", code))


def stable_number(code):
    return int.from_bytes(sha256(code.encode("utf-8")).digest()[:4], "big")


def vehicle_profile(code):
    number = int(code[4:]) if code.startswith("CAM-") else stable_number(code)
    if number % 8 == 0:
        return "CRITICA"
    if number % 11 == 0:
        return "RIESGO"
    if number % 7 == 0:
        return "DESCONEXION"
    if number % 5 == 0:
        return "DESVIACION"
    return "NORMAL"


def sample(code, sensor, elapsed, profile=None):
    """Devuelve (fase, temperatura o None), con segundos reales."""
    profile = profile or vehicle_profile(code)
    phase = (max(0, elapsed) + stable_number(code) % 60) % 2400
    wave = .35 * math.sin(elapsed / 17 + stable_number(sensor) % 31)
    if profile == "DESCONEXION" and phase < 720:
        return "SIN_SEÑAL", None
    if profile == "CRITICA" and phase < 1200:
        return "CALOR_CRITICO", round(-14 + wave, 2)
    if profile == "RIESGO" and phase < 1200:
        return "RIESGO_PERDIDA", round(-11 + wave, 2)
    if profile == "DESVIACION" and phase < 300:
        return "DESVIACION", round(-17 + wave, 2)
    return ("NORMAL" if profile == "NORMAL" else "RECUPERACION"), round(-20 + wave, 2)


def simulated_position(latitude, longitude, code, elapsed):
    """Trayectoria local ficticia, no navegación ni GPS físico."""
    if latitude is None or longitude is None:
        return None
    angle = elapsed / 90 + stable_number(code) % 31
    lat = max(-90, min(90, latitude + .002 * math.sin(angle)))
    lon = max(-180, min(180, longitude + .002 * math.cos(angle)))
    return round(lat, 6), round(lon, 6)
