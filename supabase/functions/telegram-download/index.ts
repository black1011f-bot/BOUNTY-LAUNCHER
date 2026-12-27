import "jsr:@supabase/functions-js/edge-runtime.d.ts";

const TELEGRAM_API = "https://api.telegram.org";
const BOT_TOKEN = (Deno.env.get("TELEGRAM_BOT_TOKEN") ?? "").trim();
const WEBHOOK_SECRET = (Deno.env.get("TELEGRAM_WEBHOOK_SECRET") ?? "").trim();
const SUPABASE_URL = (Deno.env.get("SUPABASE_URL") ?? "").trim().replace(/\/+$/, "");

function readNewDatabaseSecret(): string {
  const keysRaw = Deno.env.get("SUPABASE_SECRET_KEYS");
  if (!keysRaw) return "";

  try {
    const keys = JSON.parse(keysRaw);
    return typeof keys.default === "string" ? keys.default : "";
  } catch (error) {
    console.error("Не удалось прочитать SUPABASE_SECRET_KEYS:", error);
    return "";
  }
}

const NEW_DATABASE_SECRET = readNewDatabaseSecret();
const DATABASE_KEY = NEW_DATABASE_SECRET || Deno.env.get("SUPABASE_SERVICE_ROLE_KEY") || "";
const DATABASE_KEY_IS_SECRET = Boolean(NEW_DATABASE_SECRET);

function databaseIsConfigured(): boolean {
  return Boolean(SUPABASE_URL && DATABASE_KEY);
}

function json(data: unknown, status = 200): Response {
  return new Response(JSON.stringify(data), {
    status,
    headers: { "Content-Type": "application/json; charset=utf-8" },
  });
}

async function databaseRequest(path: string, init: RequestInit = {}): Promise<any> {
  if (!SUPABASE_URL || !DATABASE_KEY) {
    throw new Error("Не настроено подключение к базе данных Supabase.");
  }

  const headers = new Headers(init.headers ?? {});
  headers.set("apikey", DATABASE_KEY);
  // Новый sb_secret_ ключ передаётся только в apikey.
  // Authorization: Bearer нужен лишь для совместимости со старым JWT service_role.
  if (!DATABASE_KEY_IS_SECRET) {
    headers.set("Authorization", `Bearer ${DATABASE_KEY}`);
  } else {
    headers.delete("Authorization");
  }
  headers.set("Content-Type", "application/json");

  const response = await fetch(`${SUPABASE_URL}/rest/v1/${path}`, {
    ...init,
    headers,
  });

  const text = await response.text();
  if (!response.ok) {
    console.error("Ошибка базы Supabase:", response.status, text);
    throw new Error("Не удалось обратиться к базе данных.");
  }

  return text ? JSON.parse(text) : null;
}

