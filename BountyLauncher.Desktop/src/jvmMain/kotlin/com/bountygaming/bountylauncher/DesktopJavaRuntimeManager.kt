package com.bountygaming.bountylauncher

import com.google.gson.JsonObject
import com.google.gson.JsonParser
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.async
import kotlinx.coroutines.awaitAll
import kotlinx.coroutines.coroutineScope
import kotlinx.coroutines.sync.Semaphore
import kotlinx.coroutines.sync.withPermit
import kotlinx.coroutines.withContext
import java.io.File
import java.io.IOException
import java.net.HttpURLConnection
import java.net.URI
import java.security.MessageDigest
import java.util.Locale
import java.util.concurrent.atomic.AtomicInteger

data class InstalledJavaRuntime(
    val component: String,
    val version: String,
    val home: File,
    val javaExecutable: File
)

/** Installs the exact Windows x64 Java component selected by a Minecraft version JSON. */
class DesktopJavaRuntimeManager(
    private val paths: DesktopPaths = DesktopPaths()
) {
    private val runtimeIndexUrl =
        "https://launchermeta.mojang.com/v1/products/java-runtime/2ec0cc96c44e5a76b9c8b7c39df7210883d12871/all.json"

    suspend fun ensureRuntime(
        minecraftVersionJson: JsonObject,
        onProgress: (InstallationProgress) -> Unit = {}
    ): InstalledJavaRuntime = withContext(Dispatchers.IO) {
        paths.createDirectories()
        val javaMajor = minecraftVersionJson.getAsJsonObject("javaVersion")
            ?.get("majorVersion")?.takeIf { !it.isJsonNull }?.asInt
            ?: inferJavaMajor(minecraftVersionJson.string("id").orEmpty())
        val component = componentFor(javaMajor)

        report(onProgress, 0.01f, "Проверяем официальный Java runtime $component…")
        val index = getJson(runtimeIndexUrl)
        val windows = index.getAsJsonArray("windows-x64")
            ?: throw IOException("В каталоге Mojang нет runtime для Windows x64.")
        val entry = windows.firstOrNull {
            it.asJsonObject.string("name") == component
        }?.asJsonObject ?: throw IOException("Официальный runtime $component не найден.")

        val runtimeManifestInfo = entry.getAsJsonObject("manifest")
            ?: throw IOException("У runtime $component отсутствует манифест.")
        val manifestUrl = runtimeManifestInfo.string("url")
            ?: throw IOException("У runtime $component отсутствует URL манифеста.")
        val manifest = getJson(manifestUrl, runtimeManifestInfo.string("sha1"))
        val files = manifest.getAsJsonObject("files")
            ?: throw IOException("Манифест runtime $component не содержит списка файлов.")

        val home = File(paths.runtimes, component)
        home.mkdirs()
        val entries = files.entrySet().toList()
        val completed = AtomicInteger()

        report(onProgress, 0.04f, "Устанавливаем Java $javaMajor для Minecraft…")
        coroutineScope {
            val semaphore = Semaphore(16)
            entries.map { entryFile ->
                async(Dispatchers.IO) {
                    semaphore.withPermit {
                        val relative = entryFile.key
                        val item = entryFile.value.asJsonObject
                        val target = safeResolve(home, relative)
                        when (item.string("type")) {
                            "directory" -> target.mkdirs()
                            "file" -> {
                                val raw = item.getAsJsonObject("downloads")?.getAsJsonObject("raw")
                                    ?: throw IOException("В runtime манифесте нет файла $relative.")
                                val url = raw.string("url")
                                    ?: throw IOException("У runtime-файла $relative нет URL.")
                                download(url, target, raw.long("size"), raw.string("sha1"))
                                if (item.get("executable")?.asBoolean == true) {
                                    target.setExecutable(true, false)
                                }
                            }
                            "link" -> Unit
                            else -> Unit
                        }
                        val count = completed.incrementAndGet()
                        if (count % 20 == 0 || count == entries.size) {
                            val fraction = 0.04f + (count.toFloat() / entries.size.coerceAtLeast(1)) * 0.94f
                            report(onProgress, fraction, "Файлы Java runtime ($count/${entries.size})…")
                        }
                    }
                }
            }.awaitAll()
        }

        val javaExecutable = File(home, "bin/java.exe")
        if (!javaExecutable.isFile) {
            throw IOException("В runtime $component после установки отсутствует bin/java.exe.")
        }
        report(onProgress, 1f, "Java $javaMajor готова к запуску Minecraft.")
        InstalledJavaRuntime(component, javaMajor.toString(), home, javaExecutable)
    }

    private fun componentFor(major: Int): String = when {
        major >= 25 -> "java-runtime-epsilon"
        major >= 21 -> "java-runtime-delta"
        major >= 17 -> "java-runtime-gamma"
        else -> "jre-legacy"
    }

    private fun inferJavaMajor(version: String): Int = when {
        version.startsWith("26.") -> 25
        version.startsWith("1.21") || version.startsWith("1.20.5") || version.startsWith("1.20.6") -> 21
        version.startsWith("1.17") || version.startsWith("1.18") ||
            version.startsWith("1.19") || version.startsWith("1.20") -> 17
        else -> 8
    }

    private suspend fun report(callback: (InstallationProgress) -> Unit, fraction: Float, message: String) {
        withContext(Dispatchers.Main.immediate) {
            callback(InstallationProgress(fraction.coerceIn(0f, 1f), message))
        }
    }

    private fun getJson(url: String, expectedSha1: String? = null): JsonObject {
        val connection = URI(url).toURL().openConnection() as HttpURLConnection
        val bytes = try {
            connection.connectTimeout = 12_000
            connection.readTimeout = 25_000
            connection.setRequestProperty("User-Agent", "BountyLauncher/1.0.53 (Windows)")
            val status = connection.responseCode
            if (status !in 200..299) throw IOException("HTTP $status при запросе Java runtime.")
            connection.inputStream.use { it.readBytes() }
        } finally {
            connection.disconnect()
        }
        val wanted = expectedSha1?.lowercase()?.takeIf { it.matches(Regex("[0-9a-f]{40}")) }
        if (wanted != null && sha1(bytes) != wanted) {
            throw IOException("SHA-1 манифеста Java runtime не совпал с Mojang.")
        }
        return JsonParser.parseString(bytes.toString(Charsets.UTF_8)).asJsonObject
    }

    private suspend fun download(
        url: String,
        target: File,
        expectedSize: Long,
        expectedSha1: String?
    ) = withContext(Dispatchers.IO) {
        require(url.startsWith("https://", ignoreCase = true)) { "Runtime URL должен использовать HTTPS." }
        target.parentFile?.mkdirs()
        val wanted = expectedSha1?.lowercase()?.takeIf { it.matches(Regex("[0-9a-f]{40}")) }
        if (target.isFile && target.length() > 0L &&
            (expectedSize <= 0L || target.length() == expectedSize) &&
            (wanted == null || sha1(target) == wanted)
        ) return@withContext

        val temporary = File(target.parentFile, target.name + ".part")
        var lastError: Exception? = null
        repeat(3) { attempt ->
            try {
                temporary.delete()
                val connection = URI(url).toURL().openConnection() as HttpURLConnection
                try {
                    connection.connectTimeout = 15_000
                    connection.readTimeout = 40_000
                    connection.instanceFollowRedirects = true
                    connection.setRequestProperty("User-Agent", "BountyLauncher/1.0.53 (Windows)")
                    val status = connection.responseCode
                    if (status !in 200..299) throw IOException("HTTP $status при загрузке runtime.")
                    connection.inputStream.use { input ->
                        temporary.outputStream().buffered(128 * 1024).use { output ->
                            input.copyTo(output, 128 * 1024)
                        }
                    }
                } finally {
                    connection.disconnect()
                }

                if (expectedSize > 0L && temporary.length() != expectedSize) {
                    throw IOException("Размер runtime-файла не совпал с Mojang: $target.")
                }
                if (wanted != null && sha1(temporary) != wanted) {
                    throw IOException("SHA-1 runtime-файла не совпал с Mojang: $target.")
                }
                try {
                    java.nio.file.Files.move(
                        temporary.toPath(), target.toPath(),
                        java.nio.file.StandardCopyOption.REPLACE_EXISTING,
                        java.nio.file.StandardCopyOption.ATOMIC_MOVE
                    )
                } catch (_: Exception) {
                    java.nio.file.Files.move(
                        temporary.toPath(), target.toPath(),
                        java.nio.file.StandardCopyOption.REPLACE_EXISTING
                    )
                }
                return@withContext
            } catch (e: Exception) {
                lastError = e
                temporary.delete()
                if (attempt < 2) kotlinx.coroutines.delay(250L * (attempt + 1))
            }
        }
        throw lastError ?: IOException("Не удалось загрузить Java runtime-файл.")
    }

    private fun safeResolve(root: File, relativePath: String): File {
        val base = root.canonicalFile
        val target = File(base, relativePath.replace('/', File.separatorChar)).canonicalFile
        require(target.toPath().startsWith(base.toPath())) {
            "Путь runtime-файла выходит за пределы его каталога."
        }
        return target
    }

    private fun sha1(file: File): String {
        val digest = MessageDigest.getInstance("SHA-1")
        file.inputStream().buffered(128 * 1024).use { input ->
            val buffer = ByteArray(128 * 1024)
            while (true) {
                val count = input.read(buffer)
                if (count < 0) break
                digest.update(buffer, 0, count)
            }
        }
        return digest.digest().joinToString("") { "%02x".format(Locale.ROOT, it) }
    }

    private fun sha1(bytes: ByteArray): String =
        MessageDigest.getInstance("SHA-1").digest(bytes)
            .joinToString("") { "%02x".format(Locale.ROOT, it) }
}

private fun JsonObject.string(key: String): String? =
    get(key)?.takeIf { !it.isJsonNull }?.asString

private fun JsonObject.long(key: String): Long =
    get(key)?.takeIf { !it.isJsonNull }?.asLong ?: 0L
