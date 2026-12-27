package com.bountygaming.bountylauncher

import com.google.gson.JsonArray
import com.google.gson.JsonElement
import com.google.gson.JsonObject
import com.google.gson.JsonParser
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.io.File
import java.io.IOException
import java.nio.charset.StandardCharsets
import java.util.UUID

data class DesktopPlayer(
    val username: String,
    val uuid: String,
    val accessToken: String = "0",
    val userType: String = "legacy",
    val xuid: String = ""
) {
    companion object {
        fun offline(username: String): DesktopPlayer {
            val clean = username.trim()
            require(clean.matches(Regex("[A-Za-z0-9_]{3,16}"))) {
                "Офлайн-ник должен содержать 3–16 латинских букв, цифр или подчёркиваний."
            }
            val uuid = UUID.nameUUIDFromBytes(
                ("OfflinePlayer:" + clean).toByteArray(StandardCharsets.UTF_8)
            ).toString().replace("-", "")
            return DesktopPlayer(username = clean, uuid = uuid)
        }
    }
}

data class DesktopLaunchResult(
    val process: Process,
    val logFile: File,
    val commandPreview: List<String>
)

/**
 * Builds a real Windows Java command from Mojang's version JSON.
 * Uses javaw.exe, Windows classpath separators and the extracted Windows DLL directory.
 */
