(() => {
  "use strict";

  // Открываем именно чат бота. Выбор файла выполняется уже внутри Telegram
  // после команды /start, без параметров start=client/launcher.
  const BOT_URL = "https://t.me/bl_projers_bot";

  document.querySelectorAll("[data-download-product]").forEach((button) => {
    const product = button.dataset.downloadProduct;
    if (product !== "client" && product !== "launcher") return;

    button.href = BOT_URL;
    button.target = "_blank";
    button.rel = "noopener noreferrer";
  });
})();
