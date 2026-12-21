import { app, BrowserWindow, ipcMain, dialog, shell, globalShortcut, screen } from "electron";
import path from "node:path";
import fs from "node:fs/promises";
import { existsSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { randomUUID, createHash } from "node:crypto";
import { createReadStream, createWriteStream } from "node:fs";
import os from "node:os";
import { Readable, Transform } from "node:stream";
import { pipeline } from "node:stream/promises";
import { Agent } from "undici";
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

const APP_NAME = "BOUNTY LAUNCHER";
const BOUNTY_CLIENT_MC_VERSION = "26.4.1";
const BOUNTY_CLIENT_MODRINTH_ID = "P7dR8mSH";
app.setName(APP_NAME);
app.on("before-quit", () => {
  downloadAgent.destroy();
});
const USER_DATA = app.getPath("userData");
const SETTINGS_PATH = path.join(USER_DATA, "settings.json");
const INSTANCES_PATH = path.join(USER_DATA, "instances.json");
const INSTANCES_ROOT = path.join(USER_DATA, "instances");
const RUNTIMES_ROOT = path.join(USER_DATA, "runtimes");
const SKIN_PATH = path.join(USER_DATA, "selected-skin.png");
const modrinth = new ModrinthV2Client();
const activeTasks = new Map();
const retryTasks = new Map();
const downloadAgent = new Agent({
  connections: 8,
  connect: {
    timeout: 30000,
    autoSelectFamily: true,
  },
});
let mainWindow;
let overlayWindow = null;
let minecraftChild = null;
let registeredOverlayHotkey = "";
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
  overlayIntroSeen: false,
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
  let overlayHotkeyRegistered = true;
  if (next?.overlayHotkey !== undefined) {
    overlayHotkeyRegistered = registerOverlayHotkey(updated.overlayHotkey);
    if (overlayHotkeyRegistered) updated.overlayHotkey = registeredOverlayHotkey;
    else updated.overlayHotkey = current.overlayHotkey || "F8";
  }
  await fs.writeFile(SETTINGS_PATH, JSON.stringify(updated, null, 2));
  return { ...updated, overlayHotkeyRegistered };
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

async function installBaseMinecraft(instance, minecraftVersion, signal, taskId, loader) {
  signal.throwIfAborted();
  const manifest = cachedVersions || await getVersionList({ signal });
  cachedVersions = manifest;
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
        agent: { dispatcher: downloadAgent },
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

  const bountyClient = loader === "bounty";
  const requiresFabric = loader === "fabric" || bountyClient;
  if (bountyClient && minecraftVersion !== BOUNTY_CLIENT_MC_VERSION) {
    throw new Error("BOUNTY Client сейчас поддерживает Minecraft " + BOUNTY_CLIENT_MC_VERSION + ". Для другой версии выбери Vanilla или Fabric.");
  }

  await fs.mkdir(instance.path, { recursive: true });
  let resolved = await installBaseMinecraft(instance, minecraftVersion, signal, taskId, requiresFabric ? "fabric" : "vanilla");
  let installedVersion = minecraftVersion;
  let resolvedLoaderVersion = loaderVersion || "";

  if (requiresFabric) {
    signal.throwIfAborted();
    if (!resolvedLoaderVersion || resolvedLoaderVersion === "latest") {
      updateTask(taskId, 37, "Получаем совместимые версии Fabric");
      const loaders = await getLoaderArtifactListFor(minecraftVersion, { signal });
      const selectedLoader = loaders.find((item) => item?.loader?.stable && item?.loader?.version) ||
        loaders.find((item) => item?.loader?.version);
      resolvedLoaderVersion = selectedLoader?.loader?.version || "";
      if (!resolvedLoaderVersion) throw new Error("Для этой версии Minecraft не найден Fabric.");
    }
    updateTask(taskId, 42, "Устанавливаем Fabric");
    installedVersion = await installFabric({
      minecraftVersion,
      version: resolvedLoaderVersion,
      minecraft: instance.path,
      signal,
    });
    resolved = await Version.parse(instance.path, installedVersion);
  } else if (loader !== "vanilla") {
    throw new Error("В этой сборке пока доступны Vanilla, Fabric и BOUNTY Client.");
  }

  if (requiresFabric) {
    const dependencyTask = installDependenciesTask(resolved, {
      signal,
      agent: { dispatcher: downloadAgent },
    });
    resolved = await runInstallTaskWithProgress(
      dependencyTask,
      taskId,
      "Зависимости Fabric",
      signal,
    );
  }

  if (bountyClient) {
    await installBountyClientFiles(instance, minecraftVersion, signal, taskId);
  }

  signal.throwIfAborted();
  const latestInstances = await readInstances();
  const index = latestInstances.findIndex((item) => item.id === instanceId);
  if (index >= 0) {
    latestInstances[index] = {
      ...latestInstances[index],
      mcVersion: minecraftVersion,
      loader: loader || "vanilla",
      loaderVersion: requiresFabric ? resolvedLoaderVersion : "",
      installedVersion,
      installedAt: new Date().toISOString(),
    };
    await writeInstances(latestInstances);
  }
  updateTask(taskId, 98, "Завершаем установку");
  return { instanceId, installedVersion };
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
    const result = spawnSync(javaPath, ["-version"], {
      encoding: "utf8",
      windowsHide: true,
      timeout: 5000,
    });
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
        } catch (error) {
          if (!signal.aborted) await fs.rm(temporary, { force: true }).catch(() => undefined);
          throw error;
        }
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
  const major = Number(resolved.javaVersion?.majorVersion || 21);
  const settings = await getSettings();
  const destination = path.join(RUNTIMES_ROOT, "java-" + major);
  if (settings.javaPath && existsSync(settings.javaPath)) {
    const configured = path.resolve(settings.javaPath).toLowerCase();
    const managedRoot = path.resolve(RUNTIMES_ROOT).toLowerCase() + path.sep.toLowerCase();
    const expectedRoot = path.resolve(destination).toLowerCase() + path.sep.toLowerCase();
    // A user-selected Java path is respected. An automatically downloaded
    // runtime is reused only for the major version it was installed for.
    if (!configured.startsWith(managedRoot) || configured.startsWith(expectedRoot)) {
      return settings.javaPath;
    }
  }

  const systemJava = findSystemJava();
  if (systemJava && getJavaMajor(systemJava) === major) {
    await saveSettings({ javaPath: systemJava, javaMajor: major });
    return systemJava;
  }
  const runtimeTarget = major <= 8
    ? "jre-legacy"
    : major <= 16
      ? "java-runtime-alpha"
      : major <= 17
        ? "java-runtime-beta"
        : major <= 21
          ? "java-runtime-delta"
          : "java-runtime-gamma";
  const exeCandidates = [
    path.join(destination, "bin", "javaw.exe"),
    path.join(destination, "bin", "java.exe"),
  ];
  const existing = exeCandidates.find((candidate) => existsSync(candidate));
  if (existing) {
    await saveSettings({ javaPath: existing, javaMajor: major });
    return existing;
  }

  updateTask(taskId, 78, "Java " + major + " не найдена. Загружаем подходящую Java");
  const runtimeManifest = await fetchJavaRuntimeManifest({
    target: runtimeTarget,
    signal,
  });
  await installRuntimeManifest(runtimeManifest, destination, signal, taskId, major);

  const relativeExecutable = Object.entries(runtimeManifest.files || {}).find(([file, info]) =>
    info?.type === "file" && /(^|\/)bin\/javaw?\.exe$/i.test(file)
  )?.[0];
  if (!relativeExecutable) {
    throw new Error("В манифесте Java не найден исполняемый файл.");
  }
  const executable = path.join(destination, relativeExecutable.split("/").join(path.sep));
  if (!existsSync(executable)) {
    throw new Error("Java установилась, но исполняемый файл не найден.");
  }
  await saveSettings({ javaPath: executable, javaMajor: major });
  return executable;
}