class DesktopGameLauncher(
    private val paths: DesktopPaths = DesktopPaths(),
    private val installer: DesktopMinecraftInstaller = DesktopMinecraftInstaller(paths),
    private val runtimeManager: DesktopJavaRuntimeManager = DesktopJavaRuntimeManager(paths)
) {
    suspend fun launch(
        profile: LauncherProfile,
        player: DesktopPlayer,
        onProgress: (InstallationProgress) -> Unit = {}
    ): DesktopLaunchResult {
        require(profile.loader.equals("vanilla", ignoreCase = true)) {
            "Этот этап переноса запускает чистый Vanilla Minecraft. Поддержка загрузчиков переносится отдельно."
        }
        val installed = installer.install(profile.versionId, profile.id, onProgress)
        return launchInstalled(profile, player, installed, onProgress)
    }

    suspend fun launchInstalled(
        profile: LauncherProfile,
        player: DesktopPlayer,
        installed: InstalledMinecraftVersion,
        onProgress: (InstallationProgress) -> Unit = {},
        maximumRamMb: Int? = null
    ): DesktopLaunchResult = withContext(Dispatchers.IO) {
        val versionJson = JsonParser.parseString(
            installed.jsonFile.readText(Charsets.UTF_8)
        ).asJsonObject
        val runtime = runtimeManager.ensureRuntime(versionJson, onProgress)

        val profileRoot = paths.profileDirectory(profile.id)
        val gameDirectory = File(profileRoot, "minecraft")
        gameDirectory.mkdirs()
        val logDirectory = File(paths.logs, profile.id)
        logDirectory.mkdirs()
        val logFile = File(logDirectory, "latest.log")

        val classpathEntries = buildList {
            add(installed.clientJar.absolutePath)
            installed.libraryFiles.forEach { add(it.absolutePath) }
        }.distinct()
        val classpath = classpathEntries.joinToString(File.pathSeparator)

        val assetsIndex = versionJson.getAsJsonObject("assetIndex")?.string("id")
            ?: versionJson.string("assets")
            ?: profile.versionId
        val versionType = versionJson.string("type") ?: "release"
        val replacements = mapOf(
            "auth_player_name" to player.username,
            "version_name" to profile.versionId,
            "game_directory" to gameDirectory.absolutePath,
            "assets_root" to installed.assetsDirectory.absolutePath,
            "assets_index_name" to assetsIndex,
            "auth_uuid" to player.uuid,
            "auth_access_token" to player.accessToken,
            "auth_session" to player.accessToken,
            "user_type" to player.userType,
            "version_type" to versionType,
            "natives_directory" to installed.nativesDirectory.absolutePath,
            "launcher_name" to "Bounty Launcher",
            "launcher_version" to "1.0.53",
            "classpath" to classpath,
            "classpath_separator" to File.pathSeparator,
            "library_directory" to paths.libraries.absolutePath,
            "resolution_width" to "1280",
            "resolution_height" to "720",
            "clientid" to "",
            "auth_xuid" to player.xuid,
            "user_properties" to "{}"
        )

        val jvmArguments = mutableListOf<String>()
        jvmArguments += "-Xms512M"
        val heapMb = maximumRamMb?.coerceIn(1024, 32768) ?: recommendedMaxHeapMb()
        jvmArguments += "-Xmx" + heapMb + "M"
        jvmArguments += "-Djava.library.path=" + installed.nativesDirectory.absolutePath
        jvmArguments += "-Dorg.lwjgl.librarypath=" + installed.nativesDirectory.absolutePath

        val modernJvmArgs = versionJson.getAsJsonObject("arguments")?.getAsJsonArray("jvm")
        if (modernJvmArgs != null) {
            jvmArguments += resolveArguments(modernJvmArgs, replacements)
        } else {
            jvmArguments += "-cp"
            jvmArguments += classpath
        }

        if (jvmArguments.none { it == "-cp" || it == "-classpath" }) {
            jvmArguments += "-cp"
            jvmArguments += classpath
        }
        if (jvmArguments.none { it.startsWith("-Djava.library.path=") }) {
            jvmArguments += "-Djava.library.path=" + installed.nativesDirectory.absolutePath
        }

        val gameArguments = versionJson.getAsJsonObject("arguments")?.getAsJsonArray("game")
            ?.let { resolveArguments(it, replacements) }
            ?: tokenizeLegacyArguments(versionJson.string("minecraftArguments").orEmpty())
                .map { substitute(it, replacements) }

        if (gameArguments.isEmpty()) {
            throw IOException("В version.json отсутствуют аргументы запуска Minecraft.")
        }

        val javaw = File(runtime.home, "bin/javaw.exe")
        val javaExe = if (javaw.isFile) javaw else runtime.javaExecutable
        if (!javaExe.isFile) throw IOException("Java executable не найден: $javaExe")

        val command = buildList {
            add(javaExe.absolutePath)
            addAll(jvmArguments)
            add(installed.mainClass)
            addAll(gameArguments)
        }

        val startInfo = ProcessBuilder(command)
            .directory(gameDirectory)
            .redirectErrorStream(true)
            .redirectOutput(ProcessBuilder.Redirect.appendTo(logFile))
        val process = try {
            startInfo.start()
        } catch (e: Exception) {
            throw IOException("Не удалось запустить Minecraft через $javaExe: " + e.message, e)
        }

        DesktopLaunchResult(
            process = process,
            logFile = logFile,
            commandPreview = command.take(24)
        )
    }

    private fun recommendedMaxHeapMb(): Int {
        val bean = java.lang.management.ManagementFactory.getOperatingSystemMXBean()
        val totalBytes = listOf("getTotalMemorySize", "getTotalPhysicalMemorySize")
            .firstNotNullOfOrNull { methodName ->
                runCatching { bean.javaClass.getMethod(methodName).invoke(bean) as? Long }.getOrNull()
            }
        val totalMb = ((totalBytes ?: 8L * 1024L * 1024L * 1024L) / (1024L * 1024L)).toInt()
        val target = (totalMb * 0.50).toInt().coerceIn(1024, 8192)
        return (target / 256) * 256
    }

    private fun resolveArguments(
        values: JsonArray,
        replacements: Map<String, String>
    ): List<String> {
        val result = mutableListOf<String>()
        values.forEach { element ->
            when {
                element.isJsonPrimitive && element.asJsonPrimitive.isString -> {
                    result += substitute(element.asString, replacements)
                }
                element.isJsonObject -> {
                    val item = element.asJsonObject
                    if (!rulesAllow(item.getAsJsonArray("rules"))) return@forEach
                    val value = item.get("value") ?: return@forEach
                    when {
                        value.isJsonPrimitive && value.asJsonPrimitive.isString ->
                            result += substitute(value.asString, replacements)
                        value.isJsonArray ->
                            value.asJsonArray.forEach { child ->
                                if (child.isJsonPrimitive && child.asJsonPrimitive.isString) {
                                    result += substitute(child.asString, replacements)
                                }
                            }
                    }
                }
            }
        }
        return result
    }

    private fun rulesAllow(rules: JsonArray?): Boolean {
        if (rules == null) return true
        var allowed = false
        for (element in rules) {
            val rule = element.asJsonObject
            val os = rule.getAsJsonObject("os")
            val name = os?.string("name")
            val arch = os?.string("arch")
            val versionPattern = os?.string("version")
            val osMatches = (name == null || name == "windows") &&
                (arch == null || arch == "x86_64" || arch == "amd64") &&
                (versionPattern == null || Regex(versionPattern).containsMatchIn(System.getProperty("os.version", "")))
            val features = rule.getAsJsonObject("features")
            val featuresMatch = features == null || features.entrySet().all { entry ->
                val expected = runCatching { entry.value.asBoolean }.getOrDefault(false)
                val actual = false
                expected == actual
            }
            if (osMatches && featuresMatch) allowed = rule.string("action") == "allow"
        }
        return allowed
    }

    private fun substitute(value: String, replacements: Map<String, String>): String {
        var result = value
        replacements.forEach { (key, replacement) ->
            result = result.replace("$" + "{" + key + "}", replacement)
        }
        return result
    }

    private fun tokenizeLegacyArguments(input: String): List<String> {
        val result = mutableListOf<String>()
        val current = StringBuilder()
        var quote: Char? = null
        var escaped = false

        for (char in input) {
            when {
                escaped -> {
                    current.append(char)
                    escaped = false
                }
                char == '\\' && quote != null -> escaped = true
                quote != null && char == quote -> quote = null
                quote == null && (char == '"' || char == '\'') -> quote = char
                quote == null && char.isWhitespace() -> {
                    if (current.isNotEmpty()) {
                        result += current.toString()
                        current.clear()
                    }
                }
                else -> current.append(char)
            }
        }
        if (current.isNotEmpty()) result += current.toString()
        return result
    }
}

private fun JsonObject.string(key: String): String? =
    get(key)?.takeIf { !it.isJsonNull }?.asString
