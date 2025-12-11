"""Общие утилиты для MCP инструментов."""

import os
from typing import Any, Dict, List, Optional

from pydantic import BaseModel
from mcp.types import TextContent


class ToolResult(BaseModel):
    """Результат выполнения MCP инструмента."""
    
    content: List[TextContent]
    structured_content: Optional[Dict[str, Any]] = None
    meta: Optional[Dict[str, Any]] = None


def get_env(key: str, default: Optional[str] = None) -> Optional[str]:
    """
    Получить значение переменной окружения.
    
    Args:
        key: Имя переменной окружения
        default: Значение по умолчанию
        
    Returns:
        Значение переменной окружения или default
    """
    return os.getenv(key, default)


def require_env(key: str) -> str:
    """
    Получить обязательную переменную окружения.
    
    Args:
        key: Имя переменной окружения
        
    Returns:
        Значение переменной окружения
        
    Raises:
        McpError: Если переменная не установлена
    """
    value = os.getenv(key)
    if not value:
        from mcp.shared.exceptions import McpError, ErrorData
        raise McpError(
            ErrorData(
                code=-32602,
                message=f"Отсутствует обязательная переменная окружения: {key}"
            )
        )
    return value

