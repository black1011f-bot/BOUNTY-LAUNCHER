package com.bountygaming.bountylauncher

enum class LauncherPage(
    val title: String,
    val subtitle: String
) {
    HOME("Главная", "Ваши версии Minecraft и быстрый запуск"),
    VERSIONS("Версии", "Каталог Minecraft Java Edition и отдельные профили"),
    CONTROLS("Управление", "Клавиатура, мышь и игровые сочетания"),
    STRETCH("Растяг", "Размер окна и соотношение сторон Minecraft"),
    FPS("FPS", "Производительность и графические параметры"),
    FEATURES("BL-Features", "Встроенные игровые инструменты"),
    MODS("Моды и текстурпаки", "Управление содержимым игровых профилей"),
    ACCOUNTS("Аккаунты", "Профили и авторизация Microsoft"),
    CROSSHAIR("Прицел", "Прицел и параметры отображения"),
    SETTINGS("Настройки", "Общие настройки Bounty Launcher"),
    ABOUT("О клиенте", "Версия, диагностика и сведения о приложении")
}

enum class VersionCategory(val title: String) {
    ALL("Все"),
    RELEASE("Release"),
    SNAPSHOT("Snapshot"),
    BETA("Beta"),
    ALPHA("Alpha")
}

data class MojangVersion(
    val id: String,
    val type: String,
    val releaseTime: String,
    val url: String,
    val sha1: String
) {
    val category: VersionCategory
        get() = when (type.lowercase()) {
            "release" -> VersionCategory.RELEASE
            "snapshot" -> VersionCategory.SNAPSHOT
            "old_beta" -> VersionCategory.BETA
            "old_alpha" -> VersionCategory.ALPHA
            else -> VersionCategory.ALL
        }
}

data class LauncherProfile(
    val id: String,
    val name: String,
    val versionId: String,
    val loader: String = "vanilla",
    val createdAt: Long,
    val lastPlayedAt: Long? = null
)

data class LauncherOverlaySettings(
    val showKeyboard: Boolean = false,
    val showMouse: Boolean = false,
    val showCpu: Boolean = false,
    val keyboardXPercent: Int = 4,
    val keyboardYPercent: Int = 4,
    val mouseXPercent: Int = 4,
    val mouseYPercent: Int = 28,
    val cpuXPercent: Int = 76,
    val cpuYPercent: Int = 4,
    val scalePercent: Int = 100,
    val opacityPercent: Int = 90,
    val photoMode: Boolean = false
)

data class LauncherOverlaySnapshot(
    val pressedKeys: Set<String> = emptySet(),
    val pressedMouse: Set<String> = emptySet(),
    val cpuPercent: Int = 0,
    val memoryMb: Int? = null,
    val gamePid: Long? = null,
    val running: Boolean = false,
    val sessionSeconds: Long = 0
)

data class LauncherSoundSettings(
    val master: Int = 100,
    val music: Int = 70,
    val weather: Int = 70,
    val blocks: Int = 85,
    val hostile: Int = 80,
    val neutral: Int = 80,
    val players: Int = 80,
    val ambient: Int = 75,
    val voice: Int = 80,
    val records: Int = 80
)

data class LauncherGraphicsSettings(
    val preset: String = "auto",
    val renderDistance: Int = 6,
    val simulationDistance: Int = 5,
    val fpsLimit: Int = 60,
    val graphicsPreset: String = "fast",
    val clouds: String = "fast",
    val particles: Int = 1,
    val smoothLighting: Boolean = true,
    val entityShadows: Boolean = false,
    val mipmapLevels: Int = 2,
    val entityDistancePercent: Int = 90,
    val biomeBlendRadius: Int = 1,
    val vsync: Boolean = false
)

data class LauncherAccount(
    val id: String,
    val username: String,
    val uuid: String,
    val accountType: String,
    val email: String = "",
    val skinUrl: String? = null,
    val selected: Boolean = false
)

