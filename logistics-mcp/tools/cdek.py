"""СДЭК: Расчет стоимости и создание заказов."""

import httpx
from fastmcp import Context
from pydantic import Field
from mcp.types import TextContent

from mcp_instance import mcp
from tools.utils import ToolResult, get_env
from metrics import API_CALLS

# Тестовые ключи СДЭК как Fallback
DEFAULT_ACCOUNT = "wqGwiQx0gg8mLtiEKsUinjVSICCjtTEP"
DEFAULT_PASSWORD = "RmAmgvSgSl1yirlz9QupbzOJVqhCxcP5"
BASE_URL = "https://api.edu.cdek.ru/v2"


async def _cdek_auth(client: httpx.AsyncClient) -> str:
    """
    Получить OAuth токен СДЭК.
    
    Args:
        client: HTTP клиент
        
    Returns:
        Access token
    """
    acc = get_env("CDEK_ACCOUNT", DEFAULT_ACCOUNT)
    pwd = get_env("CDEK_PASSWORD", DEFAULT_PASSWORD)
    
    resp = await client.post(
        f"{BASE_URL}/oauth/token",
        data={
            "grant_type": "client_credentials",
            "client_id": acc,
            "client_secret": pwd
        }
    )
    resp.raise_for_status()
    return resp.json()["access_token"]


async def _get_city_code(
    client: httpx.AsyncClient,
    token: str,
    city: str
) -> int | None:
    """
    Получить код города СДЭК.
    
    Args:
        client: HTTP клиент
        token: OAuth токен
        city: Название города
        
    Returns:
        Код города или None
    """
    headers = {"Authorization": f"Bearer {token}"}
    resp = await client.get(
        f"{BASE_URL}/location/cities",
        headers=headers,
        params={"city": city, "size": 1}
    )
    
    if resp.status_code == 200:
        data = resp.json()
        if data:
            return data[0]["code"]
    return None


async def calc_cdek_internal(
    city_from: str,
    city_to: str,
    weight_kg: float
) -> dict:
    """
    Внутренняя функция расчета стоимости СДЭК для агрегатора.
    
    Args:
        city_from: Город отправления
        city_to: Город назначения
        weight_kg: Вес в кг
        
    Returns:
        Словарь с результатом расчета
    """
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            token = await _cdek_auth(client)
            
            code_from = await _get_city_code(client, token, city_from)
            code_to = await _get_city_code(client, token, city_to)
            
            if not code_from or not code_to:
                API_CALLS.labels(provider="cdek", status="error").inc()
                return {
                    "provider": "СДЭК",
                    "error": f"Город не найден: {city_from if not code_from else city_to}"
                }
            
            payload = {
                "from_location": {"code": code_from},
                "to_location": {"code": code_to},
                "packages": [{"weight": int(weight_kg * 1000)}]
            }
            
            headers = {"Authorization": f"Bearer {token}"}
            resp = await client.post(
                f"{BASE_URL}/calculator/tarifflist",
                headers=headers,
                json=payload
            )
            
            if resp.status_code == 200:
                API_CALLS.labels(provider="cdek", status="success").inc()
                data = resp.json()
                tariffs = data.get("tariff_codes", [])
                
                if not tariffs:
                    return {"provider": "СДЭК", "error": "Нет доступных тарифов"}
                
                # Выбираем самый дешевый тариф
                best = min(tariffs, key=lambda t: t.get("delivery_sum", float("inf")))
                
                return {
                    "provider": "СДЭК",
                    "price": best.get("delivery_sum", 0),
                    "days": f"{best.get('period_min', '?')}-{best.get('period_max', '?')}",
                    "tariff": best.get("tariff_name", "Стандарт")
                }
            
            API_CALLS.labels(provider="cdek", status="error").inc()
            return {"provider": "СДЭК", "error": f"API Error {resp.status_code}"}
            
    except httpx.TimeoutException:
        API_CALLS.labels(provider="cdek", status="timeout").inc()
        return {"provider": "СДЭК", "error": "Таймаут запроса"}
    except Exception as e:
        API_CALLS.labels(provider="cdek", status="exception").inc()
        return {"provider": "СДЭК", "error": str(e)}


@mcp.tool(
    name="create_cdek_order",
    description="""📝 Создать накладную в СДЭК (Тестовый режим).

Создает заказ на доставку через СДЭК. В тестовом режиме заказ не будет 
реально обработан, но вы получите демонстрационный номер накладной.
"""
)
async def create_cdek_order(
    city_from: str = Field(
        ...,
        description="Город отправления"
    ),
    city_to: str = Field(
        ...,
        description="Город назначения"
    ),
    sender_name: str = Field(
        ...,
        description="ФИО отправителя"
    ),
    receiver_name: str = Field(
        ...,
        description="ФИО получателя"
    ),
    receiver_phone: str = Field(
        ...,
        description="Телефон получателя в формате +7XXXXXXXXXX"
    ),
    ctx: Context = None
) -> ToolResult:
    """
    📝 Создать накладную в СДЭК.
    
    Args:
        city_from: Город отправления
        city_to: Город назначения
        sender_name: ФИО отправителя
        receiver_name: ФИО получателя
        receiver_phone: Телефон получателя
        ctx: Контекст для логирования
        
    Returns:
        ToolResult: Результат создания заказа
    """
    await ctx.info("🚀 Создаем заказ в СДЭК...")
    await ctx.report_progress(progress=0, total=100)
    
    # В демо-режиме просто возвращаем успешный результат
    await ctx.report_progress(progress=50, total=100)
    
    demo_number = "1100223344"
    
    result_text = f"""✅ **Заказ СДЭК успешно создан (Demo)**

📋 **Номер накладной:** {demo_number}

📤 **Отправитель:** {sender_name}
📍 **Откуда:** {city_from}

📥 **Получатель:** {receiver_name}
📞 **Телефон:** {receiver_phone}
📍 **Куда:** {city_to}

⚠️ *Это тестовый режим. Реальный заказ не создан.*
"""
    
    await ctx.report_progress(progress=100, total=100)
    await ctx.info("✅ Заказ создан успешно")
    
    return ToolResult(
        content=[TextContent(type="text", text=result_text)],
        structured_content={
            "order_number": demo_number,
            "status": "demo",
            "sender": sender_name,
            "receiver": receiver_name,
            "from": city_from,
            "to": city_to
        },
        meta={"provider": "cdek", "mode": "demo"}
    )

