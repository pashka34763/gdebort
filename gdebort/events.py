"""Тексты для встречающего: текущее состояние рейса и что изменилось."""

from datetime import datetime

from gdebort.airlabs import FlightSnapshot

STATUS_RU = {
    "scheduled": "по расписанию",
    "en-route": "в полёте",
    "landed": "приземлился",
    "cancelled": "отменён",
}

DEP_DELAY_STEP = 15
ARR_SHIFT_STEP = 10


def fmt_time(value: datetime | None) -> str:
    """'22:43' или прочерк, если времени нет."""
    return value.strftime("%H:%M") if value else "-"


def fmt_delay(minutes: int | None) -> str:
    """' (+13 мин)', ' (-7 мин)' или пустая строка, если отклонения нет."""
    if not minutes:
        return ""
    return f" ({minutes:+d} мин)"


def fmt_leg(plan: datetime | None, expected: datetime | None, delay: int | None) -> str:
    """Время по плану и, если известно, фактическое или ожидаемое."""
    if expected is None:
        return fmt_time(plan)
    if delay == 0:
        return f"{fmt_time(plan)} (по плану)"
    return f"{fmt_time(plan)} -> {fmt_time(expected)}{fmt_delay(delay)}"


def describe(snap: FlightSnapshot) -> str:
    """Текущее состояние рейса - несколько строк для сообщения."""
    status = STATUS_RU.get(snap.status, snap.status)
    lines = [f"{snap.flight_iata} {snap.dep_iata} -> {snap.arr_iata}: {status}"]
    if snap.status == "cancelled":
        return lines[0]

    lines.append(f"Вылет: {fmt_leg(snap.dep_time, snap.dep_expected, snap.dep_delay_min)}")
    lines.append(f"Прилёт: {fmt_leg(snap.arr_time, snap.arr_expected, snap.arr_delay_min)}")

    if snap.status == "en-route" and snap.percent is not None:
        eta = f", до посадки {snap.eta} мин" if snap.eta else ""
        lines.append(f"Пройдено: {snap.percent}%{eta}")

    extras = []
    if snap.dep_gate:
        extras.append(f"Выход: {snap.dep_gate}")
    if snap.arr_baggage:
        extras.append(f"Лента: {snap.arr_baggage}")
    if extras:
        lines.append(" | ".join(extras))

    return "\n".join(lines)


def bucket(minutes: int | None, step: int) -> int:
    """Номер 'ступеньки' отклонения: 0 - меньше step, 1 - от step до 2*step, -1 - раньше на step и т.д."""
    if not minutes:
        return 0
    return int(minutes / step)


def diff_events(old: FlightSnapshot | None, new: FlightSnapshot) -> list[str]:
    """Что изменилось между прошлым и новым снимком - сообщения для встречающего."""
    if old is None:
        return []
    
    name = new.flight_iata
    if new.status == "cancelled" and old.status != "cancelled":
        return [f"{name}: рейс отменён"]
    
    events = []

    if new.arr_iata and old.arr_iata and new.arr_iata != old.arr_iata:
        events.append(f"{name}: уходит на запасной аэродром {new.arr_iata} вместо {old.arr_iata}")
    
    if new.dep_actual and not old.dep_actual:
        events.append(f"{name}: вылетел в {fmt_time(new.dep_actual)}{fmt_delay(new.dep_delay_min)}")
    elif not new.dep_actual:
        old_step = bucket(old.dep_delay_min, DEP_DELAY_STEP)
        new_step = bucket(new.dep_delay_min, DEP_DELAY_STEP)
        if new_step > old_step and new_step > 0:
            events.append(
                f"{name}: задержка вылета, ожидается в {fmt_time(new.dep_expected)}"
                f"{fmt_delay(new.dep_delay_min)}"
            )
    
    if new.status == "landed" and old.status != "landed":
        text = f"{name}: приземлился в {fmt_time(new.arr_expected)}{fmt_delay(new.arr_delay_min)}"
        if new.arr_baggage:
            text += f", лента {new.arr_baggage}"
        events.append(text)
    elif new.status != "landed":
        old_step = bucket(old.arr_delay_min, ARR_SHIFT_STEP)
        new_step = bucket(new.arr_delay_min, ARR_SHIFT_STEP)
        if new_step != old_step:
            events.append(
                f"{name}: новое время прилёта {fmt_time(new.arr_expected)}"
                f"{fmt_delay(new.arr_delay_min)}"
            )
    
    return events