import json
import os
import logging
from decouple import config

logger = logging.getLogger("BOT_APP")

USE_SMART_KPI = config("USE_SMART_KPI", default=False, cast=bool)

DB_PATH = os.path.join(os.path.dirname(__file__), "work_operations.json")
try:
    with open(DB_PATH, "r", encoding="utf-8") as f:
        OPERATIONS_DB = json.load(f)
except Exception as e:
    logger.error(f"[SMART KPI] Ошибка загрузки work_operations.json: {e}")
    OPERATIONS_DB = {}

def get_smart_kpi_total(order_lines: list) -> dict:
    raw_total = sum(float(l.get("norm_time", 0.0)) for l in order_lines)
    
    if not USE_SMART_KPI or not OPERATIONS_DB:
        return {"total": round(raw_total, 2), "savings": 0.0}

    unique_operations = {}
    untracked_total = 0.0
    
    logger.debug("=== [SMART KPI] СТАРТ РАСЧЕТА КОРЗИНЫ ===")
    
    for line in order_lines:
        work = line.get("work_name")
        raw_time = float(line.get("norm_time", 0.0))
        
        if work not in OPERATIONS_DB:
            logger.debug(f"⚠️ Работа '{work}' не декомпозирована! Считаем в лоб: {raw_time}ч")
            untracked_total += raw_time
            continue
            
        work_ops = OPERATIONS_DB[work]
        logger.debug(f"📥 Анализируем: '{work}' (Сырые часы: {raw_time})")
        
        for op in work_ops:
            op_name = op["name"]
            op_hours = float(op["hours"])
            
            if op_name in unique_operations:
                if op_hours > unique_operations[op_name]:
                    logger.debug(f"   🔄 Повышение времени для '{op_name}': {unique_operations[op_name]} -> {op_hours}")
                    unique_operations[op_name] = op_hours
                else:
                    logger.debug(f"   ✂️ Схлопнут дубль: '{op_name}' на {op_hours}ч (в корзине уже есть {unique_operations[op_name]}ч)")
            else:
                logger.debug(f"   ➕ Добавлен этап: '{op_name}' на {op_hours}ч")
                unique_operations[op_name] = op_hours
                
    smart_total = round(sum(unique_operations.values()) + untracked_total, 2)
    savings = round(raw_total - smart_total, 2)
    
    logger.info(f"📊 [SMART KPI ИТОГ] Старое: {raw_total}ч | Новое: {smart_total}ч | Сэкономлено: {savings}ч")
    logger.debug("=== [SMART KPI] КОНЕЦ РАСЧЕТА ===")
    
    return {"total": smart_total, "savings": savings}