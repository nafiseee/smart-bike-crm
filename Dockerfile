# Берем Питон 3.10 (slim-версия, чтобы весил меньше, но тянул PyTorch)
FROM python:3.13-slim

# Устанавливаем ffmpeg (он ЖИЗНЕННО нужен для Whisper, чтобы читать аудио из ТГ)
RUN apt-get update && apt-get install -y ffmpeg && rm -rf /var/lib/apt/lists/*

# Папка внутри контейнера, где будет лежать проект
WORKDIR /app

# Копируем список библиотек и ставим их
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Копируем весь остальной код проекта в контейнер
COPY . .

# Команда для запуска бота
CMD ["python", "run_bot.py"]