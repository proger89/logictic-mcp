#!/bin/bash

echo ""
echo "=========================================="
echo "  Logistics AI - Полный запуск"
echo "=========================================="
echo ""

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

# Запускаем MCP-сервер в фоновом режиме
echo "📡 Запускаю MCP-сервер..."
cd "$SCRIPT_DIR/../logistics-mcp"

# Создаем venv если нет
if [ ! -d "venv" ]; then
    echo "📦 Создаю виртуальное окружение..."
    python3 -m venv venv
fi

source venv/bin/activate
pip install -e . -q

# Копируем .env если нужно
if [ ! -f ".env" ] && [ -f "$SCRIPT_DIR/.env" ]; then
    echo "📋 Копирую .env из logistics-chat..."
    cp "$SCRIPT_DIR/.env" .env
fi

# Запуск MCP в фоне
python server.py &
MCP_PID=$!

echo "✅ MCP-сервер запущен (PID: $MCP_PID)"
echo "⏳ Жду 5 секунд..."
sleep 5

# Запускаем Chat UI
cd "$SCRIPT_DIR"
echo "💬 Запускаю Chat UI..."

if [ ! -d "venv" ]; then
    echo "📦 Создаю виртуальное окружение..."
    python3 -m venv venv
fi

source venv/bin/activate
pip install -r requirements.txt -q

echo ""
echo "=========================================="
echo "  🚀 Запускаю Streamlit UI..."
echo "  📍 http://localhost:8501"
echo "=========================================="
echo ""

streamlit run app.py --server.port 8501

# При завершении убиваем MCP-сервер
kill $MCP_PID 2>/dev/null
