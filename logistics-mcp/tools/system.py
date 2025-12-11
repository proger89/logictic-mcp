"""Системные инструменты для диагностики и мониторинга."""

import httpx
import asyncio
from fastmcp import Context
from mcp.types import TextContent

from mcp_instance import mcp
from tools.utils import ToolResult
from tools.cdek import BASE_URL as CDEK_URL
from tools.pochta import BASE_URL as POCHTA_URL
from tools.dellin import BASE_URL as DELLIN_URL

@mcp.tool(
    name="check_providers",
    description="""🩺 Проверить доступность логистических провайдеров.
    
    Проверяет соединение с API СДЭК, Почты России и Деловых Линий.
    Возвращает статус доступности каждого сервиса.
    """
)
async def check_providers(ctx: Context = None) -> ToolResult:
    """
    🩺 Проверить доступность логистических провайдеров.
    """
    if ctx:
        await ctx.info("🩺 Запускаем проверку здоровья сервисов...")
        await ctx.report_progress(progress=10, total=100)

    async def check_url(name: str, url: str) -> dict:
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                # Просто проверяем доступность хоста/корня или специфичного эндпоинта
                # Для большинства API достаточно GET запроса к корню или документации, 
                # чтобы понять, жив ли хост.
                # CDEK v2 обычно отвечает 404 или 200 на корень, главное не timeout.
                resp = await client.get(url)
                # Любой ответ кроме ConnectionError/Timeout считается успехом доступности сети
                return {
                    "provider": name, 
                    "status": "online", 
                    "code": resp.status_code, 
                    "latency_ms": int(resp.elapsed.total_seconds() * 1000)
                }
        except Exception as e:
            return {"provider": name, "status": "offline", "error": str(e)}

    # Запускаем проверки параллельно
    tasks = [
        check_url("СДЭК", CDEK_URL),
        check_url("Почта России", POCHTA_URL),
        check_url("Деловые Линии", DELLIN_URL)
    ]
    
    results = await asyncio.gather(*tasks)
    
    if ctx:
        await ctx.report_progress(progress=100, total=100)
    
    # Формируем отчет
    text_lines = ["### 🩺 Статус провайдеров\n"]
    text_lines.append("| Провайдер | Статус | Latency | Примечание |")
    text_lines.append("|-----------|--------|---------|------------|")
    
    all_online = True
    
    for res in results:
        status_icon = "✅" if res["status"] == "online" else "❌"
        latency = f"{res.get('latency_ms', '-')} ms"
        note = f"Code: {res.get('code', '-')}" if res["status"] == "online" else res.get("error", "-")
        
        text_lines.append(f"| {status_icon} **{res['provider']}** | {res['status'].upper()} | {latency} | {note} |")
        
        if res["status"] != "online":
            all_online = False

    status_msg = "Все системы работают штатно." if all_online else "⚠️ Обнаружены проблемы с доступностью."
    text_lines.append(f"\n**Итог:** {status_msg}")

    return ToolResult(
        content=[TextContent(type="text", text="\n".join(text_lines))],
        structured_content={
            "status": "healthy" if all_online else "degraded",
            "providers": results
        }
    )

