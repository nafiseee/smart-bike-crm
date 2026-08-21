import logging
from datetime import datetime, timedelta
from typing import Union
from aiogram import Router, F
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery, FSInputFile, ReplyKeyboardRemove
from aiogram.utils.chat_action import ChatActionSender
from states.global_states import OrdSearchForm
import config
from services.db_logic import db
from states.global_states import RepairForm
from keyboards.reply_kb import (
    get_main_menu_kb,
    get_cancel_kb,
    get_works_edit_kb
)
from keyboards.builders import get_bike_models_kb, build_dynamic_reply_kb
from validators.validators import (
    name_validate, phone_validate, act_validate,
    bycycle_type_validate, model_validate, id_validate, iot_validate
)
from utils.ticket_formatter import format_ticket_text
from buttons import *
from texts import *
from services.analytics_service import get_user_shift_summary
from keyboards.inline_kb import get_archive_repairs_kb
from keyboards.reply_kb import get_akb_menu_kb

logger = logging.getLogger("BOT_APP")
common_router = Router()


# =====================================================================
#АВТОРИЗАЦИЯ И ГЛАВНОЕ МЕНЮ
# =====================================================================

# Вставь сюда свой сгенерированный ID
MENU_ANIMATION_FILE_ID = "CgACAgIAAxkBAAECqt9qgg6DQmwUYS0AAY9ndoT3nAfvwn0AAjKzAALRdxBIgtlLareFln89BA"

@common_router.message(Command("start"), StateFilter("*"))
@common_router.message(F.text.in_([
    BUTTON_CANCEL_SHORT,
    BUTTON_CANCEL_REPAIR,
    BUTTON_BACK_MAIN,
    BUTTON_CANCEL_OLD,
    BUTTON_CANCEL_LOWER,
    BUTTON_BACK,
    BUTTON_CANCEL_NEW,
    BUTTON_CANCEL_REPAIR_NEW
]), StateFilter("*"))
async def hybrid_gatekeeper(event: Union[Message, CallbackQuery], state: FSMContext):
    await state.clear()
    print(f"!!!!! ХЭНДЛЕР СРАБОТАЛ !!!!! ID: {event.from_user.id}")
    user_id = event.from_user.id
    msg = event.message if isinstance(event, CallbackQuery) else event
    print(config.STATIC_ADMINS)
    # === ИЩЕМ АДМИНА ЖЕЛЕЗОБЕТОННО ===
    static_admin = None
    for key, data in config.STATIC_ADMINS.items():
        # Сравниваем как строки, отрезая возможные пробелы
        if str(key).strip() == str(user_id).strip():
            static_admin = data
            break
    
    if static_admin:
        await state.update_data(employer_name=static_admin["name"], branch=static_admin["branch"], role=static_admin["role"], user_id=user_id)
        try:
            await msg.answer_animation(
                animation=MENU_ANIMATION_FILE_ID, 
                caption=TEXT_ADMIN_GREETING.format(branch=static_admin['branch'], name=static_admin['name']), 
                reply_markup=get_main_menu_kb(user_id, role=static_admin["role"])
            )
        except Exception as e:
            logger.error(f"Ошибка анимации: {e}")
            await msg.answer(TEXT_ADMIN_GREETING.format(branch=static_admin['branch'], name=static_admin['name']), reply_markup=get_main_menu_kb(user_id, role=static_admin["role"]))
        return await state.set_state(RepairForm.client_start)

    dynamic_mech = await db.get_active_mechanic(user_id)
    if dynamic_mech:
        await state.update_data(employer_name=dynamic_mech["name"], branch=dynamic_mech["branch"], role="mechanic", user_id=user_id)
        try:
            await msg.answer_animation(
                animation=MENU_ANIMATION_FILE_ID, 
                caption=TEXT_MECHANIC_GREETING.format(branch=dynamic_mech['branch'], name=dynamic_mech['name']), 
                reply_markup=get_main_menu_kb(user_id, role="mechanic")
            )
        except Exception as e:
            await msg.answer(TEXT_MECHANIC_GREETING.format(branch=dynamic_mech['branch'], name=dynamic_mech['name']), reply_markup=get_main_menu_kb(user_id, role="mechanic"))
        return await state.set_state(RepairForm.client_start)

    await msg.answer(TEXT_ACCESS_DENIED.format(user_id=user_id), reply_markup=ReplyKeyboardRemove())

