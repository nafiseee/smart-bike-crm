TEXT_ADMIN_QUESTION = "Что делаем?:"
TEXT_ENTER_DATE_RANGE = "Введите диапазон в формате: гггг-мм-дд >> гггг-мм-дд"
TEXT_MAIN_MENU = 'Привет я твой помощник по занесению ремонтов. Что будем делать? /start'
TEXT_USED_SPARES = "Использованные запчасти:"

#Из akb.py
TEXT_INVALID_ACT_NUMBER = "Некоректный номер акта. Попробуйте еще раз"
TEXT_ENTER_AKB_NUMBER = "Номер акб:"
TEXT_INVALID_AKB_NUMBER = "Некоректный номер акб. Попробуйте еще раз"
TEXT_ENTER_SPARE = "Введи зч"
TEXT_ENTER_SPARE_TYPE = "Введи тип зч"
TEXT_CHOOSE_WORK_TYPE = "Выбери вид работы:"
TEXT_SPARES_LIST = "Запчасти:"
TEXT_WHAT_TO_DELETE = "Что удалить?"
TEXT_NO_WORKS = "Работ и так нет."
TEXT_NO_SPARES = "Запчастей и так нет."
TEXT_NO_SUCH_SPARE = "Нет такой запчасти"
TEXT_CHOOSE_SPARE = "Выбери запчасть:"
TEXT_CHOOSE_SPARE_GROUP = "Выбери группу запчастей:"
TEXT_GO_BACK = "Назад"
TEXT_ENTER_CAPACITY = "Напиши емкость:"

#Из other.py
TEXT_MENU = "Меню:"

#Из spares.py
TEXT_DELETED = "Удалено"
TEXT_NO_SPARES_USED = "Запчасти не использовались"
TEXT_ERROR_EQUIPMENT_TYPE = "Ошибка: не определен тип оборудования"
TEXT_WHAT_TO_DO = "Что делаем?"
TEXT_DATA_ERROR = "Ошибка данных"
TEXT_DATA_ERROR_RESTART = "Ошибка данных, начните заново"
TEXT_SPARE_NOT_FOUND = "Запчасть не найдена, попробуйте снова"
TEXT_NO_WORKS_FOR_SPARES = "Нет работ для добавления запчастей"
TEXT_CHOOSE_SPARE_TYPE = "Выбери тип запчасти"
TEXT_ENTER_QUANTITY = "Укажи количество:"
TEXT_NO_SPARES_CANCEL = "Запчасти не использовались / Отмена"

TEXT_ENTER_NAME = "Как тебя звать? [Фамилия Имя] (изменить будет незя)"
TEXT_INVALID_NAME_RESTART = "Что-то не так... пробуй заново /start"
TEXT_INVALID_NAME_FORMAT = "Пожалуйста, введите в формате: Фамилия Имя"
TEXT_INVALID_PHONE = "Пожалуйста введите корректный номер"
TEXT_ACT_EXISTS = "Ремонт с этим актом уже существует("
TEXT_ENTER_ACT_NUMBER = "Введи номер акта:"
TEXT_ENTER_ACT_NUMBER_SHORT = "Номер акта:"
TEXT_ENTER_FULL_NAME = "Введи Фамилию Имя:"
TEXT_CHOOSE_BIKE_TYPE = "Выберите тип велоиспеда:"
TEXT_INVALID_BIKE_TYPE = "Некоректный тип велосипеда. Попробуйте заново"
TEXT_CHOOSE_BIKE_MODEL = "Выберите модель велосипеда:"
TEXT_CHOOSE_MODEL_FROM_LIST = "Выберите модель из списка:"
TEXT_ENTER_BIKE_NUMBER = "Номер велосипеда:"
TEXT_INVALID_BIKE_NUMBER = "Некоректный номер велика. Попробуйте еще раз"
TEXT_ENTER_IOT_NUMBER = "Введите номер IoT модуля:"
TEXT_INVALID_IOT_NUMBER = "Некоректный номер IoT. Попробуйте еще раз"
TEXT_WHAT_TO_DO_EDIT = "Что делаем?:"
TEXT_FORWARD_REPAIR_TO_EDIT = "Перешли ремонт который будем менять"
TEXT_NOT_YOUR_REPAIR = "Это не твой ремонт, ты не можешь его поменять"

