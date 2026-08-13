import os
import time
import asyncio
import logging
from faster_whisper import WhisperModel
from aiogram import Bot
from aiogram.types import Voice

logger = logging.getLogger("BOT_APP")
whisper_lock = asyncio.Lock()

try:
    logger.info("Загрузка модели Whisper (large-v3-turbo)...")
    stt_model = WhisperModel("large-v3-turbo", device="cpu", compute_type="int8",cpu_threads=2)
    logger.info("Модель Whisper успешно загружена!")
except Exception as e:
    logger.error(f"Ошибка инициализации Whisper: {e}")
    stt_model = None

BIKE_JARGON_PROMPT = (
    "Ремонт велосипедов и электровелосипедов. Словарь: суппорт, калипер, гидролиния, "
    "прокачка, датчик Холла, мотор-колесо, МК, статор, ротор, каретка, шатун, "
    "трещотка, звездочка, рихтовка, вилка, дропаут, боуден, ниппель, контроллер, АКБ, "
    "диск, колодки, переобувка, покрышка, камера, монтаж, пайка, проводка, люфт, петух, манетка."
)

# берем с тг голос и делаем
async def transcribe_voice_message(bot: Bot, voice: Voice) -> str:

    if not stt_model:
        raise RuntimeError("Модель Whisper не инициализирована на сервере.")

    temp_path = f"temp_voice_{voice.file_id}.ogg"
    
    try:
        await bot.download(voice, destination=temp_path)
        print("downloaded")
        async with whisper_lock:
            recognized_text = await asyncio.to_thread(_run_whisper_sync, temp_path)
            logger.debug(f"[WHISPER] Распознанный текст: {recognized_text}")
        return recognized_text
        
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)


def _run_whisper_sync(file_path: str) -> str:
    t1 = time.time()
    segments, _ = stt_model.transcribe(
        file_path,
        beam_size=5,
        language="ru",
        initial_prompt=BIKE_JARGON_PROMPT,
        vad_filter=True,
        vad_parameters=dict(min_silence_duration_ms=500),
        condition_on_previous_text=False
    )
    t2 = time.time()
    logger.info(t2-t1)
    return " ".join([s.text for s in segments]).strip()