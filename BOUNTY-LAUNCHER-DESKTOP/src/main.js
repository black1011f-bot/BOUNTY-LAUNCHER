import { app, BrowserWindow, ipcMain, dialog, shell, safeStorage } from "electron";
import path from "node:path";
import fs from "node:fs/promises";
import { existsSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { randomUUID, createHash } from "node:crypto";
import { createReadStream, createWriteStream } from "node:fs";
import os from "node:os";
import { Readable, Transform } from "node:stream";
import { pipeline } from "node:stream/promises";
import { Agent, fetch as undiciFetch } from "undici";
import {
  MinecraftFolder,
  Version,
  launch as launchMinecraft,
} from "@xmcl/core";
import * as installerModule from "@xmcl/installer";

// The published package may be exposed as named exports or under default
// depending on the CommonJS/ESM entry selected by the bundler.
const installerApi = {
  ...(installerModule.default && typeof installerModule.default === "object" ? installerModule.default : {}),
  ...installerModule,
};
const {
  getVersionList,
  installTask,
  installDependenciesTask,
  installFabric,
  getLoaderArtifactListFor,
  fetchJavaRuntimeManifest,
} = installerApi;
import { ModrinthV2Client } from "@xmcl/modrinth";
import { unzipSync } from "fflate";
import { resolveJavaRuntimeTarget } from "./java-runtime-target.js";
import { isRetryableNetworkError, getNetworkRetryDelay } from "./network-retry.js";
import { buildCurseForgeFileListUrl, buildCurseForgeSearchUrl, getCurseForgeDownloadHeaders, getCurseForgeLoaderType, mapCurseForgeSearchResult } from "./curseforge-catalog.js";

const VERSION_MANIFEST_URL = "https://piston-meta.mojang.com/mc/game/version_manifest_v2.json";
let cachedVersionsAt = 0;
async function loadMinecraftVersionManifest({ force = false, signal } = {}) {
  const now = Date.now();
  if (!force && cachedVersions && now - cachedVersionsAt < 21600000) return cachedVersions;
  const diskCache = force ? null : await readJson(VERSION_MANIFEST_PATH, null);
  if (diskCache?.manifest?.versions?.length && now - Number(diskCache.cachedAt || 0) < 21600000) {
    cachedVersions = diskCache.manifest; cachedVersionsAt = Number(diskCache.cachedAt) || now; return cachedVersions;
  }
  try {
    signal?.throwIfAborted();
    const response = await fetchWithRetry(VERSION_MANIFEST_URL, { signal });
    if (!response.ok) throw new Error("Каталог Minecraft недоступен: HTTP " + response.status);
    const manifest = await response.json();
    if (!Array.isArray(manifest?.versions) || !manifest.versions.length || !manifest.latest?.release) throw new Error("Официальный манифест Minecraft имеет неверный формат.");
    cachedVersions = manifest; cachedVersionsAt = now;
    await fs.mkdir(path.dirname(VERSION_MANIFEST_PATH), { recursive: true });
    const temp = VERSION_MANIFEST_PATH + ".tmp";
    await fs.writeFile(temp, JSON.stringify({ cachedAt: now, manifest }), "utf8");
    await fs.rename(temp, VERSION_MANIFEST_PATH);
    return manifest;
  } catch (error) {
    if (signal?.aborted) throw error;
    if (diskCache?.manifest?.versions?.length) { cachedVersions = diskCache.manifest; cachedVersionsAt = Number(diskCache.cachedAt) || now; return cachedVersions; }
    throw error;
  }
}

const APP_NAME = "BOUNTY LAUNCHER";
app.setName(APP_NAME);
app.on("before-quit", () => {
  downloadAgent.destroy();
});
const USER_DATA = app.getPath("userData");
const VERSION_MANIFEST_PATH = path.join(USER_DATA, "minecraft-version-manifest.json");
const SETTINGS_PATH = path.join(USER_DATA, "settings.json");
const INSTANCES_PATH = path.join(USER_DATA, "instances.json");
const INSTANCES_ROOT = path.join(USER_DATA, "instances");
const RUNTIMES_ROOT = path.join(USER_DATA, "runtimes");
const SKIN_PATH = path.join(USER_DATA, "selected-skin.png");
const CURSEFORGE_KEY_PATH = path.join(USER_DATA, "curseforge-api-key.bin");
const OVERLAY_SUPPORTED_MINECRAFT_VERSION = "26.4.1";
const OVERLAY_VERSION = "1.0.0";
const OVERLAY_JAR_NAME = "bounty-overlay-1.0.0.jar";
const OVERLAY_JAR_SOURCE = path.join(__dirname, "overlay", OVERLAY_JAR_NAME);
const activeTasks = new Map();
const retryTasks = new Map();
// Keep concurrent downloads modest: some home and mobile networks cannot
// reliably sustain XMCL's default burst of thousands of small asset requests.
const downloadAgent = new Agent({
  connections: 4,
  connect: {
    timeout: 60000,
    autoSelectFamily: true,
  },
  headersTimeout: 60000,
  bodyTimeout: 120000,
});

const RETRYABLE_FETCH_STATUSES = new Set([408, 425, 429, 500, 502, 503, 504]);

async function fetchWithRetry(input, init = {}) {
  const headers = new Headers(init.headers || {});
  if (!headers.has("user-agent")) headers.set("user-agent", "BOUNTY-LAUNCHER/3.1.3");
  let lastError;
  for (let attempt = 1; attempt <= 4; attempt += 1) {
    if (init.signal?.aborted) init.signal.throwIfAborted();
    try {
      const response = await undiciFetch(input, { ...init, headers, dispatcher: downloadAgent });
      if (!RETRYABLE_FETCH_STATUSES.has(response.status)) return response;
      const error = new Error("Сервер временно недоступен: HTTP " + response.status);
      error.status = response.status;
      lastError = error;
      await response.body?.cancel().catch(() => undefined);
    } catch (error) {
      if (init.signal?.aborted || error?.name === "AbortError") throw error;
      lastError = error;
      if (!isRetryableNetworkError(error)) throw error;
    }
    if (attempt === 4) break;
    await new Promise(resolve => setTimeout(resolve, getNetworkRetryDelay(attempt)));
  }
  throw lastError || new Error("Не удалось подключиться к серверу после нескольких попыток.");
}

const modrinth = new ModrinthV2Client({ fetch: fetchWithRetry });
let mainWindow;
let minecraftChild = null;
let cachedVersions = null;

const defaultSettings = {
  nickname: "Player",
  ramMb: 4096,
  javaPath: "",
  instancesRoot: INSTANCES_ROOT,
  selectedInstanceId: "",
  motionEnabled: true,
  soundsEnabled: true,
  voiceHintsEnabled: true,
  snowEnabled: false,
  gameResolution: "auto",
  graphicsPreset: "low",
  overlayHotkey: "F8",
};

async function ensureUserFolders() {
  await fs.mkdir(USER_DATA, { recursive: true });
  await fs.mkdir(INSTANCES_ROOT, { recursive: true });
  await fs.mkdir(RUNTIMES_ROOT, { recursive: true });
}

async function readJson(file, fallback) {
  try {
    return JSON.parse(await fs.readFile(file, "utf8"));
  } catch {
    return fallback;
  }
}

function getMaxRamMb() {
  const totalMb = Math.floor(os.totalmem() / 1048576);
  const reservedMb = Math.max(1536, Math.floor(totalMb * 0.25));
  return Math.max(1024, Math.floor((totalMb - reservedMb) / 512) * 512);
}

async function getSettings() {
  const saved = await readJson(SETTINGS_PATH, {});
  const maxRam = getMaxRamMb();
  const settings = { ...defaultSettings, ...saved, instancesRoot: saved.instancesRoot || INSTANCES_ROOT };
  settings.ramMb = Math.min(maxRam, Math.max(1024, Number(settings.ramMb) || Math.min(4096, maxRam)));
  return settings;
}

async function saveSettings(next) {
  const current = await getSettings();
  const maxRam = getMaxRamMb();
  const updated = {
    ...current,
    ...next,
    nickname: String(next.nickname ?? current.nickname).trim().replace(/[^A-Za-z0-9_]/g, "").slice(0, 16) || "Player",
    ramMb: Math.min(maxRam, Math.max(1024, Number(next.ramMb ?? current.ramMb) || Math.min(4096, maxRam))),
  };
  await fs.mkdir(updated.instancesRoot, { recursive: true });
  updated.overlayHotkey = normalizeOverlayHotkey(updated.overlayHotkey || "F8");
  const overlayHotkeyRegistered = true;
  await fs.writeFile(SETTINGS_PATH, JSON.stringify(updated, null, 2));
  return { ...updated, overlayHotkeyRegistered };
}

async function getCurseForgeApiKey() {
  try {
    if (!safeStorage.isEncryptionAvailable()) return "";
    const encrypted = await fs.readFile(CURSEFORGE_KEY_PATH);
    return safeStorage.decryptString(encrypted).trim();
  } catch {
    return "";
  }
}

async function saveCurseForgeApiKey(value) {
  const key = String(value || "").trim();
  if (!key) {
    await fs.rm(CURSEFORGE_KEY_PATH, { force: true });
    return { configured: false };
  }
  if (!safeStorage.isEncryptionAvailable()) {
    throw new Error("Windows не предоставил защищённое хранилище. Перезапусти лаунчер под своей учётной записью Windows.");
  }
  const validation = await curseForgeApiRequest("/v1/games/432", key);
  if (!validation?.data?.id || Number(validation.data.id) !== 432) {
    throw new Error("CurseForge вернул неожиданный ответ при проверке API-ключа.");
  }
  await fs.mkdir(USER_DATA, { recursive: true });
  const temporary = CURSEFORGE_KEY_PATH + ".tmp";
  await fs.writeFile(temporary, safeStorage.encryptString(key));
  await fs.rename(temporary, CURSEFORGE_KEY_PATH);
  return { configured: true };
}

async function readInstances() {
  const data = await readJson(INSTANCES_PATH, []);
  return Array.isArray(data) ? data : [];
}

async function writeInstances(instances) {
  await fs.writeFile(INSTANCES_PATH, JSON.stringify(instances, null, 2));
}

function slugify(value) {
  return String(value || "instance")
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9а-яё_-]+/gi, "-")
    .replace(/^-+|-+$/g, "")
    .slice(0, 32) || "instance";
}

