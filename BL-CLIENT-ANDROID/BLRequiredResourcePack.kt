package com.israadev.nuxlauncher.core.resourcepack

import android.content.Context
import android.util.Base64
import org.json.JSONArray
import java.io.ByteArrayOutputStream
import java.io.File
import java.io.FileOutputStream
import java.net.HttpURLConnection
import java.net.URL
import java.security.MessageDigest
import java.util.zip.ZipFile

/**
 * Required BL-Client world pack.
 *
 * The archive is bundled for reliable first start, while the repository copy is fetched first
 * when online. The installed archive is always SHA-256 checked before it is trusted.
 */
object BLRequiredResourcePack {
    const val FILE_NAME = "BL-Client-Required.zip"
    private const val ASSET_NAME = "bl_required_pack.zip"
    private const val EXPECTED_SHA256 = "dd805a900a60623ae920be0014bb6b4b85ccaaa0c6e3184e4bec22af93ea4080"
    private const val REMOTE_B64 =
        "https://raw.githubusercontent.com/black1011f-bot/BOUNTY-LAUNCHER/bl-client-android-amber/BL-CLIENT-ANDROID/assets/BL-Client-Required-Pack.zip.b64"

    @Synchronized
    fun ensureInstalled(context: Context, gameDir: File): Result<Unit> = runCatching {
        require(gameDir.isDirectory || gameDir.mkdirs()) { "Не удалось открыть папку Minecraft." }
        val packsDir = File(gameDir, "resourcepacks")
        require(packsDir.isDirectory || packsDir.mkdirs()) { "Не удалось создать папку текстур." }
        val target = File(packsDir, FILE_NAME)

        val packWasValid = isValidPack(target)
        val optionsFile = File(gameDir, "options.txt")
        val wasExplicitlyDisabled = packWasValid && optionsFile.isFile && !isEnabled(gameDir, target.name)

        if (!packWasValid) {
            val bytes = downloadPack() ?: context.assets.open(ASSET_NAME).use { it.readBytes() }
            require(sha256(bytes) == EXPECTED_SHA256) { "Контрольная сумма встроенного набора не совпадает." }
            require(isValidArchive(bytes)) { "Архив обязательных текстур повреждён." }

            val temp = File(packsDir, ".$FILE_NAME.tmp")
            FileOutputStream(temp).use { output ->
                output.write(bytes)
                output.fd.sync()
            }
            require(isValidPack(temp)) { "Не удалось проверить установленный набор текстур." }
            if (target.exists() && !target.delete()) {
                temp.delete()
                error("Не удалось заменить повреждённый набор текстур.")
            }
            require(temp.renameTo(target)) {
                temp.delete()
                "Не удалось сохранить обязательный набор текстур."
            }
        }

        forceEnabled(gameDir, target.name)
        require(isValidPack(target)) { "Проверка обязательного набора текстур не пройдена." }
        if (wasExplicitlyDisabled) {
            error("Обязательный набор текстур был отключён. Он восстановлен и включён — нажми «Играть» ещё раз.")
        }
    }

    private fun isEnabled(gameDir: File, fileName: String): Boolean {
        val options = File(gameDir, "options.txt")
        val line = if (options.isFile) {
            options.useLines { lines -> lines.firstOrNull { it.startsWith("resourcePacks:") } }
        } else null
        val raw = line?.substringAfter(':') ?: return false
        return try {
            val packs = JSONArray(raw)
            (0 until packs.length()).any { packs.optString(it) == "file/$fileName" }
        } catch (_: Throwable) {
            false
        }
    }

