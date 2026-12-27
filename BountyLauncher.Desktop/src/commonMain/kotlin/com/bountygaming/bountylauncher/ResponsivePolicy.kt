package com.bountygaming.bountylauncher

enum class NavigationMode {
    EXPANDED,
    ICON_RAIL,
    COLLAPSED
}

data class DesktopLayoutProfile(
    val navigation: NavigationMode,
    val stackedContent: Boolean,
    val compactSpacing: Boolean,
    val widthDp: Int,
    val heightDp: Int
)

object ResponsivePolicy {
    fun resolve(widthDp: Int, heightDp: Int): DesktopLayoutProfile {
        val safeWidth = widthDp.coerceAtLeast(320)
        val safeHeight = heightDp.coerceAtLeast(240)
        return DesktopLayoutProfile(
            navigation = when {
                safeWidth >= 1180 -> NavigationMode.EXPANDED
                safeWidth >= 880 -> NavigationMode.ICON_RAIL
                else -> NavigationMode.COLLAPSED
            },
            stackedContent = safeWidth < 1040,
            compactSpacing = safeHeight < 680,
            widthDp = safeWidth,
            heightDp = safeHeight
        )
    }
}