function publishTask(taskId, patch) {
  const active = activeTasks.get(taskId);
  if (!active) return;
  active.state = { ...active.state, ...patch, id: taskId };
  if (mainWindow && !mainWindow.isDestroyed()) {
    mainWindow.webContents.send("task:update", active.state);
  }
}

function createBackgroundTask(title, operation, resumable = false) {
  const id = randomUUID();
  const controller = new AbortController();
  const state = {
    id,
    title,
    detail: "Подготовка…",
    status: "running",
    progress: 0,
    downloadedBytes: 0,
    totalBytes: 0,
    canResume: !!resumable,
    createdAt: Date.now(),
  };
  activeTasks.set(id, { controller, state });
  if (resumable) retryTasks.set(id, { title, operation });
  publishTask(id, {});
  Promise.resolve()
    .then(() => operation(controller.signal, id))
    .then((result) => {
      retryTasks.delete(id);
      publishTask(id, {
        status: "completed",
        progress: 100,
        canResume: false,
        detail: "Готово",
        result: result ?? null,
      });
    })
    .catch((error) => {
      const cancelled = controller.signal.aborted || error?.name === "AbortError";
      publishTask(id, {
        status: cancelled ? "cancelled" : "failed",
        canResume: retryTasks.has(id),
        detail: cancelled ? "Загрузка остановлена. Можно продолжить." : (error?.message || "Неизвестная ошибка"),
      });
    })
    .finally(() => {
      setTimeout(() => activeTasks.delete(id), 12000);
    });
  return id;
}

function updateTask(taskId, progress, detail) {
  const active = activeTasks.get(taskId);
  const current = Number(active?.state?.progress || 0);
  publishTask(taskId, {
    progress: Math.max(current, Math.min(99, Number(progress) || 0)),
    detail: String(detail || ""),
  });
}

function runInstallTaskWithProgress(rootTask, taskId, title, signal) {
  let lastUpdate = 0;
  const report = (force = false) => {
    if (signal.aborted) return;
    const total = Math.max(0, Number(rootTask.total) || 0);
    const downloaded = Math.max(0, Number(rootTask.progress) || 0);
    const now = Date.now();
    if (!force && now - lastUpdate < 180) return;
    lastUpdate = now;
    if (total <= 0) {
      publishTask(taskId, {
        downloadedBytes: 0,
        totalBytes: 0,
        detail: title + " · Подготовка списка файлов…",
      });
      return;
    }
    const safeDownloaded = Math.min(downloaded, total);
    publishTask(taskId, {
      progress: Math.max(0, Math.min(100, (safeDownloaded / total) * 100)),
      downloadedBytes: safeDownloaded,
      totalBytes: total,
      detail: title + " · " +
        (safeDownloaded / 1048576).toFixed(1) + " МБ из " +
        (total / 1048576).toFixed(1) + " МБ",
    });
  };

  return rootTask.startAndWait({
    onStart() {
      report(true);
    },
    onUpdate() {
      report();
    },
    onSucceed() {
      report(true);
    },
    onFailed(_task, error) {
      publishTask(taskId, {
        detail: title + " · " + (error?.message || "Ошибка загрузки"),
      });
    },
    onCancelled() {
      publishTask(taskId, { detail: title + " · Загрузка отменена" });
    },
  });
}

async function runInstallTaskWithRetry(createTask, taskId, title, signal) {
  let lastError;
  for (let attempt = 1; attempt <= 4; attempt += 1) {
    signal.throwIfAborted();
    try {
      return await runInstallTaskWithProgress(createTask(), taskId, title, signal);
    } catch (error) {
      if (signal.aborted || error?.name === "AbortError") throw error;
      lastError = error;
      if (!isRetryableNetworkError(error) || attempt === 4) throw error;
      publishTask(taskId, { detail: title + " · Проблема соединения. Повтор " + (attempt + 1) + " из 4…" });
      await new Promise(resolve => setTimeout(resolve, getNetworkRetryDelay(attempt)));
    }
  }
  throw lastError || new Error("Не удалось установить сетевые зависимости.");
}

async function installBaseMinecraft(instance, minecraftVersion, signal, taskId, loader) {
  signal.throwIfAborted();
  const manifest = await loadMinecraftVersionManifest({ signal });
  const entry = manifest.versions.find((item) => item.id === minecraftVersion);
  if (!entry) throw new Error("Версия Minecraft не найдена в официальном каталоге.");

  await fs.mkdir(instance.path, { recursive: true });
  let resolved;
  let lastError;
  for (let attempt = 1; attempt <= 4; attempt += 1) {
    signal.throwIfAborted();
    try {
      const rootTask = installTask(entry, instance.path, {
        signal,
        // Both shapes are passed for compatibility across XMCL installer API revisions.
        agent: { dispatcher: downloadAgent },
        dispatcher: downloadAgent,
        assetsDownloadConcurrency: 4,
        librariesDownloadConcurrency: 4,
      });
      resolved = await runInstallTaskWithProgress(
        rootTask,
        taskId,
        "Minecraft " + minecraftVersion,
        signal,
      );
      lastError = null;
      break;
    } catch (error) {
      lastError = error;
      if (signal.aborted || error?.name === "AbortError") throw error;
      const transient = /fetch failed|ECONNRESET|ETIMEDOUT|EAI_AGAIN|UND_ERR|network|socket|429|5\d\d|connect timeout/i.test(String(error?.message || error));
      if (!transient || attempt === 4) break;
      publishTask(taskId, {
        detail: "Проблема соединения. Повторная попытка " + (attempt + 1) + " из 4…",
      });
      await new Promise((resolve) => setTimeout(resolve, 1500 * attempt));
    }
  }
  if (lastError) {
    throw new Error(
      "Не удалось загрузить Minecraft " + minecraftVersion +
      ". Последняя ошибка: " + (lastError.message || lastError),
    );
  }
  return resolved;
}

async function installInstance(instanceId, minecraftVersion, loader, loaderVersion, signal, taskId) {
  const instances = await readInstances();
  const instance = instances.find((item) => item.id === instanceId);
  if (!instance) throw new Error("Сборка не найдена.");
  await fs.mkdir(instance.path, { recursive: true });
  await installBaseMinecraft(instance, minecraftVersion, signal, taskId, loader);
  signal.throwIfAborted();
  updateTask(taskId, 34, "Проверяем установленную версию Minecraft");
  const baseVersion = await Version.parse(instance.path, minecraftVersion);
  if (!baseVersion) throw new Error("Minecraft скачан, но его профиль не удалось прочитать. Повтори установку версии.");
  await runInstallTaskWithRetry(() => installDependenciesTask(baseVersion, {
    signal,
    agent: { dispatcher: downloadAgent },
    dispatcher: downloadAgent,
    assetsDownloadConcurrency: 4,
    librariesDownloadConcurrency: 4,
  }), taskId, "Проверяем библиотеки Minecraft", signal);
  let installedVersion = minecraftVersion;
  let resolvedLoaderVersion = loaderVersion || "";
  const overlayManaged = minecraftVersion === OVERLAY_SUPPORTED_MINECRAFT_VERSION;
  const effectiveLoader = loader === "fabric" || overlayManaged ? "fabric" : "vanilla";

  if (effectiveLoader === "fabric") {
    signal.throwIfAborted();
    if (!resolvedLoaderVersion || resolvedLoaderVersion === "latest") {
      updateTask(taskId, 37, overlayManaged ? "Подготавливаем встроенный BOUNTY Client" : "Получаем совместимые версии Fabric");
      const loaders = await getLoaderArtifactListFor(minecraftVersion, { signal });
      const selectedLoader = loaders.find((item) => item?.loader?.stable && item?.loader?.version) || loaders.find((item) => item?.loader?.version);
      resolvedLoaderVersion = selectedLoader?.loader?.version || "";
      if (!resolvedLoaderVersion) throw new Error("Для Minecraft " + minecraftVersion + " не найден совместимый Fabric.");
    }
    updateTask(taskId, 42, "Устанавливаем игровые компоненты");
    installedVersion = await installFabric({
      minecraftVersion,
      version: resolvedLoaderVersion,
      minecraft: instance.path,
      signal,
      fetch: fetchWithRetry,
    });
    const fabricVersion = await Version.parse(instance.path, installedVersion);
    await runInstallTaskWithRetry(() => installDependenciesTask(fabricVersion, {
      signal,
      agent: { dispatcher: downloadAgent },
      dispatcher: downloadAgent,
      assetsDownloadConcurrency: 4,
      librariesDownloadConcurrency: 4,
    }), taskId, "Зависимости Fabric", signal);
  }

  if (overlayManaged) {
    updateTask(taskId, 92, "Добавляем встроенное меню BOUNTY в Minecraft");
    await installBountyOverlayPayload(instance.path, await getSettings());
  }

  signal.throwIfAborted();
  const latestInstances = await readInstances();
  const index = latestInstances.findIndex((item) => item.id === instanceId);
  if (index >= 0) {
    latestInstances[index] = {
      ...latestInstances[index],
      mcVersion: minecraftVersion,
      loader: effectiveLoader,
      loaderVersion: effectiveLoader === "fabric" ? resolvedLoaderVersion : "",
      installedVersion,
      overlayManaged,
      overlayVersion: overlayManaged ? OVERLAY_VERSION : "",
      installedAt: new Date().toISOString(),
    };
    await writeInstances(latestInstances);
  }
  updateTask(taskId, 98, "Завершаем установку");
  return { instanceId, installedVersion, overlayManaged };
}

