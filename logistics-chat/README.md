# 🚚 Logistics AI Chat

AI-агент для логистики с чат-интерфейсом. Использует Evolution Foundation Models (MiniMax) и MCP-сервер для сравнения цен доставки и создания заказов.

## 🚀 Быстрый старт

### Вариант 1: Запуск всего одной командой

```powershell
run_all.bat
```

Автоматически запустит MCP-сервер и Chat UI.

### Вариант 2: Ручной запуск

**Терминал 1 — MCP-сервер:**
```powershell
run_mcp.bat
```

**Терминал 2 — Chat UI:**
```powershell
run.bat
```

### Вариант 3: Через PowerShell вручную

```powershell
# 1. Создаём и активируем venv
cd d:\hackatons\mcp-mail\logistics-chat
python -m venv venv
.\venv\Scripts\Activate.ps1

# 2. Устанавливаем зависимости
pip install -r requirements.txt

# 3. Запускаем MCP-сервер (в другом терминале)
cd ..\logistics-mcp
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -e .
python server.py

# 4. Запускаем Chat UI
cd ..\logistics-chat
.\venv\Scripts\Activate.ps1
streamlit run app.py
```

## 📍 URLs

- **Chat UI:** http://localhost:8501
- **MCP Server:** http://localhost:8000

## 💬 Примеры запросов

```
Сравни цены доставки из Москвы в Казань, вес 2 кг

Какой самый дешевый способ отправить посылку 5 кг в Новосибирск?

Создай заказ СДЭК из Санкт-Петербурга в Москву

Отправь посылку через Деловые Линии из Екатеринбурга в Краснодар
```

## 🔧 Настройки

Все настройки в файле `.env`:

```env
# Evolution Foundation Models API
EVOLUTION_API_KEY=...
EVOLUTION_MODEL=MiniMaxAI/MiniMax-M2

# MCP Server
MCP_SERVER_URL=http://localhost:8000
```

## 📁 Структура

```
logistics-chat/
├── app.py              # Streamlit чат-интерфейс
├── agent.py            # AI-агент с tool calling
├── mcp_client.py       # Клиент для MCP-сервера
├── requirements.txt    # Зависимости
├── .env                # API ключи
├── run.bat             # Запуск Chat UI
├── run_mcp.bat         # Запуск MCP-сервера
└── run_all.bat         # Запуск всего
```

## 🎨 Скриншот

Chat UI с тёмной темой и градиентами. Поддерживает:
- Историю сообщений
- Отображение вызовов инструментов
- Примеры запросов в сайдбаре
- Проверку подключения к MCP-серверу

