# keyboards/builders.py

from typing import List
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from aiogram.utils.keyboard import ReplyKeyboardBuilder
from buttons import *
from utils.bike_models import get_models_by_type
#сборщик клавиатуры
def build_dynamic_reply_kb(
    items: List[str], 
    add_cancel: bool = True, 
    columns: int = 1,
    placeholder: str = BUTTON_PLACEHOLDER_DYNAMIC
) -> ReplyKeyboardMarkup:
    builder = ReplyKeyboardBuilder()

    for item in items:
        builder.add(KeyboardButton(text=str(item)))

    builder.adjust(columns)

    if add_cancel:
        builder.row(KeyboardButton(text=BUTTON_CANCEL))

    return builder.as_markup(
        resize_keyboard=True, 
        one_time_keyboard=True, 
        input_field_placeholder=placeholder
    )

#возравщение моделей великов из 
def get_bike_models_kb(bike_type: str) -> ReplyKeyboardMarkup:
    models = get_models_by_type(bike_type)
    return build_dynamic_reply_kb(models, add_cancel=True, columns=2)