# =====================================================================
# сохранение в mongo
# =====================================================================

@common_router.message(
    F.text.in_([BUTTON_SAVE_REPAIR, BUTTON_SAVE_DRAFT]), 
    StateFilter(
        RepairForm.next_menu, 
        RepairForm.akb_menu, 
        RepairForm.ml_wizard_process, 
        RepairForm.deleting_work,
        RepairForm.remont_edit, 
        RepairForm.akb_remont_edit
    )
)
async def save_repair_handler(message: Message, state: FSMContext):
    data = await state.get_data()
    
    # Смотрим, какую кнопку нажал мастер
    if message.text == BUTTON_SAVE_DRAFT:
        #data["end_time"] = now_str черновик ремонт : время завершения не ставлю
        data["status"] = "in_progress"
        toast_text = "⏳ <b>Наряд отложен!</b> Он сохранен в базу, можешь вернуться к нему позже через Архив."
    else:
        data["status"] = "done"
        now_str = (datetime.now() + timedelta(hours=0)).strftime("%Y-%m-%d %H:%M:%S")
        data["end_time"] = now_str
        toast_text = "✅ <b>Ремонт завершен и закрыт!</b> Данные готовы к выгрузке."

    try:
        # Сохраняем обновленную data в базу
        await db.save_repair(data)
        await message.answer(toast_text)
    except Exception as e:
        logger.error(f"❌ Ошибка сохранения в MongoDB: {e}", exc_info=True)
        await message.answer(TEXT_SAVE_ERROR)

    # Выкидываем в главное меню
    await hybrid_gatekeeper(message, state)


# =====================================================================
# гыгыгыгыгы
# =====================================================================

@common_router.message(F.text == BUTTON_MUSIC, StateFilter(RepairForm.client_start, None))
async def play_music_handler(message: Message, state: FSMContext):
    if message.from_user.id not in config.ADVANCED_MUSIC_USERS: return
    async with ChatActionSender.typing(bot=message.bot, chat_id=message.chat.id):
        try:
            audio = FSInputFile("media/1.mp3", "Сигма бой.mp3")
            await message.answer_audio(audio)
        except Exception:
            await message.answer(TEXT_AUDIO_UNAVAILABLE)
    await hybrid_gatekeeper(message, state)


# =====================================================================
# Начало ремонта 
# =====================================================================

@common_router.message(F.text.in_([BUTTON_TECH_SERVICE, BUTTON_CLIENT_REPAIR, BUTTON_BATTERY]), RepairForm.client_start)
async def start_repair_workflow(message: Message, state: FSMContext):
    user_data = await state.get_data()
    await state.clear()
    
    new_ord = await db.generate_global_id()
    now_str = (datetime.now() + timedelta(hours=0)).strftime("%Y-%m-%d %H:%M:%S")
    
    await state.update_data(
        work_type=message.text, user_id=message.from_user.id, branch=user_data.get("branch", "Казань"),
        employer_name=user_data.get("employer_name", f"Мастер_{message.from_user.id}"),
        role=user_data.get("role", "mechanic"), global_id=new_ord, start_time=now_str
    )

    async with ChatActionSender.typing(bot=message.bot, chat_id=message.chat.id):
        if message.text == BUTTON_CLIENT_REPAIR:
            await message.answer(TEXT_ENTER_FULL_NAME, reply_markup=get_cancel_kb())
            await state.set_state(RepairForm.full_name)
        elif message.text == BUTTON_TECH_SERVICE:
            await message.answer(TEXT_ENTER_ACT_NUMBER, reply_markup=build_dynamic_reply_kb([BUTTON_ACT_ABSENT], add_cancel=True))
            await state.set_state(RepairForm.act_id)
        elif message.text == BUTTON_BATTERY:
            await message.answer(TEXT_ENTER_ACT_NUMBER_SHORT, reply_markup=build_dynamic_reply_kb([BUTTON_ACT_ABSENT], add_cancel=True))
            await state.set_state(RepairForm.act_akb_id)


