# Полная документация кода Universal Logistics MCP

Документ описывает архитектуру, модули, инструменты и процессы проекта `logistics-mcp`. Его задача — дать полное представление разработчикам и операторам, чтобы можно было поддерживать и расширять код без изучения исходников.

## 1. Обзор решения

- **Назначение**: посредник MCP (Model Context Protocol) для параллельного обращения к логистическим провайдерам (CDEK, Почта России, Деловые Линии) и получения агрегированной оценки стоимости и сроков доставки.  
- **Платформа**: совместим с Cloud.ru Evolution AI Agents (FastMCP + стандартные инструменты).  
- **Основные сценарии**: сравнение тарифов (`compare_logistics`), оформление заказов на доставку (по каждому провайдеру), проверка доступности API, пояснение выбора при помощи LLM.  
- **Observability**: метрики Prometheus присутствуют на уровне кода (счётчик `API_CALLS`), но экспортёр HTTP ещё не подключён. OpenTelemetry импортирован, но `init_tracing()` пока пустой.

## 2. Архитектура

```
        +---------------------------+
        |  AI Agent / MCP Client    |
        +-------------+-------------+
                      |
               FastMCP runtime
                      |
        +-------------v--------------+
        |      server.py / HTTP      |
        | transport=streamable-http  |
        +-------------+--------------+
                      |
        +-------------v--------------+
        |    MCP Tools registry      |
        +------+------+------+------+ 
               |      |      |
          aggregator  system evolution_client
               |      |      |
     +---------+------+------+- - - - - - - - -+
     |    domain adapters (tools/*.py)         |
     |  CDEK / Почта / Деловые линии           |
     +----------------+------------------------+
                      |
            Внешние REST API провайдеров
```

- `server.py` — основной вход, создаёт FastMCP-инстанс, подключает инструменты (`tools/__init__.py`) и запускает HTTP-транспорт (streamable-http) на `PORT`.  
- `server_http.py` — альтернативный запуск (SSE) без `stateless_http`.  
- `mcp_instance.py` — создаёт единый `FastMCP("logistics-aggregator")`, который импортируется каждым модулем инструмента.  
- `tools/` — набор MCP-инструментов и утилит.

## 3. Модули и ответственность

| Модуль | Ответственность | Зависимости |
| --- | --- | --- |
| `server.py` | Загрузка `.env`, инициализация `FastMCP`, регистрация инструментов, запуск сервера. | `dotenv`, `opentelemetry.trace` (пока без экспорта), `tools.*` |
| `server_http.py` | Вариант запуска с `transport="sse"`, полезен для совместимости с клиентами без streamable HTTP. | те же |
| `mcp_instance.py` | Базовый `FastMCP` (Singleton), чтобы инструменты жили в одном namespace. | `fastmcp` |
| `metrics.py` | Определение счётчика `API_CALLS` из `prometheus_client`. Используется в провайдерах. | `prometheus_client.Counter` |
| `tools/aggregator.py` | Инструмент `compare_logistics`: параллельно вызывает провайдеров, парсит стоимость/сроки, формирует Markdown и структурированный JSON. | `asyncio`, `tools.cdek/pochta/dellin` |
| `tools/cdek.py` | Обращения к API CDEK: аутентификация, получение кодов города, расчёт тарифов, демо-метод `create_cdek_order`. | `httpx`, `metrics.API_CALLS`, `tools.utils` |
| `tools/pochta.py` | Расчёт почтовых тарифов и демо/боевой заказ через API Почты России. | `httpx`, `metrics.API_CALLS`, env `POCHTA_*` |
| `tools/dellin.py` | Расчёт тарифа и создание заказа в Деловых Линиях (при наличии `DELLIN_APPKEY`). | `httpx`, `metrics.API_CALLS` |
| `tools/system.py` | `check_providers`: health-check публичных эндпоинтов CDEK/Почты/Деловых Линий. | `httpx`, константы URL из провайдеров |
| `tools/evolution_client.py` | Обращение к Evolution Foundation Models (структурированный вывод) и инструмент `explain_logistics_choice`. | `httpx`, `json`, `EVOLUTION_API_KEY` |
| `tools/utils.py` | Общий `ToolResult`, функции `get_env`/`require_env`. | `pydantic`, `mcp.types` |
| `test_scenario.py` | E2E-клиент: проверка регистрации инструментов, вызов `compare_logistics`, `create_cdek_order` и (при наличии) `check_providers`. | `mcp` клиент |
| `DEPLOY.md` | Подробная инструкция по деплою в Cloud.ru (Artifact Registry + AI Agents). | - |

