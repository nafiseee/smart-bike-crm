# validators/validators.py

import re
from utils.bike_models import get_all_models
def name_validate(text: str) -> bool:
    """Проверяет, что имя введено в формате 'Фамилия Имя' с заглавных букв."""
    pattern = r'^[А-ЯЁ][а-яё]+ [А-ЯЁ][а-яё]+$'
    return bool(re.match(pattern, text))

def phone_validate(text: str) -> bool:
    """Проверяет корректность российского номера телефона (+7/8...)."""
    pattern = r'^(\+7|8)\d{10}$'
    return bool(re.match(pattern, text))

def act_validate(text: str) -> bool:
    """Проверяет номер акта (только цифры или статус отсутствия)."""
    pattern = r'[0-9]+$'
    return bool(re.match(pattern, text)) or text == 'Акт отсутствует'

def capacity_validate(text: str) -> bool:
    """Проверяет ввод емкости аккумулятора (целое или дробное число)."""
    pattern = r'^[0-9]*\.?[0-9]+$'
    return bool(re.match(pattern, text))

def model_validate(text: str) -> bool:
    """Проверяет, что модель велосипеда входит в актуальный JSON-список."""
    return text in get_all_models()

def id_validate(text: str) -> bool:
    """Проверяет номер велосипеда (не должен начинаться с нуля)."""
    return act_validate(text) and not text.startswith('0')

def iot_validate(text: str) -> bool:
    """Проверяет номер IoT-модуля."""
    return act_validate(text)

def bycycle_type_validate(text: str) -> bool:
    """Пропускает, если в тексте есть корни наших типов или символы кнопок."""
    return any(word in text for word in ["Механик", "Электро", "🔩", "⚡"])

def akb_id_validate(text: str) -> bool:
    """Проверяет номер аккумулятора."""
    return act_validate(text)