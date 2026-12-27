package com.bountygaming.bountylauncher

import java.io.File
import java.util.Locale
import java.util.prefs.Preferences

data class BLSoundConfig(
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

object BLSoundPrefs {
    private const val PREFS = "com.bountygaming.bountylauncher/sound"

    fun load(): BLSoundConfig {
        val p = Preferences.userRoot().node(PREFS)
        return BLSoundConfig(
            master = p.getInt("master", 100).coerceIn(0, 100),
            music = p.getInt("music", 70).coerceIn(0, 100),
            weather = p.getInt("weather", 70).coerceIn(0, 100),
            blocks = p.getInt("blocks", 85).coerceIn(0, 100),
            hostile = p.getInt("hostile", 80).coerceIn(0, 100),
            neutral = p.getInt("neutral", 80).coerceIn(0, 100),
            players = p.getInt("players", 80).coerceIn(0, 100),
            ambient = p.getInt("ambient", 75).coerceIn(0, 100),
            voice = p.getInt("voice", 80).coerceIn(0, 100),
            records = p.getInt("records", 80).coerceIn(0, 100)
        )
    }

    fun save(c: BLSoundConfig) {
        val p = Preferences.userRoot().node(PREFS)
        p.putInt("master", c.master.coerceIn(0, 100))
        p.putInt("music", c.music.coerceIn(0, 100))
        p.putInt("weather", c.weather.coerceIn(0, 100))
        p.putInt("blocks", c.blocks.coerceIn(0, 100))
        p.putInt("hostile", c.hostile.coerceIn(0, 100))
        p.putInt("neutral", c.neutral.coerceIn(0, 100))
        p.putInt("players", c.players.coerceIn(0, 100))
        p.putInt("ambient", c.ambient.coerceIn(0, 100))
        p.putInt("voice", c.voice.coerceIn(0, 100))
        p.putInt("records", c.records.coerceIn(0, 100))
        p.flush()
    }

    fun writeOptions(gameDir: File, c: BLSoundConfig): Boolean = runCatching {
        val file = File(gameDir, "options.txt")
        val parent = file.parentFile ?: return@runCatching false
        if (!parent.exists() && !parent.mkdirs()) return@runCatching false
        fun level(value: Int) = String.format(Locale.US, "%.2f", value.coerceIn(0, 100) / 100f)

        val values = linkedMapOf(
            "soundCategory_master" to level(c.master),
            "soundCategory_music" to level(c.music),
            "soundCategory_weather" to level(c.weather),
            "soundCategory_block" to level(c.blocks),
            "soundCategory_hostile" to level(c.hostile),
            "soundCategory_neutral" to level(c.neutral),
            "soundCategory_player" to level(c.players),
            "soundCategory_ambient" to level(c.ambient),
            "soundCategory_voice" to level(c.voice),
            "soundCategory_record" to level(c.records)
        )
        val existing = if (file.isFile) file.readLines(Charsets.UTF_8) else emptyList()
        val written = HashSet<String>()
        val output = existing.map { line ->
            val colon = line.indexOf(':')
            if (colon <= 0) line else {
                val key = line.substring(0, colon).trim()
                val value = values[key]
                if (value == null) line else {
                    written.add(key)
                    "$key:$value"
                }
            }
        }.toMutableList()
        values.forEach { (key, value) -> if (key !in written) output.add("$key:$value") }

        val temp = File(parent, "options.txt.bounty-sound.tmp")
        temp.writeText(output.joinToString("\n", postfix = "\n"), Charsets.UTF_8)
        try {
            java.nio.file.Files.move(
                temp.toPath(), file.toPath(),
                java.nio.file.StandardCopyOption.REPLACE_EXISTING,
                java.nio.file.StandardCopyOption.ATOMIC_MOVE
            )
        } catch (_: Exception) {
            java.nio.file.Files.move(
                temp.toPath(), file.toPath(),
                java.nio.file.StandardCopyOption.REPLACE_EXISTING
            )
        }
        file.isFile && file.length() > 0L
    }.getOrDefault(false)
}
