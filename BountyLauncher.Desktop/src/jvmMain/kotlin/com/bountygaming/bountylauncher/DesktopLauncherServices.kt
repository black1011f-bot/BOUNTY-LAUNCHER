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
    private val dataDirectory: File = defaultDataDirectory(),
    private val paths: DesktopPaths = DesktopPaths(dataDirectory)
) : LauncherServices {
    private val gson = Gson()
    private val installer = DesktopMinecraftInstaller(paths)
    private val runtimeManager = DesktopJavaRuntimeManager(paths)
    private val gameLauncher = DesktopGameLauncher(paths, installer, runtimeManager)
    private val overlayController = DesktopOverlayController(paths)
    private val profileFile = File(dataDirectory, "profiles.json")
    private val playerNameFile = File(dataDirectory, "offline-player.txt")
    private val accountStore = DesktopAccountStore(paths)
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

    override suspend fun isProfileInstalled(profileId: String, versionId: String): Boolean =
        withContext(Dispatchers.IO) {
            installer.isInstalled(profileId, versionId)
        }

    override suspend fun installProfile(
        profileId: String,
        versionId: String,
        onProgress: (Float, String) -> Unit
    ) {
        installer.install(versionId, profileId) { progress ->
            onProgress(progress.fraction * 0.94f, progress.message)
        }
        val gameDirectory = File(paths.profileDirectory(profileId), "minecraft")
        val graphics = BLGraphicsPrefs.load()
        if (!BLGraphicsPrefs.writeOptions(gameDirectory, graphics)) {
            throw IllegalStateException("Minecraft установлен, но не удалось записать графические настройки в options.txt.")
        }
        if (!BLSoundPrefs.writeOptions(gameDirectory, BLSoundPrefs.load())) {
            throw IllegalStateException("Minecraft установлен, но не удалось записать настройки звука в options.txt.")
        }
        onProgress(1f, "Профиль Minecraft готов.")
    }

    override suspend fun launchProfile(
        profileId: String,
        versionId: String,
        playerName: String,
        onProgress: (Float, String) -> Unit
    ): String {
        val profile = loadProfiles().firstOrNull { it.id == profileId }
            ?: throw IllegalStateException("Профиль больше не существует.")
        require(profile.versionId == versionId) { "Версия профиля изменилась. Обновите список профилей." }

        val installed = installer.loadInstalledVersion(profile.id, profile.versionId)
            ?: installer.install(profile.versionId, profile.id) { progress ->
                onProgress(progress.fraction * 0.72f, progress.message)
            }

        val selectedId = accountStore.loadSelectedAccountId()
        val storedAccount = accountStore.loadAccounts().firstOrNull { it.id == selectedId }
        val player = when {
            storedAccount == null -> DesktopPlayer.offline(playerName)
            storedAccount.safeAccountType == "microsoft" -> {
                val current = if (MicrosoftAuthService.needsRefresh(storedAccount)) {
                    val refreshed = MicrosoftAuthService.refreshMicrosoftAccount(storedAccount).getOrElse { throw it }
                    accountStore.addOrUpdate(refreshed)
                    refreshed
                } else storedAccount
                require(current.safeAccessToken != "0") {
                    "Сессия Microsoft не содержит токен Minecraft. Войди в аккаунт заново."
                }
                DesktopPlayer(
                    username = current.username,
                    uuid = current.uuid.replace("-", ""),
                    accessToken = current.safeAccessToken,
                    userType = "msa",
                    xuid = current.xuid
                )
            }
            else -> DesktopPlayer.offline(storedAccount.username)
        }

        val launched = gameLauncher.launchInstalled(profile, player, installed) { progress ->
            onProgress(0.72f + progress.fraction * 0.28f, progress.message)
        }
        overlayController.startForGame(launched.process.pid())
        val gameDirectory = File(paths.profileDirectory(profile.id), "minecraft")
        launched.process.onExit().thenRun {
            runCatching { BLGraphicsPrefs.readOptions(gameDirectory) }
        }
        val updated = loadProfiles().map {
            if (it.id == profileId) it.copy(lastPlayedAt = System.currentTimeMillis()) else it
        }
        saveProfiles(updated)
        return "Minecraft запущен. PID: ${launched.process.pid()} · Лог: ${launched.logFile.absolutePath}"
    }

    override suspend fun loadOfflinePlayerName(): String = withContext(Dispatchers.IO) {
        dataDirectory.mkdirs()
        if (!playerNameFile.isFile) return@withContext "Player"
        val stored = playerNameFile.readText(Charsets.UTF_8).trim()
        if (stored.matches(Regex("[A-Za-z0-9_]{3,16}"))) stored else "Player"
    }

    override suspend fun saveOfflinePlayerName(name: String) = withContext(Dispatchers.IO) {
        val clean = name.trim()
        require(clean.matches(Regex("[A-Za-z0-9_]{3,16}"))) {
            "Офлайн-ник должен содержать 3–16 латинских букв, цифр или подчёркиваний."
        }
        dataDirectory.mkdirs()
        val temporary = File(dataDirectory, "offline-player.txt.tmp")
        temporary.writeText(clean, Charsets.UTF_8)
        java.nio.file.Files.move(
            temporary.toPath(),
            playerNameFile.toPath(),
            java.nio.file.StandardCopyOption.REPLACE_EXISTING
        )
        Unit
    }

    override suspend fun loadOverlaySettings(): LauncherOverlaySettings =
        overlayController.currentSettings()

    override suspend fun saveOverlaySettings(settings: LauncherOverlaySettings) {
        overlayController.updateSettings(settings)
    }

    override suspend fun togglePhotoMode() {
        overlayController.togglePhotoMode()
    }

    override fun overlaySnapshot(): kotlinx.coroutines.flow.StateFlow<LauncherOverlaySnapshot> =
        overlayController.snapshot

    override suspend fun loadSoundSettings(): LauncherSoundSettings =
        BLSoundPrefs.load().toLauncherSoundSettings()

    override suspend fun saveSoundSettings(
        settings: LauncherSoundSettings,
        profileId: String?
    ) = withContext(Dispatchers.IO) {
        val config = settings.toBLSoundConfig()
        BLSoundPrefs.save(config)
        if (!profileId.isNullOrBlank()) {
            val gameDirectory = File(paths.profileDirectory(profileId), "minecraft")
            if (!BLSoundPrefs.writeOptions(gameDirectory, config)) {
                throw IllegalStateException("Не удалось записать уровни звука в options.txt.")
            }
        }
        Unit
    }

    override suspend fun loadGraphicsSettings(): LauncherGraphicsSettings =
        BLGraphicsPrefs.load().toLauncherGraphicsSettings()

    override suspend fun saveGraphicsSettings(
        settings: LauncherGraphicsSettings,
        profileId: String?
    ) = withContext(Dispatchers.IO) {
        val config = settings.toBLGraphicsConfig()
        BLGraphicsPrefs.save(config)
        if (!profileId.isNullOrBlank()) {
            val gameDirectory = File(paths.profileDirectory(profileId), "minecraft")
            if (!BLGraphicsPrefs.writeOptions(gameDirectory, config)) {
                throw IllegalStateException("Не удалось записать графические настройки в options.txt.")
            }
        }
        Unit
    }

    override suspend fun applyGraphicsPreset(preset: String, profileId: String?) {
        val next = BLGraphicsPrefs.profile(preset)
        saveGraphicsSettings(next.toLauncherGraphicsSettings(), profileId)
    }

    override suspend fun readGraphicsFromProfile(profileId: String): LauncherGraphicsSettings? =
        withContext(Dispatchers.IO) {
            val gameDirectory = File(paths.profileDirectory(profileId), "minecraft")
            BLGraphicsPrefs.readOptions(gameDirectory)?.toLauncherGraphicsSettings()
        }

    override suspend fun loadAccounts(): List<LauncherAccount> {
        val accounts = accountStore.loadAccounts()
        val selectedId = accountStore.loadSelectedAccountId()
        return accounts.map { account ->
            account.toLauncherAccount(selected = account.id == selectedId)
        }
    }

    override suspend fun loadSelectedAccountId(): String? =
        accountStore.loadSelectedAccountId()

    override suspend fun createOfflineAccount(name: String): List<LauncherAccount> {
        val created = DesktopMicrosoftAccount.offline(name)
        accountStore.addOrUpdate(created)
        return loadAccounts()
    }

    override suspend fun selectAccount(accountId: String): List<LauncherAccount> {
        val accounts = accountStore.loadAccounts()
        require(accounts.any { it.id == accountId }) { "Аккаунт больше не существует." }
        accountStore.saveSelectedAccountId(accountId)
        return loadAccounts()
    }

    override suspend fun deleteAccount(accountId: String): List<LauncherAccount> {
        accountStore.delete(accountId)
        return loadAccounts()
    }

    override suspend fun startMicrosoftLogin(): MicrosoftLoginChallenge {
        val code = MicrosoftAuthService.startDeviceCodeFlow().getOrElse { throw it }
        return MicrosoftLoginChallenge(
            deviceCode = code.deviceCode,
            userCode = code.userCode,
            verificationUri = code.verificationUri,
            expiresIn = code.expiresIn,
            interval = code.interval
        )
    }

    override suspend fun openMicrosoftVerificationPage(url: String) = withContext(Dispatchers.IO) {
        require(url.startsWith("https://", ignoreCase = true)) {
            "Разрешены только официальные HTTPS-страницы Microsoft."
        }
        require(url.startsWith("https://microsoft.com/", ignoreCase = true) ||
            url.startsWith("https://www.microsoft.com/", ignoreCase = true) ||
            url.startsWith("https://login.microsoftonline.com/", ignoreCase = true)
        ) { "Ссылка авторизации не является официальной страницей Microsoft." }
        if (!java.awt.Desktop.isDesktopSupported()) {
            throw IllegalStateException("В этой среде Windows не удалось открыть браузер автоматически.")
        }
        java.awt.Desktop.getDesktop().browse(java.net.URI(url))
        Unit
    }

    override suspend fun completeMicrosoftLogin(
        challenge: MicrosoftLoginChallenge,
        onStatus: (String) -> Unit
    ): List<LauncherAccount> {
        val deviceCode = MicrosoftDeviceCode(
            deviceCode = challenge.deviceCode,
            userCode = challenge.userCode,
            verificationUri = challenge.verificationUri,
            expiresIn = challenge.expiresIn,
            interval = challenge.interval
        )
        val tokens = MicrosoftAuthService.pollForToken(
            deviceCode = deviceCode,
            isCancelled = { false },
            onStatusUpdate = onStatus
        ).getOrElse { throw it }

        val account = MicrosoftAuthService.completeMinecraftAuth(
            msAccessToken = tokens.first,
            msRefreshToken = tokens.second,
            onStatusUpdate = onStatus
        ).getOrElse { throw it }

        accountStore.addOrUpdate(account)
        return loadAccounts()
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


private fun DesktopMicrosoftAccount.toLauncherAccount(selected: Boolean = false): LauncherAccount =
    LauncherAccount(
        id = id,
        username = username,
        uuid = uuid,
        accountType = safeAccountType,
        email = safeEmail,
        skinUrl = skinUrl,
        selected = selected
    )

private fun BLSoundConfig.toLauncherSoundSettings() = LauncherSoundSettings(
    master = master,
    music = music,
    weather = weather,
    blocks = blocks,
    hostile = hostile,
    neutral = neutral,
    players = players,
    ambient = ambient,
    voice = voice,
    records = records
)

private fun LauncherSoundSettings.toBLSoundConfig() = BLSoundConfig(
    master = master,
    music = music,
    weather = weather,
    blocks = blocks,
    hostile = hostile,
    neutral = neutral,
    players = players,
    ambient = ambient,
    voice = voice,
    records = records
)

private fun BLGraphicsConfig.toLauncherGraphicsSettings() = LauncherGraphicsSettings(
    preset = preset,
    renderDistance = renderDistance,
    simulationDistance = simulationDistance,
    fpsLimit = fpsLimit,
    graphicsPreset = graphicsPreset,
    clouds = clouds,
    particles = particles,
    smoothLighting = smoothLighting,
    entityShadows = entityShadows,
    mipmapLevels = mipmapLevels,
    entityDistancePercent = entityDistancePercent,
    biomeBlendRadius = biomeBlendRadius,
    vsync = vsync
)

private fun LauncherGraphicsSettings.toBLGraphicsConfig() = BLGraphicsConfig(
    preset = preset,
    renderDistance = renderDistance,
    simulationDistance = simulationDistance,
    fpsLimit = fpsLimit,
    graphicsPreset = graphicsPreset,
    clouds = clouds,
    particles = particles,
    smoothLighting = smoothLighting,
    entityShadows = entityShadows,
    mipmapLevels = mipmapLevels,
    entityDistancePercent = entityDistancePercent,
    biomeBlendRadius = biomeBlendRadius,
    vsync = vsync
)

