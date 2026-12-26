package com.israadev.nuxlauncher.core.settings

import android.content.Context
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.asStateFlow

data class BLFeatureSettings(
    val cpsCounterEnabled: Boolean = false,
    val networkHudEnabled: Boolean = false,
    val photoModeEnabled: Boolean = false,
    val keystrokesHudEnabled: Boolean = false,
    val hudXPercent: Int = 6,
    val hudYPercent: Int = 10,
    val hudScalePercent: Int = 100,
    val hudOpacityPercent: Int = 92
) {
    fun sanitized() = copy(
        hudXPercent = hudXPercent.coerceIn(0, 90),
        hudYPercent = hudYPercent.coerceIn(0, 90),
        hudScalePercent = hudScalePercent.coerceIn(60, 160),
        hudOpacityPercent = hudOpacityPercent.coerceIn(25, 100)
    )
}

/** Shared preferences used by the launcher BL-Features page, the in-game BL-Menu and the HUD overlay. */
object BLFeaturePrefs {
    private const val PREFS = "bl_features_v1"
    private val mutableSettings = MutableStateFlow(BLFeatureSettings())
    val settings = mutableSettings.asStateFlow()

    fun load(context: Context) {
        val p = context.applicationContext.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        mutableSettings.value = BLFeatureSettings(
            cpsCounterEnabled = p.getBoolean("cps_enabled", false),
            networkHudEnabled = p.getBoolean("network_enabled", false),
            photoModeEnabled = p.getBoolean("photo_mode_enabled", false),
            keystrokesHudEnabled = p.getBoolean("keystrokes_enabled", false),
            hudXPercent = p.getInt("hud_x", 6),
            hudYPercent = p.getInt("hud_y", 10),
            hudScalePercent = p.getInt("hud_scale", 100),
            hudOpacityPercent = p.getInt("hud_opacity", 92)
        ).sanitized()
    }

    fun update(context: Context, transform: (BLFeatureSettings) -> BLFeatureSettings) {
        val next = transform(mutableSettings.value).sanitized()
        val p = context.applicationContext.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        p.edit()
            .putBoolean("cps_enabled", next.cpsCounterEnabled)
            .putBoolean("network_enabled", next.networkHudEnabled)
            .putBoolean("photo_mode_enabled", next.photoModeEnabled)
            .putBoolean("keystrokes_enabled", next.keystrokesHudEnabled)
            .putInt("hud_x", next.hudXPercent)
            .putInt("hud_y", next.hudYPercent)
            .putInt("hud_scale", next.hudScalePercent)
            .putInt("hud_opacity", next.hudOpacityPercent)
            .apply()
        mutableSettings.value = next
    }
}
