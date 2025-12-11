"""Деловые Линии: Расчет стоимости доставки и создание заказов."""

import httpx
from fastmcp import Context
from pydantic import Field
from mcp.types import TextContent

from mcp_instance import mcp
from tools.utils import ToolResult, get_env
from metrics import API_CALLS

BASE_URL = "https://api.dellin.ru"

async def calc_dellin_internal(
    city_from: str,
    city_to: str,
    weight_kg: float
) -> dict:
    """
    Внутренняя функция расчета стоимости Деловых Линий для агрегатора.
    
    Требует DELLIN_APPKEY. При его отсутствии возвращает мягкую ошибку.
    
    Args:
        city_from: Город отправления
        city_to: Город назначения
        weight_kg: Вес в кг
        
    Returns:
        Словарь с результатом расчета
    """
    appkey = get_env("DELLIN_APPKEY")
    
    if not appkey:
        return {"provider": "Деловые Линии", "error": "Нет API ключа (пропуск)"}
    
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            # 1. Поиск KLADR кодов городов
            async def get_dl_id(city: str) -> str | None:
                resp = await client.post(
                    "https://api.dellin.ru/v2/public/kladr.json",
                    json={"appkey": appkey, "q": city}
                )
                data = resp.json()
                cities = data.get("cities", [])
                if cities:
                    return cities[0].get("code")
                return None
            
            k_from = await get_dl_id(city_from)
            k_to = await get_dl_id(city_to)
            
            if not k_from or not k_to:
                API_CALLS.labels(provider="dellin", status="error").inc()
                return {
                    "provider": "Деловые Линии",
                    "error": f"Город не найден: {city_from if not k_from else city_to}"
                }
            
            # 2. Расчет стоимости через публичный API калькулятора
            # Рассчитываем объем груза (0.3 x 0.3 x 0.3 = 0.027 м³)
            volume = 0.027
            
            # API v1 калькулятора ожидает поля на корневом уровне
            payload = {
                "appkey": appkey,
                "derivalPoint": k_from,     # KLADR код города отправления
                "arrivalPoint": k_to,       # KLADR код города назначения
                "sizedWeight": weight_kg,   # Вес в кг (число)
                "sizedVolume": volume,      # Объем в м³ (число)
                "derivalDoor": False,       # Доставка от терминала
                "arrivalDoor": False,       # Доставка до терминала
                "produceDerivalDate": "2025-12-15"  # Дата отправки
            }
            
            resp = await client.post(
                "https://api.dellin.ru/v1/public/calculator.json",
                json=payload
            )
            data = resp.json()
            
            # Проверяем ошибки
            if "errors" in data:
                API_CALLS.labels(provider="dellin", status="error").inc()
                return {"provider": "Деловые Линии", "error": f"API Error: {data.get('errors')}"}
            
            if "error" in data:
                API_CALLS.labels(provider="dellin", status="error").inc()
                return {"provider": "Деловые Линии", "error": f"API Error: {data.get('error')}"}
            
            API_CALLS.labels(provider="dellin", status="success").inc()
            
            # Извлекаем данные - ответ может быть в разных форматах
            result_data = data.get("data", data)  # Если нет data, используем весь ответ
            
            # Получаем цену - проверяем разные возможные поля
            price = 0
            if isinstance(result_data, dict):
                # Прямые поля
                price = result_data.get("price", 0) or result_data.get("priceDelivery", 0)
                
                # Проверяем вложенные объекты
                if not price:
                    for key in ["intercity", "terminal", "auto", "small"]:
                        sub_data = result_data.get(key, {})
                        if isinstance(sub_data, dict):
                            price = sub_data.get("price", 0) or sub_data.get("priceDelivery", 0)
                            if price:
                                break
                
                # Проверяем массив услуг
                if not price:
                    services = result_data.get("services", [])
                    if isinstance(services, list) and services:
                        for svc in services:
                            if isinstance(svc, dict):
                                price = svc.get("price", 0) or svc.get("cost", 0)
                                if price:
                                    break
            
            # Дата/срок прибытия
            days = "3-7"  # Значение по умолчанию для межгородской перевозки
            if isinstance(result_data, dict):
                order_dates = result_data.get("orderDates", {})
                if isinstance(order_dates, dict):
                    arrival_date = (
                        order_dates.get("arrivalToOspReceiver", "") or 
                        order_dates.get("giveoutFromOspReceiver", "") or
                        order_dates.get("derivalFromOspSender", "")
                    )
                    if arrival_date:
                        days = arrival_date.split("T")[0] if "T" in arrival_date else arrival_date
                
                # Альтернативный формат времени доставки
                time_info = result_data.get("time", {}) or result_data.get("deliveryTime", {})
                if isinstance(time_info, dict):
                    min_d = time_info.get("min", time_info.get("minDays", ""))
                    max_d = time_info.get("max", time_info.get("maxDays", ""))
                    if min_d and max_d:
                        days = f"{min_d}-{max_d}"
            
            # Если цена всё ещё 0, но нет ошибок - возможно, API не поддерживает этот маршрут
            if price == 0:
                return {
                    "provider": "Деловые Линии",
                    "error": "Маршрут не поддерживается или цена не определена"
                }
            
            return {
                "provider": "Деловые Линии",
                "price": price,
                "days": days,
                "tariff": "Авто (терминал)"
            }
            
    except httpx.TimeoutException:
        API_CALLS.labels(provider="dellin", status="timeout").inc()
        return {"provider": "Деловые Линии", "error": "Таймаут запроса"}
    except Exception as e:
        API_CALLS.labels(provider="dellin", status="exception").inc()
        return {"provider": "Деловые Линии", "error": str(e)}


