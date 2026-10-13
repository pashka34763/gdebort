"""Общие инструменты для тестов: загрузка сохранённых ответов от AirLabs."""

import json
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path

from gdebort.airlabs import FlightSnapshot, parse_local

FIXTURES = Path(__file__).parent / "fixtures"


def load_response(name: str) -> dict:
    """Словарь response из tests/fixtures/<name>.json."""
    return json.loads((FIXTURES / f"{name}.json").read_text(encoding="utf-8"))


def landed() -> FlightSnapshot:
    """FV6243 08.10.2026 после посадки - реальный ответ AirLabs."""
    return FlightSnapshot.from_response(load_response("fv6243_landed"))


def flying() -> FlightSnapshot:
    """Тот же рейс в воздухе: вылетел в 11:56, прилёт ожидается в 13:20."""
    return replace(
        landed(),
        status="en-route",
        arr_estimated=parse_local("2026-10-08 13:20"),
        arr_estimated_utc=utc(10, 20),
        percent=60,
        eta=25,
    )


def before() -> FlightSnapshot:
    """Тот же рейс до вылета: только расписание, ни факта, ни прогноза."""
    return replace(
        flying(),
        status="scheduled",
        dep_estimated=None,
        dep_actual=None,
        arr_estimated=None,
        dep_estimated_utc=None,
        dep_actual_utc=None,
        arr_estimated_utc=None,
        percent=0,
        eta=None,
    )


def utc(hour: int, minute: int) -> datetime:
    """08.10.2026 hour:minute по UTC."""
    return datetime(2026, 10, 8, hour, minute, tzinfo=timezone.utc)