import logging
from typing import Union
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, BufferedInputFile, ReplyKeyboardRemove
from aiogram.fsm.context import FSMContext
import os
import psutil
from aiogram.filters import Command
import config
from states.global_states import RepairForm, OrdSearchForm
from services.db_logic import db
from services.analytics_service import (
    generate_branches_chart, generate_text_tickets_archive,
    build_crm_json_spec, export_all_excels_to_buffers,
    get_unified_dashboard_text, generate_mechanics_dynamics_chart
)
from utils.ticket_formatter import format_ticket_text
from keyboards.reply_kb import (
    get_works_edit_kb, get_cancel_kb,
    statistics_menu_kb, databases_menu_kb, staff_menu_kb
)
from keyboards.inline_kb import get_archive_repairs_kb, get_export_period_kb, get_fire_mechanics_kb
from buttons import *
from texts import *
logger = logging.getLogger("BOT_APP")
admin_router = Router()


def _is_admin(user_id: int) -> bool:
    return user_id in config.ADMINS

# кнопка статистки и графиков
@admin_router.message(F.text == BUTTON_STATISTICS)
async def open_statistics_menu(message: Message, state: FSMContext):
    if not _is_admin(message.from_user.id): return
    
    data = await state.get_data()
    role = data.get("role", "admin")
    branch = "ALL" if role == "god" else data.get("branch", "Казань")
    
    status_msg = await message.answer("📊 <i>Синтезирую аналитику и строю график...</i>")

    dashboard_text = await get_unified_dashboard_text(branch)
    
    chart_buf = await generate_mechanics_dynamics_chart(branch)
    
    await status_msg.delete()
    
    
    if chart_buf:
        await message.answer(dashboard_text)
        photo = BufferedInputFile(chart_buf.getvalue(), filename="mech_chart.png")
        await message.answer_photo(
            photo, 
            caption=TEXT_GRAPH_MECHS_CAPTION.format(branch=branch),
            reply_markup=statistics_menu_kb(role)
        )
    else:
        await message.answer(dashboard_text, reply_markup=statistics_menu_kb(role))

#
@admin_router.message(F.text == BUTTON_DATABASES_MENU)
async def open_databases_menu(message: Message, state: FSMContext):
    if not _is_admin(message.from_user.id): return
    await message.answer(
        TEXT_ADMIN_DATABASES_MENU,
        reply_markup=databases_menu_kb()
    )

#управление сотрудниками
@admin_router.message(F.text == BUTTON_STAFF_MENU)
async def open_staff_menu(message: Message, state: FSMContext):
    if not _is_admin(message.from_user.id): return
    
    data = await state.get_data()
    role = data.get("role", "admin")
    branch = "ALL" if role == "god" else data.get("branch", "Казань")
    
    active_mechs = await db.get_active_mechanics_by_branch(branch)

    
    if active_mechs:
        TEXT_ADMIN_STAFF_MENU += "\n\n📋 <b>Текущий состав:</b>\n"
        for i, mech in enumerate(active_mechs, 1):
            name = mech.get("name", "Без имени")
            mech_branch = mech.get("branch", "Неизвестно")
            
            # Если это режим разработчика ("god"), выводим с указанием филиала
            if role == "god":
                TEXT_ADMIN_STAFF_MENU += f"{i}. {name} <i>({mech_branch})</i>\n"
            else:
                TEXT_ADMIN_STAFF_MENU += f"{i}. {name}\n"
    else:
        TEXT_ADMIN_STAFF_MENU += "\n\n📭 <i>Активных мастеров пока нет.</i>"

    await message.answer(
        TEXT_ADMIN_STAFF_MENU,
        reply_markup=staff_menu_kb()
    )


# =====================================================================
# СТАТИСТИКА И АНАЛИТИКА
# =====================================================================

