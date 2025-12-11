"""MCP сервер Universal Logistics - агрегатор логистических сервисов."""

# Standard library
import os

# Third-party
from dotenv import load_dotenv, find_dotenv

# Load environment variables
load_dotenv(find_dotenv())

from opentelemetry import trace

# Импортируем единый экземпляр FastMCP
from mcp_instance import mcp

# Константы
PORT = int(os.getenv("PORT", "8000"))
HOST = os.getenv("HOST", "0.0.0.0")

# OpenTelemetry tracer
tracer = trace.get_tracer(__name__)


def init_tracing():
    """Инициализация OpenTelemetry для трейсинга."""
    # Базовая инициализация - можно расширить при необходимости
    pass


init_tracing()


# Импортируем инструменты для регистрации
from tools import aggregator, cdek, pochta, dellin, evolution_client, system  # noqa: F401, E402


# Опциональный промпт для демонстрации
@mcp.prompt()
def logistics_prompt(city_from: str = "", city_to: str = "") -> str:
    """Промпт для расчета логистики."""
    return f"""Рассчитай стоимость доставки из {city_from or 'города отправления'} в {city_to or 'город назначения'}.
    
Для расчета используй инструмент compare_logistics, передав:
- Названия городов
- Почтовые индексы (6 цифр)
- Вес груза в килограммах

Результат будет представлен в виде таблицы с ценами и сроками от разных провайдеров."""


def main():
    """Запуск MCP сервера с HTTP транспортом."""
    print("=" * 60)
    print("🚚 ЗАПУСК UNIVERSAL LOGISTICS MCP")
    print("=" * 60)
    print(f"🚀 MCP Server: http://{HOST}:{PORT}/mcp")
    print("📦 Провайдеры: СДЭК, Почта России, Деловые Линии")
    print("=" * 60)
    
    # Запускаем MCP сервер с streamable-http транспортом
    mcp.run(
        transport="streamable-http",
        host=HOST,
        port=PORT,
        stateless_http=True
    )


if __name__ == "__main__":
    main()

