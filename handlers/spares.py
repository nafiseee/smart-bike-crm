# handlers/spares.py

import logging
from typing import Union
from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery, KeyboardButton, ReplyKeyboardMarkup
from aiogram.utils.keyboard import ReplyKeyboardBuilder
from aiogram.fsm.context import FSMContext
from aiogram.filters import StateFilter
from states.global_states import RepairForm
from services.smart_search import search_spares_substring, get_ml_hints_for_work
from keyboards.reply_kb import get_works_edit_kb
from keyboards.inline_kb import get_ml_spares_checklist_kb
from utils.ticket_formatter import format_ticket_text
from buttons import *
from texts import *

logger = logging.getLogger("BOT_APP")
spares_router = Router()

LOCAL_CANCEL = "↩️ Вернуться в наряд"

def get_local_cancel_kb() -> ReplyKeyboardMarkup:
    b = ReplyKeyboardBuilder()
    b.row(KeyboardButton(text=LOCAL_CANCEL))
    return b.as_markup(resize_keyboard=True)

def build_local_dynamic_kb(items: list, columns: int = 1) -> ReplyKeyboardMarkup:
    b = ReplyKeyboardBuilder()
    for item in items:
        b.add(KeyboardButton(text=str(item)))
    b.adjust(columns)
    b.row(KeyboardButton(text=LOCAL_CANCEL))
    return b.as_markup(resize_keyboard=True)

def get_local_condition_kb() -> ReplyKeyboardMarkup:
    b = ReplyKeyboardBuilder()
    b.row(KeyboardButton(text=BUTTON_SPARE_NEW), KeyboardButton(text=BUTTON_SPARE_USED))
    b.row(KeyboardButton(text=LOCAL_CANCEL))
    return b.as_markup(resize_keyboard=True)

async def _abort_local_action(message: Message, state: FSMContext, text: str = "Отменено."):
    """Единый безопасный выход из подменю запчастей обратно в главное меню наряда."""
    await state.set_state(RepairForm.next_menu)
    data = await state.get_data()
    ticket_ui = format_ticket_text(data)
    is_edit = data.get("editing_saved", False)
    await message.answer(f"{text}\n\n{ticket_ui}", reply_markup=get_works_edit_kb(is_editing=is_edit))


# =====================================================================
# запчасти ручной поиск
# =====================================================================

@spares_router.message(F.text == BUTTON_ADD_SPARE, StateFilter(
        RepairForm.next_menu, RepairForm.remont_edit, RepairForm.saved_remont_edit
    ),)
async def start_manual_add_spare(message: Message, state: FSMContext):
    data = await state.get_data()
    order_lines = data.get("order_lines", [])

    if not order_lines:
        ticket_ui = format_ticket_text(data)
        is_edit = data.get("editing_saved", False)
        return await message.answer(
            TEXT_NO_WORKS_FOR_SPARE.format(ticket_ui=ticket_ui),
            reply_markup=get_works_edit_kb(is_editing=is_edit)
        )

    works_list = [f"{idx}| {line['work_name']}" for idx, line in enumerate(order_lines, 1)]
    await state.set_state(RepairForm.select_work_for_spare)
    await message.answer(TEXT_SELECT_WORK_FOR_SPARE, reply_markup=build_local_dynamic_kb(works_list))

@spares_router.message(RepairForm.select_work_for_spare)
async def process_select_work_for_spare(message: Message, state: FSMContext):
    text = message.text.strip()
    if text in [LOCAL_CANCEL, BUTTON_CANCEL]:
        return await _abort_local_action(message, state)

    data = await state.get_data()
    order_lines = data.get("order_lines", [])

    if "|" in text:
        try:
            idx = int(text.split("|")[0].strip()) - 1
            if 0 <= idx < len(order_lines):
                await state.update_data(target_work_idx_for_spare=idx)
                await state.set_state(RepairForm.smart_spare_search)
                work_name = order_lines[idx]['work_name']
                return await message.answer(
                    TEXT_ENTER_SPARE_FOR_WORK.format(work_name=work_name),
                    reply_markup=get_local_cancel_kb()
                )
        except ValueError:
            pass

    await message.answer(TEXT_PRESS_BUTTON_FROM_LIST)

