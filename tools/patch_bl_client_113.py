#!/usr/bin/env python3
"""BOUNTY CLIENT 1.0.12: one native BL menu, fixed BL icon button and clean control layouts."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = "src/main/java/com/israadev/nuxlauncher"

def read(rel: str) -> str:
    path = APP / rel
    if not path.is_file():
        raise SystemExit("1.0.12 required source is missing: " + rel)
    return path.read_text(encoding="utf-8")

def write(rel: str, content: str) -> None:
    path = APP / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")

def once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count == 0 and new in source:
        return source
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one anchor, found {count}")
    return source.replace(old, new, 1)

def merge_tsv(path: Path, entries: list[tuple[str, str]]) -> None:
    if not path.is_file():
        raise SystemExit("Missing translation dictionary: " + str(path.relative_to(ROOT)))
    lines = path.read_text(encoding="utf-8").splitlines()
    for key, value in entries:
        replacement = key + "\t" + value
        found = False
        for i, current in enumerate(lines):
            if current.partition("\t")[0] == key:
                lines[i] = replacement
                found = True
        if not found:
            lines.append(replacement)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")

# A. Keep the existing app icon as the one source of truth for both the launcher icon
# and the small in-game BL button. Branding runs before this script.
brand_path = ROOT / "tools/brand_bl_java.py"
if not brand_path.is_file():
    raise SystemExit("The BOUNTY app branding script is missing.")
brand = brand_path.read_text(encoding="utf-8")
old_candidates = """icon_candidates = [
    ROOT / "BOUNTY-LAUNCHER-MOBILE/app/src/main/res/drawable-nodpi/bl_overlay_user.webp",
    ROOT / "BOUNTY-LAUNCHER-MOBILE/app/src/main/res/drawable-nodpi/bounty_launcher_user.webp",
    ROOT / "BL-CLIENT-ANDROID/assets/bl_client_icon.webp",
    ROOT / "BOUNTY-LAUNCHER-MOBILE/app/src/main/res/mipmap-nodpi/ic_launcher.png",
]"""
new_candidates = """icon_candidates = [
    ROOT / "BL-CLIENT-ANDROID/assets/bl_client_icon.webp",
    ROOT / "BOUNTY-LAUNCHER-MOBILE/app/src/main/res/drawable-nodpi/bl_overlay_user.webp",
    ROOT / "BOUNTY-LAUNCHER-MOBILE/app/src/main/res/drawable-nodpi/bounty_launcher_user.webp",
    ROOT / "BOUNTY-LAUNCHER-MOBILE/app/src/main/res/mipmap-nodpi/ic_launcher.png",
]"""
brand = once(brand, old_candidates, new_candidates, "make the BL-Client icon the primary Android launcher icon")
brand_path.write_text(brand, encoding="utf-8")

# B. Remove the parallel B-Menu dialog injected by the older build step.
game_rel = JAVA + "/GameActivity.kt"
game = read(game_rel)
game = game.replace(
    """        // BL-Client B-Menu: only the configured key is intercepted.
        if (BLClientBMenuHotkey.handle(this, event)) return true

""",
    "",
    1
)
old_menu_state = """    var showBLClientBMenu by remember { mutableStateOf(false) }
    SideEffect {
        BLClientBMenuHotkey.setToggleHandler {
            showBLClientBMenu = !showBLClientBMenu
        }
    }
    DisposableEffect(Unit) {
        onDispose { BLClientBMenuHotkey.setToggleHandler(null) }
    }
