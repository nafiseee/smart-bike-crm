# create_bot.py

import os
import sys
import logging
from logging.handlers import RotatingFileHandler
from datetime import timedelta

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.redis import RedisStorage
from apscheduler.schedulers.asyncio import AsyncIOScheduler

import config

# =====================================================================
# 📝 НАСТРОЙКА ЕДИНОГО ЛОГГЕРА (С ротацией файлов)
# =====================================================================
log_path = os.path.abspath("bot_debug.log")

logger = logging.getLogger("BOT_APP")
logger.setLevel(logging.DEBUG)

formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")

# Хендлер для файла (максимум 10 МБ, храним 5 бэкапов)
file_handler = RotatingFileHandler(
    log_path, maxBytes=10 * 1024 * 1024, backupCount=5, encoding="utf-8"
)
file_handler.setFormatter(formatter)
logger.addHandler(file_handler)

# Хендлер для вывода в консоль
console_handler = logging.StreamHandler(sys.stdout)
console_handler.setFormatter(formatter)
logger.addHandler(console_handler)

logger.info(f"--- ЛОГГЕР ЗАПУЩЕН. ЗАПИСЬ В ФАЙЛ: {log_path} ---")
file_handler.flush()


def flush_all_logs():
    """Принудительно сбрасывает буфер всех хендлеров на диск."""
    for handler in logger.handlers:
        handler.flush()


# =====================================================================
# 🤖 ИНИЦИАЛИЗАЦИЯ БОТА, ХРАНИЛИЩА И ДИСПЕТЧЕРА
# =====================================================================
bot = Bot(
    token=config.BOT_TOKEN,
    default=DefaultBotProperties(parse_mode=ParseMode.HTML)
)

# Настройка Redis для хранения FSM-состояний с временем жизни 72 часа
storage = RedisStorage.from_url(
    config.REDIS_URL,
    state_ttl=timedelta(hours=72),
    data_ttl=timedelta(72)
)

dp = Dispatcher(storage=storage)

# Планировщик фоновых задач
scheduler = AsyncIOScheduler()