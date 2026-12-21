import * as skinview3d from "skinview3d";
import { recommendPerformanceSettings } from "./performance-recommendations.js";
import "./styles.css";

const api = window.bounty;
const $ = (selector) => document.querySelector(selector);
const $$ = (selector) => [...document.querySelectorAll(selector)];

const state = {
  settings: {},
  instances: [],
  versions: [],
  latest: "",
  selectedInstanceId: "",
  tasks: [],
  projectType: "mod",
  catalogSource: "modrinth",
  catalogSources: { curseForgeConfigured: false },
  versionFilter: "all",
  versionSort: "newest",
  hardware: {},
  versionLoader: "vanilla",
  projects: [],
  skin: "",
  currentPage: "home",
  pendingProject: null,
  maxRamMb: 4096,
  totalRamMb: 8192,
  skinEditorReady: false,
  tourIndex: 0,
  overlayHotkeyDraft: "F8",
};

let skinViewers = [];
let skinViewersInitialized = false;
let audioContext = null;
let searchTimer = null;
let tourSpeechPending = false;

const pageTitles = {
  home: "Главная",
  instances: "Мои сборки",
  versions: "Версии игры",
  catalog: "Каталог",
  skins: "Скины",
  downloads: "Загрузки",
  help: "Помощь",
  settings: "Настройки",
  licenses: "О программе",
};

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (char) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  })[char]);
}

function formatNumber(value) {
  const num = Number(value || 0);
  if (num >= 1000000) return (num / 1000000).toFixed(1).replace(".", ",") + " млн";
  if (num >= 1000) return Math.round(num / 1000) + " тыс.";
  return String(num);
}

function formatBytes(value) {
  const bytes = Math.max(0, Number(value) || 0);
  if (bytes >= 1024 ** 3) return (bytes / (1024 ** 3)).toFixed(2).replace(".", ",") + " ГБ";
  if (bytes >= 1024 ** 2) return (bytes / (1024 ** 2)).toFixed(1).replace(".", ",") + " МБ";
  if (bytes >= 1024) return (bytes / 1024).toFixed(0) + " КБ";
  return bytes + " Б";
}


const overlayKeyNames = {
  Control: "Ctrl",
  Alt: "Alt",
  Shift: "Shift",
  Super: "Win",
  Space: "Space",
  Tab: "Tab",
  Backspace: "Backspace",
  Delete: "Delete",
  Insert: "Insert",
  Home: "Home",
  End: "End",
  PageUp: "Page Up",
  PageDown: "Page Down",
  Up: "↑",
  Down: "↓",
  Left: "←",
  Right: "→",
  Enter: "Enter",
  Escape: "Esc",
  Capslock: "Caps Lock",
  Numlock: "Num Lock",
  Scrolllock: "Scroll Lock",
  Minus: "-", Equal: "=", BracketLeft: "[", BracketRight: "]",
  Backslash: "\\", Semicolon: ";", Quote: "'", Backquote: "`",
  Comma: ",", Period: ".", Slash: "/", IntlBackslash: "\\",
};

let overlayHotkeyCapturing = false;
let overlayHotkeyPreview = "";

function formatOverlayHotkey(value) {
  return String(value || "F8").split("+").map((part) => overlayKeyNames[part] || part).join(" + ");
}

function getOverlayPrimaryKey(event) {
  const code = String(event.code || "");
  if (/^Key[A-Z]$/.test(code)) return code.slice(3);
  if (/^Digit[0-9]$/.test(code)) return code.slice(5);
  if (/^F([1-9]|1[0-9]|2[0-4])$/.test(code)) return code;
  if (/^Numpad[0-9]$/.test(code)) return "num" + code.slice(6);
  const named = {
    Space: "Space",
    Tab: "Tab",
    Backspace: "Backspace",
    Delete: "Delete",
    Insert: "Insert",
    Home: "Home",
    End: "End",
    PageUp: "PageUp",
    PageDown: "PageDown",
    ArrowUp: "Up",
    ArrowDown: "Down",
    ArrowLeft: "Left",
    ArrowRight: "Right",
    Enter: "Enter",
    NumpadEnter: "Enter",
    Escape: "Escape",
    CapsLock: "Capslock",
    NumLock: "Numlock",
    ScrollLock: "Scrolllock",
    NumpadAdd: "numadd",
    NumpadSubtract: "numsub",
    NumpadMultiply: "nummult",
    NumpadDivide: "numdiv",
    NumpadDecimal: "numdec",
    Minus: "Minus", Equal: "Equal",
    BracketLeft: "BracketLeft", BracketRight: "BracketRight",
    Backslash: "Backslash", Semicolon: "Semicolon",
    Quote: "Quote", Backquote: "Backquote",
    Comma: "Comma", Period: "Period", Slash: "Slash",
    IntlBackslash: "IntlBackslash",
  };
  return named[code] || null;
}

function overlayModifiersFromEvent(event) {
  const modifiers = [];
  if (event.ctrlKey) modifiers.push("Control");
  if (event.altKey) modifiers.push("Alt");
  if (event.shiftKey) modifiers.push("Shift");
  if (event.metaKey) modifiers.push("Super");
  return modifiers;
}

function renderOverlayHotkeyField(status) {
  const button = $("#overlay-hotkey-capture");
  if (!button) return;
  const value = $("#overlay-hotkey-value");
  const action = $("#overlay-hotkey-action");
  const statusElement = $("#overlay-hotkey-status");
  button.classList.toggle("is-capturing", overlayHotkeyCapturing);
  button.classList.toggle("has-pending", !overlayHotkeyCapturing && state.overlayHotkeyDraft !== (state.settings.overlayHotkey || "F8"));
  button.setAttribute("aria-pressed", overlayHotkeyCapturing ? "true" : "false");
  value.textContent = overlayHotkeyCapturing
    ? (overlayHotkeyPreview || "НАЖМИ КЛАВИШУ")
    : formatOverlayHotkey(state.overlayHotkeyDraft);
  action.textContent = overlayHotkeyCapturing ? "Ожидание нажатия…" : "Нажми, чтобы изменить";
  if (statusElement && status) statusElement.textContent = status;
}

function startOverlayHotkeyCapture() {
  if (overlayHotkeyCapturing) {
    cancelOverlayHotkeyCapture();
    return;
  }
  overlayHotkeyCapturing = true;
  overlayHotkeyPreview = "";
  renderOverlayHotkeyField("Ожидаю нажатие. Удерживай модификатор для сочетания; Escape отменяет запись.");
}

function endOverlayHotkeyCapture() {
  if (!overlayHotkeyCapturing) return;
  overlayHotkeyCapturing = false;
  overlayHotkeyPreview = "";
}

function cancelOverlayHotkeyCapture() {
  if (!overlayHotkeyCapturing) return;
  endOverlayHotkeyCapture();
  renderOverlayHotkeyField("Запись отменена. Текущая клавиша не изменена.");
}

function captureOverlayHotkeyKey(event) {
  if (!overlayHotkeyCapturing) return;
  if (["Control", "Alt", "Shift", "Meta"].includes(event.key)) {
    event.preventDefault();
    event.stopPropagation();
    event.stopImmediatePropagation();
    const modifiers = overlayModifiersFromEvent(event);
    overlayHotkeyPreview = modifiers.map((part) => overlayKeyNames[part]).join(" + ") + " + …";
    renderOverlayHotkeyField("Удерживай комбинацию и нажми основную клавишу.");
    return;
  }
  event.preventDefault();
  event.stopPropagation();
  event.stopImmediatePropagation();
  if (event.repeat) return;
  if (event.key === "Escape") {
    cancelOverlayHotkeyCapture();
    return;
  }
  const key = getOverlayPrimaryKey(event);
  if (!key) {
    overlayHotkeyPreview = "";
    renderOverlayHotkeyField("Эта клавиша не поддерживается. Нажми другую или Escape для отмены.");
    return;
  }
  const accelerator = [...overlayModifiersFromEvent(event), key].join("+");
  state.overlayHotkeyDraft = accelerator;
  endOverlayHotkeyCapture();
  renderOverlayHotkeyField("Клавиша выбрана. Нажми «Сохранить», чтобы применить её.");
}

function compareMinecraftVersions(a, b) {
  const parse = (value) => String(value || "0").match(/^(\d+)\.(\d+)(?:\.(\d+))?/);
  const left = parse(a), right = parse(b);
  if (!left || !right) return 0;
  for (let i = 1; i <= 3; i += 1) {
    const diff = Number(left[i] || 0) - Number(right[i] || 0);
    if (diff) return diff;
  }
  return 0;
}

function showToast(message, type = "normal") {
  const container = $("#toast-container");
  const toast = document.createElement("div");
  toast.className = "toast " + type;
  toast.textContent = message;
  container.appendChild(toast);
  requestAnimationFrame(() => toast.classList.add("visible"));
  setTimeout(() => {
    toast.classList.remove("visible");
    setTimeout(() => toast.remove(), 220);
  }, 3400);
}

function playClick() {
  if (state.settings.soundsEnabled === false) return;
  try {
    audioContext ||= new AudioContext();
    if (audioContext.state === "suspended") audioContext.resume();
    const oscillator = audioContext.createOscillator();
    const gain = audioContext.createGain();
    oscillator.type = "sine";
    oscillator.frequency.setValueAtTime(620, audioContext.currentTime);
    oscillator.frequency.exponentialRampToValueAtTime(440, audioContext.currentTime + 0.055);
    gain.gain.setValueAtTime(0.0001, audioContext.currentTime);
    gain.gain.exponentialRampToValueAtTime(0.024, audioContext.currentTime + 0.005);
    gain.gain.exponentialRampToValueAtTime(0.0001, audioContext.currentTime + 0.075);
    oscillator.connect(gain);
    gain.connect(audioContext.destination);
    oscillator.start();
    oscillator.stop(audioContext.currentTime + 0.08);
  } catch {
    // Sound is optional; the interface remains usable if audio is unavailable.
  }
}