async function installBountyOverlayPayload(instancePath, settings) {
  if (!existsSync(OVERLAY_JAR_SOURCE)) throw new Error("В установщике отсутствует встроенный BOUNTY Client. Переустанови лаунчер.");
  const modsDirectory = path.join(instancePath, "mods");
  await fs.mkdir(modsDirectory, { recursive: true });
  for (const name of await fs.readdir(modsDirectory)) {
    if (/^bounty-overlay-.*\.jar$/i.test(name) && name !== OVERLAY_JAR_NAME) {
      await fs.rm(path.join(modsDirectory, name), { force: true });
    }
  }
  await fs.copyFile(OVERLAY_JAR_SOURCE, path.join(modsDirectory, OVERLAY_JAR_NAME));
  await writeBountyOverlayConfig(instancePath, settings);
}

async function writeBountyOverlayConfig(instancePath, settings) {
  const configDirectory = path.join(instancePath, "config");
  await fs.mkdir(configDirectory, { recursive: true });
  const hotkey = normalizeOverlayHotkey(settings?.overlayHotkey || "F8");
  const nickname = String(settings?.nickname || "Player").replace(/[^A-Za-z0-9_]/g, "").slice(0, 16) || "Player";
  const content = ["version=1", "overlayHotkey=" + hotkey, "nickname=" + nickname, ""].join("\n");
  const target = path.join(configDirectory, "bounty-launcher-overlay.properties");
  const temporary = target + ".tmp";
  await fs.writeFile(temporary, content, "utf8");
  await fs.rename(temporary, target);
}

async function syncBountyOverlayConfigs(settings) {
  const instances = await readInstances();
  for (const instance of instances) {
    if (instance.overlayManaged && instance.path && existsSync(instance.path)) {
      await writeBountyOverlayConfig(instance.path, settings);
    }
  }
}

async function prepareBountyOverlay(instance, settings, signal, taskId) {
  if (instance.mcVersion !== OVERLAY_SUPPORTED_MINECRAFT_VERSION) {
    updateTask(taskId, 18, "Встроенный BOUNTY оверлей пока поддерживает Minecraft " + OVERLAY_SUPPORTED_MINECRAFT_VERSION + "; запускаем эту версию без него");
    return instance;
  }
  if (!existsSync(OVERLAY_JAR_SOURCE)) throw new Error("Не найден встроенный модуль игрового оверлея. Файлы установщика повреждены.");
  let installedVersion = instance.installedVersion;
  let loaderVersion = instance.loaderVersion || "";
  if (instance.loader !== "fabric") {
    updateTask(taskId, 24, "Автоматически подключаем BOUNTY Client к профилю");
    const loaders = await getLoaderArtifactListFor(instance.mcVersion, { signal });
    const selectedLoader = loaders.find((item) => item?.loader?.stable && item?.loader?.version) || loaders.find((item) => item?.loader?.version);
    loaderVersion = selectedLoader?.loader?.version || "";
    if (!loaderVersion) throw new Error("Для встроенного оверлея не удалось найти совместимый Fabric.");
    installedVersion = await installFabric({
      minecraftVersion: instance.mcVersion,
      version: loaderVersion,
      minecraft: instance.path,
      signal,
      fetch: fetchWithRetry,
    });
    const fabricVersion = await Version.parse(instance.path, installedVersion);
    await runInstallTaskWithRetry(() => installDependenciesTask(fabricVersion, {
      signal,
      agent: { dispatcher: downloadAgent },
      dispatcher: downloadAgent,
      assetsDownloadConcurrency: 4,
      librariesDownloadConcurrency: 4,
    }), taskId, "Подготавливаем библиотеки встроенного клиента", signal);
  }
  signal.throwIfAborted();
  await installBountyOverlayPayload(instance.path, settings);
  const updated = { ...instance, loader: "fabric", loaderVersion, installedVersion, overlayManaged: true, overlayVersion: OVERLAY_VERSION };
  const list = await readInstances();
  const index = list.findIndex((item) => item.id === instance.id);
  if (index >= 0) { list[index] = updated; await writeInstances(list); }
  updateTask(taskId, 24, "Встроенный BOUNTY Client готов");
  return updated;
}

function offlineUuid(username) {
  const bytes = createHash("md5").update("OfflinePlayer:" + username, "utf8").digest();
  bytes[6] = (bytes[6] & 0x0f) | 0x30;
  bytes[8] = (bytes[8] & 0x3f) | 0x80;
  const hex = bytes.toString("hex");
  return [
    hex.slice(0, 8),
    hex.slice(8, 12),
    hex.slice(12, 16),
    hex.slice(16, 20),
    hex.slice(20, 32),
  ].join("-");
}

