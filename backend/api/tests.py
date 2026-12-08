from unittest.mock import patch
from django.db import DatabaseError
from django.urls import reverse
from django.test import override_settings
from rest_framework.test import APITestCase


class HealthTests(APITestCase):
    def test_health_returns_json(self):
        response = self.client.get(reverse("api_v1_health"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")

    def test_health_hides_database_errors(self):
        with patch("api.views.connection.cursor", side_effect=DatabaseError("private info")):
            response = self.client.get(reverse("api_v1_health"))
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json(), {"status": "unavailable"})

    def test_health_rejects_post(self):
        self.assertEqual(self.client.post(reverse("api_v1_health"), {}, format="json").status_code, 405)

    @override_settings(CORS_ALLOWED_ORIGINS=["http://127.0.0.1:5173"])
    def test_allowed_cors_origin(self):
        response = self.client.get(reverse("api_v1_health"), HTTP_ORIGIN="http://127.0.0.1:5173")
        self.assertEqual(response["Access-Control-Allow-Origin"], "http://127.0.0.1:5173")

    @override_settings(CORS_ALLOWED_ORIGINS=["http://127.0.0.1:5173"])
    def test_unknown_cors_origin(self):
        response = self.client.get(reverse("api_v1_health"), HTTP_ORIGIN="https://untrusted.example")
        self.assertNotIn("Access-Control-Allow-Origin", response)
