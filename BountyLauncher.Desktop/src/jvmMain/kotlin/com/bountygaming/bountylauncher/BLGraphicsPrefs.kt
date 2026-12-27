package com.bountygaming.bountylauncher

import java.io.File
import java.util.Locale
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.asStateFlow

data class BLGraphicsConfig(
    val preset: String = "auto",
    val renderDistance: Int = 6,
    val simulationDistance: Int = 5,
    val fpsLimit: Int = 60,
    val graphicsPreset: String = "fast",
    val clouds: String = "fast",
    val particles: Int = 1,
    val smoothLighting: Boolean = true,
    val entityShadows: Boolean = false,
    val mipmapLevels: Int = 2,
    val entityDistancePercent: Int = 90,
    val biomeBlendRadius: Int = 1,
    val vsync: Boolean = false
)

object BLGraphicsPrefs {
    private const val PREFS = "com.bountygaming.bountylauncher/graphics"
    private val mutableConfig = MutableStateFlow<BLGraphicsConfig?>(null)
    val changes = mutableConfig.asStateFlow()

    fun profile(id: String): BLGraphicsConfig {
        val totalRamMb = totalPhysicalMemoryMb()
        return when (id) {
            "performance" -> BLGraphicsConfig(
                preset = id, renderDistance = 5, simulationDistance = 5, fpsLimit = 60,
                graphicsPreset = "fast", clouds = "off", particles = 2,
                smoothLighting = false, entityShadows = false,
                mipmapLevels = 0, entityDistancePercent = 65,
                biomeBlendRadius = 0, vsync = false
            )
            "balanced" -> BLGraphicsConfig(
                preset = id, renderDistance = 6, simulationDistance = 5, fpsLimit = 60,
                graphicsPreset = "fast", clouds = "fast", particles = 1,
                smoothLighting = true, entityShadows = false,
                mipmapLevels = 2, entityDistancePercent = 90,
                biomeBlendRadius = 1, vsync = false
            )
            "quality" -> BLGraphicsConfig(
                preset = id, renderDistance = 10, simulationDistance = 7, fpsLimit = 90,
                graphicsPreset = "fancy", clouds = "fancy", particles = 0,
                smoothLighting = true, entityShadows = true,
                mipmapLevels = 4, entityDistancePercent = 125,
                biomeBlendRadius = 3, vsync = true
            )
            else -> when {
                totalRamMb < 4500 -> BLGraphicsConfig(
                    preset = "auto", renderDistance = 5, simulationDistance = 5, fpsLimit = 45,
                    graphicsPreset = "fast", clouds = "off", particles = 2,
                    smoothLighting = false, entityShadows = false,
                    mipmapLevels = 0, entityDistancePercent = 65,
                    biomeBlendRadius = 0, vsync = false
                )
                totalRamMb < 7000 -> BLGraphicsConfig(
                    preset = "auto", renderDistance = 6, simulationDistance = 5, fpsLimit = 60,
                    graphicsPreset = "fast", clouds = "fast", particles = 1,
                    smoothLighting = true, entityShadows = false,
                    mipmapLevels = 2, entityDistancePercent = 90,
                    biomeBlendRadius = 1, vsync = false
                )
                else -> BLGraphicsConfig(
                    preset = "auto", renderDistance = 8, simulationDistance = 6, fpsLimit = 60,
                    graphicsPreset = "fast", clouds = "fast", particles = 1,
                    smoothLighting = true, entityShadows = false,
                    mipmapLevels = 3, entityDistancePercent = 100,
                    biomeBlendRadius = 2, vsync = false
                )
            }
        }
    }

    fun load(): BLGraphicsConfig {
        val prefs = java.util.prefs.Preferences.userRoot().node(PREFS)
        val preset = prefs.get("preset", "auto")
        val defaults = profile(preset)
        val loaded = defaults.copy(
            preset = preset,
            renderDistance = prefs.getInt("renderDistance", defaults.renderDistance).coerceIn(2, 32),
            simulationDistance = prefs.getInt("simulationDistance", defaults.simulationDistance).coerceIn(5, 32),
            fpsLimit = prefs.getInt("fpsLimit", defaults.fpsLimit).coerceIn(30, 260),
            graphicsPreset = prefs.getString("graphicsPreset", defaults.graphicsPreset)
                ?.takeIf { it == "fast" || it == "fancy" } ?: defaults.graphicsPreset,
            clouds = prefs.getString("clouds", defaults.clouds)
                ?.takeIf { it == "off" || it == "fast" || it == "fancy" } ?: defaults.clouds,
            particles = prefs.getInt("particles", defaults.particles).coerceIn(0, 2),
            smoothLighting = prefs.getBoolean("smoothLighting", defaults.smoothLighting),
            entityShadows = prefs.getBoolean("entityShadows", defaults.entityShadows),
            mipmapLevels = prefs.getInt("mipmapLevels", defaults.mipmapLevels).coerceIn(0, 4),
            entityDistancePercent = prefs.getInt("entityDistancePercent", defaults.entityDistancePercent).coerceIn(50, 200),
            biomeBlendRadius = prefs.getInt("biomeBlendRadius", defaults.biomeBlendRadius).coerceIn(0, 7),
            vsync = prefs.getBoolean("vsync", defaults.vsync)
        )
        mutableConfig.value = loaded
        return loaded
    }

