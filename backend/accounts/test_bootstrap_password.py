"""Pruebas sin base de datos del diálogo de contraseña local."""
from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.test import SimpleTestCase
from accounts.management.commands import bootstrap_local


class BootstrapPasswordTests(SimpleTestCase):
    @patch.object(bootstrap_local, "validate_password")
    @patch.object(bootstrap_local, "getpass", side_effect=[
        "corta", "EjemploLargo123!", "distinta",
        "OtraClaveLarga123!", "OtraClaveLarga123!",
    ])
    def test_retries_short_and_unmatched_passwords(self, prompt, validate):
        with patch("builtins.print") as output:
            self.assertEqual(bootstrap_local.read_password("Administrador", [object()]),
                             "OtraClaveLarga123!")
        self.assertEqual(prompt.call_count, 5)
        self.assertEqual(validate.call_count, 1)
        messages = " ".join(str(call) for call in output.call_args_list)
        self.assertIn("10 caracteres", messages)
        self.assertIn("no coinciden", messages)
        self.assertNotIn("OtraClaveLarga123!", messages)

    @patch.object(bootstrap_local, "validate_password",
                  side_effect=[ValidationError("Clave demasiado común."), None])
    @patch.object(bootstrap_local, "getpass", side_effect=[
        "ClaveRechazada123!", "ClaveRechazada123!",
        "ClaveAceptada456!", "ClaveAceptada456!",
    ])
    def test_retries_django_validation(self, prompt, validate):
        with patch("builtins.print") as output:
            self.assertEqual(bootstrap_local.read_password("Administrador", [object()]),
                             "ClaveAceptada456!")
        self.assertIn("Clave demasiado común", str(output.call_args_list))
        self.assertNotIn("ClaveRechazada123!", str(output.call_args_list))
