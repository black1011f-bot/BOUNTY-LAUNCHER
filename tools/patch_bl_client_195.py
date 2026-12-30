#!/usr/bin/env python3
"""BOUNTY Launcher 1.2.01: Home-matched white Liquid Glass Crosshair screen and route."""

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher"
UI = JAVA / "ui/screens"


def require(path: Path) -> str:
    if not path.is_file():
        raise SystemExit("Required Crosshair source is missing: " + str(path))
    return path.read_text(encoding="utf-8")


def replace_once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count == 0 and new in source:
        return source
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one anchor, found {count}")
    return source.replace(old, new, 1)


def add_import(source: str, name: str) -> str:
    line = "import " + name
    if line in source:
        return source
    first = source.find("\n")
    if first < 0:
        raise SystemExit("Package declaration is missing while adding " + line)
    return source[:first + 1] + "\n" + line + "\n" + source[first + 1:]


# 1. Rebuild the screen against the exact shared backdrop-sampling material used by Home.
source_path = ROOT / "BL-CLIENT-ANDROID/BLCrosshairSettingsScreen.kt"
screen_path = UI / "BLCrosshairSettingsScreen.kt"
screen = require(source_path)
if "fun BLCrosshairSettingsScreen(" not in screen:
    raise SystemExit("Crosshair settings composable is missing.")

screen = screen.replace(
    ".fillMaxSize().background(Color.Black).verticalScroll(rememberScrollState())",
    ".fillMaxSize().verticalScroll(rememberScrollState())"
)
panel_old = ".clip(panel).background(Color(0xFF15171B)).padding(14.dp)"
if screen.count(panel_old) != 4:
    raise SystemExit(f"Expected four Crosshair glass panels, found {screen.count(panel_old)}.")
screen = screen.replace(panel_old, ".blHomeGlass(panel).padding(14.dp)")

# Header and navigation button.
screen = replace_once(
    screen,
    """.clip(RoundedCornerShape(12.dp)).background(Color.White)
                    .clickable(onClick = onNavigateBack).padding(horizontal = 16.dp, vertical = 9.dp)""",
    """.blHomeGlass(RoundedCornerShape(12.dp))
                    .clickable(onClick = onNavigateBack).padding(horizontal = 16.dp, vertical = 9.dp)""",
    "Crosshair back button Home glass"
)
screen = replace_once(
    screen,
    'Text("Назад", color = Color.Black, fontWeight = FontWeight.Bold, fontSize = 12.sp)',
    'Text("Назад", color = Color.White, fontWeight = FontWeight.Bold, fontSize = 12.sp)',
    "Crosshair back button text"
)
screen = screen.replace(
    'Text("Настройка прицела поверх игрового мира.", color = Color.White.copy(alpha = 0.62f), fontSize = 12.sp)',
    'Text("Настройка прицела поверх игрового мира.", color = Color.White.copy(alpha = 0.76f), fontSize = 12.sp)'
)

# Replace the opaque selected/unselected type and color chips with the Home glass surface.
chip_old = """Modifier.clip(RoundedCornerShape(10.dp))
                            .background(if (active) Color.White else Color.Black.copy(alpha = 0.35f))
                            .border(1.dp, Color.White.copy(alpha = if (active) 1f else 0.25f), RoundedCornerShape(10.dp))
                            .clickable { update(cfg.copy(shape = id)) }
                            .padding(horizontal = 12.dp, vertical = 9.dp)"""
chip_new = """Modifier.blHomeGlass(RoundedCornerShape(10.dp), selected = active)
                            .clickable { update(cfg.copy(shape = id)) }
                            .padding(horizontal = 12.dp, vertical = 9.dp)"""
screen = replace_once(screen, chip_old, chip_new, "Crosshair shape selector glass")
screen = replace_once(
    screen,
    'Text(label, color = if (active) Color.Black else Color.White, fontSize = 12.sp, fontWeight = FontWeight.SemiBold)',
    'Text(label, color = Color.White, fontSize = 12.sp, fontWeight = FontWeight.SemiBold)',
    "Crosshair shape selector label"
)

