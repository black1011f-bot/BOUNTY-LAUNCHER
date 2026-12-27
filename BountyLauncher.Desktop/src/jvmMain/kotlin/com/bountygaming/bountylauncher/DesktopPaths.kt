package com.bountygaming.bountylauncher

import java.io.File

class DesktopPaths(
    val root: File = defaultRoot()
) {
    val gameRoot = File(root, "game")
    val versions = File(gameRoot, "versions")
    val libraries = File(gameRoot, "libraries")
    val assets = File(gameRoot, "assets")
    val runtimes = File(root, "runtimes")
    val instances = File(root, "instances")
    val logs = File(root, "logs")

    fun profileDirectory(profileId: String): File = File(instances, safeSegment(profileId))
    fun versionDirectory(versionId: String): File = File(versions, safeSegment(versionId))

    fun createDirectories() {
        listOf(root, gameRoot, versions, libraries, assets, runtimes, instances, logs).forEach {
            if (!it.exists() && !it.mkdirs()) error("Не удалось создать каталог: $it")
        }
    }

    fun isVersionInstalled(versionId: String): Boolean {
        val dir = versionDirectory(versionId)
        val json = File(dir, "$versionId.json")
        val jar = File(dir, "$versionId.jar")
        return json.isFile && jar.isFile && jar.length() > 0L
    }

    companion object {
        private fun defaultRoot(): File {
            val localAppData = System.getenv("LOCALAPPDATA")
                ?.takeIf { it.isNotBlank() }
                ?.let(::File)
                ?: File(System.getProperty("user.home"), "AppData/Local")
            return File(localAppData, "Bounty Launcher")
        }

        fun safeSegment(value: String): String {
            val clean = value.trim().replace(Regex("[^A-Za-z0-9._-]"), "_")
            require(clean.isNotBlank() && clean != "." && clean != "..") {
                "Недопустимое имя каталога."
            }
            return clean.take(80)
        }
    }
}