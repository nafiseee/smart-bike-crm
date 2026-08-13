import asyncio
from services.db_logic import db

fake_repairs = [
    # ================= 9 ИЮЛЯ (Четверг) =================
    # ================= МОСКВА (Обновленные, мощные цифры для графика) =================
    # 9 июля (Высокий старт: 4.5 часа)
    {
        "work_type": "🔧 Клиентский ремонт [new]",
        "user_id": 22222222,
        "branch": "Москва",
        "employer_name": "Алексей Петров",
        "role": "mechanic",
        "start_time": "2026-07-09 15:10:00",
        "end_time": "2026-07-09 19:00:00",
        "act_id": "14501",
        "full_name": "Сергей Белов",
        "phone_number": "89031112233",
        "m_or_e": "Механика",
        "b_model": "Forward 29",
        "b_id": "404",
        "order_lines": [
            {"work_name": "Полное ТО механического велосипеда", "norm_time": 3.5, "attached_spares": ["Тросики, рубашки"]},
            {"work_name": "Исправление восьмерки колеса", "norm_time": 1.0, "attached_spares": []}
        ]
    },
    # 10 июля (Спад вниз: 1.2 часа, чтобы линия красиво изогнулась)
    {
        "work_type": "🛠️ Техническое обслуживание [new]",
        "user_id": 22222223,
        "branch": "Москва",
        "employer_name": "Дмитрий Волков",
        "role": "mechanic",
        "start_time": "2026-07-10 17:00:00",
        "end_time": "2026-07-10 18:20:00",
        "act_id": "Акт отсутствует",
        "m_or_e": "Электро",
        "b_model": "Монстр про",
        "b_id": "88",
        "iot_id": "909",
        "order_lines": [
            {"work_name": "Ремонт рулевой колонки (смазка/замена частей) электро", "norm_time": 0.8, "attached_spares": ["Подшипник руля"]},
            {"work_name": "ТО гидравлического суппорта (без разбора)", "norm_time": 0.4, "attached_spares": []}
        ]
    },
    # 11 июля (ПИК НА ГРАФИКЕ: 6.0 часов!)
    {
        "work_type": "🛠️ Техническое обслуживание [new]",
        "user_id": 22222222,
        "branch": "Москва",
        "employer_name": "Алексей Петров",
        "role": "mechanic",
        "start_time": "2026-07-11 13:00:00",
        "end_time": "2026-07-11 19:30:00",
        "act_id": "Акт отсутствует",
        "m_or_e": "Электро",
        "b_model": "Монстр про",
        "b_id": "901",
        "iot_id": "802",
        "order_lines": [
            {"work_name": "Внеочередная замена подшипников и сальников МК при нарушении сроков ТО", "norm_time": 2.5, "attached_spares": ["Подшипник 6002", "Сальник 20х35х7"]},
            {"work_name": "Замена контроллера", "norm_time": 2.0, "attached_spares": ["Контроллер 48V-60V"]},
            {"work_name": "Замена косы проводки", "norm_time": 1.5, "attached_spares": ["Главная коса"]}
        ]
    },
    # 12 июля (Выход на среднее: 3.0 часа)
    {
        "work_type": "🛠️ Техническое обслуживание [new]",
        "user_id": 22222223,
        "branch": "Москва",
        "employer_name": "Дмитрий Волков",
        "role": "mechanic",
        "start_time": "2026-07-12 14:00:00",
        "end_time": "2026-07-12 17:00:00",
        "act_id": "Акт отсутствует",
        "m_or_e": "Электро",
        "b_model": "Крути 15",
        "b_id": "15",
        "iot_id": "16",
        "order_lines": [
            {"work_name": "Замена маятника", "norm_time": 2.0, "attached_spares": ["Маятник в сборе"]},
            {"work_name": "Повреждение покрышки", "norm_time": 1.0, "attached_spares": ["Покрышка 16х3.0"]}
        ]
    }
]

async def seed_database():
    print("🚀 Начинаем засеивать базу данных мощным паком из 12 ремонтов...")
    for i, repair in enumerate(fake_repairs, 1):
        gid = await db.save_repair(repair)
        print(f"[{i}/12] ✅ Наряд {gid} | {repair['branch']:<6} | {repair['employer_name']:<14} | {repair['work_type'].split()[1]}")
    print("\n🎉 Готово! Теперь открывай график филиалов в боте — там будет пушка.")

if __name__ == "__main__":
    asyncio.run(seed_database())