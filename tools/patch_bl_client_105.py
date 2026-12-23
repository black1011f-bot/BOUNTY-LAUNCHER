#!/usr/bin/env python3
"""BOUNTY CLIENT 1.0.4: public CurseForge metadata mirror fallback."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = "src/main/java/com/israadev/nuxlauncher"

def read(rel: str) -> str:
    path = APP / rel
    if not path.is_file():
        raise SystemExit("1.0.4 required source is missing: " + rel)
    return path.read_text(encoding="utf-8")

def write(rel: str, value: str) -> None:
    path = APP / rel
    path.write_text(value, encoding="utf-8")

def once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count == 0 and new in source:
        return source
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one anchor, found {count}")
    return source.replace(old, new, 1)

rel = JAVA + "/core/mods/CurseForgeApi.kt"
src = read(rel)
src = once(src,
'''    private const val BASE = "https://api.curseforge.com/v1"''',
'''    private const val OFFICIAL_BASE = "https://api.curseforge.com/v1"
    // Read-only community mirror. It exposes the same CurseForge API shape without embedding
    // somebody else's API key. An official user/build key always takes precedence.
    private const val PUBLIC_PROXY_BASE = "https://api.curse.tools/v1"

    private fun baseUrl(): String = if (apiKey().isNotEmpty()) OFFICIAL_BASE else PUBLIC_PROXY_BASE

    fun isUsingPublicMirror(): Boolean = apiKey().isEmpty()''',
"select official API or public mirror")

src = once(src,
'''    fun isConfigured(): Boolean = apiKey().isNotEmpty()''',
'''    // Catalog metadata remains usable without a personal key through the read-only mirror.
    // Actual CurseForge CDN downloads may still require an official key.
    fun isConfigured(): Boolean = true''',
"allow catalog without personal API key")

src = once(src,
'''    private fun authed(url: String): Request.Builder {
        val key = apiKey()
        if (key.isEmpty()) throw KeyException("Kunci API CurseForge belum diisi.")
        return Request.Builder()
            .url(url)
            .header("Accept", "application/json")
            .header("x-api-key", key)
            .header("User-Agent", NuxModManager.USER_AGENT)
    }''',
'''    private fun authed(url: String): Request.Builder {
        val key = apiKey()
        val builder = Request.Builder()
            .url(url)
            .header("Accept", "application/json")
            .header("User-Agent", NuxModManager.USER_AGENT)
        // Never send a user key to the community mirror. The mirror receives metadata requests only.
        if (key.isNotEmpty() && url.startsWith(OFFICIAL_BASE)) {
            builder.header("x-api-key", key)
        }
        return builder
    }''',
"optional auth header for public mirror")

replacements = [
('val url = BASE + "/mods/search" + query(', 'val url = baseUrl() + "/mods/search" + query(', "search endpoint"),
('authed("$BASE/mods/$id")', 'authed("${baseUrl()}/mods/$id")', "project details endpoint"),
('val url = "$BASE/mods/$id/files" + query(', 'val url = "${baseUrl()}/mods/$id/files" + query(', "compatible versions endpoint"),
('authed("$BASE/mods/files")', 'authed("${baseUrl()}/mods/files")', "bulk files endpoint"),
('authed("$BASE/mods")', 'authed("${baseUrl()}/mods")', "bulk projects endpoint"),
]
for old,new,label in replacements:
    src=once(src,old,new,label)

src = once(src,
'''        401, 403 -> KeyException("Kunci API CurseForge ditolak (kode $code). Periksa kuncinya lalu isi ulang.")''',
'''        401, 403 -> KeyException("CurseForge menolak запрос (код $code). Для загрузки файлов может понадобиться личный API-ключ CurseForge.")''',
"actionable auth error")
if "BASE +" in src or '"$BASE' in src:
    raise SystemExit("1.0.4 left an unresolved CurseForge BASE reference")
write(rel,src)
print("BOUNTY CLIENT 1.0.4: CurseForge catalog uses the public read-only API mirror when no official key is configured; personal official key is used only with api.curseforge.com. Direct CDN downloads may still require a personal key.")

# Downloads from CurseForge's CDN have required API-key authentication since July 2026.
# Send a personal key only to forgecdn.net, never to the public metadata mirror.
manager_rel = JAVA + "/core/mods/NuxModManager.kt"
manager = read(manager_rel)
manager = once(manager,
'''        val request = Request.Builder()
            .url(url.trim())
            .header("User-Agent", USER_AGENT)
            .build()''',
'''        val requestBuilder = Request.Builder()
            .url(url.trim())
            .header("User-Agent", USER_AGENT)
        if (url.contains("forgecdn.net", ignoreCase = true)) {
            val cfKey = CurseForgeApi.apiKey()
            if (cfKey.isNotEmpty()) requestBuilder.header("x-api-key", cfKey)
        }
        val request = requestBuilder.build()''',
"authenticate CurseForge CDN downloads with user key")

manager = once(manager,
'''                if (!response.isSuccessful) {
                    throw Exception("Gagal mengunduh file: HTTP ${response.code}")
                }''',
'''                if (!response.isSuccessful) {
                    if ((response.code == 401 || response.code == 403) &&
                        url.contains("forgecdn.net", ignoreCase = true) &&
                        CurseForgeApi.apiKey().isBlank()
                    ) {
                        throw CurseForgeApi.KeyException(
                            "Каталог CurseForge доступен через публичное зеркало, но для скачивания этого файла нужен личный API-ключ CurseForge."
                        )
                    }
                    throw Exception("Gagal mengunduh file: HTTP ${response.code}")
                }''',
"explain official key requirement on CDN denial")
write(manager_rel, manager)
print("BOUNTY CLIENT 1.0.4: public metadata fallback plus optional personal API-key authentication for official CurseForge CDN downloads.")
