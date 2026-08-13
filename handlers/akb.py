# handlers/akb.py

import logging
from aiogram import Router, F
from aiogram.types import Message, ReplyKeyboardRemove
from aiogram.fsm.context import FSMContext
from aiogram.filters import StateFilter

from states.global_states import RepairForm
from services.smart_search import MASTERS_MAP, df_spares, get_norm_time_for_work, search_spares_substring
from keyboards.reply_kb import get_akb_menu_kb, get_spares_condition_kb, get_cancel_kb
from keyboards.builders import build_dynamic_reply_kb
from utils.ticket_formatter import format_ticket_text
from validators.validators import act_validate, capacity_validate

from buttons import *
from texts import *

logger = logging.getLogger("BOT_APP")
akb_router = Router()


# =====================================================================
#АНКЕТА АКБ 
# =====================================================================

@akb_router.message(RepairForm.act_akb_id, F.text)
async def process_act_akb_id(message: Message, state: FSMContext):
    if not act_validate(message.text): 
        return await message.reply(TEXT_INVALID_ACT_NUMBER)
    
    await state.update_data(act_id=message.text.strip())
    await message.answer(TEXT_ENTER_CAPACITY, reply_markup=get_cancel_kb())
    await state.set_state(RepairForm.get_capacity)

@akb_router.message(RepairForm.get_capacity, F.text)
async def process_capacity(message: Message, state: FSMContext):
    if not capacity_validate(message.text): 
        return await message.reply(TEXT_INVALID_CAPACITY, reply_markup=get_cancel_kb())
        
    await state.update_data(capacity=message.text.strip())
    await message.answer(TEXT_ENTER_AKB_NUMBER, reply_markup=get_cancel_kb())
    await state.set_state(RepairForm.akb_id)

@akb_router.message(RepairForm.akb_id, F.text)
async def process_akb_id(message: Message, state: FSMContext):
    if not act_validate(message.text): 
        return await message.reply(TEXT_INVALID_AKB_NUMBER, reply_markup=get_cancel_kb())
    
    await state.update_data(
        m_or_e="АКБ",
        akb_id=message.text.strip(), works=[], works_count={}, sum_norm_time=0.0,
        spares=[], spares_types=[], order_lines=[], search_history=[], deleted_works=[],
        editing_saved=False # Указываем, что это новый наряд
    )
    await state.set_state(RepairForm.akb_menu)
    
    ticket_ui = format_ticket_text(await state.get_data())
    await message.answer(
        TEXT_AKB_ANKE_COMPLETE.format(ticket_ui=ticket_ui), 
        reply_markup=get_akb_menu_kb(is_editing=False)
    )


# =====================================================================
# Работы
# =====================================================================

@akb_router.message(F.text == BUTTON_ADD_WORK, StateFilter(RepairForm.akb_menu, RepairForm.akb_remont_edit))
async def akb_add_work_start(message: Message, state: FSMContext):
    akb_works = list(MASTERS_MAP.get("АКБ", []))
    
    if not akb_works: 
        return await message.answer(TEXT_NO_AKB_WORKS)
        
    await state.set_state(RepairForm.add_akb_work)
    await message.answer(TEXT_SELECT_AKB_WORK, reply_markup=build_dynamic_reply_kb(akb_works, columns=1, add_cancel=True))