# =====================================================================
# заполнение данных ремонт и клиента
# =====================================================================

@common_router.message(RepairForm.full_name)
async def process_full_name(message: Message, state: FSMContext):
    if not name_validate(message.text): return await message.reply(TEXT_INVALID_NAME_FORMAT)
    await state.update_data(full_name=message.text.strip())
    await message.answer(TEXT_ENTER_PHONE, reply_markup=get_cancel_kb())
    await state.set_state(RepairForm.phone_number)

@common_router.message(RepairForm.phone_number)
async def process_phone(message: Message, state: FSMContext):
    if not phone_validate(message.text): return await message.reply(TEXT_INVALID_PHONE)
    await state.update_data(phone_number=message.text.strip())
    await message.answer(TEXT_ENTER_ACT_NUMBER_SHORT, reply_markup=build_dynamic_reply_kb([BUTTON_ACT_ABSENT], add_cancel=True))
    await state.set_state(RepairForm.act_id)

@common_router.message(RepairForm.act_id)
async def process_act_id(message: Message, state: FSMContext):
    if not act_validate(message.text): return await message.reply(TEXT_INVALID_ACT_NUMBER)
    
    existing_acts = await db.get_act_ids()
    if message.text in existing_acts and message.text not in [BUTTON_ACT_ABSENT, "0"]:
        return await message.reply(TEXT_ACT_EXISTS)
        
    await state.update_data(act_id=message.text.strip())
    await message.answer(TEXT_CHOOSE_BIKE_TYPE, reply_markup=build_dynamic_reply_kb([BUTTON_BIKE_TYPE_MECH, BUTTON_BIKE_TYPE_ELECTRO], add_cancel=True, columns=2))
    await state.set_state(RepairForm.b_or_e)

@common_router.message(RepairForm.b_or_e)
async def process_bike_type(message: Message, state: FSMContext):
    if not bycycle_type_validate(message.text): 
        return await message.reply(TEXT_INVALID_BIKE_TYPE, reply_markup=build_dynamic_reply_kb([BUTTON_BIKE_TYPE_MECH, BUTTON_BIKE_TYPE_ELECTRO], add_cancel=True, columns=2))
    if "Механик" in message.text or message.text == BUTTON_BIKE_TYPE_MECH:
        clean_type = "Механика"
    elif "Электро" in message.text or message.text == BUTTON_BIKE_TYPE_ELECTRO:
        clean_type = "Электро"
    else:
        clean_type = message.text.replace("🔩", "").replace("⚡", "").strip().split()[-1]

    await state.update_data(m_or_e=clean_type)
    await message.answer(TEXT_CHOOSE_BIKE_MODEL, reply_markup=get_bike_models_kb(clean_type))
    await state.set_state(RepairForm.b_model)

@common_router.message(RepairForm.b_model)
async def process_bike_model(message: Message, state: FSMContext):
    data = await state.get_data()
    if not model_validate(message.text): return await message.reply(TEXT_CHOOSE_MODEL_FROM_LIST, reply_markup=get_bike_models_kb(data.get("m_or_e")))
    await state.update_data(b_model=message.text.strip())
    await message.answer(TEXT_ENTER_BIKE_NUMBER, reply_markup=get_cancel_kb())
    await state.set_state(RepairForm.b_id)

