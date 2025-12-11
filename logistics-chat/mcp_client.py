"""MCP Client для вызова инструментов через официальный MCP SDK."""

import os
import asyncio
from typing import Any

from mcp.client.streamable_http import streamablehttp_client
from mcp import ClientSession

MCP_SERVER_URL = os.getenv("MCP_SERVER_URL", "http://localhost:8000/mcp")


class MCPClient:
    """Клиент MCP с использованием официального SDK."""

    def __init__(self, base_url: str | None = None):
        self.base_url = base_url or MCP_SERVER_URL
        # Убедимся что URL заканчивается на /mcp
        if not self.base_url.endswith("/mcp"):
            self.base_url = self.base_url.rstrip("/") + "/mcp"
        
        self._session: ClientSession | None = None
        self._read_stream = None
        self._write_stream = None

    async def _ensure_session(self):
        """Создать сессию если её нет."""
        if self._session is None:
            # Создаём новую сессию для каждого вызова (stateless)
            pass
        return self._session

    async def call_tool(self, tool_name: str, arguments: dict[str, Any]) -> dict:
        """Вызвать инструмент MCP-сервера."""
        try:
            async with streamablehttp_client(self.base_url) as (read_stream, write_stream, _):
                async with ClientSession(read_stream, write_stream) as session:
                    # Инициализируем соединение
                    await session.initialize()
                    
                    # Вызываем инструмент
                    result = await session.call_tool(tool_name, arguments)
                    
                    # Извлекаем текст из результата
                    text_content = ""
                    structured_content = None
                    
                    for item in result.content:
                        if hasattr(item, 'text'):
                            # Пробуем распарсить как JSON для извлечения текста
                            try:
                                import json
                                parsed = json.loads(item.text)
                                if isinstance(parsed, dict):
                                    # Извлекаем текст из content
                                    if 'content' in parsed:
                                        for c in parsed['content']:
                                            if c.get('type') == 'text':
                                                text_content += c.get('text', '')
                                    # Сохраняем structured_content
                                    if 'structured_content' in parsed:
                                        structured_content = parsed['structured_content']
                                else:
                                    text_content += item.text
                            except (json.JSONDecodeError, TypeError):
                                text_content += item.text
                    
                    is_error = result.isError if hasattr(result, 'isError') else False
                    
                    return {
                        "success": not is_error,
                        "content": text_content,
                        "structured": structured_content,
                        "is_error": is_error
                    }
                    
        except Exception as e:
            return {
                "success": False,
                "error": f"MCP Error: {str(e)}"
            }

    async def list_tools(self) -> list[dict]:
        """Получить список доступных инструментов."""
        try:
            async with streamablehttp_client(self.base_url) as (read_stream, write_stream, _):
                async with ClientSession(read_stream, write_stream) as session:
                    await session.initialize()
                    result = await session.list_tools()
                    
                    tools = []
                    for tool in result.tools:
                        tools.append({
                            "name": tool.name,
                            "description": tool.description if hasattr(tool, 'description') else ""
                        })
                    return tools
                    
        except Exception as e:
            print(f"List tools error: {e}")
            return []