    fun save(config: BLGraphicsConfig) {
        val prefs = java.util.prefs.Preferences.userRoot().node(PREFS)
        prefs.put("preset", config.preset)
        prefs.putInt("renderDistance", config.renderDistance.coerceIn(2, 32))
        prefs.putInt("simulationDistance", config.simulationDistance.coerceIn(5, 32))
        prefs.putInt("fpsLimit", config.fpsLimit.coerceIn(30, 260))
        prefs.put("graphicsPreset", config.graphicsPreset)
        prefs.put("clouds", config.clouds)
        prefs.putInt("particles", config.particles.coerceIn(0, 2))
        prefs.putBoolean("smoothLighting", config.smoothLighting)
        prefs.putBoolean("entityShadows", config.entityShadows)
        prefs.putInt("mipmapLevels", config.mipmapLevels.coerceIn(0, 4))
        prefs.putInt("entityDistancePercent", config.entityDistancePercent.coerceIn(50, 200))
        prefs.putInt("biomeBlendRadius", config.biomeBlendRadius.coerceIn(0, 7))
        prefs.putBoolean("vsync", config.vsync)
        prefs.flush()
        mutableConfig.value = config
    }

    /**
     * Writes the saved profile to the selected Java instance, preserving every unrelated
     * Minecraft/loader option. A temporary file avoids leaving a truncated options.txt
     * if Android interrupts the write.
     */
    fun writeOptions(gameDir: File, config: BLGraphicsConfig): Boolean = runCatching {
        val file = File(gameDir, "options.txt")
        val parent = file.parentFile ?: return@runCatching false
        if (!parent.exists() && !parent.mkdirs()) return@runCatching false

        val fast = config.graphicsPreset == "fast"
        val cloudValue = when (config.clouds) {
            "off" -> "false"
            "fast" -> "fast"
            else -> "true"
        }
        val values = linkedMapOf(
            "maxFps" to config.fpsLimit.coerceIn(30, 260).toString(),
            "renderDistance" to config.renderDistance.coerceIn(2, 32).toString(),
            "simulationDistance" to config.simulationDistance.coerceIn(5, 32).toString(),
            "graphicsMode" to if (fast) "0" else "1",
            "graphicsPreset" to if (fast) "fast" else "fancy",
            "fancyGraphics" to (!fast).toString(),
            "clouds" to (config.clouds != "off").toString(),
            "renderClouds" to cloudValue,
            "particles" to config.particles.coerceIn(0, 2).toString(),
            "entityShadows" to config.entityShadows.toString(),
            "ao" to config.smoothLighting.toString(),
            "mipmapLevels" to config.mipmapLevels.coerceIn(0, 4).toString(),
            "entityDistanceScaling" to String.format(
                Locale.US, "%.2f",
                config.entityDistancePercent.coerceIn(50, 200) / 100f
            ),
            "biomeBlendRadius" to config.biomeBlendRadius.coerceIn(0, 7).toString(),
            "enableVsync" to config.vsync.toString()
        )

        val existing = if (file.isFile) file.readLines(Charsets.UTF_8) else emptyList()
        val written = HashSet<String>()
        val output = existing.map { line ->
            val colon = line.indexOf(':')
            if (colon <= 0) line
            else {
                val key = line.substring(0, colon).trim()
                val value = values[key]
                if (value == null) line else {
                    written.add(key)
                    "$key:$value"
                }
            }
        }.toMutableList()

        values.forEach { (key, value) ->
            if (key !in written) output.add("$key:$value")
        }

        val temp = File(parent, "options.txt.bl-client.tmp")
        temp.writeText(output.joinToString("\n", postfix = "\n"), Charsets.UTF_8)
        if (!temp.renameTo(file)) {
            file.writeText(temp.readText(Charsets.UTF_8), Charsets.UTF_8)
            temp.delete()
        }
        file.isFile && file.length() > 0L
    }.getOrDefault(false)

