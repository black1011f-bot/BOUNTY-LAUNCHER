#!/usr/bin/env python3
"""BL-Client 1.0.34: Dark Glass controls, skinnable BL menu and live CPU monitor."""
from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = "src/main/java/com/israadev/nuxlauncher"


def read(rel: str) -> str:
    path = APP / rel
    if not path.is_file():
        raise SystemExit("Required BL-Client source is missing: " + rel)
    return path.read_text(encoding="utf-8")


def write(rel: str, value: str) -> None:
    path = APP / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value, encoding="utf-8")


def once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count == 0 and new in source:
        return source
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one anchor, found {count}")
    return source.replace(old, new, 1)


def ensure_import(source: str, value: str) -> str:
    line = "import " + value
    if line in source:
        return source
    package_end = source.find("\n")
    if package_end < 0:
        raise SystemExit("Kotlin package declaration is missing while adding " + value)
    return source[:package_end + 1] + "\n" + line + source[package_end + 1:]


def merge_tsv(path: Path, entries: list[tuple[str, str]]) -> None:
    if not path.is_file():
        raise SystemExit("Required localization catalog is missing: " + str(path.relative_to(ROOT)))
    lines = path.read_text(encoding="utf-8").splitlines()
    for key, value in entries:
        replacement = key + "\t" + value
        found = False
        for i, line in enumerate(lines):
            if line.partition("\t")[0] == key:
                lines[i] = replacement
                found = True
        if not found:
            lines.append(replacement)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


# 0. Strict version guard and copy the new native Compose sources.
version_file = ROOT / "BL_CLIENT_VERSION"
version = version_file.read_text(encoding="utf-8").strip()
if version not in {"1.0.33", "1.0.34"}:
    raise SystemExit("Expected BL_CLIENT_VERSION 1.0.33 or 1.0.34, found " + repr(version))
version_file.write_text("1.0.34\n", encoding="utf-8")

for source_rel, target_rel in (
    ("BL-CLIENT-ANDROID/BLCpuMonitorOverlay.kt", JAVA + "/ui/control/BLCpuMonitorOverlay.kt"),
    ("BL-CLIENT-ANDROID/BLMenuAppearance.kt", JAVA + "/ui/dialogs/BLMenuAppearance.kt"),
):
    source = ROOT / source_rel
    if not source.is_file():
        raise SystemExit("New Dark Glass source is missing: " + source_rel)
    target = APP / target_rel
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)

# 1. Replace the old FPS/RAM-only pill with the live CPU performance panel.
overlay_rel = JAVA + "/ui/control/ControlOverlay.kt"
overlay = read(overlay_rel)
old_call = "FpsText(btn, place, fpsMode == FpsMode.PINNED, fps, perfText, perfWarn, onFpsClick)"
new_call = """BLCpuMonitorOverlay(
                                    fps = fps(),
                                    modifier = place,
                                    onOpenMenu = onFpsClick
                                )"""
overlay = once(overlay, old_call, new_call, "replace the old FPS-only HUD")
overlay = once(overlay, "val hasPill = buttons.any { it.isMenuPill() }",
               "val hasPill = false", "move menu access into the CPU panel")
old_menu_branch = """                    "MENU", "CLOSE" -> PlacedAt(buttonsAsWindows, left, top) { place ->
                        MenuPillButton(
                            btn = btn,
                            modifier = place,
                            uiHidden = !controlsVisible,
                            onMenu = onOpenMenu,
                            onToggleUi = onToggleControls
                        )
                    }"""
overlay = once(overlay, old_menu_branch, '                    "MENU", "CLOSE" -> Unit',
               "remove the old movable BL menu pill renderer")
overlay = once(overlay, "private const val FPS_HUD_MIN_WIDTH_DP = 156",
               "private const val FPS_HUD_MIN_WIDTH_DP = 232", "expand performance HUD placement width")
overlay = once(overlay, "private const val FPS_HUD_MIN_HEIGHT_DP = 26",
               "private const val FPS_HUD_MIN_HEIGHT_DP = 50", "expand performance HUD placement height")
if "BLCpuMonitorOverlay(" not in overlay:
    raise SystemExit("The live CPU monitor is not connected to the control overlay.")
write(overlay_rel, overlay)

# 2. Make the actual gameplay button renderer monochrome Dark Glass.
skin_rel = JAVA + "/ui/control/ControlSkin.kt"
skin = read(skin_rel)
skin = once(skin, "val Ink = Color(0xFF111111)", "val Ink = Color(0xFF090B0E)", "control ink")
skin = skin.replace("val Yellow = Color(0xFFFFD60A)", "val Yellow = Color.White")
if "val Yellow = Color.White" not in skin:
    raise SystemExit("Could not normalize the existing control accent to Dark Glass white.")