function stopTourSpeech() {
  tourSpeechPending = false;
  if ("speechSynthesis" in window) window.speechSynthesis.cancel();
}

function speakTourStep() {
  const status = $("#tour-speech-status");
  if (state.settings.voiceHintsEnabled === false) {
    tourSpeechPending = false;
    if (status) status.textContent = "Озвучивание отключено в настройках.";
    return;
  }
  if (!("speechSynthesis" in window) || typeof SpeechSynthesisUtterance === "undefined") {
    if (status) status.textContent = "Голосовое озвучивание недоступно на этом компьютере.";
    return;
  }
  const step = tourSteps[state.tourIndex];
  if (!step) return;
  const speech = window.speechSynthesis;
  speech.cancel();
  const utterance = new SpeechSynthesisUtterance(step.title + ". " + step.text);
  utterance.lang = "ru-RU";
  utterance.rate = 0.96;
  utterance.pitch = 1;
  utterance.volume = 1;
  const voices = speech.getVoices();
  const russianVoice = voices.find((voice) => /^ru([_-]|$)/i.test(voice.lang));
  if (russianVoice) utterance.voice = russianVoice;
  if (status) status.textContent = russianVoice
    ? "Русский голос Windows · озвучивание…"
    : "Озвучивание голосом Windows…";
  utterance.onstart = () => {
    tourSpeechPending = false;
    if (status) status.textContent = "Сейчас звучит голосовая подсказка.";
  };
  utterance.onend = () => {
    if (status) status.textContent = "Подсказка озвучена.";
  };
  utterance.onerror = (event) => {
    if (event.error === "canceled" || event.error === "interrupted") return;
    if (event.error === "not-allowed" || event.error === "service-not-allowed") {
      tourSpeechPending = true;
      if (status) status.textContent = "Нажми в окне приложения, чтобы разрешить озвучивание.";
    } else if (status) {
      status.textContent = "Голос Windows недоступен. Проверь установленные речевые голоса.";
    }
  };
  try {
    speech.speak(utterance);
    if (status && !russianVoice) status.textContent = "Используется голос Windows по умолчанию. Для русского произношения нужен русский голос.";
  } catch {
    tourSpeechPending = true;
    if (status) status.textContent = "Нажми в окне приложения, чтобы запустить озвучивание.";
  }
}

function announceTourStep() {
  const card = $("#tour-card");
  if (card && state.settings.motionEnabled !== false) {
    card.classList.remove("step-enter");
    void card.offsetWidth;
    card.classList.add("step-enter");
  }
  playClick();
  speakTourStep();
}

function navigate(page) {
  if (!pageTitles[page]) return;
  const previous = state.currentPage;
  state.currentPage = page;
  const nextPage = $("#page-" + page);
  for (const item of $$(".page")) {
    const active = item === nextPage;
    item.classList.toggle("active", active);
    if (active && previous !== page && state.settings.motionEnabled !== false) {
      item.classList.remove("page-entering");
      void item.offsetWidth;
      item.classList.add("page-entering");
      window.setTimeout(() => item.classList.remove("page-entering"), 320);
    } else if (active) item.classList.remove("page-entering");
  }
  for (const item of $$(".nav-item[data-page]")) item.classList.toggle("active", item.dataset.page === page);
  $("#breadcrumb-current").textContent = pageTitles[page];
  if (page === "instances") renderInstances();
  if (page === "versions") renderVersions();
  if (page === "downloads") renderDownloads();
  if (page === "catalog" && state.projects.length === 0) searchCatalog();
  if (page === "skins") {
    if (!skinViewersInitialized) initSkinViewers();
    for (const viewer of skinViewers) viewer.renderPaused = false;
    resizeSkinViewers();
  } else {
    for (const viewer of skinViewers) viewer.renderPaused = true;
  }
}

function selectedInstance() {
  return state.instances.find((instance) => instance.id === state.selectedInstanceId) || state.instances[0] || null;
}

function isInstalled(instance) {
  return !!(instance && instance.installedVersion);
}

function renderHome() {
  const instance = selectedInstance();
  const settings = state.settings;
  $("#sidebar-nickname").textContent = settings.nickname || "Player";
  $("#skin-name").textContent = settings.nickname || "Player";
  $("#home-latest-version").textContent = state.latest || "—";
  $("#home-ram-value").textContent = Math.round((settings.ramMb || 4096) / 1024) + " ГБ";
  $("#home-ram-bar").style.width = Math.min(100, ((settings.ramMb || 4096) / 16384) * 100) + "%";
  $("#home-downloads-value").textContent = String(state.tasks.filter((task) => task.status === "running" || task.status === "cancelling").length);
  $("#hero-instance-name").textContent = instance ? instance.name : "Minecraft Java Edition";
  $("#hero-instance-description").textContent = instance
    ? "Minecraft " + (instance.mcVersion || "—") + " · " + (instance.overlayManaged ? "BOUNTY Client" : instance.loader === "fabric" ? "Fabric" : "Vanilla") + " · отдельная игровая папка"
    : "Скачай игру один раз — лаунчер сам подготовит файлы и Java.";
  $("#hero-version-tag").textContent = instance ? "MINECRAFT " + (instance.mcVersion || "—") : "MINECRAFT JAVA";
  $("#hero-loader-tag").textContent = instance?.overlayManaged ? "BOUNTY CLIENT" : instance?.loader === "fabric" ? "FABRIC" : "VANILLA";
  $("#play-btn-label").textContent = instance ? (isInstalled(instance) ? "Играть" : "Скачать игру") : "Скачать Minecraft";
  $("#hero-bottom-status").textContent = instance
    ? (isInstalled(instance) ? "Сборка готова к запуску" : "Сборка ожидает установки")
    : "Готов к установке Minecraft";
  $("#home-profile-mode").textContent = "OFFLINE";
  renderHomeInstanceStrip();
  renderInstanceContext();
}

function renderHomeInstanceStrip() {
  const container = $("#home-instance-list");
  const recent = state.instances.slice(-3).reverse();
  if (!recent.length) {
    container.innerHTML = '<div class="empty-inline">Пока нет сборок. Создай профиль, чтобы начать.</div>';
    return;
  }
  container.innerHTML = recent.map((instance) => (
    '<button class="instance-mini ' + (instance.id === state.selectedInstanceId ? "selected" : "") + '" data-select-instance="' + escapeHtml(instance.id) + '">' +
      '<span class="mini-instance-copy"><strong>' + escapeHtml(instance.name) + '</strong><small>' + escapeHtml(instance.mcVersion || "Версия не выбрана") + " · " + (instance.overlayManaged ? "BOUNTY Client" : instance.loader === "fabric" ? "Fabric" : "Vanilla") + '</small></span></button>'
  )).join("");
}

function renderInstanceContext() {
  const instance = selectedInstance();
  const context = $("#catalog-context");
  if (!context) return;
  if (!instance) {
    context.innerHTML = '<span class="context-marker"></span> Сначала создай сборку — каталог покажет совместимые дополнения.';
  } else {
    context.innerHTML = '<span class="context-marker"></span> Выбрана сборка <strong>' + escapeHtml(instance.name) + '</strong> · Minecraft ' + escapeHtml(instance.mcVersion || "—") + " · " + (instance.overlayManaged ? "BOUNTY Client" : instance.loader === "fabric" ? "Fabric" : "Vanilla");
  }
}

function renderInstances() {
  const query = ($("#instance-search")?.value || "").trim().toLowerCase();
  const visible = state.instances.filter((instance) =>
    (instance.name || "").toLowerCase().includes(query) ||
    (instance.mcVersion || "").toLowerCase().includes(query)
  );
  $("#instance-total").textContent = visible.length + " сборок";
  const container = $("#instance-grid");
  if (!visible.length) {
    container.innerHTML = '<div class="empty-state wide-empty"><strong>' +
      (query ? "Ничего не найдено" : "СБОРОК ПОКА НЕТ") +
      '</strong><span>' + (query ? "Измени поисковый запрос." : "Создай профиль, чтобы хранить несколько версий Minecraft отдельно.") +
      '</span><button class="primary-button" id="empty-create-btn">Создать сборку</button></div>';
    $("#empty-create-btn")?.addEventListener("click", openCreateModal);
    return;
  }
  const gameArt = [
    "https://www.minecraft.net/content/dam/minecraftnet/games/minecraft/screenshots/PDP-US-Bundle-Screenshot-2.png?v=1737055163597",
    "https://www.minecraft.net/content/dam/minecraftnet/games/minecraft/screenshots/PDP-Gallery_OV_2_16x9.jpg?v=1733855399835",
    "https://www.minecraft.net/content/dam/minecraftnet/games/minecraft/screenshots/PDP-Gallery_OV_6_16x9.jpg?v=1733855400702",
    "https://www.minecraft.net/content/dam/minecraftnet/games/minecraft/screenshots/PDP-Gallery_OV_1_16x9.jpg?v=1733855399540",
    "https://www.minecraft.net/content/dam/minecraftnet/games/minecraft/screenshots/PDP-Gallery_OV_5_16x9.jpg?v=1733855400529",
  ];
  container.innerHTML = visible.map((instance, index) => {
    const gameImage = gameArt[index % gameArt.length];
    const active = instance.id === state.selectedInstanceId;
    const installed = isInstalled(instance);
    return '<article class="instance-card ' + (active ? "active-instance" : "") + '">' +
      '<div class="instance-card-art"><img class="instance-game-art" src="' + gameImage + '" alt="Minecraft Java Edition" loading="lazy">' +
      '<span class="instance-card-edition">MINECRAFT JAVA</span><span class="instance-card-code">' + escapeHtml(instance.mcVersion || "—") + '</span></div>' +
      '<div class="instance-card-info"><div class="instance-card-title"><h3>' + escapeHtml(instance.name) + '</h3><span class="instance-card-tag">' + (instance.overlayManaged ? "BOUNTY CLIENT" : instance.loader === "fabric" ? "FABRIC" : "VANILLA") + '</span></div>' +
      '<span>' + escapeHtml(instance.mcVersion || "Версия не выбрана") + " · " + (installed ? "Установлена" : "Не установлена") + '</span></div>' +
      '<div class="instance-card-actions"><button class="instance-select-button ' + (active ? "chosen" : "") + '" data-select-instance="' + escapeHtml(instance.id) + '">' + (active ? "Выбрана" : "Выбрать") + '</button>' +
      '<button class="instance-play-button" data-instance-action="' + escapeHtml(instance.id) + '">' + (installed ? "Запустить" : "Установить") + '</button>' +
      '<button class="instance-delete-button" data-delete-instance="' + escapeHtml(instance.id) + '">Удалить</button></div></article>';
  }).join("");
  for (const img of container.querySelectorAll("img.instance-game-art")) {
    img.addEventListener("error", () => img.closest(".instance-card-art")?.classList.add("image-unavailable"), { once: true });
  }
}

