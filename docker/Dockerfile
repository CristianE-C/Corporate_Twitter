FROM python:3.12-slim
LABEL authors="CristianE-C"

# PYTHONDONTWRITEBYTECODE=1 -> Запрещает Python создавать файлы с байт-кодом (.pyc) при импорте модулей.
# PYTHONUNBUFFERED=1        -> Отключает буферизацию потоков стандартного вывода (stdout) и ошибок (stderr). Логи отправляются в терминал немедленно(без задержки).
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Install system dependencies for PostgreSQL
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq-dev \
    gcc \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY ./app .

# 7. Создаем не-root пользователя для безопасности
RUN useradd -m appuser && chown -R appuser:appuser /app
USER appuser

# 8. Открываем порт
EXPOSE 5000

# 9. Запуск через WSGI-сервер Gunicorn (предполагается, что объект Flask назван app в файле main.py)
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "4", "--access-logfile", "-", "--error-logfile", "-", "app:app"]
