package com.israadev.nuxlauncher.core.settings

import android.content.Context
import java.util.Locale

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
    private const val PREFS = "bounty_client_sound"

    fun load(context: Context): BLSoundConfig {
        val p = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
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

    fun save(context: Context, c: BLSoundConfig) {
        context.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit()
            .putInt("master", c.master.coerceIn(0, 100))
            .putInt("music", c.music.coerceIn(0, 100))
            .putInt("weather", c.weather.coerceIn(0, 100))
            .putInt("blocks", c.blocks.coerceIn(0, 100))
            .putInt("hostile", c.hostile.coerceIn(0, 100))
            .putInt("neutral", c.neutral.coerceIn(0, 100))
            .putInt("players", c.players.coerceIn(0, 100))
            .putInt("ambient", c.ambient.coerceIn(0, 100))
            .putInt("voice", c.voice.coerceIn(0, 100))
            .putInt("records", c.records.coerceIn(0, 100))
            .apply()
    }

    /** Apply saved levels to Minecraft's options.txt immediately before the Java game starts. */
    fun applyToOptions(context: Context, setOption: (String, String) -> Unit) {
        val c = load(context)
        fun level(value: Int) = String.format(Locale.US, "%.2f", value.coerceIn(0, 100) / 100f)
        setOption("soundCategory_master", level(c.master))
        setOption("soundCategory_music", level(c.music))
        setOption("soundCategory_weather", level(c.weather))
        setOption("soundCategory_block", level(c.blocks))
        setOption("soundCategory_hostile", level(c.hostile))
        setOption("soundCategory_neutral", level(c.neutral))
        setOption("soundCategory_player", level(c.players))
        setOption("soundCategory_ambient", level(c.ambient))
        setOption("soundCategory_voice", level(c.voice))
        setOption("soundCategory_record", level(c.records))
    }
}
