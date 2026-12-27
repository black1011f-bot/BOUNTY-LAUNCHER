package com.bountygaming.bountylauncher

import com.github.kwhat.jnativehook.GlobalScreen
import com.github.kwhat.jnativehook.NativeHookException
import com.github.kwhat.jnativehook.keyboard.NativeKeyEvent
import com.github.kwhat.jnativehook.keyboard.NativeKeyListener
import com.github.kwhat.jnativehook.mouse.NativeMouseEvent
import com.github.kwhat.jnativehook.mouse.NativeMouseListener
import com.google.gson.Gson
import com.google.gson.JsonObject
import com.sun.jna.Native
import com.sun.jna.platform.win32.User32
import com.sun.jna.win32.StdCallLibrary
import com.sun.jna.win32.W32APIOptions
import com.sun.jna.platform.win32.WinDef.BOOL
import com.sun.jna.platform.win32.WinDef.HWND
import com.sun.jna.platform.win32.WinDef.POINT
import com.sun.jna.platform.win32.WinDef.RECT
import com.sun.jna.platform.win32.WinUser
import com.sun.jna.ptr.IntByReference
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import java.awt.Color
import java.awt.Font
import java.awt.Graphics
import java.awt.Graphics2D
import java.awt.RenderingHints
import java.awt.Robot
import java.awt.Window
import java.io.File
import java.time.Duration
import java.util.concurrent.Executors
import java.util.concurrent.ScheduledExecutorService
import java.util.concurrent.TimeUnit
import java.util.prefs.Preferences
import javax.swing.JWindow
import javax.swing.JPanel
import javax.swing.SwingUtilities

private interface User32ClientCoordinates : StdCallLibrary {
    fun ClientToScreen(hwnd: HWND, point: POINT): BOOL

    companion object {
        val INSTANCE: User32ClientCoordinates = Native.load(
            "user32",
            User32ClientCoordinates::class.java,
            W32APIOptions.DEFAULT_OPTIONS
        )
    }
}

/**
 * Local-only Windows game overlays for the three allowed BOUNTY indicators.
 * The global hook records only the states of WASD/Space/Shift/Ctrl and mouse buttons;
 * it never stores typed text or sends keyboard data over the network.
 */