function safeProjectFolder(projectType) {
  if (projectType === "resourcepack") return "resourcepacks";
  if (projectType === "shader") return "shaderpacks";
  return "mods";
}

async function searchProjects({ query = "", projectType = "mod", instanceId = "" }) {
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
  }));
}

async function downloadWithProgress(url, destination, signal, taskId, label, silent = false) {
  await fs.mkdir(path.dirname(destination), { recursive: true });
  let existing = 0;
  try {
    existing = (await fs.stat(destination)).size;
  } catch {
    existing = 0;
  }

  const request = (offset) => fetch(url, {
    signal,
    headers: offset > 0 ? { Range: "bytes=" + offset + "-" } : {},
  });
  let response = await request(existing);
  if (response.status === 416 && existing > 0) {
    await fs.rm(destination, { force: true });
    existing = 0;
    response = await request(0);
  }
  if (!response.ok || !response.body) throw new Error("Не удалось скачать файл (" + response.status + ").");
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

async function installBountyClientFiles(instance, minecraftVersion, signal, taskId) {
  if (minecraftVersion !== BOUNTY_CLIENT_MC_VERSION) {
    throw new Error("BOUNTY Client сейчас подготовлен для Minecraft " + BOUNTY_CLIENT_MC_VERSION + ". Выбери эту версию или создай профиль Vanilla.");
  }

  updateTask(taskId, 86, "Устанавливаем BOUNTY Client");
  const bundledJar = app.isPackaged
    ? path.join(process.resourcesPath, "BOUNTY-CLIENT", "Wurst-Client.jar")
    : path.join(app.getAppPath(), "client", "Wurst-Client.jar");
  const jarStat = await fs.stat(bundledJar).catch(() => null);
  if (!jarStat?.isFile() || jarStat.size < 100000) {
    throw new Error("В установщике отсутствует встроенный BOUNTY Client. Переустанови актуальную версию лаунчера.");
  }

  const modsFolder = path.join(instance.path, "mods");
  await fs.mkdir(modsFolder, { recursive: true });
  const bundledTarget = path.join(modsFolder, "BOUNTY-Client.jar");
  await fs.copyFile(bundledJar, bundledTarget);

  signal.throwIfAborted();
  updateTask(taskId, 89, "Подбираем Fabric API");
  const versions = await modrinth.getProjectVersions(BOUNTY_CLIENT_MODRINTH_ID, {
    loaders: ["fabric"],
    gameVersions: [minecraftVersion],
  }, signal);
  if (!versions.length) {
    throw new Error("Не найдена совместимая версия Fabric API для Minecraft " + minecraftVersion + ".");
  }

  const latest = versions[0];
  const file = (latest.files || []).find((item) => item.primary) || (latest.files || [])[0];
  if (!file?.url || !file?.filename) throw new Error("В версии Fabric API отсутствует файл.");
  const apiTarget = path.join(modsFolder, path.basename(file.filename));
  let validApi = false;
  try {
    const stat = await fs.stat(apiTarget);
    validApi = stat.isFile() && (!file.size || stat.size === file.size);
  } catch {
    validApi = false;
  }
  if (!validApi) {
    await downloadWithProgress(file.url, apiTarget, signal, taskId, "Устанавливаем Fabric API");
  }
  updateTask(taskId, 94, "BOUNTY Client готов к запуску");
  return { client: "Wurst 7.58 BOUNTY build", fabricApi: latest.version_number };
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

  const modrinthLoaders = instance.loader && instance.loader !== "vanilla"
    ? [instance.loader === "bounty" ? "fabric" : instance.loader]
    : undefined;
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
  const instance = instances.find((item) => item.id === instanceId);
  if (!instance) throw new Error("Игровой профиль не найден.");
  if (!instance.installedVersion) throw new Error("Minecraft ещё не установлен. Нажми «Скачать и играть».");

  signal.throwIfAborted();
  updateTask(taskId, 8, "Проверяем файлы Minecraft");
  const resolved = await Version.parse(instance.path, instance.installedVersion);
  const javaPath = await ensureJava(resolved, signal, taskId);
  signal.throwIfAborted();

  const settings = await getSettings();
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
    gameProfile: {
      id: offlineUuid(settings.nickname || "Player"),
      name: settings.nickname || "Player",
    },
    accessToken: "0",
    userType: "legacy",
    launcherName: "BOUNTY LAUNCHER",
    launcherBrand: "BOUNTY GAMING",
    minMemory,
    maxMemory,
    ...(resolution ? { resolution } : {}),
    extraExecOption: {
      detached: true,
      stdio: "ignore",
      windowsHide: false,
    },
  });
  minecraftChild = child;
  child.once("exit", () => {
    if (minecraftChild === child) minecraftChild = null;
    hideOverlayWindow();
  });
  child.on("error", (error) => {
    if (minecraftChild === child) minecraftChild = null;
    hideOverlayWindow();
    if (mainWindow && !mainWindow.isDestroyed()) {
      mainWindow.webContents.send("launcher:error", {
        message: error?.message || "Не удалось запустить Minecraft.",
      });
    }
  });
  child.unref();
  setTimeout(async () => {
    if (minecraftChild !== child || child.exitCode !== null) return;
    const latestSettings = await getSettings();
    if (instance.loader !== "bounty" && latestSettings.overlayIntroSeen !== true) showGameOverlay();
  }, 4200);
  return { instanceId, pid: child.pid || null };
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
  const cpuList = os.cpus() || [];
  const totalMb = Math.floor(os.totalmem() / 1048576);
  let gpuName = "Не удалось определить";
  try {
    const info = await app.getGPUInfo("complete");
    const devices = Array.isArray(info?.gpuDevice) ? info.gpuDevice : [];
    gpuName = devices.map((device) => device.deviceString || device.deviceName || device.vendorString).filter(Boolean).join(" / ") || gpuName;
  } catch {
    // GPU information is optional; the recommendation still uses CPU and RAM.
  }
  const softwareGpu = /basic render|microsoft basic|swiftshader|llvmpipe|software raster/i.test(gpuName);
  const low = totalMb < 6144 || cpuList.length <= 4 || softwareGpu;
  const medium = !low && (totalMb < 10240 || cpuList.length <= 6);
  return {
    cpu: cpuList[0]?.model || "Не удалось определить",
    logicalCores: cpuList.length,
    ramMb: totalMb,
    gpu: gpuName,
    tier: low ? "low" : medium ? "medium" : "high",
    recommendedMaxVersion: low ? "1.16.5" : medium ? "1.20.4" : "latest",
    recommendationNote: low
      ? "Слабый ПК: показываем стабильные релизы до 1.16.5 и низкие настройки."
      : medium
        ? "Средний ПК: рекомендуются стабильные релизы до 1.20.4."
        : "По CPU и ОЗУ доступны все стабильные релизы. Видеокарта может ограничивать производительность.",
  };
}

