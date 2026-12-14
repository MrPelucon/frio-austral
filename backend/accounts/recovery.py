"""Recuperación de acceso mediante el correo registrado."""
from hashlib import sha256
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import PasswordResetForm, SetPasswordForm
from django.contrib.auth.tokens import default_token_generator
from django.contrib.auth.views import PasswordResetView, PasswordResetConfirmView, INTERNAL_RESET_SESSION_TOKEN
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import HttpResponseRedirect
from django.urls import reverse_lazy
from django.utils import timezone
from .models import AccessSession


class RecoveryForm(PasswordResetForm):
    def save(self, **kwargs):
        kwargs["domain_override"] = settings.RECOVERY_DOMAIN
        return super().save(**kwargs)


class RecoverPassword(PasswordResetView):
    form_class = RecoveryForm
    template_name = "accounts/recovery.html"
    email_template_name = "accounts/reset_email.txt"
    subject_template_name = "accounts/reset_subject.txt"
    success_url = reverse_lazy("recovery_sent")

    def form_valid(self, form):
        address = self.request.META.get("REMOTE_ADDR") or "local"
        key = "reset-ip:" + sha256(address.encode()).hexdigest()
        cache.add(key, 0, 600)
        try:
            count = cache.incr(key)
        except ValueError:
            count = 1
        email = form.cleaned_data["email"].strip().casefold()
        mail_key = "reset-email:" + sha256(email.encode()).hexdigest()
        if count <= 10 and cache.add(mail_key, True, 60):
            return super().form_valid(form)
        return HttpResponseRedirect(self.get_success_url())


class RecoveryPasswordForm(SetPasswordForm):
    def clean_new_password1(self):
        value = self.cleaned_data["new_password1"]
        if len(value) > 256 or "\x00" in value:
            raise ValidationError("La contraseña admite hasta 256 caracteres válidos.")
        return value


class ConfirmPassword(PasswordResetConfirmView):
    form_class = RecoveryPasswordForm
    template_name = "accounts/recovery.html"
    success_url = reverse_lazy("recovery_complete")

    @transaction.atomic
    def form_valid(self, form):
        user = get_user_model().objects.select_for_update().get(pk=self.user.pk)
        if not user.is_active or not default_token_generator.check_token(user, self.request.session.get(INTERNAL_RESET_SESSION_TOKEN)):
            form.add_error(None, "El enlace ya no está vigente. Solicita uno nuevo.")
            return self.form_invalid(form)
        form.user = user
        response = super().form_valid(form)
        AccessSession.objects.filter(user=user, revoked_at__isnull=True).update(revoked_at=timezone.now())
        return response