#Из works.py
TEXT_CHOOSE_WORK = "Выбери работу:"
TEXT_NO_SUCH_WORK = "Нет такой работы"

#Из start.py
TEXT_ENTER_PHONE = "Номер телефона клиента"

# Из all_kb.py (добавлены)
TEXT_ACT_ABSENT = "Акт отсутствует"
TEXT_START_WORK = "Начать работу"


# Сообщения и шаблоны для пользователей

TEXT_ADMIN_GREETING = "👑 <b>Штаб Управляющего [{branch}]</b>\nЗдорово, {name}!"
TEXT_MECHANIC_GREETING = "📍 <b>Филиал: {branch}</b>\nЗдорово, {name}! За работу."
TEXT_ACCESS_DENIED = "🚫 <b>Доступ в рабочую CRM закрыт.</b>\n\nТвой Telegram ID: <code>{user_id}</code>"

TEXT_SAVE_SUCCESS = "💾 <b>Наряд успешно сохранён в базу!</b>"
TEXT_SAVE_ERROR = "⚠️ <b>Ошибка при сохранении в базу данных.</b> Обратитесь к администратору."

TEXT_AUDIO_UNAVAILABLE = "🎧 <i>Аудиофайл временно недоступен.</i>"

TEXT_ANKE_COMPLETE = "✅ <b>Анкета заполнена.</b>\n\n{ticket_ui}"
TEXT_NORM_HOURS = "⏱ <b>Твоя выработка за сегодня: {hours}</b>\n"


# Сообщения и шаблоны для handlers/works.py

TEXT_SMART_SEARCH_INTRO = (
    "🔍 <b>Умный текстовый поиск</b>\n\n"
    "Напиши в чат название, сленг или просто опиши поломку:\n"
    "<i>Примеры: <code>прокол</code>, <code>колод</code>, <code>ватная ручка</code>, <code>спиц</code></i>"
)

TEXT_CANCELLED_WITH_TICKET = "Отменено.\n\n{ticket_ui}"

TEXT_NO_WORKS_FOUND = "🤷‍♂️ По запросу «<code>{text}</code>» ничего не нашлось.\nПопробуй написать синоним:"

TEXT_ADDED_WORKS_WITH_WIZARD = "✅ Добавлено: <b>{works_list}</b>\n🤖 <i>Умный подбор запчастей...</i>"

TEXT_ADDED_WORKS = "✅ Добавлено:\n\n{ticket_ui}"

TEXT_VOICE_ONLY_IN_MENU = "🚫 Голосовой ввод работает только в меню наряда."

TEXT_VOICE_LISTENING = "⚙️ <b>Обрабатываю голос...</b>"

TEXT_VOICE_RECOGNITION_FAILED = "🤷‍♂️ Не удалось распознать речь."

TEXT_VOICE_RECOGNIZED_NO_WORKS = "🗣 <i>«{recognized_text}»</i>\n\n<b>Распознать работы не удалось 🤡</b>"

TEXT_VOICE_ADDED_WITH_WIZARD = "🗣 <i>«{recognized_text}»</i>\n🤖 <i>Умный подбор запчастей...</i>\n\n{ticket_ui}"

TEXT_VOICE_ADDED = "🗣 <i>«{recognized_text}»</i>\n\n{ticket_ui}"

TEXT_VOICE_DELETED = "🗣 <i>«{recognized_text}»</i>\n🗑 Удалено: {deleted_list}\n\n{ticket_ui}"

TEXT_VOICE_ERROR = "❌ Ошибка при обработке голоса."

TEXT_NO_WORKS_TO_DELETE = "Работ пока нет.\n\n{ticket_ui}"

