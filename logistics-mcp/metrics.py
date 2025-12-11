"""Prometheus метрики для мониторинга MCP сервера."""

from prometheus_client import Counter

# Счетчик API вызовов к логистическим провайдерам
API_CALLS = Counter(
    "logistics_api_calls_total",
    "Total API calls to logistics providers",
    ["provider", "status"]
)