async function getBootstrap() {
  await ensureUserFolders();
  const settings = await getSettings();
  const instances = await readInstances();
  let versions = [];
  let latest = "";
  try {
    cachedVersions = await getVersionList();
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
  };
}


function hideGameOverlay() {
  if (overlayWindow && !overlayWindow.isDestroyed()) overlayWindow.hide();
}

function destroyGameOverlay() {
  if (!overlayWindow || overlayWindow.isDestroyed()) return;
  const current = overlayWindow;
  overlayWindow = null;
  current.destroy();
}

function ensureGameOverlay() {
  if (overlayWindow && !overlayWindow.isDestroyed()) return overlayWindow;
  overlayWindow = new BrowserWindow({
    width: 470,
    height: 560,
    minWidth: 470,
    minHeight: 560,
    maxWidth: 470,
    maxHeight: 560,
    frame: false,
    transparent: true,
    backgroundColor: "#00000000",
    resizable: false,
    movable: true,
    focusable: true,
    skipTaskbar: true,
    alwaysOnTop: true,
    hasShadow: false,
    fullscreenable: false,
    show: false,
    webPreferences: {
      preload: path.join(__dirname, "preload.cjs"),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
    },
  });
  overlayWindow.setMenuBarVisibility(false);
  overlayWindow.setAlwaysOnTop(true, "screen-saver");
  try { overlayWindow.setVisibleOnAllWorkspaces(true, { visibleOnFullScreen: true }); } catch { /* Optional on some desktops. */ }
  overlayWindow.on("closed", () => { overlayWindow = null; });
  overlayWindow.loadFile(path.join(__dirname, "index.html"), { query: { bountyOverlay: "1" } });
  return overlayWindow;
}

