"""AI Agent с поддержкой tool calling через Evolution Foundation Models."""

import os
import json
import httpx
from typing import AsyncGenerator
from dotenv import load_dotenv

from mcp_client import MCPClient, TOOLS_SCHEMA

load_dotenv()

# Настройки API
EVOLUTION_API_KEY = os.getenv("EVOLUTION_API_KEY")
EVOLUTION_BASE_URL = os.getenv("EVOLUTION_BASE_URL", "https://foundation-models.api.cloud.ru/v1")
EVOLUTION_MODEL = os.getenv("EVOLUTION_MODEL", "MiniMaxAI/MiniMax-M2")

# Системный промпт
SYSTEM_PROMPT = """Ты — AI-ассистент по логистике. Твоя задача — помогать пользователям сравнивать цены доставки и создавать заказы у разных провайдеров.

# Доступные инструменты:
- compare_logistics — сравнение цен СДЭК, Почты России и Деловых Линий (возвращает готовую таблицу с ценами, сроками и рекомендациями)
- create_cdek_order — создание заказа в СДЭК
- create_pochta_order — создание отправления Почты России
- create_dellin_order — создание заявки Деловых Линий

# Правила:
1. При сравнении цен обязательно уточни: город отправления, индекс, город назначения, индекс, вес груза.
2. ВАЖНО: Если пользователь не указал индексы, СПРОСИ их. Не используй дефолтные индексы (101000/190000) без явного подтверждения пользователя, так как от индекса зависит точность расчета Почты России.
3. Для создания заказов всегда запрашивай полные данные: ФИО отправителя и получателя, телефоны, полный адрес получателя (для Почты России).
4. Инструмент `compare_logistics` возвращает готовую таблицу. Не пересказывай её содержимое текстом, просто предложи оформить заказ.
5. Отвечай на русском языке, вежливо и по делу.

# Примеры индексов (для справки, не подставляй автоматически):
- Москва: 101000
- Санкт-Петербург: 190000
- Казань: 420000
"""