function versionTypeLabel(type) {
  return ({ release: "Релиз", snapshot: "Снапшот", old_beta: "Beta", old_alpha: "Alpha" })[type] || "Другая версия";
}
function renderVersions() {
  const query = ($("#version-search")?.value || "").trim().toLowerCase();
  const maxRecommended = state.hardware?.recommendedMaxVersion || "1.16.5";
  const visible = state.versions.filter((version) => {
    const matchesQuery = version.id.toLowerCase().includes(query);
    const compatible = version.type === "release" && (maxRecommended === "latest" || compareMinecraftVersions(version.id, maxRecommended) <= 0);
    const matchesFilter = state.versionFilter === "all" ? true : state.versionFilter === "recommended" ? compatible : version.type === state.versionFilter;
    return matchesQuery && matchesFilter;
  }).sort((left, right) => {
    if (state.versionSort === "oldest") return String(left.releaseTime || "").localeCompare(String(right.releaseTime || ""));
    if (state.versionSort === "name-asc") return left.id.localeCompare(right.id, "en", { numeric: true });
    return String(right.releaseTime || "").localeCompare(String(left.releaseTime || ""));
  });
  const container = $("#version-list");
  if (!visible.length) { container.innerHTML = '<div class="empty-inline">Нет версий, подходящих под этот поиск.</div>'; return; }
  container.innerHTML = visible.map((version) => {
    const isLatest = version.id === state.latest;
    const date = version.releaseTime ? new Date(version.releaseTime).toLocaleDateString("ru-RU") : "—";
    const recommended = version.type === "release" && (maxRecommended === "latest" || compareMinecraftVersions(version.id, maxRecommended) <= 0);
    const alreadyInstalled = state.instances.some((item) => item.mcVersion === version.id && ((item.loader || "vanilla") === state.versionLoader || (version.id === "26.4.1" && item.overlayManaged)) && isInstalled(item));
    return '<div class="version-row"><div class="version-type-dot ' + (version.type === "release" ? "release" : "snapshot") + '"></div>' +
      '<div class="version-name"><strong>' + escapeHtml(version.id) + '</strong><span>' + escapeHtml(versionTypeLabel(version.type)) + '</span></div>' +
      '<div class="version-date">' + escapeHtml(date) + '</div>' +
      (isLatest ? '<span class="latest-pill">Актуальная</span>' : recommended ? '<span class="latest-pill">Рекомендуется</span>' : "") +
      '<button class="version-install-button" data-install-version="' + escapeHtml(version.id) + '">' + (alreadyInstalled ? "Выбрать" : "Установить") + '</button></div>';
  }).join("");
}

function renderCatalog(results = state.projects) {
  const container = $("#catalog-grid");
  if (!results.length) {
    container.innerHTML = '<div class="empty-state"><strong>Ничего не найдено</strong><span>Измени запрос или выбери другую категорию.</span></div>';
    return;
  }
  container.innerHTML = results.map((project) => {
    const icon = project.icon
      ? '<img class="project-icon" src="' + escapeHtml(project.icon) + '" alt="" loading="lazy">'
      : '<div class="project-icon project-icon-empty">' + escapeHtml(project.title.slice(0, 1).toUpperCase()) + '</div>';
    return '<article class="project-card"><div class="project-card-head">' + icon +
      '<div class="project-title-copy"><strong>' + escapeHtml(project.title) + '</strong><span>' + escapeHtml(project.author || "Автор неизвестен") + '</span></div></div>' +
      '<p>' + escapeHtml(project.description || "Нет описания.") + '</p>' +
      '<div class="project-card-meta"><span>' + formatNumber(project.downloads) + ' загрузок</span><span>' + escapeHtml((project.categories || []).slice(0, 2).join(" · ")) + '</span></div>' +
      '<button class="project-install-button" data-install-project="' + escapeHtml(project.id) + '" data-project-type="' + escapeHtml(project.projectType || state.projectType) + '" data-project-source="' + escapeHtml(project.source || state.catalogSource) + '">' +
      (state.projectType === "modpack" ? "Скачать сборку" : "Установить") + '</button></article>';
  }).join("");
  for (const img of container.querySelectorAll("img.project-icon")) {
    img.addEventListener("error", () => {
      const fallback = document.createElement("div");
      fallback.className = "project-icon project-icon-empty";
      fallback.textContent = img.closest(".project-card")?.querySelector(".project-title-copy strong")?.textContent?.slice(0, 1) || "M";
      img.replaceWith(fallback);
    }, { once: true });
  }
}

function renderDownloads() {
  const active = state.tasks.filter((task) => task.status === "running" || task.status === "cancelling");
  $("#downloads-active").textContent = String(active.length);
  $("#downloads-completed").textContent = String(state.tasks.filter((task) => task.status === "completed").length);
  $("#downloads-failed").textContent = String(state.tasks.filter((task) => task.status === "failed" || task.status === "cancelled").length);
  $("#active-download-count").textContent = String(active.length);
  $("#home-downloads-value").textContent = String(active.length);
  const container = $("#downloads-list");
  if (!state.tasks.length) {
    container.innerHTML = '<div class="empty-state"><strong>Загрузок пока нет</strong><span>Тут будут видны установка Minecraft, Java, Fabric и файлы из каталога.</span></div>';
    return;
  }
  container.innerHTML = [...state.tasks].sort((a, b) => b.createdAt - a.createdAt).map((task) => {
    const status = task.status === "completed" ? "Завершено" :
      task.status === "failed" ? "Ошибка" :
      task.status === "cancelled" ? "Остановлено" :
      task.status === "resuming" ? "Продолжается" :
      task.status === "cancelling" ? "Остановка" : "Загрузка";
    const activeTask = task.status === "running" || task.status === "cancelling";
    const cancel = activeTask
      ? '<button class="cancel-download" data-cancel-task="' + escapeHtml(task.id) + '" ' + (task.status === "cancelling" ? "disabled" : "") + '>Остановить</button>'
      : "";
    const resume = task.canResume && (task.status === "cancelled" || task.status === "failed")
      ? '<button class="resume-download" data-resume-task="' + escapeHtml(task.id) + '">Продолжить</button>'
      : "";
    const total = Math.max(0, Number(task.totalBytes) || 0);
    const downloaded = Math.max(0, Number(task.downloadedBytes) || 0);
    const hasByteTotal = total > 0;
    const percent = task.status === "completed" ? 100 : hasByteTotal ? Math.max(0, Math.min(100, downloaded / total * 100)) : 0;
    const detail = task.status === "completed"
      ? "Загрузка завершена"
      : hasByteTotal
        ? formatBytes(downloaded) + " из " + formatBytes(total)
        : (task.detail || "Подготовка загрузки…");
    const percentLabel = task.status === "completed" ? "100%" : hasByteTotal ? Math.round(percent) + "%" : "—";
    return '<article class="download-row" data-task-id="' + escapeHtml(task.id) + '"><div class="download-main">' +
      '<div class="download-title-row"><strong>' + escapeHtml(task.title) + '</strong><span class="download-status ' + escapeHtml(task.status) + '">' + status + '</span></div>' +
      '<span class="download-detail" data-download-detail>' + escapeHtml(detail) + '</span>' +
      '<div class="download-progress"><span data-download-bar style="width:' + percent + '%"></span></div></div>' +
      '<div class="download-percent" data-download-percent>' + percentLabel + '</div><div class="download-actions">' + cancel + resume + '</div></article>';
  }).join("");
}

