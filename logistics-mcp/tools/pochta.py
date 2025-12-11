"""Почта России: Расчет стоимости доставки и создание заказов."""

import httpx
from fastmcp import Context
from pydantic import Field
from mcp.types import TextContent

from mcp_instance import mcp
from tools.utils import ToolResult, get_env
from metrics import API_CALLS

BASE_URL = "https://tariff.pochta.ru/tariff/v1/calculate"


async def calc_pochta_internal(
    zip_from: str,
    zip_to: str,
    weight_g: int
) -> dict:
    """
    Внутренняя функция расчета стоимости Почты России для агрегатора.
    
    Использует публичный тарифный API Почты России.
    
    Args:
        zip_from: Индекс отправления (6 цифр)
        zip_to: Индекс назначения (6 цифр)
        weight_g: Вес в граммах
        
    Returns:
        Словарь с результатом расчета
    """
    url = BASE_URL
    params = {
        "json": "json",
        "object": "4030",  # 4030 = Посылка (онлайн) - принимается во всех отделениях
        "from": zip_from,
        "to": zip_to,
        "weight": weight_g,
        "pack": 10,  # Упаковка: 10 = Коробка S
        "service": "11"  # Наземная доставка
    }
    
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(url, params=params)
            data = resp.json()
            
            if "error" in data:
                API_CALLS.labels(provider="pochta", status="error").inc()
                error_msg = data.get("error", {})
                if isinstance(error_msg, dict):
                    error_text = error_msg.get("text", str(error_msg))
                else:
                    error_text = str(error_msg)
                return {"provider": "Почта России", "error": error_text}
            
            API_CALLS.labels(provider="pochta", status="success").inc()
            
            # Цена в копейках, конвертируем в рубли
            price_raw = data.get("paynds") or data.get("pay") or 0
            price = int(price_raw) / 100 if price_raw else 0
            
            # Срок доставки - может быть в разных форматах
            delivery = data.get("delivery", {})
            days = "5-14"  # Значение по умолчанию для Почты России
            
            if isinstance(delivery, dict):
                deadline = delivery.get("deadline", "")
                min_days = delivery.get("min", "")
                max_days = delivery.get("max", "")
                
                if min_days and max_days:
                    days = f"{min_days}-{max_days}"
                elif min_days:
                    days = f"{min_days}+"
                elif deadline:
                    days = str(deadline)
            elif isinstance(delivery, (int, float)):
                # Если delivery - число (дней)
                days = str(int(delivery))
            elif delivery:
                days = str(delivery)
            
            # Также проверяем поле "time" или "deliveryTime"
            if days == "5-14":  # Если всё ещё значение по умолчанию
                time_info = data.get("time", data.get("deliveryTime", {}))
                if isinstance(time_info, dict):
                    t_min = time_info.get("min", time_info.get("minDays", ""))
                    t_max = time_info.get("max", time_info.get("maxDays", ""))
                    if t_min and t_max:
                        days = f"{t_min}-{t_max}"
            
            return {
                "provider": "Почта России",
                "price": price,
                "days": days,
                "tariff": "Посылка"
            }
            
    except httpx.TimeoutException:
        API_CALLS.labels(provider="pochta", status="timeout").inc()
        return {"provider": "Почта России", "error": "Таймаут запроса"}
    except Exception as e:
        API_CALLS.labels(provider="pochta", status="exception").inc()
        return {"provider": "Почта России", "error": str(e)}


