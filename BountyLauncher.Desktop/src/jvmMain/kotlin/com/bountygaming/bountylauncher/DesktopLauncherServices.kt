package com.bountygaming.bountylauncher

import com.google.gson.Gson
import com.google.gson.JsonObject
import com.google.gson.JsonParser
import com.google.gson.reflect.TypeToken
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.io.File
import java.net.HttpURLConnection
import java.net.URI
import java.util.UUID

/**
 * JVM implementation of the platform services used by the Compose desktop UI.
 * Data is stored outside the installation directory so an application update
 * does not remove profiles.
 */
class DesktopLauncherServices(
    private val dataDirectory: File = defaultDataDirectory()
) : LauncherServices {
    private val gson = Gson()
    private val profileFile = File(dataDirectory, "profiles.json")
    private val manifestUrl = "https://piston-meta.mojang.com/mc/game/version_manifest_v2.json"

    override suspend fun loadProfiles(): List<LauncherProfile> = withContext(Dispatchers.IO) {
        dataDirectory.mkdirs()
        if (!profileFile.isFile) return@withContext emptyList()
        runCatching {
            val type = object : TypeToken<List<LauncherProfile>>() {}.type
            gson.fromJson<List<LauncherProfile>>(profileFile.readText(Charsets.UTF_8), type).orEmpty()
        }.getOrElse { emptyList() }
    }

    override suspend fun fetchVersionCatalog(): List<MojangVersion> = withContext(Dispatchers.IO) {
        val connection = URI(manifestUrl).toURL().openConnection() as HttpURLConnection
        try {
            connection.connectTimeout = 12_000
            connection.readTimeout = 20_000
            connection.setRequestProperty("User-Agent", "BountyLauncher/1.0.53 (Windows)")
            connection.setRequestProperty("Accept", "application/json")
            val status = connection.responseCode
            if (status !in 200..299) error("Каталог Minecraft ответил HTTP $status")
            val root = JsonParser.parseString(connection.inputStream.bufferedReader(Charsets.UTF_8).use { it.readText() }).asJsonObject
            root.getAsJsonArray("versions").mapNotNull { item ->
                val value = item.asJsonObject
                val id = value.getStringOrNull("id") ?: return@mapNotNull null
                val type = value.getStringOrNull("type") ?: return@mapNotNull null
                val url = value.getStringOrNull("url") ?: return@mapNotNull null
                MojangVersion(
                    id = id,
                    type = type,
                    releaseTime = value.getStringOrNull("releaseTime").orEmpty(),
                    url = url,
                    sha1 = value.getStringOrNull("sha1").orEmpty()
                )
            }
        } finally {
            connection.disconnect()
        }
    }

    override suspend fun createProfile(name: String, versionId: String): LauncherProfile = withContext(Dispatchers.IO) {
        val cleanName = name.trim()
        require(cleanName.length in 2..32) { "Название профиля должно содержать от 2 до 32 символов." }
        require(versionId.isNotBlank()) { "Сначала выберите версию Minecraft." }
        val current = loadProfiles()
        require(current.none { it.name.equals(cleanName, ignoreCase = true) }) { "Профиль с таким названием уже существует." }
        val created = LauncherProfile(
            id = UUID.randomUUID().toString(),
            name = cleanName,
            versionId = versionId,
            createdAt = System.currentTimeMillis()
        )
        saveProfiles(current + created)
        created
    }

    override suspend fun renameProfile(profileId: String, newName: String): List<LauncherProfile> = withContext(Dispatchers.IO) {
        val cleanName = newName.trim()
        require(cleanName.length in 2..32) { "Название профиля должно содержать от 2 до 32 символов." }
        val current = loadProfiles()
        require(current.none { it.id != profileId && it.name.equals(cleanName, ignoreCase = true) }) {
            "Профиль с таким названием уже существует."
        }
        val updated = current.map { if (it.id == profileId) it.copy(name = cleanName) else it }
        require(updated.any { it.id == profileId }) { "Профиль больше не существует." }
        saveProfiles(updated)
        updated
    }

    override suspend fun deleteProfile(profileId: String): List<LauncherProfile> = withContext(Dispatchers.IO) {
        val current = loadProfiles()
        val updated = current.filterNot { it.id == profileId }
        saveProfiles(updated)
        updated
    }

    private fun saveProfiles(profiles: List<LauncherProfile>) {
        dataDirectory.mkdirs()
        val temporary = File(dataDirectory, "profiles.json.tmp")
        temporary.writeText(gson.toJson(profiles), Charsets.UTF_8)
        try {
            java.nio.file.Files.move(
                temporary.toPath(),
                profileFile.toPath(),
                java.nio.file.StandardCopyOption.REPLACE_EXISTING,
                java.nio.file.StandardCopyOption.ATOMIC_MOVE
            )
        } catch (_: Exception) {
            java.nio.file.Files.move(
                temporary.toPath(),
                profileFile.toPath(),
                java.nio.file.StandardCopyOption.REPLACE_EXISTING
            )
        }
    }

    companion object {
        private fun defaultDataDirectory(): File {
            val localAppData = System.getenv("LOCALAPPDATA")
                ?.takeIf { it.isNotBlank() }
                ?.let(::File)
                ?: File(System.getProperty("user.home"), "AppData/Local")
            return File(localAppData, "Bounty Launcher")
        }
    }
}

private fun JsonObject.getStringOrNull(key: String): String? =
    get(key)?.takeIf { !it.isJsonNull }?.asString