function setTask(task) {
  const index = state.tasks.findIndex((item) => item.id === task.id);
  const previous = index >= 0 ? state.tasks[index] : null;
  if (index >= 0) state.tasks[index] = { ...state.tasks[index], ...task };
  else state.tasks.unshift(task);
  state.tasks = state.tasks.slice(0, 14);
  const statusChanged = !previous || previous.status !== task.status;
  if (statusChanged) {
    renderDownloads();
  } else {
    const row = $('#downloads-list [data-task-id="' + CSS.escape(task.id) + '"]');
    if (row) {
      const current = state.tasks.find((item) => item.id === task.id) || task;
      const total = Math.max(0, Number(current.totalBytes) || 0);
      const downloaded = Math.max(0, Number(current.downloadedBytes) || 0);
      const hasByteTotal = total > 0;
      const percent = current.status === "completed" ? 100 : hasByteTotal ? Math.max(0, Math.min(100, downloaded / total * 100)) : 0;
      const detail = current.status === "completed"
        ? "Загрузка завершена"
        : hasByteTotal
          ? formatBytes(downloaded) + " из " + formatBytes(total)
          : (current.detail || "Подготовка загрузки…");
      row.querySelector("[data-download-detail]").textContent = detail;
      row.querySelector("[data-download-bar]").style.width = percent + "%";
      row.querySelector("[data-download-percent]").textContent =
        current.status === "completed" ? "100%" : hasByteTotal ? Math.round(percent) + "%" : "—";
    }
  }

  if (task.status === "resuming") {
    const previous = state.tasks.findIndex((item) => item.id === task.id);
    if (previous >= 0) state.tasks[previous] = { ...state.tasks[previous], ...task, canResume: false };
    renderDownloads();
    return;
  }
  if (task.status === "completed" && task.title === "Запуск Minecraft") {
    showToast("Minecraft запущен.");
    return;
  }
  if (task.status === "completed" && task.result?.instanceId) {
    state.selectedInstanceId = task.result.instanceId;
    api.selectInstance(task.result.instanceId).catch(() => undefined);
    refreshBootstrap(false).then(() => {
      const pending = state.pendingProject;
      if (pending && pending.instanceId === task.result.instanceId) {
        state.pendingProject = null;
        installProject(pending.projectId, pending.projectType, pending.source);
      }
    });
    if (task.title === "Установка Minecraft") {
      showToast("Minecraft установлен и добавлен в библиотеку.");
    } else {
      showToast("Игровой профиль установлен.");
    }
  } else if (task.status === "completed" && task.result?.filename) {
    showToast("Файл " + task.result.filename + " загружен.");
  } else if (task.status === "failed") {
    if (task.title === "Установка Minecraft") state.pendingProject = null;
    showToast(task.detail || "Не удалось выполнить операцию.", "error");
  } else if (task.status === "completed" && task.result?.installedVersion) {
    showToast("Minecraft установлен.");
  }
}

async function startInstall(instance, version = instance?.mcVersion || state.latest, loader = instance?.loader || state.versionLoader || "vanilla") {
  let target = instance;
  try {
    if (!version) throw new Error("Не удалось получить список версий. Проверь подключение к интернету.");
    loader = loader === "fabric" ? "fabric" : "vanilla";

    // Minecraft 26.4.1 is automatically provisioned as the BOUNTY Client profile.
    // Treat that managed profile as the selected Vanilla/Fabric choice to avoid duplicates.
    const isBountySupportedVersion = version === "26.4.1";
    if (!target || target.mcVersion !== version ||
        ((target.loader || "vanilla") !== loader && !(isBountySupportedVersion && target.overlayManaged))) {
      target = state.instances.find((item) =>
        item.mcVersion === version &&
        ((item.loader || "vanilla") === loader || (isBountySupportedVersion && item.overlayManaged))
      ) || null;
    }

    if (!target) {
      const suffix = loader === "fabric" ? " Fabric" : "";
      target = await api.createInstance({
        name: "Minecraft " + version + suffix,
        mcVersion: version,
        loader,
        loaderVersion: "latest",
      });
      await refreshBootstrap(false);
    }

    await selectInstance(target.id);
    if (isInstalled(target)) {
      navigate("home");
      showToast("Minecraft " + version + (loader === "fabric" ? " · Fabric" : "") + " уже установлен. Он выбран в библиотеке.");
      return { alreadyInstalled: true, instanceId: target.id };
    }

    const result = await api.installInstance({
      instanceId: target.id,
      minecraftVersion: version,
      loader,
      loaderVersion: target.loaderVersion || "latest",
    });
    navigate("downloads");
    showToast("Установка Minecraft " + version + (loader === "fabric" ? " · Fabric" : "") + " началась.");
    return result;
  } catch (error) {
    showToast(error.message || "Не удалось начать установку.", "error");
  }
}

async function playOrInstall() {
  const instance = selectedInstance();
  if (!instance) { navigate("versions"); showToast("Сначала выбери версию Minecraft и создай профиль."); return; }
  if (!isInstalled(instance)) return startInstall(instance);
  try {
    const result = await api.launchInstance(instance.id);
    navigate("downloads");
    showToast("Запускаем игру.");
    return result;
  } catch (error) {
    showToast(error.message || "Не удалось запустить Minecraft.", "error");
  }
}

function fillVersionSelect(select, selectedValue = "") {
  const available = state.versions;
  const remembered = state.settings.lastSelectedVersion || selectedValue;
  const chosen = available.some((version) => version.id === remembered) ? remembered : "";
  select.innerHTML = '<option value="" disabled ' + (chosen ? "" : "selected") + '>Выбери версию Minecraft</option>' + available
    .map((version) => '<option value="' + escapeHtml(version.id) + '" ' + (version.id === chosen ? "selected" : "") + '>' + escapeHtml(version.id) + " · " + escapeHtml(versionTypeLabel(version.type)) + '</option>')
    .join("");
}

function openCreateModal() {
  fillVersionSelect($("#new-instance-version"), state.settings.lastSelectedVersion || "");
  $("#new-instance-name").value = "";
  $("#new-instance-loader").value = "vanilla";
  $("#instance-modal").hidden = false;
  setTimeout(() => $("#new-instance-name").focus(), 50);
}

function closeCreateModal() {
  $("#instance-modal").hidden = true;
}

async function confirmCreateInstance() {
  const name = $("#new-instance-name").value.trim();
  const mcVersion = $("#new-instance-version").value;
  const loader = $("#new-instance-loader").value;
  if (!name) {
    showToast("Введи название сборки.", "error");
    $("#new-instance-name").focus();
    return;
  }
  try {
    if (!mcVersion) throw new Error("Выбери версию Minecraft.");
    state.settings.lastSelectedVersion = mcVersion;
    api.saveSettings({ lastSelectedVersion: mcVersion }).catch(() => undefined);
    const instance = await api.createInstance({ name, mcVersion, loader, loaderVersion: "latest" });
    state.instances.push(instance);
    state.selectedInstanceId = instance.id;
    state.settings.selectedInstanceId = instance.id;
    closeCreateModal();
    await refreshBootstrap(false);
    navigate("home");
    showToast("Профиль создан. Можно скачивать Minecraft.");
  } catch (error) {
    showToast(error.message || "Не удалось создать сборку.", "error");
  }
}

async function selectInstance(instanceId) {
  state.selectedInstanceId = instanceId;
  state.settings.selectedInstanceId = instanceId;
  await api.selectInstance(instanceId);
  renderHome();
  renderInstances();
  renderInstanceContext();
}

function updateCatalogSourceStatus() {
  const status = $("#catalog-source-status");
  if (!status) return;
  status.textContent = state.catalogSource === "curseforge"
    ? (state.catalogSources.curseForgeConfigured
      ? "CurseForge подключён. Выдача учитывает выбранную версию Minecraft."
      : "Для CurseForge нужен API-ключ: добавь его в Настройки → CurseForge.")
    : "Modrinth · поиск модов, шейдеров, ресурспаков и сборок.";
}

async function searchCatalog() {
  const query = $("#catalog-search").value.trim();
  const instance = selectedInstance();
  const container = $("#catalog-grid");
  updateCatalogSourceStatus();
  container.innerHTML = '<div class="empty-state loading-state"><div class="loader-spinner"></div><strong>Ищем дополнения</strong><span>Получаем результаты каталога.</span></div>';
  try {
    const searchResult = await api.searchProjects({
      query,
      projectType: state.projectType,
      instanceId: instance?.id || "",
      source: state.catalogSource,
    });
    state.projects = Array.isArray(searchResult) ? searchResult : Array.isArray(searchResult?.projects) ? searchResult.projects : [];
    renderCatalog();
  } catch (error) {
    const openSettings = state.catalogSource === "curseforge" && !state.catalogSources.curseForgeConfigured
      ? '<button class="secondary-button" data-page="settings">Открыть настройки</button>'
      : "";
    container.innerHTML = '<div class="empty-state"><div class="empty-state-icon">!</div><strong>Каталог недоступен</strong><span>' +
      escapeHtml(error.message || "Проверь подключение к интернету.") + '</span>' + openSettings + '</div>';
  }
}

async function installProject(projectId, projectType, source = state.catalogSource) {
  let instance = selectedInstance();
  if (source === "curseforge" && projectType === "mod" && instance && instance.loader !== "fabric") {
    showToast("Для установки модов CurseForge выбери сборку Fabric. Ресурспаки и шейдеры работают в Vanilla.", "error");
    return;
  }
  if (projectType !== "modpack") {
    try {
      if (!instance) {
        if (!state.latest) throw new Error("Список версий недоступен. Проверь подключение к интернету.");
        instance = await api.createInstance({
          name: "Minecraft",
          mcVersion: state.latest,
          loader: source === "curseforge" && projectType === "mod" ? "fabric" : "vanilla",
          loaderVersion: "latest",
        });
        await refreshBootstrap(false);
        await selectInstance(instance.id);
      }
      if (!isInstalled(instance)) {
        state.pendingProject = { projectId, projectType, instanceId: instance.id, source };
        await startInstall(instance);
        showToast("Сначала устанавливаем Minecraft. Дополнение загрузится автоматически.");
        return;
      }
    } catch (error) {
      showToast(error.message || "Не удалось подготовить Minecraft.", "error");
      return;
    }
  }
  try {
    const result = await api.installProject({
      projectId,
      projectType,
      instanceId: instance?.id || "",
      source,
    });
    navigate("downloads");
    showToast(projectType === "modpack" ? "Установка сборки началась." : "Загрузка дополнения началась.");
    return result;
  } catch (error) {
    showToast(error.message || "Не удалось начать загрузку.", "error");
  }
}

