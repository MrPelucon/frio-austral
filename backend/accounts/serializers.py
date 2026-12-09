from rest_framework import serializers
from friotrack.security import validate_credential_syntax


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150, trim_whitespace=True)
    password = serializers.CharField(max_length=256, trim_whitespace=False, write_only=True)
    totp_code = serializers.CharField(required=False, allow_blank=True, max_length=6, trim_whitespace=True, write_only=True)


    def validate(self, attrs):
        try:
            validate_credential_syntax(attrs["username"], attrs["password"])
        except ValueError as exc:
            raise serializers.ValidationError(str(exc)) from exc
        return attrs


def user_profile(user):
    return {
        "id": user.pk,
        "username": user.get_username(),
        "first_name": user.first_name,
        "last_name": user.last_name,
        "email": user.email,
        "roles": list(user.groups.order_by("name").values_list("name", flat=True)),
        "permissions": sorted(p for p in user.get_all_permissions() if p.startswith("accounts.")),
    }