function getActiveMinecraftProcessId() {
  if (minecraftChild && !minecraftChild.killed && minecraftChild.exitCode === null && Number(minecraftChild.pid) > 0) {
    return Number(minecraftChild.pid);
  }
  if (process.platform !== "win32") return 0;
  const command = "$pattern = 'net\\.minecraft\\.client\\.main\\.Main|net\\.minecraft\\.launchwrapper\\.Launch|net\\.fabricmc\\.loader\\.impl\\.launch\\.knot\\.KnotClient|cpw\\.mods\\.bootstraplauncher\\.BootstrapLauncher|org\\.quiltmc\\.loader\\.impl\\.launch\\.knot\\.KnotClient'; " +
    "$p = Get-CimInstance Win32_Process -Filter \"Name='javaw.exe' OR Name='java.exe'\" | " +
    "Where-Object { $_.CommandLine -match $pattern } | Select-Object -First 1 -ExpandProperty ProcessId; " +
    "if ($p) { [Console]::Write($p) }";
  try {
    const result = spawnSync("powershell.exe", ["-NoProfile", "-NonInteractive", "-Command", command], {
      encoding: "utf8",
      windowsHide: true,
      timeout: 2500,
    });
    if (result.error || result.status !== 0) return 0;
    const pid = Number(String(result.stdout || "").trim());
    return Number.isSafeInteger(pid) && pid > 0 ? pid : 0;
  } catch {
    return 0;
  }
}

