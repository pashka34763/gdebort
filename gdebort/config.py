"""Настройки ГдеБорт: ключи API читаются из файла .env."""

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

AIRLABS_API_KEY = os.getenv("AIRLABS_API_KEY", "")
YANDEX_RASP_API_KEY = os.getenv("YANDEX_RASP_API_KEY", "")
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")

HTTP_TIMEOUT = 15