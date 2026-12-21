export const CURSEFORGE_GAME_ID = 432;

export const CURSEFORGE_CLASS_IDS = Object.freeze({
  mod: 6,
  modpack: 4471,
  resourcepack: 12,
  shader: 6552,
});

export const CURSEFORGE_LOADER_TYPES = Object.freeze({
  forge: 1,
  fabric: 4,
  quilt: 5,
  neoforge: 6,
});

export function getCurseForgeClassId(projectType) {
  return CURSEFORGE_CLASS_IDS[projectType] || CURSEFORGE_CLASS_IDS.mod;
}

export function getCurseForgeLoaderType(loader) {
  const normalized = String(loader || "").toLowerCase();
  return CURSEFORGE_LOADER_TYPES[normalized] || undefined;
}

export function buildCurseForgeSearchUrl({
  query = "",
  projectType = "mod",
  gameVersion = "",
  modLoaderType,
  index = 0,
  pageSize = 30,
} = {}) {
  const url = new URL("https://api.curseforge.com/v1/mods/search");
  url.searchParams.set("gameId", String(CURSEFORGE_GAME_ID));
  url.searchParams.set("classId", String(getCurseForgeClassId(projectType)));
  url.searchParams.set("sortField", "2");
  url.searchParams.set("sortOrder", "desc");
  url.searchParams.set("index", String(Math.max(0, Number(index) || 0)));
  url.searchParams.set("pageSize", String(Math.min(50, Math.max(1, Number(pageSize) || 30))));
  if (query.trim()) url.searchParams.set("searchFilter", query.trim().slice(0, 100));
  if (gameVersion) url.searchParams.set("gameVersion", String(gameVersion));
  if (Number.isFinite(Number(modLoaderType)) && Number(modLoaderType) > 0) {
    url.searchParams.set("modLoaderType", String(Number(modLoaderType)));
  }
  return url.toString();
}

export function buildCurseForgeFileListUrl(modId, { gameVersion = "", modLoaderType, index = 0, pageSize = 50 } = {}) {
  const id = Number(modId);
  if (!Number.isSafeInteger(id) || id <= 0) throw new TypeError("CurseForge mod ID must be a positive integer.");
  const url = new URL("https://api.curseforge.com/v1/mods/" + id + "/files");
  url.searchParams.set("index", String(Math.max(0, Number(index) || 0)));
  url.searchParams.set("pageSize", String(Math.min(50, Math.max(1, Number(pageSize) || 50))));
  if (gameVersion) url.searchParams.set("gameVersion", String(gameVersion));
  if (Number.isFinite(Number(modLoaderType)) && Number(modLoaderType) > 0) {
    url.searchParams.set("modLoaderType", String(Number(modLoaderType)));
  }
  return url.toString();
}

export function mapCurseForgeSearchResult(item, projectType) {
  if (!item || !Number.isSafeInteger(Number(item.id)) || Number(item.id) <= 0) return null;
  const slug = String(item.slug || item.name || item.id);
  const pageUrl = item.links?.websiteUrl || "https://www.curseforge.com/minecraft/" +
    (projectType === "modpack" ? "modpacks" : projectType === "resourcepack" ? "texture-packs" : projectType === "shader" ? "shaders" : "mc-mods") +
    "/" + encodeURIComponent(slug);
  return {
    id: String(item.id),
    curseForgeModId: Number(item.id),
    slug,
    title: String(item.name || "Без названия"),
    description: String(item.summary || ""),
    icon: item.logo?.url || "",
    author: item.authors?.[0]?.name || "CurseForge",
    downloads: Math.max(0, Number(item.downloadCount) || 0),
    categories: Array.isArray(item.categories) ? item.categories.map(category => category?.name).filter(Boolean) : [],
    projectType,
    pageUrl,
    source: "curseforge",
  };
}

export function getCurseForgeDownloadHeaders(downloadUrl, apiKey) {
  try {
    const url = new URL(downloadUrl);
    const host = url.hostname.toLowerCase();
    if (url.protocol === "https:" && (host === "forgecdn.net" || host.endsWith(".forgecdn.net")) && apiKey) {
      return { "x-api-key": String(apiKey) };
    }
  } catch {}
  return {};
}