color_chip_old = """Modifier.clip(RoundedCornerShape(10.dp))
                            .background(if (active) Color.White else Color.Black.copy(alpha = 0.35f))
                            .border(1.dp, Color.White.copy(alpha = 0.25f), RoundedCornerShape(10.dp))
                            .clickable { update(cfg.copy(colorId = id)) }
                            .padding(horizontal = 12.dp, vertical = 9.dp)"""
color_chip_new = """Modifier.blHomeGlass(RoundedCornerShape(10.dp), selected = active)
                            .clickable { update(cfg.copy(colorId = id)) }
                            .padding(horizontal = 12.dp, vertical = 9.dp)"""
screen = replace_once(screen, color_chip_old, color_chip_new, "Crosshair color selector glass")
screen = replace_once(
    screen,
    'Text(label, color = if (active) Color.Black else Color.White, fontSize = 12.sp)',
    'Text(label, color = Color.White, fontSize = 12.sp)',
    "Crosshair color selector label"
)

# Switch and sliders use neutral white tracks/thumbs rather than the Material default accent.
screen = replace_once(
    screen,
    "Switch(checked = cfg.enabled, onCheckedChange = { update(cfg.copy(enabled = it)) })",
    """Switch(
                    checked = cfg.enabled,
                    onCheckedChange = { update(cfg.copy(enabled = it)) },
                    colors = SwitchDefaults.colors(
                        checkedThumbColor = Color.White,
                        checkedTrackColor = Color.White.copy(alpha = 0.44f),
                        checkedBorderColor = Color.White.copy(alpha = 0.72f),
                        uncheckedThumbColor = Color.White.copy(alpha = 0.90f),
                        uncheckedTrackColor = Color.White.copy(alpha = 0.14f),
                        uncheckedBorderColor = Color.White.copy(alpha = 0.34f)
                    )
                )""",
    "Crosshair white glass switch"
)
slider_colors = "SliderDefaults.colors(thumbColor = Color.White, activeTrackColor = Color.White.copy(alpha = 0.90f), inactiveTrackColor = Color.White.copy(alpha = 0.24f))"
for old, new, label in (
    ("Slider(value = cfg.sizeDp,", f"Slider(colors = {slider_colors}, value = cfg.sizeDp,", "Crosshair size slider"),
    ("Slider(value = cfg.thicknessDp,", f"Slider(colors = {slider_colors}, value = cfg.thicknessDp,", "Crosshair thickness slider"),
    ("Slider(value = cfg.gapDp,", f"Slider(colors = {slider_colors}, value = cfg.gapDp,", "Crosshair gap slider"),
    ("Slider(value = cfg.opacity,", f"Slider(colors = {slider_colors}, value = cfg.opacity,", "Crosshair opacity slider"),
):
    screen = replace_once(screen, old, new, label)

# Text entry and symbol chips receive the same white-glass palette.
screen = replace_once(
    screen,
    """                    modifier = Modifier.fillMaxWidth(),
                    label = { Text("Буква или символ") },
                    singleLine = true,
                    placeholder = { Text("Например: +, ×, A, ✦") }
                )""",
    """                    modifier = Modifier.fillMaxWidth(),
                    label = { Text("Буква или символ", color = Color.White.copy(alpha = 0.76f)) },
                    singleLine = true,
                    placeholder = { Text("Например: +, ×, A, ✦", color = Color.White.copy(alpha = 0.55f)) },
                    shape = RoundedCornerShape(12.dp),
                    colors = OutlinedTextFieldDefaults.colors(
                        focusedTextColor = Color.White,
                        unfocusedTextColor = Color.White,
                        focusedBorderColor = Color.White.copy(alpha = 0.68f),
                        unfocusedBorderColor = Color.White.copy(alpha = 0.30f),
                        focusedLabelColor = Color.White,
                        unfocusedLabelColor = Color.White.copy(alpha = 0.70f),
                        cursorColor = Color.White,
                        focusedContainerColor = Color.Transparent,
                        unfocusedContainerColor = Color.Transparent
                    )
                )""",
    "Crosshair symbol field glass palette"
)
screen = replace_once(
    screen,
    """                        FilterChip(
                            selected = cfg.symbol == glyph,
                            onClick = { update(cfg.copy(symbol = glyph)) },
                            label = { Text(glyph) }
                        )""",
    """                        FilterChip(
                            selected = cfg.symbol == glyph,
                            onClick = { update(cfg.copy(symbol = glyph)) },
                            label = { Text(glyph, color = Color.White) },
                            colors = FilterChipDefaults.filterChipColors(
                                containerColor = Color.White.copy(alpha = 0.07f),
                                labelColor = Color.White,
                                selectedContainerColor = Color.White.copy(alpha = 0.18f),
                                selectedLabelColor = Color.White
                            )
                        )""",
    "Crosshair symbol presets white glass colors"
)

