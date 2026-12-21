#!/usr/bin/env python3
"""Inject the BL-Client B-Menu overlay into the pinned Android launcher source."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
GAME = APP / "src/main/java/com/israadev/nuxlauncher/GameActivity.kt"
MENU = APP / "src/main/java/com/israadev/nuxlauncher/BLClientBMenu.kt"

menu_source = r'''package com.israadev.nuxlauncher

import android.content.Context
import android.view.KeyEvent
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.window.Dialog
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.asStateFlow

/** Independent BL-Client hotkey; leaves all non-configured Minecraft keyboard input untouched. */
object BLClientBMenuHotkey {
    private const val PREFS = "bl_client_bmenu"
    private const val KEY_CODE = "open_key"
    private val mutableKeyCode = MutableStateFlow(KeyEvent.KEYCODE_P)
    val keyCode = mutableKeyCode.asStateFlow()

    @Volatile private var capture: ((Int) -> Unit)? = null
    @Volatile private var toggleHandler: (() -> Unit)? = null
    @Volatile private var consumedKeyUp: Int = KeyEvent.KEYCODE_UNKNOWN

    fun load(context: Context) {
        mutableKeyCode.value = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
            .getInt(KEY_CODE, KeyEvent.KEYCODE_P)
    }

    fun setToggleHandler(handler: (() -> Unit)?) {
        toggleHandler = handler
    }

    fun beginCapture(context: Context, onCaptured: (Int) -> Unit) {
        capture = { code ->
            context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
                .edit().putInt(KEY_CODE, code).apply()
            mutableKeyCode.value = code
            capture = null
            onCaptured(code)
        }
    }

    fun handle(context: Context, event: KeyEvent): Boolean {
        if (event.action == KeyEvent.ACTION_UP && event.keyCode == consumedKeyUp) {
            consumedKeyUp = KeyEvent.KEYCODE_UNKNOWN
            return true
        }
        if (event.action == KeyEvent.ACTION_DOWN && event.repeatCount > 0 && event.keyCode == mutableKeyCode.value) return true
        if (event.action != KeyEvent.ACTION_DOWN || event.repeatCount != 0) return false

        val waiting = capture
        if (waiting != null) {
            if (event.keyCode == KeyEvent.KEYCODE_BACK ||
                event.keyCode == KeyEvent.KEYCODE_POWER ||
                event.keyCode == KeyEvent.KEYCODE_VOLUME_UP ||
                event.keyCode == KeyEvent.KEYCODE_VOLUME_DOWN
            ) return false
            consumedKeyUp = event.keyCode
            waiting.invoke(event.keyCode)
            return true
        }

        if (event.keyCode == mutableKeyCode.value) {
            consumedKeyUp = event.keyCode
            toggleHandler?.invoke()
            return true
        }
        return false
    }
}

@Composable
fun BLClientBMenu(
    visible: Boolean,
    onDismiss: () -> Unit,
    onOpenGameSettings: () -> Unit
) {
    val context = LocalContext.current
    val keyCode by BLClientBMenuHotkey.keyCode.collectAsState()
    var waitingForKey by remember { mutableStateOf(false) }

    LaunchedEffect(context) {
        BLClientBMenuHotkey.load(context)
    }

    if (!visible) return

    Dialog(onDismissRequest = onDismiss) {
        Surface(
            modifier = Modifier.fillMaxWidth(),
            shape = RoundedCornerShape(22.dp),
            color = Color(0xFF111318),
            tonalElevation = 8.dp
        ) {
            Column(
                modifier = Modifier.padding(22.dp),
                verticalArrangement = Arrangement.spacedBy(14.dp)
            ) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Column(modifier = Modifier.weight(1f)) {
                        Text("B-MENU", color = Color.White, fontSize = 22.sp, fontWeight = FontWeight.Bold)
                        Text("BL-CLIENT", color = Color(0xFF9AA0AA), fontSize = 11.sp, letterSpacing = 2.sp)
                    }
                    Text("ИГРА", color = Color(0xFFBFC4CC), fontSize = 11.sp, fontWeight = FontWeight.SemiBold)
                }
                Spacer(Modifier.width(2.dp))
                Button(
                    onClick = onOpenGameSettings,
                    modifier = Modifier.fillMaxWidth(),
                    colors = ButtonDefaults.buttonColors(
                        containerColor = Color(0xFFE8EAEE),
                        contentColor = Color(0xFF111318)
                    ),
                    shape = RoundedCornerShape(13.dp)
                ) {
                    Text("Настройки игры", fontWeight = FontWeight.SemiBold)
                }
                OutlinedButton(
                    onClick = {
                        waitingForKey = true
                        BLClientBMenuHotkey.beginCapture(context) { waitingForKey = false }
                    },
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(13.dp)
                ) {
                    Text(
                        if (waitingForKey) "Нажми новую клавишу…" else
                            "Клавиша открытия: \${KeyEvent.keyCodeToString(keyCode)}",
                        color = Color.White
                    )
                }
                Text(
                    "По умолчанию меню открывается клавишей P. Назначение сохраняется между запусками.",
                    color = Color(0xFF9299A4),
                    fontSize = 12.sp
                )
                OutlinedButton(
                    onClick = onDismiss,
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(13.dp)
                ) {
                    Text("Закрыть", color = Color.White)
                }
            }
        }
    }
}
'''

if not GAME.is_file():
    raise SystemExit(f"GameActivity.kt not found: {GAME}")
text = GAME.read_text(encoding="utf-8")

dispatch_anchor = """        if (TouchCharInput.isActive()) {
            return super.dispatchKeyEvent(event)
        }

        // Controller:"""