@spares_router.message(RepairForm.smart_spare_search,F.text)
async def process_smart_spare_search(message: Message, state: FSMContext):
    text = message.text.strip()
    if text in [LOCAL_CANCEL, BUTTON_CANCEL]:
        return await _abort_local_action(message, state)

    data = await state.get_data()
    bike_type = data.get("m_or_e", "Электро")
    matches = search_spares_substring(text, bike_type)

    if not matches:
        return await message.answer(TEXT_NO_SPARES_FOUND.format(text=text), reply_markup=get_local_cancel_kb())

    if len(matches) == 1 and matches[0].lower() == text.lower():
        await state.update_data(pending_spare_name=matches[0])
        await state.set_state(RepairForm.set_spare_count)
        return await message.answer(
            TEXT_SPARE_FOUND_ASK_CONDITION.format(spare_name=matches[0]),
            reply_markup=get_local_condition_kb()
        )

    await message.answer(TEXT_SELECT_EXACT_SPARE, reply_markup=build_local_dynamic_kb(matches))

@spares_router.message(RepairForm.set_spare_count)
async def process_spare_condition(message: Message, state: FSMContext):
    text = message.text.strip()
    if text in [LOCAL_CANCEL, BUTTON_CANCEL]:
        return await _abort_local_action(message, state)

    if text not in [BUTTON_SPARE_NEW, BUTTON_SPARE_USED]:
        return await message.answer(
            TEXT_SELECT_NEW_OR_USED.format(new=BUTTON_SPARE_NEW, used=BUTTON_SPARE_USED),
            reply_markup=get_local_condition_kb()
        )

    data = await state.get_data()
    is_used = BUTTON_SPARE_USED in text
    raw_name = data.get("pending_spare_name", "Деталь")
    final_name = f"{raw_name} (б/у)" if is_used else raw_name

    target_idx = data.get("target_work_idx_for_spare", 0)
    order_lines = data.get("order_lines", [])

    if 0 <= target_idx < len(order_lines):
        order_lines[target_idx]["attached_spares"].append(final_name)

    await state.update_data(order_lines=order_lines)
    await state.set_state(RepairForm.next_menu)

    fresh_data = await state.get_data()
    is_edit = fresh_data.get("editing_saved", False)
    await state.set_state(RepairForm.remont_edit if is_edit else RepairForm.next_menu)

    await message.answer(
        TEXT_SPARE_ADDED.format(
            spare_name=final_name, ticket_ui=format_ticket_text(fresh_data)
        ),
        reply_markup=get_works_edit_kb(is_editing=is_edit),
    )


# =====================================================================
# удаление зч
# =====================================================================

@spares_router.message(F.text == BUTTON_DELETE_SPARE, StateFilter(
        RepairForm.next_menu,
        RepairForm.akb_menu,
        RepairForm.remont_edit,
        RepairForm.akb_remont_edit,
    ),)
async def start_manual_delete_spare(message: Message, state: FSMContext):
    data = await state.get_data()
    order_lines = data.get("order_lines", [])
    
    spares_list = []
    counter = 1
    for line in order_lines:
        work_ctx = line.get("work_name", "")
        for spare in line.get("attached_spares", []):
            spares_list.append(TEXT_SPARE_LIST_ITEM.format(counter=counter, spare=spare, work_ctx=work_ctx))
            counter += 1

    if not spares_list:
        ticket_ui = format_ticket_text(data)
        is_edit = data.get("editing_saved", False)
        return await message.answer(
            TEXT_NO_SPARES_IN_TICKET.format(ticket_ui=ticket_ui),
            reply_markup=get_works_edit_kb(is_editing=is_edit)
        )

    await state.set_state(RepairForm.deleting_spares)
    await message.answer(TEXT_WHAT_TO_DELETE, reply_markup=build_local_dynamic_kb(spares_list))