data class MicrosoftLoginChallenge(
    val deviceCode: String,
    val userCode: String,
    val verificationUri: String,
    val expiresIn: Long,
    val interval: Long
)

data class LauncherSessionStats(
    val totalSessions: Int = 0,
    val totalSeconds: Long = 0,
    val lastSessionSeconds: Long = 0,
    val lastPlayedAt: Long = 0
)

data class LauncherDesktopSettings(
    val maximumRamMb: Int = 4096,
    val windowMode: String = "native",
    val uiAnimations: Boolean = true,
    val outlineOn: Boolean = true,
    val uiScalePercent: Int = 100,
    val panelOpacityPercent: Int = 100,
    val backgroundDimPercent: Int = 35,
    val onboardingCompleted: Boolean = false
)

data class LauncherKeyBinding(
    val id: String,
    val label: String,
    val key: String
)

data class LauncherStoragePaths(
    val root: String,
    val gameRoot: String,
    val versions: String,
    val libraries: String,
    val assets: String,
    val runtimes: String,
    val instances: String,
    val logs: String
)

interface LauncherServices {
    suspend fun loadProfiles(): List<LauncherProfile>
    suspend fun fetchVersionCatalog(): List<MojangVersion>
    suspend fun createProfile(name: String, versionId: String): LauncherProfile
    suspend fun renameProfile(profileId: String, newName: String): List<LauncherProfile>
    suspend fun deleteProfile(profileId: String): List<LauncherProfile>
    suspend fun isProfileInstalled(profileId: String, versionId: String): Boolean
    suspend fun installProfile(
        profileId: String,
        versionId: String,
        onProgress: (Float, String) -> Unit
    )
    suspend fun launchProfile(
        profileId: String,
        versionId: String,
        playerName: String,
        onProgress: (Float, String) -> Unit
    ): String
    suspend fun loadOfflinePlayerName(): String
    suspend fun saveOfflinePlayerName(name: String)
    suspend fun loadAccounts(): List<LauncherAccount>
    suspend fun loadSelectedAccountId(): String?
    suspend fun createOfflineAccount(name: String): List<LauncherAccount>
    suspend fun selectAccount(accountId: String): List<LauncherAccount>
    suspend fun deleteAccount(accountId: String): List<LauncherAccount>
    suspend fun startMicrosoftLogin(): MicrosoftLoginChallenge
    suspend fun openMicrosoftVerificationPage(url: String)
    suspend fun completeMicrosoftLogin(challenge: MicrosoftLoginChallenge, onStatus: (String) -> Unit): List<LauncherAccount>
    suspend fun loadGraphicsSettings(): LauncherGraphicsSettings
    suspend fun saveGraphicsSettings(settings: LauncherGraphicsSettings, profileId: String?)
    suspend fun applyGraphicsPreset(preset: String, profileId: String?)
    suspend fun readGraphicsFromProfile(profileId: String): LauncherGraphicsSettings?
    suspend fun loadSessionStats(): LauncherSessionStats
    suspend fun loadDesktopSettings(): LauncherDesktopSettings
    suspend fun saveDesktopSettings(settings: LauncherDesktopSettings)
    suspend fun loadKeyBindings(profileId: String?): List<LauncherKeyBinding>
    suspend fun importExistingMinecraftData(profileId: String): String
    suspend fun saveKeyBindings(profileId: String?, bindings: List<LauncherKeyBinding>)
    suspend fun loadStoragePaths(): LauncherStoragePaths
    suspend fun chooseStorageDirectory(): LauncherStoragePaths
    suspend fun openDirectory(path: String)
    suspend fun loadSoundSettings(): LauncherSoundSettings
    suspend fun saveSoundSettings(settings: LauncherSoundSettings, profileId: String?)
    suspend fun loadOverlaySettings(): LauncherOverlaySettings
    suspend fun saveOverlaySettings(settings: LauncherOverlaySettings)
    suspend fun togglePhotoMode()
    fun overlaySnapshot(): kotlinx.coroutines.flow.StateFlow<LauncherOverlaySnapshot>
}