"""
game = game.replace(old_menu_state, "", 1)
game = game.replace(
    "val overlayCoversGame = showBLClientBMenu || showInGameSettingsDialog",
    "val overlayCoversGame = showInGameSettingsDialog",
    1
)
game, removed = re.subn(
    r"        // Separate BL-Client overlay;[\s\S]*?\n        // Menu dalam game",
    "        // Menu dalam game",
    game,
    count=1
)
if removed != 1:
    raise SystemExit("The duplicate BLClientBMenu dialog was not found or was already changed.")

# The app-icon button is an independent game overlay, not a control-layout item.
button_file = r'''package com.israadev.nuxlauncher

import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.unit.dp

@Composable
fun BLClientMenuButton(
    modifier: Modifier = Modifier,
    onClick: () -> Unit
) {
    val shape = RoundedCornerShape(13.dp)
    Box(
        modifier = modifier
            .size(42.dp)
            .clip(shape)
            .background(Color(0xD90C1016))
            .border(1.dp, Color.White.copy(alpha = 0.30f), shape)
            .clickable(onClick = onClick),
        contentAlignment = Alignment.Center
    ) {
        Image(
            painter = painterResource(com.israadev.nuxlauncher.R.drawable.bl_client_icon),
            contentDescription = "BL",
            contentScale = ContentScale.Fit,
            modifier = Modifier.size(27.dp)
        )
    }
}
'''
write(JAVA + "/BLClientMenuButton.kt", button_file)

button_call = """        if (controlsAllowed && !ghostControls && !showInGameSettingsDialog) {
            Box(modifier = Modifier.fillMaxSize()) {
                BLClientMenuButton(
                    modifier = Modifier.align(Alignment.TopEnd).padding(top = 12.dp, end = 12.dp),
                    onClick = { showInGameSettingsDialog = true }
                )
            }
        }

