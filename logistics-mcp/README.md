# Universal Logistics MCP

🚚 **Единый калькулятор логистики** — MCP сервер для сравнения цен и сроков доставки от разных провайдеров.

## 🎯 Обзор продукта

Universal Logistics MCP allows AI assistants to parallel query logistics providers (CDEK, Russian Post, Delovye Linii) and provide a summary table with prices and delivery times.

> **Ready for Evolution AI Agents**: This solution is fully compatible with Cloud.ru Evolution AI Agents platform, including standardized tools, error handling, and structured outputs.

## ?????? ????????????

????????? ??????????? ???????? ???????, ??????????? ? MCP-???????????? ???????? ? `docs/TECH_OVERVIEW.md`. ????? ??????????? ???? ??????????? ???????????? ? ???? ?????? ? ??? ??????? ??? ????? ????? ????????, ?????????? ? ?????????, ????????????? ? TODO.

### Key Value

**Один запрос — все провайдеры.** Пользователь вводит параметры груза один раз, а агент опрашивает всех провайдеров параллельно и выдает сводную таблицу "Цена / Срок".

## 🚀 Возможности

### 📊 Сравнение цен (`compare_logistics`)
- Параллельный опрос СДЭК, Почты России, Деловых Линий
- Сводная таблица в формате Markdown
- Автоматическая рекомендация лучшего варианта

### 📝 Создание заказов
- **СДЭК** (`create_cdek_order`) — создание накладной
- **Почта России** (`create_pochta_order`) — создание отправления
- **Деловые Линии** (`create_dellin_order`) — создание заявки
- Все инструменты работают в демо-режиме без ключей

### 🤖 AI-объяснения (`explain_logistics_choice`)
- Генерация структурированных рекомендаций
- Интеграция с Evolution Foundation Models (GigaChat3)
- Structured Output для точного формата ответа

## 📋 Требования

- Python 3.11+
- Docker (для развертывания)
- Зависимости из `pyproject.toml`

## 🔧 Переменные окружения

### Обязательные (нет)
Сервер работает с тестовыми ключами СДЭК по умолчанию.

### Опциональные

| Переменная | Описание | По умолчанию |
|------------|----------|--------------|
| `PORT` | Порт сервера | `8000` |
| `CDEK_ACCOUNT` | СДЭК Account ID | Тестовые ключи |
| `CDEK_PASSWORD` | СДЭК Password | Тестовые ключи |
| `DELLIN_APPKEY` | Деловые Линии AppKey | Демо-режим |
| `POCHTA_LOGIN` | Логин API Отправки Почты России | Демо-режим |
| `POCHTA_PASSWORD` | Пароль API Отправки Почты России | Демо-режим |
| `POCHTA_TOKEN` | Токен API Отправки Почты России | Демо-режим |
| `EVOLUTION_API_KEY` | Evolution FM API Key | Базовые рекомендации |
| `EVOLUTION_BASE_URL` | URL Evolution FM API | `https://foundation-models.api.cloud.ru/v1` |

## 🚀 Локальный запуск

### С помощью Python

```bash
# Установка зависимостей
pip install -e .

# Создание .env файла
cp .env.example .env
# Отредактируйте .env при необходимости

# Запуск сервера
python server.py
```

### С помощью Docker

```bash
# Сборка образа
docker build -t logistics-mcp:1.0.3 .

# Запуск контейнера
docker run -p 8000:8000 logistics-mcp:1.0.3
```

## 📖 Использование инструментов

### compare_logistics — Сравнение цен

Параллельно опрашивает всех провайдеров и выдает сводную таблицу.

**Параметры:**
- `city_from` (str) — Город отправления
- `zip_from` (str) — Индекс отправления (6 цифр)
- `city_to` (str) — Город назначения
- `zip_to` (str) — Индекс назначения (6 цифр)
- `weight_kg` (float) — Вес в килограммах

**Пример запроса:**
```
Сравни цены доставки из Москвы (101000) в Казань (420000), вес 2 кг
```

**Пример ответа:**
```markdown
### 📦 Расчет доставки (2.0 кг)

**Маршрут:** Москва (101000) → Казань (420000)

| Оператор | Цена | Срок | Тариф |
|----------|------|------|-------|
| **СДЭК** | 450₽ | 3-5 дн. | Экспресс |
| **Почта России** | 320₽ | 5-7 дн. | Посылка |

💡 **Самый выгодный вариант:** Почта России (320₽)
```

### create_cdek_order — Создание заказа СДЭК

Создает накладную в СДЭК.

**Параметры:**
- `city_from` (str) — Город отправления
- `city_to` (str) — Город назначения
- `sender_name` (str) — ФИО отправителя
- `receiver_name` (str) — ФИО получателя
- `receiver_phone` (str) — Телефон получателя

**Пример запроса:**
```
Создай заказ СДЭК из Москвы в Санкт-Петербург, отправитель Иванов Иван, получатель Петров Петр, телефон +79001234567
```

### create_pochta_order — Создание отправления Почты России