    private fun downloadPack(): ByteArray? {
        var connection: HttpURLConnection? = null
        return try {
            connection = (URL(REMOTE_B64).openConnection() as HttpURLConnection).apply {
                connectTimeout = 8000
                readTimeout = 12000
                requestMethod = "GET"
                setRequestProperty("User-Agent", "BL-Client-Android")
            }
            if (connection.responseCode !in 200..299) return null
            val encoded = connection.inputStream.bufferedReader(Charsets.US_ASCII).use { it.readText().trim() }
            if (encoded.isEmpty() || encoded.length > 200_000) return null
            Base64.decode(encoded, Base64.DEFAULT).takeIf {
                sha256(it) == EXPECTED_SHA256 && isValidArchive(it)
            }
        } catch (_: Throwable) {
            null
        } finally {
            connection?.disconnect()
        }
    }

    private fun forceEnabled(gameDir: File, fileName: String) {
        val options = File(gameDir, "options.txt")
        val lines = if (options.isFile) options.readLines(Charsets.UTF_8).toMutableList() else mutableListOf()
        val requiredId = "file/$fileName"

        fun parseArray(value: String?): JSONArray {
            if (value.isNullOrBlank()) return JSONArray()
            return try { JSONArray(value) } catch (_: Throwable) { JSONArray() }
        }

        val oldPacksLine = lines.firstOrNull { it.startsWith("resourcePacks:") }
        val packs = parseArray(oldPacksLine?.substringAfter(':'))
        val ordered = JSONArray()
        ordered.put("vanilla")
        ordered.put(requiredId)
        for (i in 0 until packs.length()) {
            val item = packs.optString(i)
            if (item.isNotBlank() && item != "vanilla" && item != requiredId) ordered.put(item)
        }

        val incompatibleLine = lines.firstOrNull { it.startsWith("incompatibleResourcePacks:") }
        val incompatible = parseArray(incompatibleLine?.substringAfter(':'))
        val safeIncompatible = JSONArray()
        for (i in 0 until incompatible.length()) {
            val item = incompatible.optString(i)
            if (item.isNotBlank() && item != requiredId) safeIncompatible.put(item)
        }

        lines.removeAll { it.startsWith("resourcePacks:") || it.startsWith("incompatibleResourcePacks:") }
        lines.add("resourcePacks:$ordered")
        lines.add("incompatibleResourcePacks:$safeIncompatible")

        val temp = File(gameDir, ".options.txt.bl.tmp")
        temp.writeText(lines.joinToString("\n", postfix = "\n"), Charsets.UTF_8)
        if (options.exists() && !options.delete()) {
            temp.delete()
            error("Не удалось обновить настройки Minecraft.")
        }
        require(temp.renameTo(options)) {
            temp.delete()
            "Не удалось включить обязательный набор текстур."
        }
    }

    private fun isValidPack(file: File): Boolean {
        if (!file.isFile) return false
        return try {
            if (file.length() == 0L || sha256(file) != EXPECTED_SHA256) return false
            ZipFile(file).use { zip ->
                zip.getEntry("pack.mcmeta") != null &&
                    zip.getEntry("assets/minecraft/textures/block/stone.png") != null
            }
        } catch (_: Throwable) {
            false
        }
    }

    private fun isValidArchive(bytes: ByteArray): Boolean {
        val temp = File.createTempFile("bl-pack-check", ".zip")
        return try {
            FileOutputStream(temp).use { it.write(bytes) }
            ZipFile(temp).use { zip ->
                zip.getEntry("pack.mcmeta") != null &&
                    zip.getEntry("assets/minecraft/textures/block/stone.png") != null
            }
        } catch (_: Throwable) {
            false
        } finally {
            temp.delete()
        }
    }

    private fun sha256(bytes: ByteArray): String =
        MessageDigest.getInstance("SHA-256").digest(bytes).joinToString("") { "%02x".format(it) }

    private fun sha256(file: File): String {
        val digest = MessageDigest.getInstance("SHA-256")
        file.inputStream().use { input ->
            val buffer = ByteArray(16 * 1024)
            while (true) {
                val count = input.read(buffer)
                if (count < 0) break
                digest.update(buffer, 0, count)
            }
        }
        return digest.digest().joinToString("") { "%02x".format(it) }
    }
}