function getJavaMajor(javaPath) {
  try {
    if (!javaPath) return 0;
    // javaw.exe has no console on Windows; probe its sibling java.exe instead.
    const probePath = path.basename(javaPath).toLowerCase() === "javaw.exe"
      ? path.join(path.dirname(javaPath), "java.exe")
      : javaPath;
    const result = spawnSync(probePath, ["-version"], {
      encoding: "utf8", windowsHide: true, timeout: 7000,
    });
    if (result.error || result.status === null) return 0;
    const output = String(result.stderr || "") + "\n" + String(result.stdout || "");
    const match = output.match(/version\s+"(?:1\.)?(\d+)/i);
    return match ? Number(match[1]) : 0;
  } catch {
    return 0;
  }
}

function findSystemJava() {
  const settings = null;
  const command = process.platform === "win32" ? "where.exe" : "which";
  const result = spawnSync(command, ["java"], { encoding: "utf8", windowsHide: true });
  if (result.status === 0) {
    const candidates = String(result.stdout || "").split(/\r?\n/).map((v) => v.trim()).filter(Boolean);
    for (const candidate of candidates) {
      if (existsSync(candidate)) return candidate;
    }
  }
  return "";
}

async function installRuntimeManifest(manifest, destination, signal, taskId, major) {
  const root = path.resolve(destination);
  const files = Object.entries(manifest?.files || {});
  const resolveEntry = (relative) => {
    const target = path.resolve(root, String(relative).replaceAll("/", path.sep));
    if (target !== root && !target.startsWith(root + path.sep)) {
      throw new Error("Манифест Java содержит недопустимый путь.");
    }
    return target;
  };

  await fs.mkdir(root, { recursive: true });
  for (const [relative, entry] of files) {
    signal.throwIfAborted();
    if (entry?.type === "directory") {
      await fs.mkdir(resolveEntry(relative), { recursive: true });
    }
  }

  const fileEntries = files.filter(([, entry]) => entry?.type === "file");
  let nextIndex = 0;
  let completed = 0;
  let failure = null;
  const worker = async () => {
    while (!failure && !signal.aborted) {
      const index = nextIndex++;
      if (index >= fileEntries.length) return;
      const [relative, entry] = fileEntries[index];
      const target = resolveEntry(relative);
      const raw = entry.downloads?.raw;
      if (!raw?.url) throw new Error("В манифесте Java отсутствует ссылка: " + relative);
      const expectedSize = Number(raw.size || 0);
      const expectedSha1 = String(raw.sha1 || "").toLowerCase();
      await fs.mkdir(path.dirname(target), { recursive: true });

      let valid = false;
      try {
        const stat = await fs.stat(target);
        valid = stat.isFile() && (!expectedSize || stat.size === expectedSize);
        if (valid && expectedSha1) {
          const existing = await fs.readFile(target);
          valid = createHash("sha1").update(existing).digest("hex").toLowerCase() === expectedSha1;
        }
      } catch {
        valid = false;
      }

      if (!valid) {
        const temporary = target + ".bounty-partial";
        let lastError = null;
        for (let attempt = 1; attempt <= 4; attempt += 1) {
          try {
            const result = await downloadWithProgress(
              raw.url,
              temporary,
              signal,
              taskId,
              "Загружаем Java " + major,
              true,
            );
            if (expectedSize && result.size !== expectedSize) {
              throw new Error("Размер файла Java не совпадает с манифестом: " + relative);
            }
            if (expectedSha1 && result.sha1.toLowerCase() !== expectedSha1) {
              throw new Error("Проверка Java SHA-1 не пройдена: " + relative);
            }
            await fs.rename(temporary, target);
            lastError = null;
            break;
          } catch (error) {
            if (signal.aborted) throw error;
            lastError = error;
            if (/размер файла|SHA-1/i.test(error?.message || "")) {
              await fs.rm(temporary, { force: true }).catch(() => undefined);
            }
            if (attempt < 4) {
              updateTask(taskId, 80, "Повторяем загрузку Java " + major + " (" + (attempt + 1) + "/4)");
              await new Promise((resolve) => setTimeout(resolve, 700 * attempt));
              signal.throwIfAborted();
            }
          }
        }
        if (lastError) throw lastError;
      }

      completed += 1;
      updateTask(
        taskId,
        80 + (completed / Math.max(1, fileEntries.length)) * 14,
        "Java " + major + " · " + completed + " / " + fileEntries.length + " файлов",
      );
    }
    if (signal.aborted) signal.throwIfAborted();
  };

  const workers = Array.from({ length: Math.min(6, Math.max(1, fileEntries.length)) }, () =>
    worker().catch((error) => { failure ||= error; })
  );
  await Promise.all(workers);
  if (failure) throw failure;

  // Mojang manifests can contain file links. Copy their targets as a safe
  // fallback on Windows where creating symbolic links may require elevation.
  for (const [relative, entry] of files) {
    if (entry?.type !== "link" || !entry.target) continue;
    signal.throwIfAborted();
    const target = resolveEntry(relative);
    const source = resolveEntry(path.posix.join(path.posix.dirname(relative), entry.target));
    try {
      await fs.access(target);
    } catch {
      try {
        await fs.mkdir(path.dirname(target), { recursive: true });
        await fs.copyFile(source, target);
      } catch {
        // Some optional links are not needed by the selected Java executable.
      }
    }
  }
}

async function ensureJava(resolved, signal, taskId) {
  const versionId = String(resolved.id || resolved.version || "Minecraft");
  const parsedMajor = Number(resolved.javaVersion?.majorVersion || 0);
  const legacyJavaMajor = (() => {
    const legacy = versionId.match(/^1\.(\d+)(?:\.(\d+))?/);
    if (legacy) {
      const minor = Number(legacy[1]);
      if (minor <= 16) return 8;
      if (minor === 17) return 16;
      if (minor === 18 || minor === 19) return 17;
      if (minor === 20) return Number(legacy[2] || 0) >= 5 ? 21 : 17;
      return minor >= 21 ? 21 : 17;
    }
    const modern = versionId.match(/^(\d+)\./);
    return modern && Number(modern[1]) >= 25 ? 25 : 17;
  })();
  const major = parsedMajor || legacyJavaMajor;
  const settings = await getSettings();
  const destination = path.join(RUNTIMES_ROOT, "java-" + major);
  const managedRoot = path.resolve(RUNTIMES_ROOT).toLowerCase() + path.sep.toLowerCase();

  if (settings.javaPath) {
    const configuredPath = path.resolve(settings.javaPath);
    const managed = configuredPath.toLowerCase().startsWith(managedRoot);
    if (!managed) {
      if (!existsSync(configuredPath)) {
        throw new Error("Указанный файл Java не найден. Очисти поле «Путь к Java» в настройках для автоматической установки.");
      }
      const configuredMajor = getJavaMajor(configuredPath);
      if (configuredMajor !== major) {
        throw new Error("Выбрана Java " + (configuredMajor || "неизвестной версии") +
          ", а для Minecraft " + versionId + " требуется Java " + major +
          ". Очисти поле «Путь к Java» или укажи java.exe нужной версии.");
      }
      return configuredPath;
    }
  }

  const systemJava = findSystemJava();
  if (systemJava && getJavaMajor(systemJava) === major) {
    await saveSettings({ javaPath: systemJava, javaMajor: major });
    return systemJava;
  }

  const runtimeTarget = resolveJavaRuntimeTarget(resolved.javaVersion, versionId);
  const candidates = [
    path.join(destination, "bin", "javaw.exe"),
    path.join(destination, "bin", "java.exe"),
  ];
  const existing = candidates.find(p => existsSync(p) && getJavaMajor(p) === major);
  if (existing) {
    await saveSettings({ javaPath: existing, javaMajor: major });
    return existing;
  }

  // Repair only the launcher's own runtime directory if it is incomplete or stale.
  await fs.rm(destination, { recursive: true, force: true });
  updateTask(taskId, 78, "Java " + major + " не найдена. Загружаем " + runtimeTarget);
  const runtimeManifest = await fetchJavaRuntimeManifest({
    target: runtimeTarget,
    signal,
    dispatcher: downloadAgent,
  });
  await installRuntimeManifest(runtimeManifest, destination, signal, taskId, major);

  const relativeExecutable = Object.entries(runtimeManifest.files || {}).find(([file, info]) =>
    info?.type === "file" && /(^|\/)bin\/javaw?\.exe$/i.test(file)
  )?.[0];
  if (!relativeExecutable) throw new Error("В официальном манифесте Java не найден исполняемый файл для Windows.");
  const executable = path.join(destination, relativeExecutable.split("/").join(path.sep));
  const installedMajor = existsSync(executable) ? getJavaMajor(executable) : 0;
  if (installedMajor !== major) {
    throw new Error("Java загрузилась, но проверка версии не пройдена. Требуется Java " + major +
      ", обнаружена версия " + (installedMajor || "неизвестна") + ". Удали папку runtimes/java-" + major + " и повтори запуск.");
  }
  await saveSettings({ javaPath: executable, javaMajor: major });
  return executable;
}

function safeProjectFolder(projectType) {
  if (projectType === "resourcepack") return "resourcepacks";
  if (projectType === "shader") return "shaderpacks";
  return "mods";
}

async function curseForgeApiRequest(pathOrUrl, apiKey, signal, options = {}) {
  const url = new URL(pathOrUrl, "https://api.curseforge.com");
  const response = await fetchWithRetry(url, {
    method: options.method || "GET",
    headers: {
      accept: "application/json",
      "x-api-key": apiKey,
      ...(options.headers || {}),
    },
    body: options.body,
    signal,
  });
  const body = await response.text();
  if (!response.ok) {
    const status = response.status;
    if (status === 401 || status === 403) {
      throw new Error("CurseForge отклонил API-ключ (HTTP " + status + "). Проверь его в Настройки → CurseForge.");
    }
    const detail = body.replace(/\s+/g, " ").slice(0, 240);
    const error = new Error("Ошибка CurseForge API: HTTP " + status + (detail ? " · " + detail : ""));
    error.status = status;
    throw error;
  }
  try {
    return JSON.parse(body);
  } catch {
    throw new Error("CurseForge вернул некорректный JSON. Попробуй обновить каталог.");
  }
}

async function searchCurseForgeProjects({ query, projectType, instanceId }) {
  const apiKey = await getCurseForgeApiKey();
  if (!apiKey) {
    throw new Error("Для CurseForge нужен одобренный API-ключ: подай заявку через официальную инструкцию CurseForge, дождись одобрения и вставь ключ в Настройки → CurseForge.");
  }
  let gameVersion = "";
  let modLoaderType;
  if (instanceId) {
    const instances = await readInstances();
    const instance = instances.find(item => item.id === instanceId);
    if (instance) {
      gameVersion = instance.mcVersion || "";
      modLoaderType = (projectType === "mod" || projectType === "modpack")
        ? getCurseForgeLoaderType(instance.loader)
        : undefined;
    }
  }
  const url = buildCurseForgeSearchUrl({ query, projectType, gameVersion, modLoaderType });
  const result = await curseForgeApiRequest(url, apiKey);
  return (Array.isArray(result?.data) ? result.data : [])
    .map(item => mapCurseForgeSearchResult(item, projectType))
    .filter(Boolean);
}

async function searchProjects({ query = "", projectType = "mod", instanceId = "", source = "modrinth" }) {
  if (source === "curseforge") {
    return searchCurseForgeProjects({ query, projectType, instanceId });
  }
  const facets = [["project_type:" + projectType]];
  if (instanceId) {
    const instances = await readInstances();
    const instance = instances.find((item) => item.id === instanceId);
    if (instance?.mcVersion) facets.push(["versions:" + instance.mcVersion]);
    if (instance?.loader && instance.loader !== "vanilla") facets.push(["categories:" + instance.loader]);
  }
  const result = await modrinth.searchProjects({
    query: String(query).slice(0, 100),
    facets: JSON.stringify(facets),
    index: query ? "relevance" : "downloads",
    limit: 30,
  });
  return (result.hits || []).map((item) => ({
    id: item.project_id,
    slug: item.slug,
    title: item.title,
    description: item.description,
    icon: item.icon_url,
    author: item.author,
    downloads: item.downloads,
    categories: item.categories || [],
    projectType: item.project_type,
    pageUrl: item.page_url,
    source: "modrinth",
  }));
}

async function downloadWithProgress(url, destination, signal, taskId, label, silent = false, requestHeaders = {}) {
  let lastError;
  for (let attempt = 1; attempt <= 4; attempt += 1) {
    if (signal?.aborted) signal.throwIfAborted();
    try {
      return await downloadWithProgressAttempt(url, destination, signal, taskId, label, silent, requestHeaders);
    } catch (error) {
      if (signal?.aborted || error?.name === "AbortError") throw error;
      lastError = error;
      if (!isRetryableNetworkError(error) || attempt === 4) throw error;
      publishTask(taskId, { detail: label + " · Соединение прервалось. Повтор " + (attempt + 1) + " из 4…" });
      await new Promise(resolve => setTimeout(resolve, getNetworkRetryDelay(attempt)));
    }
  }
  throw lastError || new Error("Не удалось завершить загрузку.");
}

async function downloadWithProgressAttempt(url, destination, signal, taskId, label, silent, requestHeaders) {
  await fs.mkdir(path.dirname(destination), { recursive: true });
  let existing = 0;
  try {
    existing = (await fs.stat(destination)).size;
  } catch {
    existing = 0;
  }

  const request = (offset) => undiciFetch(url, {
    signal,
    dispatcher: downloadAgent,
    headers: { "user-agent": "BOUNTY-LAUNCHER/3.1.3", ...requestHeaders, ...(offset > 0 ? { Range: "bytes=" + offset + "-" } : {}) },
  });
  let response = await request(existing);
  if (response.status === 416 && existing > 0) {
    await fs.rm(destination, { force: true });
    existing = 0;
    response = await request(0);
  }
  if (!response.ok || !response.body) {
    const body = await response.text().catch(() => "");
    const detail = body.replace(/\s+/g, " ").slice(0, 180);
    const error = new Error(label + ": сервер вернул HTTP " + response.status + (detail ? " · " + detail : ""));
    error.status = response.status;
    throw error;
  }
  if (existing > 0 && response.status !== 206) existing = 0;

  const responseLength = Number(response.headers.get("content-length") || 0);
  const rangeTotal = Number((response.headers.get("content-range") || "").match(/\/(\d+)$/)?.[1] || 0);
  const total = rangeTotal || (responseLength > 0 ? responseLength + existing : 0);
  let current = existing;
  const sha1 = createHash("sha1");
  if (existing > 0) {
    for await (const chunk of createReadStream(destination)) sha1.update(chunk);
  }

  const progress = new Transform({
    transform(chunk, encoding, callback) {
      current += chunk.length;
      sha1.update(chunk);
      if (!silent) {
        const percent = total > 0 ? Math.floor((current / total) * 100) : 0;
        const detail = total
          ? label + " · " + (current / 1048576).toFixed(1) + " / " + (total / 1048576).toFixed(1) + " МБ"
          : label + " · " + (current / 1048576).toFixed(1) + " МБ";
        publishTask(taskId, {
          progress: total > 0 ? Math.max(0, Math.min(98, percent)) : 0,
          downloadedBytes: current,
          totalBytes: total,
          detail,
        });
      }
      callback(null, chunk);
    },
  });
  await pipeline(
    Readable.fromWeb(response.body),
    progress,
    createWriteStream(destination, { flags: existing > 0 ? "a" : "w" }),
    { signal },
  );
  return { size: current, sha1: sha1.digest("hex") };
}

async function installMrpackFiles(entries, signal, taskId) {
  let cursor = 0;
  let completed = 0;
  let failure = null;
  const worker = async () => {
    while (!failure && !signal.aborted) {
      const index = cursor++;
      if (index >= entries.length) return;
      const entry = entries[index];
      let alreadyDownloaded = false;
      try {
        const existing = await fs.readFile(entry.path);
        alreadyDownloaded = (!entry.size || existing.length === entry.size) &&
          (!entry.sha1 || createHash("sha1").update(existing).digest("hex").toLowerCase() === String(entry.sha1).toLowerCase());
      } catch {
        alreadyDownloaded = false;
      }
      if (alreadyDownloaded) {
        completed += 1;
        updateTask(taskId, 82 + (completed / Math.max(1, entries.length)) * 10, "Проверены файлы сборки: " + completed + " / " + entries.length);
        continue;
      }
      const temporaryPath = entry.path + ".bounty-partial";
      let lastError = null;
      for (const url of entry.urls) {
        try {
          const result = await downloadWithProgress(
            url,
            temporaryPath,
            signal,
            taskId,
            "Загружаем файлы модпака",
            false,
            entry.headers || {},
          );
          if (entry.size > 0 && result.size !== entry.size) {
            throw new Error("Размер файла не совпадает с манифестом: " + path.basename(entry.path));
          }
          if (entry.sha1 && result.sha1.toLowerCase() !== entry.sha1.toLowerCase()) {
            throw new Error("Проверка SHA-1 не пройдена: " + path.basename(entry.path));
          }
          await fs.mkdir(path.dirname(entry.path), { recursive: true });
          await fs.rename(temporaryPath, entry.path);
          lastError = null;
          break;
        } catch (error) {
          if (!signal.aborted && /SHA-1|размер файла/i.test(error?.message || "")) await fs.rm(temporaryPath, { force: true }).catch(() => undefined);
          lastError = error;
          if (signal.aborted) throw error;
        }
      }
      if (lastError) throw lastError;
      completed += 1;
      updateTask(taskId, 82 + (completed / Math.max(1, entries.length)) * 10, "Загружено файлов модпака: " + completed + " / " + entries.length);
    }
    if (signal.aborted) signal.throwIfAborted();
  };
  const workers = Array.from({ length: Math.min(6, entries.length) }, () =>
    worker().catch((error) => { failure ||= error; })
  );
  await Promise.all(workers);
  if (failure) throw failure;
}

function safeArchivePath(value) {
  const normalized = String(value || "").replaceAll("\\", "/").replace(/^\.\/+/, "");
  if (
    !normalized ||
    normalized.startsWith("/") ||
    /^[A-Za-z]:/.test(normalized) ||
    normalized.split("/").some((part) => part === ".." || part === "")
  ) {
    throw new Error("Архив содержит небезопасный путь: " + value);
  }
  return normalized;
}

function safeTargetPath(root, relativePath) {
  const normalized = safeArchivePath(relativePath);
  const base = path.resolve(root);
  const target = path.resolve(base, ...normalized.split("/"));
  if (target !== base && !target.startsWith(base + path.sep)) {
    throw new Error("Путь файла выходит за пределы игровой папки.");
  }
  return target;
}

async function createImportedInstance(name, minecraftVersion, loader, loaderVersion) {
  const settings = await getSettings();
  const instances = await readInstances();
  const base = slugify(name);
  let id = base;
  let index = 2;
  while (instances.some((item) => item.id === id)) id = base + "-" + index++;
  const instance = {
    id,
    name: String(name || "Modpack").trim().slice(0, 40) || "Modpack",
    path: path.join(settings.instancesRoot, id),
    mcVersion: minecraftVersion,
    loader,
    loaderVersion: loaderVersion || "",
    installedVersion: "",
    createdAt: new Date().toISOString(),
    importedFrom: "modpack",
  };
  await fs.mkdir(instance.path, { recursive: true });
  instances.push(instance);
  await writeInstances(instances);
  await saveSettings({ selectedInstanceId: instance.id });
  return instance;
}

async function importMrpackArchive(archivePath, projectTitle, signal, taskId) {
  signal.throwIfAborted();
  updateTask(taskId, 8, "Читаем состав модпака");
  const compressed = await fs.readFile(archivePath);
  const files = unzipSync(new Uint8Array(compressed));
  const indexBytes = files["modrinth.index.json"];
  if (!indexBytes) throw new Error("В архиве отсутствует modrinth.index.json.");
  const manifest = JSON.parse(new TextDecoder().decode(indexBytes));
  if (manifest.formatVersion !== 1 || manifest.game !== "minecraft") {
    throw new Error("Этот формат модпака пока не поддерживается.");
  }

  const dependencies = manifest.dependencies || {};
  const minecraftVersion = dependencies.minecraft;
  if (!minecraftVersion) throw new Error("В модпаке не указана версия Minecraft.");
  const fabricVersion = dependencies["fabric-loader"];
  const loader = fabricVersion ? "fabric" : "vanilla";
  const unsupportedLoader = Object.keys(dependencies).find((key) =>
    ["forge", "neoforge", "quilt-loader"].includes(key),
  );
  if (unsupportedLoader) {
    throw new Error("Этот модпак использует " + unsupportedLoader + ". Сейчас поддерживаются Vanilla и Fabric.");
  }

  const instanceName = manifest.name || projectTitle || "Новый модпак";
  const instance = await createImportedInstance(instanceName, minecraftVersion, loader, fabricVersion || "");
  updateTask(taskId, 12, "Создаём отдельную игровую сборку");
  const installed = await installInstance(
    instance.id,
    minecraftVersion,
    loader,
    fabricVersion || "latest",
    signal,
    taskId,
  );

  const fileEntries = (manifest.files || [])
    .filter((entry) => entry?.env?.client !== "unsupported")
    .map((entry) => {
      const relativePath = safeArchivePath(entry.path);
      if (!Array.isArray(entry.downloads) || entry.downloads.length === 0) {
        throw new Error("Для файла модпака нет ссылки на скачивание: " + relativePath);
      }
      return {
        path: safeTargetPath(instance.path, relativePath),
        urls: entry.downloads,
        size: Number(entry.fileSize || 0),
        sha1: entry.hashes?.sha1 || "",
        headers: entry.headers || {},
      };
    });

  if (fileEntries.length) {
    updateTask(taskId, 82, "Устанавливаем файлы модпака");
    await installMrpackFiles(fileEntries, signal, taskId);
  }

  const overrideEntries = Object.entries(files).filter(([archiveName, bytes]) =>
    bytes instanceof Uint8Array &&
    (archiveName.startsWith("overrides/") || archiveName.startsWith("client-overrides/")) &&
    !archiveName.endsWith("/"),
  );
  let copied = 0;
  for (const [archiveName, bytes] of overrideEntries) {
    signal.throwIfAborted();
    const relativePath = safeArchivePath(archiveName.replace(/^(overrides|client-overrides)\//, ""));
    const destination = safeTargetPath(instance.path, relativePath);
    await fs.mkdir(path.dirname(destination), { recursive: true });
    await fs.writeFile(destination, bytes);
    copied += 1;
  }

  await fs.rm(archivePath, { force: true });
  updateTask(taskId, 98, "Модпак подготовлен к запуску");
  return {
    instanceId: instance.id,
    installedVersion: installed.installedVersion,
    name: instance.name,
    importedFiles: fileEntries.length + copied,
  };
}

async function installModrinthProject(projectId, projectType, instanceId, signal, taskId) {
  if (projectType === "modpack") {
    updateTask(taskId, 4, "Получаем информацию о модпаке");
    const project = await modrinth.getProject(projectId, signal);
    const versions = await modrinth.getProjectVersions(projectId, {}, signal);
    if (!versions.length) throw new Error("У этого модпака нет опубликованных версий.");
    const latest = versions[0];
    const file = (latest.files || []).find((item) => item.primary) || (latest.files || [])[0];
    if (!file?.url || !file?.filename || !file.filename.toLowerCase().endsWith(".mrpack")) {
      throw new Error("Главный файл модпака не имеет формат .mrpack.");
    }
    const archivePath = path.join(USER_DATA, "downloads", "modpacks", slugify(projectId) + ".mrpack");
    try {
      await downloadWithProgress(file.url, archivePath, signal, taskId, "Скачиваем модпак");
      return await importMrpackArchive(archivePath, project.title, signal, taskId);
    } catch (error) {
      if (!signal.aborted) await fs.rm(archivePath, { force: true }).catch(() => undefined);
      throw error;
    }
  }

  const instances = await readInstances();
  const instance = instances.find((item) => item.id === instanceId);
  if (!instance) throw new Error("Сначала выбери сборку для установки файла.");

  const modrinthLoaders = instance.loader && instance.loader !== "vanilla" ? [instance.loader] : undefined;
  updateTask(taskId, 5, "Подбираем совместимую версию проекта");
  const versions = await modrinth.getProjectVersions(projectId, {
    loaders: modrinthLoaders,
    gameVersions: instance.mcVersion ? [instance.mcVersion] : undefined,
  }, signal);
  if (!versions.length) {
    throw new Error("Для выбранной версии Minecraft и загрузчика совместимый файл не найден.");
  }
  const latest = versions[0];
  const file = (latest.files || []).find((item) => item.primary) || (latest.files || [])[0];
  if (!file?.url || !file?.filename) throw new Error("В этой версии нет доступного файла.");

  const targetFolder = path.join(instance.path, safeProjectFolder(projectType));
  const destination = path.join(targetFolder, path.basename(file.filename));
  await downloadWithProgress(file.url, destination, signal, taskId, "Скачиваем " + file.filename);
  return { filename: file.filename, destination, version: latest.version_number };
}

async function getCurseForgeFileDownloadUrl(modId, file, apiKey, signal) {
  if (file?.downloadUrl) return String(file.downloadUrl);
  const result = await curseForgeApiRequest(
    "/v1/mods/" + Number(modId) + "/files/" + Number(file?.id) + "/download-url",
    apiKey,
    signal,
  );
  const url = typeof result?.data === "string" ? result.data : result?.data?.url || "";
  if (!url) {
    throw new Error("CurseForge не разрешил прямую загрузку этого файла. Открой страницу проекта и скачай его вручную.");
  }
  return url;
}

async function importCurseForgeArchive(archivePath, projectTitle, apiKey, signal, taskId) {
  signal.throwIfAborted();
  updateTask(taskId, 8, "Читаем состав CurseForge-сборки");
  const compressed = await fs.readFile(archivePath);
  const files = unzipSync(new Uint8Array(compressed));
  const manifestBytes = files["manifest.json"];
  if (!manifestBytes) throw new Error("В архиве CurseForge отсутствует manifest.json.");
  const manifest = JSON.parse(new TextDecoder().decode(manifestBytes));
  if (!manifest.minecraft?.version || !Array.isArray(manifest.files)) {
    throw new Error("Манифест CurseForge повреждён или не содержит версию Minecraft.");
  }

  const loaderRecord = (manifest.minecraft.modLoaders || []).find(item => item?.primary) ||
    (manifest.minecraft.modLoaders || [])[0];
  const loaderId = String(loaderRecord?.id || "");
  const loaderName = loaderId.split("-")[0].toLowerCase();
  const loader = loaderName === "fabric" ? "fabric" : "vanilla";
  if (loaderId && !["fabric", "vanilla"].includes(loaderName)) {
    throw new Error("Эта CurseForge-сборка использует " + loaderName + ". Сейчас BOUNTY LAUNCHER устанавливает Vanilla и Fabric; Forge/NeoForge пока не подключены.");
  }

  const minecraftVersion = String(manifest.minecraft.version);
  const instanceName = manifest.name || projectTitle || "CurseForge";
  const loaderVersion = loader === "fabric" ? loaderId.slice("fabric-".length) : "latest";
  const instance = await createImportedInstance(instanceName, minecraftVersion, loader, loaderVersion);
  updateTask(taskId, 12, "Устанавливаем Minecraft " + minecraftVersion);
  const installed = await installInstance(instance.id, minecraftVersion, loader, loaderVersion, signal, taskId);

  const manifestFiles = manifest.files.filter(file => file?.required !== false);
  const fileEntries = [];
  for (let index = 0; index < manifestFiles.length; index += 4) {
    signal.throwIfAborted();
    const group = manifestFiles.slice(index, index + 4);
    const resolved = await Promise.all(group.map(async entry => {
      const projectId = Number(entry.projectID);
      const fileId = Number(entry.fileID);
      if (!Number.isSafeInteger(projectId) || projectId <= 0 || !Number.isSafeInteger(fileId) || fileId <= 0) {
        throw new Error("Манифест CurseForge содержит неверный ID файла.");
      }
      const result = await curseForgeApiRequest("/v1/mods/" + projectId + "/files/" + fileId, apiKey, signal);
      const file = result?.data;
      if (!file?.fileName) throw new Error("CurseForge не вернул имя одного из файлов сборки.");
      const downloadUrl = await getCurseForgeFileDownloadUrl(projectId, file, apiKey, signal);
      const sha1 = (file.hashes || []).find(hash => Number(hash.algo) === 1)?.value || "";
      return {
        path: safeTargetPath(instance.path, safeArchivePath(file.fileName)),
        urls: [downloadUrl],
        size: Number(file.fileLength || 0),
        sha1,
        headers: getCurseForgeDownloadHeaders(downloadUrl, apiKey),
      };
    }));
    fileEntries.push(...resolved);
    updateTask(
      taskId,
      18 + Math.floor((fileEntries.length / Math.max(1, manifestFiles.length)) * 55),
      "Получаем список файлов CurseForge: " + fileEntries.length + " / " + manifestFiles.length,
    );
  }

  if (fileEntries.length) {
    updateTask(taskId, 76, "Скачиваем файлы CurseForge-сборки");
    await installMrpackFiles(fileEntries, signal, taskId);
  }

  const overrideEntries = Object.entries(files).filter(([archiveName, bytes]) =>
    bytes instanceof Uint8Array && archiveName.startsWith("overrides/") && !archiveName.endsWith("/"),
  );
  let copied = 0;
  for (const [archiveName, bytes] of overrideEntries) {
    signal.throwIfAborted();
    const relativePath = safeArchivePath(archiveName.replace(/^overrides\//, ""));
    const destination = safeTargetPath(instance.path, relativePath);
    await fs.mkdir(path.dirname(destination), { recursive: true });
    await fs.writeFile(destination, bytes);
    copied += 1;
  }
  await fs.rm(archivePath, { force: true });
  updateTask(taskId, 98, "CurseForge-сборка подготовлена к запуску");
  return {
    instanceId: instance.id,
    installedVersion: installed.installedVersion,
    name: instance.name,
    importedFiles: fileEntries.length + copied,
  };
}

async function installCurseForgeProject(projectId, projectType, instanceId, signal, taskId) {
  const apiKey = await getCurseForgeApiKey();
  if (!apiKey) throw new Error("Для CurseForge нужен одобренный API-ключ. Подай заявку по ссылке «Как получить ключ» в настройках, дождись одобрения и добавь ключ.");
  const modId = Number(projectId);
  if (!Number.isSafeInteger(modId) || modId <= 0) throw new Error("У проекта CurseForge некорректный ID.");

  if (projectType === "modpack") {
    updateTask(taskId, 4, "Получаем список версий сборки CurseForge");
    const result = await curseForgeApiRequest(buildCurseForgeFileListUrl(modId, { pageSize: 20 }), apiKey, signal);
    const files = Array.isArray(result?.data) ? result.data : [];
    const file = files.find(item => item?.isAvailable !== false && /\.zip$/i.test(item?.fileName || "")) ||
      files.find(item => item?.isAvailable !== false);
    if (!file?.id || !file?.fileName) throw new Error("У этой CurseForge-сборки нет доступного ZIP-файла.");
    const project = await curseForgeApiRequest("/v1/mods/" + modId, apiKey, signal);
    const title = project?.data?.name || "CurseForge";
    const downloadUrl = await getCurseForgeFileDownloadUrl(modId, file, apiKey, signal);
    const archivePath = path.join(USER_DATA, "downloads", "curseforge-modpacks", modId + "-" + file.id + ".zip");
    try {
      await downloadWithProgress(
        downloadUrl,
        archivePath,
        signal,
        taskId,
        "Скачиваем CurseForge-сборку",
        false,
        getCurseForgeDownloadHeaders(downloadUrl, apiKey),
      );
      return await importCurseForgeArchive(archivePath, title, apiKey, signal, taskId);
    } catch (error) {
      if (!signal.aborted) await fs.rm(archivePath, { force: true }).catch(() => undefined);
      throw error;
    }
  }

  const instances = await readInstances();
  const instance = instances.find(item => item.id === instanceId);
  if (!instance) throw new Error("Сначала выбери сборку Minecraft для установки файла.");
  if (projectType === "mod" && instance.loader !== "fabric") {
    throw new Error("Для модов CurseForge выбери сборку Fabric. Ресурспаки и шейдеры можно устанавливать в Vanilla.");
  }
  const loaderType = projectType === "mod" ? getCurseForgeLoaderType(instance.loader) : undefined;
  updateTask(taskId, 5, "Подбираем совместимую версию CurseForge-файла");
  const result = await curseForgeApiRequest(buildCurseForgeFileListUrl(modId, {
    gameVersion: instance.mcVersion,
    modLoaderType: loaderType,
    pageSize: 50,
  }), apiKey, signal);
  const versions = Array.isArray(result?.data) ? result.data : [];
  const file = versions.find(item => item?.isAvailable !== false) || null;
  if (!file?.id || !file?.fileName) {
    throw new Error("Для Minecraft " + instance.mcVersion + " не найден доступный файл. Проверь версию и загрузчик.");
  }
  const downloadUrl = await getCurseForgeFileDownloadUrl(modId, file, apiKey, signal);
  const destination = path.join(instance.path, safeProjectFolder(projectType), path.basename(file.fileName));
  await downloadWithProgress(
    downloadUrl,
    destination,
    signal,
    taskId,
    "Скачиваем " + file.fileName,
    false,
    getCurseForgeDownloadHeaders(downloadUrl, apiKey),
  );
  return { filename: file.fileName, destination, version: file.displayName || String(file.id) };
}

async function installCatalogProject(projectId, projectType, instanceId, source, signal, taskId) {
  if (source === "curseforge") {
    return installCurseForgeProject(projectId, projectType, instanceId, signal, taskId);
  }
  return installModrinthProject(projectId, projectType, instanceId, signal, taskId);
}


async function applyGraphicsPreset(gamePath, preset) {
  const presets = {
    low: {
      graphics: "fast", renderDistance: 4, simulationDistance: 4,
      smoothLighting: "false", particles: "2", clouds: "false",
      entityShadows: "false", maxFps: 60, mipmapLevels: 0,
      biomeBlendRadius: 0,
    },
    balanced: {
      graphics: "fast", renderDistance: 8, simulationDistance: 6,
      smoothLighting: "true", particles: "1", clouds: "false",
      entityShadows: "false", maxFps: 90, mipmapLevels: 2,
      biomeBlendRadius: 1,
    },
    high: {
      graphics: "fancy", renderDistance: 12, simulationDistance: 10,
      smoothLighting: "true", particles: "0", clouds: "true",
      entityShadows: "true", maxFps: 144, mipmapLevels: 4,
      biomeBlendRadius: 2,
    },
  };
  const values = presets[preset] || presets.low;
  const file = path.join(gamePath, "options.txt");
  let lines = [];
  try { lines = (await fs.readFile(file, "utf8")).split(/\r?\n/).filter(Boolean); } catch {}
  const map = new Map(lines.map((line) => {
    const index = line.indexOf(":");
    return index > 0 ? [line.slice(0, index), line.slice(index + 1)] : [line, ""];
  }));
  for (const [key, value] of Object.entries(values)) map.set(key, String(value));
  await fs.writeFile(file, [...map.entries()].map(([key, value]) => key + ":" + value).join("\n") + "\n");
}

async function launchInstance(instanceId, signal, taskId) {
  const instances = await readInstances();
  let instance = instances.find((item) => item.id === instanceId);
  if (!instance) throw new Error("Игровой профиль не найден.");
  if (!instance.installedVersion) throw new Error("Minecraft ещё не установлен. Нажми «Скачать и играть».");
  signal.throwIfAborted();
  updateTask(taskId, 8, "Проверяем файлы Minecraft");
  const settings = await getSettings();
  instance = await prepareBountyOverlay(instance, settings, signal, taskId);
  const resolved = await Version.parse(instance.path, instance.installedVersion);
  const javaPath = await ensureJava(resolved, signal, taskId);
  signal.throwIfAborted();
  await applyGraphicsPreset(instance.path, settings.graphicsPreset || "low");
  const maxMemory = Math.max(1024, Math.min(getMaxRamMb(), Number(settings.ramMb) || 4096));
  const minMemory = Math.min(1024, Math.max(512, Math.floor(maxMemory / 2 / 256) * 256));
  const selectedResolution = String(settings.gameResolution || "auto");
  const resolution = selectedResolution === "fullscreen"
    ? { fullscreen: true }
    : selectedResolution !== "auto" && /^\d{3,5}x\d{3,5}$/.test(selectedResolution)
      ? { width: Number(selectedResolution.split("x")[0]), height: Number(selectedResolution.split("x")[1]) }
      : undefined;
  updateTask(taskId, 96, "Запускаем Minecraft");
  const child = await launchMinecraft({
    gamePath: instance.path,
    resourcePath: instance.path,
    javaPath,
    version: resolved,
    gameProfile: { id: offlineUuid(settings.nickname || "Player"), name: settings.nickname || "Player" },
    accessToken: "0",
    userType: "legacy",
    launcherName: "BOUNTY LAUNCHER",
    launcherBrand: "BOUNTY GAMING",
    minMemory,
    maxMemory,
    ...(resolution ? { resolution } : {}),
    extraExecOption: { detached: true, stdio: "ignore", windowsHide: false },
  });
  minecraftChild = child;
  child.once("exit", () => { if (minecraftChild === child) minecraftChild = null; });
  child.on("error", (error) => {
    if (minecraftChild === child) minecraftChild = null;
    if (mainWindow && !mainWindow.isDestroyed()) mainWindow.webContents.send("launcher:error", {
      message: error?.message || "Не удалось запустить Minecraft.",
    });
  });
  child.unref();
  return { instanceId, pid: child.pid || null, overlayManaged: !!instance.overlayManaged };
}

async function chooseSkin() {
  const result = await dialog.showOpenDialog(mainWindow, {
    title: "Выбрать скин Minecraft",
    filters: [{ name: "Изображения PNG", extensions: ["png"] }],
    properties: ["openFile"],
  });
  if (result.canceled || !result.filePaths[0]) return null;
  const source = result.filePaths[0];
  const bytes = await fs.readFile(source);
  if (bytes.length > 10 * 1024 * 1024) throw new Error("Файл скина слишком большой (максимум 10 МБ).");
  const pngSignature = Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]);
  if (bytes.length < 24 || !bytes.subarray(0, 8).equals(pngSignature)) throw new Error("Файл повреждён или это не PNG-изображение.");
  const width = bytes.readUInt32BE(16);
  const height = bytes.readUInt32BE(20);
  if (width !== 64 || ![32, 64].includes(height)) throw new Error("Размер скина Minecraft должен быть 64×64 или 64×32 пикселя. Для обычной фотографии используй «Вставить фото».");
  return "data:image/png;base64," + bytes.toString("base64");
}

async function getSkinData() {
  try {
    const bytes = await fs.readFile(SKIN_PATH);
    return "data:image/png;base64," + bytes.toString("base64");
  } catch {
    return "";
  }
}

function decodePngDataUrl(value) {
  const match = String(value || "").match(/^data:image\/png;base64,([A-Za-z0-9+/=]+)$/);
  if (!match) throw new Error("Ожидается изображение PNG.");
  const bytes = Buffer.from(match[1], "base64");
  if (!bytes.length || bytes.length > 15 * 1024 * 1024) throw new Error("Размер изображения должен быть не более 15 МБ.");
  return bytes;
}

async function saveSkinTexture(dataUrl) {
  const bytes = decodePngDataUrl(dataUrl);
  await fs.writeFile(SKIN_PATH, bytes);
  return "data:image/png;base64," + bytes.toString("base64");
}

async function exportSkinPreview(dataUrl) {
  const bytes = decodePngDataUrl(dataUrl);
  const result = await dialog.showSaveDialog(mainWindow, {
    title: "Сохранить 3D-изображение скина",
    defaultPath: path.join(app.getPath("pictures"), "BOUNTY-Skin-3D.png"),
    filters: [{ name: "PNG", extensions: ["png"] }],
  });
  if (result.canceled || !result.filePath) return null;
  await fs.writeFile(result.filePath, bytes);
  return result.filePath;
}


async function getHardwareProfile() {
  let cpuList = [];
  let totalMb = 0;
  try {
    const detectedCpus = os.cpus();
    if (Array.isArray(detectedCpus)) cpuList = detectedCpus.filter((cpu) => cpu && typeof cpu === "object");
  } catch {
    // CPU details are optional; automatic recommendations use the remaining data.
  }
  try {
    const detectedMemory = Number(os.totalmem());
    if (Number.isFinite(detectedMemory) && detectedMemory > 0) totalMb = Math.floor(detectedMemory / 1048576);
  } catch {
    // Keep an unknown memory value at zero instead of breaking bootstrap.
  }

  let gpuName = "Не удалось определить";
  try {
    const info = await app.getGPUInfo("complete");
    const devices = Array.isArray(info?.gpuDevice) ? info.gpuDevice : [];
    const names = devices
      .filter((device) => device && typeof device === "object")
      .map((device) => device.deviceString || device.deviceName || device.vendorString || "")
      .filter((name) => typeof name === "string" && name.trim());
    if (names.length) gpuName = [...new Set(names)].join(" / ");
  } catch {
    // GPU information is optional; the recommendation still uses CPU and RAM.
  }

  const logicalCores = cpuList.length;
  const softwareGpu = /basic render|microsoft basic|swiftshader|llvmpipe|software raster/i.test(gpuName);
  const low = (totalMb > 0 && totalMb < 6144) || (logicalCores > 0 && logicalCores <= 4) || softwareGpu;
  const medium = !low && ((totalMb > 0 && totalMb < 10240) || (logicalCores > 0 && logicalCores <= 6) || gpuName === "Не удалось определить");
  return {
    cpu: cpuList[0]?.model || "Не удалось определить",
    logicalCores,
    ramMb: totalMb,
    gpu: gpuName,
    tier: low ? "low" : medium ? "medium" : "high",
    recommendedMaxVersion: low ? "1.16.5" : medium ? "1.20.4" : "latest",
    recommendationNote: low
      ? "Слабый ПК: рекомендуются низкие настройки и короткая дальность прорисовки."
      : medium
        ? "Средний ПК или неполные данные GPU: рекомендуются сбалансированные настройки."
        : "По CPU и ОЗУ доступны высокие настройки; результат зависит от видеокарты.",
  };
}

async function getBootstrap() {
  await ensureUserFolders();
  const settings = await getSettings();
  const instances = await readInstances();
  let versions = [];
  let latest = "";
  try {
    cachedVersions = await loadMinecraftVersionManifest();
    versions = cachedVersions.versions.map((item) => ({
      id: item.id,
      type: item.type,
      releaseTime: item.releaseTime,
    }));
    latest = cachedVersions.latest?.release || "";
  } catch {
    versions = [];
  }
  return {
    settings,
    instances,
    versions,
    latest,
    skin: await getSkinData(),
    memory: {
      totalMb: Math.floor(os.totalmem() / 1048576),
      maxRamMb: getMaxRamMb(),
    },
    hardware: await getHardwareProfile(),
    catalogSources: { curseForgeConfigured: Boolean(await getCurseForgeApiKey()) },
  };
}


function normalizeOverlayHotkey(value) {
  const aliases = new Map([
    ["CTRL", "Control"], ["CONTROL", "Control"],
    ["ALT", "Alt"], ["SHIFT", "Shift"],
    ["WIN", "Super"], ["WINDOWS", "Super"], ["SUPER", "Super"],
  ]);
  const modifierOrder = ["Control", "Alt", "Shift", "Super"];
  const allowedKeys = new Set([
    "Space", "Tab", "Capslock", "Numlock", "Scrolllock", "Backspace", "Delete", "Insert",
    "Return", "Enter", "Up", "Down", "Left", "Right", "Home", "End", "PageUp", "PageDown", "Escape",
    "numadd", "numsub", "nummult", "numdiv", "numdec", "numlock", "numsep",
    "VolumeUp", "VolumeDown", "VolumeMute", "MediaNextTrack", "MediaPreviousTrack", "MediaStop", "MediaPlayPause",
    "Minus", "Equal", "BracketLeft", "BracketRight", "Backslash", "Semicolon", "Quote",
    "Backquote", "Comma", "Period", "Slash", "IntlBackslash",
  ]);
  const parts = String(value || "").split("+").map((part) => part.trim()).filter(Boolean);
  if (!parts.length) return "F8";
  const modifiers = new Set();
  let primary = "";
  for (const rawPart of parts) {
    const modifier = aliases.get(rawPart.toUpperCase());
    if (modifier) { if (modifiers.has(modifier)) return "F8"; modifiers.add(modifier); continue; }
    if (primary) return "F8";
    if (/^[A-Za-z]$/.test(rawPart)) primary = rawPart.toUpperCase();
    else if (/^[0-9]$/.test(rawPart)) primary = rawPart;
    else if (/^F([1-9]|1[0-9]|2[0-4])$/i.test(rawPart)) primary = rawPart.toUpperCase();
    else if (/^num[0-9]$/i.test(rawPart)) primary = rawPart.toLowerCase();
    else {
      const match = [...allowedKeys].find((item) => item.toLowerCase() === rawPart.toLowerCase());
      if (!match) return "F8";
      primary = match;
    }
  }
  if (!primary) return "F8";
  return [...modifierOrder.filter((modifier) => modifiers.has(modifier)), primary].join("+");
}

function createWindow() {
  const iconPath = app.isPackaged
    ? path.join(process.resourcesPath, "BOUNTY-LAUNCHER.ico")
    : path.join(app.getAppPath(), "assets", "BOUNTY-LAUNCHER.ico");
  mainWindow = new BrowserWindow({
    width: 1480,
    height: 940,
    minWidth: 1120,
    minHeight: 720,
    backgroundColor: "#090a0c",
    frame: false,
    show: false,
    icon: existsSync(iconPath) ? iconPath : undefined,
    webPreferences: {
      preload: path.join(__dirname, "preload.cjs"),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
    },
  });
  mainWindow.setMenuBarVisibility(false);
  mainWindow.once("ready-to-show", () => mainWindow.show());
  if (!app.isPackaged) {
    mainWindow.loadURL("http://127.0.0.1:4173");
    mainWindow.webContents.openDevTools({ mode: "detach" });
  } else {
    mainWindow.loadFile(path.join(__dirname, "index.html"));
  }
  mainWindow.on("closed", () => { mainWindow = null; });
}

ipcMain.handle("app:bootstrap", () => getBootstrap());
ipcMain.handle("app:versions", async () => {
  cachedVersions = await loadMinecraftVersionManifest({ force: true });
  return {
    latest: cachedVersions.latest?.release || "",
    versions: cachedVersions.versions.map((item) => ({
      id: item.id, type: item.type, releaseTime: item.releaseTime,
    })),
  };
});
ipcMain.handle("settings:save", async (_event, value) => {
  const settings = await saveSettings(value || {});
  if (value?.overlayHotkey !== undefined || value?.nickname !== undefined) await syncBountyOverlayConfigs(settings);
  return settings;
});
ipcMain.handle("settings:curseforge-key", async (_event, value) => saveCurseForgeApiKey(value));
ipcMain.handle("settings:open-folder", async () => {
  const settings = await getSettings();
  await fs.mkdir(settings.instancesRoot, { recursive: true });
  return shell.openPath(settings.instancesRoot);
});
ipcMain.handle("instances:create", async (_event, options) => {
  const settings = await getSettings();
  const instances = await readInstances();
  const name = String(options?.name || "Новая сборка").trim().slice(0, 40) || "Новая сборка";
  const base = slugify(name);
  let id = base;
  let index = 2;
  while (instances.some((item) => item.id === id)) id = base + "-" + index++;
  const selectedVersion = String(options?.mcVersion || "").trim();
  if (!selectedVersion) throw new Error("Сначала выбери конкретную версию Minecraft в каталоге.");
  const versionManifest = await loadMinecraftVersionManifest();
  if (!versionManifest.versions.some((item) => item.id === selectedVersion)) throw new Error("Выбранная версия отсутствует в официальном каталоге Minecraft.");
  const instance = {
    id,
    name,
    path: path.join(settings.instancesRoot, id),
    mcVersion: selectedVersion,
    loader: options?.loader === "fabric" ? "fabric" : "vanilla",
    loaderVersion: options?.loaderVersion || "latest",
    installedVersion: "",
    createdAt: new Date().toISOString(),
  };
  await fs.mkdir(instance.path, { recursive: true });
  instances.push(instance);
  await writeInstances(instances);
  await saveSettings({ selectedInstanceId: instance.id });
  return instance;
});
ipcMain.handle("instances:rename", async (_event, { instanceId, name }) => {
  const instances = await readInstances();
  const index = instances.findIndex((item) => item.id === instanceId);
  if (index < 0) throw new Error("Сборка не найдена.");
  instances[index].name = String(name || "").trim().slice(0, 40) || instances[index].name;
  await writeInstances(instances);
  return instances[index];
});
ipcMain.handle("instances:delete", async (_event, instanceId) => {
  const instances = await readInstances();
  const target = instances.find((item) => item.id === instanceId);
  if (!target) return false;
  await fs.rm(target.path, { recursive: true, force: true });
  await writeInstances(instances.filter((item) => item.id !== instanceId));
  const settings = await getSettings();
  if (settings.selectedInstanceId === instanceId) await saveSettings({ selectedInstanceId: "" });
  return true;
});
ipcMain.handle("instances:select", async (_event, instanceId) => {
  await saveSettings({ selectedInstanceId: instanceId });
  return instanceId;
});
ipcMain.handle("task:install-instance", async (_event, args) => {
  const operation = (signal, id) => installInstance(args.instanceId, args.minecraftVersion, args.loader || "vanilla", args.loaderVersion || "latest", signal, id);
  const taskId = createBackgroundTask("Установка Minecraft", operation, true);
  return { taskId };
});
ipcMain.handle("task:launch-instance", async (_event, instanceId) => {
  const taskId = createBackgroundTask("Запуск Minecraft", async (signal, id) =>
    launchInstance(instanceId, signal, id)
  );
  return { taskId };
});
ipcMain.handle("task:install-project", async (_event, args) => {
  const operation = (signal, id) => installCatalogProject(
    args.projectId,
    args.projectType || "mod",
    args.instanceId,
    args.source || "modrinth",
    signal,
    id,
  );
  const taskId = createBackgroundTask("Установка файла", operation, true);
  return { taskId };
});
ipcMain.handle("task:resume", async (_event, taskId) => {
  const retry = retryTasks.get(taskId);
  if (!retry) throw new Error("Для этой задачи уже нет данных продолжения. Запусти установку повторно.");
  retryTasks.delete(taskId);
  const nextTaskId = createBackgroundTask(retry.title, retry.operation, true);
  if (mainWindow && !mainWindow.isDestroyed()) {
    mainWindow.webContents.send("task:update", { id: taskId, status: "resuming", canResume: false, detail: "Продолжаем загрузку…" });
  }
  return { taskId: nextTaskId };
});
ipcMain.handle("task:cancel", async (_event, taskId) => {
  const task = activeTasks.get(taskId);
  if (!task) return false;
  task.controller.abort();
  publishTask(taskId, { status: "cancelling", detail: "Отменяем…" });
  return true;
});
ipcMain.handle("mods:search", async (_event, args) => searchProjects(args || {}));
ipcMain.handle("skin:choose", async () => chooseSkin());
ipcMain.handle("skin:get", async () => getSkinData());
ipcMain.handle("skin:save", async (_event, dataUrl) => saveSkinTexture(dataUrl));
ipcMain.handle("skin:export-preview", async (_event, dataUrl) => exportSkinPreview(dataUrl));
ipcMain.handle("license:show", async () => {
  const noticePath = path.join(__dirname, "licenses", "THIRD-PARTY-NOTICES.md");
  if (existsSync(noticePath)) return fs.readFile(noticePath, "utf8");
  return "Сторонние компоненты и условия их лицензий перечислены в файле THIRD-PARTY-NOTICES.md в исходном коде приложения.";
});
ipcMain.handle("app:open-release", async () => {
  await shell.openExternal("https://github.com/black1011f-bot/BOUNTY-LAUNCHER/releases");
  return true;
});
ipcMain.handle("app:open-curseforge-console", async () => {
  await shell.openExternal("https://support.curseforge.com/support/solutions/articles/9000208346-about-the-curseforge-api-and-how-to-apply-for-a-key");
  return true;
});
ipcMain.handle("window:minimize", () => mainWindow?.minimize());
ipcMain.handle("window:toggle-maximize", () => {
  if (!mainWindow) return false;
  if (mainWindow.isMaximized()) mainWindow.unmaximize();
  else mainWindow.maximize();
  return mainWindow.isMaximized();
});
ipcMain.handle("window:close", () => mainWindow?.close());

app.whenReady().then(async () => {
  await ensureUserFolders();
  app.setName(APP_NAME);
  createWindow();
  app.on("activate", () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});
app.on("window-all-closed", () => {
  if (process.platform !== "darwin") app.quit();
});