TEXT_WHAT_TO_DELETE = "Что будем удалять?"  # уже используется в коде, добавим, если отсутствует

TEXT_WORK_DELETED = "🗑 Удалено: <b>{work_name}</b>\n\n{ticket_ui}"

TEXT_SELECT_WORK_FROM_LIST = "🤷‍♂️ Нажми на кнопку с работой из списка ниже:"

TEXT_CONFIRM_DELETE_TICKET = "⚠️ <b>ВНИМАНИЕ: УДАЛЕНИЕ НАРЯДА {ticket_id}</b>\n\nТы уверен, что хочешь полностью удалить этот ремонт из базы данных?"

TEXT_TICKET_DELETED = "🗑 Наряд <b>{ticket_id}</b> был полностью удален из системы."

TEXT_DELETE_ABORTED = "Удаление отменено, продолжаем работу!"

# Сообщения для handlers/spares.py

TEXT_NO_WORKS_FOR_SPARE = "🚫 <b>В наряде пока нет ни одной работы!</b>\nСначала добавь операцию.\n\n{ticket_ui}"

TEXT_SELECT_WORK_FOR_SPARE = "🛠 <b>К какой работе прикрепляем запчасть?</b>\n<i>Выбери из списка:</i>"

TEXT_CANCELLED_WITH_TICKET = "Отменено.\n\n{ticket_ui}"  # уже есть, но можно переиспользовать

TEXT_ENTER_SPARE_FOR_WORK = "📦 Работа: <b>«{work_name}»</b>\n🔍 <b>Напиши первые буквы запчасти</b>:"

TEXT_PRESS_BUTTON_FROM_LIST = "🤷‍♂️ Нажми на кнопку из списка:"

TEXT_NO_SPARES_FOUND = "🤷‍♂️ По запросу «<code>{text}</code>» ничего не найдено."

TEXT_SPARE_FOUND_ASK_CONDITION = "📦 Товар: <b>{spare_name}</b>\nКакую ставим?"

TEXT_SELECT_EXACT_SPARE = "🔎 Нажми на точное название:"

TEXT_SELECT_NEW_OR_USED = "🤷‍♂️ Нажми «{new}» или «{used}»:"

TEXT_SPARE_ADDED = "✅ Добавлено: <b>{spare_name}</b>\n\n{ticket_ui}"

TEXT_NO_SPARES_IN_TICKET = "Запчастей в наряде нет.\n\n{ticket_ui}"

TEXT_SPARE_DELETED = "🗑 Удалено: <b>{spare_name}</b>\n\n{ticket_ui}"

TEXT_ML_WIZARD_DONE = "✅ <b>Расходники добавлены!</b>\n\n{ticket_ui}"

TEXT_ML_WIZARD_STEP = "📦 <b>Шаг {step} из {total}</b>\nРабота: <code>{work_name}</code>\n\n<i>Отметь запчасти:</i>"

# Для callback-уведомлений
TEXT_CALLBACK_ERROR = "Ошибка"
TEXT_CALLBACK_OUTDATED = "⏳ Кнопка устарела!"
TEXT_CALLBACK_USED = "♻️ Б/У"
TEXT_CALLBACK_REMOVED = "⬜ Снято"
TEXT_CALLBACK_NEW = "🆕 Новое"


# Сообщения для handlers/akb.py

TEXT_INVALID_CAPACITY = "Некорректная емкость. Введи число (например, 15 или 12.5):"

TEXT_AKB_ANKE_COMPLETE = "✅ <b>Анкета АКБ заполнена.</b>\n\n{ticket_ui}"

TEXT_NO_AKB_WORKS = "⚠️ В базе не найдены работы для АКБ!"

TEXT_SELECT_AKB_WORK = "🛠 <b>Выбери работу:</b>"

TEXT_AKB_ADDED_WORK = "✅ Добавлено: <b>{work_name}</b>\n\n{ticket_ui}"

