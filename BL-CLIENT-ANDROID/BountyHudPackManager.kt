package com.israadev.nuxlauncher.core.resourcepack

import android.content.Context
import android.net.Uri
import org.json.JSONArray
import java.io.File
import java.io.FileOutputStream
import java.io.InputStream
import java.security.MessageDigest
import java.util.zip.ZipEntry
import java.util.zip.ZipFile
import java.util.zip.ZipInputStream

/**
 * Imports the user's verified 25-pack BOUNTY HUD archive once.
 * The matching pack is then selected and enabled before each supported Java game launch.
 * No in-game chat messages are sent.
 */
object BountyHudPackManager {
    const val ARCHIVE_FILE = "bounty_hud_all_java_1.12_to_26.4.1.zip"
    const val EXPECTED_ARCHIVE_SHA256 = "baa34443d59fcbb700c4ebebdf5f6e81ede5af83f396e4239413ef6120d40436"
    private const val MAX_ARCHIVE_BYTES = 45L * 1024L * 1024L
    private const val PACK_ROOT = "PACKS_READY_TO_INSTALL/"

    private data class Pack(val file: String, val first: String, val last: String)

    private val packs = listOf(
        Pack("01_JAVA_1.12-1.12.2.zip", "1.12", "1.12.2"),
        Pack("02_JAVA_1.13-1.14.4.zip", "1.13", "1.14.4"),
        Pack("03_JAVA_1.15-1.16.1.zip", "1.15", "1.16.1"),
        Pack("04_JAVA_1.16.2-1.16.5.zip", "1.16.2", "1.16.5"),
        Pack("05_JAVA_1.17-1.17.1.zip", "1.17", "1.17.1"),
        Pack("06_JAVA_1.18-1.18.2.zip", "1.18", "1.18.2"),
        Pack("07_JAVA_1.19-1.19.2.zip", "1.19", "1.19.2"),
        Pack("08_JAVA_1.19.3.zip", "1.19.3", "1.19.3"),
        Pack("09_JAVA_1.19.4.zip", "1.19.4", "1.19.4"),
        Pack("10_JAVA_1.20-1.20.1.zip", "1.20", "1.20.1"),
        Pack("11_JAVA_1.20.2.zip", "1.20.2", "1.20.2"),
        Pack("12_JAVA_1.20.3-1.20.4.zip", "1.20.3", "1.20.4"),
        Pack("13_JAVA_1.20.5-1.20.6.zip", "1.20.5", "1.20.6"),
        Pack("14_JAVA_1.21-1.21.1.zip", "1.21", "1.21.1"),
        Pack("15_JAVA_1.21.2-1.21.3.zip", "1.21.2", "1.21.3"),
        Pack("16_JAVA_1.21.4.zip", "1.21.4", "1.21.4"),
        Pack("17_JAVA_1.21.5.zip", "1.21.5", "1.21.5"),
        Pack("18_JAVA_1.21.6.zip", "1.21.6", "1.21.6"),
        Pack("19_JAVA_1.21.7-1.21.8.zip", "1.21.7", "1.21.8"),
        Pack("20_JAVA_1.21.9-1.21.10.zip", "1.21.9", "1.21.10"),
        Pack("21_JAVA_1.21.11.zip", "1.21.11", "1.21.11"),
        Pack("22_JAVA_26.1-26.1.2.zip", "26.1", "26.1.2"),
        Pack("23_JAVA_26.2.zip", "26.2", "26.2"),
        Pack("24_JAVA_26.3.zip", "26.3", "26.3"),
        Pack("25_JAVA_26.4-26.4.1.zip", "26.4", "26.4.1")
    )

    fun isArchiveImported(context: Context): Boolean {
        val archive = File(context.filesDir, ARCHIVE_FILE)
        return archive.isFile && archive.length() in 1..MAX_ARCHIVE_BYTES &&
            runCatching { sha256(archive) == EXPECTED_ARCHIVE_SHA256 }.getOrDefault(false)
    }