function updateCurseForgeKeyStatus() {
  const status = $("#curseforge-key-status");
  if (!status) return;
  status.textContent = state.catalogSources.curseForgeConfigured
    ? "API-ключ сохранён в зашифрованном хранилище Windows."
    : "API-ключ не добавлен. Без него CurseForge не выдаёт каталог и ссылки на файлы.";
}

async function saveCurseForgeKey(remove = false) {
  const input = $("#curseforge-api-key");
  const button = remove ? $("#curseforge-key-remove-btn") : $("#curseforge-key-save-btn");
  if (button) button.disabled = true;
  try {
    const result = await api.saveCurseForgeApiKey(remove ? "" : input.value.trim());
    state.catalogSources.curseForgeConfigured = !!result?.configured;
    input.value = "";
    updateCurseForgeKeyStatus();
    showToast(result?.configured ? "API-ключ CurseForge проверен и сохранён." : "API-ключ CurseForge удалён.");
    if (state.catalogSource === "curseforge" && result?.configured) searchCatalog();
  } catch (error) {
    showToast(error.message || "Не удалось сохранить API-ключ CurseForge.", "error");
  } finally {
    if (button) button.disabled = false;
  }
}


function updateSettingsFields() {
  const settings = state.settings;
  $("#settings-nickname").value = settings.nickname || "Player";
  $("#ram-slider").max = String(state.maxRamMb || 4096);
  $("#ram-slider").min = "1024";
  $("#ram-slider").step = "512";
  $("#ram-slider").value = String(Math.min(state.maxRamMb || 4096, settings.ramMb || 4096));
  $("#ram-max-value").textContent = (state.maxRamMb / 1024).toFixed(1).replace(".", ",") + " ГБ";
  $("#ram-limit-hint").textContent = state.totalRamMb > 0
    ? "Всего ОЗУ: " + (state.totalRamMb / 1024).toFixed(1).replace(".", ",") + " ГБ. Часть памяти оставляется системе."
    : "Не удалось определить объём ОЗУ. Для Windows оставлен безопасный резерв; проверь значение вручную.";
  $("#java-path-input").value = settings.javaPath || "";
  $("#instances-path-label").textContent = settings.instancesRoot || "";
  updateCurseForgeKeyStatus();
  $("#snow-toggle").checked = settings.snowEnabled !== false;
  $("#motion-toggle").checked = settings.motionEnabled !== false;
  $("#sound-toggle").checked = settings.soundsEnabled !== false;
  $("#voice-hints-toggle").checked = settings.voiceHintsEnabled !== false;
  $("#game-resolution").value = settings.gameResolution || "auto";
  $("#graphics-preset").value = settings.graphicsPreset || "low";
  state.overlayHotkeyDraft = settings.overlayHotkey || "F8";
  renderOverlayHotkeyField();
  updateRamLabel();
  document.body.classList.toggle("no-motion", settings.motionEnabled === false);
  toggleSnow(settings.snowEnabled !== false);
}

function autoOptimizeSettings() {
  const button = $("#auto-optimize-btn");
  const status = $("#auto-optimize-status");
  if (button) button.disabled = true;
  try {
    const recommendation = recommendPerformanceSettings(state.hardware, {
      totalMb: state.totalRamMb,
      maxRamMb: state.maxRamMb,
    });
    const slider = $("#ram-slider");
    const maximum = Math.max(1024, Number(state.maxRamMb) || recommendation.ramMb);
    slider.max = String(maximum);
    slider.value = String(Math.min(maximum, recommendation.ramMb));
    $("#graphics-preset").value = recommendation.graphicsPreset;
    updateRamLabel();
    const tierLabel = recommendation.tier === "high" ? "Высокая производительность"
      : recommendation.tier === "balanced" ? "Сбалансированный режим" : "Максимум FPS";
    if (status) {
      status.textContent = tierLabel + ". " + recommendation.explanation +
        (recommendation.detected ? "" : " Проверь характеристики вручную, если они отображаются неверно.");
    }
    showToast("Автоподбор готов. Проверь параметры и нажми «Сохранить».");
  } catch (error) {
    console.error("Automatic performance selection failed:", error);
    if (status) status.textContent = "Не удалось подобрать настройки. Ручной выбор остаётся доступен.";
    showToast("Автоподбор недоступен. Выбери параметры вручную.", "error");
  } finally {
    if (button) button.disabled = false;
  }
}

function updateRamLabel() {
  const slider = $("#ram-slider");
  const max = Number(slider.max || state.maxRamMb || 4096);
  const value = Math.min(max, Math.max(1024, Number(slider.value || 2048)));
  slider.value = String(value);
  $("#ram-value-label").textContent = (value / 1024).toFixed(value % 1024 === 0 ? 0 : 1).replace(".", ",") + " ГБ";
}

async function saveSettings() {
  const nickname = $("#settings-nickname").value.trim();
  if (!/^[A-Za-z0-9_]{3,16}$/.test(nickname)) {
    showToast("Ник должен содержать 3–16 латинских букв, цифр или _.", "error");
    return;
  }
  const next = {
    nickname,
    ramMb: Number($("#ram-slider").value),
    javaPath: $("#java-path-input").value.trim(),
    snowEnabled: $("#snow-toggle").checked,
    motionEnabled: $("#motion-toggle").checked,
    soundsEnabled: $("#sound-toggle").checked,
    voiceHintsEnabled: $("#voice-hints-toggle").checked,
    gameResolution: $("#game-resolution").value,
    graphicsPreset: $("#graphics-preset").value,
    overlayHotkey: state.overlayHotkeyDraft || "F8",
  };
  try {
    state.settings = await api.saveSettings(next);
    updateSettingsFields();
    renderHome();
    $("#settings-feedback").textContent = "НАСТРОЙКИ СОХРАНЕНЫ";
    if (state.settings.overlayHotkeyRegistered === false) {
      showToast("Эта клавиша занята другой программой. Оставлена прежняя настройка.", "error");
    } else {
      showToast("Настройки сохранены.");
    }
  } catch (error) {
    showToast(error.message || "Не удалось сохранить настройки.", "error");
  }
}

async function chooseSkin() {
  try {
    const dataUrl = await api.chooseSkin();
    if (!dataUrl) return;
    await loadSkinIntoEditor(dataUrl);
    state.skin = await api.saveSkin(dataUrl);
    loadSkinIntoViewers(state.skin);
    $("#skin-file-label").textContent = "Скин загружен";
    $("#skin-empty-large").hidden = true;
    $("#skin-empty").hidden = true;
    showToast("Скин загружен.");
  } catch (error) {
    showToast(error.message || "Не удалось открыть скин.", "error");
  }
}

async function loadSkinIntoEditor(dataUrl) {
  const canvas = $("#skin-editor-buffer");
  const preview = $("#skin-editor-preview");
  if (!canvas || !preview) return;
  const image = new Image();
  await new Promise((resolve, reject) => {
    image.onload = resolve;
    image.onerror = () => reject(new Error("Не удалось прочитать изображение скина."));
    image.src = dataUrl;
  });
  if (!((image.width === 64 && image.height === 64) || (image.width === 64 && image.height === 32))) {
    throw new Error("Размер скина должен быть 64×64 или 64×32 пикселя.");
  }
  const context = canvas.getContext("2d");
  context.clearRect(0, 0, 64, 64);
  context.imageSmoothingEnabled = false;
  context.drawImage(image, 0, 0, 64, image.height);
  const previewContext = preview.getContext("2d");
  previewContext.imageSmoothingEnabled = false;
  previewContext.clearRect(0, 0, 64, 64);
  previewContext.drawImage(canvas, 0, 0);
  state.skinEditorReady = true;
}

function createStarterSkinTexture() {
  const canvas = $("#skin-editor-buffer");
  const preview = $("#skin-editor-preview");
  if (!canvas || !preview) throw new Error("Редактор текстуры недоступен.");
  const context = canvas.getContext("2d");
  context.clearRect(0, 0, 64, 64);
  context.imageSmoothingEnabled = false;
  context.fillStyle = "#252a30";
  context.fillRect(0, 0, 64, 64);
  const regions = [
    [8, 0, 8, 8, "#34383c"], [0, 8, 8, 8, "#c18a65"], [8, 8, 8, 8, "#d5a27e"],
    [16, 8, 8, 8, "#c18a65"], [24, 8, 8, 8, "#34383c"],
    [20, 20, 8, 12, "#353b43"], [44, 20, 4, 12, "#353b43"],
    [4, 20, 4, 12, "#30363d"], [20, 52, 4, 12, "#30363d"],
  ];
  for (const [x, y, width, height, color] of regions) {
    context.fillStyle = color;
    context.fillRect(x, y, width, height);
  }
  const previewContext = preview.getContext("2d");
  previewContext.clearRect(0, 0, 64, 64);
  previewContext.imageSmoothingEnabled = false;
  previewContext.drawImage(canvas, 0, 0);
  state.skinEditorReady = true;
  state.skin = canvas.toDataURL("image/png");
  $("#skin-empty-large").hidden = true;
  $("#skin-empty").hidden = true;
  $("#skin-file-label").textContent = "Новая базовая текстура";
}

