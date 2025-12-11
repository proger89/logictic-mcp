"""Агрегатор цен - главный инструмент сравнения логистических провайдеров."""

import asyncio
import re
from fastmcp import Context
from pydantic import Field
from mcp.types import TextContent

from mcp_instance import mcp
from tools.utils import ToolResult
from tools.cdek import calc_cdek_internal
from tools.pochta import calc_pochta_internal
from tools.dellin import calc_dellin_internal


def parse_price(price_raw) -> float:
    """Парсинг цены в float."""
    if not price_raw:
        return 0.0
    try:
        # Убираем все кроме цифр и точки
        clean_price = str(price_raw).replace('₽', '').replace(' ', '').replace(',', '.')
        return float(clean_price)
    except (ValueError, TypeError):
        return 0.0


def parse_days_average(days_str) -> float:
    """Парсинг среднего количества дней доставки для сортировки."""
    if not days_str or days_str == "?" or days_str == "-":
        return float('inf')
    try:
        # Ищем все числа в строке (например, "3-5 дн." -> [3, 5])
        nums = [int(n) for n in re.findall(r'\d+', str(days_str))]
        if not nums:
            return float('inf')
        return sum(nums) / len(nums)
    except Exception:
        return float('inf')


@mcp.tool(
    name="compare_logistics",
    description="""📊 Сравнить цены доставки у всех провайдеров (СДЭК, Почта России, Деловые Линии).

Параллельно опрашивает всех логистических провайдеров и выдает сводную таблицу 
с ценами, сроками и рекомендациями (самый дешевый, самый быстрый, оптимальный).

Для точности передайте:
- Названия городов (для СДЭК и Деловых Линий)
- Почтовые индексы (для Почты России)
- Вес груза в килограммах
"""
)
async def compare_logistics(
    city_from: str = Field(
        ...,
        description="Город отправления (название, например: Москва, Санкт-Петербург, Новосибирск)"
    ),
    zip_from: str = Field(
        ...,
        description="Индекс отправления (СТРОГО 6 цифр, например: 101000). Не придумывать, если не указан!"
    ),
    city_to: str = Field(
        ...,
        description="Город назначения (название, например: Казань, Екатеринбург)"
    ),
    zip_to: str = Field(
        ...,
        description="Индекс назначения (СТРОГО 6 цифр, например: 420000). Не придумывать, если не указан!"
    ),
    weight_kg: float = Field(
        ...,
        description="Вес груза в килограммах (например: 2.5). Если не указан, спросить у пользователя."
    ),
    ctx: Context = None
) -> ToolResult:
    """
    📊 Сравнить цены доставки у всех провайдеров.
    """
    await ctx.info(f"🚀 Сравниваем цены: {city_from} → {city_to}")
    await ctx.report_progress(progress=10, total=100)
    
    # Запускаем все провайдеры параллельно
    await ctx.info("📡 Опрашиваем провайдеров параллельно...")
    
    task_cdek = calc_cdek_internal(city_from, city_to, weight_kg)
    task_pochta = calc_pochta_internal(zip_from, zip_to, int(weight_kg * 1000))
    task_dellin = calc_dellin_internal(city_from, city_to, weight_kg)
    
    results = await asyncio.gather(task_cdek, task_pochta, task_dellin)
    
    await ctx.report_progress(progress=80, total=100)
    await ctx.info("📊 Анализируем результаты...")
    
    # Обработка результатов
    processed_results = []
    
    for res in results:
        if not res.get("error"):
            price = parse_price(res.get("price"))
            days_str = str(res.get("days", "?"))
            avg_days = parse_days_average(days_str)
            
            if price > 0:
                processed_results.append({
                    "provider": res["provider"],
                    "price": price,
                    "days_str": days_str,
                    "avg_days": avg_days,
                    "tariff": res.get("tariff", "-"),
                    "tags": []
                })

    # Определение категорий
    cheapest = None
    fastest = None
    recommended = None
    
    if processed_results:
        # 1. Самый дешевый
        cheapest = min(processed_results, key=lambda x: x["price"])
        cheapest["tags"].append("💰 Самый дешевый")
        
        # 2. Самый быстрый (если есть данные о днях)
        valid_days = [r for r in processed_results if r["avg_days"] != float('inf')]
        if valid_days:
            fastest = min(valid_days, key=lambda x: x["avg_days"])
            # Если самый быстрый не является самым дешевым, помечаем его
            if fastest != cheapest:
                fastest["tags"].append("⚡ Самый быстрый")
        
        # 3. Рекомендуемый (баланс)
        # Логика: если есть вариант быстрее самого дешевого, и переплата небольшая (< 300 руб или < 30%), то рекомендуем его.
        # Иначе рекомендуем самый дешевый.
        recommended = cheapest # default
        
        if fastest and fastest != cheapest:
            price_diff = fastest["price"] - cheapest["price"]
            price_ratio = fastest["price"] / cheapest["price"]
            
            # Если переплата менее 300р или менее 20%, и при этом быстрее
            if (price_diff < 300 or price_ratio < 1.2) and fastest["avg_days"] < cheapest["avg_days"]:
                recommended = fastest
        
        if "🏆 Рекомендуемый" not in recommended["tags"]: # избегаем дублей, если он уже помечен как-то еще, хотя теги могут накапливаться
             recommended["tags"].append("🏆 Рекомендуемый")
             
    # Формируем Markdown-таблицу
    table = f"### 📦 Расчет доставки ({weight_kg} кг)\n\n"
    table += f"**Маршрут:** {city_from} ({zip_from}) → {city_to} ({zip_to})\n\n"
    
    # Новая структура таблицы с примечаниями
    table += "| Оператор | Цена | Срок | Примечание |\n"
    table += "|----------|------|------|------------|\n"
    
    # Сначала выводим успешные результаты, отсортированные по цене
    processed_results.sort(key=lambda x: x["price"])
    
    for item in processed_results:
        tags_str = " ".join(item["tags"]) if item["tags"] else item["tariff"]
        table += f"| **{item['provider']}** | {item['price']}₽ | {item['days_str']} дн. | {tags_str} |\n"
        
    # Затем ошибки
    for res in results:
        if res.get("error") and "Нет API ключа" not in res["error"]:
             table += f"| {res['provider']} | ❌ | - | {res['error']} |\n"

    # Краткое резюме (вместо текстового дублирования)
    summary_lines = []
    if cheapest:
        summary_lines.append(f"💰 **Эконом:** {cheapest['provider']} ({cheapest['price']}₽)")
    if fastest and fastest != cheapest:
        summary_lines.append(f"⚡ **Экспресс:** {fastest['provider']} ({fastest['days_str']} дн.)")
    if recommended and recommended != cheapest and recommended != fastest:
        summary_lines.append(f"🏆 **Выбор:** {recommended['provider']} ({recommended['price']}₽)")
        
    if summary_lines:
        table += "\n" + "  \n".join(summary_lines)
    else:
        table += "\n⚠️ Не удалось получить данные от провайдеров."

    await ctx.report_progress(progress=100, total=100)
    await ctx.info("✅ Сравнение завершено")
    
    return ToolResult(
        content=[TextContent(type="text", text=table)],
        structured_content={
            "route": {
                "from": {"city": city_from, "zip": zip_from},
                "to": {"city": city_to, "zip": zip_to}
            },
            "weight_kg": weight_kg,
            "results": processed_results,
            "best_choice": {
                "cheapest": cheapest["provider"] if cheapest else None,
                "fastest": fastest["provider"] if fastest else None,
                "recommended": recommended["provider"] if recommended else None
            }
        }
    )