# Custom PNG actions are explicit glass controls, not opaque Material buttons.
action_helper = """@Composable
private fun CrosshairGlassActionButton(
    text: String,
    onClick: () -> Unit,
    modifier: Modifier = Modifier
) {
    Box(
        modifier = modifier
            .heightIn(min = 38.dp)
            .blHomeGlass(RoundedCornerShape(12.dp))
            .clickable(onClick = onClick)
            .padding(horizontal = 14.dp, vertical = 9.dp),
        contentAlignment = Alignment.Center
    ) {
        Text(text, color = Color.White, fontWeight = FontWeight.SemiBold, fontSize = 12.sp)
    }
}

"""
if "private fun CrosshairGlassActionButton(" not in screen:
    screen = replace_once(
        screen,
        "@Composable\nfun BLCrosshairSettingsScreen(",
        action_helper + "@Composable\nfun BLCrosshairSettingsScreen(",
        "insert Crosshair glass action control"
    )
screen = replace_once(
    screen,
    'Button(onClick = { imagePicker.launch("image/png") }) { Text("Загрузить PNG") }',
    'CrosshairGlassActionButton("Загрузить PNG", onClick = { imagePicker.launch("image/png") })',
    "Crosshair PNG picker glass button"
)
screen = replace_once(
    screen,
    """OutlinedButton(onClick = {
                            scope.launch {
                                withContext(Dispatchers.IO) { File(cfg.imagePath).delete() }
                                update(cfg.copy(shape = "cross", imagePath = ""))
                                status = "PNG удалён."
                            }
                        }) { Text("Удалить") }""",
    """CrosshairGlassActionButton(
                            "Удалить",
                            onClick = {
                                scope.launch {
                                    withContext(Dispatchers.IO) { File(cfg.imagePath).delete() }
                                    update(cfg.copy(shape = "cross", imagePath = ""))
                                    status = "PNG удалён."
                                }
                            }
                        )""",
    "Crosshair PNG remove glass button"
)

# The preview is itself a glass pane; keep it translucent so the custom reticle remains visible.
screen = replace_once(
    screen,
    """.background(Color(0xFF3B414A)).border(1.dp, Color.White.copy(alpha = 0.15f), RoundedCornerShape(12.dp))""",
    """.blHomeGlass(RoundedCornerShape(12.dp))""",
    "Crosshair live preview glass"
)
screen = screen.replace(
    'if (status.isNotBlank()) Text(status, color = Color.White.copy(alpha = 0.7f), fontSize = 11.sp)',
    'if (status.isNotBlank()) Text(status, color = Color.White.copy(alpha = 0.78f), fontSize = 11.sp)'
)

for token in (
    "fun BLCrosshairSettingsScreen(",
    ".fillMaxSize().verticalScroll(rememberScrollState())",
    ".blHomeGlass(panel)",
    ".blHomeGlass(RoundedCornerShape(10.dp), selected = active)",
    "SwitchDefaults.colors(",
    "SliderDefaults.colors(",
    "OutlinedTextFieldDefaults.colors(",
    "CrosshairGlassActionButton(",
    "BLCrosshairPrefs.save(context, next)",
    "BLCrosshairOverlay(config = cfg.copy(enabled = true), visible = true)",
):
    if token not in screen:
        raise SystemExit("Crosshair glass / preference validation failed: " + token)
