@echo off
chcp 65001 >nul
echo.
echo ==========================================
echo   🚚 Logistics AI - Полный запуск
echo ==========================================
echo.

:: Запускаем MCP-сервер в новом окне
echo 📡 Запускаю MCP-сервер...
start "MCP Server" cmd /k "cd /d %~dp0 && call run_mcp.bat"

:: Ждём пока сервер запустится
echo ⏳ Жду 5 секунд пока MCP-сервер запустится...
timeout /t 5 /nobreak >nul

:: Запускаем Chat UI
echo 💬 Запускаю Chat UI...
call run.bat

