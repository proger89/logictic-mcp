"""Клиент Evolution Foundation Models для генерации объяснений."""

import json
import httpx
from fastmcp import Context
from pydantic import Field
from mcp.types import TextContent

from mcp_instance import mcp
from tools.utils import ToolResult, get_env

# Базовый URL Evolution Foundation Models
DEFAULT_BASE_URL = "https://foundation-models.api.cloud.ru/v1"

# JSON Schema для структурированного ответа
RECOMMENDATION_SCHEMA = {
    "name": "logistics_recommendation",
    "strict": True,
    "schema": {
        "type": "object",
        "properties": {
            "recommendation": {
                "type": "string",
                "description": "Краткая рекомендация какого провайдера выбрать"
            },
            "reasoning": {
                "type": "string",
                "description": "Обоснование выбора (2-3 предложения)"
            },
            "best_for_speed": {
                "type": "string",
                "description": "Какой провайдер лучше если важна скорость"
            },
            "best_for_price": {
                "type": "string",
                "description": "Какой провайдер лучше если важна цена"
            },
            "tip": {
                "type": "string",
                "description": "Дополнительный совет по доставке"
            }
        },
        "required": ["recommendation", "reasoning", "best_for_speed", "best_for_price", "tip"],
        "additionalProperties": False
    }
}


async def call_evolution_chat_structured(
    messages: list[dict],
    model: str = "ai-sage/GigaChat3-10B-A1.8B",
    temperature: float = 0.7,
    max_tokens: int = 1024
) -> dict | None:
    """
    Вызов Evolution Foundation Models API с Structured Output.
    
    Args:
        messages: Список сообщений в формате OpenAI
        model: Название модели
        temperature: Температура генерации
        max_tokens: Максимальное количество токенов
        
    Returns:
        Структурированный ответ (dict) или None при ошибке
    """
    api_key = get_env("EVOLUTION_API_KEY")
    base_url = get_env("EVOLUTION_BASE_URL", DEFAULT_BASE_URL)
    
    if not api_key:
        return None
    
    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(
                f"{base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": model,
                    "messages": messages,
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                    "response_format": {
                        "type": "json_schema",
                        "json_schema": RECOMMENDATION_SCHEMA
                    }
                }
            )
            
            if resp.status_code == 200:
                data = resp.json()
                choices = data.get("choices", [])
                if choices:
                    content = choices[0].get("message", {}).get("content", "")
                    # Парсим JSON из ответа
                    try:
                        return json.loads(content)
                    except json.JSONDecodeError:
                        return None
            
            return None
            
    except Exception:
        return None


