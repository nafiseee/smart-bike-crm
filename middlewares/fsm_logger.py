import logging
from typing import Callable, Dict, Any, Awaitable
from aiogram import BaseMiddleware
from aiogram.types import Update
from create_bot import flush_all_logs

logger = logging.getLogger("BOT_APP")


class FSMTracingMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[Update, Dict[str, Any]], Awaitable[Any]],
        event: Update,
        data: Dict[str, Any]
    ) -> Any:
        state = data.get("state")
        user = data.get("event_from_user")
        user_id = user.id if user else "Unknown"

        event_content = "N/A"
        if event.message:
            event_content = f"Msg: {event.message.text}"
        elif event.callback_query:
            event_content = f"Cb: {event.callback_query.data}"

        state_before = await state.get_state() if state else "No State"

        logger.info(f"FSM_CHECK: User {user_id} | Input: {event_content} | State BEFORE: {state_before}")

        try:
            # Передаем управление самому хэндлеру
            result = await handler(event, data)
        except Exception as e:
            logger.error(f"FSM_ERROR: User {user_id} crashed handler! Error: {e}", exc_info=True)
            flush_all_logs()  # Мгновенно сбрасываем ошибку на диск перед падением
            raise e

        state_after = await state.get_state() if state else "No State"

        # Если хэндлер изменил состояние — фиксируем переход
        if state_before != state_after:
            logger.info(f"FSM_CHANGE: User {user_id} | {state_before} -> {state_after}")

        # Гарантированно сохращаем логи на диск после каждого апдейта
        flush_all_logs()

        return result