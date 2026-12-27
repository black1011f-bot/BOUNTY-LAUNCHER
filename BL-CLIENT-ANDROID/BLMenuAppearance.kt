package com.israadev.nuxlauncher.ui.dialogs

import android.content.Context
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue

/** Persistent visual presets for the in-game BL menu. */
internal object BLMenuAppearance {
    private const val PREFS = "bl_menu_appearance"
    private const val KEY_SKIN = "skin"

    var selectedId by mutableStateOf("dark_glass")
        private set
    private var loaded = false

    fun load(context: Context) {
        if (loaded) return
        selectedId = context.applicationContext
            .getSharedPreferences(PREFS, Context.MODE_PRIVATE)
            .getString(KEY_SKIN, "dark_glass")
            ?.takeIf { it in setOf("dark_glass", "obsidian", "frost") }
            ?: "dark_glass"
        loaded = true
    }

    fun select(context: Context, id: String) {
        val safe = id.takeIf { it in setOf("dark_glass", "obsidian", "frost") } ?: "dark_glass"
        selectedId = safe
        loaded = true
        context.applicationContext.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
            .edit().putString(KEY_SKIN, safe).apply()
    }
}
