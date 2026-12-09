from django.core.cache import cache
from django.test import SimpleTestCase

from .rate_limit import consume_device_request


class DeviceRateLimitTests(SimpleTestCase):
    def setUp(self):
        cache.clear()

    def tearDown(self):
        cache.clear()

    def test_limit_is_scoped_per_device_and_endpoint(self):
        self.assertTrue(consume_device_request("readings", 12, 2))
        self.assertTrue(consume_device_request("readings", 12, 2))
        self.assertFalse(consume_device_request("readings", 12, 2))
        self.assertTrue(consume_device_request("alerts", 12, 1))
        self.assertTrue(consume_device_request("readings", 13, 1))
