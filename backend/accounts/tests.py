"""Regresiones de JWT, CSRF, RBAC y seguridad por recurso."""
from datetime import timedelta
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.cache import cache
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone
from django.conf import settings
from rest_framework.test import APITestCase, APIClient
from rest_framework_simplejwt.tokens import AccessToken
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken
from tracker.models import Truck, Route
from .mfa import encrypt_totp_secret, new_totp_secret, totp_code
from .models import AccessSession, MFADevice
from .roles import seed_roles, permission_catalog

PASSWORD = "Prueba-NoReal-93!x"
COOKIE = "friotrack_refresh"


@override_settings(SECURE_SSL_REDIRECT=False, CSRF_COOKIE_SECURE=False)
class AuthenticationTests(APITestCase):
    def setUp(self):
        cache.clear()
        seed_roles()
        User = get_user_model()
        self.driver = User.objects.create_user("conductor_prueba", password=PASSWORD)
        self.other = User.objects.create_user("otro_prueba", password=PASSWORD)
        self.manager = User.objects.create_user("operaciones_prueba", password=PASSWORD)
        self.admin = User.objects.create_user("admin_prueba", password=PASSWORD)
        self.driver.groups.add(Group.objects.get(name="conductor"))
        self.other.groups.add(Group.objects.get(name="conductor"))
        self.manager.groups.add(Group.objects.get(name="encargado_operaciones"))
        self.admin.groups.add(Group.objects.get(name="administrador"))
        truck = Truck.objects.create(code="AUTH-01", plate="AUTH-01", city="Castro")
        self.route = Route.objects.create(code="AUTH-R1", name="Ruta propia", truck=truck, driver=self.driver)
        self.foreign = Route.objects.create(code="AUTH-R2", name="Otra ruta", truck=truck, driver=self.other)
        self.client = APIClient(enforce_csrf_checks=True)

    def csrf(self, client=None):
        client = client or self.client
        return client.get(reverse("auth:auth_csrf")).json()["csrfToken"]

    def login(self, user=None, client=None):
        client = client or self.client
        user = user or self.driver
        response = client.post(reverse("auth:auth_login"), {"username": user.username, "password": PASSWORD},
                               format="json", HTTP_X_CSRFTOKEN=self.csrf(client))
        self.assertEqual(response.status_code, 200, response.content)
        client.credentials(HTTP_AUTHORIZATION="Bearer " + response.json()["access"])
        return response

    def test_enrollment_and_portal_use_same_counter_as_jwt(self):
        from io import StringIO
        from unittest.mock import patch
        from django.core.management import call_command, CommandError
        from django.test import Client

        secret = new_totp_secret()
        stamp = 1700000100
        with patch("accounts.mfa.time.time", return_value=stamp), patch(
            "accounts.management.commands.setup_mfa.new_totp_secret", return_value=secret
        ), patch("builtins.input", return_value=totp_code(secret, at=stamp)):
            call_command("setup_mfa", username=self.manager.username, confirm=True, stdout=StringIO())
            with self.assertRaises(CommandError):
                call_command("setup_mfa", username=self.manager.username, confirm=True, stdout=StringIO())
        device = MFADevice.objects.get(user=self.manager)
        self.assertTrue(device.enabled)
        self.assertNotEqual(device.encrypted_secret, secret)
        portal = Client()
        credentials = {"username": self.manager.username, "password": PASSWORD}
        self.assertEqual(portal.post(reverse("login"), credentials).status_code, 200)
        with patch("accounts.mfa.time.time", return_value=stamp + 30):
            credentials["totp_code"] = totp_code(secret, at=stamp + 30)
            self.assertEqual(portal.post(reverse("login"), credentials).status_code, 302)
            denied = self.client.post(reverse("auth:auth_login"), credentials, format="json",
                                      HTTP_X_CSRFTOKEN=self.csrf())
            self.assertTrue(denied.json()["mfa_required"])

    def test_admin_checks_mfa_before_creating_session(self):
        from django.test import Client

        self.admin.is_staff = True
        self.admin.save(update_fields=["is_staff"])
        portal = Client()
        credentials = {"username": self.admin.username, "password": PASSWORD}
        with self.settings(MFA_REQUIRED_ROLES=["administrador"]):
            denied = portal.post(reverse("admin:login"), credentials)
        self.assertContains(denied, "enrolamiento MFA")
        self.assertNotIn("_auth_user_id", portal.session)

    def test_valid_login_and_cookie(self):
        response = self.login()
        self.assertIn("access", response.json())
        self.assertNotIn("refresh", response.json())
        self.assertTrue(response.cookies[COOKIE]["httponly"])
        self.assertEqual(response.cookies[COOKIE]["samesite"], "Lax")
        self.assertEqual(response["Cache-Control"], "no-store")
        self.assertEqual(self.client.get(reverse("auth:auth_me")).json()["username"], self.driver.username)

    def test_login_api_applies_credential_syntax(self):
        response = self.client.post(reverse("auth:auth_login"),
                                    {"username": "nombre con espacio", "password": PASSWORD},
                                    format="json", HTTP_X_CSRFTOKEN=self.csrf())
        self.assertEqual(response.status_code, 400)
        self.assertNotIn(COOKIE, response.cookies)

    def test_invalid_credentials(self):
        response = self.client.post(reverse("auth:auth_login"), {"username": self.driver.username, "password": "incorrecta"},
                                   format="json", HTTP_X_CSRFTOKEN=self.csrf())
        self.assertEqual(response.status_code, 401)
        self.assertNotIn(COOKIE, response.cookies)

    def test_mfa_is_required_and_totp_cannot_be_replayed(self):
        secret = new_totp_secret()
        MFADevice.objects.create(
            user=self.driver,
            encrypted_secret=encrypt_totp_secret(secret, settings.MFA_ENCRYPTION_KEY),
            enabled_at=timezone.now(),
        )
        payload = {"username": self.driver.username, "password": PASSWORD}
        csrf = self.csrf()
        challenge = self.client.post(
            reverse("auth:auth_login"), payload, format="json", HTTP_X_CSRFTOKEN=csrf,
        )
        self.assertEqual(challenge.status_code, 401)
        self.assertTrue(challenge.json()["mfa_required"])

        payload["totp_code"] = totp_code(secret)
        accepted = self.client.post(
            reverse("auth:auth_login"), payload, format="json", HTTP_X_CSRFTOKEN=csrf,
        )
        self.assertEqual(accepted.status_code, 200, accepted.content)

        replay = self.client.post(
            reverse("auth:auth_login"), payload, format="json",
            HTTP_X_CSRFTOKEN=accepted.json()["csrfToken"],
        )
        self.assertEqual(replay.status_code, 401)
        self.assertTrue(replay.json()["mfa_required"])

    @override_settings(MFA_REQUIRED_ROLES=["encargado_operaciones"])
    def test_configured_role_cannot_login_before_mfa_enrollment(self):
        response = self.client.post(
            reverse("auth:auth_login"),
            {"username": self.manager.username, "password": PASSWORD},
            format="json",
            HTTP_X_CSRFTOKEN=self.csrf(),
        )
        self.assertEqual(response.status_code, 401)
        self.assertTrue(response.json()["mfa_setup_required"])

    def test_login_requires_csrf(self):
        response = self.client.post(reverse("auth:auth_login"), {"username": self.driver.username, "password": PASSWORD}, format="json")
        self.assertEqual(response.status_code, 403)

    def test_refresh_requires_csrf(self):
        self.login()
        self.assertEqual(self.client.post(reverse("auth:auth_refresh"), {}, format="json").status_code, 403)

    def test_logout_requires_csrf(self):
        self.login()
        self.assertEqual(self.client.post(reverse("auth:auth_logout"), {}, format="json").status_code, 403)

    def test_refresh_rotates_and_rejects_reuse(self):
        login = self.login()
        old = login.cookies[COOKIE].value
        response = self.client.post(reverse("auth:auth_refresh"), {}, format="json",
                                    HTTP_X_CSRFTOKEN=login.json()["csrfToken"])
        self.assertEqual(response.status_code, 200)
        self.assertNotEqual(old, response.cookies[COOKIE].value)
        self.assertEqual(BlacklistedToken.objects.count(), 1)
        self.client.cookies[COOKIE] = old
        rejected = self.client.post(reverse("auth:auth_refresh"), {}, format="json",
                                    HTTP_X_CSRFTOKEN=response.json()["csrfToken"])
        self.assertEqual(rejected.status_code, 401)

    def test_logout_revokes_access_and_refresh(self):
        login = self.login()
        old = login.cookies[COOKIE].value
        response = self.client.post(reverse("auth:auth_logout"), {}, format="json",
                                    HTTP_X_CSRFTOKEN=login.json()["csrfToken"])
        self.assertEqual(response.status_code, 204)
        self.assertIsNotNone(AccessSession.objects.get(user=self.driver).revoked_at)
        self.assertEqual(self.client.get(reverse("auth:auth_me")).status_code, 401)
        self.client.cookies[COOKIE] = old
        self.assertEqual(self.client.post(reverse("auth:auth_refresh"), {}, format="json",
                                         HTTP_X_CSRFTOKEN=login.json()["csrfToken"]).status_code, 401)

    def test_expired_access_rejected(self):
        login = self.login()
        token = AccessToken(login.json()["access"])
        token.set_exp(from_time=timezone.now()-timedelta(minutes=10), lifetime=timedelta(minutes=1))
        self.client.credentials(HTTP_AUTHORIZATION="Bearer " + str(token))
        self.assertEqual(self.client.get(reverse("auth:auth_me")).status_code, 401)

    def test_token_without_session_rejected(self):
        token = AccessToken.for_user(self.driver)
        self.client.credentials(HTTP_AUTHORIZATION="Bearer " + str(token))
        self.assertEqual(self.client.get(reverse("auth:auth_me")).status_code, 401)

    def test_anonymous_rejected(self):
        self.assertEqual(self.client.get(reverse("api_routes")).status_code, 401)

    def test_driver_only_own_routes(self):
        self.login()
        response = self.client.get(reverse("api_routes"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual([r["id"] for r in response.json()["results"]], [self.route.pk])
        self.assertEqual(self.client.get(reverse("api_route_detail", args=[self.foreign.pk])).status_code, 403)
        self.assertEqual(self.client.get(reverse("api_route_detail", args=[self.route.pk])).status_code, 200)

    def test_operations_can_view_all(self):
        self.login(self.manager)
        self.assertEqual(self.client.get(reverse("api_routes")).json()["count"], 2)

    def test_role_name_does_not_grant_permissions(self):
        group = Group.objects.get(name="conductor")
        group.permissions.clear()
        self.login()
        self.assertEqual(self.client.get(reverse("api_routes")).status_code, 403)

    def test_custom_group_with_permission_works(self):
        self.driver.groups.clear()
        group = Group.objects.create(name="rol_personalizado")
        group.permissions.add(permission_catalog().get(codename="view_own_routes"))
        self.driver.groups.add(group)
        self.login()
        self.assertEqual(self.client.get(reverse("api_route_detail", args=[self.route.pk])).status_code, 200)

    def test_permission_revocation_applies_to_existing_access(self):
        self.login()
        Group.objects.get(name="conductor").permissions.clear()
        self.assertEqual(self.client.get(reverse("api_routes")).status_code, 403)

    def test_inactive_user_rejected(self):
        self.login()
        self.driver.is_active = False
        self.driver.save(update_fields=["is_active"])
        self.assertEqual(self.client.get(reverse("auth:auth_me")).status_code, 401)

    def test_password_change_revokes_token(self):
        self.login()
        self.driver.set_password("Nueva-NoReal-931!x")
        self.driver.save(update_fields=["password"])
        self.assertEqual(self.client.get(reverse("auth:auth_me")).status_code, 401)

    def test_driver_cannot_manage_roles(self):
        self.login()
        self.assertEqual(self.client.get(reverse("auth:auth_roles")).status_code, 403)
        self.assertEqual(self.client.get(reverse("auth:auth_users")).status_code, 403)

    def test_admin_can_create_role_and_user(self):
        self.login(self.admin)
        role = self.client.post(reverse("auth:auth_roles"), {"name": "observador", "permissions": ["view_own_routes"]}, format="json")
        self.assertEqual(role.status_code, 201)
        response = self.client.post(reverse("auth:auth_users"), {"username": "nuevo_prueba", "password": PASSWORD,
                                    "role_ids": [role.json()["id"]]}, format="json")
        self.assertEqual(response.status_code, 201, response.content)
        self.assertNotIn("password", response.json())
        user = get_user_model().objects.get(username="nuevo_prueba")
        self.assertTrue(user.check_password(PASSWORD))
        self.assertTrue(user.has_perm("accounts.view_own_routes"))
        self.assertFalse(user.is_superuser)

    def test_admin_cannot_delegate_manage_access(self):
        self.login(self.admin)
        response = self.client.post(reverse("auth:auth_roles"), {"name": "escalado", "permissions": ["manage_access"]}, format="json")
        self.assertEqual(response.status_code, 400)
        admin_role = Group.objects.get(name="administrador")
        self.assertEqual(self.client.patch(reverse("auth:auth_role_detail", args=[admin_role.pk]), {"permissions": []}, format="json").status_code, 403)
        self.assertEqual(self.client.patch(reverse("auth:auth_user_detail", args=[self.driver.pk]), {"role_ids": [admin_role.pk]}, format="json").status_code, 400)

    def test_admin_deactivation_revokes_session(self):
        driver_client = APIClient(enforce_csrf_checks=True)
        self.login(self.driver, driver_client)
        self.login(self.admin)
        result = self.client.patch(reverse("auth:auth_user_detail", args=[self.driver.pk]), {"is_active": False}, format="json")
        self.assertEqual(result.status_code, 200)
        self.assertEqual(driver_client.get(reverse("auth:auth_me")).status_code, 401)
        self.assertIsNotNone(AccessSession.objects.get(user=self.driver).revoked_at)

    def test_web_jwt_is_not_device_token(self):
        login = self.login()
        self.assertEqual(self.client.post(reverse("ingest_api"), {}, format="json",
                         HTTP_AUTHORIZATION="Bearer " + login.json()["access"]).status_code, 401)