soft_lines = [line for line in skin.splitlines() if line.strip().startswith("val YellowSoft =")]
if len(soft_lines) != 1:
    raise SystemExit("Could not locate the existing control highlight to normalize it.")
skin = skin.replace(soft_lines[0], "    val YellowSoft = Color(0xFFD8DEE7)", 1)
write(skin_rel, skin)

# 3. Enlarge the persisted FPS anchor; the same id/system action keeps old layouts compatible.
layout_rel = JAVA + "/core/controls/ControlLayoutManager.kt"
layout = read(layout_rel)
layout = once(
    layout,
    'id = "sys_fps", name = "FPS",\n                xPercent = 11f, yPercent = 9f, widthDp = 84, heightDp = 26,',
    'id = "sys_fps", name = "CPU",\n                xPercent = 11f, yPercent = 9f, widthDp = 232, heightDp = 50,',
    "default CPU monitor anchor"
)
# Remove the old draggable MENU/BL pill from default and user-saved touch layouts.
helper_start = layout.find("    private fun withoutMenuButton(")
if helper_start < 0:
    raise SystemExit("The saved-control MENU migration helper is missing.")
helper_end_match = re.search(r"(?m)^    }\s*$", layout[helper_start:])
if helper_end_match is None:
    raise SystemExit("Could not isolate the saved-control MENU helper.")
helper_end = helper_start + helper_end_match.end()
filter_helper = """    private fun withoutMenuButton(list: List<CustomControlButton>): List<CustomControlButton> =
        list.filterNot { it.isSystem && (it.systemAction == "MENU" || it.systemAction == "CLOSE") }"""
layout = layout[:helper_start] + filter_helper + layout[helper_end:]
default_start = layout.find("fun getDefaultButtons(): List<CustomControlButton>")
default_end = layout.find("private fun isUntouchedDefault", default_start)
if default_start < 0 or default_end < 0:
    raise SystemExit("Could not isolate default controls to remove the standalone menu pill.")
default_block = layout[default_start:default_end]
default_block, removed_menu = re.subn(
    r'\n\s*CustomControlButton\(\s*id\s*=\s*"sys_close",\s*name\s*=\s*"MENU",'
    r'[\s\S]*?systemAction\s*=\s*"MENU"\s*\)\s*,?',
    '',
    default_block,
    count=1
)
if removed_menu != 1:
    raise SystemExit("Could not remove the old default BL menu pill from the touch layout.")
layout = layout[:default_start] + default_block + layout[default_end:]
write(layout_rel, layout)

# 4. Remove the separate floating BL-logo button completely. The menu is opened from the CPU panel.
game_rel = JAVA + "/GameActivity.kt"
game = read(game_rel)
logo_block = """        if (controlsAllowed && !ghostControls && !showInGameSettingsDialog) {
            Box(modifier = Modifier.fillMaxSize()) {
                BLClientMenuButton(
                    modifier = Modifier.align(Alignment.TopEnd).padding(top = 12.dp, end = 12.dp),
                    onClick = { showInGameSettingsDialog = true }
                )
            }
        }

"""
if logo_block in game:
    game = game.replace(logo_block, "", 1)
if "BLClientMenuButton" in game:
    raise SystemExit("A standalone BL logo button reference remains in GameActivity.")
write(game_rel, game)
legacy_button = APP / JAVA / "BLClientMenuButton.kt"
if legacy_button.exists():
    legacy_button.unlink()

# 5. Persist three BL-menu skins and make the palette entirely black/white/silver.
parts_rel = JAVA + "/ui/dialogs/GameMenuParts.kt"
parts = read(parts_rel)
parts = ensure_import(parts, "androidx.compose.runtime.LaunchedEffect")
parts = ensure_import(parts, "androidx.compose.ui.platform.LocalContext")
start = parts.find("@Stable\ninternal class MenuPalette(")
end = parts.find("\nprivate val GroupShape", start)
if start < 0 or end < 0:
    raise SystemExit("Could not locate the BL-menu palette implementation.")
