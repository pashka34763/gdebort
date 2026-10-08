"""Статус рейса из терминала.

Запуск из корня проекта:
    python -m scripts.check_flight FV6809
    python -m scripts.check_flight FV6809 --raw
"""

import argparse
import json
import sys
from datetime import datetime

from gdebort.airlabs import AirLabsError, fetch_flight, fetch_raw


def fmt_time(value: datetime | None) -> str:
    """'22:43' или прочерк, если времени нет."""
    return value.strftime("%H:%M") if value else "-"


def fmt_delay(minutes: int | None) -> str:
    """' (+13 мин)', ' (-7 мин)', ' (по плану)' или пустая строка."""
    if minutes is None:
        return ""
    if minutes == 0:
        return " (по плану)"
    return f" ({minutes:+d} мин)"


def main() -> int:
    parser = argparse.ArgumentParser(description="Статус рейса по данным AirLabs")
    parser.add_argument("flight", help="номер рейса")
    parser.add_argument("--raw", action="store_true", help="показать ответ AirLabs как есть")
    args = parser.parse_args()
    flight = args.flight.strip().upper()

    try:
        if args.raw:
            print(json.dumps(fetch_raw(flight), ensure_ascii=False, indent=2))
            return 0
        snap = fetch_flight(flight)
    except AirLabsError as exc:
        print(f"Ошибка: {exc}", file=sys.stderr)
        return 1

    if snap is None:
        print(f"Рейс {flight} не найден")
        return 1

    dep_now = snap.dep_actual or snap.dep_estimated
    arr_now = snap.arr_actual or snap.arr_estimated

    print(f"{snap.flight_iata} {snap.dep_iata} -> {snap.arr_iata} [{snap.status}]")
    print(f"Вылет: {fmt_time(snap.dep_time)} -> {fmt_time(dep_now)}{fmt_delay(snap.dep_delay_min)}")
    print(f"Прилёт: {fmt_time(snap.arr_time)} -> {fmt_time(arr_now)}{fmt_delay(snap.arr_delay_min)}")
    print(f"Выход: {snap.dep_gate or '-'}   Лента: {snap.arr_baggage or '-'}    Пройдено: {snap.percent or 0}%")
    return 0


if __name__ == "__main__":
    sys.exit(main())