class LogisticsAgent:
    """AI-агент для логистики с поддержкой tool calling."""
    
    def __init__(self):
        self.mcp_client = MCPClient()
        self.conversation_history: list[dict] = []
    
    def reset_conversation(self):
        """Сбросить историю разговора."""
        self.conversation_history = []
    
    async def _call_llm(
        self,
        messages: list[dict],
        tools: list[dict] | None = None
    ) -> dict:
        """
        Вызвать LLM через Evolution Foundation Models API.
        
        Args:
            messages: История сообщений
            tools: Описания доступных инструментов
            
        Returns:
            Ответ от LLM
        """
        if not EVOLUTION_API_KEY:
            return {
                "error": "EVOLUTION_API_KEY не установлен. Проверьте файл .env"
            }
        
        payload = {
            "model": EVOLUTION_MODEL,
            "messages": messages,
            "temperature": 0.5,  # Снижаем температуру для большей четкости
            "max_tokens": 2048
        }
        
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"
        
        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                response = await client.post(
                    f"{EVOLUTION_BASE_URL}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {EVOLUTION_API_KEY}",
                        "Content-Type": "application/json"
                    },
                    json=payload
                )
                
                if response.status_code == 200:
                    return response.json()
                else:
                    return {
                        "error": f"API Error {response.status_code}: {response.text}"
                    }
                    
        except httpx.TimeoutException:
            return {"error": "Таймаут запроса к LLM"}
        except Exception as e:
            return {"error": str(e)}
    
    def _normalize_arguments(self, tool_name: str, arguments: dict) -> dict:
        """
        Нормализовать типы аргументов для инструмента.
        
        LLM иногда передает почтовые индексы как числа, но API ожидает строки.
        
        Args:
            tool_name: Имя инструмента
            arguments: Исходные аргументы
            
        Returns:
            Аргументы с правильными типами
        """
        # Поля, которые должны быть строками
        string_fields = {
            "zip_from", "zip_to",  # Почтовые индексы
            "city_from", "city_to",  # Города
            "sender_name", "receiver_name",  # ФИО
            "sender_phone", "receiver_phone",  # Телефоны
            "receiver_address", "cargo_description",  # Адреса и описания
            "comparison_results"  # JSON для explain
        }
        
        normalized = {}
        for key, value in arguments.items():
            if key in string_fields and value is not None:
                # Преобразуем в строку
                normalized[key] = str(value)
            else:
                normalized[key] = value
        
        return normalized
    
    async def _execute_tool_call(self, tool_call: dict) -> str:
        """
        Выполнить вызов инструмента.
        
        Args:
            tool_call: Информация о вызове инструмента от LLM
            
        Returns:
            Результат выполнения инструмента
        """
        function = tool_call.get("function", {})
        tool_name = function.get("name", "")
        
        try:
            arguments = json.loads(function.get("arguments", "{}"))
        except json.JSONDecodeError:
            return f"Ошибка парсинга аргументов для {tool_name}"
        
        # Нормализуем типы аргументов (LLM может передать int вместо str)
        arguments = self._normalize_arguments(tool_name, arguments)
        
        # Вызываем инструмент через MCP
        result = await self.mcp_client.call_tool(tool_name, arguments)
        
        if result.get("success"):
            return result.get("content", "Инструмент выполнен успешно")
        else:
            return f"Ошибка: {result.get('error', 'Неизвестная ошибка')}"
    
    async def chat(self, user_message: str) -> AsyncGenerator[str, None]:
        """
        Обработать сообщение пользователя и вернуть ответ.
        
        Args:
            user_message: Сообщение от пользователя
            
        Yields:
            Части ответа (для стриминга)
        """
        # Добавляем сообщение пользователя
        self.conversation_history.append({
            "role": "user",
            "content": user_message
        })
        
        # Формируем сообщения для LLM
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT}
        ] + self.conversation_history
        
        # Первый вызов LLM с инструментами
        yield "🤔 Анализирую запрос...\n\n"
        
        response = await self._call_llm(messages, TOOLS_SCHEMA)
        
        if "error" in response:
            error_msg = f"❌ Ошибка: {response['error']}"
            self.conversation_history.append({
                "role": "assistant",
                "content": error_msg
            })
            yield error_msg
            return
        
        choices = response.get("choices", [])
        if not choices:
            yield "❌ Пустой ответ от LLM"
            return
        
        message = choices[0].get("message", {})
        tool_calls = message.get("tool_calls", [])
        
        # Если есть вызовы инструментов
        if tool_calls:
            # Добавляем ответ ассистента с tool_calls
            self.conversation_history.append({
                "role": "assistant",
                "content": message.get("content", ""),
                "tool_calls": tool_calls
            })
            
            # Выполняем каждый инструмент
            for tool_call in tool_calls:
                tool_name = tool_call.get("function", {}).get("name", "")
                tool_id = tool_call.get("id", "")
                
                yield f"🔧 Вызываю инструмент: **{tool_name}**...\n\n"
                
                # Выполняем инструмент
                tool_result = await self._execute_tool_call(tool_call)
                
                # Добавляем результат в историю
                self.conversation_history.append({
                    "role": "tool",
                    "tool_call_id": tool_id,
                    "content": tool_result
                })
                
                yield f"{tool_result}\n\n"
            
            # Второй вызов LLM для формирования финального ответа
            yield "💬 Формирую ответ...\n\n"
            
            messages = [
                {"role": "system", "content": SYSTEM_PROMPT}
            ] + self.conversation_history
            
            final_response = await self._call_llm(messages)
            
            if "error" in final_response:
                yield f"❌ Ошибка: {final_response['error']}"
                return
            
            final_choices = final_response.get("choices", [])
            if final_choices:
                final_message = final_choices[0].get("message", {})
                final_content = final_message.get("content", "")
                
                self.conversation_history.append({
                    "role": "assistant",
                    "content": final_content
                })
                
                yield f"---\n\n{final_content}"
            
        else:
            # Просто текстовый ответ без инструментов
            content = message.get("content", "")
            self.conversation_history.append({
                "role": "assistant",
                "content": content
            })
            yield content