new_palette = """@Stable
internal class MenuPalette(skinId: String) {
    private val obsidian = skinId == "obsidian"
    private val frost = skinId == "frost"

    val surface: Color = when {
        obsidian -> Color(0xFF050607)
        frost -> Color(0xFF151A20)
        else -> Color(0xFF0B0D10)
    }
    val container: Color = when {
        obsidian -> Color(0xFF0D1014)
        frost -> Color(0xFF252C35)
        else -> Color(0xFF15191F)
    }
    val containerHigh: Color = when {
        obsidian -> Color(0xFF171B20)
        frost -> Color(0xFF343D48)
        else -> Color(0xFF20252D)
    }
    val onSurface: Color = Color(0xFFF4F6F8)
    val onSurfaceVariant: Color = Color(0xFFB8C0CA)
    val outline: Color = Color(0x55FFFFFF)
    val outlineVariant: Color = Color(0x24FFFFFF)
    val primary: Color = Color.White
    val onPrimary: Color = Color(0xFF090B0E)
    val primaryContainer: Color = when {
        obsidian -> Color(0xFF30363E)
        frost -> Color(0xFF4A5562)
        else -> Color(0xFF39414B)
    }
    val onPrimaryContainer: Color = Color.White
    val accentSoft: Color = Color(0xFFD8DEE7)
    val errorContainer: Color = Color(0xFF30343A)
    val onErrorContainer: Color = Color(0xFFE7EAF0)
}

@Composable
internal fun rememberMenuPalette(): MenuPalette {
    val context = LocalContext.current
    LaunchedEffect(context) { BLMenuAppearance.load(context) }
    val selected = BLMenuAppearance.selectedId
    return remember(selected) { MenuPalette(selected) }
}

/** Выбор внешнего оформления BL-menu. Выбранный вариант сохраняется между запусками игры. */
@Composable
internal fun MenuSkinOption(id: String, title: String, description: String) {
    val context = LocalContext.current
    val palette = rememberMenuPalette()
    val selected = BLMenuAppearance.selectedId == id
    Column(
        modifier = Modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(12.dp))
            .background(if (selected) palette.containerHigh else palette.container)
            .border(1.dp, if (selected) Color.White.copy(alpha = 0.52f) else palette.outlineVariant, RoundedCornerShape(12.dp))
            .amberTap { BLMenuAppearance.select(context, id) }
            .padding(horizontal = 11.dp, vertical = 10.dp),
        verticalArrangement = Arrangement.spacedBy(4.dp)
    ) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text(title, color = Color.White, fontSize = 12.sp, fontWeight = FontWeight.Bold,
                modifier = Modifier.weight(1f))
            if (selected) Text("ВЫБРАНО", color = Color.White, fontSize = 8.sp, fontWeight = FontWeight.Black)
        }
        Text(description, color = palette.onSurfaceVariant, fontSize = 10.sp, lineHeight = 14.sp)
        Row(horizontalArrangement = Arrangement.spacedBy(5.dp)) {
            val tones = when (id) {
                "obsidian" -> listOf(Color(0xFF050607), Color(0xFF0D1014), Color(0xFF30363E))
                "frost" -> listOf(Color(0xFF151A20), Color(0xFF252C35), Color(0xFF4A5562))
                else -> listOf(Color(0xFF0B0D10), Color(0xFF15191F), Color(0xFF39414B))
            }
            tones.forEach { tone ->
                Box(Modifier.size(width = 34.dp, height = 8.dp).clip(RoundedCornerShape(5.dp)).background(tone))
            }
        }
    }
}
"""
parts = parts[:start] + new_palette + parts[end:]
write(parts_rel, parts)

# 6. Add the persistent appearance page to the existing BL-menu. All original game actions remain intact.
menu_rel = JAVA + "/ui/dialogs/GameMenuSheet.kt"
menu = read(menu_rel)
menu = once(
    menu,
    '    RECORD("Rekam", "record")\n}',
    '    RECORD("Rekam", "record"),\n    APPEARANCE("Стиль", "eye")\n}',
    "add BL-menu appearance tab"
)
skin_page = """                            MenuPage.APPEARANCE -> {
                                MenuSubheader("Оформление BL-menu")
                                MenuGroup {
                                    MenuSkinOption(
                                        id = "dark_glass",
                                        title = "Dark Glass",
                                        description = "Основной стиль: матовые чёрные панели и серебристые контуры."
                                    )
                                    Spacer(modifier = Modifier.height(7.dp))
                                    MenuSkinOption(
                                        id = "obsidian",
                                        title = "Obsidian",
                                        description = "Более глубокий чёрный цвет и минимальные отражения."
                                    )
                                    Spacer(modifier = Modifier.height(7.dp))
                                    MenuSkinOption(
                                        id = "frost",
                                        title = "Frost",
                                        description = "Холодные графитовые панели и светлые границы."
                                    )
                                }
                                MenuHint(
                                    text = "Оформление применяется сразу и сохраняется для следующих запусков.",
                                    modifier = Modifier.padding(start = 6.dp, top = 7.dp, end = 6.dp)
                                )
                            }
"""
# Insert immediately before the current-page switch closes, just before the shared bottom spacer.
if "MenuPage.APPEARANCE ->" not in menu:
    spacer_anchor = "                        Spacer(modifier = Modifier.height(8.dp))"
    tab_marker = "                // Tab halaman di dasar panel"
    spacer_pos = menu.rfind(spacer_anchor, 0, menu.find(tab_marker))
    if spacer_pos < 0:
        raise SystemExit("Could not locate the end of the BL-menu page content.")
    switch_close = menu.rfind("\n                        }\n", 0, spacer_pos)
    if switch_close < 0:
        raise SystemExit("Could not locate the BL-menu page switch closing brace.")
    menu = menu[:switch_close] + "\n" + skin_page.rstrip() + menu[switch_close:]
