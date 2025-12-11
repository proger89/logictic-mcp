@echo off
chcp 65001 >nul
echo.
echo ==========================================
echo   📡 MCP Server - Запуск
echo ==========================================
echo.

cd /d "%~dp0\..\logistics-mcp"

:: Проверка наличия venv
if not exist "venv" (
    echo 📦 Создаю виртуальное окружение...
    python -m venv venv
    if errorlevel 1 (
        echo ❌ Ошибка создания venv
        pause
        exit /b 1
    )
    echo ✅ venv создан
)

:: Активация venv
echo 🔄 Активирую виртуальное окружение...
call venv\Scripts\activate.bat

:: Установка зависимостей
echo 📥 Устанавливаю зависимости...
pip install -e . -q

:: Копируем env файл если нужно
if not exist ".env" (
    if exist "..\logistics-chat\.env" (
        echo 📋 Копирую .env из logistics-chat...
        copy "..\logistics-chat\.env" ".env" >nul
    )
)

:: Запуск сервера (streamable-http)
echo.
echo ==========================================
echo   Zapuskayu MCP-server (streamable-http)...
echo   http://localhost:8000/mcp
echo ==========================================
echo.

python server.py

pause

