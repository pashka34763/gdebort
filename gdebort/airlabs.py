"""Клиент AirLabs: статус рейса в реальном времени."""

from dataclasses import dataclass
from datetime import datetime, timezone

import requests

from gdebort import config

NOT_FOUND_MESSAGE = "Flight not found"
API_URL = "https://airlabs.co/api/v9/flight"
TIME_FORMAT = "%Y-%m-%d %H:%M"
FINAL_STATUSES = {"landed", "cancelled"}


def parse_local(value: str | None) -> datetime | None:
    """Превращает '2026-10-05 22:30' в datetime. Пустое значение -> None."""
    if not value:
        return None
    return datetime.strptime(value, TIME_FORMAT)


def parse_utc(value: str | None) -> datetime | None:
    """Время UTC от AirLabs -> datetime с часовым поясом UTC."""
    local = parse_local(value)
    return local.replace(tzinfo=timezone.utc) if local else None


def minutes_between(start: datetime | None, end: datetime | None) -> int | None:
    """Сколько минут от start до end. Если одного из времён нет -> None."""
    if start is None or end is None:
        return None
    return round((end - start).total_seconds() / 60)


@dataclass
class FlightSnapshot:
    """Состояние рейса на момент запроса к AirLabs."""

    flight_iata: str
    status: str
    dep_iata: str
    arr_iata: str
    dep_time: datetime | None
    dep_estimated: datetime | None
    dep_actual: datetime | None
    arr_time: datetime | None
    arr_estimated: datetime | None
    arr_actual: datetime | None
    dep_gate: str | None
    arr_baggage: str | None
    percent: int | None
    eta: int | None
    updated: int | None
    dep_time_utc: datetime | None
    dep_estimated_utc: datetime | None
    dep_actual_utc: datetime | None
    arr_time_utc: datetime | None
    arr_estimated_utc: datetime | None
    arr_actual_utc: datetime | None

    @classmethod
    def from_response(cls, data: dict) -> "FlightSnapshot":
        """Собирает снимок из словаря response, который вернул AirLabs."""
        return cls(
            flight_iata=data.get("flight_iata") or "",
            status=data.get("status") or "unknown",
            dep_iata=data.get("dep_iata") or "",
            arr_iata=data.get("arr_iata") or "",
            dep_time=parse_local(data.get("dep_time")),
            dep_estimated=parse_local(data.get("dep_estimated")),
            dep_actual=parse_local(data.get("dep_actual")),
            arr_time=parse_local(data.get("arr_time")),
            arr_estimated=parse_local(data.get("arr_estimated")),
            arr_actual=parse_local(data.get("arr_actual")),
            dep_gate=data.get("dep_gate"),
            arr_baggage=data.get("arr_baggage"),
            percent=data.get("percent"),
            eta=data.get("eta"),
            updated=data.get("updated"),
            dep_time_utc=parse_utc(data.get("dep_time_utc")),
            dep_estimated_utc=parse_utc(data.get("dep_estimated_utc")),
            dep_actual_utc=parse_utc(data.get("dep_actual_utc")),
            arr_time_utc=parse_utc(data.get("arr_time_utc")),
            arr_estimated_utc=parse_utc(data.get("arr_estimated_utc")),
            arr_actual_utc=parse_utc(data.get("arr_actual_utc")),
        )

    @property
    def is_final(self) -> bool:
        """Рейс завершён - опрашивать AirLabs дальше незачем."""
        return self.status in FINAL_STATUSES

    @property
    def dep_expected(self) -> datetime | None:
        """Лучшее известное время вылета: факт, иначе прогноз."""
        return self.dep_actual or self.dep_estimated

    @property
    def arr_expected(self) -> datetime | None:
        """Лучшее известное время прилёта: факт, иначе прогноз."""
        return self.arr_actual or self.arr_estimated

    @property
    def dep_at_utc(self) -> datetime | None:
        """Когда самолёт вылетел или вылетит (UTC): факт, прогноз, иначе план."""
        return self.dep_actual_utc or self.dep_estimated_utc or self.dep_time_utc

    @property
    def arr_at_utc(self) -> datetime | None:
        """Когда самолёт сел или сядет (UTC): факт, прогноз, иначе план."""
        return self.arr_actual_utc or self.arr_estimated_utc or self.arr_time_utc

    @property
    def dep_delay_min(self) -> int | None:
        """Задержка вылета в минутах: факт (или прогноз) минус план."""
        return minutes_between(self.dep_time, self.dep_expected)

    @property
    def arr_delay_min(self) -> int | None:
        """Отклонение прилёта в минутах. Минус - прилетит раньше плана."""
        return minutes_between(self.arr_time, self.arr_expected)


class AirLabsError(Exception):
    """AirLabs вернул ошибку или не ответил."""


def fetch_raw(flight_iata: str) -> dict:
    """Запрашивает рейс у AirLabs. Возвращает словарь response, {} - если рейс не найден."""
    if not config.AIRLABS_API_KEY:
        raise AirLabsError("AIRLABS_API_KEY не задан в .env")

    try:
        resp = requests.get(
            API_URL,
            params={"flight_iata": flight_iata, "api_key": config.AIRLABS_API_KEY},
            timeout=config.HTTP_TIMEOUT,
        )
    except requests.Timeout:
        raise AirLabsError(f"AirLabs не ответил за {config.HTTP_TIMEOUT} с") from None
    except requests.RequestException as exc:
        raise AirLabsError(f"Нет связи с AirLabs: {type(exc).__name__}") from None

    if resp.status_code != 200:
        raise AirLabsError(f"AirLabs вернул HTTP {resp.status_code}")

    try:
        data = resp.json()
    except ValueError:
        raise AirLabsError("AirLabs вернул не JSON") from None

    error = data.get("error")
    if error:
        if error.get("message") == NOT_FOUND_MESSAGE:
            return {}
        raise AirLabsError(f"AirLabs: {error.get('message')}")

    return data.get("response") or {}


def fetch_flight(flight_iata: str) -> FlightSnapshot | None:
    """Текущий статус рейса. None - если AirLabs такого рейса не знает."""
    data = fetch_raw(flight_iata.strip().upper())
    if not data:
        return None
    return FlightSnapshot.from_response(data)