# handlers/works.py

import logging
from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.filters import StateFilter

from states.global_states import RepairForm
from services.smart_search import search_works_bm25, get_norm_time_for_work, get_ml_hints_for_work
from services.voice_service import transcribe_voice_message
from services.db_logic import db
from keyboards.reply_kb import get_works_edit_kb
from keyboards.inline_kb import (
    get_delete_confirm_kb, 
    get_inline_multiple_choice_kb, 
    get_inline_delete_works_kb
)
from handlers.spares import run_spares_wizard_step
from utils.ticket_formatter import format_ticket_text

from buttons import *
from texts import *

logger = logging.getLogger("BOT_APP")
works_router = Router()


# =====================================================================
# текстовый поиск умный
# =====================================================================

@works_router.message(F.text == BUTTON_ADD_WORK, StateFilter(
        RepairForm.next_menu, RepairForm.remont_edit, RepairForm.saved_remont_edit
    ),)
async def start_manual_add_work(message: Message, state: FSMContext):
    await state.set_state(RepairForm.smart_work_flow)
    data = await state.get_data()
    await message.answer(
        TEXT_SMART_SEARCH_INTRO,
        reply_markup=get_works_edit_kb(is_editing=data.get("editing_saved", False))
    )

@works_router.message(RepairForm.smart_work_flow,F.text)
async def process_smart_work_search(message: Message, state: FSMContext):
    text = message.text.strip()
    data = await state.get_data()
    is_edit = data.get("editing_saved", False)
    
    if text == BUTTON_CANCEL:
        await state.set_state(RepairForm.next_menu)
        ticket_ui = format_ticket_text(data)
        return await message.answer(f"Отменено.\n\n{ticket_ui}", reply_markup=get_works_edit_kb(is_editing=is_edit))

    if text == BUTTON_ADD_WORK:
        return await message.answer(
            TEXT_WORKS_ALREADY_LISTENING
        )

    menu_buttons = [BUTTON_DELETE_WORK, BUTTON_ADD_SPARE, BUTTON_DELETE_SPARE, BUTTON_DELETE_TICKET]
    if text in menu_buttons:
        await state.set_state(RepairForm.next_menu)
        return await message.answer(
            TEXT_WORKS_MODE_EXIT_WARNING, 
            reply_markup=get_works_edit_kb(is_editing=is_edit)
        )

    bike_type = data.get("m_or_e", "Электро")
    matched_works = search_works_bm25(text, bike_type)

    if not matched_works:
        return await message.answer(
            TEXT_NO_WORKS_FOUND.format(text=text), 
            reply_markup=get_works_edit_kb(is_editing=is_edit)
        )
    #логируемся для дальнейшнго дата саенс гыыы
    history = data.get("search_history", [])
    history.append({"raw_query": text, "bm25_predicted": matched_works})
    await state.update_data(search_history=history)

    if len(matched_works) == 1:
        await _add_works_to_ticket_and_continue(message, state, matched_works)
    else:
        initial_indices = list(range(len(matched_works)))
        await state.update_data(pending_matched_works=matched_works, selected_work_indices=initial_indices)
        await state.set_state(RepairForm.find_work)
        await message.answer(
            "🔎 <b>Найдено несколько вариантов.</b>\nСними галочки с лишних позиций и нажми кнопку подтверждения:",
            reply_markup=get_inline_multiple_choice_kb(matched_works, initial_indices)
        )