    fun importArchive(context: Context, uri: Uri): Result<Unit> = runCatching {
        val target = File(context.filesDir, ARCHIVE_FILE)
        val temp = File(context.filesDir, ".$ARCHIVE_FILE.importing")
        var total = 0L
        try {
            val input = context.contentResolver.openInputStream(uri)
                ?: error("Не удалось открыть выбранный ZIP-файл.")
            input.use { source ->
                FileOutputStream(temp).use { output ->
                    val buffer = ByteArray(64 * 1024)
                    while (true) {
                        val count = source.read(buffer)
                        if (count < 0) break
                        total += count
                        require(total <= MAX_ARCHIVE_BYTES) { "Архив превышает допустимый размер 45 МБ." }
                        output.write(buffer, 0, count)
                    }
                    output.fd.sync()
                }
            }
            require(total > 0L) { "Выбран пустой файл." }
            require(sha256(temp) == EXPECTED_ARCHIVE_SHA256) {
                "Это не тот архив BOUNTY HUD или файл повреждён. Выбери исходный ZIP без распаковки."
            }
            validateArchive(temp)
            replaceSafely(temp, target, { it.isFile && it.length() == total && sha256(it) == EXPECTED_ARCHIVE_SHA256 }) {
                "Не удалось сохранить архив в памяти клиента."
            }
        } catch (error: Throwable) {
            temp.delete()
            throw error
        }
    }

    fun ensureInstalled(context: Context, gameDir: File, mcVersion: String): Result<Boolean> = runCatching {
        val version = parseVersion(mcVersion) ?: return@runCatching false
        val pack = packs.firstOrNull {
            val lower = parseVersion(it.first)!!
            val upper = parseVersion(it.last)!!
            compareVersions(version, lower) >= 0 && compareVersions(version, upper) <= 0
        } ?: return@runCatching false

        val archive = File(context.filesDir, ARCHIVE_FILE)
        if (!archive.isFile) return@runCatching false
        require(sha256(archive) == EXPECTED_ARCHIVE_SHA256) {
            "Архив BOUNTY HUD повреждён. Импортируй его заново в разделе «Текстуры»."
        }

        val packsDir = File(gameDir, "resourcepacks")
        require(packsDir.isDirectory || packsDir.mkdirs()) { "Не удалось создать папку resourcepacks." }
        val managedName = "BOUNTY-HUD-" + pack.file.removeSuffix(".zip") + ".zip"
        val target = File(packsDir, managedName)

        ZipFile(archive).use { source ->
            val nestedPath = PACK_ROOT + pack.file
            val entry = source.getEntry(nestedPath)
                ?: error("В архиве отсутствует набор для Minecraft $mcVersion.")
            if (!isValidPack(target)) {
                val temp = File(packsDir, ".$managedName.tmp")
                try {
                    source.getInputStream(entry).use { input ->
                        FileOutputStream(temp).use { output ->
                            input.copyTo(output, 64 * 1024)
                            output.fd.sync()
                        }
                    }
                    require(isValidPack(temp)) { "ZIP-набор для Minecraft $mcVersion не прошёл проверку." }
                    replaceSafely(temp, target, ::isValidPack) {
                        "Не удалось установить HUD-пак для Minecraft $mcVersion."
                    }
                } catch (error: Throwable) {
                    temp.delete()
                    throw error
                }
            }
        }

        updateOptions(gameDir, managedName)
        true
    }

    fun getVersionRangeText(): String = "Minecraft Java 1.12–1.21.11 и 26.1–26.4.1 · 25 наборов"

    private fun validateArchive(file: File) {
        ZipFile(file).use { zip ->
            packs.forEach { pack ->
                val entry = zip.getEntry(PACK_ROOT + pack.file)
                    ?: error("В архиве отсутствует ${pack.file}.")
                validateNestedPack(zip, entry, pack.file)
            }
        }
    }

    private fun validateNestedPack(archive: ZipFile, entry: ZipEntry, fileName: String) {
        require(!entry.isDirectory) { "Набор $fileName не является ZIP-файлом." }
        require(entry.size < 24L * 1024L * 1024L || entry.size == -1L) {
            "Вложенный набор $fileName неожиданно большой."
        }
        val hasMeta = archive.getInputStream(entry).use { nested ->
            ZipInputStream(nested).use { packZip ->
                var found = false
                while (true) {
                    val item = packZip.nextEntry ?: break
                    if (!item.isDirectory && item.name == "pack.mcmeta") {
                        found = true
                        break
                    }
                }
                found
            }
        }
        require(hasMeta) { "Набор $fileName повреждён: отсутствует pack.mcmeta." }
    }

