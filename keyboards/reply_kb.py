from typing import Optional
from aiogram.types import KeyboardButton, ReplyKeyboardMarkup
from aiogram.utils.keyboard import ReplyKeyboardBuilder
from buttons import *

# меню разделенное по ролям
def get_main_menu_kb(user_id: int, role: str = "mechanic") -> ReplyKeyboardMarkup:

    builder = ReplyKeyboardBuilder()
    if role == "god":
        builder.row(KeyboardButton(text=BUTTON_STATISTICS))
        builder.row(KeyboardButton(text=BUTTON_DATABASES_MENU))

    elif role == "admin":
        builder.row(
            KeyboardButton(text=BUTTON_STATISTICS),
            KeyboardButton(text=BUTTON_STAFF_MENU)
        )
        builder.row(
            KeyboardButton(text=BUTTON_EDIT_SAVED_REPAIR)
        )

    else:  # Обычный мастер
        builder.row(
            KeyboardButton(text=BUTTON_CLIENT_REPAIR),
            KeyboardButton(text=BUTTON_TECH_SERVICE)
        )
        builder.row(
            KeyboardButton(text=BUTTON_BATTERY),
            KeyboardButton(text=BUTTON_NORM_HOURS_USER)
        )
        builder.row(KeyboardButton(text=BUTTON_EDIT_SAVED_REPAIR))

    return builder.as_markup(
        resize_keyboard=True,
        input_field_placeholder=BUTTON_PLACEHOLDER_TERMINAL
    )

# кнопочки ремонта вв главном меню ремонта
def get_works_edit_kb(is_editing: bool = False) -> ReplyKeyboardMarkup:
    builder = ReplyKeyboardBuilder()
    
    builder.row(
        KeyboardButton(text=BUTTON_ADD_WORK),
        KeyboardButton(text=BUTTON_DELETE_WORK)
    )
    builder.row(
        KeyboardButton(text=BUTTON_ADD_SPARE),
        KeyboardButton(text=BUTTON_DELETE_SPARE)
    )

    if is_editing:
        builder.row(
            KeyboardButton(text=BUTTON_SAVE_DRAFT),
            KeyboardButton(text=BUTTON_SAVE_REPAIR)
        )
        builder.row(KeyboardButton(text=BUTTON_DELETE_TICKET))
    else:
        builder.row(
            KeyboardButton(text=BUTTON_SAVE_DRAFT),
            KeyboardButton(text=BUTTON_SAVE_REPAIR)
        )

    builder.row(KeyboardButton(text=BUTTON_CANCEL_REPAIR))
    return builder.as_markup(resize_keyboard=True)


def get_cancel_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=BUTTON_CANCEL)]],
        resize_keyboard=True
    )


def get_bike_types_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=BUTTON_BIKE_TYPE_MECH)],
            [KeyboardButton(text=BUTTON_BIKE_TYPE_ELECTRO)]
        ],
        resize_keyboard=True,
        one_time_keyboard=True
    )


def get_act_zero_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=BUTTON_ACT_ABSENT)]],
        resize_keyboard=True,
        one_time_keyboard=True
    )


def get_akb_menu_kb(is_editing: bool = False) -> ReplyKeyboardMarkup:

    builder = ReplyKeyboardBuilder()
    builder.row(
        KeyboardButton(text=BUTTON_ADD_WORK),
        KeyboardButton(text=BUTTON_ADD_SPARE)
    )

    if is_editing:
        builder.row(
            KeyboardButton(text=BUTTON_SAVE_REPAIR),
            KeyboardButton(text=BUTTON_DELETE_TICKET)
        )
    else:
        builder.row(KeyboardButton(text=BUTTON_SAVE_REPAIR))
        
    builder.row(KeyboardButton(text=BUTTON_CANCEL_REPAIR))
    return builder.as_markup(resize_keyboard=True)

def get_spares_condition_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=BUTTON_SPARE_NEW), KeyboardButton(text=BUTTON_SPARE_USED)],
            [KeyboardButton(text=BUTTON_CANCEL)]
        ],
        resize_keyboard=True
    )


def statistics_menu_kb(role: str) -> ReplyKeyboardMarkup:
    builder = ReplyKeyboardBuilder()
    
    builder.row(
        KeyboardButton(text=BUTTON_EXPORT_EXCEL),
        KeyboardButton(text=BUTTON_EXPORT_TEXT)
    )
    
    # График филиалов оставляем только для Создателя (режим бога)
    if role == "god":
        builder.row(KeyboardButton(text=BUTTON_GRAPH_BRANCHES))
        
    builder.row(KeyboardButton(text=BUTTON_BACK_MAIN))
    
    return builder.as_markup(
        resize_keyboard=True,
        input_field_placeholder="Выгрузки баз данных:"
    )


def databases_menu_kb() -> ReplyKeyboardMarkup:
    builder = ReplyKeyboardBuilder()
    builder.row(
        KeyboardButton(text=BUTTON_EXPORT_JSON),
        KeyboardButton(text=BUTTON_EXPORT_EXCEL)
    )
    builder.row(KeyboardButton(text=BUTTON_BACK_MAIN))
    return builder.as_markup(
        resize_keyboard=True,
        input_field_placeholder=BUTTON_PLACEHOLDER_DATABASES
    )


def staff_menu_kb() -> ReplyKeyboardMarkup:
    builder = ReplyKeyboardBuilder()
    builder.row(
        KeyboardButton(text=BUTTON_HIRE_MECHANIC),
        KeyboardButton(text=BUTTON_FIRE_MECHANIC)
    )
    builder.row(KeyboardButton(text=BUTTON_BACK_MAIN))
    return builder.as_markup(
        resize_keyboard=True,
        input_field_placeholder=BUTTON_PLACEHOLDER_STAFF
    )