# галочки в калбек кнопках предложенных работ
@works_router.callback_query(RepairForm.find_work, F.data.startswith("work_tgl_"))
async def callback_toggle_work_selection(call: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    matched_works = data.get("pending_matched_works", [])
    selected_indices = data.get("selected_work_indices", [])
    
    try:
        idx = int(call.data.split("_")[2])
        
        if idx in selected_indices:
            selected_indices.remove(idx) 
        else:
            selected_indices.append(idx)
            
        await state.update_data(selected_work_indices=selected_indices)
        await call.message.edit_reply_markup(
            reply_markup=get_inline_multiple_choice_kb(matched_works, selected_indices)
        )
    except (IndexError, ValueError, Exception) as e:
        logger.error(f"❌ Ошибка интерактивного тумблера: {e}")
        await call.answer(TEXT_WORKS_CHECKLIST_ERROR, show_alert=True)
    await call.answer()

# сохран выбранных работ
@works_router.callback_query(RepairForm.find_work, F.data == "work_confirm_multi")
async def callback_confirm_multi_works(call: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    matched_works = data.get("pending_matched_works", [])
    selected_indices = data.get("selected_work_indices", [])
    works_to_add = [matched_works[i] for i in selected_indices if i < len(matched_works)]
    
    if not works_to_add:
        return await call.answer(TEXT_WORKS_EMPTY_SELECTION, show_alert=True)
        
    await call.message.delete()
    await _add_works_to_ticket_and_continue(call.message, state, works_to_add)
    await call.answer()


# =====================================================================
# вся голосовая магия гы
# =====================================================================

@works_router.message(F.voice, StateFilter("*"))
async def process_voice_ticket(message: Message, state: FSMContext, bot: Bot):
    current_state = await state.get_state()
    allowed_states = [
        RepairForm.next_menu.state, RepairForm.akb_menu.state, RepairForm.remont_edit.state,
        RepairForm.saved_remont_edit.state, RepairForm.akb_remont_edit.state, RepairForm.deleting_work.state,
        RepairForm.smart_work_flow.state 
    ]

    if current_state not in allowed_states:
        await state.set_state(RepairForm.next_menu)
        data = await state.get_data()
        is_edit = data.get("editing_saved", False)
        return await message.reply(
            "⚠️ Голосовой ввод переключил вас в главное меню наряда. Продиктуйте работу еще раз!",
            reply_markup=get_works_edit_kb(is_editing=is_edit)
        )

    if message.voice.duration > 60:
        data = await state.get_data()
        is_edit = data.get("editing_saved", False)
        return await message.reply(
            "⚠️ Голосовое слишком длинное (максимум 60 сек). Пожалуйста, скажите короче!",
            reply_markup=get_works_edit_kb(is_editing=is_edit)
        )

    status_msg = await message.reply(TEXT_VOICE_LISTENING)
    await bot.send_chat_action(message.chat.id, "typing")
    
    try:
        recognized_text = await transcribe_voice_message(bot, message.voice)
        if not recognized_text:
            return await status_msg.edit_text(TEXT_VOICE_RECOGNITION_FAILED)

        data = await state.get_data()
        
        if current_state in [RepairForm.akb_menu.state, RepairForm.akb_remont_edit.state]:
            bike_type = "АКБ"
        else:
            bike_type = data.get("m_or_e", "Электро")
            
        crm_basket = search_works_bm25(recognized_text, bike_type)
        
        if not crm_basket:
            return await status_msg.edit_text(TEXT_VOICE_RECOGNIZED_NO_WORKS.format(recognized_text=recognized_text))

        # =========================================================
        # опять логируемся йо
        # =========================================================
        history = data.get("search_history", [])
        history.append({
            "raw_query": f"[ГОЛОС] {recognized_text}", 
            "bm25_predicted": crm_basket
        })
        await state.update_data(search_history=history)
        # =========================================================

        order_lines = data.get("order_lines", [])

        if current_state != RepairForm.deleting_work.state:
            await status_msg.delete()
            await message.answer(f"🗣 <i>«{recognized_text}»</i>")
            
            if len(crm_basket) == 1:
                await _add_works_to_ticket_and_continue(message, state, crm_basket)
            else:
                initial_indices = list(range(len(crm_basket)))
                await state.update_data(pending_matched_works=crm_basket, selected_work_indices=initial_indices)
                await state.set_state(RepairForm.find_work)
                await message.answer(
                    "🔎 <b>Голосом распознано несколько работ.</b>\nСними галочки с лишних позиций и нажми кнопку подтверждения:",
                    reply_markup=get_inline_multiple_choice_kb(crm_basket, initial_indices)
                )
        else:
            # Голосовое удаление
            deleted = []
            deleted_works_ml = data.get("deleted_works", [])
            
            for target in crm_basket:
                idx = next((i for i, line in enumerate(order_lines) if line["work_name"] == target), None)
                if idx is not None:
                    removed = order_lines.pop(idx)
                    deleted.append(removed["work_name"])
                    if removed["work_name"] not in deleted_works_ml:
                        deleted_works_ml.append(removed["work_name"])

            await state.update_data(order_lines=order_lines, deleted_works=deleted_works_ml)
            await status_msg.delete()
            
            fresh_data = await state.get_data()
            ticket_ui = format_ticket_text(fresh_data)
            
            await message.answer(
                TEXT_VOICE_DELETED.format(
                    recognized_text=recognized_text,
                    deleted_list=', '.join(deleted) if deleted else "Ничего не найдено для удаления",
                    ticket_ui=ticket_ui
                ),
                reply_markup=get_works_edit_kb(is_editing=fresh_data.get("editing_saved", False))
            )
            await state.set_state(RepairForm.next_menu)

    except Exception as e:
        logger.error(f"❌ Ошибка голосового ввода: {e}", exc_info=True)
        try:
            await status_msg.edit_text(TEXT_VOICE_ERROR)
        except Exception:
            await message.answer(f"❌ Ошибка обработки: {e}\n{TEXT_VOICE_ERROR}")

# =====================================================================
# удаление работы кнопочками
# =====================================================================

@works_router.message(F.text == BUTTON_DELETE_WORK, StateFilter(
        RepairForm.next_menu,
        RepairForm.akb_menu,
        RepairForm.remont_edit,
        RepairForm.akb_remont_edit,
    ),)
async def start_manual_delete_work(message: Message, state: FSMContext):
    data = await state.get_data()
    order_lines = data.get("order_lines", [])
    is_edit = data.get("editing_saved", False)

    if not order_lines:
        return await message.answer(
            TEXT_NO_WORKS_TO_DELETE.format(ticket_ui=format_ticket_text(data)),
            reply_markup=get_works_edit_kb(is_editing=is_edit)
        )

    await state.set_state(RepairForm.deleting_work)
    await message.answer(
        TEXT_WHAT_TO_DELETE, 
        reply_markup=get_inline_delete_works_kb(order_lines)
    )

@works_router.callback_query(RepairForm.deleting_work, F.data.startswith("work_del_"))
async def callback_execute_work_deletion(call: CallbackQuery, state: FSMContext):
    try:
        idx = int(call.data.split("_")[2])
        data = await state.get_data()
        order_lines = data.get("order_lines", [])
        
        if 0 <= idx < len(order_lines):
            removed = order_lines.pop(idx)
            
            deleted_works_ml = data.get("deleted_works", [])
            if removed["work_name"] not in deleted_works_ml:
                deleted_works_ml.append(removed["work_name"])
                
            await state.update_data(order_lines=order_lines, deleted_works=deleted_works_ml)
            
            fresh_data = await state.get_data()
            is_edit = fresh_data.get("editing_saved", False)
            
            await call.message.delete()
            await call.message.answer(
                TEXT_WORK_DELETED.format(
                    work_name=removed['work_name'],
                    ticket_ui=format_ticket_text(fresh_data)
                ),
                reply_markup=get_works_edit_kb(is_editing=is_edit)
            )
            await state.set_state(RepairForm.next_menu)
        else:
            await call.answer(TEXT_WORKS_ALREADY_DELETED, show_alert=True)
    except (IndexError, ValueError):
        await call.answer(TEXT_WORKS_DELETE_ERROR, show_alert=True)
    await call.answer()




@works_router.callback_query(F.data == "work_local_cancel", StateFilter(RepairForm.find_work, RepairForm.deleting_work))
async def callback_soft_local_cancel(call: CallbackQuery, state: FSMContext):
    await state.set_state(RepairForm.next_menu)
    data = await state.get_data()
    ticket_ui = format_ticket_text(data)
    is_edit = data.get("editing_saved", False)
    
    await call.message.delete()
    await call.message.answer(
        TEXT_ACTION_CANCELLED.format(ticket_ui=ticket_ui), 
        reply_markup=get_works_edit_kb(is_editing=is_edit)
    )
    await call.answer()


# =====================================================================
# удаление ремонта
# =====================================================================

@works_router.message(F.text == BUTTON_DELETE_TICKET, StateFilter("*"))
async def ask_delete_ticket_confirmation(message: Message, state: FSMContext):
    data = await state.get_data()
    ticket_id = data.get("global_id", "Без номера")
    
    await message.answer(
        TEXT_CONFIRM_DELETE_TICKET.format(ticket_id=ticket_id),
        reply_markup=get_delete_confirm_kb()
    )

@works_router.callback_query(F.data == "confirm_del_ticket", StateFilter("*"))
async def execute_ticket_deletion(call: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    ticket_id = data.get("global_id", "UNKNOWN")
    
    await db.delete_repair(data)
    
    await call.message.delete()
    await call.message.answer(TEXT_TICKET_DELETED.format(ticket_id=ticket_id))
    await call.answer()
    
    from handlers.common import hybrid_gatekeeper
    await hybrid_gatekeeper(call, state)

@works_router.callback_query(F.data == "abort_del_ticket", StateFilter("*"))
async def abort_ticket_deletion(call: CallbackQuery):
    await call.message.delete()
    await call.answer(TEXT_DELETE_ABORTED)


# =====================================================================
# ВСПОМОГАТЕЛЬНЫЕ МЕТОДЫ (Внутренний движок)
# =====================================================================

async def _add_works_to_ticket_and_continue(message: Message, state: FSMContext, works_to_add: list):
    data = await state.get_data()
    order_lines = data.get("order_lines", [])
    bike_type = data.get("m_or_e", "Электро")
    start_idx = len(order_lines)

    added_in_this_batch = set()

    for work_name in works_to_add:
        norma = get_norm_time_for_work(work_name, bike_type)
        order_lines.append({"work_name": work_name, "norm_time": norma, "attached_spares": []})
        added_in_this_batch.add(work_name)

    wizard_queue = [idx for idx in range(start_idx, len(order_lines)) if get_ml_hints_for_work(order_lines[idx]["work_name"], bike_type)]

    await state.update_data(order_lines=order_lines)
    fresh_data = await state.get_data()
    ticket_ui = format_ticket_text(fresh_data, highlight_works=list(added_in_this_batch))

    if wizard_queue:
        await state.update_data(wizard_queue=wizard_queue, wizard_step=0)
        await state.set_state(RepairForm.ml_wizard_process)
        intro_text = TEXT_ADDED_WORKS_WITH_WIZARD.format(
            works_list=', '.join(added_in_this_batch)
        )
        from aiogram.types import ReplyKeyboardRemove
        await message.answer(intro_text, reply_markup=ReplyKeyboardRemove())
        await run_spares_wizard_step(message, state, message.bot)
    else:
        await state.set_state(RepairForm.next_menu)
        is_edit = fresh_data.get("editing_saved", False)
        await state.set_state(
            RepairForm.remont_edit if is_edit else RepairForm.next_menu
        )

        await message.answer(
            TEXT_ADDED_WORKS.format(ticket_ui=ticket_ui),
            reply_markup=get_works_edit_kb(is_editing=is_edit),
        )