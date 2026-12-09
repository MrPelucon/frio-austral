"""Regresiones del aprovisionamiento interactivo, BD de pruebas aislada."""
from io import StringIO
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings
from accounts.management.commands.bootstrap_local import initialize_accounts
from fleet.models import Branch
from tracker.models import Truck, TemperatureReading
from monitoring.models import SensorAssignment

COMMAND = "accounts.management.commands.bootstrap_local"
ADMIN_PASSWORD = "Local!Prueba-81-Z"
DEMO_PASSWORD = "Local!Demo-73-W"


@override_settings(DEBUG=True)
class BootstrapLocalTests(TestCase):
    def test_empty_database_creates_normal_admin(self):
        with patch("builtins.input", side_effect=["s", "n"]), patch(COMMAND+".getpass", side_effect=[ADMIN_PASSWORD]*2):
            call_command("bootstrap_local", stdout=StringIO())
        user = get_user_model().objects.get(username="administrador")
        self.assertTrue(user.check_password(ADMIN_PASSWORD))
        self.assertTrue(user.has_perm("accounts.manage_access"))
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertEqual(Truck.objects.count(), 0)

    def test_reinstallation_preserves_existing_accounts_and_roles(self):
        user = get_user_model().objects.create_user("administrador", password=ADMIN_PASSWORD)
        group = Group.objects.create(name="custom")
        user.groups.add(group)
        password_hash = user.password
        with patch("builtins.input", side_effect=AssertionError("No debe preguntar")):
            call_command("bootstrap_local", stdout=StringIO())
        user.refresh_from_db()
        self.assertEqual(user.password, password_hash)
        self.assertEqual(list(user.groups.values_list("name", flat=True)), ["custom"])
        self.assertEqual(Group.objects.count(), 1)

    def test_decline_leaves_database_empty(self):
        with patch("builtins.input", return_value="n"):
            call_command("bootstrap_local", stdout=StringIO())
        self.assertFalse(get_user_model().objects.exists())
        self.assertFalse(Group.objects.exists())

    def test_existing_business_data_blocks_demo(self):
        Branch.objects.create(code="EXIST",name="Existente",city="Castro")
        with patch("builtins.input", side_effect=AssertionError("No debe preguntar")):
            call_command("bootstrap_local", stdout=StringIO())
        self.assertEqual(Branch.objects.count(), 1)
        self.assertFalse(get_user_model().objects.exists())

    def test_mismatched_password_does_not_initialize_roles(self):
        with patch("builtins.input",return_value="s"), patch(COMMAND+".getpass",side_effect=[ADMIN_PASSWORD,"different"]):
            with self.assertRaises(CommandError):
                call_command("bootstrap_local", stdout=StringIO())
        self.assertFalse(Group.objects.exists())

    def test_demo_has_35_assigned_vehicles_and_readings(self):
        with patch("builtins.input",side_effect=["s","s"]), patch(COMMAND+".getpass",side_effect=[ADMIN_PASSWORD]*2+[DEMO_PASSWORD]*2):
            call_command("bootstrap_local", stdout=StringIO())
        self.assertEqual(Truck.objects.count(),35)
        self.assertEqual(SensorAssignment.objects.count(),35)
        self.assertEqual(TemperatureReading.objects.filter(source="SIMULADA").count(),35)
        for username in ("gerencia","hernan"):
            self.assertTrue(get_user_model().objects.get(username=username).check_password(DEMO_PASSWORD))

    def test_generated_passwords_can_start_with_hyphens(self):
        manager_password = "-LocalDemo73!"
        driver_password = "--LocalDriver81!"
        initialize_accounts(ADMIN_PASSWORD, manager_password, driver_password)
        users = get_user_model().objects
        self.assertTrue(users.get(username="gerencia").check_password(manager_password))
        self.assertTrue(users.get(username="hernan").check_password(driver_password))

    @override_settings(DEBUG=False)
    def test_production_is_refused(self):
        with self.assertRaises(CommandError):
            call_command("bootstrap_local", stdout=StringIO())