## 4. Инструменты MCP

| Инструмент | Назначение | Параметры | Выход |
| --- | --- | --- | --- |
| `compare_logistics` (`tools/aggregator.py`) | Основной расчёт стоимости/сроков по трём провайдерам. Параллельно вызывает CDEK, Почту и Деловые Линии, маркирует самый дешёвый/быстрый вариант. | `city_from`, `zip_from`, `city_to`, `zip_to`, `weight_kg`. | `ToolResult`: Markdown-таблица + JSON (`route`, `results`, `best_choice`). |
| `create_cdek_order` | Демо-заказ в CDEK (формирует фиктивный номер). В боевом режиме требует `CDEK_ACCOUNT/PASSWORD`. | Города, ФИО отправителя/получателя, телефон. | Markdown + JSON (номер заказа, meta `{provider:"cdek", mode:"demo"}`). |
| `create_pochta_order` | Расчёт/создание почтового отправления. При наличии `POCHTA_LOGIN/PASSWORD/TOKEN` делает PUT-запрос в `otpravka-api`, иначе demo. | Индексы, имена, телефон, адрес получателя. | Markdown + описание заказа, barcode. |
| `create_dellin_order` | Бронирование перевозки в Деловых Линиях, demo-режим при отсутствии `DELLIN_APPKEY`. | Города, контакты отправителя/получателя, описание груза. | Markdown + JSON `order_id`. |
| `check_providers` | Health-check API провайдеров (GET-запросы). | нет. | Таблица статуса + JSON `{"status":"healthy|degraded","providers":[...]}`. |
| `explain_logistics_choice` | Пояснение результата `compare_logistics` через Evolution FM (Structured Output JSON Schema). Автоматически сообщает об ошибке, если нет `EVOLUTION_API_KEY`. | `comparison_results` — JSON-строка из `compare_logistics`. | Markdown-резюме + JSON (рекомендация, мотивация, подсказка). |

> **Внимание по кодировке**: часть docstring и сообщений в исходниках повреждена (UTF-8 → Windows-1251). Это не влияет на работу инструментов, но ухудшает читаемость. Рекомендуется постепенно переписать строки в чистом UTF-8.

## 5. HTTP-серверы и запуск

### Локальный запуск (FastMCP + streamable HTTP)

```bash
pip install -e .
cp .env.example .env  # заполнить при необходимости
python server.py      # сервер доступен по http://localhost:8000/mcp
```

### SSE-вариант

```bash
python server_http.py  # transport="sse"
```

### Docker

```bash
docker build -t logistics-mcp:1.0.3 .
docker run -p 8000:8000 logistics-mcp:1.0.3
```

Есть также `docker-compose.yml` и скрипт `scripts/build_and_push.ps1` для публикации в Cloud.ru Artifact Registry (см. DEPLOY.md).

## 6. Конфигурация окружения (.env)

| Переменная | Назначение | Значение по умолчанию |
| --- | --- | --- |
| `PORT` | Порт MCP-сервера. | `8000` |
| `HOST` | Адрес бинда, задаётся в `server.py` через `HOST`. | `0.0.0.0` |
| `CDEK_ACCOUNT`, `CDEK_PASSWORD` | OAuth-данные CDEK (в коде заложен fallback demo). | пусто |
| `DELlIN_APPKEY` | AppKey API Деловых Линий. | пусто (без него тариф недоступен) |
| `POCHTA_LOGIN/PASSWORD/TOKEN` | Авторизация API Почты (отправка заказов). | пусто |
| `EVOLUTION_API_KEY` | Ключ Evolution Foundation Models. | пусто |
| `EVOLUTION_BASE_URL` | Базовый URL LLM. | `https://foundation-models.api.cloud.ru/v1` |
| `MCP_SERVER_URL` | URL сервера для `test_scenario.py`. | `http://localhost:8000/mcp` |

## 7. Наблюдаемость

### Prometheus

- Счётчик `metrics.API_CALLS = Counter("logistics_api_calls_total", ["provider","status"])`.  
- Инкрементируется из `tools/cdek.py`, `tools/pochta.py`, `tools/dellin.py` с метками `provider` (`cdek|pochta|dellin`) и `status` (`success|error|timeout|exception`).  
- **Что нужно доделать**: запустить экспортёр, например, вызвав `from prometheus_client import start_http_server` в `server.py`:

```python
from prometheus_client import start_http_server

def init_observability():
    start_http_server(9000)  # Prometheus соберёт /metrics
```

Без этого метрики остаются только в памяти процесса.

### OpenTelemetry

