package com.israadev.nuxlauncher.core.settings

import android.content.Context
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.asStateFlow

data class BLFeatureSettings(
    val cpsCounterEnabled: Boolean = false,
    val networkHudEnabled: Boolean = false,
    val photoModeEnabled: Boolean = false,
    val keystrokesHudEnabled: Boolean = false,
    // Legacy anchor retained for compatibility with 1.0.42–1.0.47 preferences.
    val hudXPercent: Int = 6,
    val hudYPercent: Int = 10,
    val hudScalePercent: Int = 100,
    val hudOpacityPercent: Int = 92,
    // Independent placement for each HUD group.
    val cpsXPercent: Int = 6,
    val cpsYPercent: Int = 10,
    val keysXPercent: Int = 6,
    val keysYPercent: Int = 26,
    val networkXPercent: Int = 6,
    val networkYPercent: Int = 42
) {
    fun sanitized() = copy(
        hudXPercent = hudXPercent.coerceIn(0, 90),
        hudYPercent = hudYPercent.coerceIn(0, 90),
        hudScalePercent = hudScalePercent.coerceIn(60, 160),
        hudOpacityPercent = hudOpacityPercent.coerceIn(25, 100),
        cpsXPercent = cpsXPercent.coerceIn(0, 90),
        cpsYPercent = cpsYPercent.coerceIn(0, 90),
        keysXPercent = keysXPercent.coerceIn(0, 90),
        keysYPercent = keysYPercent.coerceIn(0, 90),
        networkXPercent = networkXPercent.coerceIn(0, 90),
        networkYPercent = networkYPercent.coerceIn(0, 90)
    )
}

/** Shared preferences used by the launcher BL-Features page, the in-game BL-Menu and the HUD overlay. */
object BLFeaturePrefs {
    private const val PREFS = "bl_features_v1"
    private val mutableSettings = MutableStateFlow(BLFeatureSettings())
    val settings = mutableSettings.asStateFlow()

    fun load(context: Context) {
        val p = context.applicationContext.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        val legacyX = p.getInt("hud_x", 6)
        val legacyY = p.getInt("hud_y", 10)
        mutableSettings.value = BLFeatureSettings(
            cpsCounterEnabled = p.getBoolean("cps_enabled", false),
            networkHudEnabled = p.getBoolean("network_enabled", false),
            photoModeEnabled = p.getBoolean("photo_mode_enabled", false),
            keystrokesHudEnabled = p.getBoolean("keystrokes_enabled", false),
            hudXPercent = legacyX,
            hudYPercent = legacyY,
            hudScalePercent = p.getInt("hud_scale", 100),
            hudOpacityPercent = p.getInt("hud_opacity", 92),
            cpsXPercent = p.getInt("cps_x", legacyX),
            cpsYPercent = p.getInt("cps_y", legacyY),
            keysXPercent = p.getInt("keys_x", legacyX),
            keysYPercent = p.getInt("keys_y", (legacyY + 16).coerceAtMost(90)),
            networkXPercent = p.getInt("network_x", legacyX),
            networkYPercent = p.getInt("network_y", (legacyY + 32).coerceAtMost(90))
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
            .putInt("cps_x", next.cpsXPercent)
            .putInt("cps_y", next.cpsYPercent)
            .putInt("keys_x", next.keysXPercent)
            .putInt("keys_y", next.keysYPercent)
            .putInt("network_x", next.networkXPercent)
            .putInt("network_y", next.networkYPercent)
            .apply()
        mutableSettings.value = next
    }
}
