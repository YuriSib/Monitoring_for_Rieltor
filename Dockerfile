FROM python:3.12.3

# Отключаем буферизацию логов
ENV PYTHONUNBUFFERED=1
ENV TZ=Europe/Moscow

WORKDIR /app

# Системные зависимости (если понадобятся)
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Зависимости Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Код приложения
COPY app ./app
COPY config_2.toml .
COPY config.py .

# Папка логов
RUN mkdir -p /logs

# PYTHONPATH чтобы app/ виделся как пакет
ENV PYTHONPATH=/app

