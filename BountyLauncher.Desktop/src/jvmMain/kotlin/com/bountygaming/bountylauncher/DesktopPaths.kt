package com.bountygaming.bountylauncher

import java.io.File

/**
 * All game and launcher files live below one relocatable root. Changing the root
 * copies the existing data first and only then switches the active location.
 */
class DesktopPaths(initialRoot: File = defaultRoot()) {
    @Volatile
    private var activeRoot: File = initialRoot.canonicalFile

    val root: File get() = activeRoot
    val gameRoot: File get() = File(root, "game")
    val versions: File get() = File(gameRoot, "versions")
    val libraries: File get() = File(gameRoot, "libraries")
    val assets: File get() = File(gameRoot, "assets")
    val runtimes: File get() = File(root, "runtimes")
    val instances: File get() = File(root, "instances")
    val logs: File get() = File(root, "logs")

    fun profileDirectory(profileId: String): File = File(instances, safeSegment(profileId))
    fun versionDirectory(versionId: String): File = File(versions, safeSegment(versionId))

    fun createDirectories() {
        listOf(root, gameRoot, versions, libraries, assets, runtimes, instances, logs).forEach {
            if (!it.exists() && !it.mkdirs()) error("Не удалось создать каталог: $it")
        }
    }

    /**
     * The user selects a drive/folder; the application keeps its data in a
     * dedicated Bounty Launcher subfolder and retains the old copy as backup.
     */
    @Synchronized
    fun changeStorageBase(selectedBase: File): File {
        require(selectedBase.exists() && selectedBase.isDirectory) {
            "Выбранный путь не является доступной папкой."
        }

        val destination = if (selectedBase.name.equals("Bounty Launcher", ignoreCase = true)) {
            selectedBase.canonicalFile
        } else {
            File(selectedBase, "Bounty Launcher").canonicalFile
        }
        val source = root.canonicalFile
        if (source == destination) return source

        require(!destination.toPath().startsWith(source.toPath())) {
            "Нельзя выбрать папку внутри текущего каталога Bounty Launcher."
        }
        require(!source.toPath().startsWith(destination.toPath())) {
            "Нельзя перенести данные в родительскую папку текущего каталога."
        }

        destination.parentFile?.let {
            if (!it.exists() && !it.mkdirs()) error("Не удалось создать папку: $it")
        }
        if (source.exists()) {
            val available = destination.parentFile?.usableSpace ?: Long.MAX_VALUE
            val required = source.walkTopDown().filter { it.isFile }.sumOf { it.length() }
            require(available > required + 64L * 1024L * 1024L) {
                "На выбранном диске недостаточно свободного места для переноса данных."
            }
            if (!source.copyRecursively(destination, overwrite = true)) {
                error("Не удалось полностью скопировать данные в выбранную папку.")
            }
        } else if (!destination.mkdirs() && !destination.isDirectory) {
            error("Не удалось создать папку хранения: $destination")
        }

        val pointer = storagePointerFile()
        pointer.parentFile?.mkdirs()
        val temporary = File(pointer.parentFile, pointer.name + ".tmp")
        temporary.writeText(destination.absolutePath, Charsets.UTF_8)
        try {
            java.nio.file.Files.move(
                temporary.toPath(),
                pointer.toPath(),
                java.nio.file.StandardCopyOption.REPLACE_EXISTING,
                java.nio.file.StandardCopyOption.ATOMIC_MOVE
            )
        } catch (_: java.nio.file.AtomicMoveNotSupportedException) {
            java.nio.file.Files.move(
                temporary.toPath(),
                pointer.toPath(),
                java.nio.file.StandardCopyOption.REPLACE_EXISTING
            )
        }

        activeRoot = destination
        createDirectories()
        return destination
    }

    fun isVersionInstalled(versionId: String): Boolean {
        val dir = versionDirectory(versionId)
        val json = File(dir, "$versionId.json")
        val jar = File(dir, "$versionId.jar")
        return json.isFile && jar.isFile && jar.length() > 0L
    }

    companion object {
        private fun localAppData(): File {
            val localAppData = System.getenv("LOCALAPPDATA")
                ?.takeIf { it.isNotBlank() }
                ?.let(::File)
                ?: File(System.getProperty("user.home"), "AppData/Local")
            return localAppData
        }

        private fun storagePointerFile(): File =
            File(localAppData(), "Bounty Launcher.storage-root.txt")

        private fun defaultRoot(): File {
            val pointer = storagePointerFile()
            val saved = runCatching { pointer.readText(Charsets.UTF_8).trim() }.getOrNull()
            if (!saved.isNullOrBlank()) {
                val directory = File(saved)
                if (directory.isDirectory || directory.mkdirs()) return directory
            }
            return File(localAppData(), "Bounty Launcher")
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