@spares_router.message(RepairForm.deleting_spares)
async def process_manual_delete_spare(message: Message, state: FSMContext):
    text = message.text.strip()
    if text in [LOCAL_CANCEL, BUTTON_CANCEL]:
        return await _abort_local_action(message, state, TEXT_DELETE_CANCELLED)

    data = await state.get_data()
    order_lines = data.get("order_lines", [])

    if "|" in text:
        try:
            target_idx = int(text.split("|")[0].strip())
            current_counter = 0
            removed_name = None

            for line in order_lines:
                spares_arr = line.get("attached_spares", [])
                for s_idx in range(len(spares_arr)):
                    current_counter += 1
                    if current_counter == target_idx:
                        removed_name = spares_arr.pop(s_idx)
                        break
                if removed_name: break

            if removed_name:
                await state.update_data(order_lines=order_lines)
                await state.set_state(RepairForm.next_menu)
                fresh_data = await state.get_data()
                is_edit = fresh_data.get("editing_saved", False)
                return await message.answer(
                    TEXT_SPARE_DELETED.format(spare_name=removed_name, ticket_ui=format_ticket_text(fresh_data)),
                    reply_markup=get_works_edit_kb(is_editing=is_edit)
                )
        except ValueError:
            pass

    await message.answer(TEXT_PRESS_BUTTON_FROM_LIST)


# =====================================================================
# умное предложение запчастей 
# =====================================================================

@spares_router.callback_query(F.data.startswith("ml_tgl_"))
async def toggle_ml_spare_callback(call: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    offered = data.get("current_step_offered", [])
    selected = data.get("current_step_selected", [])
    
    try:
        idx = int(call.data.split("_")[-1])
    except ValueError:
        return await call.answer(TEXT_CALLBACK_ERROR)

    if idx >= len(offered):
        return await call.answer(TEXT_CALLBACK_OUTDATED, show_alert=True)

    base_spare = offered[idx]
    used_spare = f"{base_spare} (б/у)"

    if base_spare in selected:
        selected.remove(base_spare)
        selected.append(used_spare)
        toast = TEXT_CALLBACK_USED
    elif used_spare in selected:
        selected.remove(used_spare)
        toast = TEXT_CALLBACK_REMOVED
    else:
        selected.append(base_spare)
        toast = TEXT_CALLBACK_NEW

    await state.update_data(current_step_selected=selected)
    await call.answer(toast)
    await call.message.edit_reply_markup(reply_markup=get_ml_spares_checklist_kb(offered, selected))

@spares_router.callback_query(F.data == "ml_spares_done", RepairForm.ml_wizard_process)
async def wizard_next_step_callback(call: CallbackQuery, state: FSMContext, bot: Bot):
    await call.answer()
    data = await state.get_data()
    lines = data.get("order_lines", [])
    queue = data.get("wizard_queue", [])
    step = data.get("wizard_step", 0)
    selected_spares = data.get("current_step_selected", [])

    if 0 <= step < len(queue):
        lines[queue[step]]["attached_spares"].extend(selected_spares)

    await state.update_data(order_lines=lines, wizard_step=step + 1)
    await run_spares_wizard_step(call, state, bot)

async def run_spares_wizard_step(event: Union[Message, CallbackQuery], state: FSMContext, bot: Bot):
    data = await state.get_data()
    lines = data.get("order_lines", [])
    queue = data.get("wizard_queue", [])
    current_step = data.get("wizard_step", 0)

    if current_step >= len(queue):
        await state.set_state(RepairForm.next_menu)
        fresh_data = await state.get_data()
        final_text = TEXT_ML_WIZARD_DONE.format(ticket_ui=format_ticket_text(fresh_data))
        is_edit = fresh_data.get("editing_saved", False)
        
        if isinstance(event, CallbackQuery):
            await event.message.delete()
            await event.message.answer(final_text, reply_markup=get_works_edit_kb(is_editing=is_edit))
        else:
            await event.answer(final_text, reply_markup=get_works_edit_kb(is_editing=is_edit))
        return

    target_line_idx = queue[current_step]
    target_work_name = lines[target_line_idx]["work_name"]
    bike_type = data.get("m_or_e", "Электро")

    offered_spares = get_ml_hints_for_work(target_work_name, bike_type, min_lift=1.45)
    await state.update_data(current_step_offered=offered_spares, current_step_selected=[])

    step_text = TEXT_ML_WIZARD_STEP.format(
        step=current_step + 1,
        total=len(queue),
        work_name=target_work_name
    )
    kb = get_ml_spares_checklist_kb(offered_spares, [])

    if isinstance(event, CallbackQuery):
        await event.message.edit_text(step_text, reply_markup=kb)
    else:
        await event.answer(step_text, reply_markup=kb)