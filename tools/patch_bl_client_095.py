#!/usr/bin/env python3
"""BOUNTY CLIENT 0.9.5 — responsive landscape shell, unified controls, BL-Menu and world-only FOV mode."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party" / "AmberLauncher" / "app"
JAVA = "src/main/java/com/israadev/nuxlauncher"

def read(rel):
    p = APP / rel
    if not p.is_file():
        raise SystemExit("0.9.5 required source is missing: " + rel)
    return p.read_text(encoding="utf-8")

def write(rel, value):
    (APP / rel).write_text(value, encoding="utf-8")

def once(source, old, new, label):
    n = source.count(old)
    if n == 0 and new in source:
        return source
    if n != 1:
        raise SystemExit(label + ": expected one source anchor, found " + str(n))
    return source.replace(old, new, 1)

# A. Unified adaptive landscape navigation rail. The Android app icon is only used here.
chrome = r'''package com.israadev.nuxlauncher.ui.screens

import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.*
import androidx.compose.material3.Icon
import com.israadev.nuxlauncher.ui.i18n.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.israadev.nuxlauncher.ui.theme.amberGlass

fun blLauncherSidebarWidth(screenWidthDp: Int): Dp = when {
    screenWidthDp < 560 -> 80.dp
    screenWidthDp < 900 -> 102.dp
    screenWidthDp < 1200 -> 120.dp
    else -> 140.dp
}

@Composable
fun BLLauncherSidebar(
    currentTab: String,
    width: Dp,
    modifier: Modifier = Modifier,
    onNavigate: (String) -> Unit
) {
    data class Item(
        val label: String,
        val route: String,
        val icon: androidx.compose.ui.graphics.vector.ImageVector
    )
    val items = listOf(
        Item("Главная", "home", Icons.Outlined.Home),
        Item("Версии", "versions", Icons.Outlined.ViewList),
        Item("Управление", "gui_editor", Icons.Outlined.SportsEsports),
        Item("Растяг", "stretch", Icons.Outlined.Tune),
        Item("FPS", "fps", Icons.Outlined.Speed),
        Item("Модули", "modules", Icons.Outlined.Extension),
        Item("Аккаунты", "accounts", Icons.Outlined.Person),
        Item("Темы", "themes", Icons.Outlined.Palette),
        Item("Текстуры", "textures", Icons.Outlined.Image),
        Item("Настройки", "settings", Icons.Outlined.Settings)
    )
    val selected = when (currentTab) {
        "create_instance" -> "versions"
        "instance_content", "mods" -> "modules"
        else -> currentTab
    }
    val compact = width < 100.dp
    val railShape = RoundedCornerShape(20.dp)
    Column(
        modifier = modifier
            .width(width)
            .fillMaxHeight()
            .padding(start = 5.dp, top = 7.dp, bottom = 7.dp)
            .clip(railShape)
            .amberGlass(railShape)
            .padding(horizontal = if (compact) 5.dp else 8.dp, vertical = 7.dp),
        horizontalAlignment = Alignment.CenterHorizontally
    ) {
        Image(
            painter = painterResource(com.israadev.nuxlauncher.R.drawable.bl_client_icon),
            contentDescription = "Иконка BOUNTY CLIENT",
            modifier = Modifier.size(if (compact) 34.dp else 42.dp)
        )
        Text(
            "BL",
            color = Color.White,
            fontSize = if (compact) 12.sp else 14.sp,
            fontWeight = FontWeight.Black,
            letterSpacing = 1.sp,
            modifier = Modifier.padding(top = 3.dp, bottom = 7.dp)
        )
        Box(Modifier.fillMaxWidth().height(1.dp).background(Color.White.copy(alpha = 0.22f)))
        Spacer(Modifier.height(6.dp))
        Column(
            modifier = Modifier.weight(1f).fillMaxWidth().verticalScroll(rememberScrollState()),
            verticalArrangement = Arrangement.spacedBy(3.dp)
        ) {
            items.forEach { item ->
                val active = selected == item.route
                val itemShape = RoundedCornerShape(11.dp)
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .height(if (compact) 31.dp else 36.dp)
                        .clip(itemShape)
                        .background(if (active) Color.White else Color.Transparent, itemShape)
                        .border(if (active) 1.dp else 0.dp, if (active) Color.White else Color.Transparent, itemShape)
                        .clickable { onNavigate(item.route) }
                        .padding(horizontal = if (compact) 4.dp else 7.dp),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(if (compact) 4.dp else 7.dp)
                ) {
                    Icon(
                        item.icon,
                        contentDescription = item.label,
                        tint = if (active) Color.Black else Color.White.copy(alpha = 0.80f),
                        modifier = Modifier.size(if (compact) 13.dp else 16.dp)
                    )
                    Text(
                        item.label,
                        color = if (active) Color.Black else Color.White.copy(alpha = 0.88f),
                        fontSize = if (compact) 8.sp else 10.sp,
                        fontWeight = if (active) FontWeight.Bold else FontWeight.Medium,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis
                    )
                }
            }
        }
        Box(Modifier.fillMaxWidth().height(1.dp).background(Color.White.copy(alpha = 0.16f)))
        Text(
            "BOUNTY",
            color = Color.White.copy(alpha = 0.48f),
            fontSize = 8.sp,
            fontWeight = FontWeight.Bold,
            letterSpacing = 1.1.sp,
            modifier = Modifier.padding(top = 6.dp)
        )
    }
}
'''
write("src/main/java/com/israadev/nuxlauncher/ui/screens/BLLauncherChrome.kt", chrome)

if "instances: List<Instance>" not in read("src/main/java/com/israadev/nuxlauncher/ui/screens/BLHomeScene.kt"):
    # B. Home: landscape two-pane layout at phone widths; remove the About button.
    rel = "src/main/java/com/israadev/nuxlauncher/ui/screens/BLHomeScene.kt"
    s = read(rel)
    s = s.replace("if (maxWidth >= 620.dp)", "if (maxWidth >= 500.dp)", 1)
    s = s.replace('HomeHeaderAction("О КЛИЕНТЕ", onOpenAbout)', '')
    # Preserve the callback parameter for existing screen callers; the visible About action itself is removed.
    if 'HomeHeaderAction("О КЛИЕНТЕ"' in s or 'onOpenAbout()' in s:
        raise SystemExit("BLHomeScene still contains an About reference")
    write(rel, s)
    
    
else:
    print("0.9.8 home layout replaces the old two-pane home")

# C. Remove About state, button route and dialog; keep help, updates, logs, storage and reset.
rel = "src/main/java/com/israadev/nuxlauncher/ui/screens/DashboardScreen.kt"
s = read(rel)
s = re.sub(r'\s*var showAboutDialog by remember \{[^\n]*\}\s*', '\n', s)
s = re.sub(r'onOpenAbout\s*=\s*\{[^{}]*showAboutDialog[^{}]*\}', 'onOpenAbout = {}', s)
s = s.replace('"about" -> showAboutDialog = true', '"about" -> { settingsFocus = "general"; currentTab = "settings" }')
# Remove the modal itself even if an upstream comment or surrounding whitespace changes.
s = re.sub(
    r'\s*if \(showAboutDialog\) \{\s*NuxAboutDialog\([\s\S]*?\n\s*\}\s*',
    '\n',
    s,
    count=1
)
if 'showAboutDialog' in s:
    raise SystemExit("DashboardScreen still references About state")
write(rel, s)

rel = "src/main/java/com/israadev/nuxlauncher/ui/screens/SettingsScreen.kt"
s = read(rel)
s = s.replace('    var showAboutDialog by remember { mutableStateOf(false) }\n', '')
s = s.replace('"about" -> 3', '"general" -> 3')
for old, new in [
    ('Triple(0, "Game", Icons.Outlined.ViewInAr)', 'Triple(0, "Игра", Icons.Outlined.ViewInAr)'),
    ('Triple(1, "Kontrol", Icons.Outlined.SportsEsports)', 'Triple(1, "Управление", Icons.Outlined.SportsEsports)'),
    ('Triple(2, "Tampilan", Icons.Outlined.Image)', 'Triple(2, "Внешний вид", Icons.Outlined.Image)'),
    ('Triple(3, "Tentang", Icons.Outlined.Info)', 'Triple(3, "Общие", Icons.Outlined.Settings)'),
    ('Triple(4, "Rust", Icons.Outlined.Memory)', 'Triple(4, "Дополнительно", Icons.Outlined.Memory)'),
    ('SettingsPage("Tentang", searching || section == 3)', 'SettingsPage("Общие", searching || section == 3)'),
    ('SettingsGroup("Pembaruan")', 'SettingsGroup("Обновления")'),
    ('SettingsGroup("Log game")', 'SettingsGroup("Журнал игры")'),
    ('SettingsGroup("Penyimpanan data")', 'SettingsGroup("Хранилище")'),
    ('SettingsGroup("Aplikasi")', 'SettingsGroup("Общие действия")'),
    ('title = "Bantuan"', 'title = "Помощь"'),
    ('title = "Reset ke default"', 'title = "Сброс настроек"'),
    ('Speed to "Performa"', 'Speed to "Производительность"'),
    ('Layers to "Grafis"', 'Layers to "Графика"'),
    ('Videocam to "Rekam & Streamer"', 'Videocam to "Запись и стрим"'),
    ('Tune to "Lanjutan"', 'Tune to "Дополнительно"'),
    ('TouchApp to "Sentuh"', 'TouchApp to "Сенсорное управление"'),
    ('Keyboard to "Keyboard & mouse"', 'Keyboard to "Клавиатура и мышь"'),
    ('Gamepad to "Controller"', 'Gamepad to "Геймпад"'),
    ('Settings to "Umum"', 'Settings to "Общие"'),
    ('Palette to "Warna & gaya"', 'Palette to "Оформление"'),
    ('Image to "Latar & efek"', 'Image to "Фон и эффекты"')
]:
    s = s.replace(old, new)
s = re.sub(
    r'\s*SettingDivider\(\)\s*SettingActionRow\(\s*title = "Tentang & lisensi",[\s\S]*?onClick = \{ showAboutDialog = true \}\s*\)\s*',
    '\n',
    s,
    count=1
)
s = re.sub(
    r'\n\s*if \(showAboutDialog\) \{\s*NuxAboutDialog\([\s\S]*?\)\s*\}\s*',
    '\n',
    s,
    count=1
)
if 'showAboutDialog' in s or 'Tentang & lisensi' in s or 'SettingsPage("Tentang"' in s:
    raise SystemExit("SettingsScreen still contains About section/dialog")
stretch_anchor = '                            BLSettingsGroup("Драйверы и графический API") {'
stretch_block = '''                            SettingsGroup("Растяг игрового мира") {
                                SettingSwitchRow(
                                    title = "Расширенный обзор мира",
                                    desc = "Увеличивает поле зрения только у 3D-мира. Чат, инвентарь и HUD сохраняют обычный масштаб. Применяется при следующем запуске Minecraft.",
                                    checked = currentSettings.stretchMinecraft,
                                    onCheckedChange = { enabled ->
                                        SettingsManager.updateSettings(
                                            context,
                                            SettingsManager.settings.value.copy(stretchMinecraft = enabled)
                                        )
                                    }
                                )
                            }

'''
s = once(s, stretch_anchor, stretch_block + stretch_anchor, "world-only stretch settings row")
write(rel, s)

# D. Remove the old full-frame 4:3 surface scaling and implement world-only wide FOV at JVM start.
rel = "src/main/java/com/israadev/nuxlauncher/GameActivity.kt"
s = read(rel)
old_full_frame = '''        if (settings.stretchMinecraft) {
            val height = (screenH * ratio).roundToInt().coerceAtLeast(1)
            val width = (height * 4f / 3f).roundToInt().coerceAtLeast(1)
            return Pair(width, height)
        }
'''
s = once(s, old_full_frame, '', "remove whole-frame 4:3 stretch")
old_apply = '''    /** Toggles a 4:3 game buffer stretched across the full landscape screen. */
    private fun applyMinecraftStretch(enabled: Boolean) {
        val current = SettingsManager.settings.value
        SettingsManager.updateSettings(this, current.copy(stretchMinecraft = enabled))
        pushResolutionToSurface(if (enabled) "Растяжение 4:3" else "Обычный формат")
    }'''
new_apply = '''    /** Stores the world-only FOV mode. It is applied before the next Minecraft JVM starts. */
    private fun applyMinecraftStretch(enabled: Boolean) {
        val current = SettingsManager.settings.value
        SettingsManager.updateSettings(this, current.copy(stretchMinecraft = enabled))
        LoggerBridge.append("▷ [Stretch] Режим 3D FOV " + if (enabled) "включён (следующий запуск)" else "выключен (следующий запуск)")
        Toast.makeText(
            this,
            if (enabled) "Расширенный обзор мира применится при следующем запуске" else "Обычный обзор применится при следующем запуске",
            Toast.LENGTH_SHORT
        ).show()
    }'''
s = once(s, old_apply, new_apply, "world-only FOV toggle")
options_anchor = '''                MCOptions.setup(this@GameActivity, gameDir)
                MCOptions.apply {'''
options_replacement = '''                MCOptions.setup(this@GameActivity, gameDir)
                val originalFovFile = File(gameDir, ".bl-world-fov-original")
                if (activeSettings.stretchMinecraft) {
                    if (!originalFovFile.isFile) {
                        val originalFov = MCOptions.get("fov")?.replace("\\\\", "")?.trim().orEmpty().ifBlank { "0.5" }
                        originalFovFile.writeText(originalFov)
                    }
                    MCOptions.set("fov", "1.0")
                } else if (originalFovFile.isFile) {
                    val originalFov = runCatching { originalFovFile.readText().trim().replace("\\\\", "") }.getOrNull()
                    if (originalFov?.toFloatOrNull() != null) MCOptions.set("fov", originalFov)
                    originalFovFile.delete()
                }
                MCOptions.apply {'''
s = once(s, options_anchor, options_replacement, "apply world-only FOV before game launch")
write(rel, s)

# Explain the FOV-only behaviour in the normal in-game settings panel.
rel = "src/main/java/com/israadev/nuxlauncher/ui/dialogs/GameMenuSheet.kt"
s = read(rel)
s = s.replace(
    "Рендер 4:3 растягивается на весь экран. Выключи, чтобы вернуть обычные пропорции.",
    "Расширяет поле зрения 3D-мира. HUD, чат и инвентарь не масштабируются. Применяется при следующем запуске."
)
s = s.replace(
    "Сейчас включено пользовательское разрешение. Растяжение настраивается его шириной и высотой.",
    "Пользовательское разрешение не меняет интерфейс Minecraft. Широкий FOV настраивается отдельно."
)
write(rel, s)

# E. BL-Menu: eight separate category columns, matching the supplied reference.
bmenu = r'''package com.israadev.nuxlauncher

import android.content.Context
import android.view.KeyEvent
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.grid.GridCells
import androidx.compose.foundation.lazy.grid.LazyVerticalGrid
import androidx.compose.foundation.lazy.grid.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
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
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.window.Dialog
import androidx.compose.ui.window.DialogProperties
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.asStateFlow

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
            if (event.keyCode == KeyEvent.KEYCODE_BACK || event.keyCode == KeyEvent.KEYCODE_POWER ||
                event.keyCode == KeyEvent.KEYCODE_VOLUME_UP || event.keyCode == KeyEvent.KEYCODE_VOLUME_DOWN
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

private data class BLMenuCategory(val title: String, val entries: List<String>)

private val BL_MENU_CATEGORIES = listOf(
    BLMenuCategory("World", listOf("Build", "Nuker", "Scaffold", "Weather", "XRay")),
    BLMenuCategory("Player", listOf("Anti AFK", "Auto Eat", "Auto Eject", "Auto Fish", "Auto Mine", "Auto Tool", "Blink", "Chest Stealer", "Fast Interact", "Freecam", "Liquid Interact", "No Fall", "No Rotate", "Respawn", "Sneak", "Timer")),
    BLMenuCategory("Exploit", listOf("Anti Fire", "Anti Hunger", "Franky", "GhostHand", "Ignite", "Log", "New Chunks", "Portals")),
    BLMenuCategory("Combat", listOf("Aimbot", "Anti Bot", "Auto Armor", "Auto Clicker", "Auto Totem", "Auto Weapon", "BowAimbot", "Criticals", "Crystal Aura", "HitBox", "Hunt", "Kill Aura", "Pot", "SmoothAim", "Soup", "Velocity")),
    BLMenuCategory("Minigame", listOf("Bedwars", "CapsAndCrims", "Minestrike", "Murder", "PropHunt", "QuakeCraft", "SneakyAssassins")),
    BLMenuCategory("Misc", listOf("Animations", "Anti Aim", "Anti Desync", "Anti Hazard", "Anti Vanish", "Auto Cheat", "Auto Disconnect", "Auto Reconnect", "Discord RPC", "Fancy Chat", "Inventory", "ItemSaver", "Lag Position", "Middle Click Friend", "No SRP", "RainbowEnchant", "Screenshot Uploader", "Self Destruct", "Signs")),
    BLMenuCategory("Movement", listOf("AirJump", "Auto Jump", "Auto Walk", "Barlane", "BoatFly", "Click TP", "Elytra+", "Fast Fall", "Flight", "High Jump", "Jesus", "Levitation Control", "LongJump", "No Push", "No Slow", "Parkour", "Riding", "SafeWalk", "Speed")),
    BLMenuCategory("Render", listOf("Anti Blind", "Anti Overlay", "Breadcrumbs", "CameraClip", "Chams", "ClickGui", "Crosshair", "ESP", "Hud", "NameTags", "No Render", "Radar", "Search", "StorageESP", "Tracers", "Trajectories", "Wireframe"))
)

@Suppress("UNUSED_PARAMETER")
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
    val context = androidx.compose.ui.platform.LocalContext.current
    LaunchedEffect(context) { BLClientBMenuHotkey.load(context) }
    if (!visible) return

    Dialog(
        onDismissRequest = onDismiss,
        properties = DialogProperties(usePlatformDefaultWidth = false)
    ) {
        BoxWithConstraints(
            modifier = Modifier.fillMaxSize().background(Color(0x28000000)).padding(7.dp)
        ) {
            val columns = when {
                maxWidth >= 1150.dp -> 8
                maxWidth >= 950.dp -> 6
                maxWidth >= 680.dp -> 4
                maxWidth >= 520.dp -> 3
                else -> 2
            }
            val panelHeight = if (columns >= 6) (maxHeight - 4.dp).coerceAtLeast(190.dp) else 214.dp
            LazyVerticalGrid(
                columns = GridCells.Fixed(columns),
                modifier = Modifier.fillMaxSize(),
                horizontalArrangement = Arrangement.spacedBy(7.dp),
                verticalArrangement = Arrangement.spacedBy(7.dp),
                contentPadding = PaddingValues(bottom = 4.dp)
            ) {
                items(BL_MENU_CATEGORIES) { category ->
                    BLMenuCategoryPanel(
                        category = category,
                        modifier = Modifier.fillMaxWidth().height(panelHeight),
                        compact = columns < 6
                    )
                }
            }
        }
    }
}

@Composable
private fun BLMenuCategoryPanel(
    category: BLMenuCategory,
    modifier: Modifier = Modifier,
    compact: Boolean
) {
    val shape = RoundedCornerShape(15.dp)
    Column(
        modifier = modifier
            .clip(shape)
            .background(Color(0xE808090B), shape)
            .border(1.dp, Color.White.copy(alpha = 0.30f), shape)
            .padding(horizontal = if (compact) 8.dp else 10.dp, vertical = 8.dp)
    ) {
        Text(
            category.title,
            color = Color.White,
            fontSize = if (compact) 11.sp else 13.sp,
            fontWeight = FontWeight.Bold,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis
        )
        Spacer(Modifier.height(6.dp))
        Box(Modifier.fillMaxWidth().height(1.dp).background(Color.White.copy(alpha = 0.16f)))
        Spacer(Modifier.height(5.dp))
        Column(
            modifier = Modifier.weight(1f).fillMaxWidth().verticalScroll(rememberScrollState()),
            verticalArrangement = Arrangement.spacedBy(if (compact) 2.dp else 3.dp)
        ) {
            category.entries.forEach { entry ->
                Row(
                    modifier = Modifier.fillMaxWidth().heightIn(min = if (compact) 20.dp else 22.dp),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(5.dp)
                ) {
                    Text("›", color = Color.White.copy(alpha = 0.88f),
                        fontSize = if (compact) 12.sp else 14.sp, fontWeight = FontWeight.Medium)
                    Text(
                        entry,
                        color = Color.White.copy(alpha = 0.94f),
                        fontSize = if (compact) 9.sp else 11.sp,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis
                    )
                }
            }
        }
    }
}
'''
write(JAVA + "/BLClientBMenu.kt", bmenu)

# F. Loading screen: use the user-supplied End image and a lightweight animated sweep.
loading = r'''package com.israadev.nuxlauncher.ui.components

import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.Close
import androidx.compose.material3.Icon
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.window.Dialog
import com.israadev.nuxlauncher.ui.i18n.Text

@Composable
fun GameLoadingOverlay(
    visible: Boolean,
    instanceName: String,
    latestLog: String,
    onClose: () -> Unit,
    modifier: Modifier = Modifier,
    showClose: Boolean = true,
    mcVersion: String = "",
    loaderLabel: String = ""
) {
    if (!visible) return
    val motion = rememberInfiniteTransition(label = "bl-game-loading")
    val phase by motion.animateFloat(
        initialValue = -0.34f,
        targetValue = 1.34f,
        animationSpec = infiniteRepeatable(
            animation = tween(durationMillis = 1350, easing = LinearEasing),
            repeatMode = RepeatMode.Restart
        ),
        label = "bl-loading-sweep"
    )
    BoxWithConstraints(modifier = modifier.fillMaxSize().background(Color.Black)) {
        Image(
            painter = androidx.compose.ui.res.painterResource(com.israadev.nuxlauncher.R.drawable.bl_loading_background),
            contentDescription = null,
            contentScale = androidx.compose.ui.layout.ContentScale.Crop,
            modifier = Modifier.fillMaxSize()
        )
        Box(Modifier.fillMaxSize().background(Color.Black.copy(alpha = 0.34f)))
        if (showClose) {
            Box(
                modifier = Modifier.align(Alignment.TopEnd).padding(18.dp).size(38.dp)
                    .clip(RoundedCornerShape(12.dp))
                    .background(Color.Black.copy(alpha = 0.52f))
                    .border(1.dp, Color.White.copy(alpha = 0.48f), RoundedCornerShape(12.dp))
                    .clickable(onClick = onClose),
                contentAlignment = Alignment.Center
            ) {
                Icon(Icons.Outlined.Close, contentDescription = "Выйти из загрузки",
                    tint = Color.White, modifier = Modifier.size(19.dp))
            }
        }
        val availableHeight = maxHeight.value
        val markSize = (availableHeight * 0.27f).coerceIn(76f, 148f).sp
        Column(
            modifier = Modifier.align(Alignment.Center).fillMaxWidth(0.82f),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.spacedBy(10.dp)
        ) {
            Text(
                "BL",
                color = Color.White,
                fontSize = markSize,
                fontWeight = FontWeight.Black,
                fontFamily = FontFamily.Monospace,
                letterSpacing = (-7).sp,
                textAlign = TextAlign.Center,
                modifier = Modifier.drawBehind {
                    drawRoundRect(
                        color = Color.White.copy(alpha = 0.32f),
                        style = Stroke(width = 1.1.dp.toPx()),
                        cornerRadius = androidx.compose.ui.geometry.CornerRadius(12.dp.toPx())
                    )
                }.padding(horizontal = 16.dp, vertical = 2.dp)
            )
            Text(
                "BOUNTY CLIENT",
                color = Color.White.copy(alpha = 0.92f),
                fontSize = (availableHeight * 0.034f).coerceIn(12f, 17f).sp,
                fontWeight = FontWeight.ExtraBold,
                letterSpacing = 2.2.sp,
                maxLines = 1
            )
            Text(
                listOf(instanceName, mcVersion, loaderLabel).filter { it.isNotBlank() }.joinToString("  •  "),
                color = Color.White.copy(alpha = 0.75f),
                fontSize = 11.sp,
                fontWeight = FontWeight.Medium,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
                textAlign = TextAlign.Center
            )
            val trackShape = RoundedCornerShape(20.dp)
            Box(
                modifier = Modifier.fillMaxWidth(0.76f).height(7.dp)
                    .clip(trackShape)
                    .background(Color.Black.copy(alpha = 0.56f))
                    .border(1.dp, Color.White.copy(alpha = 0.54f), trackShape)
            ) {
                BoxWithConstraints(Modifier.fillMaxSize()) {
                    Box(
                        Modifier.offset(x = maxWidth * phase)
                            .width(maxWidth * 0.28f)
                            .fillMaxHeight()
                            .clip(trackShape)
                            .background(Color.White)
                    )
                }
            }
            Text(
                latestLog.ifBlank { "Подготовка игрового клиента…" },
                color = Color.White.copy(alpha = 0.86f),
                fontSize = 11.sp,
                maxLines = 2,
                overflow = TextOverflow.Ellipsis,
                textAlign = TextAlign.Center
            )
        }
    }
}
'''
# Add the custom clickable modifier used by this project.
loading = loading.replace(
    'import androidx.compose.ui.draw.clip\n',
    'import androidx.compose.ui.draw.clip\nimport com.israadev.nuxlauncher.ui.components.clickable\n'
)
write("src/main/java/com/israadev/nuxlauncher/ui/components/GameLoadingOverlay.kt", loading)

# G. Shared black/white buttons and selected states across account, mod, settings and creation screens.
rel = "src/main/java/com/israadev/nuxlauncher/ui/screens/AmberScreenParts.kt"
s = read(rel)
s = once(
    s,
    '''        modifier = Modifier
            .size(40.dp)
            .clip(CircleShape)
            .clickable { onClick() },''',
    '''        modifier = Modifier
            .size(40.dp)
            .clip(CircleShape)
            .amberGlass(CircleShape)
            .clickable { onClick() },''',
    "glass round icon button"
)
s = once(
    s,
    '''                if (selected) {
                    Modifier
                        .background(AmberUi.AccentBrush, CircleShape)
                        .border(1.dp, AmberUi.AccentEdge, CircleShape)
                } else {
                    Modifier.amberGlass(CircleShape)
                }''',
    '''                if (selected) {
                    Modifier.background(Color.White, CircleShape)
                        .border(1.dp, Color.White, CircleShape)
                } else {
                    Modifier.amberGlass(CircleShape)
                }''',
    "monochrome selected side item"
)
s = s.replace('tint = if (selected) Color.White else AmberUi.AccentSoft,',
              'tint = if (selected) Color.Black else AmberUi.Text,', 1)
s = s.replace('color = AmberUi.Text,\n            fontWeight = FontWeight.SemiBold,\n            fontSize = 13.sp,',
              'color = if (selected) Color.Black else AmberUi.Text,\n            fontWeight = FontWeight.SemiBold,\n            fontSize = 13.sp,', 1)
old_button = '''    Row(
        modifier = modifier
            .alpha(if (enabled) 1f else 0.4f)
            .height(40.dp)
            .amberPress(enabled = enabled)
            .clip(CircleShape)
            .background(if (filled) AmberUi.AccentBrush else SolidColor(AmberUi.GhostFill), CircleShape)
            .border(1.dp, if (danger) AmberUi.Danger.copy(alpha = 0.6f) else if (filled) AmberUi.AccentEdge else AmberUi.OutlineStrong, CircleShape)
            .clickable(enabled = enabled) { onClick() }
            .padding(horizontal = 18.dp),'''
new_button = '''    val buttonShape = RoundedCornerShape(13.dp)
    val foreground = if (danger) Color.White else if (filled) Color.Black else AmberUi.Text
    Row(
        modifier = modifier
            .alpha(if (enabled) 1f else 0.42f)
            .height(42.dp)
            .amberPress(enabled = enabled)
            .clip(buttonShape)
            .then(if (filled && !danger) Modifier.background(Color.White, buttonShape) else Modifier.amberGlass(buttonShape))
            .border(1.dp, Color.White.copy(alpha = if (filled && !danger) 0.92f else 0.34f), buttonShape)
            .clickable(enabled = enabled) { onClick() }
            .padding(horizontal = 16.dp),'''
s = once(s, old_button, new_button, "shared button visual refresh")
s = s.replace('tint = if (danger) AmberUi.Danger else AmberUi.Text,', 'tint = foreground,', 1)
s = s.replace('color = if (danger) AmberUi.Danger else AmberUi.Text,\n            fontWeight = FontWeight.SemiBold,\n            fontSize = 14.sp,',
              'color = foreground,\n            fontWeight = FontWeight.SemiBold,\n            fontSize = 13.sp,', 1)
write(rel, s)

# Settings category chips: selected surface is white with black text.
rel = "src/main/java/com/israadev/nuxlauncher/ui/components/NuxSettingParts.kt"
s = read(rel)
s = s.replace(
    '.background(if (selected) AmberUi.AccentBrush else SolidColor(AmberUi.GhostFill), shape)',
    '.background(if (selected) SolidColor(Color.White) else SolidColor(AmberUi.GhostFill), shape)',
    1
)
s = s.replace('color = if (selected) AmberUi.Text else AmberUi.TextDim,',
              'color = if (selected) Color.Black else AmberUi.TextDim,', 1)
write(rel, s)

# H. Source-level regression guards.
chrome_check = read("src/main/java/com/israadev/nuxlauncher/ui/screens/BLLauncherChrome.kt")
assert 'fun blLauncherSidebarWidth' in chrome_check
assert '"О клиенте"' not in chrome_check and '"about"' not in chrome_check
home_check = read("src/main/java/com/israadev/nuxlauncher/ui/screens/BLHomeScene.kt")
assert 'HomeHeaderAction("О КЛИЕНТЕ"' not in home_check
settings_check = read("src/main/java/com/israadev/nuxlauncher/ui/screens/SettingsScreen.kt")
assert 'Tentang & lisensi' not in settings_check
assert 'title = "Расширенный обзор мира"' in settings_check
game_check = read("src/main/java/com/israadev/nuxlauncher/GameActivity.kt")
start = game_check.find("private fun getScaledDisplayDimensions")
end = game_check.find("private fun reapplyTextureBufferSize", start)
assert 'settings.stretchMinecraft' not in game_check[start:end]
assert 'MCOptions.set("fov", "1.0")' in game_check
menu_check = read(JAVA + "/BLClientBMenu.kt")
for label in ("World", "Player", "Exploit", "Combat", "Minigame", "Misc", "Movement", "Render"):
    assert 'BLMenuCategory("' + label + '"' in menu_check
loading_check = read("src/main/java/com/israadev/nuxlauncher/ui/components/GameLoadingOverlay.kt")
assert 'R.drawable.bl_loading_background' in loading_check and '"BL"' in loading_check
print("BL-Client 0.9.5: adaptive landscape shell, About removal, eight-column BL-Menu, End splash and world-only FOV mode applied.")
