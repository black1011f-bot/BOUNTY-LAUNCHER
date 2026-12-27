package com.bountygaming.bountylauncher

import com.sun.jna.platform.win32.User32
import com.sun.jna.platform.win32.WinDef.HWND
import com.sun.jna.platform.win32.WinDef.RECT
import com.sun.jna.platform.win32.WinUser
import com.sun.jna.ptr.IntByReference
import java.util.concurrent.ConcurrentHashMap

/**
 * Applies window-only Minecraft display presets without injecting into the
 * Minecraft renderer or changing the GPU driver's global scaling policy.
 */
object DesktopWindowController {
    private const val GWL_STYLE = -16
    private const val WS_OVERLAPPEDWINDOW = 0x00CF0000
    private const val WS_POPUP = 0x80000000.toInt()
    private const val SWP_NOZORDER = 0x0004
    private const val SWP_NOACTIVATE = 0x0010
    private const val SWP_FRAMECHANGED = 0x0020
    private const val SWP_SHOWWINDOW = 0x0040

    private data class OriginalWindowState(
        val hwnd: HWND,
        val style: Int,
        val bounds: RECT
    )

    private val originalStates = ConcurrentHashMap<Long, OriginalWindowState>()

    fun applyWhenReady(processId: Long, mode: String) {
        if (mode == "native") {
            restore(processId)
            return
        }
        Thread({
            repeat(50) {
                if (!ProcessHandle.of(processId).map { it.isAlive }.orElse(false)) return@Thread
                val hwnd = findWindow(processId)
                if (hwnd != null) {
                    apply(hwnd, processId, mode)
                    return@Thread
                }
                try {
                    Thread.sleep(400)
                } catch (_: InterruptedException) {
                    return@Thread
                }
            }
        }, "BountyLauncher-WindowPreset").apply {
            isDaemon = true
            start()
        }
    }

    private fun apply(hwnd: HWND, processId: Long, mode: String) {
        val existing = originalStates[processId]
        val state = existing ?: capture(hwnd)?.also { originalStates[processId] = it } ?: return
        when (mode) {
            "borderless" -> {
                val style = (state.style and WS_OVERLAPPEDWINDOW.inv()) or WS_POPUP
                User32.INSTANCE.SetWindowLong(hwnd, GWL_STYLE, style)
                val screen = screenBounds(hwnd)
                User32.INSTANCE.SetWindowPos(
                    hwnd, null, screen.left, screen.top, screen.width(), screen.height(),
                    SWP_NOZORDER or SWP_NOACTIVATE or SWP_FRAMECHANGED or SWP_SHOWWINDOW
                )
            }
            "16:9", "16:10", "4:3" -> {
                User32.INSTANCE.SetWindowLong(hwnd, GWL_STYLE, state.style)
                val ratio = when (mode) {
                    "16:10" -> 16.0 / 10.0
                    "4:3" -> 4.0 / 3.0
                    else -> 16.0 / 9.0
                }
                val area = screenBounds(hwnd)
                val maxWidth = (area.width() * 0.88).toInt()
                val maxHeight = (area.height() * 0.82).toInt()
                var width = maxWidth
                var height = (width / ratio).toInt()
                if (height > maxHeight) {
                    height = maxHeight
                    width = (height * ratio).toInt()
                }
                val x = area.left + (area.width() - width) / 2
                val y = area.top + (area.height() - height) / 2
                User32.INSTANCE.SetWindowPos(
                    hwnd, null, x, y, width, height,
                    SWP_NOZORDER or SWP_NOACTIVATE or SWP_FRAMECHANGED or SWP_SHOWWINDOW
                )
            }
            else -> restore(processId)
        }
    }

    private fun restore(processId: Long) {
        val state = originalStates.remove(processId) ?: return
        User32.INSTANCE.SetWindowLong(state.hwnd, GWL_STYLE, state.style)
        User32.INSTANCE.SetWindowPos(
            state.hwnd, null,
            state.bounds.left, state.bounds.top,
            state.bounds.right - state.bounds.left,
            state.bounds.bottom - state.bounds.top,
            SWP_NOZORDER or SWP_NOACTIVATE or SWP_FRAMECHANGED or SWP_SHOWWINDOW
        )
    }

    private fun capture(hwnd: HWND): OriginalWindowState? {
        val rect = RECT()
        if (!User32.INSTANCE.GetWindowRect(hwnd, rect)) return null
        return OriginalWindowState(hwnd, User32.INSTANCE.GetWindowLong(hwnd, GWL_STYLE), rect)
    }

    private fun findWindow(processId: Long): HWND? {
        var result: HWND? = null
        var largestArea = 0L
        val callback = WinUser.WNDENUMPROC { hwnd, _ ->
            val ownerPid = IntByReference()
            User32.INSTANCE.GetWindowThreadProcessId(hwnd, ownerPid)
            if (ownerPid.value.toLong() == processId && User32.INSTANCE.IsWindowVisible(hwnd)) {
                val rect = RECT()
                if (User32.INSTANCE.GetWindowRect(hwnd, rect).booleanValue()) {
                    val width = (rect.right - rect.left).coerceAtLeast(0).toLong()
                    val height = (rect.bottom - rect.top).coerceAtLeast(0).toLong()
                    val area = width * height
                    if (area > largestArea) {
                        largestArea = area
                        result = hwnd
                    }
                }
            }
            true
        }
        User32.INSTANCE.EnumWindows(callback, null)
        return result
    }

    private fun screenBounds(hwnd: HWND): RECT {
        val monitor = User32.INSTANCE.MonitorFromWindow(hwnd, WinUser.MONITOR_DEFAULTTONEAREST)
            ?: error("Не удалось определить монитор окна Minecraft.")
        val info = WinUser.MONITORINFO()
        info.cbSize = info.size()
        require(User32.INSTANCE.GetMonitorInfo(monitor, info).booleanValue()) {
            "Не удалось получить рабочую область монитора Minecraft."
        }
        // rcWork excludes the taskbar and is already expressed in Win32 physical coordinates.
        return RECT().apply {
            left = info.rcWork.left
            top = info.rcWork.top
            right = info.rcWork.right
            bottom = info.rcWork.bottom
        }
    }

    private fun RECT.width(): Int = (right - left).coerceAtLeast(1)
    private fun RECT.height(): Int = (bottom - top).coerceAtLeast(1)
}
