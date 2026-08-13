# run_bot.py

import asyncio
import logging
from aiogram.methods import DeleteWebhook

from create_bot import bot, dp, scheduler, logger
from middlewares.fsm_logger import FSMTracingMiddleware

# Подключение изолированных роутеров
from handlers.common import common_router
from handlers.works import works_router
from handlers.spares import spares_router
from handlers.admin import admin_router
from handlers.akb import akb_router

async def main():
    logger.info("🚀 Инициализация архитектуры проекта...")

    # 1. Регистрация глобальной мидлвари логирования FSM
    dp.update.outer_middleware(FSMTracingMiddleware())
    logger.info("✅ FSMTracingMiddleware успешно подключён.")

    # 2. Подключение роутеров в чётком порядке приоритета
    dp.include_router(common_router)
    dp.include_router(akb_router)
    dp.include_router(works_router)
    dp.include_router(spares_router)
    dp.include_router(admin_router)
    logger.info("✅ Все маршрутизаторы (Handlers) зарегистрированы.")

    # 3. Запуск фоновых задач (если потребуются в будущем)
    scheduler.start()
    logger.info("✅ Планировщик AsyncIOScheduler запущен.")

    # 4. Сброс зависших апдейтов и старт пуллинга
    await bot(DeleteWebhook(drop_pending_updates=True))
    logger.info("🔥 Бот успешно запущен в режиме Long Polling!")
    
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()
        logger.info("💤 Сессия бота закрыта.")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logging.info("🛑 Бот остановлен вручную.")