Создает отправление через API Отправки Почты России.

**Параметры:**
- `zip_from` (str) — Индекс отправления (6 цифр)
- `zip_to` (str) — Индекс назначения (6 цифр)
- `sender_name` (str) — ФИО отправителя
- `receiver_name` (str) — ФИО получателя
- `receiver_phone` (str) — Телефон получателя
- `receiver_address` (str) — Адрес получателя

**Пример запроса:**
```
Создай отправление Почты России из 101000 в 420000, отправитель Иванов Иван, получатель Петров Петр, телефон +79001234567, адрес ул. Ленина 10, кв. 5
```

### create_dellin_order — Создание заявки Деловых Линий

Создает заявку на перевозку груза через Деловые Линии.

**Параметры:**
- `city_from` (str) — Город отправления
- `city_to` (str) — Город назначения
- `sender_name` (str) — ФИО/компания отправителя
- `sender_phone` (str) — Телефон отправителя
- `receiver_name` (str) — ФИО/компания получателя
- `receiver_phone` (str) — Телефон получателя
- `cargo_description` (str, опц.) — Описание груза

**Пример запроса:**
```
Создай заявку Деловых Линий из Москвы в Новосибирск, отправитель ООО Ромашка +79001111111, получатель ООО Василек +79002222222, груз: оборудование
```

### explain_logistics_choice — AI-объяснение

Генерирует структурированное объяснение выбора тарифа с помощью Evolution Foundation Models.

**Параметры:**
- `comparison_results` (str) — JSON с результатами сравнения от `compare_logistics`

**Возвращает структурированный ответ:**
- `recommendation` — Рекомендация провайдера
- `reasoning` — Обоснование выбора
- `best_for_speed` — Лучший по скорости
- `best_for_price` — Лучший по цене
- `tip` — Дополнительный совет

### check_providers — Проверка здоровья

Проверяет доступность API всех провайдеров (СДЭК, Почта России, Деловые Линии).

**Пример запроса:**
```
Проверь доступность логистических сервисов
```

**Пример ответа:**
```markdown
### 🩺 Статус провайдеров

| Провайдер | Статус | Latency | Примечание |
|-----------|--------|---------|------------|
| ✅ **СДЭК** | ONLINE | 120 ms | Code: 200 |
| ✅ **Почта России** | ONLINE | 85 ms | Code: 200 |
| ❌ **Деловые Линии** | OFFLINE | - | Timeout |

**Итог:** ⚠️ Обнаружены проблемы с доступностью.
```

## 🧪 Тестирование

В проекте предусмотрен сценарий E2E тестирования, который проверяет основные функции сервера.

```bash
# Установка зависимостей для тестов
pip install mcp httpx

# Запуск тестов (убедитесь, что сервер запущен на localhost:8000)
python test_scenario.py
```

## 💻 UI Демонстрация

Для удобной демонстрации возможностей MCP сервера доступен веб-интерфейс на базе Streamlit (в папке `logistics-chat`).
Он предоставляет ChatGPT-подобный интерфейс для общения с агентом.

## 🐳 Развертывание на Cloud.ru

### 1. Сборка и загрузка образа

```powershell
# Сборка
docker build -t logistics-mcp:1.0.3 .

# Вход в Artifact Registry
docker login <registry_name>.cr.cloud.ru -u <key_id> -p <key_secret>

# Тегирование
docker tag logistics-mcp:1.0.3 <registry_name>.cr.cloud.ru/logistics-mcp:1.0.3

# Загрузка
docker push <registry_name>.cr.cloud.ru/logistics-mcp:1.0.3
```

### 2. Создание MCP-сервера в Evolution

1. AI Factory → AI Agents → MCP-серверы → Создать
2. Источник: Artifact Registry
3. Образ: `logistics-mcp:1.0.3`
4. Порт: `8000`
5. Переменные окружения: настроить по необходимости

## 📊 Метрики

Сервер экспортирует Prometheus метрики:

- `logistics_api_calls_total` — количество вызовов API провайдеров
  - Labels: `provider` (cdek/pochta/dellin), `status` (success/error/timeout)

## 🏗 Архитектура

```
logistics-mcp/
├── mcp_instance.py      # Единый экземпляр FastMCP
├── server.py            # Точка входа
├── metrics.py           # Prometheus метрики
├── tools/
│   ├── aggregator.py    # compare_logistics
│   ├── cdek.py          # СДЭК API + create_cdek_order
│   ├── pochta.py        # Почта России API + create_pochta_order
│   ├── dellin.py        # Деловые Линии API + create_dellin_order
│   ├── evolution_client.py  # Evolution FM + explain_logistics_choice
│   └── utils.py         # Утилиты
├── pyproject.toml       # Зависимости
├── Dockerfile           # Docker образ
├── env_options.json     # Конфигурация Cloud.ru
└── mcp-server-catalog.yaml  # Каталог MCP
```

## 📄 Лицензия

MIT License

---

Разработано для хакатона Cloud.ru MCP 2024