async function insertPhotoIntoSkin(file) {
  if (!file) return;
  const allowedImage = (file.type || "").startsWith("image/") || /\.(png|jpe?g|webp|bmp)$/i.test(file.name || "");
  if (!allowedImage || file.size > 12 * 1024 * 1024) {
    throw new Error("Выбери PNG, JPG или WebP размером до 12 МБ.");
  }
  if (!state.skinEditorReady) createStarterSkinTexture();
  const image = new Image();
  const photoUrl = await new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result));
    reader.onerror = () => reject(new Error("Не удалось прочитать фотографию. Проверь файл и попробуй ещё раз."));
    reader.onabort = () => reject(new Error("Чтение фотографии было прервано."));
    reader.readAsDataURL(file);
  });
  await new Promise((resolve, reject) => {
    image.onload = resolve;
    image.onerror = () => reject(new Error("Не удалось открыть фотографию."));
    image.src = photoUrl;
  });

  const areas = {
    head: [8, 8, 8, 8],
    body: [20, 20, 8, 12],
    arm: [44, 20, 4, 12],
    leg: [20, 52, 4, 12],
  };
  const [x, y, width, height] = areas[$("#skin-photo-target").value] || areas.head;
  const canvas = $("#skin-editor-buffer");
  const context = canvas.getContext("2d");
  const scale = Math.max(width / image.width, height / image.height);
  const cropWidth = width / scale;
  const cropHeight = height / scale;
  const cropX = (image.width - cropWidth) / 2;
  const cropY = (image.height - cropHeight) / 2;
  context.imageSmoothingEnabled = true;
  context.drawImage(image, cropX, cropY, cropWidth, cropHeight, x, y, width, height);
  const preview = $("#skin-editor-preview");
  const previewContext = preview.getContext("2d");
  previewContext.clearRect(0, 0, 64, 64);
  previewContext.imageSmoothingEnabled = false;
  previewContext.drawImage(canvas, 0, 0);
  state.skin = canvas.toDataURL("image/png");
  loadSkinIntoViewers(state.skin);
  $("#skin-file-label").textContent = "Фото добавлено · не сохранено";
  $("#skin-empty-large").hidden = true;
  $("#skin-empty").hidden = true;
}

async function saveEditedSkin() {
  if (!state.skinEditorReady) {
    showToast("Сначала загрузи скин.", "error");
    return;
  }
  try {
    state.skin = await api.saveSkin($("#skin-editor-buffer").toDataURL("image/png"));
    loadSkinIntoViewers(state.skin);
    $("#skin-file-label").textContent = "Скин сохранён";
    showToast("Изменённый скин сохранён.");
  } catch (error) {
    showToast(error.message || "Не удалось сохранить скин.", "error");
  }
}

async function export3DSkin() {
  const canvas = $("#skin-canvas-large");
  if (!state.skin || !canvas) {
    showToast("Сначала загрузи скин.", "error");
    return;
  }
  try {
    const result = await api.exportSkinPreview(canvas.toDataURL("image/png"));
    if (result) showToast("3D-изображение сохранено.");
  } catch (error) {
    showToast(error.message || "Не удалось сохранить 3D-изображение.", "error");
  }
}

function initSkinViewers() {
  if (skinViewersInitialized) return;
  skinViewersInitialized = true;

  // Create the WebGL viewer only when the skin page is opened.
  const canvas = $("#skin-canvas-large");
  if (!canvas) return;
  try {
    const viewer = new skinview3d.SkinViewer({
      canvas,
      width: Math.max(220, canvas.clientWidth || 280),
      height: Math.max(250, canvas.clientHeight || 360),
      pixelRatio: 1,
      enableControls: true,
      preserveDrawingBuffer: true,
    });
    viewer.autoRotate = false;
    viewer.zoom = 0.78;
    viewer.controls.enableRotate = true;
    viewer.controls.enableZoom = true;
    viewer.controls.enablePan = false;
    viewer.controls.minPolarAngle = 0;
    viewer.controls.maxPolarAngle = Math.PI;
    viewer.controls.rotateSpeed = 0.85;
    viewer.controls.zoomSpeed = 0.8;
    skinViewers = [viewer];
  } catch (error) {
    console.warn("Skin preview could not be initialized:", error);
    showToast("3D-просмотр недоступен: проверь поддержку WebGL.", "error");
    return;
  }
  if (state.skin) loadSkinIntoViewers(state.skin);
  resizeSkinViewers();
}

function setSkinAutoRotate(enabled) {
  for (const viewer of skinViewers) viewer.autoRotate = enabled;
  const button = $("#skin-auto-rotate-btn");
  if (button) {
    button.classList.toggle("active", enabled);
    button.setAttribute("aria-pressed", String(enabled));
    button.textContent = enabled ? "Остановить" : "Автоповорот";
  }
}

function resetSkinView() {
  setSkinAutoRotate(false);
  for (const viewer of skinViewers) {
    viewer.resetCameraPose();
    viewer.zoom = 0.78;
    viewer.render();
  }
}

function loadSkinIntoViewers(dataUrl) {
  for (const viewer of skinViewers) {
    viewer.loadSkin(dataUrl).catch((error) => {
      console.warn("Skin could not be loaded:", error);
      showToast("Не удалось прочитать PNG. Проверь размер скина.", "error");
    });
  }
}

function resizeSkinViewers() {
  const canvas = $("#skin-canvas-large");
  const viewer = skinViewers[0];
  if (!viewer || !canvas) return;
  const rect = canvas.getBoundingClientRect();
  if (rect.width > 0 && rect.height > 0) {
    viewer.width = Math.max(220, Math.round(rect.width));
    viewer.height = Math.max(260, Math.round(rect.height));
  }
}

let snowEnabled = false;
let snowFrameId = 0;
let snowLastFrame = 0;

function toggleSnow(enabled) {
  const canvas = $("#snow-canvas");
  snowEnabled = !!enabled;
  if (canvas) canvas.classList.toggle("snow-hidden", !snowEnabled);
  if (!snowEnabled || document.hidden) {
    if (snowFrameId) cancelAnimationFrame(snowFrameId);
    snowFrameId = 0;
  } else if (!snowFrameId) {
    snowFrameId = requestAnimationFrame(startSnowFrame);
  }
}

function startSnowFrame(timestamp = 0) {
  const canvas = $("#snow-canvas");
  if (!canvas || !snowEnabled || document.hidden) {
    snowFrameId = 0;
    return;
  }
  if (timestamp - snowLastFrame >= 33) {
    const context = canvas.getContext("2d");
    const width = canvas.width;
    const height = canvas.height;
    const flakes = canvas._bountyFlakes || [];
    context.clearRect(0, 0, width, height);
    for (const flake of flakes) {
      flake.y += flake.speed;
      flake.x += flake.drift;
      if (flake.y > height + 10) { flake.y = -10; flake.x = Math.random() * width; }
      if (flake.x < -10) flake.x = width + 10;
      if (flake.x > width + 10) flake.x = -10;
      context.beginPath();
      context.fillStyle = "rgba(220,220,220," + flake.alpha + ")";
      context.arc(flake.x, flake.y, flake.r, 0, Math.PI * 2);
      context.fill();
    }
    snowLastFrame = timestamp;
  }
  snowFrameId = requestAnimationFrame(startSnowFrame);
}

function startSnow() {
  const canvas = $("#snow-canvas");
  const context = canvas.getContext("2d");
  const dpr = Math.min(1.25, window.devicePixelRatio || 1);
  function resize() {
    const width = Math.max(1, Math.floor(window.innerWidth * dpr));
    const height = Math.max(1, Math.floor(window.innerHeight * dpr));
    canvas.width = width;
    canvas.height = height;
    canvas.style.width = window.innerWidth + "px";
    canvas.style.height = window.innerHeight + "px";
    canvas._bountyFlakes = Array.from({ length: 24 }, () => ({
      x: Math.random() * width,
      y: Math.random() * height,
      r: (1 + Math.random() * 1.7) * dpr,
      speed: (0.35 + Math.random() * 0.65) * dpr,
      drift: (-0.18 + Math.random() * 0.36) * dpr,
      alpha: 0.12 + Math.random() * 0.28,
    }));
    context.clearRect(0, 0, width, height);
  }
  resize();
  window.addEventListener("resize", resize);
  document.addEventListener("visibilitychange", () => toggleSnow(snowEnabled));
  toggleSnow(state.settings.snowEnabled !== false);
}

async function refreshBootstrap(showMessage = true) {
  try {
    const data = await api.bootstrap();
    state.settings = data.settings || {};
    state.hardware = data.hardware && typeof data.hardware === "object" ? data.hardware : {};
    state.catalogSources = data.catalogSources && typeof data.catalogSources === "object" ? data.catalogSources : { curseForgeConfigured: false };
    updateCatalogSourceStatus();
    const hardwareNote = $("#version-hardware-note");
    if (hardwareNote) {
      const ram = (Number(state.hardware.ramMb || data.memory?.totalMb || 0) / 1024).toFixed(1).replace(".", ",");
      hardwareNote.textContent = (state.hardware.cpu || "CPU не определён") + " · " + ram + " ГБ ОЗУ · рекомендованный максимум " + (state.hardware.recommendedMaxVersion || "1.16.5");
    }
    const memoryInfo = data.memory && typeof data.memory === "object" ? data.memory : {};
    state.maxRamMb = Number(memoryInfo.maxRamMb) > 0 ? Math.floor(Number(memoryInfo.maxRamMb)) : 4096;
    state.totalRamMb = Number(memoryInfo.totalMb) > 0 ? Math.floor(Number(memoryInfo.totalMb)) : (Number(state.hardware.ramMb) > 0 ? Math.floor(Number(state.hardware.ramMb)) : 0);
    state.instances = Array.isArray(data.instances) ? data.instances : [];
    state.versions = Array.isArray(data.versions) ? data.versions : [];
    state.latest = data.latest || "";
    state.selectedInstanceId = state.settings.selectedInstanceId || state.instances[0]?.id || "";
    if (!state.instances.some((instance) => instance.id === state.selectedInstanceId)) {
      state.selectedInstanceId = state.instances[0]?.id || "";
    }
    state.skin = data.skin || "";
    updateSettingsFields();
    renderHome();
    renderInstances();
    renderVersions();
    renderInstanceContext();
    if (state.skin) {
      loadSkinIntoEditor(state.skin).catch((error) => showToast(error.message, "error"));
      $("#skin-empty").hidden = true;
      $("#skin-empty-large").hidden = true;
      $("#skin-file-label").textContent = "Скин загружен";
    }
    $("#connection-status").textContent = "Система готова";
    $("#connection-status").parentElement.classList.add("connected");
    if (showMessage) showToast("Данные обновлены.");
    return data;
  } catch (error) {
    $("#connection-status").textContent = "Нет соединения";
    showToast(error.message || "Не удалось загрузить данные.", "error");
  }
}

