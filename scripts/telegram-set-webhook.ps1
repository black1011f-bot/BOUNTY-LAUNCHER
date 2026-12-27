$ErrorActionPreference = "Stop"

$expectedBotUsername = "bl_projers_bot"
$projectRef = "vnmwyltogbrkteddbztc"
$functionUrl = "https://$projectRef.supabase.co/functions/v1/telegram-download"

function Convert-SecureStringToPlainText([Security.SecureString]$Value) {
    $pointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($Value)
    try {
        return [Runtime.InteropServices.Marshal]::PtrToStringBSTR($pointer)
    }
    finally {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($pointer)
    }
}

Write-Host "Введите токен бота @bl_projers_bot из @BotFather (ввод скрыт)." -ForegroundColor Cyan
$tokenSecure = Read-Host -AsSecureString
$token = Convert-SecureStringToPlainText $tokenSecure

Write-Host "Введите новое значение TELEGRAM_WEBHOOK_SECRET (ввод скрыт)." -ForegroundColor Cyan
$secretSecure = Read-Host -AsSecureString
$webhookSecret = Convert-SecureStringToPlainText $secretSecure

if ([string]::IsNullOrWhiteSpace($token) -or [string]::IsNullOrWhiteSpace($webhookSecret)) {
    throw "Токен и webhook-секрет обязательны."
}

if ($webhookSecret -notmatch '^[A-Za-z0-9_-]{1,256}$') {
    throw "Webhook-секрет должен содержать только латинские буквы, цифры, дефис или подчёркивание."
}

$apiBase = "https://api.telegram.org/bot$token"

try {
    Write-Host "Проверяю токен и username бота..." -ForegroundColor Cyan
    $meResult = Invoke-RestMethod -Method Get -Uri "$apiBase/getMe"
    if (-not $meResult.ok) {
        throw "Telegram не подтвердил токен: $($meResult.description)"
    }
    if ($meResult.result.username -ne $expectedBotUsername) {
        throw "Этот токен принадлежит @$($meResult.result.username), а нужен @$expectedBotUsername. Webhook не изменён."
    }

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

    # Убирает старую кнопку Web App, которая могла открывать сайт вместо меню команд.
    $menuBody = @{
        menu_button = @{ type = "commands" }
    } | ConvertTo-Json -Depth 5
    Write-Host "Убираю кнопку перехода на сайт из меню бота..." -ForegroundColor Cyan
    $menuResult = Invoke-RestMethod -Method Post -Uri "$apiBase/setChatMenuButton" -ContentType "application/json; charset=utf-8" -Body $menuBody
    if (-not $menuResult.ok) {
        throw "Webhook подключён, но не удалось обновить кнопку меню: $($menuResult.description)"
    }

    Write-Host "Проверяю установленный webhook..." -ForegroundColor Cyan
    $info = Invoke-RestMethod -Method Get -Uri "$apiBase/getWebhookInfo"
    if (-not $info.ok -or $info.result.url -ne $functionUrl) {
        throw "Webhook не прошёл проверку. Текущий адрес: $($info.result.url)"
    }

    Write-Host "Готово: @$expectedBotUsername подключён к BOUNTY Downloads." -ForegroundColor Green
    Write-Host "Webhook: $($info.result.url)" -ForegroundColor DarkGray
    Write-Host "Откройте бота и отправьте /start." -ForegroundColor Green
}
finally {
    $token = $null
    $webhookSecret = $null
    $apiBase = $null
    $tokenSecure.Dispose()
    $secretSecure.Dispose()
}
