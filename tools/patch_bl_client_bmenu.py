#!/usr/bin/env python3
"""Inject the BL-Client B-Menu overlay into the pinned Android launcher source."""
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
GAME = APP / "src/main/java/com/israadev/nuxlauncher/GameActivity.kt"
MENU = APP / "src/main/java/com/israadev/nuxlauncher/BLClientBMenu.kt"

menu_source = r'''package com.israadev.nuxlauncher

import android.content.Context
import android.view.KeyEvent
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.OutlinedButton
import com.israadev.nuxlauncher.ui.i18n.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.window.Dialog
import androidx.compose.ui.window.DialogProperties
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
    instanceName: String,
    mcVersion: String,
    controlsVisible: Boolean,
    stretchMinecraft: Boolean,
    onDismiss: () -> Unit,
    onOpenGameSettings: () -> Unit,
    onRequestKeyboard: () -> Unit,
    onToggleControls: () -> Unit,
    onOpenCustomGui: () -> Unit,
    onOpenConsoleLog: () -> Unit,
    onToggleRecord: () -> Unit,
    onStretchMinecraftChange: (Boolean) -> Unit,
    onExitRequest: () -> Unit
) {
    val context = LocalContext.current
    val keyCode by BLClientBMenuHotkey.keyCode.collectAsState()
    var waitingForKey by remember { mutableStateOf(false) }

    LaunchedEffect(context) {
        BLClientBMenuHotkey.load(context)
    }

    if (!visible) return

    Dialog(
        onDismissRequest = onDismiss,
        properties = DialogProperties(usePlatformDefaultWidth = false)
    ) {
        val outerShape = RoundedCornerShape(16.dp)
        Column(
            modifier = Modifier
                .fillMaxWidth(0.985f)
                .fillMaxHeight(0.94f)
                .clip(outerShape)
                .background(Color.Transparent)
                .border(1.dp, Color.Transparent, outerShape)
                .padding(12.dp)
        ) {
            Row(
                modifier = Modifier.fillMaxWidth().padding(horizontal = 4.dp, vertical = 3.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                Column(modifier = Modifier.weight(1f)) {
                    Text("BL-CLIENT", color = Color.White, fontSize = 22.sp, fontWeight = FontWeight.Black, letterSpacing = 1.3.sp)
                    Text(
                        instanceName + "  •  Minecraft " + mcVersion,
                        color = Color(0xFFB7BEC8),
                        fontSize = 10.5.sp,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis
                    )
                }
                Text("B-MENU", color = Color.White, fontSize = 11.sp, fontWeight = FontWeight.Bold, letterSpacing = 1.5.sp)
            }
            Image(
                painter = painterResource(com.israadev.nuxlauncher.R.drawable.bl_bmenu_logo),
                contentDescription = "BOUNTY CLIENT",
                modifier = Modifier.fillMaxWidth().height(104.dp),
                contentScale = ContentScale.Fit
            )
            Spacer(Modifier.height(9.dp))

            BoxWithConstraints(Modifier.weight(1f).fillMaxWidth()) {
                val columns = when {
                    maxWidth < 520.dp -> 1
                    maxWidth < 780.dp -> 2
                    maxWidth < 1120.dp -> 3
                    else -> 5
                }
                val gap = 9.dp
                val cardWidth = if (columns == 1) maxWidth else (maxWidth - gap * (columns - 1)) / columns
                val cardHeight = when {
                    maxWidth < 520.dp -> 178.dp
                    maxWidth < 780.dp -> 210.dp
                    maxWidth < 1120.dp -> 238.dp
                    else -> 262.dp
                }

                FlowRow(
                    modifier = Modifier.fillMaxSize().verticalScroll(rememberScrollState()),
                    horizontalArrangement = Arrangement.spacedBy(gap),
                    verticalArrangement = Arrangement.spacedBy(gap)
                ) {
                    BMenuPanel("КЛИЕНТ", Modifier.width(cardWidth).height(cardHeight)) {
                        BMenuAction("Настройки игры", onOpenGameSettings)
                        BMenuAction("Консоль и логи") {
                            onDismiss()
                            onOpenConsoleLog()
                        }
                    }
                    BMenuPanel("УПРАВЛЕНИЕ", Modifier.width(cardWidth).height(cardHeight)) {
                        BMenuAction("Открыть клавиатуру") {
                            onDismiss()
                            onRequestKeyboard()
                        }
                        BMenuAction(if (controlsVisible) "Скрыть кнопки" else "Показать кнопки") {
                            onDismiss()
                            onToggleControls()
                        }
                        BMenuAction("Редактор кнопок") {
                            onDismiss()
                            onOpenCustomGui()
                        }
                    }
                    BMenuPanel("РАСТЯЖЕНИЕ", Modifier.width(cardWidth).height(cardHeight)) {
                        BMenuAction(
                            if (stretchMinecraft) "Растяжение: ВКЛ" else "Растянуть Minecraft"
                        ) {
                            onStretchMinecraftChange(!stretchMinecraft)
                        }
                        Text(
                            "Режим 4:3 растягивает изображение на весь экран.",
                            color = Color(0xFFADB5C0),
                            fontSize = 10.5.sp,
                            lineHeight = 14.sp
                        )
                    }
                    BMenuPanel("ЗАПИСЬ", Modifier.width(cardWidth).height(cardHeight)) {
                        BMenuAction("Начать / остановить запись") {
                            onDismiss()
                            onToggleRecord()
                        }
                        Text(
                            "Запись экрана Minecraft.",
                            color = Color(0xFFADB5C0),
                            fontSize = 10.5.sp,
                            lineHeight = 14.sp
                        )
                    }
                    BMenuPanel("СЕАНС", Modifier.width(cardWidth).height(cardHeight)) {
                        BMenuAction("Выйти из игры") {
                            onDismiss()
                            onExitRequest()
                        }
                        BMenuAction("Закрыть меню", onDismiss)
                    }
                    BMenuPanel("КЛАВИША МЕНЮ", Modifier.width(cardWidth).height(cardHeight)) {
                        BMenuAction(if (waitingForKey) "Нажми новую клавишу…" else "Назначить клавишу") {
                            waitingForKey = true
                            BLClientBMenuHotkey.beginCapture(context) { waitingForKey = false }
                        }
                        Text(
                            "Сейчас: " + KeyEvent.keyCodeToString(keyCode),
                            color = Color.White,
                            fontSize = 12.sp,
                            fontWeight = FontWeight.SemiBold
                        )
                        Text(
                            "Клавиша сохраняется между запусками.",
                            color = Color(0xFFADB5C0),
                            fontSize = 10.5.sp,
                            lineHeight = 14.sp
                        )
                    }
                }
            }

            Spacer(Modifier.height(8.dp))
            Row(
                modifier = Modifier.fillMaxWidth(),
                verticalAlignment = Alignment.CenterVertically
            ) {
                Text(
                    "ЧЁРНЫЙ ИНТЕРФЕЙС  •  БЕЛЫЕ ПОДПИСИ",
                    color = Color(0xFF7F8996),
                    fontSize = 9.sp,
                    fontWeight = FontWeight.Bold,
                    letterSpacing = 0.8.sp,
                    modifier = Modifier.weight(1f)
                )
                BMenuAction("Закрыть", onDismiss)
            }
        }
    }
}

@Composable
private fun BMenuPanel(
    title: String,
    modifier: Modifier = Modifier,
    content: @Composable ColumnScope.() -> Unit
) {
    val shape = RoundedCornerShape(12.dp)
    Column(
        modifier = modifier
            .clip(shape)
            .background(Color(0xE90D1015))
            .border(1.dp, Color.White.copy(alpha = 0.22f), shape)
            .padding(9.dp)
    ) {
        Text(
            title,
            color = Color.White,
            fontSize = 10.sp,
            fontWeight = FontWeight.Bold,
            letterSpacing = 1.0.sp,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis
        )
        Spacer(Modifier.height(8.dp))
        Box(Modifier.fillMaxWidth().height(1.dp).background(Color.White.copy(alpha = 0.16f)))
        Spacer(Modifier.height(8.dp))
        Column(
            modifier = Modifier.fillMaxSize().verticalScroll(rememberScrollState()),
            verticalArrangement = Arrangement.spacedBy(7.dp),
            content = content
        )
    }
}

@Composable
private fun BMenuAction(label: String, onClick: () -> Unit) {
    OutlinedButton(
        onClick = onClick,
        modifier = Modifier.fillMaxWidth(),
        shape = RoundedCornerShape(9.dp)
    ) {
        Text(label, color = Color.White, fontSize = 11.sp, maxLines = 2, overflow = TextOverflow.Ellipsis)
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
            instanceName = instanceName,
            mcVersion = mcVersion,
            controlsVisible = isControlVisible,
            stretchMinecraft = launcherSettings.stretchMinecraft,
            onDismiss = { showBLClientBMenu = false },
            onOpenGameSettings = {
                showBLClientBMenu = false
                showInGameSettingsDialog = true
            },
            onRequestKeyboard = { isKeyboardRequested = true },
            onToggleControls = { isControlVisible = !isControlVisible },
            onOpenCustomGui = {
                showBLClientBMenu = false
                isCustomGuiEditorActive = true
            },
            onOpenConsoleLog = {
                showBLClientBMenu = false
                fpsMode = FpsMode.SHOW_LOG
                isConsoleVisible = true
            },
            onToggleRecord = onToggleRecord,
            onStretchMinecraftChange = onStretchMinecraftChange,
            onExitRequest = { showExitConfirmDialog = true }
        )

        // Menu dalam game (ketuk gerigi atau angka FPS untuk membuka; keluar lewat tombol merah di dalamnya)
        GameMenuSheet("""
if text.count(menu_anchor) != 1:
    raise SystemExit("B-Menu UI insertion anchor mismatch")
text = text.replace(menu_anchor, menu_replacement, 1)

logo_source = ROOT / "BL-CLIENT-ANDROID/assets/bl_bmenu_logo.webp"
logo_target = APP / "src/main/res/drawable-nodpi/bl_bmenu_logo.webp"
if not logo_source.is_file():
    raise SystemExit("BL-Client B-Menu logo image is missing.")
logo_target.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(logo_source, logo_target)

MENU.parent.mkdir(parents=True, exist_ok=True)
MENU.write_text(menu_source, encoding="utf-8")
GAME.write_text(text, encoding="utf-8")
print("BL-Client B-Menu (P hotkey + configurable key) injected.")