@mcp.tool(
    name="create_dellin_order",
    description="""🚛 Создать заявку в Деловых Линиях (Тестовый режим).

Создает заявку на перевозку груза через Деловые Линии. В тестовом режиме (без API ключа)
заявка не будет реально обработана, но вы получите демонстрационный номер заявки.

Для реального создания заявок требуется DELLIN_APPKEY.
"""
)
async def create_dellin_order(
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
        description="ФИО или название компании отправителя"
    ),
    sender_phone: str = Field(
        ...,
        description="Телефон отправителя в формате +7XXXXXXXXXX"
    ),
    receiver_name: str = Field(
        ...,
        description="ФИО или название компании получателя"
    ),
    receiver_phone: str = Field(
        ...,
        description="Телефон получателя в формате +7XXXXXXXXXX"
    ),
    cargo_description: str = Field(
        default="Груз",
        description="Описание груза"
    ),
    ctx: Context = None
) -> ToolResult:
    """
    🚛 Создать заявку в Деловых Линиях.
    
    Args:
        city_from: Город отправления
        city_to: Город назначения
        sender_name: ФИО/компания отправителя
        sender_phone: Телефон отправителя
        receiver_name: ФИО/компания получателя
        receiver_phone: Телефон получателя
        cargo_description: Описание груза
        ctx: Контекст для логирования
        
    Returns:
        ToolResult: Результат создания заявки
    """
    await ctx.info("🚛 Создаем заявку в Деловых Линиях...")
    await ctx.report_progress(progress=0, total=100)
    
    appkey = get_env("DELLIN_APPKEY")
    
    await ctx.report_progress(progress=20, total=100)
    
    if appkey:
        # Реальный режим - используем API Деловых Линий
        await ctx.info("🔑 DELLIN_APPKEY найден, создаем реальную заявку...")
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                # 1. Получаем KLADR коды городов
                async def get_dl_city(city: str) -> dict | None:
                    resp = await client.post(
                        "https://api.dellin.ru/v2/public/kladr.json",
                        json={"appkey": appkey, "q": city}
                    )
                    data = resp.json()
                    cities = data.get("cities", [])
                    if cities:
                        return {
                            "code": cities[0].get("code"),
                            "name": cities[0].get("name", city)
                        }
                    return None
                
                await ctx.report_progress(progress=30, total=100)
                
                city_from_data = await get_dl_city(city_from)
                city_to_data = await get_dl_city(city_to)
                
                if not city_from_data or not city_to_data:
                    await ctx.warning("⚠️ Город не найден, переходим в демо-режим")
                else:
                    await ctx.report_progress(progress=50, total=100)
                    
                    # 2. Создаем заявку
                    # Примечание: API заявок требует авторизации сессии
                    # Упрощенный пример - в реальности нужна полная интеграция
                    
                    payload = {
                        "appkey": appkey,
                        "delivery": {
                            "deliveryType": {"type": "auto"},
                            "derival": {
                                "produceDate": "2024-12-15",
                                "variant": "terminal",
                                "address": {"search": city_from_data["code"]}
                            },
                            "arrival": {
                                "variant": "terminal", 
                                "address": {"search": city_to_data["code"]}
                            }
                        },
                        "cargo": {
                            "quantity": "1",
                            "weight": "10",
                            "volume": "0.1",
                            "oversizedWeight": "0",
                            "oversizedVolume": "0",
                            "freightName": cargo_description
                        },
                        "members": {
                            "requester": {
                                "role": "sender",
                                "uid": "anonymous"
                            }
                        },
                        "payment": {
                            "type": "cash",
                            "primaryPayer": "sender"
                        }
                    }
                    
                    resp = await client.post(
                        "https://api.dellin.ru/v3/orders.json",
                        json=payload
                    )
                    
                    data = resp.json()
                    
                    if resp.status_code == 200 and "data" in data:
                        order_data = data.get("data", {})
                        order_id = order_data.get("orderNumber", "N/A")
                        
                        await ctx.report_progress(progress=100, total=100)
                        await ctx.info("✅ Заявка создана успешно")
                        
                        result_text = f"""✅ **Заявка Деловые Линии создана**

📋 **Номер заявки:** {order_id}

📤 **Отправитель:** {sender_name}
📞 **Телефон:** {sender_phone}
📍 **Город отправления:** {city_from}

📥 **Получатель:** {receiver_name}
📞 **Телефон:** {receiver_phone}
📍 **Город назначения:** {city_to}

📦 **Груз:** {cargo_description}

🔗 Отслеживание: https://www.dellin.ru/tracker/?mode=order&orderNumber={order_id}
"""
                        return ToolResult(
                            content=[TextContent(type="text", text=result_text)],
                            structured_content={
                                "order_id": order_id,
                                "status": "created",
                                "provider": "dellin"
                            },
                            meta={"provider": "dellin", "mode": "real"}
                        )
                    
                    await ctx.warning(f"⚠️ API вернул ошибку, переходим в демо-режим")
                    
        except Exception as e:
            await ctx.warning(f"⚠️ Ошибка API: {str(e)}, переходим в демо-режим")
    
    # Демо-режим
    await ctx.info("📋 Создаем демо-заявку...")
    await ctx.report_progress(progress=50, total=100)
    
    import random
    demo_order_id = f"DL-{random.randint(1000000, 9999999)}"
    
    result_text = f"""✅ **Заявка Деловые Линии создана (Demo)**

📋 **Номер заявки:** {demo_order_id}

📤 **Отправитель:** {sender_name}
📞 **Телефон:** {sender_phone}
📍 **Город отправления:** {city_from}

📥 **Получатель:** {receiver_name}
📞 **Телефон:** {receiver_phone}
📍 **Город назначения:** {city_to}

📦 **Груз:** {cargo_description}

⚠️ *Это тестовый режим. Реальная заявка не создана.*
*Для создания реальных заявок установите DELLIN_APPKEY.*
"""
    
    await ctx.report_progress(progress=100, total=100)
    await ctx.info("✅ Демо-заявка создана")
    
    return ToolResult(
        content=[TextContent(type="text", text=result_text)],
        structured_content={
            "order_id": demo_order_id,
            "status": "demo",
            "sender": sender_name,
            "sender_phone": sender_phone,
            "receiver": receiver_name,
            "receiver_phone": receiver_phone,
            "from_city": city_from,
            "to_city": city_to,
            "cargo": cargo_description
        },
        meta={"provider": "dellin", "mode": "demo"}
    )
