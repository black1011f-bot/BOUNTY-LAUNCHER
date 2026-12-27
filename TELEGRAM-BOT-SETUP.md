# BOUNTY Downloads — подключение бота

Все сообщения бота написаны на русском языке. Бот выдаёт BOUNTY CLIENT и BOUNTY LAUNCHER документами в личном чате Telegram.

## 1. Создать отдельного бота

1. Откройте Telegram и найдите **@BotFather**.
2. Отправьте команду `/newbot`.
3. Имя: `BOUNTY Downloads`.
4. Username: выберите свободное имя, заканчивающееся на `Bot` (например, `BountyFilesBot`, если оно свободно).
5. Сохраните токен. Не отправляйте его в GitHub и не публикуйте в чате.

## 2. Добавить секреты Supabase

Откройте Supabase Dashboard → Edge Functions → Secrets и добавьте:

- `TELEGRAM_BOT_TOKEN` — токен, выданный BotFather.
- `TELEGRAM_WEBHOOK_SECRET` — секрет webhook, выданный владельцу проекта отдельно.

Секреты не помещаются в HTML, JavaScript или этот репозиторий.

## 3. Установить webhook

В корне репозитория запустите PowerShell-скрипт:

```powershell
.\scripts\telegram-set-webhook.ps1
```

Скрипт спросит токен и webhook-секрет, затем подключит Telegram к Supabase Function и зарегистрирует команды `/start` и `/help`.

Адрес webhook:

`https://vnmwyltogbrkteddbztc.supabase.co/functions/v1/telegram-download`

## 4. Назначить владельца

Откройте созданного бота, нажмите «Запустить» и один раз отправьте:

```
/setup ОДНОРАЗОВЫЙ_КОД
```

Этот код выдаётся владельцу отдельно. После успешной настройки повторное назначение владельца этой командой блокируется.

## 5. Добавить файлы для отправки

Отправьте боту каждый установочный файл как документ с подписью:

- APK клиента: `/setfile client`
- EXE/установщик лаунчера: `/setfile launcher`

Файл должен быть прикреплён к тому же сообщению, что и команда в подписи. Можно заменить файл повторной отправкой с той же командой. Проверить состояние можно командой `/status`.

Бот сохраняет Telegram `file_id`, а не копию файла в базе. Повторная отправка через `file_id` не требует повторной загрузки файла в Telegram.

## 6. Подключить username к сайту

В файле `download-bot.js` замените:

```js
const BOT_USERNAME = "BOT_USERNAME_HERE";
```

на username созданного бота без символа `@`. Например:

```js
const BOT_USERNAME = "BountyFilesBot";
```

После этого кнопки на сайте открывают нужный сценарий бота: `start=client` или `start=launcher`. При первом посещении нужно нажать «Запустить» в Telegram; затем выбранный файл придёт в личные сообщения.

## Проверка

Откройте в браузере адрес функции. Он должен вернуть JSON с полями `botConfigured`, `webhookSecretConfigured` и `databaseConfigured`. Все три значения должны быть `true` перед регистрацией webhook.
