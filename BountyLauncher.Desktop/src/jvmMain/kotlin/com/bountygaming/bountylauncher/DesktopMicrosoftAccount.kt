package com.bountygaming.bountylauncher

import java.io.File
import java.util.UUID

data class DesktopMicrosoftAccount(
    val id: String = "",
    val username: String = "",
    val uuid: String = "",
    val accessToken: String = "0",
    val refreshToken: String = "0",
    val isOffline: Boolean = false,
    val email: String = "",
    val isActivated: Boolean = false,
    val tier: String = "unactivated",
    val photoUrl: String = "",
    val accountType: String = "microsoft",
    val xuid: String = "",
    val authServerUrl: String? = null,
    val skinUrl: String? = null,
    val skinModel: String = "classic",
    val customSkinPath: String? = null,
    val customCapePath: String? = null,
    val tokenIssuedAt: Long? = null
) {
    val safeAccountType: String get() = accountType.ifBlank { if (isOffline) "offline" else "microsoft" }.lowercase()
    val safeAccessToken: String get() = accessToken.ifBlank { "0" }
    val safeRefreshToken: String get() = refreshToken.ifBlank { "0" }
    val safeEmail: String get() = email
    val safeTier: String get() = tier.ifBlank { "unactivated" }
    val safeSkinModel: String get() = skinModel.ifBlank { "classic" }
    val hasCustomSkin: Boolean get() = !customSkinPath.isNullOrBlank() && File(customSkinPath).exists()
    val hasCustomCape: Boolean get() = !customCapePath.isNullOrBlank() && File(customCapePath).exists()

    companion object {
        fun offline(username: String): DesktopMicrosoftAccount {
            val clean = username.trim()
            require(clean.matches(Regex("[A-Za-z0-9_]{3,16}"))) {
                "Офлайн-ник должен содержать 3–16 латинских букв, цифр или подчёркиваний."
            }
            val uuid = UUID.nameUUIDFromBytes("OfflinePlayer:$clean".toByteArray()).toString()
            return DesktopMicrosoftAccount(
                id = "offline_$uuid",
                username = clean,
                uuid = uuid,
                accessToken = "0",
                refreshToken = "0",
                isOffline = true,
                accountType = "offline"
            )
        }
    }
}