@akb_router.message(RepairForm.add_akb_work, F.text)
async def akb_add_work_finish(message: Message, state: FSMContext):
    text = message.text.strip()
    data = await state.get_data()
    
    is_edit = data.get("editing_saved", False)
    target_menu_state = RepairForm.akb_remont_edit if is_edit else RepairForm.akb_menu

    if text in [BUTTON_CANCEL, BUTTON_LOCAL_CANCEL]:
        await state.set_state(target_menu_state)
        return await message.answer(
            TEXT_CANCELLED_WITH_TICKET.format(ticket_ui=format_ticket_text(data)), 
            reply_markup=get_akb_menu_kb(is_editing=is_edit)
        )

    menu_buttons = [BUTTON_ADD_WORK, BUTTON_ADD_SPARE, BUTTON_DELETE_WORK, BUTTON_DELETE_SPARE, BUTTON_DELETE_TICKET, BUTTON_SAVE_REPAIR]
    if text in menu_buttons:
        await state.set_state(target_menu_state)
        return await message.answer(
            TEXT_EXIT_MODE_WARNING, 
            reply_markup=get_akb_menu_kb(is_editing=is_edit)
        )

    akb_works = list(MASTERS_MAP.get("АКБ", []))
    if text not in akb_works: 
        return await message.answer(TEXT_PRESS_BUTTON_FROM_LIST)

    order_lines = data.get("order_lines", [])
    
    order_lines.append({
        "work_name": text, 
        "norm_time": get_norm_time_for_work(text, "АКБ"), 
        "attached_spares": []
    })
    
    await state.update_data(order_lines=order_lines)
    await state.set_state(target_menu_state)
    
    ticket_ui = format_ticket_text(await state.get_data(), [text])
    await message.answer(
        TEXT_AKB_ADDED_WORK.format(work_name=text, ticket_ui=ticket_ui), 
        reply_markup=get_akb_menu_kb(is_editing=is_edit)
    )


# =====================================================================
#  Запчасти
# =====================================================================

@akb_router.message(F.text == BUTTON_ADD_SPARE, StateFilter(RepairForm.akb_menu, RepairForm.akb_remont_edit))
async def akb_add_spare_start(message: Message, state: FSMContext):
    data = await state.get_data()
    order_lines = data.get("order_lines", [])
    is_edit = data.get("editing_saved", False)
    
    if not order_lines: 
        return await message.answer(TEXT_AKB_NO_WORK_FIRST, reply_markup=get_akb_menu_kb(is_editing=is_edit))

    works_list = [f"{idx}| {line['work_name']}" for idx, line in enumerate(order_lines, 1)]
    await state.set_state(RepairForm.set_akb_work)
    await message.answer(TEXT_AKB_SELECT_WORK_FOR_SPARE, reply_markup=build_dynamic_reply_kb(works_list, add_cancel=True))

@akb_router.message(RepairForm.set_akb_work, F.text)
async def akb_select_work_for_spare(message: Message, state: FSMContext):
    text = message.text.strip()
    data = await state.get_data()
    is_edit = data.get("editing_saved", False)
    target_menu_state = RepairForm.akb_remont_edit if is_edit else RepairForm.akb_menu

    if text in [BUTTON_CANCEL, BUTTON_LOCAL_CANCEL]:
        await state.set_state(target_menu_state)
        return await message.answer(
            TEXT_CANCELLED_WITH_TICKET.format(ticket_ui=format_ticket_text(data)), 
            reply_markup=get_akb_menu_kb(is_editing=is_edit)
        )

    menu_buttons = [BUTTON_ADD_WORK, BUTTON_ADD_SPARE, BUTTON_DELETE_WORK, BUTTON_DELETE_SPARE, BUTTON_DELETE_TICKET, BUTTON_SAVE_REPAIR]
    if text in menu_buttons:
        await state.set_state(target_menu_state)
        return await message.answer(
            TEXT_EXIT_MODE_WARNING, 
            reply_markup=get_akb_menu_kb(is_editing=is_edit)
        )

    try:
        idx = int(text.split("|")[0].strip()) - 1
        if 0 <= idx < len(data.get("order_lines", [])):
            await state.update_data(target_work_idx_for_spare=idx)
            
            akb_spares = df_spares[df_spares["type"].str.lower() == "акб"]["spares"].dropna().unique().tolist()
            if not akb_spares: 
                akb_spares = ["БМС плата", "Зарядное устройство", "Гнездо зарядки"]
                
            await state.set_state(RepairForm.add_akb_spare)
            return await message.answer(
                TEXT_AKB_SPARE_PROMPT, 
                reply_markup=build_dynamic_reply_kb(akb_spares, columns=1, add_cancel=True)
            )
    except ValueError: 
        pass
        
    await message.answer(TEXT_PRESS_BUTTON_FROM_LIST)