for forbidden in ("background(Color.Black)", "background(Color(0xFF15171B))", "background(Color(0xFF3B414A))"):
    if forbidden in screen:
        raise SystemExit("Opaque legacy Crosshair surface remains: " + forbidden)
screen_path.parent.mkdir(parents=True, exist_ok=True)
screen_path.write_text(screen, encoding="utf-8")


# 2. Add a clear entry point in Settings > Controls > Keyboard & mouse.
settings_path = UI / "SettingsScreen.kt"
settings = require(settings_path)
# SettingsScreen has been migrated several times; add the optional callback
# by parsing the current function signature instead of matching a legacy parameter list.
signature_start = settings.find("fun SettingsScreen(")
signature_end = settings.find(") {", signature_start) if signature_start >= 0 else -1
if signature_start < 0 or signature_end < 0:
    raise SystemExit("Cannot locate the current SettingsScreen function signature.")
signature = settings[signature_start:signature_end]
if "onOpenCrosshair:" not in signature:
    modifier_match = re.search(r"(?m)^[ \t]*modifier:\s*Modifier\s*=\s*Modifier\s*,?\s*$", signature)
    if modifier_match:
        insert_at = signature_start + modifier_match.start()
        indent = re.match(r"[ \t]*", modifier_match.group(0)).group(0)
        settings = (
            settings[:insert_at]
            + indent + "onOpenCrosshair: () -> Unit = {},\n"
            + settings[insert_at:]
        )
    else:
        # If this source variant has no modifier parameter, append before the function close.
        before_close = settings[signature_start:signature_end].rstrip()
        if before_close.endswith("("):
            separator = ""
        elif before_close.endswith(","):
            separator = "\n"
        else:
            separator = ",\n"
        settings = (
            settings[:signature_end]
            + separator + "    onOpenCrosshair: () -> Unit = {}\n"
            + settings[signature_end:]
        )

crosshair_entry = """                            SettingsGroup("Прицел") {
                                SettingActionRow(
                                    title = "Настроить прицел",
                                    desc = "Тип, размер, толщина, зазор, цвет, прозрачность и собственный PNG поверх Minecraft.",
                                    actionLabel = "Открыть",
                                    onClick = onOpenCrosshair
                                )
                            }

"""
if "onClick = onOpenCrosshair" not in settings:
    page_match = re.search(
        r"SettingsPage\((?:(?!SettingsPage\().)*?section\s*==\s*1\s*&&\s*controlTab\s*==\s*1(?:(?!SettingsPage\().)*?\)\s*\{",
        settings,
        re.S
    )
    if page_match is None:
        raise SystemExit("Cannot locate the Keyboard & mouse SettingsPage by its controlTab route.")
    settings = settings[:page_match.end()] + "\n" + crosshair_entry + settings[page_match.end():]

settings_path.write_text(settings, encoding="utf-8")


# 3. Wire the real Dashboard route and keep the shared user wallpaper blur active on this screen.
dashboard_path = UI / "DashboardScreen.kt"
dashboard = require(dashboard_path)
liquid_match = re.search(r'(?m)^[ \t]*val liquid = .*$', dashboard)
if liquid_match is None:
    raise SystemExit("Dashboard shared Liquid Glass condition is missing.")
liquid_line = liquid_match.group(0)
if 'currentTab == "crosshair"' not in liquid_line:
    if 'currentTab == "accounts"' in liquid_line:
        liquid_line = liquid_line.replace(
            'currentTab == "accounts" ||',
            'currentTab == "accounts" || currentTab == "crosshair" ||',
            1
        )
    elif 'currentTab == "mods"' in liquid_line:
        liquid_line = liquid_line.replace(
            'currentTab == "mods" ||',
            'currentTab == "mods" || currentTab == "crosshair" ||',
            1
        )
    elif 'currentTab == "versions" ||' in liquid_line:
        liquid_line = liquid_line.replace(
            'currentTab == "versions" ||',
            'currentTab == "versions" || currentTab == "crosshair" ||',
            1
        )
    else:
        raise SystemExit("Cannot safely enable Crosshair in the shared wallpaper blur condition.")
    dashboard = dashboard[:liquid_match.start()] + liquid_line + dashboard[liquid_match.end():]