write(menu_rel, menu)
write(menu_rel, menu)

# 7. Restyle the entire touch-layout editor in monochrome Dark Glass.
editor_rel = JAVA + "/ui/screens/CustomGuiEditorScreen.kt"
editor = read(editor_rel)
replacements = (
    ("Color(0xFFFFD60A)", "Color(0xFFFFFFFF)"),
    ("Color(0xFFE9E4CC)", "Color(0xFFD8DEE7)"),
    ("Color(0xFFFFE566)", "Color(0xFFD8DEE7)"),
    ("Color(0xFF111111)", "Color(0xFF090B0E)"),
    ("Color(0xCC111111)", "Color(0xE60B0E12)"),
    ("Color(0xE6111111)", "Color(0xE60B0E12)"),
    ("Color(0xFF171717)", "Color(0xFF14181E)"),
    ("Color(0xFF2E2E2E)", "Color(0xFF39414B)"),
    ("Color(0xFF262626)", "Color(0xFF252A31)"),
    ("Color(0xFF0E0E0E)", "Color(0xFF080A0D)"),
)
for old, new in replacements:
    editor = editor.replace(old, new)
editor = editor.replace(
    "guideLineColor = Color.White.copy(alpha = 0.35f)",
    "guideLineColor = Color.White.copy(alpha = 0.42f)"
)
write(editor_rel, editor)

# 8. Add exact RU/EN strings used by the new menu appearance page.
en_ui = ROOT / "BL-CLIENT-ANDROID/assets/bl_en_ui.tsv"
ru_ui = ROOT / "BL-CLIENT-ANDROID/assets/bl_ru_ui.tsv"
merge_tsv(en_ui, [
    ("Стиль", "Style"),
    ("Оформление BL-menu", "BL menu appearance"),
    ("Основной стиль: матовые чёрные панели и серебристые контуры.", "Default look: matte black panels and silver outlines."),
    ("Более глубокий чёрный цвет и минимальные отражения.", "Deeper black with minimal reflections."),
    ("Холодные графитовые панели и светлые границы.", "Cool graphite panels and bright edges."),
    ("Оформление применяется сразу и сохраняется для следующих запусков.", "The appearance applies immediately and is saved for future sessions."),
    ("ВЫБРАНО", "SELECTED"),
])
merge_tsv(ru_ui, [
    ("Style", "Стиль"),
    ("BL menu appearance", "Оформление BL-menu"),
    ("Default look: matte black panels and silver outlines.", "Основной стиль: матовые чёрные панели и серебристые контуры."),
    ("Deeper black with minimal reflections.", "Более глубокий чёрный цвет и минимальные отражения."),
    ("Cool graphite panels and bright edges.", "Холодные графитовые панели и светлые границы."),
    ("The appearance applies immediately and is saved for future sessions.", "Оформление применяется сразу и сохраняется для следующих запусков."),
    ("SELECTED", "ВЫБРАНО"),
])
shutil.copy2(en_ui, APP / "src/main/assets/bl_en_ui.tsv")
ru_target = APP / "src/main/assets/lang/ru/bl-client.tsv"
ru_target.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(ru_ui, ru_target)

# 9. Ensure the old standalone button cannot accidentally be reintroduced by this patch.
for rel in (
    JAVA + "/BLClientMenuButton.kt",
):
    path = APP / rel
    if path.exists():
        path.unlink()
if "BLClientMenuButton" in read(game_rel):
    raise SystemExit("Standalone BL icon button was not completely removed.")
if "BLCpuMonitorOverlay(" not in read(overlay_rel):
    raise SystemExit("CPU monitor integration was lost.")
if "APPEARANCE(" not in read(menu_rel) or "MenuSkinOption(" not in read(menu_rel):
    raise SystemExit("BL-menu appearance selector is incomplete.")
if "Color(0xFFFFD60A)" in read(editor_rel):
    raise SystemExit("A yellow control-editor accent remains.")
print("BL-Client 1.0.34: Dark Glass gameplay controls/editor, 3 persistent BL-menu skins, standalone BL button removed, live CPU monitor integrated.")
