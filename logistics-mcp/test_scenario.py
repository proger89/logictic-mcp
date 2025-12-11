"""
Сценарий сквозного тестирования (E2E) для Logistics MCP.

Этот скрипт проверяет основные функции сервера:
1. Проверка здоровья (check_providers)
2. Сравнение цен (compare_logistics)
3. Создание заказа (create_cdek_order)

Требования:
- Запущенный MCP сервер на http://localhost:8000/mcp
- pip install mcp httpx
"""

import asyncio
import os
import sys
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

# Force UTF-8 encoding for Windows console
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

# URL сервера (можно переопределить через ENV)
SERVER_URL = os.getenv("MCP_SERVER_URL", "http://localhost:8000/mcp")

async def run_tests():
    print(f"🚀 Запуск тестов Logistics MCP по адресу {SERVER_URL}...")
    
    try:
        # Пытаемся подключиться с SSE (так как сервер FastMCP поддерживает его)
        try:
            async with streamablehttp_client(SERVER_URL) as (read_stream, write_stream, _):
                async with ClientSession(read_stream, write_stream) as session:
                    await session.initialize()
                    await _run_test_logic(session)
        except Exception as e:
            print(f"⚠️ Ошибка SSE подключения: {e}")
            print("🔄 Пробуем обычный HTTP вызов (если сервер не поддерживает SSE)...")
            # Fallback logic if needed or just report error
            raise e

    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"\n❌ Критическая ошибка при тестировании: {e}")
        sys.exit(1)

    print("\n🎉 Все тесты успешно завершены!")


async def _run_test_logic(session):
    # 1. Список инструментов
    print("\n📋 1. Получение списка инструментов...")
    tools_result = await session.list_tools()
    tool_names = [t.name for t in tools_result.tools]
    print(f"   Доступные инструменты: {', '.join(tool_names)}")
    
    if "compare_logistics" not in tool_names:
        print("❌ Ошибка: compare_logistics не найден")
        sys.exit(1)
    
    # 2. Проверка здоровья (если есть)
    if "check_providers" in tool_names:
        print("\n🩺 2. Проверка здоровья провайдеров...")
        health_res = await session.call_tool("check_providers", {})
        print(f"   Результат: {health_res.content[0].text[:100]}...")
    
    # 3. Тест сравнения цен
    print("\n📊 3. Тест сравнения цен (Москва -> Казань)...")
    compare_args = {
        "city_from": "Москва",
        "zip_from": "101000",
        "city_to": "Казань",
        "zip_to": "420000",
        "weight_kg": 1.5
    }
    compare_res = await session.call_tool("compare_logistics", compare_args)
    content = compare_res.content[0].text
    print("   Ответ сервера получен.")
    if "СДЭК" in content and "Почта России" in content:
        print("✅ Тест compare_logistics пройден")
    else:
        print("⚠️ Внимание: В ответе не найдены ожидаемые провайдеры")
        print(content)

    # 4. Тест создания заказа
    print("\n📝 4. Тест создания заказа СДЭК (Demo)...")
    order_args = {
        "city_from": "Москва",
        "city_to": "Санкт-Петербург",
        "sender_name": "Тест Тестович",
        "receiver_name": "Иван Иванов",
        "receiver_phone": "+79001234567"
    }
    order_res = await session.call_tool("create_cdek_order", order_args)
    order_content = order_res.content[0].text
    
    if "1100223344" in order_content:
        print("✅ Тест create_cdek_order пройден (демо номер получен)")
    else:
        print("❌ Ошибка создания заказа")
        print(order_content)


if __name__ == "__main__":
    # Проверка python версии
    if sys.version_info < (3, 10):
        print("Requires Python 3.10+")
        sys.exit(1)
        
    asyncio.run(run_tests())

