package com.bountygaming.bountylauncher

import java.io.File

/**
 * The public Azure application client ID is configuration, not a secret.
 * Read it from AMBER_MS_CLIENT_ID to match the Android build, or from the local user config file.
 */
object DesktopMicrosoftConfig {
    val clientId: String
        get() {
            val environment = sequenceOf(
                System.getenv("AMBER_MS_CLIENT_ID"),
                System.getenv("BOUNTY_MS_CLIENT_ID")
            ).firstOrNull { !it.isNullOrBlank() }?.trim()
            if (!environment.isNullOrBlank()) return environment

            val localAppData = System.getenv("LOCALAPPDATA")
                ?.takeIf { it.isNotBlank() }
                ?.let(::File)
                ?: File(System.getProperty("user.home"), "AppData/Local")
            val file = File(File(localAppData, "Bounty Launcher"), "microsoft-client-id.txt")
            return runCatching { file.readText(Charsets.UTF_8).trim() }.getOrDefault("")
        }

    fun saveClientId(value: String) {
        val clean = value.trim()
        require(clean.isEmpty() || clean.matches(Regex("[0-9a-fA-F-]{36}"))) {
            "Client ID должен быть GUID Microsoft Entra."
        }
        val localAppData = System.getenv("LOCALAPPDATA")
            ?.takeIf { it.isNotBlank() }
            ?.let(::File)
            ?: File(System.getProperty("user.home"), "AppData/Local")
        val dir = File(localAppData, "Bounty Launcher")
        dir.mkdirs()
        val file = File(dir, "microsoft-client-id.txt")
        if (clean.isBlank()) file.delete() else file.writeText(clean, Charsets.UTF_8)
    }
}