@akb_router.message(RepairForm.add_akb_spare, F.text)
async def akb_select_spare(message: Message, state: FSMContext):
    text = message.text.strip()
    data = await state.get_data()
    is_edit = data.get("editing_saved", False)
    target_menu_state = RepairForm.akb_remont_edit if is_edit else RepairForm.akb_menu

    if text in [BUTTON_CANCEL, BUTTON_LOCAL_CANCEL]:
        await state.set_state(target_menu_state)
        return await message.answer(
            TEXT_CANCELLED_WITH_TICKET.format(ticket_ui=format_ticket_text(data)), 
            reply_markup=get_akb_menu_kb(is_editing=is_edit)
        )

    menu_buttons = [BUTTON_ADD_WORK, BUTTON_ADD_SPARE, BUTTON_DELETE_WORK, BUTTON_DELETE_SPARE, BUTTON_DELETE_TICKET, BUTTON_SAVE_REPAIR]
    if text in menu_buttons:
        await state.set_state(target_menu_state)
        return await message.answer(
            TEXT_EXIT_MODE_WARNING, 
            reply_markup=get_akb_menu_kb(is_editing=is_edit)
        )

    akb_spares = df_spares[df_spares["type"].str.lower() == "акб"]["spares"].dropna().unique().tolist()

    if text in akb_spares or not akb_spares:
        await state.update_data(pending_spare_name=text)
        await state.set_state(RepairForm.getting_akb_spare)
        return await message.answer(TEXT_AKB_SPARE_ASK_CONDITION.format(spare_name=text), reply_markup=get_spares_condition_kb())

    matches = search_spares_substring(text, "АКБ")
    if not matches:
        return await message.answer(TEXT_AKB_SPARE_NOT_FOUND.format(text=text))
        
    if len(matches) == 1 and matches[0].lower() == text.lower():
        await state.update_data(pending_spare_name=matches[0])
        await state.set_state(RepairForm.getting_akb_spare)
        return await message.answer(TEXT_AKB_SPARE_ASK_CONDITION.format(spare_name=matches[0]), reply_markup=get_spares_condition_kb())

    await message.answer(TEXT_AKB_SPARE_MULTIPLE, reply_markup=build_dynamic_reply_kb(matches, columns=1, add_cancel=True))

@akb_router.message(RepairForm.getting_akb_spare, F.text)
async def akb_finish_spare(message: Message, state: FSMContext):
    text = message.text.strip()
    data = await state.get_data()
    is_edit = data.get("editing_saved", False)
    target_menu_state = RepairForm.akb_remont_edit if is_edit else RepairForm.akb_menu

    if text in [BUTTON_CANCEL, BUTTON_LOCAL_CANCEL]:
        await state.set_state(target_menu_state)
        return await message.answer(
            TEXT_CANCELLED_WITH_TICKET.format(ticket_ui=format_ticket_text(data)), 
            reply_markup=get_akb_menu_kb(is_editing=is_edit)
        )
        
    if text not in [BUTTON_SPARE_NEW, BUTTON_SPARE_USED]: 
        return await message.answer(TEXT_SELECT_NEW_OR_USED.format(new=BUTTON_SPARE_NEW, used=BUTTON_SPARE_USED))

    final_name = f"{data.get('pending_spare_name', 'Деталь')} (б/у)" if "Б/У" in text else data.get("pending_spare_name", "Деталь")
    order_lines = data.get("order_lines", [])
    idx = data.get("target_work_idx_for_spare", 0)
    
    if 0 <= idx < len(order_lines): 
        order_lines[idx]["attached_spares"].append(final_name)
        
    await state.update_data(order_lines=order_lines)
    await state.set_state(target_menu_state)
    
    ticket_ui = format_ticket_text(await state.get_data())
    await message.answer(
        TEXT_AKB_SPARE_ADDED.format(spare_name=final_name, ticket_ui=ticket_ui), 
        reply_markup=get_akb_menu_kb(is_editing=is_edit)
    )