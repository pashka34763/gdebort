"""Тесты клиента AirLabs: разбор ответа и запросы (без настоящей сети)."""

import unittest
from unittest import mock

import requests

from gdebort import airlabs, config
from gdebort.airlabs import AirLabsError, FlightSnapshot, fetch_flight
from tests.helpers import load_response, utc

FAKE_KEY = "test-key-0000"


def fake_response(payload, status_code=200):
    """Поддельный ответ requests.get: нужный код и JSON."""
    resp = mock.Mock(status_code=status_code)
    resp.json.return_value = payload
    return resp


class FromResponseTests(unittest.TestCase):
    def test_real_landed_response(self):
        snap = FlightSnapshot.from_response(load_response("fv6243_landed"))
        self.assertEqual(snap.flight_iata, "FV6243")
        self.assertTrue(snap.is_final)
        self.assertEqual(snap.dep_delay_min, -4)
        self.assertEqual(snap.arr_delay_min, -11)

    def test_arrival_uses_estimate_when_actual_is_null(self):
        snap = FlightSnapshot.from_response(load_response("fv6243_landed"))
        self.assertIsNone(snap.arr_actual_utc)
        self.assertEqual(snap.arr_at_utc, utc(10, 14))

    def test_missing_fields_do_not_crash(self):
        snap = FlightSnapshot.from_response({"flight_iata": "FV1"})
        self.assertEqual(snap.status, "unknown")
        self.assertIsNone(snap.dep_time)
        self.assertIsNone(snap.dep_delay_min)


class FetchFlightTests(unittest.TestCase):
    def setUp(self):
        key_patch = mock.patch.object(config, "AIRLABS_API_KEY", FAKE_KEY)
        key_patch.start()
        self.addCleanup(key_patch.stop)

        get_patch = mock.patch.object(airlabs.requests, "get")
        self.get = get_patch.start()
        self.addCleanup(get_patch.stop)

    def test_success(self):
        self.get.return_value = fake_response({"response": load_response("fv6243_landed")})
        snap = fetch_flight(" fv6243 ")
        self.assertEqual(snap.status, "landed")
        params = self.get.call_args.kwargs["params"]
        self.assertEqual(params["flight_iata"], "FV6243")
        self.assertEqual(self.get.call_args.kwargs["timeout"], config.HTTP_TIMEOUT)

    def test_flight_not_found_returns_none(self):
        self.get.return_value = fake_response({"error": {"message": "Flight not found"}})
        self.assertIsNone(fetch_flight("ZZ9999"))

    def test_bad_key_raises(self):
        self.get.return_value = fake_response({"error": {"message": "Unknown api_key"}})
        with self.assertRaises(AirLabsError):
            fetch_flight("FV6243")

    def test_http_error_raises(self):
        self.get.return_value = fake_response(None, status_code=500)
        with self.assertRaisesRegex(AirLabsError, "500"):
            fetch_flight("FV6243")

    def test_timeout_raises(self):
        self.get.side_effect = requests.Timeout()
        with self.assertRaises(AirLabsError):
            fetch_flight("FV6243")

    def test_error_message_does_not_leak_key(self):
        self.get.side_effect = requests.ConnectionError(
            f"https://airlabs.co/api/v9/flight?api_key={FAKE_KEY}"
        )
        with self.assertRaises(AirLabsError) as ctx:
            fetch_flight("FV6243")
        self.assertNotIn(FAKE_KEY, str(ctx.exception))
        self.assertIsNone(ctx.exception.__cause__)

    def test_no_key_no_request(self):
        with mock.patch.object(config, "AIRLABS_API_KEY", ""):
            with self.assertRaises(AirLabsError):
                fetch_flight("FV6243")
        self.get.assert_not_called()


if __name__ == "__main__":
    unittest.main()