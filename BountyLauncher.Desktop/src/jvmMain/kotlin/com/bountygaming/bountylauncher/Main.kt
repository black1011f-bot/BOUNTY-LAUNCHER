package com.bountygaming.bountylauncher

import androidx.compose.ui.window.Window
import androidx.compose.ui.window.WindowPlacement
import androidx.compose.ui.window.WindowState
import androidx.compose.ui.window.application
import androidx.compose.ui.unit.DpSize
import androidx.compose.ui.unit.dp

fun main() = application {
    val services = DesktopLauncherServices()
    Window(
        onCloseRequest = ::exitApplication,
        title = "Bounty Launcher",
        state = WindowState(
            size = DpSize(1360.dp, 860.dp),
            placement = WindowPlacement.Maximized
        ),
        resizable = true
    ) {
        BountyLauncherApp(services = services)
    }
}
