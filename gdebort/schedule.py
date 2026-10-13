"""Когда в следующий раз спрашивать AirLabs о рейсе."""

from datetime import datetime, timedelta

from gdebort.airlabs import FlightSnapshot

FAR_BEFORE = timedelta(hours=3)
NEAR_BEFORE = timedelta(hours=1)
BEFORE_DEP_STEP = timedelta(minutes=15)
EN_ROUTE_STEP = timedelta(minutes=20)
LANDING_SOON = timedelta(minutes=30)
LANDING_STEP = timedelta(minutes=10)
NO_DATA_STEP = timedelta(minutes=30)


def next_check_at(snap: FlightSnapshot, now: datetime) -> datetime | None:
    """Время следующего запроса (UTC). None - рейс завершён, больше не спрашиваем."""
    if snap.is_final:
        return None

    if snap.status == "en-route" or snap.dep_actual_utc:
        arr_at = snap.arr_at_utc
        if arr_at and arr_at - now <= LANDING_SOON:
            return now + LANDING_STEP
        return now + EN_ROUTE_STEP

    dep_at = snap.dep_at_utc
    if dep_at is None:
        return now + NO_DATA_STEP

    left = dep_at - now
    if left > FAR_BEFORE:
        return dep_at - FAR_BEFORE
    if left > NEAR_BEFORE:
        return dep_at - NEAR_BEFORE
    return now + BEFORE_DEP_STEP