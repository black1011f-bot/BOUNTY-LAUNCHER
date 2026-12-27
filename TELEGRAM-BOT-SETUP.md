# BOUNTY Downloads — подключение бота

Бот **@bl_projers_bot** показывает меню по команде `/start` и отправляет BOUNTY CLIENT и BOUNTY LAUNCHER документами в личный чат Telegram.

## 1. Проверить токен

В Supabase Dashboard → Edge Functions → Secrets должны быть заданы:

- `TELEGRAM_BOT_TOKEN` — актуальный токен именно бота `@bl_projers_bot`, полученный в `@BotFather`.
- `TELEGRAM_WEBHOOK_SECRET` — секрет webhook.

Токен хранится только в Supabase. Не вставляйте его в HTML, JavaScript, GitHub или сообщения.

## 2. Установить webhook с телефона

Откройте в браузере:

`https://vnmwyltogbrkteddbztc.supabase.co/functions/v1/telegram-download/setup`

Функция сначала проверит токен через Telegram `getMe`, затем установит webhook, зарегистрирует команды `/start`, `/help`, `/status` и проверит сохранённый адрес.

Успешный ответ содержит `"ok": true` и `"bot": {"username":"bl_projers_bot"}`.

Если ответ содержит `"stage": "Проверка токена Telegram через getMe"` или ошибку `404 Not Found`, замените `TELEGRAM_BOT_TOKEN` в Supabase на новый точный токен из `@BotFather` для `@bl_projers_bot`. Не добавляйте к нему слово `bot` и пробелы. Сам токен никому не отправляйте.

Адрес webhook:

`https://vnmwyltogbrkteddbztc.supabase.co/functions/v1/telegram-download`

## 3. Проверить бота

Откройте [@bl_projers_bot](https://t.me/bl_projers_bot), нажмите «Запустить» или отправьте `/start`.

В меню доступны:
- BOUNTY CLIENT — открыть Mini App или запросить файл.
- BOUNTY LAUNCHER — запросить файл.

## 4. Назначить владельца

В личном чате с ботом отправьте одноразовый код владельца:

```
/setup ОДНОРАЗОВЫЙ_КОД
```

Код применяется один раз. После назначения владельца повторное назначение этой командой блокируется.

## 5. Добавить установочные файлы

Отправьте боту APK или EXE документом с подписью:

- `/setfile client` — BOUNTY CLIENT.
- `/setfile launcher` — BOUNTY LAUNCHER.

Проверка сохранённых файлов — `/status`.

Бот сохраняет Telegram `file_id`, а не копию файла в базе. Повторная отправка через `file_id` не требует повторной загрузки файла в Telegram.

## 6. Кнопки сайта

Кнопки сайта открывают обычный чат `https://t.me/bl_projers_bot`. Пользователь запускает бота, выбирает приложение в меню и получает файл в этом же чате.

Изменения сайта находятся в PR #5 и станут доступными на опубликованном сайте только после слияния PR и обновления сайта. Сам PR не был слит.
