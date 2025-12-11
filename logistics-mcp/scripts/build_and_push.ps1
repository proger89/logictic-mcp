# ===========================================
# Скрипт сборки и публикации Docker-образа
# для Universal Logistics MCP на Cloud.ru
# ===========================================

param(
    [Parameter(Mandatory=$true)]
    [string]$RegistryName,
    
    [Parameter(Mandatory=$true)]
    [string]$KeyId,
    
    [Parameter(Mandatory=$true)]
    [string]$KeySecret,
    
    [string]$ImageTag = "1.0.0"
)

$ErrorActionPreference = "Stop"

$ImageName = "logistics-mcp"
$FullRegistryUri = "$RegistryName.cr.cloud.ru"
$FullImageUri = "$FullRegistryUri/${ImageName}:$ImageTag"

Write-Host "=" * 60 -ForegroundColor Cyan
Write-Host "🚚 Universal Logistics MCP - Build & Push" -ForegroundColor Cyan
Write-Host "=" * 60 -ForegroundColor Cyan

# 1. Сборка образа
Write-Host "`n📦 Шаг 1: Сборка Docker-образа..." -ForegroundColor Yellow
docker build -t "${ImageName}:$ImageTag" .
if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Ошибка сборки образа" -ForegroundColor Red
    exit 1
}
Write-Host "✅ Образ собран успешно" -ForegroundColor Green

# 2. Вход в реестр
Write-Host "`n🔐 Шаг 2: Вход в Artifact Registry..." -ForegroundColor Yellow
docker login $FullRegistryUri -u $KeyId -p $KeySecret
if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Ошибка входа в реестр" -ForegroundColor Red
    Write-Host "Проверьте KeyId и KeySecret" -ForegroundColor Red
    exit 1
}
Write-Host "✅ Вход выполнен успешно" -ForegroundColor Green

# 3. Тегирование образа
Write-Host "`n🏷️ Шаг 3: Тегирование образа..." -ForegroundColor Yellow
docker tag "${ImageName}:$ImageTag" $FullImageUri
if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Ошибка тегирования" -ForegroundColor Red
    exit 1
}
Write-Host "✅ Образ затегирован: $FullImageUri" -ForegroundColor Green

# 4. Загрузка образа
Write-Host "`n📤 Шаг 4: Загрузка образа в Artifact Registry..." -ForegroundColor Yellow
docker push $FullImageUri
if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Ошибка загрузки образа" -ForegroundColor Red
    Write-Host "Попробуйте добавить в C:\ProgramData\docker\config\daemon.json:" -ForegroundColor Yellow
    Write-Host '{ "allow-nondistributable-artifacts": ["' + $FullRegistryUri + '"] }' -ForegroundColor Yellow
    exit 1
}
Write-Host "✅ Образ загружен успешно" -ForegroundColor Green

# Итог
Write-Host "`n" + "=" * 60 -ForegroundColor Cyan
Write-Host "🎉 ГОТОВО!" -ForegroundColor Green
Write-Host "=" * 60 -ForegroundColor Cyan
Write-Host "`nОбраз доступен по URI:" -ForegroundColor White
Write-Host "  $FullImageUri" -ForegroundColor Cyan
Write-Host "`nСледующие шаги:" -ForegroundColor White
Write-Host "  1. Откройте Cloud.ru → AI Factory → AI Agents → MCP-серверы" -ForegroundColor White
Write-Host "  2. Нажмите 'Создать MCP-сервер'" -ForegroundColor White
Write-Host "  3. Выберите источник 'Artifact Registry'" -ForegroundColor White
Write-Host "  4. Укажите образ: $FullImageUri" -ForegroundColor Cyan
Write-Host "  5. Порт контейнера: 8000" -ForegroundColor White
Write-Host "  6. Настройте переменные окружения (см. env_options.json)" -ForegroundColor White
Write-Host ""

