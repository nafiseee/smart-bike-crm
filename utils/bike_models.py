# utils/bike_models.py

import json
import os
import logging

logger = logging.getLogger("BOT_APP")

def load_models() -> dict:
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    path = os.path.join(base_dir, "bike_models.json")
    
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
                logger.info(f"[JSON] Успешно загружены модели: {list(data.keys())} (всего {sum(len(v) for v in data.values())} шт.)")
                return data
        except Exception as e:
            logger.info(f"[JSON ERROR] Ошибка чтения bike_models.json: {e}")
    else:
        logger.info(f"[JSON ERROR] Файл не найден по пути: {path}")
    
    logger.info("[JSON FALLBACK] Включаем резервный список моделей из памяти!")
    return {
        "Механика": [
            "Forward 27.5", "Forward 29", "Kruti 27.5", "Kruti 29"
        ],
        "Электро": [
            "Шаркусь монстр 15", "Шаркусь монстр 20", "Мингто монстр 20", 
            "Монстр про", "Крути 15", "Желтый", "Лонг"
        ]
    }

MODELS_DB = load_models()

def get_models_by_type(bike_type: str) -> list:
    if not bike_type:
        return []
    clean_key = str(bike_type).replace("⚡", "").replace("🔩", "").strip()

    for key, models in MODELS_DB.items():
        if key.lower() == clean_key.lower():
            return models
            
    return []

def get_all_models() -> list:
    all_models = []
    for models_list in MODELS_DB.values():
        all_models.extend(models_list)
    return all_models