function attachEvents() {
  attachSkinDropTargets();
  $("#auto-optimize-btn")?.addEventListener("click", autoOptimizeSettings);
  document.addEventListener("click", (event) => {
    const nav = event.target.closest("[data-page]");
    if (nav) navigate(nav.dataset.page);
  });

  document.addEventListener("click", (event) => {
    const select = event.target.closest("[data-select-instance]");
    if (select) selectInstance(select.dataset.selectInstance);

    const instanceAction = event.target.closest("[data-instance-action]");
    if (instanceAction) {
      const instance = state.instances.find((item) => item.id === instanceAction.dataset.instanceAction);
      if (instance) instanceActionForCard(instance);
    }

    const versionButton = event.target.closest("[data-install-version]");
    if (versionButton) {
      const instance = selectedInstance();
      state.settings.lastSelectedVersion = versionButton.dataset.installVersion;
      api.saveSettings({ lastSelectedVersion: state.settings.lastSelectedVersion }).catch(() => undefined);
      startInstall(instance, versionButton.dataset.installVersion, state.versionLoader || "vanilla");
    }

    const projectButton = event.target.closest("[data-install-project]");
    if (projectButton) installProject(projectButton.dataset.installProject, projectButton.dataset.projectType, projectButton.dataset.projectSource || "modrinth");

    const cancelButton = event.target.closest("[data-cancel-task]");
    if (cancelButton) api.cancelTask(cancelButton.dataset.cancelTask).then(() => showToast("Останавливаем загрузку…"));
    const resumeButton = event.target.closest("[data-resume-task]");
    if (resumeButton) {
      resumeButton.disabled = true;
      api.resumeTask(resumeButton.dataset.resumeTask).then(() => showToast("Продолжаем загрузку…"))
        .catch((error) => showToast(error.message || "Не удалось продолжить загрузку.", "error"));
    }
    const deleteButton = event.target.closest("[data-delete-instance]");
    if (deleteButton) {
      const instanceId = deleteButton.dataset.deleteInstance;
      const instance = state.instances.find((item) => item.id === instanceId);
      if (instance && window.confirm("Удалить сборку «" + instance.name + "» вместе с её файлами?")) {
        api.deleteInstance(instanceId).then(async () => {
          await refreshBootstrap(false);
          showToast("Сборка удалена.");
        }).catch((error) => showToast(error.message || "Не удалось удалить сборку.", "error"));
      }
    }

    const menuButton = event.target.closest("[data-instance-menu]");
    if (menuButton) instanceContextMenu(menuButton.dataset.instanceMenu);
  });

  $("#play-btn").addEventListener("click", playOrInstall);
  $("#manage-instances-btn").addEventListener("click", () => navigate("instances"));
  $("#create-instance-btn").addEventListener("click", openCreateModal);
  $("#modal-close").addEventListener("click", closeCreateModal);
  $("#instance-modal").addEventListener("click", (event) => {
    if (event.target.id === "instance-modal") closeCreateModal();
  });
  $("#create-instance-confirm").addEventListener("click", confirmCreateInstance);
  $("#new-instance-version").addEventListener("change", (event) => {
    state.settings.lastSelectedVersion = event.target.value;
    api.saveSettings({ lastSelectedVersion: event.target.value }).catch(() => undefined);
  });
  $("#instance-search").addEventListener("input", renderInstances);
  $("#version-search").addEventListener("input", renderVersions);
  $("#version-sort")?.addEventListener("change", (event) => { state.versionSort = event.target.value || "newest"; renderVersions(); });
  $("#version-filter").addEventListener("click", (event) => {
    const button = event.target.closest("[data-filter]");
    if (!button) return;
    state.versionFilter = button.dataset.filter;
    for (const item of $$("#version-filter button")) item.classList.toggle("selected", item === button);
    renderVersions();
  });
  $("#version-loader-filter").addEventListener("click", (event) => {
    const button = event.target.closest("[data-loader]");
    if (!button) return;
    state.versionLoader = button.dataset.loader === "fabric" ? "fabric" : "vanilla";
    for (const item of $$("#version-loader-filter button")) item.classList.toggle("selected", item === button);
    renderVersions();
  });
  $("#catalog-search-btn").addEventListener("click", searchCatalog);
  $("#catalog-search").addEventListener("keydown", (event) => {
    if (event.key === "Enter") searchCatalog();
  });
  $("#catalog-source-tabs").addEventListener("click", (event) => {
    const button = event.target.closest("[data-source]");
    if (!button) return;
    state.catalogSource = button.dataset.source === "curseforge" ? "curseforge" : "modrinth";
    for (const item of $$("#catalog-source-tabs button")) item.classList.toggle("selected", item === button);
    searchCatalog();
  });
  $("#catalog-type-tabs").addEventListener("click", (event) => {
    const button = event.target.closest("[data-type]");
    if (!button) return;
    state.projectType = button.dataset.type;
    for (const item of $$("#catalog-type-tabs button")) item.classList.toggle("selected", item === button);
    searchCatalog();
  });

  $("#skin-upload-btn").addEventListener("click", chooseSkin);
  $("#skin-photo-add-btn").addEventListener("click", () => $("#skin-photo-input").click());
  $("#skin-photo-input").addEventListener("change", (event) => {
    const file = event.target.files?.[0];
    if (file) insertPhotoIntoSkin(file).then(() => showToast("Фотография добавлена. Нажми «Сохранить скин»."))
      .catch((error) => showToast(error.message || "Не удалось добавить фотографию.", "error"));
    event.target.value = "";
  });
  $("#skin-save-btn").addEventListener("click", saveEditedSkin);
  $("#skin-export-btn").addEventListener("click", export3DSkin);
  $("#skin-auto-rotate-btn").addEventListener("click", () => {
    setSkinAutoRotate(!skinViewers[0]?.autoRotate);
  });
  $("#skin-reset-view-btn").addEventListener("click", resetSkinView);
  $("#skin-upload-secondary").addEventListener("click", chooseSkin);
  $("#skin-edit-home").addEventListener("click", chooseSkin);
  $("#edit-profile-btn").addEventListener("click", () => navigate("settings"));
  $("#ram-slider").addEventListener("input", updateRamLabel);
  $("#save-settings-btn").addEventListener("click", saveSettings);
  $("#curseforge-key-save-btn").addEventListener("click", () => saveCurseForgeKey(false));
  $("#curseforge-key-remove-btn").addEventListener("click", () => saveCurseForgeKey(true));
  $("#curseforge-key-help-btn").addEventListener("click", () => api.openCurseForgeConsole());
  $("#overlay-hotkey-capture").addEventListener("click", startOverlayHotkeyCapture);
  window.addEventListener("keydown", captureOverlayHotkeyKey, true);
  window.addEventListener("blur", cancelOverlayHotkeyCapture);
  document.addEventListener("pointerdown", (event) => {
    const field = $("#overlay-hotkey-capture");
    if (overlayHotkeyCapturing && field && !field.contains(event.target)) cancelOverlayHotkeyCapture();
  });
  $("#open-instances-folder").addEventListener("click", () => api.openInstancesFolder().then((error) => {
    if (error) showToast(error, "error");
  }));
  $("#refresh-btn").addEventListener("click", () => refreshBootstrap(true));
  $("#help-btn").addEventListener("click", () => navigate("help"));
  $("#help-start-tour").addEventListener("click", () => startTour(0, true));
  $("#help-open-versions").addEventListener("click", () => navigate("versions"));
  $("#help-open-settings").addEventListener("click", () => navigate("settings"));
  $("#help-update-btn").addEventListener("click", async () => {
    try {
      await api.openReleasePage();
      showToast("Открыта страница релизов BOUNTY LAUNCHER.");
    } catch (error) {
      showToast(error.message || "Не удалось открыть страницу обновлений.", "error");
    }
  });
  $("#tour-next-btn").addEventListener("click", () => moveTour(1));
  $("#tour-back-btn").addEventListener("click", () => moveTour(-1));
  $("#tour-skip-btn").addEventListener("click", closeTour);
  $("#tour-close-btn").addEventListener("click", closeTour);
  $("#tour-repeat-btn").addEventListener("click", speakTourStep);
  $("#show-licenses-btn").addEventListener("click", async () => {
    const output = $("#license-output");
    output.textContent = await api.showLicenses();
    output.hidden = !output.hidden;
  });
  $("#minimize-btn").addEventListener("click", () => api.minimize());
  $("#maximize-btn").addEventListener("click", () => api.toggleMaximize());
  $("#close-btn").addEventListener("click", () => api.close());

  $("#snow-toggle").addEventListener("change", (event) => {
    state.settings.snowEnabled = event.target.checked;
    toggleSnow(event.target.checked);
  });
  $("#motion-toggle").addEventListener("change", (event) => {
    state.settings.motionEnabled = event.target.checked;
    document.body.classList.toggle("no-motion", !event.target.checked);
  });
  $("#sound-toggle").addEventListener("change", (event) => {
    state.settings.soundsEnabled = event.target.checked;
  });
  $("#voice-hints-toggle").addEventListener("change", (event) => {
    state.settings.voiceHintsEnabled = event.target.checked;
    if (!event.target.checked) stopTourSpeech();
    else if (!$("#tour-overlay").hidden) speakTourStep();
  });

  document.addEventListener("click", (event) => {
    if (event.target.closest("button")) playClick();
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && !$("#tour-overlay").hidden) closeTour();
  });
  document.addEventListener("pointerdown", () => {
    if (tourSpeechPending && !$("#tour-overlay").hidden) speakTourStep();
  }, { once: true });
}