TEXT_AKB_NO_WORK_FIRST = "🚫 Сначала добавь работу!"

TEXT_AKB_SELECT_WORK_FOR_SPARE = "🛠 <b>К какой работе крепим запчасть?</b>"

TEXT_AKB_SELECT_SPARE = "📦 <b>Выбери запчасть:</b>"

TEXT_AKB_SPARE_ASK_CONDITION = "📦 Товар: <b>{spare_name}</b>\nКакую ставим?"

TEXT_AKB_SPARE_ADDED = "✅ Добавлено: <b>{spare_name}</b>\n\n{ticket_ui}"

# Сообщения для handlers/admin.py

TEXT_ADMIN_STATS_MENU = "📊 <b>Панель управления аналитикой</b>\nЧто именно тебя интересует?"
TEXT_ADMIN_DATABASES_MENU = "🗄 <b>Раздел данных и API</b>\nЧто нужно выгрузить или посмотреть?"
TEXT_ADMIN_STAFF_MENU = "👥 <b>Управление персоналом филиала</b>\nВыберите необходимое действие с кадрами:"

TEXT_STATS_NO_REPAIRS_TODAY = "📭 За сегодня пока нет закрытых нарядов."
TEXT_STATS_HOURS_TITLE = "⏱ <b>СУММА НОРМА-ЧАСОВ ЗА СЕГОДНЯ:</b>\n\n"
TEXT_STATS_HOURS_LINE = "📍 <b>{branch}:</b> {hours} ч.\n"
TEXT_STATS_TYPES_TITLE = "🛠 <b>РАСПРЕДЕЛЕНИЕ РЕМОНТОВ (СЕГОДНЯ):</b>\n\n"
TEXT_STATS_TYPES_LINE = "🔹 {w_type}: <b>{count} шт.</b> <i>({pct}%)</i>\n"
TEXT_STATS_TYPES_TOTAL = "📊 Всего зашло байков: <b>{total}</b>"

TEXT_GRAPH_GENERATING = "📊 <i>Синтезирую данные филиалов...</i>"
TEXT_GRAPH_NO_DATA = "📭 Недостаточно данных за последние 14 дней."
TEXT_GRAPH_CAPTION = "📈 <b>Динамика загрузки филиалов (14 дней)</b>"

TEXT_EXPORT_EXCEL_GENERATING = "⏳ <i>Формирую архивные матрицы...</i>"
TEXT_EXPORT_TEXT_ASK_PERIOD = "📋 За какой период сформировать текстовый документ?"
TEXT_EXPORT_TEXT_GENERATING = "⏳ <i>Собираю наряды за {days} дней...</i>"
TEXT_EXPORT_TEXT_NO_DATA = "📭 За последние {days} дней нарядов не найдено."
TEXT_EXPORT_TEXT_DONE = "✅ Готово! Выгрузка за {days} дней."

TEXT_JSON_NO_REPAIRS = "⚠️ В базе Электро пока нет ремонтов."
TEXT_JSON_CAPTION = "📁 <b>Эталонная схема обмена данными (v2.0)</b>"

TEXT_HIRE_MECHANIC_INSTRUCTION = (
    "👥 <b>Приём слесаря в свой филиал</b>\n\n"
    "Пришли мне его <b>Telegram ID</b> и <b>Имя</b> строго через пробел:\n"
    "<i>Пример: <code>884123991 Серёга Купчино</code></i>"
)
TEXT_CANCELLED = "Отменено."  # можно переиспользовать, если уже есть
TEXT_HIRE_FORMAT_ERROR = "⚠️ Ошибка формата! Напиши строго: <code>ЦИФРА ИМЯ</code>"
TEXT_HIRE_SUCCESS = "✅ Мастер <b>{name}</b> привязан к филиалу <b>{branch}</b>! Пусть нажмёт /start."