@admin_router.message(F.text.in_([BUTTON_STATS_HOURS_GOD, BUTTON_STATS_HOURS_ADMIN]))
async def show_hours_stats(message: Message, state: FSMContext):
    if not _is_admin(message.from_user.id): return
    
    data = await state.get_data()
    role = data.get("role")
    branch = data.get("branch")

    if not role or not branch:
        return await message.answer("⚠️ Ошибка сессии. Пожалуйста, отправьте команду /start для повторной авторизации.")

    # Теперь логика чистая
    target_branch = "ALL" if role == "god" else branch
    
    stats = await db.get_today_branch_stats(target_branch)
    if not stats:
        return await message.answer(TEXT_STATS_NO_REPAIRS_TODAY)
    text = TEXT_STATS_HOURS_TITLE
    for b, hours in stats.items():
        text += TEXT_STATS_HOURS_LINE.format(branch=b, hours=round(hours, 1))
    await message.answer(text)

#Статистика работников
@admin_router.message(F.text == BUTTON_STATS_TYPES)
async def show_types_stats(message: Message, state: FSMContext):
    if not _is_admin(message.from_user.id): return
    data = await state.get_data()
    branch = "ALL" if data.get("role") == "god" else data.get("branch", "Казань")
    stats = await db.get_today_types_stats(branch)
    if not stats:
        return await message.answer(TEXT_STATS_NO_REPAIRS_TODAY)
    total = sum(stats.values())
    text = TEXT_STATS_TYPES_TITLE
    for w_type, count in stats.items():
        pct = round((count / total) * 100)
        text += TEXT_STATS_TYPES_LINE.format(w_type=w_type, count=count, pct=pct)
    text += TEXT_STATS_TYPES_TOTAL.format(total=total)
    await message.answer(text)

#статистика по колво ремонтов и нормо часам по филиалам в графике
@admin_router.message(F.text == BUTTON_GRAPH_BRANCHES)
async def send_branches_chart(message: Message):
    if not _is_admin(message.from_user.id): return
    status = await message.answer(TEXT_GRAPH_GENERATING)
    chart_buf = await generate_branches_chart()
    await status.delete()
    if not chart_buf:
        return await message.answer(TEXT_GRAPH_NO_DATA)
    photo = BufferedInputFile(chart_buf.getvalue(), filename="branches_chart.png")
    await message.answer_photo(photo, caption=TEXT_GRAPH_CAPTION)


# =====================================================================
# ВЫГРУЗКИ И  JSON API
# =====================================================================
#выгрзука эксель
@admin_router.message(F.text == BUTTON_EXPORT_EXCEL)
async def export_excels(message: Message):
    if not _is_admin(message.from_user.id): return
    status = await message.answer(TEXT_EXPORT_EXCEL_GENERATING)
    buffers = await export_all_excels_to_buffers()
    await status.delete()
    for fname, buf in buffers.items():
        doc = BufferedInputFile(buf.getvalue(), filename=fname)
        await message.answer_document(doc)

# выгрузка текстом
@admin_router.message(F.text == BUTTON_EXPORT_TEXT)
async def ask_export_period(message: Message):
    if not _is_admin(message.from_user.id): return
    await message.answer(TEXT_EXPORT_TEXT_ASK_PERIOD, reply_markup=get_export_period_kb())


@admin_router.callback_query(F.data.startswith("exp_txt_"))
async def send_text_export(call: CallbackQuery, state: FSMContext):
    days = int(call.data.replace("exp_txt_", ""))
    data = await state.get_data()
    role = data.get("role")
    branch = data.get("branch")

    if not role or not branch:
        await call.answer("⚠️ Ошибка сессии. Отправьте /start", show_alert=True)
        return

    target_branch = "ALL" if role == "god" else branch
    
    await call.message.edit_text(TEXT_EXPORT_TEXT_GENERATING.format(days=days))
    buf = await generate_text_tickets_archive(target_branch, days)
    await call.message.delete()
    
    if not buf:
        return await call.message.answer(TEXT_EXPORT_TEXT_NO_DATA.format(days=days))
        
    doc = BufferedInputFile(buf.getvalue(), filename=f"Наряды_{target_branch}_{days}дн.txt")
    await call.message.answer_document(doc, caption=TEXT_EXPORT_TEXT_DONE.format(days=days))
    await call.answer()