@common_router.message(RepairForm.b_id)
async def process_bike_number(message: Message, state: FSMContext):
    if not id_validate(message.text): return await message.reply(TEXT_INVALID_BIKE_NUMBER)
    await state.update_data(b_id=message.text.strip())
    data = await state.get_data()
    
    if data.get("m_or_e") == "Механика":
        return await init_work_session(message, state)
        
    previous_iots = await db.get_pred_iot(data["b_id"], data["b_model"])
    if previous_iots:
        await message.answer(TEXT_ENTER_IOT_NUMBER, reply_markup=build_dynamic_reply_kb(previous_iots, add_cancel=True))
    else:
        await message.answer(TEXT_ENTER_IOT_NUMBER, reply_markup=get_cancel_kb())
    await state.set_state(RepairForm.iot_id)

@common_router.message(RepairForm.iot_id)
async def process_iot_number(message: Message, state: FSMContext):
    iot_number = message.text.split("|")[1] if "|" in message.text else message.text.strip()
    if not iot_validate(iot_number): return await message.reply(TEXT_INVALID_IOT_NUMBER)
    await state.update_data(iot_id=iot_number)
    await init_work_session(message, state)


# =====================================================================
# инициализация списка работ
# =====================================================================

async def init_work_session(message: Message, state: FSMContext):
    user_data = await state.get_data()
    bike_type = user_data.get("m_or_e", "Электро")
    
    #если это велик, а не аккум — сразу создаем список с изначальным то (время 0.8)
    default_to = []
    if user_data.get("work_type") != BUTTON_BATTERY:
        name = "ТО - настройка электро.велосипеда" if bike_type == "Электро" else "ТО - настройка мех.велосипеда"
        default_to = [{"work_name": name, "norm_time": 0.8, "attached_spares": []}]

    await state.update_data(
        works=[], works_count={}, sum_norm_time=0.0,
        spares=[], spares_types=[], order_lines=default_to,
        search_history=[], deleted_works=[]
    )
    await state.set_state(RepairForm.next_menu)
    
    data = await state.get_data()
    ticket_ui = format_ticket_text(data)
    await message.answer(TEXT_ANKE_COMPLETE.format(ticket_ui=ticket_ui), reply_markup=get_works_edit_kb(is_editing=False))


# =====================================================================
# статистика мастера по кнопке нормо часы
# =====================================================================

@common_router.message(F.text == BUTTON_NORM_HOURS_USER, StateFilter(RepairForm.client_start, None))
async def show_personal_norm_hours(message: Message, state: FSMContext):
    user_id = message.from_user.id
    # Просто запрашиваем готовый текст из сервиса аналитики:
    summary_text = await get_user_shift_summary(user_id=user_id)
    await message.answer(summary_text)



async def _load_and_dispatch_repair(doc: dict, state: FSMContext, event: Union[Message, CallbackQuery]):
    await state.clear()
    doc["_id"] = str(doc["_id"])
    doc["editing_saved"] = True
    doc["works_count"] = {}

    raw_type = str(doc.get("m_or_e") or doc.get("work_type") or "").upper()
    
    msg = event.message if isinstance(event, CallbackQuery) else event
    if isinstance(event, CallbackQuery):
        await event.message.delete() # Удаляем инлайн-кнопки архива

    ticket_ui = format_ticket_text(doc)

    if "АКБ" in raw_type or "BATTERY" in raw_type:
        doc["m_or_e"] = "АКБ"  
        await state.update_data(**doc) 
        await state.set_state(RepairForm.akb_remont_edit)
        await msg.answer(
            TEXT_EDIT_AKB_TICKET.format(gid=doc.get('global_id'), ticket_ui=ticket_ui),
            reply_markup=get_akb_menu_kb(is_editing=True)
        )
    else:
        await state.update_data(**doc) 
        await state.set_state(RepairForm.remont_edit)
        await msg.answer(
            TEXT_EDIT_STD_TICKET.format(gid=doc.get('global_id'), ticket_ui=ticket_ui),
            reply_markup=get_works_edit_kb(is_editing=True)
        )