dashboard = replace_once(
    dashboard,
    """        currentTab = when (currentTab) {
            "gui_editor" -> "settings"
            "mods" -> modsBackTab
            else -> "home"
        }""",
    """        currentTab = when (currentTab) {
            "gui_editor" -> "settings"
            "crosshair" -> "settings"
            "mods" -> modsBackTab
            else -> "home"
        }""",
    "Crosshair system Back returns to Settings"
)

dashboard = replace_once(
    dashboard,
    """                            "accounts" -> AccountsScreen(
                                onNavigateBack = { currentTab = "home" },
                                onOpenMods = openMods,
                                onOpenSettings = { currentTab = "settings" },
                                modifier = Modifier.fillMaxSize()
                            )
                            else -> SettingsScreen(""",
    """                            "accounts" -> AccountsScreen(
                                onNavigateBack = { currentTab = "home" },
                                onOpenMods = openMods,
                                onOpenSettings = { currentTab = "settings" },
                                modifier = Modifier.fillMaxSize()
                            )
                            "crosshair" -> BLCrosshairSettingsScreen(
                                onNavigateBack = { currentTab = "settings" },
                                modifier = Modifier.fillMaxSize()
                            )
                            else -> SettingsScreen(""",
    "Dashboard Crosshair screen route"
)

dashboard = replace_once(
    dashboard,
    '                                onOpenGuiEditor = { currentTab = "gui_editor" },',
    '                                onOpenGuiEditor = { currentTab = "gui_editor" },\n                                onOpenCrosshair = { currentTab = "crosshair" },',
    "Dashboard Settings opens Crosshair"
)

for token in (
    'currentTab == "crosshair"',
    '"crosshair" -> "settings"',
    '"crosshair" -> BLCrosshairSettingsScreen(',
    'onOpenCrosshair = { currentTab = "crosshair" }',
    'LocalGlassBackdrop provides (if (liquid) blurBackdrop else null)',
):
    if token not in dashboard:
        raise SystemExit("Dashboard Crosshair route validation failed: " + token)
dashboard_path.write_text(dashboard, encoding="utf-8")


# 4. Preserve and verify the actual in-game reticle implementation and saved settings.
game = require(JAVA / "GameActivity.kt")
prefs = require(JAVA / "core/settings/BLCrosshairPrefs.kt")
overlay = require(JAVA / "ui/components/BLCrosshairOverlay.kt")
for token in ("BLCrosshairOverlay(", "BLCrosshairPrefs.load"):
    if token not in game:
        raise SystemExit("Live Minecraft Crosshair integration is missing: " + token)
for token in ("data class BLCrosshairConfig", "fun load(", "fun save(", "imagePath", "symbol"):
    if token not in prefs:
        raise SystemExit("Crosshair saved settings are incomplete: " + token)
for token in ('"image" ->', '"symbol" ->', "drawLine(", "config.opacity"):
    if token not in overlay:
        raise SystemExit("Crosshair runtime renderer is incomplete: " + token)
if '"crosshair" -> BLCrosshairSettingsScreen(' not in dashboard:
    raise SystemExit("Crosshair Dashboard route is missing.")

print(
    "BOUNTY Launcher 1.2.01: Crosshair settings now use Home's transparent white Liquid Glass "
    "for all panels, selector chips, buttons, preview and text controls. Switches, sliders and "
    "symbol input use neutral glass colors. Added Settings > Controls > Keyboard & mouse entry, "
    "Dashboard route, wallpaper blur and Back navigation. Existing PNG picker, saved preferences "
    "and live Minecraft overlay are preserved. No APK built."
)
