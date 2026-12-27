package com.bountygaming.bountylauncher

import com.google.gson.JsonArray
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
import java.util.zip.ZipFile

data class InstallationProgress(val fraction: Float, val message: String)

data class InstalledMinecraftVersion(
    val id: String,
    val mainClass: String,
    val jsonFile: File,
    val clientJar: File,
    val libraryFiles: List<File>,
    val nativesDirectory: File,
    val assetsDirectory: File,
    val assetIndexId: String?
)

/**
 * Native Windows Java Edition installation.
 * The Android backend skips desktop LWJGL libraries; this backend downloads Windows artifacts
 * and natives-windows-64 classifiers. Only official Vanilla game files are installed here.
 */
class DesktopMinecraftInstaller(
    private val paths: DesktopPaths = DesktopPaths()
) {
    private val manifestUrl = "https://piston-meta.mojang.com/mc/game/version_manifest_v2.json"

    suspend fun install(
        versionId: String,
        profileId: String,
        onProgress: (InstallationProgress) -> Unit = {}
    ): InstalledMinecraftVersion = withContext(Dispatchers.IO) {
        paths.createDirectories()
        require(versionId.isNotBlank()) { "Не выбрана версия Minecraft." }
        paths.profileDirectory(profileId).mkdirs()

        report(onProgress, 0.01f, "Получаем официальный каталог Mojang…")
        val manifest = getJson(manifestUrl)
        val versionEntry = manifest.getAsJsonArray("versions")
            .firstOrNull { it.asJsonObject.string("id") == versionId }
            ?.asJsonObject
            ?: throw IOException("Версия $versionId отсутствует в официальном каталоге Mojang.")

        val versionUrl = versionEntry.string("url")
            ?: throw IOException("У версии $versionId нет адреса version JSON.")
        val versionDirectory = paths.versionDirectory(versionId)
        versionDirectory.mkdirs()

        report(onProgress, 0.04f, "Загружаем метаданные $versionId…")
        val versionFile = File(versionDirectory, "$versionId.json")
        download(versionUrl, versionFile, expectedSha1 = versionEntry.string("sha1"))
        val detail = JsonParser.parseString(versionFile.readText(Charsets.UTF_8)).asJsonObject
        val mainClass = detail.string("mainClass")
            ?: throw IOException("В метаданных $versionId отсутствует mainClass.")

        val client = detail.getAsJsonObject("downloads")?.getAsJsonObject("client")
            ?: throw IOException("В метаданных $versionId отсутствует client.jar.")
        val clientUrl = client.string("url")
            ?: throw IOException("У $versionId отсутствует URL client.jar.")
        val clientJar = File(versionDirectory, "$versionId.jar")
        report(onProgress, 0.08f, "Загружаем client.jar Minecraft $versionId…")
        download(clientUrl, clientJar, client.long("size"), client.string("sha1"))

        val libraries = detail.getAsJsonArray("libraries") ?: JsonArray()
        val nativeDirectory = File(versionDirectory, "$versionId-natives")
        nativeDirectory.deleteRecursively()
        nativeDirectory.mkdirs()
        val allowedLibraries = libraries.mapNotNull { element ->
            val library = element.asJsonObject
            if (isAllowedOnWindows(library)) library else null
        }
        val libraryFiles = java.util.Collections.synchronizedList(mutableListOf<File>())
        val nativeJars = java.util.Collections.synchronizedList(mutableListOf<Pair<File, JsonObject>>())
        val libraryProgress = AtomicInteger()

        report(onProgress, 0.12f, "Загружаем библиотеки Windows…")
        coroutineScope {
            val semaphore = Semaphore(12)
            allowedLibraries.map { library ->
                async(Dispatchers.IO) {
                    semaphore.withPermit {
                        downloadLibraryArtifact(library, nativeClassifier = false)?.let { libraryFiles.add(it) }
                        downloadLibraryArtifact(library, nativeClassifier = true)?.let { nativeJars.add(it to library) }
                        val completed = libraryProgress.incrementAndGet()
                        val fraction = 0.12f + (completed.toFloat() / allowedLibraries.size.coerceAtLeast(1)) * 0.40f
                        report(onProgress, fraction, "Библиотеки Minecraft ($completed/${allowedLibraries.size})…")
                    }
                }
            }.awaitAll()
        }

        report(onProgress, 0.54f, "Распаковываем Windows native libraries…")
        nativeJars.distinctBy { it.first.absolutePath }.forEach { (jar, library) -> extractNatives(jar, nativeDirectory, library) }

        var assetIndexId: String? = null
        val assetIndex = detail.getAsJsonObject("assetIndex")
        if (assetIndex != null) {
            assetIndexId = assetIndex.string("id") ?: versionId
            val assetIndexUrl = assetIndex.string("url")
                ?: throw IOException("У asset index $assetIndexId отсутствует URL.")
            val indexFile = File(File(paths.assets, "indexes"), "$assetIndexId.json")
            report(onProgress, 0.58f, "Загружаем индекс игровых ресурсов…")
            download(assetIndexUrl, indexFile, expectedSha1 = assetIndex.string("sha1"))

            val index = JsonParser.parseString(indexFile.readText(Charsets.UTF_8)).asJsonObject
            val objects = index.getAsJsonObject("objects") ?: JsonObject()
            val entries = objects.entrySet().toList()
            val completedObjects = AtomicInteger()
            val semaphore = Semaphore(20)

            report(onProgress, 0.62f, "Загружаем звуки, музыку и ресурсы Minecraft…")
            coroutineScope {
                entries.map { entry ->
                    async(Dispatchers.IO) {
                        semaphore.withPermit {
                            val obj = entry.value.asJsonObject
                            val hash = obj.string("hash").orEmpty()
                            require(hash.matches(Regex("[0-9a-f]{40}"))) {
                                "В asset index найден некорректный SHA-1."
                            }
                            val prefix = hash.substring(0, 2)
                            val target = File(File(paths.assets, "objects/$prefix"), hash)
                            download(
                                "https://resources.download.minecraft.net/$prefix/$hash",
                                target,
                                obj.long("size"),
                                hash
                            )
                            val completed = completedObjects.incrementAndGet()
                            if (completed % 20 == 0 || completed == entries.size) {
                                val fraction = 0.62f + (completed.toFloat() / entries.size.coerceAtLeast(1)) * 0.36f
                                report(onProgress, fraction, "Игровые ресурсы ($completed/${entries.size})…")
                            }
                        }
                    }
                }.awaitAll()
            }

            val virtualRoot = when {
                index.get("virtual")?.asBoolean == true -> File(paths.assets, "virtual/$assetIndexId")
                index.get("map_to_resources")?.asBoolean == true -> File(paths.assets, "virtual/legacy")
                else -> null
            }
            if (virtualRoot != null) {
                report(onProgress, 0.985f, "Подготавливаем структуру старых игровых ресурсов…")
                objects.entrySet().forEach { entry ->
                    val obj = entry.value.asJsonObject
                    val hash = obj.string("hash").orEmpty()
                    val prefix = hash.take(2)
                    val source = File(File(paths.assets, "objects/$prefix"), hash)
                    val destination = safeResolve(virtualRoot, entry.key)
                    if (source.isFile && (!destination.isFile || destination.length() != source.length())) {
                        destination.parentFile?.mkdirs()
                        source.copyTo(destination, overwrite = true)
                    }
                }
            }
        }

        val profileDirectory = paths.profileDirectory(profileId)
        profileDirectory.mkdirs()
        File(profileDirectory, "minecraft-version.txt").writeText(versionId, Charsets.UTF_8)

        val installed = InstalledMinecraftVersion(
            id = versionId,
            mainClass = mainClass,
            jsonFile = versionFile,
            clientJar = clientJar,
            libraryFiles = libraryFiles.distinctBy { it.absolutePath },
            nativesDirectory = nativeDirectory,
            assetsDirectory = paths.assets,
            assetIndexId = assetIndexId
        )
        report(onProgress, 1f, "Minecraft $versionId установлен.")
        installed
    }

    fun loadInstalledVersion(profileId: String, versionId: String): InstalledMinecraftVersion? {
        if (!isInstalled(profileId, versionId)) return null
        return runCatching {
            val versionDirectory = paths.versionDirectory(versionId)
            val versionFile = File(versionDirectory, "$versionId.json")
            val clientJar = File(versionDirectory, "$versionId.jar")
            val detail = JsonParser.parseString(versionFile.readText(Charsets.UTF_8)).asJsonObject
            val mainClass = detail.string("mainClass") ?: return null
            val nativesDirectory = File(versionDirectory, "$versionId-natives")
            if (!nativesDirectory.isDirectory) return null
            val libraries = detail.getAsJsonArray("libraries") ?: JsonArray()
            val libraryFiles = libraries.mapNotNull { element ->
                val library = element.asJsonObject
                if (!isAllowedOnWindows(library)) return@mapNotNull null
                val downloads = library.getAsJsonObject("downloads")
                val artifact = downloads?.getAsJsonObject("artifact")
                val path = artifact?.string("path") ?: mavenPath(library.string("name").orEmpty())
                    ?: return@mapNotNull null
                val file = safeResolve(paths.libraries, path)
                if (file.isFile && file.length() > 0L) file else null
            }
            val artifactCount = libraries.count { element ->
                val library = element.asJsonObject
                isAllowedOnWindows(library) && library.getAsJsonObject("downloads")?.getAsJsonObject("artifact") != null
            }
            if (libraryFiles.size != artifactCount) return null
            val assetIndexId = detail.getAsJsonObject("assetIndex")?.string("id") ?: detail.string("assets")
            InstalledMinecraftVersion(
                id = versionId,
                mainClass = mainClass,
                jsonFile = versionFile,
                clientJar = clientJar,
                libraryFiles = libraryFiles,
                nativesDirectory = nativesDirectory,
                assetsDirectory = paths.assets,
                assetIndexId = assetIndexId
            )
        }.getOrNull()
    }

    fun isInstalled(profileId: String, versionId: String): Boolean {
        val profileDirectory = paths.profileDirectory(profileId)
        val marker = File(profileDirectory, "minecraft-version.txt")
        return marker.isFile && marker.readText(Charsets.UTF_8).trim() == versionId &&
            paths.isVersionInstalled(versionId)
    }

    private suspend fun report(callback: (InstallationProgress) -> Unit, fraction: Float, message: String) {
        withContext(Dispatchers.Main.immediate) {
            callback(InstallationProgress(fraction.coerceIn(0f, 1f), message))
        }
    }

    private suspend fun downloadLibraryArtifact(library: JsonObject, nativeClassifier: Boolean): File? {
        val downloads = library.getAsJsonObject("downloads")
        val classifier = if (nativeClassifier) windowsNativeClassifier(library) else null
        if (nativeClassifier && classifier == null) return null
        val artifact = if (nativeClassifier) {
            downloads?.getAsJsonObject("classifiers")?.getAsJsonObject(classifier!!) ?: return null
        } else {
            downloads?.getAsJsonObject("artifact")
        }

        val coordinate = library.string("name").orEmpty()
        val relativePath = artifact?.string("path") ?: mavenPath(coordinate, classifier) ?: return null
        val target = safeResolve(paths.libraries, relativePath)
        val url = artifact?.string("url") ?: mavenUrl(library, relativePath) ?: return null
        download(url, target, artifact?.long("size") ?: 0L, artifact?.string("sha1"))
        return target
    }

    private fun isAllowedOnWindows(library: JsonObject): Boolean {
        val rules = library.getAsJsonArray("rules") ?: return true
        var allowed = false
        for (element in rules) {
            val rule = element.asJsonObject
            val os = rule.getAsJsonObject("os")
            val osName = os?.string("name")
            val osArch = os?.string("arch")
            val osMatches = (osName == null || osName == "windows") &&
                (osArch == null || osArch == "x86_64" || osArch == "amd64")
            val features = rule.getAsJsonObject("features")
            val featureMatches = features == null || features.entrySet().all { entry ->
                val expected = runCatching { entry.value.asBoolean }.getOrDefault(false)
                val actual = entry.key == "has_quick_plays_support"
                expected == actual
            }
            if (osMatches && featureMatches) allowed = rule.string("action") == "allow"
        }
        return allowed
    }

    private fun windowsNativeClassifier(library: JsonObject): String? {
        val template = library.getAsJsonObject("natives")?.string("windows") ?: return null
        val classifier = template.replace("\$" + "{arch}", "64")
        return classifier.takeIf {
            library.getAsJsonObject("downloads")?.getAsJsonObject("classifiers")?.has(it) == true
        }
    }

    private fun mavenPath(coordinate: String, classifier: String? = null): String? {
        val parts = coordinate.split(':')
        if (parts.size < 3) return null
        val group = parts[0].replace('.', '/')
        val artifact = parts[1]
        val version = parts[2]
        val suffix = classifier ?: parts.getOrNull(3)
        val fileName = buildString {
            append(artifact).append('-').append(version)
            if (!suffix.isNullOrBlank()) append('-').append(suffix)
            if (parts.size > 4) append('-').append(parts.drop(4).joinToString("-"))
            append(".jar")
        }
        return "$group/$artifact/$version/$fileName"
    }

    private fun mavenUrl(library: JsonObject, relativePath: String): String? {
        val repository = library.string("url") ?: "https://libraries.minecraft.net/"
        return repository.trimEnd('/') + "/" + relativePath
    }

    private fun extractNatives(jarFile: File, destination: File, library: JsonObject) {
        val excludes = library.getAsJsonObject("extract")
            ?.getAsJsonArray("exclude")?.mapNotNull { runCatching { it.asString }.getOrNull() }.orEmpty()
        ZipFile(jarFile).use { zip ->
            val entries = zip.entries()
            while (entries.hasMoreElements()) {
                val entry = entries.nextElement()
                if (entry.isDirectory) continue
                val path = entry.name.replace('\\', '/')
                if (path.startsWith("META-INF/") || excludes.any { path.startsWith(it) }) continue
                if (!path.endsWith(".dll", ignoreCase = true)) continue
                val output = safeResolve(destination, path)
                output.parentFile?.mkdirs()
                zip.getInputStream(entry).use { input ->
                    output.outputStream().use { out -> input.copyTo(out) }
                }
            }
        }
    }

    private fun getJson(url: String): JsonObject {
        val connection = URI(url).toURL().openConnection() as HttpURLConnection
        try {
            connection.connectTimeout = 12_000
            connection.readTimeout = 25_000
            connection.setRequestProperty("User-Agent", "BountyLauncher/1.0.53 (Windows)")
            val status = connection.responseCode
            if (status !in 200..299) throw IOException("HTTP $status при запросе $url")
            return JsonParser.parseString(
                connection.inputStream.bufferedReader(Charsets.UTF_8).use { it.readText() }
            ).asJsonObject
        } finally {
            connection.disconnect()
        }
    }

    private suspend fun download(
        url: String,
        target: File,
        expectedSize: Long = 0L,
        expectedSha1: String? = null
    ) = withContext(Dispatchers.IO) {
        require(url.startsWith("https://", ignoreCase = true)) {
            "Разрешены только HTTPS-адреса загрузки."
        }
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
                    if (status !in 200..299) throw IOException("HTTP $status при загрузке файла.")
                    connection.inputStream.use { input ->
                        temporary.outputStream().buffered(128 * 1024).use { output ->
                            input.copyTo(output, 128 * 1024)
                        }
                    }
                } finally {
                    connection.disconnect()
                }

                if (expectedSize > 0L && temporary.length() != expectedSize) {
                    throw IOException("Размер загруженного файла не совпал с Mojang.")
                }
                if (wanted != null && sha1(temporary) != wanted) {
                    throw IOException("SHA-1 загруженного файла не совпал с Mojang.")
                }
                try {
                    java.nio.file.Files.move(
                        temporary.toPath(),
                        target.toPath(),
                        java.nio.file.StandardCopyOption.REPLACE_EXISTING,
                        java.nio.file.StandardCopyOption.ATOMIC_MOVE
                    )
                } catch (_: Exception) {
                    java.nio.file.Files.move(
                        temporary.toPath(),
                        target.toPath(),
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
        throw lastError ?: IOException("Не удалось загрузить $url")
    }

    private fun sha1(file: File): String {
        val digest = MessageDigest.getInstance("SHA-1")
        file.inputStream().buffered(128 * 1024).use { input ->
            val buffer = ByteArray(128 * 1024)
            while (true) {
                val read = input.read(buffer)
                if (read < 0) break
                digest.update(buffer, 0, read)
            }
        }
        return digest.digest().joinToString("") { "%02x".format(Locale.ROOT, it) }
    }

    private fun safeResolve(root: File, relativePath: String): File {
        val base = root.canonicalFile
        val candidate = File(base, relativePath.replace('/', File.separatorChar)).canonicalFile
        require(candidate.toPath().startsWith(base.toPath())) {
            "Путь загружаемой библиотеки выходит за пределы каталога Minecraft."
        }
        return candidate
    }
}

private fun JsonObject.string(key: String): String? =
    get(key)?.takeIf { !it.isJsonNull }?.asString

private fun JsonObject.long(key: String): Long =
    get(key)?.takeIf { !it.isJsonNull }?.asLong ?: 0L