class DesktopOverlayController(
    private val paths: DesktopPaths = DesktopPaths()
) {
    private val lock = Any()
    private val gson = Gson()
    private val prefs = Preferences.userRoot().node("com.bountygaming.bountylauncher/overlays")
    private val _snapshot = MutableStateFlow(LauncherOverlaySnapshot())
    val snapshot: StateFlow<LauncherOverlaySnapshot> = _snapshot

    private var settings = loadSettings()
    private val pressedKeys = linkedSetOf<String>()
    private val pressedMouse = linkedSetOf<String>()
    private var targetPid: Long? = null
    private var gameStartNanos = 0L
    private var previousCpuDuration = Duration.ZERO
    private var previousCpuSample = 0L
    private var scheduler: ScheduledExecutorService? = null
    private var hookRegistered = false
    private var overlayWindow: JWindow? = null
    private var overlayPanel: HudPanel? = null

    private val keyListener = object : NativeKeyListener {
        override fun nativeKeyPressed(event: NativeKeyEvent) {
            keyLabel(event.keyCode)?.let { label ->
                synchronized(lock) {
                    pressedKeys.add(label)
                    publishLocked()
                }
                repaintHud()
            }
        }

        override fun nativeKeyReleased(event: NativeKeyEvent) {
            keyLabel(event.keyCode)?.let { label ->
                synchronized(lock) {
                    pressedKeys.remove(label)
                    publishLocked()
                }
                repaintHud()
            }
        }

        override fun nativeKeyTyped(event: NativeKeyEvent) = Unit
    }

    private val mouseListener = object : NativeMouseListener {
        override fun nativeMousePressed(event: NativeMouseEvent) {
            mouseLabel(event.button)?.let { label ->
                synchronized(lock) {
                    pressedMouse.add(label)
                    publishLocked()
                }
                repaintHud()
            }
        }

        override fun nativeMouseReleased(event: NativeMouseEvent) {
            mouseLabel(event.button)?.let { label ->
                synchronized(lock) {
                    pressedMouse.remove(label)
                    publishLocked()
                }
                repaintHud()
            }
        }

        override fun nativeMouseClicked(event: NativeMouseEvent) = Unit
    }

    fun currentSettings(): LauncherOverlaySettings = synchronized(lock) { settings }

    fun updateSettings(next: LauncherOverlaySettings) {
        synchronized(lock) {
            settings = next.copy(
                keyboardXPercent = next.keyboardXPercent.coerceIn(0, 90),
                keyboardYPercent = next.keyboardYPercent.coerceIn(0, 90),
                mouseXPercent = next.mouseXPercent.coerceIn(0, 90),
                mouseYPercent = next.mouseYPercent.coerceIn(0, 90),
                cpuXPercent = next.cpuXPercent.coerceIn(0, 90),
                cpuYPercent = next.cpuYPercent.coerceIn(0, 90),
                scalePercent = next.scalePercent.coerceIn(60, 160),
                opacityPercent = next.opacityPercent.coerceIn(25, 100)
            )
            saveSettings(settings)
            publishLocked()
        }
        repaintHud()
    }

    fun startForGame(pid: Long) {
        synchronized(lock) {
            targetPid = pid
            gameStartNanos = System.nanoTime()
            previousCpuDuration = processCpuDuration(pid)
            previousCpuSample = System.nanoTime()
        }
        startHooks()
        showOverlayWindow()
        scheduler?.shutdownNow()
        scheduler = Executors.newSingleThreadScheduledExecutor { runnable ->
            Thread(runnable, "BountyLauncher-GameOverlay").apply { isDaemon = true }
        }.also { executor ->
            executor.scheduleAtFixedRate(::updateOverlay, 0, 100, TimeUnit.MILLISECONDS)
        }
    }

    fun stop() {
        scheduler?.shutdownNow()
        scheduler = null
        stopHooks()
        val seconds = if (gameStartNanos == 0L) 0L else
            TimeUnit.NANOSECONDS.toSeconds(System.nanoTime() - gameStartNanos).coerceAtLeast(0)
        recordSession(seconds)
        synchronized(lock) {
            targetPid = null
            gameStartNanos = 0L
            pressedKeys.clear()
            pressedMouse.clear()
            publishLocked()
        }
        SwingUtilities.invokeLater {
            overlayWindow?.dispose()
            overlayWindow = null
            overlayPanel = null
        }
    }

    fun togglePhotoMode() {
        val shouldHide: Boolean
        synchronized(lock) {
            shouldHide = !settings.photoMode
            settings = settings.copy(photoMode = shouldHide)
            saveSettings(settings)
        }
        targetPid?.let { pid ->
            val hwnd = findWindowForProcess(pid)
            if (hwnd != null) {
                User32.INSTANCE.SetForegroundWindow(hwnd)
                runCatching {
                    Robot().apply {
                        keyPress(java.awt.event.KeyEvent.VK_F1)
                        delay(35)
                        keyRelease(java.awt.event.KeyEvent.VK_F1)
                    }
                }
            }
        }
        repaintHud()
    }

    fun sessionStats(): SessionStats {
        val file = File(paths.root, "session-stats.json")
        return if (!file.isFile) SessionStats() else
            runCatching { gson.fromJson(file.readText(Charsets.UTF_8), SessionStats::class.java) ?: SessionStats() }
                .getOrDefault(SessionStats())
    }

    private fun startHooks() {
        if (hookRegistered) return
        try {
            GlobalScreen.setEventDispatcher(com.github.kwhat.jnativehook.dispatcher.SwingDispatchService())
            GlobalScreen.addNativeKeyListener(keyListener)
            GlobalScreen.addNativeMouseListener(mouseListener)
            GlobalScreen.registerNativeHook()
            hookRegistered = true
        } catch (_: NativeHookException) {
            GlobalScreen.removeNativeKeyListener(keyListener)
            GlobalScreen.removeNativeMouseListener(mouseListener)
        } catch (_: IllegalStateException) {
            hookRegistered = GlobalScreen.isNativeHookRegistered()
        }
    }

    private fun stopHooks() {
        if (!hookRegistered) return
        runCatching { GlobalScreen.removeNativeKeyListener(keyListener) }
        runCatching { GlobalScreen.removeNativeMouseListener(mouseListener) }
        runCatching { GlobalScreen.unregisterNativeHook() }
        hookRegistered = false
    }

    private fun showOverlayWindow() {
        if (overlayWindow != null) return
        SwingUtilities.invokeLater {
            if (overlayWindow != null) return@invokeLater
            val window = JWindow()
            window.isAlwaysOnTop = true
            window.focusableWindowState = false
            window.type = Window.Type.UTILITY
            window.background = Color(0, 0, 0, 0)
            val panel = HudPanel()
            panel.isOpaque = false
            window.contentPane = panel
            window.setSize(1, 1)
            window.isVisible = true
            makeClickThrough(window)
            overlayWindow = window
            overlayPanel = panel
        }
    }

    private fun makeClickThrough(window: Window) {
        runCatching {
            val handle = HWND(Native.getComponentPointer(window))
            val style = User32.INSTANCE.GetWindowLong(handle, WinUser.GWL_EXSTYLE)
            val flags = 0x00080000 or 0x00000020 or 0x00000080 or 0x08000000
            User32.INSTANCE.SetWindowLong(handle, WinUser.GWL_EXSTYLE, style or flags)
        }
    }

    private fun updateOverlay() {
        val pid = targetPid ?: return
        val process = ProcessHandle.of(pid).orElse(null)
        if (process == null || !process.isAlive) {
            stop()
            return
        }

        val now = System.nanoTime()
        val cpuNow = processCpuDuration(pid)
        val elapsed = (now - previousCpuSample).coerceAtLeast(1L)
        val cpuDelta = (cpuNow - previousCpuDuration).toNanos().coerceAtLeast(0L)
        val cpu = ((cpuDelta.toDouble() / elapsed.toDouble()) * 100.0 /
            Runtime.getRuntime().availableProcessors().coerceAtLeast(1)).toInt().coerceIn(0, 100)
        previousCpuDuration = cpuNow
        previousCpuSample = now

        val memory = systemMemoryMb()
        val area = gameClientArea(pid)
        synchronized(lock) {
            publishLocked(cpu, memory)
        }
        if (area != null) {
            val scale = overlayWindow?.graphicsConfiguration?.defaultTransform?.scaleX ?: 1.0
            val bounds = java.awt.Rectangle(
                (area.x / scale).toInt(),
                (area.y / scale).toInt(),
                (area.width / scale).toInt().coerceAtLeast(1),
                (area.height / scale).toInt().coerceAtLeast(1)
            )
            SwingUtilities.invokeLater {
                overlayWindow?.bounds = bounds
                overlayPanel?.repaint()
            }
        } else {
            repaintHud()
        }
    }

    private fun publishLocked(cpu: Int = _snapshot.value.cpuPercent, memory: Int? = _snapshot.value.memoryMb) {
        val seconds = if (gameStartNanos == 0L) 0L else
            TimeUnit.NANOSECONDS.toSeconds(System.nanoTime() - gameStartNanos).coerceAtLeast(0)
        _snapshot.value = LauncherOverlaySnapshot(
            pressedKeys = pressedKeys.toSet(),
            pressedMouse = pressedMouse.toSet(),
            cpuPercent = cpu,
            memoryMb = memory,
            gamePid = targetPid,
            running = targetPid != null,
            sessionSeconds = seconds
        )
    }

    private fun repaintHud() {
        SwingUtilities.invokeLater { overlayPanel?.repaint() }
    }

    private fun findWindowForProcess(pid: Long): HWND? {
        var result: HWND? = null
        val callback = WinUser.WNDENUMPROC { hwnd, _ ->
            val windowPid = IntByReference()
            User32.INSTANCE.GetWindowThreadProcessId(hwnd, windowPid)
            if (windowPid.value.toLong() == pid && User32.INSTANCE.IsWindowVisible(hwnd)) {
                result = hwnd
                false
            } else true
        }
        User32.INSTANCE.EnumWindows(callback, null)
        return result
    }

    private fun gameClientArea(pid: Long): java.awt.Rectangle? {
        val hwnd = findWindowForProcess(pid) ?: return null
        val rect = RECT()
        if (!User32.INSTANCE.GetClientRect(hwnd, rect).booleanValue()) return null
        val point = POINT(rect.left, rect.top)
        if (!User32ClientCoordinates.INSTANCE.ClientToScreen(hwnd, point).booleanValue()) return null
        return java.awt.Rectangle(point.x, point.y, rect.right - rect.left, rect.bottom - rect.top)
    }

    private fun processCpuDuration(pid: Long): Duration =
        ProcessHandle.of(pid).orElse(null)?.info()?.totalCpuDuration()?.orElse(Duration.ZERO) ?: Duration.ZERO

    private fun systemMemoryMb(): Int? = runCatching {
        val bean = java.lang.management.ManagementFactory.getOperatingSystemMXBean() as? com.sun.management.OperatingSystemMXBean
            ?: return null
        ((bean.totalMemorySize - bean.freeMemorySize) / (1024L * 1024L)).toInt().coerceAtLeast(0)
    }.getOrNull()

    private fun keyLabel(code: Int): String? = when (code) {
        NativeKeyEvent.VC_W -> "W"
        NativeKeyEvent.VC_A -> "A"
        NativeKeyEvent.VC_S -> "S"
        NativeKeyEvent.VC_D -> "D"
        NativeKeyEvent.VC_SPACE -> "SPACE"
        NativeKeyEvent.VC_SHIFT -> "SHIFT"
        NativeKeyEvent.VC_CONTROL -> "CTRL"
        NativeKeyEvent.VC_ALT -> "ALT"
        else -> null
    }

    private fun mouseLabel(button: Int): String? = when (button) {
        NativeMouseEvent.BUTTON1 -> "ЛКМ"
        NativeMouseEvent.BUTTON2 -> "СКМ"
        NativeMouseEvent.BUTTON3 -> "ПКМ"
        NativeMouseEvent.BUTTON4 -> "X1"
        NativeMouseEvent.BUTTON5 -> "X2"
        else -> null
    }

    private fun loadSettings(): LauncherOverlaySettings = LauncherOverlaySettings(
        showKeyboard = prefs.getBoolean("keyboard", false),
        showMouse = prefs.getBoolean("mouse", false),
        showCpu = prefs.getBoolean("cpu", false),
        keyboardXPercent = prefs.getInt("keyboardX", 4),
        keyboardYPercent = prefs.getInt("keyboardY", 4),
        mouseXPercent = prefs.getInt("mouseX", 4),
        mouseYPercent = prefs.getInt("mouseY", 28),
        cpuXPercent = prefs.getInt("cpuX", 76),
        cpuYPercent = prefs.getInt("cpuY", 4),
        scalePercent = prefs.getInt("scale", 100),
        opacityPercent = prefs.getInt("opacity", 90),
        photoMode = prefs.getBoolean("photoMode", false)
    )

    private fun saveSettings(value: LauncherOverlaySettings) {
        prefs.putBoolean("keyboard", value.showKeyboard)
        prefs.putBoolean("mouse", value.showMouse)
        prefs.putBoolean("cpu", value.showCpu)
        prefs.putInt("keyboardX", value.keyboardXPercent)
        prefs.putInt("keyboardY", value.keyboardYPercent)
        prefs.putInt("mouseX", value.mouseXPercent)
        prefs.putInt("mouseY", value.mouseYPercent)
        prefs.putInt("cpuX", value.cpuXPercent)
        prefs.putInt("cpuY", value.cpuYPercent)
        prefs.putInt("scale", value.scalePercent)
        prefs.putInt("opacity", value.opacityPercent)
        prefs.putBoolean("photoMode", value.photoMode)
        prefs.flush()
    }

    private fun recordSession(seconds: Long) {
        if (seconds < 1L) return
        val file = File(paths.root, "session-stats.json")
        val current = sessionStats()
        val next = SessionStats(
            totalSessions = current.totalSessions + 1,
            totalSeconds = current.totalSeconds + seconds,
            lastSessionSeconds = seconds,
            lastPlayedAt = System.currentTimeMillis()
        )
        paths.createDirectories()
        file.writeText(gson.toJson(next), Charsets.UTF_8)
    }

    data class SessionStats(
        val totalSessions: Int = 0,
        val totalSeconds: Long = 0,
        val lastSessionSeconds: Long = 0,
        val lastPlayedAt: Long = 0
    )

    private inner class HudPanel : JPanel() {
        override fun paintComponent(graphics: Graphics) {
            super.paintComponent(graphics)
            val g = graphics.create() as Graphics2D
            try {
                g.setRenderingHint(RenderingHints.KEY_ANTIALIASING, RenderingHints.VALUE_ANTIALIAS_ON)
                val cfg = currentSettings()
                val state = snapshot.value
                if (cfg.photoMode) return
                val scale = cfg.scalePercent / 100.0
                val alpha = (cfg.opacityPercent * 2.55).toInt().coerceIn(0, 255)
                val width = this.width
                val height = this.height

                if (cfg.showKeyboard) {
                    val x = (width * cfg.keyboardXPercent / 100.0).toInt()
                    val y = (height * cfg.keyboardYPercent / 100.0).toInt()
                    drawKeyboard(g, x, y, scale, alpha, state.pressedKeys)
                }
                if (cfg.showMouse) {
                    val x = (width * cfg.mouseXPercent / 100.0).toInt()
                    val y = (height * cfg.mouseYPercent / 100.0).toInt()
                    drawMouse(g, x, y, scale, alpha, state.pressedMouse)
                }
                if (cfg.showCpu) {
                    val x = (width * cfg.cpuXPercent / 100.0).toInt()
                    val y = (height * cfg.cpuYPercent / 100.0).toInt()
                    drawCpu(g, x, y, scale, alpha, state)
                }
            } finally {
                g.dispose()
            }
        }

        private fun drawKeyboard(g: Graphics2D, x: Int, y: Int, scale: Double, alpha: Int, keys: Set<String>) {
            val keySize = (34 * scale).toInt().coerceAtLeast(18)
            val gap = (5 * scale).toInt().coerceAtLeast(2)
            val labels = listOf("W", "A", "S", "D", "SPACE", "SHIFT", "CTRL")
            val widths = labels.map { if (it.length > 1) (it.length * 8 * scale).toInt().coerceAtLeast(keySize) else keySize }
            var cursorX = x
            labels.forEachIndexed { index, label ->
                val w = widths[index]
                g.color = Color(18, 22, 28, alpha)
                g.fillRoundRect(cursorX, y, w, keySize, 9, 9)
                g.color = Color(240, 244, 248, if (label in keys) 255 else alpha)
                g.stroke = java.awt.BasicStroke((1.2 * scale).toFloat().coerceAtLeast(1f))
                g.drawRoundRect(cursorX, y, w, keySize, 9, 9)
                g.font = Font("Segoe UI", Font.BOLD, (if (label.length > 1) 9 else 12).coerceAtLeast(8))
                val fm = g.fontMetrics
                g.drawString(label, cursorX + (w - fm.stringWidth(label)) / 2, y + (keySize + fm.ascent - fm.descent) / 2)
                cursorX += w + gap
            }
        }

        private fun drawMouse(g: Graphics2D, x: Int, y: Int, scale: Double, alpha: Int, buttons: Set<String>) {
            val labels = listOf("ЛКМ", "СКМ", "ПКМ", "X1", "X2")
            val w = (44 * scale).toInt().coerceAtLeast(26)
            val h = (28 * scale).toInt().coerceAtLeast(20)
            val gap = (5 * scale).toInt().coerceAtLeast(2)
            labels.forEachIndexed { index, label ->
                val px = x + index * (w + gap)
                g.color = Color(18, 22, 28, alpha)
                g.fillRoundRect(px, y, w, h, 8, 8)
                g.color = Color(240, 244, 248, if (label in buttons) 255 else alpha)
                g.drawRoundRect(px, y, w, h, 8, 8)
                g.font = Font("Segoe UI", Font.BOLD, (10 * scale).toInt().coerceAtLeast(8))
                val fm = g.fontMetrics
                g.drawString(label, px + (w - fm.stringWidth(label)) / 2, y + (h + fm.ascent - fm.descent) / 2)
            }
        }

        private fun drawCpu(g: Graphics2D, x: Int, y: Int, scale: Double, alpha: Int, state: LauncherOverlaySnapshot) {
            val w = (180 * scale).toInt().coerceAtLeast(120)
            val h = (44 * scale).toInt().coerceAtLeast(30)
            g.color = Color(18, 22, 28, alpha)
            g.fillRoundRect(x, y, w, h, 10, 10)
            g.color = Color(240, 244, 248, alpha)
            g.drawRoundRect(x, y, w, h, 10, 10)
            g.font = Font("Segoe UI", Font.BOLD, (11 * scale).toInt().coerceAtLeast(8))
            val memory = state.memoryMb?.let { "RAM PC ${it} MB" } ?: "RAM PC —"
            g.drawString("CPU ${state.cpuPercent}%  •  $memory", x + 10, y + (h / 2) + 4)
        }
    }
}
