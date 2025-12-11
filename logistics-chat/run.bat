@echo off
chcp 65001 >nul
echo.
echo ==========================================
echo   🚚 Logistics AI Agent - Запуск
echo ==========================================
echo.

cd /d "%~dp0"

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
echo 📥 Проверяю зависимости...
pip install -r requirements.txt -q

:: Запуск Streamlit
echo.
echo ==========================================
echo   🚀 Запускаю Streamlit UI...
echo   📍 http://localhost:8501
echo ==========================================
echo.
echo ⚠️  Убедитесь, что MCP-сервер запущен!
echo    cd ..\logistics-mcp ^&^& python server.py
echo.

streamlit run app.py --server.port 8501

pause