- В `server.py` и `server_http.py` создаётся `tracer = trace.get_tracer(__name__)`, но `init_tracing()` пустой и спаны не записываются.  
- План действий:  
  1. Подключить `opentelemetry-sdk`, настроить экспортёр (OTLP/Console) и ресурс (service.name).  
  2. Обернуть вызовы инструментов и HTTP-запросов спанами (`with tracer.start_as_current_span("cdek.calc")`).  
  3. Документировать переменные окружения (`OTEL_EXPORTER_OTLP_ENDPOINT`, токены и т.д.).

## 8. Интеграция с Evolution Foundation Models

- Реализована в `tools/evolution_client.py`.  
- Использует Structured Output JSON Schema `RECOMMENDATION_SCHEMA` для гарантированного формата.  
- Требует `EVOLUTION_API_KEY` (если нет — инструмент возвращает предупреждение и демо-ответ).  
- По умолчанию модель `ai-sage/GigaChat3-10B-A1.8B`. Переопределяется через `EVOLUTION_MODEL` в `.env` (подхватывается в коде через `get_env`, нужно добавить чтение при необходимости).

## 9. Тестирование

- **E2E**: `python test_scenario.py` — проверяет регистрацию инструментов, вызывает `compare_logistics`, `create_cdek_order`, а также `check_providers` (если доступен). Перед запуском нужно установить `pip install mcp httpx` и убедиться, что сервер работает.  
- **Pytest**: папка `test/` подключена через `pyproject.toml` (`pytest-asyncio`). На момент написания в каталоге нет тестов — можно добавить модульные тесты для парсеров (`parse_price`, `parse_days_average`, функций провайдеров).

## 10. Деплой

- Файл `DEPLOY.md` содержит пошаговую инструкцию:  
  1. Создание Artifact Registry на Cloud.ru, выпуск Key ID/Secret.  
  2. Сборка и загрузка Docker-образа (`scripts/build_and_push.ps1` или ручные `docker build/tag/push`).  
  3. Регистрация MCP-сервера в AI Agents (порт, переменные, секреты).  
  4. Проверка работы инструментов после деплоя.  
- Docker Healthcheck (`curl http://localhost:8000/mcp`) уже настроен.

## 11. Расширение и рекомендации

1. **Добавление нового провайдера**  
   - Создать `tools/<provider>.py`, получить `mcp` через `mcp_instance`.  
   - Реализовать внутренние функции обращения к API и MCP-инструмент (добавление тарифа/создания заказа).  
   - Инкрементировать `API_CALLS` с новыми метками.  
   - Импортировать новый модуль в `tools/__init__.py` и `server.py`.  
   - Доработать `compare_logistics` (список задач в `asyncio.gather`).  

2. **Метрики**  
   - Добавить `Gauge` или `Histogram` для латентности ответов, числа ошибок per day.  
   - Экспортировать `/metrics` или отдельный порт `start_http_server(9100)`.

3. **Трейсинг**  
   - Настроить `opentelemetry.sdk.trace` (BatchSpanProcessor + OTLP).  
   - Пометить спанами критичные участки: входящие HTTP-запросы FastMCP, вызовы внешних API, обработчики инструментов.

4. **Кодировка строк**  
   - Заменить повреждённые docstring/сообщения на нормальные UTF-8 (можно использовать `python -X utf8`).  
   - Обновить `.editorconfig`/IDE, чтобы исключить повторную порчу.

5. **Валидация входов**  
   - Сейчас проверка параметров в инструментах минимальна. Рекомендуется добавить Pydantic-модели с регулярными выражениями (например, индекс из 6 цифр).

6. **mcp_tools.json**  
   - Файл уже содержит описание инструментов для каталога. Обновляйте его вместе с кодом, чтобы UI Evolution отображал актуальные подсказки.

## 12. Известные ограничения / TODO

- Метрики Prometheus не экспортируются. Нужно запустить HTTP-endpoint и добавить инструкции в README.  
- OpenTelemetry неактивен (нет экспортёра, спанов).  
- Большая часть текстов (README, docstring) повреждена при кодировке. Требуется миграция в UTF-8.  
- Нет автоматических тестов для интеграции/регрессии (только `test_scenario.py`).  
- Провайдерские API работают в демо-режиме: требуется предоставить реальные креды и продумать секретное хранение (`env_options.json` уже частично заполнен).  
- Логирование ограничено сообщениями `ctx.info`. Стоит добавить единый логгер (`structlog`/`logging`).

---

Последнее обновление: декабрь 2025. При доработке серверной логики обновляйте этот документ, чтобы сохранить актуальную «живую» документацию для команды внедрения и эксплуатации.