dispatch_replacement = """        if (TouchCharInput.isActive()) {
            return super.dispatchKeyEvent(event)
        }

        // BL-Client B-Menu: only the configured key is intercepted.
        if (BLClientBMenuHotkey.handle(this, event)) return true

        // Controller:"""
if text.count(dispatch_anchor) != 1:
    raise SystemExit("B-Menu dispatch insertion anchor mismatch")
text = text.replace(dispatch_anchor, dispatch_replacement, 1)

state_anchor = """    var showInGameSettingsDialog by remember { mutableStateOf(false) }
    var isCustomGuiEditorActive"""
state_replacement = """    var showInGameSettingsDialog by remember { mutableStateOf(false) }
    var showBLClientBMenu by remember { mutableStateOf(false) }
    SideEffect {
        BLClientBMenuHotkey.setToggleHandler {
            showBLClientBMenu = !showBLClientBMenu
        }
    }
    DisposableEffect(Unit) {
        onDispose { BLClientBMenuHotkey.setToggleHandler(null) }
    }
    var isCustomGuiEditorActive"""
if text.count(state_anchor) != 1:
    raise SystemExit("B-Menu Compose state anchor mismatch")
text = text.replace(state_anchor, state_replacement, 1)

overlay_anchor = """    val overlayCoversGame = showInGameSettingsDialog || showExitConfirmDialog || isCustomGuiEditorActive || showLoadingOverlay || streamerEditorOpen"""
overlay_replacement = """    val overlayCoversGame = showBLClientBMenu || showInGameSettingsDialog || showExitConfirmDialog || isCustomGuiEditorActive || showLoadingOverlay || streamerEditorOpen"""
if text.count(overlay_anchor) != 1:
    raise SystemExit("B-Menu overlay anchor mismatch")
text = text.replace(overlay_anchor, overlay_replacement, 1)

menu_anchor = """        // Menu dalam game (ketuk gerigi atau angka FPS untuk membuka; keluar lewat tombol merah di dalamnya)
        GameMenuSheet("""
menu_replacement = """        // Separate BL-Client overlay; Minecraft vanilla HUD and screens remain untouched.
        BLClientBMenu(
            visible = showBLClientBMenu,
            onDismiss = { showBLClientBMenu = false },
            onOpenGameSettings = {
                showBLClientBMenu = false
                showInGameSettingsDialog = true
            }
        )

        // Menu dalam game (ketuk gerigi atau angka FPS untuk membuka; keluar lewat tombol merah di dalamnya)
        GameMenuSheet("""
if text.count(menu_anchor) != 1:
    raise SystemExit("B-Menu UI insertion anchor mismatch")
text = text.replace(menu_anchor, menu_replacement, 1)

MENU.parent.mkdir(parents=True, exist_ok=True)
MENU.write_text(menu_source, encoding="utf-8")
GAME.write_text(text, encoding="utf-8")
print("BL-Client B-Menu (P hotkey + configurable key) injected.")
