package com.israadev.nuxlauncher.core.settings

import android.content.Context
import java.util.Locale

data class BLGraphicsConfig(
    val preset: String = "auto",
    val renderDistance: Int = 8,
    val simulationDistance: Int = 5,
    val graphicsPreset: String = "fast",
    val clouds: String = "fast",
    val particles: Int = 1,
    val smoothLighting: Boolean = true,
    val entityShadows: Boolean = false,
    val mipmapLevels: Int = 2,
    val entityDistancePercent: Int = 100,
    val biomeBlendRadius: Int = 1,
    val vsync: Boolean = false
)

/**
 * Graphics preferences for Java Edition. The settings are written into the active instance's
 * Minecraft options map immediately before the game runtime starts, after mobile defaults.
 */
object BLGraphicsPrefs {
    private const val PREFS = "bounty_client_graphics"

    fun profile(context: Context, id: String): BLGraphicsConfig {
        val totalRamMb = SettingsManager.getTotalDeviceMemoryMb(context)
        return when (id) {
            "performance" -> BLGraphicsConfig(
                preset = id, renderDistance = 5, simulationDistance = 5,
                graphicsPreset = "fast", clouds = "off", particles = 2,
                smoothLighting = false, entityShadows = false,
                mipmapLevels = 0, entityDistancePercent = 75,
                biomeBlendRadius = 0, vsync = false
            )
            "balanced" -> BLGraphicsConfig(
                preset = id, renderDistance = 8, simulationDistance = 5,
                graphicsPreset = "fast", clouds = "fast", particles = 1,
                smoothLighting = true, entityShadows = false,
                mipmapLevels = 2, entityDistancePercent = 100,
                biomeBlendRadius = 1, vsync = false
            )
            "quality" -> BLGraphicsConfig(
                preset = id, renderDistance = 12, simulationDistance = 8,
                graphicsPreset = "fancy", clouds = "fancy", particles = 0,
                smoothLighting = true, entityShadows = true,
                mipmapLevels = 4, entityDistancePercent = 125,
                biomeBlendRadius = 3, vsync = false
            )
            else -> when {
                totalRamMb < 4500 -> BLGraphicsConfig(
                    preset = "auto", renderDistance = 5, simulationDistance = 5,
                    graphicsPreset = "fast", clouds = "off", particles = 2,
                    smoothLighting = false, entityShadows = false,
                    mipmapLevels = 0, entityDistancePercent = 75,
                    biomeBlendRadius = 0, vsync = false
                )
                totalRamMb < 7000 -> BLGraphicsConfig(
                    preset = "auto", renderDistance = 8, simulationDistance = 5,
                    graphicsPreset = "fast", clouds = "fast", particles = 1,
                    smoothLighting = true, entityShadows = false,
                    mipmapLevels = 2, entityDistancePercent = 100,
                    biomeBlendRadius = 1, vsync = false
                )
                else -> BLGraphicsConfig(
                    preset = "auto", renderDistance = 12, simulationDistance = 8,
                    graphicsPreset = "fancy", clouds = "fast", particles = 1,
                    smoothLighting = true, entityShadows = true,
                    mipmapLevels = 4, entityDistancePercent = 125,
                    biomeBlendRadius = 2, vsync = false
                )
            }
        }
    }

    fun load(context: Context): BLGraphicsConfig {
        val prefs = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        val preset = prefs.getString("preset", "auto") ?: "auto"
        val defaults = profile(context, preset)
        return defaults.copy(
            preset = preset,
            renderDistance = prefs.getInt("renderDistance", defaults.renderDistance).coerceIn(2, 32),
            simulationDistance = prefs.getInt("simulationDistance", defaults.simulationDistance).coerceIn(5, 32),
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
    }

    fun save(context: Context, config: BLGraphicsConfig) {
        context.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit()
            .putString("preset", config.preset)
            .putInt("renderDistance", config.renderDistance.coerceIn(2, 32))
            .putInt("simulationDistance", config.simulationDistance.coerceIn(5, 32))
            .putString("graphicsPreset", config.graphicsPreset)
            .putString("clouds", config.clouds)
            .putInt("particles", config.particles.coerceIn(0, 2))
            .putBoolean("smoothLighting", config.smoothLighting)
            .putBoolean("entityShadows", config.entityShadows)
            .putInt("mipmapLevels", config.mipmapLevels.coerceIn(0, 4))
            .putInt("entityDistancePercent", config.entityDistancePercent.coerceIn(50, 200))
            .putInt("biomeBlendRadius", config.biomeBlendRadius.coerceIn(0, 7))
            .putBoolean("vsync", config.vsync)
            .apply()
    }

    fun applyToOptions(context: Context, setOption: (String, String) -> Unit) {
        val c = load(context)
        val fast = c.graphicsPreset == "fast"
        val clouds = when (c.clouds) {
            "off" -> "false"
            "fast" -> "fast"
            else -> "true"
        }
        setOption("renderDistance", c.renderDistance.coerceIn(2, 32).toString())
        setOption("simulationDistance", c.simulationDistance.coerceIn(5, 32).toString())
        // Minecraft 1.16–1.21.10 uses graphicsMode; 1.21.11+ uses graphicsPreset.
        setOption("graphicsMode", if (fast) "0" else "1")
        setOption("graphicsPreset", if (fast) "fast" else "fancy")
        // Keep support for older Java versions which used fancyGraphics/clouds.
        setOption("fancyGraphics", (!fast).toString())
        setOption("clouds", (c.clouds != "off").toString())
        setOption("renderClouds", clouds)
        setOption("particles", c.particles.coerceIn(0, 2).toString())
        setOption("entityShadows", c.entityShadows.toString())
        setOption("ao", c.smoothLighting.toString())
        setOption("mipmapLevels", c.mipmapLevels.coerceIn(0, 4).toString())
        setOption(
            "entityDistanceScaling",
            String.format(Locale.US, "%.2f", c.entityDistancePercent.coerceIn(50, 200) / 100f)
        )
        setOption("biomeBlendRadius", c.biomeBlendRadius.coerceIn(0, 7).toString())
        setOption("enableVsync", c.vsync.toString())
    }
}