@common_router.message(F.text == BUTTON_EDIT_SAVED_REPAIR, StateFilter("*"))
async def open_archive(message: Message, state: FSMContext):
    data = await state.get_data()
    role = data.get("role", "mechanic")
    branch = "ALL" if role == "god" else data.get("branch", "Казань")
    user_id = message.from_user.id 

    docs = await db.get_latest_repairs(branch=branch, limit=15)
    if not docs:
        return await message.answer(TEXT_ARCHIVE_EMPTY)

    await message.answer(
        TEXT_ARCHIVE_TITLE, 
        reply_markup=get_archive_repairs_kb(docs, current_user_id=user_id, role=role)
    )


@common_router.callback_query(F.data.startswith("ed_ord_"), StateFilter("*"))
async def load_repair_by_click(call: CallbackQuery, state: FSMContext):
    gid = call.data.replace("ed_ord_", "")
    doc = await db.find_repair_by_ord(gid)
    if not doc:
        return await call.answer(TEXT_LOAD_REPAIR_NOT_FOUND, show_alert=True)

    data = await state.get_data()
    user_role = data.get("role", "mechanic")
    user_branch = data.get("branch", "Казань")

    if doc.get("branch") != user_branch and user_role != "god":
        return await call.answer("🚫 Доступ закрыт: ремонт принадлежит другому филиалу!", show_alert=True)

    await _load_and_dispatch_repair(doc, state, call)
    await call.answer()


@common_router.callback_query(F.data == "manual_ord_search", StateFilter("*"))
async def start_manual_ord_search(call: CallbackQuery, state: FSMContext):
    await state.set_state(OrdSearchForm.waiting_for_num)
    await call.message.edit_text(TEXT_MANUAL_ORD_SEARCH_PROMPT)
    await call.answer()


@common_router.message(OrdSearchForm.waiting_for_num, F.text)
async def process_manual_ord_search(message: Message, state: FSMContext):
    raw = message.text.strip().upper()
    gid = raw if raw.startswith("ORD-") else f"ORD-{raw}"

    doc = await db.find_repair_by_ord(gid)
    if not doc:
        return await message.answer(TEXT_MANUAL_ORD_NOT_FOUND.format(gid=gid))

    data = await state.get_data()
    user_role = data.get("role", "mechanic")
    user_branch = data.get("branch", "Казань")

    if doc.get("branch") != user_branch and user_role != "god":
        return await message.answer("🚫 <b>Этот наряд принадлежит другому филиалу!</b>\nДоступ закрыт.")

    await _load_and_dispatch_repair(doc, state, message)

@common_router.message(
    F.reply_to_message, 
    StateFilter(
        RepairForm.next_menu, RepairForm.akb_menu, 
        RepairForm.remont_edit, RepairForm.akb_remont_edit
    )
)
# оставляем комент ремонту
async def process_comment_swipe(message: Message, state: FSMContext):
    text_check = message.text.strip().lower() if message.text else ""
    
    if text_check in ["-", "0", "удалить", "del", ""]:
        await state.update_data(comment=None)
        toast = "🗑 <b>Комментарий удален.</b>"
        
    elif len(message.text) > 150:
        return await message.reply("⚠️ <b>Слишком длинный текст!</b>\nНапиши короче (до 150 символов).")
        
    else:
        await state.update_data(comment=message.text.strip())
        toast = "📝 <b>Комментарий сохранен!</b>"

    data = await state.get_data()
    is_edit = data.get("editing_saved", False)
    
    await message.answer(
        f"{toast}\n\n{format_ticket_text(data)}",
        reply_markup=get_works_edit_kb(is_editing=is_edit)
    )