import logging

from django.conf import settings
from django.db import transaction

from .mfa import decrypt_totp_secret, matching_totp_counter
from .models import MFADevice

logger = logging.getLogger(__name__)


def validate_login_mfa(user, code):
    """Return valid/setup/invalid; consuming a TOTP counter prevents replay."""
    required = user.groups.filter(name__in=settings.MFA_REQUIRED_ROLES).exists()
    with transaction.atomic():
        device = MFADevice.objects.select_for_update().filter(
            user=user, enabled_at__isnull=False
        ).first()
        if device is None:
            return "setup" if required else "valid"
        try:
            secret = decrypt_totp_secret(device.encrypted_secret, settings.MFA_ENCRYPTION_KEY)
        except ValueError:
            logger.exception("No se pudo descifrar MFA para el usuario %s", user.pk)
            return "invalid"
        counter = matching_totp_counter(secret, code)
        if counter is None or counter <= device.last_counter:
            return "invalid"
        device.last_counter = counter
        device.save(update_fields=["last_counter"])
    return "valid"
