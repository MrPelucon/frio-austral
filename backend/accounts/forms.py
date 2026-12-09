from django import forms
from django.contrib.admin.forms import AdminAuthenticationForm
from django.contrib.auth.forms import AuthenticationForm
from django.core.exceptions import ValidationError

from .mfa_login import validate_login_mfa


class MFAAuthenticationForm(AuthenticationForm):
    totp_code = forms.CharField(required=False, max_length=6)

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        result = validate_login_mfa(user, self.cleaned_data.get("totp_code", ""))
        if result == "setup":
            raise ValidationError("La cuenta requiere enrolamiento MFA.")
        if result != "valid":
            raise ValidationError("Ingrese un código vigente de su autenticador.")


class AdminMFAAuthenticationForm(MFAAuthenticationForm, AdminAuthenticationForm):
    pass