TEXT_FIRE_NO_ACTIVE = "📭 В вашем филиале нет активных мастеров."
TEXT_FIRE_TITLE = "⚠️ <b>УВОЛЬНЕНИЕ СОТРУДНИКА</b>\nВыберите человека из списка ниже:"
TEXT_FIRE_SUCCESS = "❌ Сотрудник (ID: {target_id}) уволен. Доступ к CRM закрыт."
TEXT_FIRE_ABORTED = "Отменено"  # можно использовать общий

TEXT_ARCHIVE_EMPTY = "📭 Архив пуст."
TEXT_ARCHIVE_TITLE = "📁 <b>Последние 15 нарядов:</b>\nНажми на байк, чтобы вскрыть:"
TEXT_LOAD_REPAIR_NOT_FOUND = "❌ Наряд не найден в БД"
TEXT_LOAD_REPAIR_EDIT = "🔓 Редактирование наряда:\n\n{ticket_ui}"

TEXT_MANUAL_ORD_SEARCH_PROMPT = "🔎 Введи номер наряда (например: <code>100005</code> или <code>ORD-100005</code>):"
TEXT_MANUAL_ORD_NOT_FOUND = "🤷‍♂️ Наряд <code>{gid}</code> не найден. Попробуй ещё раз:"
TEXT_MANUAL_ORD_FOUND = "🔓 <b>Наряд {gid} найден:</b>\n\n{ticket_ui}"

TEXT_EXIT_MODE_WARNING = "⚠️ Вы вышли из режима. Нажмите нужную кнопку еще раз!"
TEXT_AKB_SPARE_PROMPT = "📦 <b>Выбери запчасть из списка или напиши название для поиска:</b>"
TEXT_AKB_SPARE_NOT_FOUND = "🚫 По запросу «{text}» ничего не найдено. Выбери из списка или попробуй написать иначе:"
TEXT_AKB_SPARE_MULTIPLE = "🔎 <b>Найдено несколько вариантов на складе:</b>"

# =====================================================================
# СИСТЕМНЫЕ УВЕДОМЛЕНИЯ (works.py, spares.py, common.py)
# =====================================================================
TEXT_WORKS_ALREADY_LISTENING = "👂 Я уже слушаю! Напишите название работы или продиктуйте голосом."
TEXT_WORKS_MODE_EXIT_WARNING = "⚠️ Вы вышли из режима ввода работы. Нажмите нужную кнопку еще раз!"
TEXT_WORKS_CHECKLIST_ERROR = "Ошибка обновления чек-листа."
TEXT_WORKS_EMPTY_SELECTION = "⚠️ Выбери хотя бы одну работу, иначе добавлять нечего!"
TEXT_WORKS_ALREADY_DELETED = "Эта работа уже удалена или изменена."
TEXT_WORKS_DELETE_ERROR = "Произошла ошибка при удалении."
TEXT_ACTION_CANCELLED = "Действие отменено.\n\n{ticket_ui}"

TEXT_DELETE_CANCELLED = "Удаление отменено."
TEXT_SPARE_LIST_ITEM = "{counter}| {spare} (из: {work_ctx})"

TEXT_EDIT_AKB_TICKET = "🔋 <b>Редактирование наряда АКБ №{gid}:</b>\n\n{ticket_ui}"
TEXT_EDIT_STD_TICKET = "🛠 <b>Редактирование ремонта №{gid}:</b>\n\n{ticket_ui}"

# =====================================================================
# ВЕРСТКА ЗАКАЗ-НАРЯДА (utils/ticket_formatter.py)
# =====================================================================
TEXT_TICKET_ID_PENDING = "Формируется..."
TEXT_MASTER_UNKNOWN = "Неизвестен"
TEXT_WORK_UNKNOWN = "Неизвестная работа"

TEXT_TICKET_HEADER = "⚙️ <b>Заказ-наряд #{gid}</b>\n"
TEXT_TICKET_INPUTS_TITLE = "📦 <b>Данные ремонта:</b>\n"
TEXT_TICKET_CLIENT_PREFIX = "Клиент:"
TEXT_TICKET_PHONE_PREFIX = "Телефон:"
TEXT_TICKET_ACT_PREFIX = "Акт:"
TEXT_TICKET_BIKE_PREFIX = "Велосипед:"
TEXT_TICKET_IOT_PREFIX = "IoT:"
TEXT_TICKET_AKB_PREFIX = "АКБ:"
TEXT_TICKET_CAPACITY_PREFIX = "(Емкость:"

