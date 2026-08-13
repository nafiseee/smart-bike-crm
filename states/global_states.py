from aiogram.fsm.state import State, StatesGroup

class RepairForm(StatesGroup):
    # --- Анкета клиента и старт ---
    client_start = State()
    get_name_employer = State()
    full_name = State()
    phone_number = State()
    act_id = State()
    b_or_e = State()
    b_model = State()
    b_id = State()
    iot_id = State()
    wait = State()
    next_menu = State()

    # --- Управление работами (Механика / Электро) ---
    find_works = State()
    find_work = State()
    add_work = State()
    deleting_work = State()
    smart_work_flow = State()
    ml_wizard_process = State()
    remont_edit = State()
    saved_remont_edit = State()

    # --- Управление запчастями (Механика / Электро) ---
    find_spare = State()
    find_spare_ = State()
    add_spare = State()
    add_spare_ = State()
    find_spares = State()
    getting_spare = State()
    getting_spare_ = State()
    deleting_spares = State()
    getting_spare_for_work = State()
    set_spare_count = State()
    select_work_for_spare = State()
    smart_spare_search = State()

    # --- Ремонт АКБ (Энергоблок) ---
    akb_start = State()
    akb_menu = State()
    act_akb_id = State()
    akb_id = State()
    get_capacity = State()
    find_akb_work = State()
    add_akb_work = State()
    set_akb_work = State()
    find_akb_spare = State()
    add_akb_spare = State()
    add_akb_spare_ = State()
    getting_akb_spare = State()
    getting_akb_spare_ = State()
    akb_remont_edit = State()
    akb_deleting_spares = State()

    # --- Аналитика и админ-панель ---
    admin = State()
    norm_times_menu = State()
    norm_times_menu_admin = State()
    get_norm_diapazon = State()
    get_norm_diapazon_admin = State()


class OrdSearchForm(StatesGroup):
    waiting_for_num = State()