"""Базовые тесты для провайдеров логистики."""

import asyncio
import pytest
from unittest.mock import AsyncMock, patch, MagicMock

# Импортируем тестируемые функции
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class TestCdekProvider:
    """Тесты для СДЭК провайдера."""
    
    @pytest.mark.asyncio
    async def test_calc_cdek_internal_success(self):
        """Тест успешного расчета СДЭК."""
        from tools.cdek import calc_cdek_internal
        
        # Мокаем httpx
        mock_response_auth = MagicMock()
        mock_response_auth.json.return_value = {"access_token": "test_token"}
        mock_response_auth.raise_for_status = MagicMock()
        
        mock_response_cities = MagicMock()
        mock_response_cities.status_code = 200
        mock_response_cities.json.return_value = [{"code": 44}]
        
        mock_response_calc = MagicMock()
        mock_response_calc.status_code = 200
        mock_response_calc.json.return_value = {
            "tariff_codes": [
                {
                    "delivery_sum": 450,
                    "period_min": 3,
                    "period_max": 5,
                    "tariff_name": "Экспресс"
                }
            ]
        }
        
        with patch('httpx.AsyncClient') as mock_client:
            mock_instance = AsyncMock()
            mock_instance.post.side_effect = [mock_response_auth, mock_response_calc]
            mock_instance.get.return_value = mock_response_cities
            mock_instance.__aenter__.return_value = mock_instance
            mock_instance.__aexit__.return_value = None
            mock_client.return_value = mock_instance
            
            result = await calc_cdek_internal("Москва", "Казань", 2.0)
            
            assert result["provider"] == "СДЭК"
            assert "price" in result
            assert "days" in result
            assert "tariff" in result
    
    @pytest.mark.asyncio
    async def test_calc_cdek_internal_city_not_found(self):
        """Тест когда город не найден."""
        from tools.cdek import calc_cdek_internal
        
        mock_response_auth = MagicMock()
        mock_response_auth.json.return_value = {"access_token": "test_token"}
        mock_response_auth.raise_for_status = MagicMock()
        
        mock_response_cities = MagicMock()
        mock_response_cities.status_code = 200
        mock_response_cities.json.return_value = []  # Город не найден
        
        with patch('httpx.AsyncClient') as mock_client:
            mock_instance = AsyncMock()
            mock_instance.post.return_value = mock_response_auth
            mock_instance.get.return_value = mock_response_cities
            mock_instance.__aenter__.return_value = mock_instance
            mock_instance.__aexit__.return_value = None
            mock_client.return_value = mock_instance
            
            result = await calc_cdek_internal("НесуществующийГород", "Казань", 2.0)
            
            assert result["provider"] == "СДЭК"
            assert "error" in result
            assert "не найден" in result["error"]


class TestPochtaProvider:
    """Тесты для Почты России."""
    
    @pytest.mark.asyncio
    async def test_calc_pochta_internal_success(self):
        """Тест успешного расчета Почты России."""
        from tools.pochta import calc_pochta_internal
        
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "paynds": 32000,  # 320 рублей в копейках
            "delivery": {
                "min": 5,
                "max": 7
            }
        }
        
        with patch('httpx.AsyncClient') as mock_client:
            mock_instance = AsyncMock()
            mock_instance.get.return_value = mock_response
            mock_instance.__aenter__.return_value = mock_instance
            mock_instance.__aexit__.return_value = None
            mock_client.return_value = mock_instance
            
            result = await calc_pochta_internal("101000", "420000", 2000)
            
            assert result["provider"] == "Почта России"
            assert result["price"] == 320.0
            assert "5-7" in result["days"]
    
    @pytest.mark.asyncio
    async def test_calc_pochta_internal_error(self):
        """Тест ошибки API Почты."""
        from tools.pochta import calc_pochta_internal
        
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "error": {"text": "Неверный индекс"}
        }
        
        with patch('httpx.AsyncClient') as mock_client:
            mock_instance = AsyncMock()
            mock_instance.get.return_value = mock_response
            mock_instance.__aenter__.return_value = mock_instance
            mock_instance.__aexit__.return_value = None
            mock_client.return_value = mock_instance
            
            result = await calc_pochta_internal("000000", "420000", 2000)
            
            assert result["provider"] == "Почта России"
            assert "error" in result


class TestDellinProvider:
    """Тесты для Деловых Линий."""
    
    @pytest.mark.asyncio
    async def test_calc_dellin_internal_no_key(self):
        """Тест без API ключа."""
        from tools.dellin import calc_dellin_internal
        
        with patch.dict(os.environ, {}, clear=True):
            # Убираем DELLIN_APPKEY из окружения
            if "DELLIN_APPKEY" in os.environ:
                del os.environ["DELLIN_APPKEY"]
            
            result = await calc_dellin_internal("Москва", "Казань", 2.0)
            
            assert result["provider"] == "Деловые Линии"
            assert "error" in result
            assert "Нет API ключа" in result["error"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

