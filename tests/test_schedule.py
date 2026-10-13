"""Тесты расписания опроса AirLabs: next_check_at."""

import unittest
from dataclasses import replace

from gdebort.schedule import next_check_at
from tests.helpers import before, flying, landed, utc


class NextCheckAtTests(unittest.TestCase):
    def test_final_flight_is_not_checked(self):
        self.assertIsNone(next_check_at(landed(), utc(10, 30)))
        self.assertIsNone(next_check_at(replace(before(), status="cancelled"), utc(5, 0)))
    
    def test_far_before_departure_waits_until_3h(self):
        self.assertEqual(next_check_at(before(), utc(1, 0)), utc(6, 0))
    
    def test_between_3h_and_1h_waits_until_1h(self):
        self.assertEqual(next_check_at(before(), utc(7, 0)), utc(8, 0))
    
    def test_last_hour_every_15_min(self):
        self.assertEqual(next_check_at(before(), utc(8, 20)), utc(8, 35))
    
    def test_departure_time_passed_without_fact(self):
        self.assertEqual(next_check_at(before(), utc(9, 10)), utc(9, 25))
    
    def test_en_route_every_20_min(self):
        self.assertEqual(next_check_at(flying(), utc(9, 30)), utc(9, 50))
    
    def test_landing_soon_every_10_min(self):
        self.assertEqual(next_check_at(flying(), utc(10, 0)), utc(10, 10))
    
    def test_departed_but_status_not_updated(self):
        lagging = replace(flying(), status="scheduled")
        self.assertEqual(next_check_at(lagging, utc(9, 30)), utc(9, 50))
    
    def test_no_times_at_all(self):
        empty = replace(before(), dep_time_utc=None)
        self.assertEqual(next_check_at(empty, utc(5, 0)), utc(5, 30))
    
    def test_whole_flight_fits_quota(self):
        now = utc(3, 0)
        snap = before()
        requests = 0
        next_at = next_check_at(snap, now)
        while next_at is not None:
            now = next_at
            requests += 1
            if now >= utc(10, 14):
                snap = landed()
            elif now >= utc(8, 56):
                snap = flying()
            next_at = next_check_at(snap, now)
        self.assertLessEqual(requests, 12)


if __name__ == "__main__":
    unittest.main()