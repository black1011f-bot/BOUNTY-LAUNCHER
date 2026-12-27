$ErrorActionPreference = "Stop"

$projectRef = "vnmwyltogbrkteddbztc"
$functionUrl = "https://$projectRef.supabase.co/functions/v1/telegram-download"

$token = Read-Host "Вставьте токен бота из BotFather"
$webhookSecret = Read-Host "Вставьте TELEGRAM_WEBHOOK_SECRET из настроек проекта"

if ([string]::IsNullOrWhiteSpace($token) -or [string]::IsNullOrWhiteSpace($webhookSecret)) {
    throw "Токен и webhook-секрет обязательны."
}

$apiBase = "https://api.telegram.org/bot$token"

$webhookBody = @{
    url = $functionUrl
    secret_token = $webhookSecret
    allowed_updates = @("message", "callback_query")
} | ConvertTo-Json -Depth 5

Write-Host "Подключаю webhook..." -ForegroundColor Cyan
$webhookResult = Invoke-RestMethod -Method Post -Uri "$apiBase/setWebhook" -ContentType "application/json; charset=utf-8" -Body $webhookBody
if (-not $webhookResult.ok) {
    throw "Telegram не принял webhook: $($webhookResult.description)"
}

$commandsBody = @{
    commands = @(
        @{ command = "start"; description = "Открыть меню загрузок" },
        @{ command = "help"; description = "Помощь по боту" }
    )
} | ConvertTo-Json -Depth 5

Write-Host "Регистрирую команды..." -ForegroundColor Cyan
$commandsResult = Invoke-RestMethod -Method Post -Uri "$apiBase/setMyCommands" -ContentType "application/json; charset=utf-8" -Body $commandsBody
if (-not $commandsResult.ok) {
    throw "Webhook подключён, но команды не зарегистрированы: $($commandsResult.description)"
}

Write-Host "Готово: webhook подключён, команды зарегистрированы." -ForegroundColor Green
