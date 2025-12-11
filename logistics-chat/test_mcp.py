# -*- coding: utf-8 -*-
"""Тестовый скрипт для проверки подключения к MCP-серверу через официальный SDK."""

import asyncio
import sys
import io

# Fix Windows console encoding
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

from dotenv import load_dotenv

load_dotenv()

from mcp_client import MCPClient


async def main():
    print("[TEST] Тестирование подключения к MCP-серверу (официальный SDK)...")
    print("=" * 60)
    
    client = MCPClient("http://localhost:8000/mcp")
    
    # Тест 1: Список инструментов
    print("\n[INFO] Получаю список инструментов...")
    try:
        tools = await client.list_tools()
        
        if tools:
            print(f"[OK] Найдено {len(tools)} инструментов:")
            for tool in tools:
                print(f"   - {tool.get('name')}: {tool.get('description', '')[:60]}...")
        else:
            print("[WARN] Список инструментов пуст")
    except Exception as e:
        print(f"[ERROR] Ошибка получения списка: {e}")
    
    # Тест 2: Вызов compare_logistics
    print("\n[INFO] Тестирую compare_logistics...")
    try:
        result = await client.call_tool("compare_logistics", {
            "city_from": "Москва",
            "zip_from": "101000",
            "city_to": "Казань",
            "zip_to": "420000",
            "weight_kg": 2.0
        })
        
        if result.get("success"):
            print("[OK] Результат:")
            content = result.get("content", "")
            # Ограничим вывод
            print(content[:1000] if len(content) > 1000 else content)
        else:
            print(f"[ERROR] Ошибка: {result.get('error')}")
    except Exception as e:
        print(f"[ERROR] Исключение: {e}")
    
    # Тест 3: Создание демо-заказа СДЭК
    print("\n[INFO] Тестирую create_cdek_order...")
    try:
        result = await client.call_tool("create_cdek_order", {
            "city_from": "Москва",
            "city_to": "Казань",
            "sender_name": "Иванов Иван",
            "receiver_name": "Петров Петр",
            "receiver_phone": "+79001234567"
        })
        
        if result.get("success"):
            print("[OK] Результат:")
            content = result.get("content", "")
            print(content[:500] if len(content) > 500 else content)
        else:
            print(f"[ERROR] Ошибка: {result.get('error')}")
    except Exception as e:
        print(f"[ERROR] Исключение: {e}")
    
    print("\n" + "=" * 60)
    print("[DONE] Тестирование завершено!")


if __name__ == "__main__":
    asyncio.run(main())
