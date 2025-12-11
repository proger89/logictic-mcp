"""Локальный MCP сервер Universal Logistics для простого HTTP-клиента."""

import os
from dotenv import load_dotenv, find_dotenv
from opentelemetry import trace

from mcp_instance import mcp

load_dotenv(find_dotenv())

PORT = int(os.getenv("PORT", "8000"))
HOST = os.getenv("HOST", "0.0.0.0")

tracer = trace.get_tracer(__name__)

# Импортируем инструменты для регистрации
from tools import aggregator, cdek, pochta, dellin, evolution_client  # noqa: F401, E402


@mcp.prompt()
def logistics_prompt(city_from: str = "", city_to: str = "") -> str:
    """Промпт для расчета логистики."""
    return f"""Рассчитай стоимость доставки из {city_from or 'города отправления'} в {city_to or 'город назначения'}.
Используй инструмент compare_logistics (города, индексы, вес)."""


def main():
    """Запуск MCP сервера с простым HTTP транспортом."""
    print("=" * 60)
    print("🚚 ЗАПУСК UNIVERSAL LOGISTICS MCP (HTTP)")
    print("=" * 60)
    print(f"🚀 MCP Server (HTTP): http://{HOST}:{PORT}/mcp")
    print("📦 Провайдеры: СДЭК, Почта России, Деловые Линии")
    print("=" * 60)

    # Простой HTTP транспорт (без SSE)
    mcp.run(
        transport="sse",
        host=HOST,
        port=PORT,
    )


if __name__ == "__main__":
    main()