"""
if "BLClientMenuButton(" not in game:
    anchor = "        // Overlay mode streamer:"
    if game.count(anchor) != 1:
        raise SystemExit("Could not locate the in-game overlay position for the fixed BL button.")
    game = game.replace(anchor, button_call + anchor, 1)
write(game_rel, game)

# Delete the obsolete parallel screen generated by patch_bl_client_bmenu.py.
parallel_menu = APP / JAVA / "BLClientBMenu.kt"
if parallel_menu.exists():
    parallel_menu.unlink()

# C. Restyle the existing GameMenuSheet rather than inserting another menu.
menu_rel = JAVA + "/ui/dialogs/GameMenuSheet.kt"
menu = read(menu_rel)
menu = once(
    menu,
    """private enum class MenuPage(val label: String, val icon: String) {
    HOME("Utama", "home"),
    DISPLAY("Tampilan", "eye"),
    CONTROLS("Kontrol", "sliders"),
    GYRO("Gyro", "target"),
    RECORD("Rekam", "record")
}""",
    """private enum class MenuPage(val label: String, val icon: String) {
    HOME("Home", "home"),
    DISPLAY("Display", "eye"),
    CONTROLS("Controls", "sliders"),
    GYRO("Gyroscope", "target"),
    RECORD("Recording", "record")
}""",
    "use shared RU/EN labels for the native menu tabs"
)
menu = once(
    menu,
    "val panelShape = RoundedCornerShape(topStart = 24.dp, bottomStart = 24.dp)",
    "val panelShape = RoundedCornerShape(24.dp)",
    "use a centered rounded BL dashboard panel"
)
root_box = """        Box(
            modifier = Modifier
                .fillMaxSize()
                .pointerInput(Unit) { detectTapGestures { dismiss() } },
            contentAlignment = Alignment.CenterEnd
        ) {"""
root_box_new = root_box.replace(
    "contentAlignment = Alignment.CenterEnd",
    "contentAlignment = if (hasLeft) Alignment.CenterEnd else Alignment.Center"
)
menu = once(menu, root_box, root_box_new, "center the native menu when no streamer side panel is open")
old_surface = """                modifier = Modifier
                    .fillMaxHeight()
                    // fractionWidthCapped: pecahan lebar layar tetapi paling lebar 380dp (lihat penjelasannya).
                    .fractionWidthCapped(0.56f, 380.dp)
                    .clip(panelShape)
                    // Opak: tidak ikut slider transparansi panel, dan tidak perlu memadukan warna dengan game.
                    .background(c.surface)
                    .border(1.dp, AmberUi.Outline, panelShape)"""
new_surface = """                modifier = Modifier
                    .fillMaxWidth(if (hasLeft) 0.70f else 0.92f)
                    .fillMaxHeight(0.90f)
                    .clip(panelShape)
                    .background(Color(0xF20B0E13))
                    .border(1.dp, Color.White.copy(alpha = 0.18f), panelShape)"""
menu = once(menu, old_surface, new_surface, "replace the narrow legacy sidebar with the wide BL dashboard")

menu = once(menu, 'text = "Menu",', 'text = "BOUNTY CLIENT",', "replace the generic Menu heading with the client name")
menu = once(
    menu,
    "fontSize = 16.sp,\n                            fontWeight = FontWeight.SemiBold",
    "fontSize = 18.sp,\n                            fontWeight = FontWeight.Bold,\n                            letterSpacing = 0.8.sp",
    "strengthen the BL dashboard header"
)
menu = once(
    menu,
    """                            MenuPage.HOME -> {
                                Row(""",
    """                            MenuPage.HOME -> {
                                MenuSubheader("Quick actions")
                                Row(""",
    "add the quick-actions section to the actual home menu"
)

# The screenshot-inspired grid contains the real functions from the existing menu.
for old, new, label in (
    ('label = "Keyboard",', 'label = "Keyboard",\n                                        description = "Open the on-screen keyboard",', "keyboard action"),
    ('label = "Tombol",', 'label = "Touch controls",\n                                        description = "Show or hide on-screen controls",', "toggle-controls action"),
    ('label = "Atur tombol",', 'label = "Control editor",\n                                        description = "Change the position and size of controls",', "control editor action"),
    ('label = "Log",', 'label = "Game log",\n                                        description = "Open Minecraft logs and FPS details",', "game log action"),
    ('MenuSubheader("Pintasan tombol")', 'MenuSubheader("Quick keys")', "quick keys heading")
):
    menu = once(menu, old, new, "translate native BL menu " + label)

action_start = menu.find("@Composable\nprivate fun ActionTile(")
action_end = menu.find("\n@Composable\nprivate fun KeyGrid", action_start)
if action_start < 0 or action_end < 0:
    raise SystemExit("Could not locate the native ActionTile component.")
new_action_tile = r'''@Composable
private fun ActionTile(
    modifier: Modifier,
    icon: String,
    label: String,
    description: String = "",
    active: Boolean = false,
    slash: Boolean = false,
    onClick: () -> Unit
) {
    val shape = RoundedCornerShape(16.dp)
    Column(
        modifier = modifier
            .height(96.dp)
            .clip(shape)
            .background(if (active) Color(0xFF242B35) else Color(0xFF171C23))
            .border(1.dp, Color.White.copy(alpha = if (active) 0.28f else 0.13f), shape)
            .amberTap(onClick)
            .padding(horizontal = 11.dp, vertical = 10.dp),
        verticalArrangement = Arrangement.Center
    ) {
        Row(
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(10.dp)
        ) {
            Box(
                modifier = Modifier
                    .size(38.dp)
                    .clip(RoundedCornerShape(12.dp))
                    .background(Color.White.copy(alpha = if (active) 0.14f else 0.07f)),
                contentAlignment = Alignment.Center
            ) {
                AmberIcon(icon, 18.dp, Color.White.copy(alpha = 0.96f), slash = slash)
            }
            Column(modifier = Modifier.weight(1f)) {
                Text(
                    text = label,
                    color = Color(0xFFF4F6F8),
                    fontSize = 12.sp,
                    fontWeight = FontWeight.Bold,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis
                )
                if (description.isNotBlank()) {
                    Spacer(modifier = Modifier.height(4.dp))
                    Text(
                        text = description,
                        color = Color(0xFFA6AFBB),
                        fontSize = 10.sp,
                        lineHeight = 13.sp,
                        maxLines = 2,
                        overflow = TextOverflow.Ellipsis
                    )
                }
            }
        }
    }
}
'''
menu = menu[:action_start] + new_action_tile + menu[action_end:]
write(menu_rel, menu)

# D. Remove the old MENU/CLOSE layout widget from rendering. The fixed BL icon button opens the menu.
control_rel = JAVA + "/ui/control/ControlOverlay.kt"
control = read(control_rel)
control = once(
    control,
    "val hasPill = buttons.any { it.isMenuPill() }",
    "val hasPill = false",
    "make the fixed BL button independent from editable controls"
)
old_branch = """                    "MENU", "CLOSE" -> PlacedAt(buttonsAsWindows, left, top) { place ->
                        MenuPillButton(
                            btn = btn,
                            modifier = place,
                            uiHidden = !controlsVisible,
                            onMenu = onOpenMenu,
                            onToggleUi = onToggleControls
                        )
                    }"""
control = once(control, old_branch, '                    "MENU", "CLOSE" -> Unit', "disable legacy menu controls")
write(control_rel, control)

# E. Migrate saved, imported and default control layouts so MENU/CLOSE can never reappear.
layout_rel = JAVA + "/core/controls/ControlLayoutManager.kt"
layout = read(layout_rel)
layout_helper = """    private fun getLayoutFile(context: Context): File {
        val dir = File(context.filesDir, "controls")
        if (!dir.exists()) dir.mkdirs()
        return File(dir, "default_layout.json")
    }

"""
new_layout_helper = layout_helper + """    private fun withoutMenuButton(list: List<CustomControlButton>): List<CustomControlButton> =
        list.filterNot { it.isSystem && (it.systemAction == "MENU" || it.systemAction == "CLOSE") }

"""
layout = once(layout, layout_helper, new_layout_helper, "add saved-layout menu migration helper")

old_loaded = """                val loaded = parseButtons(json)
                if (!loaded.isNullOrEmpty()) {
                    // Layout bawaan versi lama yang belum pernah diubah: ganti ke layout baru.
                    // Layout yang sudah diatur pengguna tidak disentuh.
                    if (isUntouchedDefault(loaded)) {
                        val fresh = getDefaultButtons()
                        _buttons.value = fresh
                        save(context, fresh)
                    } else {
                        _buttons.value = loaded
                    }
                    return
                }"""
new_loaded = """                val loaded = parseButtons(json)
                if (!loaded.isNullOrEmpty()) {
                    // Recognize an untouched default before migrating its old MENU item.
                    if (isUntouchedDefault(loaded)) {
                        val fresh = getDefaultButtons()
                        _buttons.value = fresh
                        save(context, fresh)
                    } else {
                        val cleaned = withoutMenuButton(loaded)
                        _buttons.value = cleaned
                        if (cleaned.size != loaded.size) save(context, cleaned)
                    }
                    return
                }"""
layout = once(layout, old_loaded, new_loaded, "migrate MENU out of existing saved layouts")

old_backup = """        val restored = readBackup()
        if (restored != null) {
            if (isUntouchedDefault(restored)) {
                val fresh = getDefaultButtons()
                _buttons.value = fresh
                save(context, fresh)
                return
            }
            _buttons.value = restored
            // Salin ke penyimpanan internal tanpa membuat cadangan baru.
            try { file.writeText(gson.toJson(restored)) } catch (_: Exception) {}
            return
        }"""
new_backup = """        val restored = readBackup()
        if (restored != null) {
            if (isUntouchedDefault(restored)) {
                val fresh = getDefaultButtons()
                _buttons.value = fresh
                save(context, fresh)
                return
            }
            val cleaned = withoutMenuButton(restored)
            _buttons.value = cleaned
            // Salin ke penyimpanan internal tanpa membuat cadangan baru.
            try { file.writeText(gson.toJson(cleaned)) } catch (_: Exception) {}
            return
        }"""
layout = once(layout, old_backup, new_backup, "migrate MENU out of restored control backups")

layout = once(
    layout,
    """    private fun isUntouchedDefault(list: List<CustomControlButton>): Boolean =
        list == legacyDefaultButtons() || list == previousDefaultButtons()""",
    """    private fun isUntouchedDefault(list: List<CustomControlButton>): Boolean =
        withoutMenuButton(list) == withoutMenuButton(legacyDefaultButtons()) ||
            withoutMenuButton(list) == withoutMenuButton(previousDefaultButtons())""",
    "recognize old default layouts after the menu item is removed"
)

layout = once(
    layout,
    """    private fun withSystemButtons(imported: List<CustomControlButton>): List<CustomControlButton> {
        fun actionOf(b: CustomControlButton) = if (b.systemAction == "CLOSE") "MENU" else b.systemAction

        val result = ArrayList<CustomControlButton>(imported)""",
    """    private fun withSystemButtons(imported: List<CustomControlButton>): List<CustomControlButton> {
        fun actionOf(b: CustomControlButton) = if (b.systemAction == "CLOSE") "MENU" else b.systemAction

        val result = ArrayList<CustomControlButton>(withoutMenuButton(imported))""",
    "strip menu controls from imported layouts"
)
layout = once(
    layout,
    "if (!d.isSystem || actionOf(d) in present) continue",
    'if (!d.isSystem || d.systemAction == "MENU" || d.systemAction == "CLOSE" || actionOf(d) in present) continue',
    "do not auto-add MENU/CLOSE to imported layouts"
)
layout = once(
    layout,
    """    fun saveButtons(context: Context, newButtons: List<CustomControlButton>) {
        _buttons.value = newButtons
        save(context, newButtons)
    }""",
    """    fun saveButtons(context: Context, newButtons: List<CustomControlButton>) {
        val cleaned = withoutMenuButton(newButtons)
        _buttons.value = cleaned
        save(context, cleaned)
    }""",
    "prevent the editor from saving the menu button"
)
layout = once(
    layout,
    """    private fun save(context: Context, list: List<CustomControlButton>) {
        val presetId = instancePresetId""",
    """    private fun save(context: Context, list: List<CustomControlButton>) {
        val cleaned = withoutMenuButton(list)
        val presetId = instancePresetId""",
    "sanitize global and per-instance layout saves"
)
layout = once(layout, "ControlLayoutIO.toJson(list)", "ControlLayoutIO.toJson(cleaned)", "save sanitized instance presets")
layout = once(layout, "val json = gson.toJson(list)", "val json = gson.toJson(cleaned)", "save sanitized global layouts")
layout = once(layout, "if (list.isNotEmpty()) backupAsync(json)", "if (cleaned.isNotEmpty()) backupAsync(json)", "back up only sanitized layouts")

old_default_menu = """            CustomControlButton(
                id = "sys_close", name = "MENU",
                xPercent = 96f, yPercent = 9f, widthDp = 32, heightDp = 32,
                opacity = 0.9f, cornerRadiusDp = 16,
                isSystem = true, systemAction = "MENU"
            ),
"""
layout = once(layout, old_default_menu, "", "remove MENU from the default control layout")
write(layout_rel, layout)

# F. Complete the Russian phrase dictionary for the native dashboard.
ru_ui = ROOT / "BL-CLIENT-ANDROID/assets/bl_ru_ui.tsv"
menu_translations = [
    ("Home", "Главная"),
    ("Display", "Экран"),
    ("Controls", "Управление"),
    ("Gyroscope", "Гироскоп"),
    ("Recording", "Запись"),
    ("BOUNTY CLIENT", "BOUNTY CLIENT"),
    ("Quick actions", "Быстрые действия"),
    ("Keyboard", "Клавиатура"),
    ("Open the on-screen keyboard", "Открыть экранную клавиатуру"),
    ("Touch controls", "Экранные кнопки"),
    ("Show or hide on-screen controls", "Показать или скрыть экранные кнопки"),
    ("Control editor", "Редактор управления"),
    ("Change the position and size of controls", "Изменить расположение и размер кнопок управления"),
    ("Game log", "Журнал игры"),
    ("Open Minecraft logs and FPS details", "Открыть журнал Minecraft и данные FPS"),
    ("Quick keys", "Быстрые клавиши")
]
merge_tsv(ru_ui, menu_translations)

# The translation stage before this one copies these catalogs; copy the updated dictionaries again.
ru_target = APP / "src/main/assets/lang/ru/bl-client.tsv"
ru_target.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(ru_ui, ru_target)

# G. Assertions to catch duplicate menus, layout regressions, missing translations and wrong branding.
for required in (
    "BLClientMenuButton(",
    "R.drawable.bl_client_icon",
    'text = "BOUNTY CLIENT"',
    'MenuSubheader("Quick actions")',
    'label = "Touch controls"',
    'description = "Show or hide on-screen controls"',
    'val hasPill = false',
    'withoutMenuButton(newButtons)',
    'private fun withoutMenuButton',
    'Home\tГлавная',
    'Quick actions\tБыстрые действия'
):
    joined = "\n".join((game, menu, control, layout, ru_ui.read_text(encoding="utf-8"), button_file))
    if required not in joined:
        raise SystemExit("1.0.12 integration assertion failed: " + required)
if "BLClientBMenu(" in game or "BLClientBMenuHotkey" in game:
    raise SystemExit("The parallel legacy B-Menu is still connected to GameActivity.")
default_start = layout.find("fun getDefaultButtons()")
legacy_start = layout.find("private fun isUntouchedDefault", default_start)
if default_start < 0 or legacy_start < 0:
    raise SystemExit("Could not verify the new default control layout.")
default_layout = layout[default_start:legacy_start]
if 'systemAction = "MENU"' in default_layout or 'systemAction = "CLOSE"' in default_layout:
    raise SystemExit("The default control layout still creates a MENU item.")
if 'android:icon="@mipmap/bl_client_launcher_icon"' not in read("src/main/AndroidManifest.xml"):
    raise SystemExit("The Android application icon is not the generated BL-Client app icon.")

print("BOUNTY CLIENT 1.0.12: one native BL dashboard, quick-action tiles, fixed BL icon button, no MENU control in layouts.")
