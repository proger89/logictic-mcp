# 🚀 Инструкция по развертыванию на Cloud.ru

Пошаговая инструкция для развертывания Universal Logistics MCP на платформе Cloud.ru.

## Предварительные требования

- Аккаунт Cloud.ru с доступом к AI Factory и Artifact Registry
- Docker Desktop установлен и запущен
- PowerShell (Windows) или Bash (Linux/Mac)

## Шаг 1: Создание реестра в Artifact Registry

1. Войдите в [личный кабинет Cloud.ru](https://console.cloud.ru)
2. Перейдите в **Evolution** → **Artifact Registry**
3. Нажмите **Создать реестр**
4. Укажите параметры:
   - **Название**: `logistics-registry` (или любое другое)
   - **Тип доступа**: Приватный (рекомендуется)
   - **Тариф**: Базовый
5. Нажмите **Создать**
6. Скопируйте URI реестра (формат: `logistics-registry.cr.cloud.ru`)

## Шаг 2: Получение ключей доступа

1. В личном кабинете Cloud.ru → **Настройки** → **Ключи доступа**
2. Нажмите **Создать ключ**
3. Скопируйте и сохраните:
   - **Key ID** (логин для docker login)
   - **Key Secret** (пароль для docker login)

⚠️ **Важно**: Key Secret показывается только один раз!

## Шаг 3: Сборка и загрузка Docker-образа

### Вариант A: Автоматический скрипт (PowerShell)

```powershell
cd logistics-mcp

.\scripts\build_and_push.ps1 `
    -RegistryName "logistics-registry" `
    -KeyId "ваш_key_id" `
    -KeySecret "ваш_key_secret" `
    -ImageTag "1.0.0"
```

### Вариант B: Ручные команды

```powershell
# Перейти в директорию проекта
cd logistics-mcp

# Сборка образа
docker build -t logistics-mcp:1.0.0 .

# Вход в реестр
docker login logistics-registry.cr.cloud.ru -u <key_id> -p <key_secret>

# Тегирование образа
docker tag logistics-mcp:1.0.0 logistics-registry.cr.cloud.ru/logistics-mcp:1.0.0

# Загрузка образа
docker push logistics-registry.cr.cloud.ru/logistics-mcp:1.0.0
```

### Решение проблем с загрузкой (Windows)

Если возникает ошибка при `docker push`, добавьте в файл 
`C:\ProgramData\docker\config\daemon.json`:

```json
{
  "allow-nondistributable-artifacts": ["logistics-registry.cr.cloud.ru"]
}
```

И перезапустите Docker Desktop.

## Шаг 4: Создание MCP-сервера в Evolution

1. В личном кабинете Cloud.ru перейдите:
   **AI Factory** → **AI Agents** → **MCP-серверы**

2. Нажмите **Создать MCP-сервер**

3. Заполните параметры:
   - **Название**: `logistics-mcp`
   - **Описание**: Агрегатор логистических сервисов

4. **Источник образа**:
   - Выберите вкладку **Artifact Registry**
   - Выберите реестр `logistics-registry`
   - Выберите образ `logistics-mcp:1.0.0`

5. **Порт контейнера**: `8000`

6. **Переменные окружения** (обычные):
   - `PORT` = `8000`

7. **Переменные с секретом** (опционально):
   - `CDEK_ACCOUNT` - ваш Account ID СДЭК (или оставить пустым для тестовых)
   - `CDEK_PASSWORD` - ваш Password СДЭК
   - `DELLIN_APPKEY` - ваш AppKey Деловых Линий
   - `EVOLUTION_API_KEY` - ваш API Key Evolution Foundation Models

8. Нажмите **Создать**

9. Дождитесь статуса **Запущен** (обычно 1-2 минуты)

## Шаг 5: Проверка работы

После запуска MCP-сервер будет доступен для подключения к AI-агентам.

### Тестовый запрос через агента:

```
Сравни цены доставки из Москвы (101000) в Казань (420000), вес 2 кг
```

Ожидаемый ответ — таблица с ценами от СДЭК, Почты России и (опционально) Деловых Линий.

## Переменные окружения

| Переменная | Обязательная | Описание |
|------------|--------------|----------|
| `PORT` | Нет | Порт сервера (по умолчанию 8000) |
| `CDEK_ACCOUNT` | Нет | СДЭК Account ID (есть fallback к тестовым) |
| `CDEK_PASSWORD` | Нет | СДЭК Password (есть fallback к тестовым) |
| `DELLIN_APPKEY` | Нет | Деловые Линии AppKey (без него провайдер пропускается) |
| `EVOLUTION_API_KEY` | Нет | Evolution FM API Key (для AI-объяснений) |

## Troubleshooting

### Сервер не запускается

1. Проверьте логи MCP-сервера в UI Cloud.ru
2. Убедитесь, что порт 8000 указан правильно
3. Проверьте, что образ успешно загружен в Artifact Registry

### Ошибка "docker push"

1. Проверьте правильность Key ID и Key Secret
2. Убедитесь, что реестр создан
3. Добавьте реестр в `allow-nondistributable-artifacts` (Windows)

### СДЭК возвращает ошибку

- Тестовые ключи работают только с тестовым API (`api.edu.cdek.ru`)
- Для production нужны реальные ключи и API (`api.cdek.ru`)

### Деловые Линии не работают

- Убедитесь, что `DELLIN_APPKEY` установлен в переменных окружения
- Проверьте валидность ключа на [dev.dellin.ru](https://dev.dellin.ru)

---

## Поддержка

При возникновении проблем:
1. Проверьте логи MCP-сервера в Cloud.ru
2. Убедитесь в корректности всех переменных окружения
3. Попробуйте пересоздать MCP-сервер с нуля

