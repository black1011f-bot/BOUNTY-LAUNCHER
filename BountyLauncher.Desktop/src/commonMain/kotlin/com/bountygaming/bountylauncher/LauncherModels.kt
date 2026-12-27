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
}
