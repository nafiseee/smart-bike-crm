from typing import List, Dict, Any
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from buttons import *

# инлайн клава последних ремонтов по кнопке отредактировать ремонт
def get_archive_repairs_kb(repairs: List[Dict[str, Any]], current_user_id: int, role: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for r in repairs:
        gid = r.get("global_id", "Б/Н")
        ord_short = gid.lower().replace("ord-100", "ord").replace("ord-", "ord")

        model = r.get("b_model")
        if not model:
            model = "АКБ" if "акб" in str(r.get("work_type", "")).lower() or r.get("akb_id") else "а"
        
        b_num = r.get("b_id") or r.get("akb_id") or "Б/Н"

        # еьашу стикерочки для понимания
        sticker = ""
        if role not in ["admin", "god"]:
            if r.get("user_id") == current_user_id:
                # Если это черновик, ставим песочные часы, иначе обычный зеленый
                if r.get("status") == "in_progress":
                    sticker = "⏳ "
                else:
                    sticker = "🟢 " 
            else:
                sticker = "🔒 "
        else:
            if r.get("status") == "in_progress":
                sticker = "⏳ "

        btn_text = f"{sticker} | {model} | №{b_num} | {ord_short}".strip()
        builder.row(InlineKeyboardButton(text=btn_text[:60], callback_data=f"ed_ord_{gid}"))

    builder.row(InlineKeyboardButton(text=BUTTON_MANUAL_SEARCH, callback_data="manual_ord_search"))
    return builder.as_markup()

# реализовать выбор разных периодов
def get_export_period_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text=BUTTON_EXPORT_7_DAYS, callback_data="exp_txt_7"))
    builder.row(InlineKeyboardButton(text=BUTTON_EXPORT_14_DAYS, callback_data="exp_txt_14"))
    builder.row(InlineKeyboardButton(text=BUTTON_EXPORT_30_DAYS, callback_data="exp_txt_30"))
    return builder.as_markup()


def get_delete_confirm_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text=BUTTON_CONFIRM_DELETE, callback_data="confirm_del_ticket"))
    builder.row(InlineKeyboardButton(text=BUTTON_ABORT_DELETE, callback_data="abort_del_ticket"))
    return builder.as_markup()


def get_fire_mechanics_kb(mechanics_list: List[Dict[str, Any]]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for m in mechanics_list:
        btn_text = BUTTON_FIRE_ITEM.format(name=m['name'], branch=m['branch'])
        builder.row(InlineKeyboardButton(text=btn_text, callback_data=f"fire_id_{m['telegram_id']}"))

    builder.row(InlineKeyboardButton(text=BUTTON_FIRE_ABORT, callback_data="fire_abort"))
    return builder.as_markup()

# выбор вида запчасти. реализовать 2х запчасти
def get_ml_spares_checklist_kb(spares_list: List[str], selected_spares: List[str] = None) -> InlineKeyboardMarkup:
    if selected_spares is None:
        selected_spares = []

    builder = InlineKeyboardBuilder()

    for idx, base_spare in enumerate(spares_list):
        used_variant = f"{base_spare} (б/у)"

        if base_spare in selected_spares:
            display_text = BUTTON_ML_SPARE_NEW.format(spare=base_spare)
        elif used_variant in selected_spares:
            display_text = BUTTON_ML_SPARE_USED.format(spare=base_spare)
        else:
            display_text = BUTTON_ML_SPARE_EMPTY.format(spare=base_spare)

        builder.row(InlineKeyboardButton(text=display_text, callback_data=f"ml_tgl_{idx}"))

    builder.row(InlineKeyboardButton(text=BUTTON_ML_DONE, callback_data="ml_spares_done"))
    return builder.as_markup()


# =====================================================================
#инлайн выборка работ
# =====================================================================

def get_inline_multiple_choice_kb(works: List[str], selected_indices: List[int] = None) -> InlineKeyboardMarkup:
    if selected_indices is None:
        selected_indices = list(range(len(works)))

    builder = InlineKeyboardBuilder()
    for idx, w in enumerate(works):
        icon = "✅ " if idx in selected_indices else "⬜ "
        builder.row(InlineKeyboardButton(text=f"{icon}{w}", callback_data=f"work_tgl_{idx}"))
    
    builder.row(InlineKeyboardButton(
        text=BUTTON_CONFIRM_MULTI_WORKS.format(count=len(selected_indices)), 
        callback_data="work_confirm_multi"
    ))
    
    builder.row(InlineKeyboardButton(text=BUTTON_LOCAL_CANCEL, callback_data="work_local_cancel"))
    return builder.as_markup()

# удаляю работы кнопками
def get_inline_delete_works_kb(order_lines: List[Dict[str, Any]]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for idx, line in enumerate(order_lines):
        short_name = str(line['work_name'])[:55]
        builder.row(InlineKeyboardButton(text=BUTTON_DELETE_WORK_ITEM.format(short_name=short_name), callback_data=f"work_del_{idx}"))
    
    builder.row(InlineKeyboardButton(text=BUTTON_BACK_TO_MENU_INLINE, callback_data="work_local_cancel"))
    return builder.as_markup()