    fun applyToOptions(setOption: (String, String) -> Unit) {
        val c = load()
        val fast = c.graphicsPreset == "fast"
        val clouds = when (c.clouds) {
            "off" -> "false"
            "fast" -> "fast"
            else -> "true"
        }
        setOption("maxFps", c.fpsLimit.coerceIn(30, 260).toString())
        setOption("renderDistance", c.renderDistance.coerceIn(2, 32).toString())
        setOption("simulationDistance", c.simulationDistance.coerceIn(5, 32).toString())
        setOption("graphicsMode", if (fast) "0" else "1")
        setOption("graphicsPreset", if (fast) "fast" else "fancy")
        setOption("fancyGraphics", (!fast).toString())
        setOption("clouds", (c.clouds != "off").toString())
        setOption("renderClouds", clouds)
        setOption("particles", c.particles.coerceIn(0, 2).toString())
        setOption("entityShadows", c.entityShadows.toString())
        setOption("ao", c.smoothLighting.toString())
        setOption("mipmapLevels", c.mipmapLevels.coerceIn(0, 4).toString())
        setOption("entityDistanceScaling", String.format(Locale.US, "%.2f",
            c.entityDistancePercent.coerceIn(50, 200) / 100f))
        setOption("biomeBlendRadius", c.biomeBlendRadius.coerceIn(0, 7).toString())
        setOption("enableVsync", c.vsync.toString())
    }
    /**
     * Reads the Minecraft options file after a play session and mirrors the real in-game
     * settings back into the BOUNTY profile. Missing keys retain the last client value.
     */
    fun readOptions(gameDir: File): BLGraphicsConfig? {
        val file = File(gameDir, "options.txt")
        if (!file.isFile || file.length() <= 0L) return null
        val values = runCatching {
            file.readLines().mapNotNull { line ->
                val split = line.indexOf(':')
                if (split <= 0) null
                else line.substring(0, split).trim() to line.substring(split + 1).trim().trim('"')
            }.toMap()
        }.getOrNull() ?: return null
        val keys = setOf(
            "maxFps", "renderDistance", "simulationDistance", "graphicsMode", "graphicsPreset",
            "fancyGraphics", "renderClouds", "clouds", "particles", "entityShadows", "ao",
            "mipmapLevels", "entityDistanceScaling", "biomeBlendRadius", "enableVsync"
        )
        if (values.keys.none { it in keys }) return null
        val old = load()
        val fancy = values["graphicsPreset"]?.equals("fancy", true) == true ||
            values["graphicsMode"] == "1" ||
            values["fancyGraphics"]?.equals("true", true) == true
        val cloudValue = values["renderClouds"] ?: values["clouds"]
        val clouds = when {
            cloudValue == null -> old.clouds
            cloudValue.equals("false", true) || cloudValue.equals("off", true) -> "off"
            cloudValue.equals("fast", true) -> "fast"
            else -> "fancy"
        }
        val entityScale = values["entityDistanceScaling"]?.toFloatOrNull()
        val synced = old.copy(
            preset = "custom",
            renderDistance = values["renderDistance"]?.toIntOrNull()?.coerceIn(2, 32) ?: old.renderDistance,
            simulationDistance = values["simulationDistance"]?.toIntOrNull()?.coerceIn(5, 32) ?: old.simulationDistance,
            fpsLimit = values["maxFps"]?.toIntOrNull()?.coerceIn(30, 260) ?: old.fpsLimit,
            graphicsPreset = if (values["graphicsMode"] == null &&
                values["graphicsPreset"] == null && values["fancyGraphics"] == null
            ) old.graphicsPreset else if (fancy) "fancy" else "fast",
            clouds = clouds,
            particles = values["particles"]?.toIntOrNull()?.coerceIn(0, 2) ?: old.particles,
            smoothLighting = values["ao"]?.toBooleanStrictOrNull() ?: old.smoothLighting,
            entityShadows = values["entityShadows"]?.toBooleanStrictOrNull() ?: old.entityShadows,
            mipmapLevels = values["mipmapLevels"]?.toIntOrNull()?.coerceIn(0, 4) ?: old.mipmapLevels,
            entityDistancePercent = entityScale?.let { (it * 100f).toInt().coerceIn(50, 200) }
                ?: old.entityDistancePercent,
            biomeBlendRadius = values["biomeBlendRadius"]?.toIntOrNull()?.coerceIn(0, 7) ?: old.biomeBlendRadius,
            vsync = values["enableVsync"]?.toBooleanStrictOrNull() ?: old.vsync
        )
        save(synced)
        return synced
    }

    private fun totalPhysicalMemoryMb(): Int {
        val bean = java.lang.management.ManagementFactory.getOperatingSystemMXBean()
        val bytes = listOf("getTotalMemorySize", "getTotalPhysicalMemorySize")
            .firstNotNullOfOrNull { name ->
                runCatching { bean.javaClass.getMethod(name).invoke(bean) as? Long }.getOrNull()
            } ?: (8L * 1024L * 1024L * 1024L)
        return (bytes / (1024L * 1024L)).toInt().coerceAtLeast(1024)
    }

}