@mcp.tool(
    name="explain_logistics_choice",
    description="""🤖 Сгенерировать объяснение выбора тарифа с помощью LLM.

Использует Evolution Foundation Models со Structured Output для генерации 
структурированного объяснения результатов сравнения логистических тарифов.

Возвращает:
- Рекомендацию провайдера
- Обоснование выбора
- Лучший вариант по скорости
- Лучший вариант по цене
- Дополнительный совет

Требует установленную переменную окружения EVOLUTION_API_KEY.
"""
)
async def explain_logistics_choice(
    comparison_results: str = Field(
        ...,
        description="JSON строка с результатами сравнения от compare_logistics"
    ),
    ctx: Context = None
) -> ToolResult:
    """
    🤖 Сгенерировать объяснение выбора тарифа.
    
    Args:
        comparison_results: JSON с результатами сравнения
        ctx: Контекст для логирования
        
    Returns:
        ToolResult: Структурированное объяснение с рекомендациями
    """
    await ctx.info("🤖 Генерируем структурированное объяснение с помощью LLM...")
    await ctx.report_progress(progress=10, total=100)
    
    api_key = get_env("EVOLUTION_API_KEY")
    if not api_key:
        await ctx.warning("⚠️ EVOLUTION_API_KEY не установлен")
        return ToolResult(
            content=[TextContent(
                type="text",
                text="⚠️ Для генерации объяснений требуется EVOLUTION_API_KEY.\n\n"
                     "Установите переменную окружения EVOLUTION_API_KEY для использования "
                     "Evolution Foundation Models."
            )],
            structured_content={"error": "API key not set"},
            meta={}
        )
    
    # Парсим результаты
    try:
        results = json.loads(comparison_results)
    except json.JSONDecodeError:
        await ctx.error("❌ Неверный формат JSON")
        return ToolResult(
            content=[TextContent(
                type="text",
                text="❌ Ошибка: неверный формат JSON в comparison_results"
            )],
            structured_content={"error": "Invalid JSON"},
            meta={}
        )
    
    await ctx.report_progress(progress=30, total=100)
    
    # Формируем промпт
    route = results.get("route", {})
    from_city = route.get("from", {}).get("city", "?")
    to_city = route.get("to", {}).get("city", "?")
    weight = results.get("weight_kg", "?")
    providers = results.get("results", [])
    best = results.get("best_provider", "")
    best_price = results.get("best_price", "")
    
    providers_info = "\n".join([
        f"- {p.get('provider')}: {p.get('price')}₽, срок {p.get('days')} дн., тариф {p.get('tariff')}"
        for p in providers
    ])
    
    prompt = f"""Проанализируй результаты сравнения тарифов доставки и дай структурированную рекомендацию.

Маршрут: {from_city} → {to_city}
Вес груза: {weight} кг

Результаты сравнения:
{providers_info}

Лучший по цене: {best} ({best_price}₽)

Заполни все поля структуры на русском языке, кратко и по делу."""

    messages = [
        {"role": "system", "content": "Ты - эксперт по логистике и доставке грузов в России. Отвечай кратко и структурированно."},
        {"role": "user", "content": prompt}
    ]
    
    await ctx.info("📡 Отправляем запрос к Evolution Foundation Models (Structured Output)...")
    await ctx.report_progress(progress=50, total=100)
    
    response = await call_evolution_chat_structured(messages)
    
    await ctx.report_progress(progress=90, total=100)
    
    if response:
        await ctx.info("✅ Структурированное объяснение сгенерировано")
        
        # Форматируем красивый вывод
        result_text = f"""### 🤖 AI-рекомендация по доставке

**📦 Рекомендация:** {response.get('recommendation', 'Нет данных')}

**💡 Обоснование:**
{response.get('reasoning', 'Нет данных')}

---

| Критерий | Лучший провайдер |
|----------|------------------|
| 🚀 Скорость | {response.get('best_for_speed', 'Нет данных')} |
| 💰 Цена | {response.get('best_for_price', 'Нет данных')} |

---

**💬 Совет:** {response.get('tip', 'Нет данных')}

---
*Сгенерировано с помощью Evolution Foundation Models (Structured Output)*
"""
    else:
        await ctx.warning("⚠️ Не удалось получить ответ от LLM")
        result_text = f"""### 💡 Базовая рекомендация

На основе сравнения тарифов, **{best}** предлагает лучшую цену ({best_price}₽) 
для доставки из {from_city} в {to_city}.

При выборе также учитывайте:
- Срок доставки (если важна скорость)
- Надежность провайдера
- Наличие пунктов выдачи в вашем городе

*Не удалось подключиться к Evolution Foundation Models для расширенного анализа.*
"""
        response = {
            "recommendation": best,
            "reasoning": "Базовая рекомендация на основе цены",
            "best_for_speed": "Не определено",
            "best_for_price": best,
            "tip": "Учитывайте сроки и надежность провайдера"
        }
    
    await ctx.report_progress(progress=100, total=100)
    
    return ToolResult(
        content=[TextContent(type="text", text=result_text)],
        structured_content={
            "recommendation": response.get("recommendation"),
            "reasoning": response.get("reasoning"),
            "best_for_speed": response.get("best_for_speed"),
            "best_for_price": response.get("best_for_price"),
            "tip": response.get("tip"),
            "used_llm": bool(response and response.get("recommendation") != best)
        },
        meta={"model": "ai-sage/GigaChat3-10B-A1.8B", "structured_output": True}
    )
