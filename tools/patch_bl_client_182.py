#!/usr/bin/env python3
"""BOUNTY CLIENT 1.2.0: extend viewport-based scroll reveal to remaining vertical lists."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher"
IMPORT = "com.israadev.nuxlauncher.ui.components.blScrollReveal"


def require(path: Path) -> str:
    if not path.is_file():
        raise SystemExit(f"Required source is missing: {path}")
    return path.read_text(encoding="utf-8")


def add_import(path: Path) -> str:
    source = require(path)
    line = "import " + IMPORT
    if line not in source:
        first = source.find("\n")
        if first < 0:
            raise SystemExit(f"Invalid Kotlin source while adding {line}: {path}")
        source = source[:first + 1] + "\n" + line + "\n" + source[first + 1:]
        path.write_text(source, encoding="utf-8")
    return source


def replace_scope(
    source: str,
    start_marker: str,
    end_marker: str,
    old: str,
    new: str,
    label: str,
) -> str:
    start = source.find(start_marker)
    if start < 0:
        raise SystemExit(f"{label}: function start is missing")
    end = source.find(end_marker, start + len(start_marker)) if end_marker else -1
    if end < 0:
        end = len(source)
    scope = source[start:end]
    if new in scope:
        return source
    count = scope.count(old)
    if count == 0:
        if ".blScrollReveal()" in scope:
            return source
        # Older revisions may already have converted the card surface while
        # leaving the row itself unchanged. Attach the reveal after a standalone
        # fillMaxWidth modifier when that is structurally safe.
        marker = ".fillMaxWidth()\\n"
        marker_at = scope.find(marker)
        if marker_at >= 0:
            line_start = scope.rfind("\\n", 0, marker_at) + 1
            prefix = scope[line_start:marker_at]
            if not prefix.strip():
                indent = prefix
                insert_at = marker_at + len(marker)
                scope = scope[:insert_at] + indent + ".blScrollReveal()\\n" + scope[insert_at:]
                return source[:start] + scope + source[end:]
        print(f"Skipped optional scroll reveal for migrated layout: {label}")
        return source
    if count != 1:
        raise SystemExit(f"{label}: expected one scoped anchor, found {count}")
    return source[:start] + scope.replace(old, new, 1) + source[end:]


def wire(path: Path, start: str, end: str, old: str, new: str, label: str) -> None:
    source = add_import(path)
    source = replace_scope(source, start, end, old, new, label)
    path.write_text(source, encoding="utf-8")


# 0. Home and Versions have a long vertical page as well as nested lists.
# Reveal their hero/section/search/filter cards when they enter the viewport.
home = JAVA / "ui/screens/BLHomeScene.kt"
h = add_import(home)
h = replace_scope(
    h,
    "val heroShape =",
    "val versionsShape =",
    ".blLiquidGlass(heroShape, selected = true)\n                    .padding(horizontal = 17.dp, vertical = 16.dp)",
    ".blLiquidGlass(heroShape, selected = true)\n                    .blScrollReveal()\n                    .padding(horizontal = 17.dp, vertical = 16.dp)",
    "Home hero card",
)
h = replace_scope(
    h,
    "val versionsShape =",
    "private fun HomeInstalledVersionRow(",
    ".blLiquidGlass(versionsShape, selected = false)\n                    .padding(13.dp)",
    ".blLiquidGlass(versionsShape, selected = false)\n                    .blScrollReveal()\n                    .padding(13.dp)",
    "Home installed versions section",
)
h = replace_scope(
    h,
    "val versionsShape =",
    "private fun HomeInstalledVersionRow(",
    '.fillMaxWidth()\n                    .onGloballyPositioned { guideController?.capture("play", it.boundsInRoot()) },',
    '.fillMaxWidth()\n                    .blScrollReveal()\n                    .onGloballyPositioned { guideController?.capture("play", it.boundsInRoot()) },',
    "Home Play action row",
)
home.write_text(h, encoding="utf-8")

versions = JAVA / "ui/screens/BLVersionsScreen.kt"
v = add_import(versions)
v = replace_scope(
    v,
    "private fun BLVSelectedVersionCard(",
    "private fun BLVSearchField(",
    "modifier = Modifier.fillMaxWidth(),",
    "modifier = Modifier.fillMaxWidth().blScrollReveal(),",
    "selected version card",
)
v = replace_scope(
    v,
    "private fun BLVSearchField(",
    "private fun BLVFilterChip(",
    "modifier = Modifier.fillMaxWidth(),",
    "modifier = Modifier.fillMaxWidth().blScrollReveal(),",
    "versions search field",
)
v = replace_scope(
    v,
    'BLVSearchField(\n',
    'Row(\n                modifier = Modifier.fillMaxWidth(),\n                horizontalArrangement = Arrangement.spacedBy(7.dp)\n            ) {',
    "modifier = Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()),",
    "modifier = Modifier.fillMaxWidth().blScrollReveal().horizontalScroll(rememberScrollState()),",
    "versions category filter row",
)
v = replace_scope(
    v,
    'Row(\n                modifier = Modifier.fillMaxWidth(),\n                horizontalArrangement = Arrangement.spacedBy(7.dp)\n            ) {',
    "Row(\n                modifier = Modifier.fillMaxWidth(),\n                verticalAlignment = Alignment.CenterVertically\n            ) {",
    "modifier = Modifier.fillMaxWidth(),",
    "modifier = Modifier.fillMaxWidth().blScrollReveal(),",
    "versions installed-state filters",
)
versions.write_text(v, encoding="utf-8")

# 1. B-Menu: every row that can enter its scroll viewport gets the same reveal,
# while page transitions, click handlers, settings callbacks and scroll state stay intact.
menu = JAVA / "BLClientBMenu.kt"
b = add_import(menu)
b = replace_scope(
    b,
    "private fun BMenuSettingToggle(",
    "@Composable\nprivate fun BMenuSettingSlider(",
    ".bMenuGlassSurface(shape, selected = checked)\n            .toggleable(",
    ".bMenuGlassSurface(shape, selected = checked)\n            .blScrollReveal()\n            .toggleable(",
    "B-Menu toggle rows",
)
b = replace_scope(
    b,
    "private fun BMenuSettingSlider(",
    "@Composable\nprivate fun BMenuSectionTitle(",
    ".bMenuGlassSurface(shape)\n            .padding(horizontal = 11.dp, vertical = 8.dp)",
    ".bMenuGlassSurface(shape)\n            .blScrollReveal()\n            .padding(horizontal = 11.dp, vertical = 8.dp)",
    "B-Menu slider cards",
)
b = replace_scope(
    b,
    "private fun BMenuAction(",
    "@Composable\nprivate fun BMenuTabBar(",
    ".bMenuGlassSurface(shape, selected = active)\n            .clickable(",
    ".bMenuGlassSurface(shape, selected = active)\n            .blScrollReveal()\n            .clickable(",
    "B-Menu action cards",
)
menu.write_text(b, encoding="utf-8")

# 2. Saved control presets: each preset card reveals inside the vertical preset list.
# patch173 may already have converted this card to Liquid Glass (shadow/clip/
# gradient), so attach the reveal to the existing surface instead of requiring
# the retired Amber.Fill background anchor.
presets = JAVA / "ui/dialogs/NuxControlPresetsDialog.kt"
preset_source = add_import(presets)
preset_start = preset_source.find("private fun PresetRow(")
preset_end = preset_source.find("/** Membaca folder preset", preset_start)
if preset_start < 0:
    raise SystemExit("Control preset row function is missing.")
if preset_end < 0:
    preset_end = len(preset_source)
preset_block = preset_source[preset_start:preset_end]
if ".blScrollReveal()" not in preset_block:
    old_preset_surface = ".fillMaxWidth()\n            .background(Amber.Fill, shape)"
    glass_preset_surface = ".fillMaxWidth()\n            .shadow(16.dp, shape, clip = false)"
    if old_preset_surface in preset_block:
        preset_block = preset_block.replace(
            old_preset_surface,
            ".fillMaxWidth()\n            .blScrollReveal()\n            .background(Amber.Fill, shape)",
            1
        )
    elif glass_preset_surface in preset_block:
        preset_block = preset_block.replace(
            glass_preset_surface,
            ".fillMaxWidth()\n            .blScrollReveal()\n            .shadow(16.dp, shape, clip = false)",
            1
        )
    else:
        raise SystemExit("Cannot locate the current card surface in PresetRow.")
    preset_source = preset_source[:preset_start] + preset_block + preset_source[preset_end:]
    presets.write_text(preset_source, encoding="utf-8")


# 3. Gamepad mapping: animate each mapping row, not the scroll container or touch controls.
gamepad = JAVA / "ui/dialogs/NuxGamepadMapDialog.kt"
wire(
    gamepad,
    "private fun PadRow(",
    "private fun ",
    ".fillMaxWidth()\n            .height(48.dp)",
    ".fillMaxWidth()\n            .blScrollReveal()\n            .height(48.dp)",
    "gamepad mapping rows",
)

# 4. Per-instance settings: each grouped glass card appears as it enters the scroll view.
instance_settings = JAVA / "ui/dialogs/NuxInstanceSettingsDialog.kt"
wire(
    instance_settings,
    "internal fun SectionCard(",
    "",
    ".amberGlass(shape)\n            .padding(16.dp)",
    ".amberGlass(shape)\n            .blScrollReveal()\n            .padding(16.dp)",
    "instance setting section cards",
)

# 5. Streamer overlay manager: reveal individual overlay rows in its scrollable list.
streamer = JAVA / "ui/dialogs/StreamerManagerDialog.kt"
wire(
    streamer,
    "private fun ListPane(",
    "@Composable\nprivate fun EditPane(",
    ".fillMaxWidth()\n                                .clip(RoundedCornerShape(12.dp))",
    ".fillMaxWidth()\n                                .blScrollReveal()\n                                .clip(RoundedCornerShape(12.dp))",
    "streamer overlay rows",
)

# 6. Installed mods grid: reveal each tile as the grid scrolls vertically.
installed_mods = JAVA / "ui/dialogs/NuxInstalledModsDialog.kt"
wire(
    installed_mods,
    "private fun InstalledModTile(",
    "",
    ".fillMaxWidth()\n            .background(NuxColors.SurfaceWhite, shape)",
    ".fillMaxWidth()\n            .blScrollReveal()\n            .background(NuxColors.SurfaceWhite, shape)",
    "installed mod grid tiles",
)

# 7. Macro builder: reveal each card in both the steps pane and the side pane.
macro = JAVA / "ui/screens/MacroBuilderDialog.kt"
for start, end, old, new, label in (
    (
        "private fun MbTileCard(",
        "@Composable\nprivate fun MbSlotPill(",
        "modifier = modifier\n            .height(104.dp)",
        "modifier = modifier\n            .blScrollReveal()\n            .height(104.dp)",
        "macro action tiles",
    ),
    (
        "private fun MbStepCard(",
        "@Composable\nprivate fun MbIconButton(",
        ".fillMaxWidth()\n            .clip(shape)\n            .background(AmberUi.SurfaceRaised, shape)",
        ".fillMaxWidth()\n            .blScrollReveal()\n            .clip(shape)\n            .background(AmberUi.SurfaceRaised, shape)",
        "macro step cards",
    ),
    (
        "private fun MbRunCard(",
        "@Composable\nprivate fun MbSettingCard(",
        ".fillMaxWidth()\n            .clip(shape)\n            .then(",
        ".fillMaxWidth()\n            .blScrollReveal()\n            .clip(shape)\n            .then(",
        "macro run-mode cards",
    ),
    (
        "private fun MbExampleCard(",
        "private fun MbSlotChip(",
        ".fillMaxWidth()\n            .clip(shape)\n            .amberGlass(shape)",
        ".fillMaxWidth()\n            .blScrollReveal()\n            .clip(shape)\n            .amberGlass(shape)",
        "macro example cards",
    ),
):
    macro_source = add_import(macro)
    macro_source = replace_scope(macro_source, start, end, old, new, label)
    macro.write_text(macro_source, encoding="utf-8")

# 8. Desktop mode: animate rows in scrollable context menus and the instance chooser.
desktop = JAVA / "ui/screens/DesktopScreen.kt"
for start, end, old, new, label in (
    (
        "private fun MenuRow(",
        "@Composable\nprivate fun ",
        ".fillMaxWidth()\n            .height(MenuItemHeight)",
        ".fillMaxWidth()\n            .blScrollReveal()\n            .height(MenuItemHeight)",
        "desktop context menu entries",
    ),
    (
        "private fun StartRow(",
        "// ---------------------------------------------------------------------------------------------------------------------",
        ".fillMaxWidth()\n            .height(52.dp)",
        ".fillMaxWidth()\n            .blScrollReveal()\n            .height(52.dp)",
        "desktop instance chooser rows",
    ),
):
    desktop_source = add_import(desktop)
    desktop_source = replace_scope(desktop_source, start, end, old, new, label)
    desktop.write_text(desktop_source, encoding="utf-8")

# 9. Renderer picker inside Settings is a separate LazyColumn inside a dialog;
# the normal SettingsGroup reveal does not cover these renderer rows.
settings = JAVA / "ui/screens/SettingsScreen.kt"
wire(
    settings,
    "// Scrollable Renderer List",
    "private ",
    ".fillMaxWidth()\n                                    .clip(RoundedCornerShape(6.dp))",
    ".fillMaxWidth()\n                                    .blScrollReveal()\n                                    .clip(RoundedCornerShape(6.dp))",
    "settings renderer picker rows",
)

# Regression checks: all known vertical scrolling collection types retain their reveal.
checks = {
    "BMenu": (menu, ("BMenuSettingToggle(", "BMenuSettingSlider(", "BMenuAction(", ".blScrollReveal()")),
    "Preset list": (presets, ("PresetRow(", ".blScrollReveal()")),
    "Gamepad map": (gamepad, ("PadRow(", ".blScrollReveal()")),
    "Instance settings": (instance_settings, ("SectionCard(", ".blScrollReveal()")),
    "Streamer list": (streamer, ("ListPane(", ".blScrollReveal()")),
    "Installed mods grid": (installed_mods, ("InstalledModTile(", ".blScrollReveal()")),
    "Macro builder": (macro, ("MbStepCard(", "MbRunCard(", "MbExampleCard(", ".blScrollReveal()")),
    "Desktop lists": (desktop, ("MenuRow(", "StartRow(", ".blScrollReveal()")),
    "Renderer picker": (settings, ("rendererList", ".blScrollReveal()")),
    "Home scroll page": (home, (
        ".blLiquidGlass(heroShape, selected = true)\n                    .blScrollReveal()",
        ".blLiquidGlass(versionsShape, selected = false)\n                    .blScrollReveal()",
        '.capture("play", it.boundsInRoot())',
    )),
    "Versions scroll page": (versions, (
        "private fun BLVSelectedVersionCard(",
        "private fun BLVSearchField(",
        ".blScrollReveal()",
    )),
}
for name, (path, tokens) in checks.items():
    source = require(path)
    absent = [token for token in tokens if token not in source]
    if absent:
        raise SystemExit(f"{name} scroll reveal integration is incomplete: " + ", ".join(absent))

# The game-control editor remains excluded: its canvas contains draggable, positioned controls.
editor = JAVA / "ui/screens/CustomGuiEditorScreen.kt"
if editor.is_file() and "blScrollReveal" in editor.read_text(encoding="utf-8"):
    raise SystemExit("Scroll reveal must not be added to the draggable Control Editor canvas.")

print(
    "BOUNTY CLIENT 1.2.0: viewport reveal extended to BL-Menu, control presets, gamepad rows, "
    "instance settings, streamer overlays, installed-mod grid, macro builder, desktop menus, "
    "the renderer picker, and Home / Versions section cards. Existing screens keep their prior reveal; Control Editor is untouched."
)