async function telegram(method: string, payload: Record<string, unknown> = {}): Promise<any> {
  if (!BOT_TOKEN) {
    throw new Error("Не задан TELEGRAM_BOT_TOKEN.");
  }

  const response = await fetch(`${TELEGRAM_API}/bot${BOT_TOKEN}/${method}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  const rawBody = await response.text();
  let result: any = {};
  try {
    result = rawBody ? JSON.parse(rawBody) : {};
  } catch {
    result = {};
  }

  if (!response.ok || result.ok !== true) {
    const errorCode = Number.isFinite(Number(result.error_code)) ? Number(result.error_code) : response.status;
    const description = String(result.description ?? rawBody ?? "Пустой ответ Telegram API").trim();
    console.error(`Ошибка Telegram API (${method}):`, {
      httpStatus: response.status,
      errorCode,
      description,
    });
    throw new Error(`Telegram API ${method}: HTTP ${response.status}, код ${errorCode}: ${description}`);
  }

  return result.result;
}

async function sendMessage(chatId: number, text: string, replyMarkup?: unknown): Promise<void> {
  await telegram("sendMessage", {
    chat_id: chatId,
    text,
    ...(replyMarkup ? { reply_markup: replyMarkup } : {}),
  });
}

async function getConfig(): Promise<any> {
  const rows = await databaseRequest(
    "telegram_download_bot_config?select=id,setup_code_hash,owner_chat_id,setup_completed_at&id=eq.true&limit=1",
  );
  return Array.isArray(rows) ? rows[0] ?? null : null;
}

async function sha256Hex(value: string): Promise<string> {
  const bytes = new TextEncoder().encode(value);
  const digest = await crypto.subtle.digest("SHA-256", bytes);
  return Array.from(new Uint8Array(digest))
    .map((byte) => byte.toString(16).padStart(2, "0"))
    .join("");
}

function safeEqual(a: string, b: string): boolean {
  if (a.length !== b.length) return false;
  let difference = 0;
  for (let i = 0; i < a.length; i++) {
    difference |= a.charCodeAt(i) ^ b.charCodeAt(i);
  }
  return difference === 0;
}

function isOwner(config: any, userId: number): boolean {
  return config?.owner_chat_id != null && Number(config.owner_chat_id) === userId;
}

async function setupOwner(message: any, commandParts: string[]): Promise<void> {
  if (!databaseIsConfigured()) {
    await sendMessage(Number(message.chat.id), "Хранилище файлов ещё не подключено. Команда /start уже доступна, а добавление сборок включится после настройки базы.");
    return;
  }
  const chatId = Number(message.chat.id);
  const userId = Number(message.from.id);

  if (message.chat.type !== "private") {
    await sendMessage(chatId, "Первичную настройку нужно выполнить в личном чате с ботом.");
    return;
  }

  const config = await getConfig();
  if (!config) {
    await sendMessage(chatId, "Настройка базы ещё не завершена. Обратитесь к администратору проекта.");
    return;
  }

  if (config.owner_chat_id != null || config.setup_completed_at != null) {
    await sendMessage(chatId, "Первичная настройка уже выполнена. Повторно назначить владельца этой командой нельзя.");
    return;
  }

  const suppliedCode = commandParts[1] ?? "";
  if (!suppliedCode) {
    await sendMessage(chatId, "Укажите одноразовый код: /setup КОД");
    return;
  }

  const suppliedHash = await sha256Hex(suppliedCode);
  if (!safeEqual(suppliedHash, String(config.setup_code_hash))) {
    await sendMessage(chatId, "Код не подошёл. Проверьте его и попробуйте ещё раз.");
    return;
  }

  const updated = await databaseRequest(
    "telegram_download_bot_config?id=eq.true&owner_chat_id=is.null&setup_completed_at=is.null",
    {
      method: "PATCH",
      headers: { Prefer: "return=representation" },
      body: JSON.stringify({
        owner_chat_id: userId,
        setup_completed_at: new Date().toISOString(),
      }),
    },
  );

  if (!Array.isArray(updated) || updated.length === 0) {
    await sendMessage(chatId, "Владелец уже назначен. Дополнительная настройка не требуется.");
    return;
  }

  await sendMessage(
    chatId,
    "Вы назначены владельцем бота BOUNTY Downloads. Теперь можно добавить файлы:\n\nПришлите APK или EXE документом с подписью /setfile client или /setfile launcher.\n\nПроверить файлы: /status",
  );
}

function parseCommand(value: string): string[] {
  return value.trim().split(/\s+/).filter(Boolean);
}

async function registerFile(message: any, commandParts: string[]): Promise<void> {
  if (!databaseIsConfigured()) {
    await sendMessage(Number(message.chat.id), "Хранилище файлов ещё не подключено. Обратитесь к администратору проекта.");
    return;
  }
  const chatId = Number(message.chat.id);
  const userId = Number(message.from.id);
  const config = await getConfig();

  if (!isOwner(config, userId)) {
    await sendMessage(chatId, "Эта команда доступна только владельцу бота.");
    return;
  }

  const product = (commandParts[1] ?? "").toLowerCase();
  if (product !== "client" && product !== "launcher") {
    await sendMessage(
      chatId,
      "Укажите тип файла в подписи к документу:\n/setfile client — BOUNTY CLIENT\n/setfile launcher — BOUNTY LAUNCHER",
    );
    return;
  }

  const document = message.document ?? message.reply_to_message?.document;
  if (!document?.file_id) {
    await sendMessage(
      chatId,
      "Не вижу прикреплённого документа. Пришлите APK или EXE как файл и добавьте к нему подпись /setfile client либо /setfile launcher.",
    );
    return;
  }

  await databaseRequest("telegram_download_files?on_conflict=product_key", {
    method: "POST",
    headers: { Prefer: "resolution=merge-duplicates,return=minimal" },
    body: JSON.stringify([{
      product_key: product,
      file_id: document.file_id,
      file_unique_id: document.file_unique_id ?? null,
      file_name: document.file_name ?? (product === "client" ? "BOUNTY-CLIENT.apk" : "BOUNTY-LAUNCHER.exe"),
      file_size: document.file_size ?? null,
      mime_type: document.mime_type ?? null,
      updated_by: userId,
      updated_at: new Date().toISOString(),
    }]),
  });

  const productName = product === "client" ? "BOUNTY CLIENT" : "BOUNTY LAUNCHER";
  const sizeText = document.file_size
    ? `Размер: ${(document.file_size / 1024 / 1024).toFixed(1)} МБ.`
    : "";
  await sendMessage(
    chatId,
    `Файл ${productName} сохранён для выдачи.\nИмя: ${document.file_name ?? "без имени"}\n${sizeText}\nТеперь пользователи смогут получить его через сайт.`,
  );
}

async function showStatus(chatId: number, userId: number): Promise<void> {
  if (!databaseIsConfigured()) {
    await sendMessage(chatId, "Хранилище файлов ещё не подключено.");
    return;
  }
  const config = await getConfig();
  if (!isOwner(config, userId)) {
    await sendMessage(chatId, "Команда доступна только владельцу бота.");
    return;
  }

  const rows = await databaseRequest(
    "telegram_download_files?select=product_key,file_name,file_size,updated_at&order=product_key.asc",
  );
  const files = Array.isArray(rows) ? rows : [];
  const describe = (key: string, label: string) => {
    const file = files.find((item: any) => item.product_key === key);
    if (!file) return `${label}: файл ещё не добавлен.`;
    const size = file.file_size
      ? ` (${(Number(file.file_size) / 1024 / 1024).toFixed(1)} МБ)`
      : "";
    return `${label}: ${file.file_name}${size}`;
  };

  await sendMessage(
    chatId,
    `Состояние файлов BOUNTY Downloads:\n\n${describe("client", "BOUNTY CLIENT")}\n${describe("launcher", "BOUNTY LAUNCHER")}`,
  );
}

async function deliverFile(chatId: number, product: string): Promise<void> {
  if (product !== "client" && product !== "launcher") {
    await sendMessage(chatId, "Неизвестный тип загрузки. Выберите приложение в меню.");
    return;
  }

  if (!databaseIsConfigured()) {
    await sendMessage(chatId, "Меню BOUNTY работает, но отправка установщиков ещё не подключена. Сначала завершается настройка хранилища и добавляются файлы.");
    return;
  }

  const rows = await databaseRequest(
    `telegram_download_files?select=product_key,file_id,file_name&product_key=eq.${product}&limit=1`,
  );
  const file = Array.isArray(rows) ? rows[0] : null;

  if (!file?.file_id) {
    await sendMessage(
      chatId,
      "Эта сборка пока не добавлена. Команда проекта ещё не загрузила файл. Попробуйте позже.",
    );
    return;
  }

  const name = product === "client" ? "BOUNTY CLIENT" : "BOUNTY LAUNCHER";
  await telegram("sendDocument", {
    chat_id: chatId,
    document: file.file_id,
    caption: `${name}\nФайл: ${file.file_name}\nОфициальная сборка BOUNTY.`,
  });
}

async function handleMessage(message: any): Promise<void> {
  if (!message?.chat?.id || !message?.from || message.from.is_bot) return;

  const chatId = Number(message.chat.id);
  const text = String(message.text ?? "");
  const caption = String(message.caption ?? "");
  const commandText = text.startsWith("/") ? text : caption.startsWith("/") ? caption : "";
  const parts = parseCommand(commandText);
  const command = (parts[0] ?? "").split("@")[0].toLowerCase();

  if (command === "/setup") {
    await setupOwner(message, parts);
    return;
  }

  if (command === "/setfile") {
    await registerFile(message, parts);
    return;
  }

  if (command === "/status") {
    await showStatus(chatId, Number(message.from.id));
    return;
  }

  if (command === "/help") {
    await sendMessage(
      chatId,
      "BOUNTY Downloads отправляет установочные файлы BOUNTY прямо в этот чат.\n\nНажмите /start, чтобы открыть меню. Для получения файла выберите CLIENT или LAUNCHER.",
    );
    return;
  }

  if (command === "/start") {
    const parameter = (parts[1] ?? "").toLowerCase();
    if (parameter === "client" || parameter === "launcher") {
      await deliverFile(chatId, parameter);
      return;
    }

    await sendMessage(
      chatId,
      "Привет! Это официальный бот BOUNTY. Здесь можно открыть Mini App или получить установочные файлы.",
      {
        inline_keyboard: [
          [{ text: "Открыть BOUNTY CLIENT (Mini App)", url: "https://t.me/bl_projers_bot/bl_clien_launcher" }],
          [{ text: "Скачать BOUNTY CLIENT", callback_data: "download:client" }],
          [{ text: "Скачать BOUNTY LAUNCHER", callback_data: "download:launcher" }],
        ],
      },
    );
    return;
  }

  if (message.document && Number(message.from.id) === Number((await getConfig())?.owner_chat_id)) {
    await sendMessage(
      chatId,
      "Чтобы сохранить этот документ для пользователей, отправьте его ещё раз с подписью /setfile client или /setfile launcher.",
    );
  }
}

async function handleCallback(query: any): Promise<void> {
  if (!query?.id || !query?.message?.chat?.id) return;
  await telegram("answerCallbackQuery", { callback_query_id: query.id });
  const chatId = Number(query.message.chat.id);
  const data = String(query.data ?? "");
  if (data === "download:client") {
    await deliverFile(chatId, "client");
  } else if (data === "download:launcher") {
    await deliverFile(chatId, "launcher");
  }
}


async function configureTelegramWebhook(): Promise<any> {
  let stage = "Проверка токена Telegram через getMe";
  try {
    if (!/^\d+:[A-Za-z0-9_-]+$/.test(BOT_TOKEN)) {
      throw new Error("TELEGRAM_BOT_TOKEN имеет неверный формат. Вставьте токен целиком из @BotFather без слова bot и без пробелов.");
    }
    if (!/^[A-Za-z0-9_-]{1,256}$/.test(WEBHOOK_SECRET)) {
      throw new Error("TELEGRAM_WEBHOOK_SECRET должен содержать от 1 до 256 символов: латинские буквы, цифры, дефис или подчёркивание.");
    }

    const bot = await telegram("getMe");

    stage = "Установка webhook";
    const webhookUrl = `${SUPABASE_URL}/functions/v1/telegram-download`;
    await telegram("setWebhook", {
      url: webhookUrl,
      secret_token: WEBHOOK_SECRET,
      allowed_updates: ["message", "callback_query"],
      drop_pending_updates: false,
    });

    stage = "Регистрация команд";
    await telegram("setMyCommands", {
      commands: [
        { command: "start", description: "Открыть меню BOUNTY" },
        { command: "help", description: "Помощь" },
        { command: "status", description: "Состояние файлов (владелец)" },
      ],
    });

    stage = "Настройка кнопки меню";
    let menuButtonConfigured = true;
    try {
      await telegram("setChatMenuButton", { menu_button: { type: "commands" } });
    } catch (error) {
      menuButtonConfigured = false;
      console.warn("Не удалось настроить кнопку команд; webhook и команды уже установлены:", error);
    }

    stage = "Проверка сохранённого webhook";
    const webhookInfo = await telegram("getWebhookInfo");
    if (webhookInfo.url !== webhookUrl) {
      throw new Error("Telegram не сохранил ожидаемый адрес webhook.");
    }

    return {
      bot: {
        id: bot.id,
        username: bot.username,
        first_name: bot.first_name,
      },
      webhook: webhookInfo,
      menuButtonConfigured,
    };
  } catch (error) {
    const message = error instanceof Error ? error.message : String(error);
    throw new Error(`[${stage}] ${message}`);
  }
}

Deno.serve(async (request: Request) => {
  const requestUrl = new URL(request.url);
  const isSetupPath = requestUrl.pathname.endsWith("/setup");

  if (isSetupPath && request.method === "GET") {
    if (!BOT_TOKEN || !WEBHOOK_SECRET || !SUPABASE_URL) {
      return json({
        ok: false,
        stage: "Проверка конфигурации",
        error: "Не настроены TELEGRAM_BOT_TOKEN, TELEGRAM_WEBHOOK_SECRET или SUPABASE_URL.",
        botConfigured: Boolean(BOT_TOKEN),
        webhookSecretConfigured: Boolean(WEBHOOK_SECRET),
        supabaseUrlConfigured: Boolean(SUPABASE_URL),
      }, 503);
    }

    try {
      const configured = await configureTelegramWebhook();
      return json({
        ok: true,
        description: "Webhook Telegram установлен, команды проверены.",
        bot: configured.bot,
        url: configured.webhook.url,
        pending_update_count: configured.webhook.pending_update_count,
        last_error_message: configured.webhook.last_error_message ?? null,
        menuButtonConfigured: configured.menuButtonConfigured,
      });
    } catch (error) {
      const message = error instanceof Error ? error.message : String(error);
      const stageEnd = message.startsWith("[") ? message.indexOf("]") : -1;
      const stage = stageEnd > 1 ? message.slice(1, stageEnd) : "Настройка Telegram";
      const cleanMessage = stageEnd > 1 ? message.slice(stageEnd + 1).trim() : message;
      const hint = stage.includes("getMe")
        ? "Telegram не распознаёт текущий токен. Проверьте, что TELEGRAM_BOT_TOKEN взят именно у @BotFather для @bl_projers_bot; токен не нужно присылать в чат."
        : "Проверьте этап и сообщение ошибки. Токен и webhook-секрет не выводятся в ответ.";
      console.error("Ошибка настройки Telegram webhook:", { stage, error: cleanMessage });
      return json({ ok: false, stage, error: cleanMessage, hint }, 502);
    }
  }

  if (isSetupPath && request.method === "POST") {
    if (!BOT_TOKEN || !WEBHOOK_SECRET || !SUPABASE_URL) {
      return json({ ok: false, error: "В Supabase не настроены параметры Telegram webhook." }, 503);
    }
    const suppliedSetupSecret = (request.headers.get("X-Bounty-Setup-Secret") ?? "").trim();
    if (!safeEqual(suppliedSetupSecret, WEBHOOK_SECRET)) {
      return json({ ok: false, error: "Секрет настройки не совпадает с TELEGRAM_WEBHOOK_SECRET в Supabase." }, 401);
    }
    try {
      const configured = await configureTelegramWebhook();
      return json({
        ok: true,
        description: "Webhook Telegram установлен, команды проверены.",
        bot: configured.bot,
        url: configured.webhook.url,
        pending_update_count: configured.webhook.pending_update_count,
        last_error_message: configured.webhook.last_error_message ?? null,
        menuButtonConfigured: configured.menuButtonConfigured,
      });
    } catch (error) {
      const message = error instanceof Error ? error.message : String(error);
      const stageEnd = message.startsWith("[") ? message.indexOf("]") : -1;
      const stage = stageEnd > 1 ? message.slice(1, stageEnd) : "Настройка Telegram";
      const cleanMessage = stageEnd > 1 ? message.slice(stageEnd + 1).trim() : message;
      console.error("Ошибка POST-настройки Telegram webhook:", { stage, error: cleanMessage });
      return json({ ok: false, stage, error: cleanMessage }, 502);
    }
  }

  if (request.method === "GET") {
    return json({
      ok: true,
      service: "BOUNTY Downloads",
      botConfigured: Boolean(BOT_TOKEN),
      webhookSecretConfigured: Boolean(WEBHOOK_SECRET),
      databaseConfigured: Boolean(SUPABASE_URL && DATABASE_KEY)
    });
  }

  if (request.method !== "POST") {
    return json({ ok: false, error: "Метод не поддерживается." }, 405);
  }

  if (!BOT_TOKEN || !WEBHOOK_SECRET) {
    return json({ ok: false, error: "Не настроены TELEGRAM_BOT_TOKEN и/или TELEGRAM_WEBHOOK_SECRET." }, 503);
  }

  const receivedSecret = request.headers.get("X-Telegram-Bot-Api-Secret-Token") ?? "";
  if (!safeEqual(receivedSecret, WEBHOOK_SECRET)) {
    return json({ ok: false, error: "Недействительная подпись webhook." }, 401);
  }

  let update: any;
  try {
    update = await request.json();
  } catch {
    return json({ ok: false, error: "Некорректный JSON." }, 400);
  }

  try {
    const databaseReady = databaseIsConfigured();
    if (databaseReady && Number.isSafeInteger(update.update_id)) {
      const previous = await databaseRequest(
        "telegram_download_updates?select=update_id&update_id=eq." + update.update_id + "&limit=1"
      );
      if (Array.isArray(previous) && previous.length > 0) {
        return json({ ok: true, duplicate: true });
      }
    }

    if (update.message) await handleMessage(update.message);
    if (update.callback_query) await handleCallback(update.callback_query);

    if (databaseReady && Number.isSafeInteger(update.update_id)) {
      await databaseRequest("telegram_download_updates?on_conflict=update_id", {
        method: "POST",
        headers: { Prefer: "resolution=ignore-duplicates,return=minimal" },
        body: JSON.stringify([{ update_id: update.update_id }])
      });
    }

    return json({ ok: true });
  } catch (error) {
    console.error("Ошибка обработки Telegram update:", error);
    return json({ ok: false, error: "Не удалось обработать сообщение Telegram." }, 500);
  }
});
