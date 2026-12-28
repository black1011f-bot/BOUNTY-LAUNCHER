#!/usr/bin/env python3
"""Inject the BL-Client B-Menu overlay into the pinned Android launcher source."""
from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
GAME = APP / "src/main/java/com/israadev/nuxlauncher/GameActivity.kt"
MENU = APP / "src/main/java/com/israadev/nuxlauncher/BLClientBMenu.kt"


def ensure_import(source: str, value: str) -> str:
    line = "import " + value
    if line in source:
        return source
    package_end = source.find("\n")
    if package_end < 0:
        raise SystemExit("Package declaration is missing while adding " + value)
    return source[:package_end + 1] + "\n" + line + "\n" + source[package_end + 1:]

menu_source = r'''package com.israadev.nuxlauncher

import android.content.Context
import android.view.KeyEvent
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxScope
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.Close
import androidx.compose.material.icons.outlined.Home
import androidx.compose.material.icons.outlined.Keyboard
import androidx.compose.material.icons.outlined.ListAlt
import androidx.compose.material.icons.outlined.Menu
import androidx.compose.material.icons.outlined.MoreHoriz
import androidx.compose.material.icons.outlined.Settings
import androidx.compose.material.icons.outlined.Tune
import androidx.compose.material.icons.outlined.Videocam
import androidx.compose.material3.Icon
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
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.window.Dialog
import androidx.compose.ui.window.DialogProperties
import com.israadev.nuxlauncher.core.background.HomeVideo
import com.israadev.nuxlauncher.ui.components.HomeVideoLayer
import com.israadev.nuxlauncher.ui.i18n.Text
import com.israadev.nuxlauncher.ui.i18n.Tr
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.asStateFlow

private val BMenuSurface = Color(0xFF101318)
private val BMenuCard = Color(0xFF191D24)
private val BMenuLine = Color(0xFF303640)
private val BMenuText = Color(0xFFF4F6F8)
private val BMenuMuted = Color(0xFF9BA4B0)
private val BMenuSelected = Color(0xFF303640)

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

private enum class BMenuPage(val label: String, val icon: ImageVector) {
    HOME("Главная", Icons.Outlined.Home),
    CONTROLS("Управление", Icons.Outlined.Keyboard),
    DISPLAY("Экран", Icons.Outlined.Tune),
    RECORD("Запись", Icons.Outlined.Videocam),
    SESSION("Ещё", Icons.Outlined.MoreHoriz)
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
    val sharedVideoFile = remember { HomeVideo.file(context) }
    val keyCode by BLClientBMenuHotkey.keyCode.collectAsState()
    var waitingForKey by remember { mutableStateOf(false) }
    var page by remember { mutableStateOf(BMenuPage.HOME) }

    LaunchedEffect(context) {
        BLClientBMenuHotkey.load(context)
    }

    if (!visible) return

    Dialog(
        onDismissRequest = onDismiss,
        properties = DialogProperties(usePlatformDefaultWidth = false, decorFitsSystemWindows = false)
    ) {
        val panelShape = RoundedCornerShape(22.dp)
        Box(Modifier.fillMaxSize()) {
            // Reuse the bundled silent BOUNTY anime loop behind the in-game BL-Menu.
            // DashboardScreen installs this file from the APK asset on the first launch.
            if (sharedVideoFile.isFile) {
                HomeVideoLayer(
                    file = sharedVideoFile,
                    volume = 0f,
                    playing = true,
                    ambient = null,
                    onFrameReady = {},
                    onFailed = {},
                    modifier = Modifier.fillMaxSize()
                )
            }

            // Only taps outside the panel dismiss this menu; the anime loop remains visible.
            Box(
                Modifier.fillMaxSize().clickable(
                    indication = null,
                    interactionSource = remember { androidx.compose.foundation.interaction.MutableInteractionSource() }
                ) { onDismiss() }
            )

            Column(
                modifier = Modifier
                    .align(Alignment.CenterEnd)
                    .fillMaxHeight(0.94f)
                    .fillMaxWidth(0.62f)
                    .widthIn(max = 420.dp)
                    .clip(panelShape)
                    .background(BMenuSurface)
                    .border(1.dp, BMenuLine, panelShape)
                    .clickable(
                        indication = null,
                        interactionSource = remember { androidx.compose.foundation.interaction.MutableInteractionSource() }
                    ) { }
                    .padding(horizontal = 12.dp, vertical = 10.dp)
            ) {
                // Compact BL-Client header. The old full-width banner image is intentionally removed.
                Row(
                    modifier = Modifier.fillMaxWidth().padding(horizontal = 3.dp, vertical = 2.dp),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Image(
                        painter = painterResource(com.israadev.nuxlauncher.R.drawable.bl_client_icon),
                        contentDescription = Tr.t("BL-Client"),
                        modifier = Modifier.size(32.dp).clip(RoundedCornerShape(9.dp)),
                        contentScale = ContentScale.Crop
                    )
                    Spacer(Modifier.width(9.dp))
                    Column(modifier = Modifier.weight(1f)) {
                        Text(
                            "BL-CLIENT",
                            color = BMenuText,
                            fontSize = 14.sp,
                            fontWeight = FontWeight.ExtraBold,
                            letterSpacing = 0.7.sp,
                            maxLines = 1
                        )
                        Text(
                            instanceName + "  •  Minecraft " + mcVersion,
                            color = BMenuMuted,
                            fontSize = 9.5.sp,
                            maxLines = 1,
                            overflow = TextOverflow.Ellipsis
                        )
                    }
                    Box(
                        modifier = Modifier.size(34.dp).clip(CircleShape)
                            .background(BMenuCard)
                            .clickable { onDismiss() },
                        contentAlignment = Alignment.Center
                    ) {
                        Icon(
                            imageVector = Icons.Outlined.Menu,
                            contentDescription = Tr.t("Меню"),
                            tint = BMenuText,
                            modifier = Modifier.size(18.dp)
                        )
                    }
                }

                Spacer(Modifier.height(9.dp))
                Box(Modifier.fillMaxWidth().height(1.dp).background(BMenuLine))
                Spacer(Modifier.height(10.dp))

                Column(
                    modifier = Modifier.weight(1f).fillMaxWidth()
                        .verticalScroll(rememberScrollState()),
                    verticalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    when (page) {
                        BMenuPage.HOME -> {
                            BMenuSectionTitle("Быстрый доступ")
                            BMenuAction(
                                title = "Настройки игры",
                                subtitle = "Открыть настройки BL-Client",
                                icon = Icons.Outlined.Settings,
                                onClick = {
                                    onDismiss()
                                    onOpenGameSettings()
                                }
                            )
                            BMenuAction(
                                title = "Консоль и логи",
                                subtitle = "Журнал текущего запуска Minecraft",
                                icon = Icons.Outlined.ListAlt,
                                onClick = {
                                    onDismiss()
                                    onOpenConsoleLog()
                                }
                            )
                            Spacer(Modifier.height(3.dp))
                            BMenuSectionTitle("Клавиша меню")
                            BMenuAction(
                                title = if (waitingForKey) "Нажми новую клавишу…" else "Назначить клавишу меню",
                                subtitle = "Сейчас: " + KeyEvent.keyCodeToString(keyCode),
                                icon = Icons.Outlined.Keyboard,
                                onClick = {
                                    waitingForKey = true
                                    BLClientBMenuHotkey.beginCapture(context) { waitingForKey = false }
                                }
                            )
                            BMenuHint("Назначенная клавиша сохраняется между запусками.")
                        }

                        BMenuPage.CONTROLS -> {
                            BMenuSectionTitle("Управление")
                            BMenuAction(
                                title = "Открыть клавиатуру",
                                subtitle = "Показать экранную клавиатуру",
                                icon = Icons.Outlined.Keyboard,
                                onClick = {
                                    onDismiss()
                                    onRequestKeyboard()
                                }
                            )
                            BMenuAction(
                                title = if (controlsVisible) "Скрыть кнопки" else "Показать кнопки",
                                subtitle = "Сенсорные кнопки поверх игрового экрана",
                                icon = Icons.Outlined.Tune,
                                onClick = {
                                    onDismiss()
                                    onToggleControls()
                                }
                            )
                            BMenuAction(
                                title = "Редактор кнопок",
                                subtitle = "Изменить расположение и размер управления",
                                icon = Icons.Outlined.Settings,
                                onClick = {
                                    onDismiss()
                                    onOpenCustomGui()
                                }
                            )
                        }

                        BMenuPage.DISPLAY -> {
                            BMenuSectionTitle("Экран и растяжение")
                            BMenuAction(
                                title = if (stretchMinecraft) "Отключить растяжение" else "Включить растяжение",
                                subtitle = if (stretchMinecraft) {
                                    "Сейчас изображение растянуто на весь экран."
                                } else {
                                    "Режим 4:3 растягивает изображение Minecraft на весь экран."
                                },
                                icon = Icons.Outlined.Tune,
                                active = stretchMinecraft,
                                onClick = { onStretchMinecraftChange(!stretchMinecraft) }
                            )
                            BMenuHint("Изменение применяется к игровому изображению, не растягивая элементы системного меню.")
                        }

                        BMenuPage.RECORD -> {
                            BMenuSectionTitle("Запись экрана")
                            BMenuAction(
                                title = "Начать / остановить запись",
                                subtitle = "Записать игровой экран Minecraft",
                                icon = Icons.Outlined.Videocam,
                                onClick = {
                                    onDismiss()
                                    onToggleRecord()
                                }
                            )
                            BMenuHint("Во время работы меню запись автоматически приостанавливается и продолжается после закрытия.")
                        }

                        BMenuPage.SESSION -> {
                            BMenuSectionTitle("Текущий сеанс")
                            BMenuAction(
                                title = "Выйти из игры",
                                subtitle = "Завершить текущий запуск Minecraft",
                                icon = Icons.Outlined.Close,
                                danger = true,
                                onClick = {
                                    onDismiss()
                                    onExitRequest()
                                }
                            )
                            BMenuAction(
                                title = "Закрыть меню",
                                subtitle = "Вернуться к игре",
                                icon = Icons.Outlined.Menu,
                                onClick = onDismiss
                            )
                        }
                    }
                }

                Spacer(Modifier.height(8.dp))
                BMenuTabBar(selected = page, onSelect = { page = it })
            }
        }
    }
}

@Composable
private fun BMenuSectionTitle(title: String) {
    Text(
        title,
        color = BMenuMuted,
        fontSize = 10.sp,
        fontWeight = FontWeight.Bold,
        letterSpacing = 0.7.sp,
        modifier = Modifier.padding(start = 4.dp, top = 2.dp, bottom = 1.dp)
    )
}

@Composable
private fun BMenuHint(text: String) {
    Text(
        text = text,
        color = BMenuMuted,
        fontSize = 9.5.sp,
        lineHeight = 13.sp,
        modifier = Modifier.padding(horizontal = 5.dp, vertical = 2.dp)
    )
}

@Composable
private fun BMenuAction(
    title: String,
    subtitle: String,
    icon: ImageVector,
    active: Boolean = false,
    danger: Boolean = false,
    onClick: () -> Unit
) {
    val shape = RoundedCornerShape(13.dp)
    Row(
        modifier = Modifier.fillMaxWidth().clip(shape)
            .background(if (active) BMenuSelected else BMenuCard)
            .border(1.dp, Color.White.copy(alpha = if (active) 0.18f else 0.07f), shape)
            .clickable(onClick = onClick)
            .padding(horizontal = 10.dp, vertical = 9.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        Box(
            modifier = Modifier.size(31.dp).clip(RoundedCornerShape(9.dp))
                .background(Color.White.copy(alpha = 0.07f)),
            contentAlignment = Alignment.Center
        ) {
            Icon(
                imageVector = icon,
                contentDescription = null,
                tint = if (danger) Color(0xFFE28B8B) else BMenuText,
                modifier = Modifier.size(16.dp)
            )
        }
        Spacer(Modifier.width(9.dp))
        Column(modifier = Modifier.weight(1f)) {
            Text(
                title,
                color = if (danger) Color(0xFFE28B8B) else BMenuText,
                fontSize = 11.5.sp,
                fontWeight = FontWeight.SemiBold,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis
            )
            Text(
                subtitle,
                color = BMenuMuted,
                fontSize = 9.sp,
                lineHeight = 12.sp,
                maxLines = 2,
                overflow = TextOverflow.Ellipsis
            )
        }
    }
}

@Composable
private fun BMenuTabBar(selected: BMenuPage, onSelect: (BMenuPage) -> Unit) {
    Row(
        modifier = Modifier.fillMaxWidth().clip(RoundedCornerShape(16.dp))
            .background(BMenuCard).padding(4.dp),
        horizontalArrangement = Arrangement.spacedBy(2.dp)
    ) {
        BMenuPage.values().forEach { item ->
            val active = item == selected
            Column(
                modifier = Modifier.weight(1f).clip(RoundedCornerShape(12.dp))
                    .clickable { onSelect(item) }.padding(vertical = 3.dp),
                horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.Center
            ) {
                Box(
                    modifier = Modifier.size(width = 34.dp, height = 22.dp)
                        .clip(CircleShape)
                        .background(if (active) BMenuSelected else Color.Transparent),
                    contentAlignment = Alignment.Center
                ) {
                    Icon(
                        imageVector = item.icon,
                        contentDescription = Tr.t(item.label),
                        tint = if (active) BMenuText else BMenuMuted,
                        modifier = Modifier.size(15.dp)
                    )
                }
                Text(
                    text = item.label,
                    color = if (active) BMenuText else BMenuMuted,
                    fontSize = 8.5.sp,
                    fontWeight = if (active) FontWeight.Bold else FontWeight.Medium,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis
                )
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
if text.count(dispatch_anchor) == 1:
    text = text.replace(dispatch_anchor, dispatch_replacement, 1)
elif "BLClientBMenuHotkey.handle(this, event)" not in text:
    raise SystemExit("B-Menu dispatch insertion anchor mismatch")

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
text = ensure_import(text, "androidx.compose.runtime.SideEffect")
text = ensure_import(text, "androidx.compose.runtime.DisposableEffect")
if text.count(state_anchor) == 1:
    text = text.replace(state_anchor, state_replacement, 1)
    menu_state = "showBLClientBMenu"
elif re.search(r"(?m)^\s*var showBLMenu by remember", text):
    menu_state = "showBLMenu"
elif re.search(r"(?m)^\s*var showBLClientBMenu by remember", text):
    menu_state = "showBLClientBMenu"
else:
    raise SystemExit("Could not locate a BL-Menu state variable in GameActivity.")
toggle_marker = f"BLClientBMenuHotkey.setToggleHandler {{\n            {menu_state} = !{menu_state}"
if toggle_marker not in text:
    lines = text.splitlines(True)
    for index, line in enumerate(lines):
        if line.strip().startswith(f"var {menu_state} by remember"):
            block = (
                "    SideEffect {\n"
                "        BLClientBMenuHotkey.setToggleHandler {\n"
                f"            {menu_state} = !{menu_state}\n"
                "        }\n"
                "    }\n"
                "    DisposableEffect(Unit) {\n"
                "        onDispose { BLClientBMenuHotkey.setToggleHandler(null) }\n"
                "    }\n"
            )
            lines.insert(index + 1, block)
            text = "".join(lines)
            break
    else:
        raise SystemExit("BL-Menu state found, but its declaration could not be located.")

overlay_anchor = """    val overlayCoversGame = showInGameSettingsDialog || showExitConfirmDialog || isCustomGuiEditorActive || showLoadingOverlay || streamerEditorOpen"""
overlay_replacement = f"""    val overlayCoversGame = {menu_state} || showInGameSettingsDialog || showExitConfirmDialog || isCustomGuiEditorActive || showLoadingOverlay || streamerEditorOpen"""
if text.count(overlay_anchor) == 1:
    text = text.replace(overlay_anchor, overlay_replacement, 1)
elif f"{menu_state} || showInGameSettingsDialog" not in text:
    pattern = re.compile(r"(?m)^(\s*val overlayCoversGame = )")
    text, count = pattern.subn(lambda match: match.group(1) + menu_state + " || ", text, count=1)
    if count != 1:
        raise SystemExit("Could not locate overlayCoversGame for BL-Menu.")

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

        // Menu dalam game (ketuk gerigi atau angka FPS для открытия)
        GameMenuSheet("""
menu_replacement = menu_replacement.replace("showBLClientBMenu", menu_state)
if text.count(menu_anchor) == 1:
    text = text.replace(menu_anchor, menu_replacement, 1)
elif f"visible = {menu_state}" not in text or "BLClientBMenu(" not in text:
    menu_call = menu_replacement[:menu_replacement.find("        // Menu dalam game")]
    menu_position = text.find("GameMenuSheet(")
    if menu_position < 0:
        raise SystemExit("Could not locate GameMenuSheet for BL-Menu insertion.")
    text = text[:menu_position] + menu_call + text[menu_position:]

# No screenshot/banner is copied into the menu; the header uses the app launcher icon.

MENU.parent.mkdir(parents=True, exist_ok=True)
MENU.write_text(menu_source, encoding="utf-8")
GAME.write_text(text, encoding="utf-8")
print("BL-Client B-Menu (P hotkey + configurable key) injected.")
