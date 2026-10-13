"""Тесты текстов для встречающего: describe и diff_events."""

import unittest
from dataclasses import replace

from gdebort.airlabs import parse_local
from gdebort.events import describe, diff_events
from tests.helpers import before, flying, landed


class DescribeTests(unittest.TestCase):
    def test_landed(self):
        self.assertEqual(
            describe(landed()),
            "FV6243 SVO -> LED: приземлился\n"
            "Вылет: 12:00 -> 11:56 (-4 мин)\n"
            "Прилёт: 13:25 -> 13:14 (-11 мин)\n"
            "Выход: 101 | Лента: B6",
        )

    def test_en_route_shows_progress(self):
        self.assertIn("Пройдено: 60%, до посадки 25 мин", describe(flying()))

    def test_scheduled_shows_plan_only(self):
        text = describe(before())
        self.assertIn("Вылет: 12:00\n", text)
        self.assertNotIn("->", text.splitlines()[1])

    def test_cancelled_is_one_line(self):
        snap = replace(before(), status="cancelled")
        self.assertEqual(describe(snap), "FV6243 SVO -> LED: отменён")


class DiffEventsTests(unittest.TestCase):
    def test_first_snapshot_gives_nothing(self):
        self.assertEqual(diff_events(None, landed()), [])

    def test_no_changes_gives_nothing(self):
        self.assertEqual(diff_events(flying(), flying()), [])


    def test_departed(self):
        self.assertEqual(diff_events(before(), flying()), ["FV6243: вылетел в 11:56 (-4 мин)"])

    def test_landed_with_baggage(self):
        self.assertEqual(
            diff_events(flying(), landed()),
            ["FV6243: приземлился в 13:14 (-11 мин), лента B6"],
        )

    def test_cancelled_only_once(self):
        cancelled = replace(before(), status="cancelled")
        self.assertEqual(diff_events(before(), cancelled), ["FV6243: рейс отменён"])
        self.assertEqual(diff_events(cancelled, cancelled), [])

    def test_delay_reported_on_new_step_only(self):
        d20 = replace(before(), dep_estimated=parse_local("2026-10-08 12:20"))
        d25 = replace(before(), dep_estimated=parse_local("2026-10-08 12:25"))
        d31 = replace(before(), dep_estimated=parse_local("2026-10-08 12:31"))
        self.assertEqual(
            diff_events(before(), d20),
            ["FV6243: задержка вылета, ожидается в 12:20 (+20 мин)"],
        )
        self.assertEqual(diff_events(d20, d25), [])
        self.assertEqual(len(diff_events(d25, d31)), 1)

    def test_small_arrival_shift_is_silent(self):
        later = replace(flying(), arr_estimated=parse_local("2026-10-08 13:22"))
        self.assertEqual(diff_events(flying(), later), [])

    def test_diverted(self):
        diverted = replace(flying(), arr_iata="TVR")
        self.assertIn(
            "FV6243: уходит на запасной аэродром TVR вместо LED",
            diff_events(flying(), diverted),
        )


if __name__ == "__main__":
    unittest.main()