#экспорт json
@admin_router.message(F.text == BUTTON_EXPORT_JSON)
async def send_json_spec(message: Message):
    if not _is_admin(message.from_user.id): return
    # ИСПРАВЛЕНО: В Motor сортировку передаём строго списком кортежей [("_id", -1)]
    latest_doc = await db.electro.find_one(sort=[("_id", -1)])
    if not latest_doc:
        return await message.answer(TEXT_JSON_NO_REPAIRS)
    json_str = build_crm_json_spec(latest_doc)
    doc = BufferedInputFile(json_str.encode("utf-8"), filename="specification.json")
    await message.answer_document(doc, caption=TEXT_JSON_CAPTION)


# =====================================================================
# УПРАВЛЕНИЕ ПЕРСОНАЛОМ
# =====================================================================

@admin_router.message(F.text == BUTTON_HIRE_MECHANIC)
async def start_hire_mechanic(message: Message, state: FSMContext):
    if not _is_admin(message.from_user.id): return
    await state.set_state(RepairForm.get_name_employer)
    await message.answer(
        TEXT_HIRE_MECHANIC_INSTRUCTION,
        reply_markup=get_cancel_kb()
    )

# нанимание сотрудника
@admin_router.message(RepairForm.get_name_employer)
async def process_hire_mechanic(message: Message, state: FSMContext):
    text = message.text.strip()
    if text == BUTTON_CANCEL:
        await state.clear()
        return await message.answer(TEXT_CANCELLED, reply_markup=ReplyKeyboardRemove())

    parts = text.split(maxsplit=1)
    if len(parts) < 2 or not parts[0].isdigit():
        return await message.answer(TEXT_HIRE_FORMAT_ERROR)

    new_id, name = int(parts[0]), parts[1]
    data = await state.get_data()
    branch = data.get("branch")

    if not branch:
        await state.clear()
        return await message.answer(
            "⚠️ Ошибка сессии: филиал не определен.\n"
            "Отправьте /start для обновления сессии и попробуйте снова.",
            reply_markup=ReplyKeyboardRemove()
        )

    await db.hire_mechanic(new_id, name, branch, message.from_user.id)
    await message.answer(TEXT_HIRE_SUCCESS.format(name=name, branch=branch))
    await state.clear()

# увольнение
@admin_router.message(F.text == BUTTON_FIRE_MECHANIC)
async def start_fire_mechanic(message: Message, state: FSMContext):
    if not _is_admin(message.from_user.id): return
    
    data = await state.get_data()
    role = data.get("role")
    branch = data.get("branch")

    if not role or not branch:
        return await message.answer("⚠️ Ошибка сессии. Пожалуйста, отправьте команду /start для повторной авторизации.")

    target_branch = "ALL" if role == "god" else branch
    active_mechs = await db.get_active_mechanics_by_branch(target_branch)
    if not active_mechs:
        return await message.answer(TEXT_FIRE_NO_ACTIVE)

    await message.answer(
        TEXT_FIRE_TITLE,
        reply_markup=get_fire_mechanics_kb(active_mechs)
    )


@admin_router.callback_query(F.data.startswith("fire_id_"))
async def execute_fire(call: CallbackQuery):
    target_id = int(call.data.replace("fire_id_", ""))
    await db.dehire_mechanic(target_id)
    await call.message.edit_text(TEXT_FIRE_SUCCESS.format(target_id=target_id))
    await call.answer()


@admin_router.callback_query(F.data == "fire_abort")
async def cancel_fire(call: CallbackQuery):
    await call.message.delete()
    await call.answer(TEXT_FIRE_ABORTED)


#тест памяти
@admin_router.message(Command("mem"))
async def check_memory(message: Message):
    if message.from_user.id not in config.ADMINS: return
    
    process = psutil.Process(os.getpid())
    mem_mb = process.memory_info().rss / (1024 * 1024)
    
    await message.reply(f"🖥 <b>Потребление RAM:</b> {mem_mb:.2f} МБ")


