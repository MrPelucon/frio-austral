"""Per-device application throttling; production still requires a shared cache/WAF."""
import hashlib

from django.core.cache import cache


WINDOW_SECONDS = 60


def consume_device_request(scope, user_id, limit):
    if limit < 1:
        raise ValueError("El límite debe ser positivo.")
    identifier = hashlib.sha256(f"{scope}:{user_id}".encode("utf-8")).hexdigest()
    key = f"friotrack:device-rate:{identifier}"
    if cache.add(key, 1, timeout=WINDOW_SECONDS):
        count = 1
    else:
        try:
            count = cache.incr(key)
        except ValueError:
            if cache.add(key, 1, timeout=WINDOW_SECONDS):
                count = 1
            else:
                count = cache.incr(key)
    return count <= limit