TEXT_TICKET_WORKS_TITLE = "🔧 <b>Ход ремонта</b>\n"
TEXT_TICKET_WORKS_EMPTY = "   └ <i>Пока пусто...</i>\n"
TEXT_TICKET_TOTAL_HOURS = "\n📊 <b>Норма-часы: {hours}</b>"


TEXT_NORM_HOURS_ENRICHED = (
    "⏱ <b>Твоя выработка за сегодня</b>\n\n"
    "📊 Всего нормо-часов: <b>{total_h} н/ч</b>\n"
    "📈 План ({daily_norm} ч.): [{bar}] <b>{progress_pct}%</b>\n"
    "📦 Закрыто нарядов: <b>{total_cnt} шт.</b>\n"
    "├ 🛠 <i>ТО (обслуживание): <b>{to_cnt} шт.</b></i>\n"
    "└ 🔧 <i>Клиентский ремонт: <b>{client_cnt} шт.</b></i>\n\n"
    "🛠 <b>Разбивка по зонам:</b>\n"
    "{breakdown_text}\n\n"
)

# =====================================================================
# ДАШБОРД РУКОВОДИТЕЛЯ (Аналитика)
# =====================================================================
TEXT_DASHBOARD_HEADER = "📊 <b>ОПЕРАТИВНАЯ СВОДКА: {branch}</b>\n<i>на {time}</i>\n\n"

TEXT_DASHBOARD_MAIN_STATS = (
    "📈 <b>ГЛАВНЫЕ ПОКАЗАТЕЛИ:</b>\n"
    "├ Всего нормо-часов: <b>{total_hours} ч.</b>\n"
    "├ Принято байков: <b>{total_bikes} шт.</b>\n"
    "└ Среднее время на байк: <b>{avg_time} ч.</b>\n\n"
)

TEXT_DASHBOARD_TOP_MECHS_TITLE = "🏆 <b>ЛИДЕРЫ СМЕНЫ (ТОП-3):</b>\n"
TEXT_DASHBOARD_TOP_MECHS_ITEM = "{medal} <b>{name}</b>: {hours} ч. <i>({count} шт.)</i>\n"

TEXT_DASHBOARD_TOP_SPARES_TITLE = "\n📦 <b>ГОРЯЧИЕ ЗАПЧАСТИ (ТОП-3):</b>\n"
TEXT_DASHBOARD_TOP_SPARES_ITEM = "{char} {spare} — <b>{count} шт.</b>\n"
TEXT_DASHBOARD_NO_SPARES = "└ <i>Списаний не было</i>\n"

TEXT_DASHBOARD_TYPES_TITLE = "\n🛠 <b>СТРУКТУРА РЕМОНТОВ:</b>\n"
TEXT_DASHBOARD_TYPES_ITEM = "{char} {w_type}: <b>{count} шт.</b> <i>({pct}%)</i>\n"

TEXT_DASHBOARD_NO_DATA = "└ <i>Пока нет данных</i>\n"
TEXT_DASHBOARD_EXPORTS = "\n🗄 <b>ВЫГРУЗКИ:</b> <i>Выберите формат ниже 👇</i>"

# =====================================================================
# ТЕКСТЫ ДЛЯ ГРАФИКА МАСТЕРОВ
# =====================================================================
TEXT_GRAPH_MECHS_GENERATING = "📊 <i>Синтезирую аналитику и строю график...</i>"
TEXT_GRAPH_MECHS_NO_DATA = "📭 Сегодня еще никто не работал."
TEXT_GRAPH_MECHS_CAPTION = "📈 <b>Динамика выработки мастеров: {branch}</b>"