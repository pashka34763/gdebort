"""Статус рейса из терминала.

Запуск из корня проекта:
    python -m scripts.check_flight FV6809
    python -m scripts.check_flight FV6809 --raw
"""

import argparse
import json
import sys

from gdebort.airlabs import AirLabsError, fetch_flight, fetch_raw
from gdebort.events import describe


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

    print(describe(snap))
    return 0


if __name__ == "__main__":
    sys.exit(main())