@mcp.tool(
    name="create_pochta_order",
    description="""📮 Создать отправление в Почте России (Тестовый режим).

Создает заказ на доставку через Почту России. В тестовом режиме (без API ключей)
заказ не будет реально обработан, но вы получите демонстрационный номер отправления.

Для реального создания заказов требуются:
- POCHTA_LOGIN: Логин от API Отправки
- POCHTA_PASSWORD: Пароль от API Отправки  
- POCHTA_TOKEN: Токен авторизации
"""
)
async def create_pochta_order(
    zip_from: str = Field(
        ...,
        description="Индекс отправления (6 цифр)"
    ),
    zip_to: str = Field(
        ...,
        description="Индекс назначения (6 цифр)"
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
    receiver_address: str = Field(
        ...,
        description="Адрес получателя (улица, дом, квартира)"
    ),
    ctx: Context = None
) -> ToolResult:
    """
    📮 Создать отправление в Почте России.
    
    Args:
        zip_from: Индекс отправления
        zip_to: Индекс назначения
        sender_name: ФИО отправителя
        receiver_name: ФИО получателя
        receiver_phone: Телефон получателя
        receiver_address: Адрес получателя
        ctx: Контекст для логирования
        
    Returns:
        ToolResult: Результат создания заказа
    """
    await ctx.info("📮 Создаем отправление в Почте России...")
    await ctx.report_progress(progress=0, total=100)
    
    # Проверяем наличие API ключей
    pochta_login = get_env("POCHTA_LOGIN")
    pochta_password = get_env("POCHTA_PASSWORD")
    pochta_token = get_env("POCHTA_TOKEN")
    
    await ctx.report_progress(progress=20, total=100)
    
    if pochta_login and pochta_password and pochta_token:
        # Реальный режим - используем API Отправки
        await ctx.info("🔑 API ключи найдены, создаем реальное отправление...")
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                # Авторизация и создание отправления через API Отправки
                headers = {
                    "Authorization": f"AccessToken {pochta_token}",
                    "X-User-Authorization": f"Basic {pochta_login}:{pochta_password}",
                    "Content-Type": "application/json"
                }
                
                payload = {
                    "address-type-to": "DEFAULT",
                    "given-name": receiver_name.split()[0] if receiver_name else "Получатель",
                    "house-to": "1",
                    "index-to": int(zip_to),
                    "mail-category": "ORDINARY",
                    "mail-direct": 643,  # Россия
                    "mail-type": "POSTAL_PARCEL",
                    "mass": 1000,  # 1 кг по умолчанию
                    "middle-name": receiver_name.split()[1] if len(receiver_name.split()) > 1 else "",
                    "order-num": f"POCHTA-{zip_from}-{zip_to}",
                    "place-to": zip_to,
                    "postoffice-code": zip_from,
                    "recipient-name": receiver_name,
                    "region-to": "",
                    "street-to": receiver_address,
                    "surname": receiver_name.split()[-1] if receiver_name else "Получатель",
                    "tel-address": receiver_phone.replace("+", "").replace("-", "")
                }
                
                await ctx.report_progress(progress=50, total=100)
                
                resp = await client.put(
                    "https://otpravka-api.pochta.ru/1.0/user/backlog",
                    headers=headers,
                    json=[payload]
                )
                
                if resp.status_code == 200:
                    data = resp.json()
                    if data and isinstance(data, list) and len(data) > 0:
                        order_id = data[0].get("result-id", "N/A")
                        barcode = data[0].get("barcode", "N/A")
                        
                        await ctx.report_progress(progress=100, total=100)
                        await ctx.info("✅ Отправление создано успешно")
                        
                        result_text = f"""✅ **Отправление Почта России создано**

📋 **ID заказа:** {order_id}
📦 **Трек-номер:** {barcode}

📤 **Отправитель:** {sender_name}
📍 **Индекс отправления:** {zip_from}

📥 **Получатель:** {receiver_name}
📞 **Телефон:** {receiver_phone}
📍 **Индекс назначения:** {zip_to}
🏠 **Адрес:** {receiver_address}

🔗 Отслеживание: https://www.pochta.ru/tracking#{barcode}
"""
                        return ToolResult(
                            content=[TextContent(type="text", text=result_text)],
                            structured_content={
                                "order_id": order_id,
                                "barcode": barcode,
                                "status": "created",
                                "provider": "pochta"
                            },
                            meta={"provider": "pochta", "mode": "real"}
                        )
                
                # Ошибка API - переходим в демо режим
                await ctx.warning(f"⚠️ API вернул ошибку: {resp.status_code}")
                
        except Exception as e:
            await ctx.warning(f"⚠️ Ошибка API: {str(e)}, переходим в демо-режим")
    
    # Демо-режим
    await ctx.info("📋 Создаем демо-отправление...")
    await ctx.report_progress(progress=50, total=100)
    
    import random
    demo_barcode = f"RA{random.randint(100000000, 999999999)}RU"
    demo_order_id = f"DEMO-{random.randint(10000, 99999)}"
    
    result_text = f"""✅ **Отправление Почта России создано (Demo)**

📋 **ID заказа:** {demo_order_id}
📦 **Трек-номер:** {demo_barcode}

📤 **Отправитель:** {sender_name}
📍 **Индекс отправления:** {zip_from}

📥 **Получатель:** {receiver_name}
📞 **Телефон:** {receiver_phone}
📍 **Индекс назначения:** {zip_to}
🏠 **Адрес:** {receiver_address}

⚠️ *Это тестовый режим. Реальное отправление не создано.*
*Для создания реальных отправлений установите POCHTA_LOGIN, POCHTA_PASSWORD и POCHTA_TOKEN.*
"""
    
    await ctx.report_progress(progress=100, total=100)
    await ctx.info("✅ Демо-отправление создано")
    
    return ToolResult(
        content=[TextContent(type="text", text=result_text)],
        structured_content={
            "order_id": demo_order_id,
            "barcode": demo_barcode,
            "status": "demo",
            "sender": sender_name,
            "receiver": receiver_name,
            "from_zip": zip_from,
            "to_zip": zip_to,
            "address": receiver_address
        },
        meta={"provider": "pochta", "mode": "demo"}
    )
