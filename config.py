# config.py

import os
from typing import Dict, List, Any
from decouple import config
import json
from pathlib import Path
BOT_TOKEN: str = config("TOKEN")
MONGO_URI: str = config("MONGO_URI", default="mongodb://localhost:27017/")
REDIS_URL: str = config("REDIS_URL", default="redis://127.0.0.1:6379/0")


CHAT_ID: int = int(config("CHAT_ID", default="0"))
ELECTRO_TOPIC_ID: int = int(config("ELECTRO_TOPIC_ID", default="0"))
MECHANICAL_TOPIC_ID: int = int(config("MECHANICAL_TOPIC_ID", default="0"))
AKB_TOPIC_ID: int = int(config("AKB_TOPIC_ID", default="0"))



# Парсим списки ID из .env (если они там заданы через запятую)
ADMINS: List[int] = [int(admin_id) for admin_id in config("ADMINS", default="").split(",") if admin_id]
MUSIC_USERS: List[int] = [int(u_id) for u_id in config("MUSIC_USERS", default="").split(",") if u_id]

# гы
ADVANCED_MUSIC_USERS: set[int] = set(MUSIC_USERS) | {168604695, 1003927607, 933028899}


admins_json_str = config("STATIC_ADMINS", default="{}")
try:
    raw_admins = json.loads(admins_json_str)
    # Превращаем ключи (ID) из строк обратно в целые числа (int)
    STATIC_ADMINS: Dict[int, Dict[str, Any]] = {
        int(user_id): data for user_id, data in raw_admins.items()
    }
except json.JSONDecodeError:
    # Защита от дурака: если в .env кривой JSON
    print("❌ Ошибка: Неверный формат STATIC_ADMINS в .env! Убедитесь, что это валидный JSON.")
    STATIC_ADMINS = {}
except ValueError:
    print("❌ Ошибка: ID пользователя в STATIC_ADMINS должен быть числом!")
    STATIC_ADMINS = {}

# Добавляем ID статических админов в общий список ADMINS, чтобы не было расхождений
for admin_id in STATIC_ADMINS.keys():
    if admin_id not in ADMINS:
        ADMINS.append(admin_id)



HF_MODEL_ID: str = config("HF_MODEL_ID", default="fff5/bike-e5-base-custom-bike")

BASE_DIR = Path(__file__).resolve().parent
# Путь к локальной папке (на случай, если не хотим качать из интернета)
LOCAL_MODEL_DIR = BASE_DIR / "bike-e5-base-custom"

