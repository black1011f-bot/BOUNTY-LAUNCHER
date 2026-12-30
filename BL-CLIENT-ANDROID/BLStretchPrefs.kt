package com.israadev.nuxlauncher.core.settings

import android.content.Context
import android.content.Intent

data class BLStretchConfig(
    val enabled: Boolean = false,
    val widthPercent: Float = 100f,
    val heightPercent: Float = 100f,
    val mode: String = "free"
)

object BLStretchPrefs {
    private const val PREFS = "bl_client_stretch"
    const val ACTION_STRETCH_CHANGED = "com.israadev.nuxlauncher.ACTION_STRETCH_CHANGED"

    private fun bounded(value: Float, fallback: Float): Float =
        if (value.isFinite()) value.coerceIn(50f, 150f) else fallback

    fun load(context: Context): BLStretchConfig {
        val p = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        val oldAspect = p.getFloat("target_aspect", 4f / 3f)
            .takeIf { it.isFinite() && it > 0f } ?: (4f / 3f)
        val oldScale = bounded((oldAspect / (16f / 9f)) * 100f, 75f)
        val width = bounded(p.getFloat("width_percent", oldScale), oldScale)
        val mode = p.getString("mode", "free")
            ?.takeIf { it == "free" || it == "proportional" } ?: "free"
        val storedHeight = bounded(p.getFloat("height_percent", 100f), 100f)

        return BLStretchConfig(
            enabled = p.getBoolean("enabled", false),
            widthPercent = width,
            heightPercent = if (mode == "proportional") width else storedHeight,
            mode = mode
        )
    }

    fun save(context: Context, config: BLStretchConfig) {
        val width = bounded(config.widthPercent, 100f)
        val mode = if (config.mode == "proportional") "proportional" else "free"
        val height = if (mode == "proportional") width else bounded(config.heightPercent, 100f)

        context.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit()
            .putBoolean("enabled", config.enabled)
            .putFloat("width_percent", width)
            .putFloat("height_percent", height)
            .putString("mode", mode)
            .apply()

        // Notify GameActivity so the active Minecraft surface uses the updated size immediately.
        context.applicationContext.sendBroadcast(
            Intent(ACTION_STRETCH_CHANGED).setPackage(context.packageName)
        )
    }
}