function showGameOverlay(activeMinecraftPid = 0) {
  if (!activeMinecraftPid && !getActiveMinecraftProcessId()) return false;
  const win = ensureGameOverlay();
  const point = screen.getCursorScreenPoint();
  const display = screen.getDisplayNearestPoint(point);
  const area = display.workArea;
  const bounds = win.getBounds();
  win.setBounds({
    x: Math.round(area.x + (area.width - bounds.width) / 2),
    y: Math.round(area.y + (area.height - bounds.height) / 2),
    width: bounds.width,
    height: bounds.height,
  });
  win.setAlwaysOnTop(true, "screen-saver");
  win.setIgnoreMouseEvents(false);
  win.show();
  win.focus();
  win.moveTop();
  return true;
}

function toggleGameOverlay() {
  const activeMinecraftPid = getActiveMinecraftProcessId();
  if (!activeMinecraftPid) return;
  if (overlayWindow && !overlayWindow.isDestroyed() && overlayWindow.isVisible()) hideGameOverlay();
  else showGameOverlay(activeMinecraftPid);
}

function normalizeOverlayHotkey(value) {
  const allowed = new Set(["F6", "F7", "F8", "F9", "F10", "F11", "F12", "Shift+F10"]);
  return allowed.has(String(value || "")) ? String(value) : "F8";
}

function registerOverlayHotkey(value) {
  if (!app.isReady()) return false;
  const preferred = normalizeOverlayHotkey(value);
  const candidates = [preferred, "F8", "F7", "F6", "F9", "F10", "F11", "F12", "Shift+F10"]
    .filter((item, index, list) => list.indexOf(item) === index);
  let selected = "";
  for (const accelerator of candidates) {
    if (registeredOverlayHotkey === accelerator && globalShortcut.isRegistered(accelerator)) {
      selected = accelerator;
      break;
    }
    if (globalShortcut.register(accelerator, toggleGameOverlay)) {
      selected = accelerator;
      break;
    }
  }
  if (!selected) return false;
  if (registeredOverlayHotkey && registeredOverlayHotkey !== selected) {
    globalShortcut.unregister(registeredOverlayHotkey);
  }
  registeredOverlayHotkey = selected;
  return true;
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
ipcMain.handle("overlay:bootstrap", async () => {
  const settings = await getSettings();
  return {
    nickname: settings.nickname || "Player",
    hotkey: registeredOverlayHotkey || normalizeOverlayHotkey(settings.overlayHotkey),
    intro: settings.overlayIntroSeen !== true,
    icon: "bounty.ico",
    skin: await getSkinData(),
  };
});
ipcMain.handle("overlay:hide", () => { hideGameOverlay(); return true; });
ipcMain.handle("overlay:setup-complete", async () => {
  await saveSettings({ overlayIntroSeen: true });
  hideGameOverlay();
  return true;
});
ipcMain.handle("overlay:set-hotkey", async (_event, value) => {
  const hotkey = normalizeOverlayHotkey(value);
  const settings = await saveSettings({ overlayHotkey: hotkey });
  return { hotkey: settings.overlayHotkey, registered: registeredOverlayHotkey === hotkey };
});
ipcMain.handle("app:versions", async () => {
  cachedVersions = await getVersionList();
  return {
    latest: cachedVersions.latest?.release || "",
    versions: cachedVersions.versions.map((item) => ({
      id: item.id, type: item.type, releaseTime: item.releaseTime,
    })),
  };
});
ipcMain.handle("settings:save", async (_event, value) => saveSettings(value || {}));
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
  const instance = {
    id,
    name,
    path: path.join(settings.instancesRoot, id),
    mcVersion: options?.mcVersion || cachedVersions?.latest?.release || "1.21.11",
    loader: options?.loader === "bounty" ? "bounty" : options?.loader === "fabric" ? "fabric" : "vanilla",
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
  const operation = (signal, id) => installModrinthProject(args.projectId, args.projectType || "mod", args.instanceId, signal, id);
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
  const settings = await getSettings();
  const overlayHotkeyReady = registerOverlayHotkey(settings.overlayHotkey || "F8");
  if (overlayHotkeyReady && settings.overlayHotkey !== registeredOverlayHotkey) {
    await saveSettings({ overlayHotkey: registeredOverlayHotkey });
  }
  app.on("activate", () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});
app.on("will-quit", () => { globalShortcut.unregisterAll(); });
app.on("window-all-closed", () => {
  if (process.platform !== "darwin") app.quit();
});