async function instanceActionForCard(instance) {
  if (!isInstalled(instance)) {
    await startInstall(instance);
    return;
  }
  await selectInstance(instance.id);
  await playOrInstall();
}

function instanceContextMenu(instanceId) {
  const instance = state.instances.find((item) => item.id === instanceId);
  if (!instance) return;
  const action = window.prompt(
    "Сборка: " + instance.name + "\nВведи: rename — переименовать; delete — удалить;",
    "rename",
  );
  if (action === "rename") {
    const name = window.prompt("Новое название сборки:", instance.name);
    if (!name) return;
    api.renameInstance({ instanceId, name }).then(async () => {
      await refreshBootstrap(false);
      showToast("Название сборки обновлено.");
    }).catch((error) => showToast(error.message, "error"));
  }
  if (action === "delete") {
    if (!window.confirm("Удалить сборку и её локальные игровые файлы?")) return;
    api.deleteInstance(instanceId).then(async () => {
      await refreshBootstrap(false);
      showToast("Сборка удалена.");
    }).catch((error) => showToast(error.message, "error"));
  }
}


const tourSteps = [
  { page: "home", target: ".hero-card", title: "Главный экран", text: "Отсюда можно запустить выбранную сборку или перейти к библиотеке. После первой установки кнопка будет запускать Minecraft." },
  { page: "versions", target: "#version-loader-filter", title: "Версии и загрузчики", text: "Выбирай любую версию Minecraft. Переключатель Vanilla / Fabric создаёт отдельные установки, они не мешают друг другу." },
  { page: "catalog", target: "#catalog-type-tabs", title: "Каталог дополнений", text: "Здесь отдельные категории модов, шейдеров, ресурспаков и готовых сборок. Для модов нужна подходящая установленная версия." },
  { page: "instances", target: "#instance-grid", title: "Твоя библиотека", text: "Каждая версия хранится отдельно. Можно выбрать, запустить или удалить ненужную сборку." },
  { page: "skins", target: ".skins-layout", title: "3D-скин и редактор", text: "Загрузи PNG, добавь фото на лицо, корпус, руку или ногу, сохрани текстуру и экспортируй изображение 3D-просмотра." },
  { page: "downloads", target: ".downloads-list", title: "Загрузки", text: "Здесь отображается прогресс. Активную загрузку можно остановить, а остановленную — продолжить." },
  { page: "settings", target: "#ram-slider", title: "Память и оформление", text: "Максимум ОЗУ рассчитывается по установленной памяти компьютера. Снег, анимации и звуки включаются отдельно." },
];

function positionTour() {
  const step = tourSteps[state.tourIndex];
  const target = step && $(step.target);
  const spotlight = $("#tour-spotlight");
  const card = $("#tour-card");
  if (!target || !spotlight || !card) return;
  const rect = target.getBoundingClientRect();
  spotlight.style.top = Math.max(8, rect.top - 7) + "px";
  spotlight.style.left = Math.max(8, rect.left - 7) + "px";
  spotlight.style.width = Math.max(42, rect.width + 14) + "px";
  spotlight.style.height = Math.max(32, rect.height + 14) + "px";
  const cardWidth = Math.min(420, window.innerWidth - 32);
  card.style.width = cardWidth + "px";
  card.style.maxHeight = Math.max(160, window.innerHeight - 32) + "px";
  card.style.left = Math.min(Math.max(16, rect.left), window.innerWidth - cardWidth - 16) + "px";
  const cardHeight = Math.min(card.scrollHeight || 190, window.innerHeight - 32);
  const below = rect.bottom + 16 + cardHeight <= window.innerHeight - 16;
  const suggestedTop = below ? rect.bottom + 16 : rect.top - cardHeight - 16;
  card.style.top = Math.max(16, Math.min(window.innerHeight - cardHeight - 16, suggestedTop)) + "px";
  $("#tour-step-number").textContent = "Шаг " + (state.tourIndex + 1) + " из " + tourSteps.length;
  $("#tour-title").textContent = step.title;
  $("#tour-copy").textContent = step.text;
  $("#tour-back-btn").hidden = state.tourIndex === 0;
  $("#tour-next-btn").textContent = state.tourIndex === tourSteps.length - 1 ? "Готово" : "Далее";
}

function startTour(index = 0, fromHelp = false) {
  state.tourIndex = Math.max(0, Math.min(tourSteps.length - 1, index));
  navigate(tourSteps[state.tourIndex].page);
  $("#tour-overlay").hidden = false;
  const target = $(tourSteps[state.tourIndex].target);
  target?.scrollIntoView?.({ block: "center", behavior: "auto" });
  requestAnimationFrame(() => requestAnimationFrame(positionTour));
  window.setTimeout(positionTour, 260);
  announceTourStep();
  window.addEventListener("resize", positionTour);
}

function moveTour(direction) {
  const next = state.tourIndex + direction;
  if (next < 0) return;
  if (next >= tourSteps.length) return closeTour();
  state.tourIndex = next;
  navigate(tourSteps[next].page);
  const target = $(tourSteps[next].target);
  target?.scrollIntoView?.({ block: "center", behavior: "auto" });
  requestAnimationFrame(() => requestAnimationFrame(positionTour));
  window.setTimeout(positionTour, 260);
  announceTourStep();
}

function closeTour() {
  stopTourSpeech();
  $("#tour-overlay").hidden = true;
  window.removeEventListener("resize", positionTour);
  state.settings = { ...state.settings, onboardingCompleted: true };
  api.saveSettings({ onboardingCompleted: true }).catch(() => undefined);
}

function initSplash() {
  const splash = $("#splash");
  setTimeout(() => splash.classList.add("hide"), 1150);
  setTimeout(() => splash.remove(), 1650);
}

function initApp() {
  window.addEventListener("error", (event) => {
    console.error("BOUNTY renderer error:", event.error || event.message);
    showToast("Ошибка интерфейса: " + (event.message || "неизвестная ошибка"), "error");
  });
  window.addEventListener("unhandledrejection", (event) => {
    const message = event.reason?.message || String(event.reason || "неизвестная ошибка");
    console.error("BOUNTY unhandled rejection:", event.reason);
    showToast("Ошибка действия: " + message, "error");
  });
  attachEvents();
  api.onTaskUpdate(setTask);
  api.onLauncherError?.((error) => showToast(error?.message || "Не удалось запустить Minecraft.", "error"));
  startSnow();
  document.addEventListener("visibilitychange", () => {
    const pauseViewer = document.hidden || state.currentPage !== "skins";
    for (const viewer of skinViewers) viewer.renderPaused = pauseViewer;
  });
  initSplash();
  refreshBootstrap(false).then((data) => {
    $(".app-frame")?.classList.add("ready");
    if (state.skin) {
      loadSkinIntoEditor(state.skin).catch((error) => showToast(error.message, "error"));
      loadSkinIntoViewers(state.skin);
      $("#skin-empty").hidden = true;
      $("#skin-empty-large").hidden = true;
    }
    if (data && state.settings.onboardingCompleted !== true) startTour(0);
  });
  if ("ResizeObserver" in window) {
    const observer = new ResizeObserver(() => resizeSkinViewers());
    observer.observe(document.querySelector(".main-content"));
  }
}

function attachSkinDropTargets() {
  const targets = [$(".skin-large-view"), $(".skin-help-card")].filter(Boolean);
  for (const target of targets) {
    target.addEventListener("dragover", (event) => {
      event.preventDefault();
      target.classList.add("drag-over");
    });
    target.addEventListener("dragleave", (event) => {
      if (!target.contains(event.relatedTarget)) target.classList.remove("drag-over");
    });
    target.addEventListener("drop", async (event) => {
      event.preventDefault();
      target.classList.remove("drag-over");
      const file = [...(event.dataTransfer?.files || [])].find((item) =>
        (item.type || "").startsWith("image/") || /\.(png|jpe?g|webp|bmp)$/i.test(item.name || "")
      );
      if (!file) {
        showToast("Перетащи изображение PNG, JPG или WebP.", "error");
        return;
      }
      try {
        const dataUrl = await new Promise((resolve, reject) => {
          const reader = new FileReader();
          reader.onload = () => resolve(String(reader.result));
          reader.onerror = () => reject(new Error("Не удалось прочитать изображение."));
          reader.readAsDataURL(file);
        });
        const image = new Image();
        await new Promise((resolve, reject) => {
          image.onload = resolve;
          image.onerror = () => reject(new Error("Файл изображения повреждён или не поддерживается."));
          image.src = dataUrl;
        });
        if (image.width === 64 && (image.height === 64 || image.height === 32)) {
          await loadSkinIntoEditor(dataUrl);
          state.skin = await api.saveSkin(dataUrl);
          loadSkinIntoViewers(state.skin);
          $("#skin-file-label").textContent = "Скин загружен";
          $("#skin-empty-large").hidden = true;
          $("#skin-empty").hidden = true;
          showToast("Скин загружен.");
        } else {
          await insertPhotoIntoSkin(file);
          showToast("Фотография добавлена в текстуру. Нажми «Сохранить скин».");
        }
      } catch (error) {
        showToast(error.message || "Не удалось загрузить изображение.", "error");
      }
    });
  }
}

document.addEventListener("DOMContentLoaded", () => initApp());
