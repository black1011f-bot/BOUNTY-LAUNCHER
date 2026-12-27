package com.bountygaming.bountylauncher

import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.Modifier
import androidx.compose.ui.window.Window
import androidx.compose.ui.window.WindowPlacement
import androidx.compose.ui.window.WindowState
import androidx.compose.ui.window.application
import androidx.compose.ui.unit.DpSize
import androidx.compose.ui.unit.dp
import org.jetbrains.compose.resources.decodeToImageBitmap

fun main() {
    // Enables Compose overlays (glass panels/buttons) above the JavaFX-backed Swing video surface.
    System.setProperty("compose.interop.blending", "true")
    val homeBackground = loadHomeBackground()
    application {
        val services = rememberDesktopServices()
        Window(
            onCloseRequest = ::exitApplication,
            title = "Bounty Launcher",
            state = WindowState(
                size = DpSize(1360.dp, 860.dp),
                placement = WindowPlacement.Maximized
            ),
            resizable = true
        ) {
            BountyLauncherApp(
                services = services,
                homeBackground = homeBackground,
                videoBackground = { LauncherVideoBackground(Modifier.fillMaxSize()) }
            )
        }
    }
}

private fun loadHomeBackground(): ImageBitmap? = runCatching {
    val bytes = Thread.currentThread().contextClassLoader
        .getResourceAsStream("bl_home_background.webp")
        ?.use { it.readBytes() }
        ?: return null
    bytes.decodeToImageBitmap()
}.getOrNull()

private fun rememberDesktopServices(): LauncherServices = DesktopLauncherServices()
