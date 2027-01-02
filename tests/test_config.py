import unittest

from loglens.config import load_settings


class ConfigTests(unittest.TestCase):
    def test_defaults_are_bounded_and_local(self):
        settings = load_settings({})
        self.assertEqual(settings.api_host, "127.0.0.1")
        self.assertEqual(settings.request_limit, 200)

    def test_rejects_non_loopback_host(self):
        with self.assertRaises(ValueError):
            load_settings({"LOGLENS_API_HOST": "0.0.0.0"})

    def test_rejects_out_of_range_limits(self):
        with self.assertRaises(ValueError):
            load_settings({"LOGLENS_REQUEST_LIMIT": "1001"})

    def test_rejects_non_integer(self):
        with self.assertRaises(ValueError):
            load_settings({"LOGLENS_API_PORT": "many"})


if __name__ == "__main__":
    unittest.main()
