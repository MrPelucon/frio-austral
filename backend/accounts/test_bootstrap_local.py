"""Regresiones del aprovisionamiento interactivo, BD de pruebas aislada."""
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings
from fleet.models import Branch
from tracker.models import Truck, TemperatureReading
from monitoring.models import SensorAssignment

COMMAND = "accounts.management.commands.bootstrap_local"
ADMIN_PASSWORD = "Local!Prueba-81-Z"
from accounts.demo_credentials import DEMO_PASSWORD


@override_settings(DEBUG=True)
class BootstrapLocalTests(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)
        override = override_settings(REPO_DIR=self.repo)
        override.enable()
        self.addCleanup(override.disable)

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
        with patch("builtins.input",side_effect=["s","s"]), patch(COMMAND+".getpass",side_effect=[ADMIN_PASSWORD]*2):
            call_command("bootstrap_local", stdout=StringIO())
        self.assertEqual(Truck.objects.count(),35)
        self.assertEqual(SensorAssignment.objects.count(),35)
        self.assertEqual(TemperatureReading.objects.filter(source="SIMULADA").count(),35)
        self.assertFalse(TemperatureReading.objects.filter(assignment__isnull=True).exists())
        for username in ("gerencia","hernan"):
            self.assertTrue(get_user_model().objects.get(username=username).check_password(DEMO_PASSWORD))

        content = (self.repo / "credenciales demo.txt").read_text(encoding="utf-8")
        self.assertEqual(content.count(DEMO_PASSWORD),2)
        self.assertNotIn(ADMIN_PASSWORD,content)
        self.assertIn("Usuario: gerencia",content)
        self.assertIn("Usuario: hernan",content)
        user = get_user_model().objects.get(username="hernan")
        user.set_password("OldDemoOnly!2026")
        user.save(update_fields=["password"])
        with patch("builtins.input",return_value="s"):
            call_command("bootstrap_local",actualizar_demo=True,stdout=StringIO())
        user.refresh_from_db()
        self.assertTrue(user.check_password(DEMO_PASSWORD))
        self.assertEqual(Truck.objects.count(),35)
        self.assertEqual(SensorAssignment.objects.count(),35)
        self.assertTrue(get_user_model().objects.get(username="administrador").check_password(ADMIN_PASSWORD))

    def test_existing_non_demo_accounts_not_reset(self):
        get_user_model().objects.create_user("gerencia",password=ADMIN_PASSWORD)
        with self.assertRaises(CommandError):
            call_command("bootstrap_local",actualizar_demo=True,stdout=StringIO())
        self.assertTrue(get_user_model().objects.get(username="gerencia").check_password(ADMIN_PASSWORD))
        self.assertFalse((self.repo / "credenciales demo.txt").exists())

    def test_existing_foreign_credentials_file_blocks_seed_before_db_changes(self):
        path = self.repo / "credenciales demo.txt"
        path.write_text("archivo ajeno", encoding="utf-8")
        with patch("builtins.input",side_effect=["s","s"]), patch(COMMAND+".getpass",side_effect=[ADMIN_PASSWORD]*2):
            with self.assertRaises(CommandError):
                call_command("bootstrap_local", stdout=StringIO())
        self.assertFalse(get_user_model().objects.exists())
        self.assertFalse(Group.objects.exists())
        self.assertEqual(path.read_text(encoding="utf-8"),"archivo ajeno")

    @override_settings(DEBUG=False)
    def test_production_is_refused(self):
        with self.assertRaises(CommandError):
            call_command("bootstrap_local", stdout=StringIO())