    /**
     * Replaces a file without discarding the previous working copy until the new file
     * has been copied and validated. This also handles providers/filesystems where
     * File.renameTo() is unsupported.
     */
    private fun replaceSafely(
        temp: File,
        target: File,
        isValid: (File) -> Boolean,
        errorMessage: () -> String
    ) {
        val backup = File(target.parentFile, ".${target.name}.backup")
        if (backup.exists() && !backup.delete()) error("Не удалось очистить резервную копию ${target.name}.")
        val hadOriginal = target.isFile
        if (hadOriginal) {
            try {
                target.copyTo(backup, overwrite = true)
            } catch (failure: Throwable) {
                error("Не удалось сохранить предыдущий файл ${target.name}: ${failure.localizedMessage ?: "ошибка копирования"}.")
            }
        }

        try {
            if (target.exists() && !target.delete()) error("Не удалось заменить файл ${target.name}.")
            if (!temp.renameTo(target)) {
                FileOutputStream(target).use { output ->
                    temp.inputStream().use { input -> input.copyTo(output, 64 * 1024) }
                    output.fd.sync()
                }
                if (!temp.delete()) temp.deleteOnExit()
            }
            require(isValid(target)) { errorMessage() }
            if (backup.exists() && !backup.delete()) backup.deleteOnExit()
        } catch (failure: Throwable) {
            if (target.exists()) target.delete()
            if (backup.isFile) {
                try {
                    backup.copyTo(target, overwrite = true)
                    backup.delete()
                } catch (restoreFailure: Throwable) {
                    throw IllegalStateException(
                        "${errorMessage()} Не удалось восстановить предыдущий файл: ${restoreFailure.localizedMessage}",
                        failure
                    )
                }
            }
            throw failure
        } finally {
            if (temp.exists()) temp.delete()
        }
    }

    private fun isValidPack(file: File): Boolean {
        if (!file.isFile || file.length() <= 0L) return false
        return try {
            ZipFile(file).use { it.getEntry("pack.mcmeta") != null }
        } catch (_: Throwable) {
            false
        }
    }

    private fun updateOptions(gameDir: File, packFileName: String) {
        val optionsFile = File(gameDir, "options.txt")
        val lines = if (optionsFile.isFile) optionsFile.readLines(Charsets.UTF_8).toMutableList() else mutableListOf()
        val packId = "file/$packFileName"
        val existing = lines.firstOrNull { it.startsWith("resourcePacks:") }
            ?.substringAfter(':')
            ?.let { runCatching { JSONArray(it) }.getOrNull() }
            ?: JSONArray()
        val ordered = JSONArray()
        ordered.put("vanilla")
        for (index in 0 until existing.length()) {
            val item = existing.optString(index)
            if (item.isNotBlank() && item != "vanilla" && item != packId &&
                !item.startsWith("file/BOUNTY-HUD-")) {
                ordered.put(item)
            }
        }
        // Minecraft applies higher-priority selected packs last in options.txt.
        // Keep the user's BOUNTY HUD above every other enabled pack.
        ordered.put(packId)
        val incompatible = lines.firstOrNull { it.startsWith("incompatibleResourcePacks:") }
            ?.substringAfter(':')
            ?.let { runCatching { JSONArray(it) }.getOrNull() }
            ?: JSONArray()
        val safeIncompatible = JSONArray()
        for (index in 0 until incompatible.length()) {
            val item = incompatible.optString(index)
            if (item.isNotBlank() && item != packId && !item.startsWith("file/BOUNTY-HUD-")) {
                safeIncompatible.put(item)
            }
        }
        lines.removeAll {
            it.startsWith("resourcePacks:") || it.startsWith("incompatibleResourcePacks:")
        }
        lines.add("resourcePacks:$ordered")
        lines.add("incompatibleResourcePacks:$safeIncompatible")

        val temp = File(gameDir, ".options.txt.bounty.tmp")
        temp.writeText(lines.joinToString("\n", postfix = "\n"), Charsets.UTF_8)
        replaceSafely(
            temp,
            optionsFile,
            { file -> file.isFile && file.readLines(Charsets.UTF_8).any { it.startsWith("resourcePacks:") } }
        ) { "Не удалось сохранить порядок текстур." }
    }

    private fun parseVersion(value: String): List<Int>? {
        val raw = Regex("""^\s*(\d+(?:\.\d+){1,2})""").find(value)?.groupValues?.getOrNull(1)
            ?: return null
        val values = raw.split('.').mapNotNull { it.toIntOrNull() }
        if (values.isEmpty()) return null
        return (values + listOf(0, 0, 0)).take(3)
    }

    private fun compareVersions(left: List<Int>, right: List<Int>): Int {
        for (index in 0..2) {
            val a = left.getOrElse(index) { 0 }
            val b = right.getOrElse(index) { 0 }
            if (a != b) return a.compareTo(b)
        }
        return 0
    }

    private fun sha256(file: File): String {
        val digest = MessageDigest.getInstance("SHA-256")
        file.inputStream().use { input ->
            val buffer = ByteArray(64 * 1024)
            while (true) {
                val count = input.read(buffer)
                if (count < 0) break
                digest.update(buffer, 0, count)
            }
        }
        return digest.digest().joinToString("") { "%02x".format(it) }
    }
}
