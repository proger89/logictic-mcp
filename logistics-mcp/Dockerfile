# Dockerfile для Universal Logistics MCP
FROM python:3.11-slim

# Установка рабочей директории
WORKDIR /app

# Копирование файлов зависимостей
COPY pyproject.toml .

# Установка pip и зависимостей
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir .

# Копирование исходного кода
COPY mcp_instance.py .
COPY server.py .
COPY metrics.py .
COPY tools/ ./tools/

# Порт по умолчанию
ENV PORT=8000

# Открытие порта
EXPOSE 8000

# Запуск сервера
CMD ["python", "server.py"]