# Описания инструментов для LLM (OpenAI function calling format)
TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "compare_logistics",
            "description": "Сравнить цены доставки у всех провайдеров (СДЭК, Почта России, Деловые Линии). Возвращает таблицу с ценами, сроками и пометками 'дешевый/быстрый/рекомендуемый'. НЕ придумывай индексы — если пользователь не дал индекс, нужно его запросить.",
            "parameters": {
                "type": "object",
                "properties": {
                    "city_from": {
                        "type": "string",
                        "description": "Город отправления (ровно как сказал пользователь; если не дал — уточни)"
                    },
                    "zip_from": {
                        "type": "string",
                        "description": "Почтовый индекс отправления, строго 6 цифр. Не подставляй 101000 по умолчанию, если пользователь не подтвердил."
                    },
                    "city_to": {
                        "type": "string",
                        "description": "Город назначения (ровно как сказал пользователь; если не дал — уточни)"
                    },
                    "zip_to": {
                        "type": "string",
                        "description": "Почтовый индекс назначения, строго 6 цифр. Не подставляй 190000 по умолчанию, если пользователь не подтвердил."
                    },
                    "weight_kg": {
                        "type": "number",
                        "description": "Фактический вес груза в килограммах (число, например 2.3). Не округляй без подтверждения."
                    }
                },
                "required": ["city_from", "zip_from", "city_to", "zip_to", "weight_kg"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "create_cdek_order",
            "description": "Создать заказ на доставку через СДЭК. Нужны подтвержденные города и контакты. В тестовом режиме возвращает демо-номер накладной.",
            "parameters": {
                "type": "object",
                "properties": {
                    "city_from": {
                        "type": "string",
                        "description": "Город отправления. Уточни, если не указан."
                    },
                    "city_to": {
                        "type": "string",
                        "description": "Город назначения. Уточни, если не указан."
                    },
                    "sender_name": {
                        "type": "string",
                        "description": "ФИО отправителя (полностью)."
                    },
                    "receiver_name": {
                        "type": "string",
                        "description": "ФИО получателя (полностью)."
                    },
                    "receiver_phone": {
                        "type": "string",
                        "description": "Телефон получателя в формате +7XXXXXXXXXX. Не выдумывай, запроси, если нет."
                    }
                },
                "required": ["city_from", "city_to", "sender_name", "receiver_name", "receiver_phone"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "create_pochta_order",
            "description": "Создать отправление через Почту России. Нужны точные индексы и полный адрес получателя. В тестовом режиме возвращает демо-номер отправления.",
            "parameters": {
                "type": "object",
                "properties": {
                    "zip_from": {
                        "type": "string",
                        "description": "Индекс отправления (строго 6 цифр). Не подставляй по умолчанию — запроси, если не указан."
                    },
                    "zip_to": {
                        "type": "string",
                        "description": "Индекс назначения (строго 6 цифр). Не подставляй по умолчанию — запроси, если не указан."
                    },
                    "sender_name": {
                        "type": "string",
                        "description": "ФИО отправителя (полностью)."
                    },
                    "receiver_name": {
                        "type": "string",
                        "description": "ФИО получателя (полностью)."
                    },
                    "receiver_phone": {
                        "type": "string",
                        "description": "Телефон получателя (формат +7XXXXXXXXXX)."
                    },
                    "receiver_address": {
                        "type": "string",
                        "description": "Полный адрес получателя: улица, дом, квартира/офис. Обязателен, не выдумывать."
                    }
                },
                "required": ["zip_from", "zip_to", "sender_name", "receiver_name", "receiver_phone", "receiver_address"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "create_dellin_order",
            "description": "Создать заявку на перевозку через Деловые Линии. Требуются подтвержденные города и контакты. В тестовом режиме возвращает демо-номер заявки.",
            "parameters": {
                "type": "object",
                "properties": {
                    "city_from": {
                        "type": "string",
                        "description": "Город отправления (как сказал пользователь; при отсутствии спроси)."
                    },
                    "city_to": {
                        "type": "string",
                        "description": "Город назначения (как сказал пользователь; при отсутствии спроси)."
                    },
                    "sender_name": {
                        "type": "string",
                        "description": "ФИО или название компании отправителя (не сокращать)."
                    },
                    "sender_phone": {
                        "type": "string",
                        "description": "Телефон отправителя (формат +7XXXXXXXXXX, запроси если не дан)."
                    },
                    "receiver_name": {
                        "type": "string",
                        "description": "ФИО или название компании получателя (не сокращать)."
                    },
                    "receiver_phone": {
                        "type": "string",
                        "description": "Телефон получателя (формат +7XXXXXXXXXX, запроси если не дан)."
                    },
                    "cargo_description": {
                        "type": "string",
                        "description": "Описание груза (при наличии; если нет — можно пропустить)."
                    }
                },
                "required": ["city_from", "city_to", "sender_name", "sender_phone", "receiver_name", "receiver_phone"]
            }
        }
    }
]
