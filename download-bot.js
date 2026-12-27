(() => {
  "use strict";

  // Укажи username бота без символа @ после его создания через @BotFather.
  const BOT_USERNAME = "BOT_USERNAME_HERE";

  const buttons = document.querySelectorAll("[data-download-product]");
  const usernameIsConfigured =
    BOT_USERNAME !== "BOT_USERNAME_HERE" &&
    /^[A-Za-z0-9_]{5,32}$/.test(BOT_USERNAME);

  function showNotice(message) {
    let notice = document.getElementById("downloadNotice");
    if (!notice) {
      notice = document.createElement("div");
      notice.id = "downloadNotice";
      notice.setAttribute("role", "status");
      notice.style.cssText = [
        "position:fixed",
        "left:50%",
        "bottom:24px",
        "transform:translateX(-50%)",
        "z-index:9999",
        "width:min(520px,calc(100% - 32px))",
        "padding:14px 18px",
        "border:1px solid #444",
        "border-radius:14px",
        "background:#181818",
        "color:#f5f5f3",
        "font:600 12px/1.5 Manrope,Arial,sans-serif",
        "box-shadow:0 12px 40px #0009",
        "text-align:center"
      ].join(";");
      document.body.appendChild(notice);
    }

    notice.textContent = message;
    notice.style.display = "block";
    window.clearTimeout(showNotice.timer);
    showNotice.timer = window.setTimeout(() => {
      notice.style.display = "none";
    }, 4200);
  }

  buttons.forEach((button) => {
    const product = button.dataset.downloadProduct;
    if (product !== "client" && product !== "launcher") return;

    if (!usernameIsConfigured) {
      button.href = "#apps";
      button.addEventListener("click", (event) => {
        event.preventDefault();
        showNotice("Telegram-бот ещё не подключён. Команда проекта завершает настройку выдачи файлов.");
      });
      return;
    }

    button.href = `https://t.me/${BOT_USERNAME}?start=${product}`;
    button.target = "_blank";
    button.rel = "noopener noreferrer";
  });
})();
