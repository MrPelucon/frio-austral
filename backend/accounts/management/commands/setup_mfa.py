from urllib.parse import quote, urlencode

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from accounts.mfa import encrypt_totp_secret, matching_totp_counter, new_totp_secret
from accounts.models import AccessSession, MFADevice


class Command(BaseCommand):
    help = "Registra TOTP MFA para una cuenta existente después de validar el primer código."

    def add_arguments(self, parser):
        parser.add_argument("--username", required=True)
        parser.add_argument("--confirm", action="store_true")

    def handle(self, *args, **options):
        if not options["confirm"]:
            raise CommandError("Confirme el alta MFA con --confirm.")
        user = get_user_model().objects.filter(username=options["username"], is_active=True).first()
        if not user:
            raise CommandError("Usuario activo no encontrado.")
        device = MFADevice.objects.filter(user=user).first()
        if device and device.enabled:
            raise CommandError("La cuenta ya tiene MFA; no se reemplazará automáticamente.")

        secret = new_totp_secret()
        label = quote(f"Frio-Austral Track:{user.get_username()}")
        uri = "otpauth://totp/" + label + "?" + urlencode({
            "secret": secret,
            "issuer": "Frio-Austral Track",
            "algorithm": "SHA1",
            "digits": 6,
            "period": 30,
        })
        self.stdout.write("Escanee este URI en una app autenticadora y proteja su contenido:")
        self.stdout.write(uri)
        code = input("Ingrese el código TOTP mostrado para confirmar el enrolamiento: ").strip()
        counter = matching_totp_counter(secret, code)
        if counter is None:
            raise CommandError("Código TOTP inválido; no se habilitó MFA.")

        with transaction.atomic():
            user = get_user_model().objects.select_for_update().get(pk=user.pk, is_active=True)
            device, _ = MFADevice.objects.get_or_create(user=user)
            if device.enabled:
                raise CommandError("La cuenta ya tiene MFA; no se reemplazará.")
            device.encrypted_secret = encrypt_totp_secret(secret, settings.MFA_ENCRYPTION_KEY)
            device.enabled_at = timezone.now()
            device.last_counter = counter
            device.save(update_fields=["encrypted_secret", "enabled_at", "last_counter"])
            AccessSession.objects.filter(user=user, revoked_at__isnull=True).update(revoked_at=timezone.now())
        self.stdout.write(self.style.SUCCESS("MFA TOTP habilitado; no hay códigos de recuperación, solicite restablecimiento administrativo si pierde el autenticador."))
