#!/usr/bin/env python3
"""BOUNTY CLIENT 1.2.01: preserve world distance and select Sodium-compatible mobile rendering."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JAVA = ROOT / "third_party/AmberLauncher/app/src/main/java/com/israadev/nuxlauncher"


def require(path: Path) -> str:
    if not path.is_file():
        raise SystemExit("Required Android source is missing: " + str(path))
    return path.read_text(encoding="utf-8")


def replace_once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count == 0 and new in source:
        return source
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one source anchor, found {count}.")
    return source.replace(old, new, 1)


def main() -> None:
    game_path = JAVA / "GameActivity.kt"
    game = require(game_path)

    # Do not impose a render/simulation distance cap on existing worlds.
    # Also do not force a 60 FPS cap or V-Sync preference: phones such as
    # 90 Hz models should retain the frame-rate setting chosen by the player.
    for old, label in (
        ('                        set("renderDistance", defaultRenderDistance)\n', "preserve render distance"),
        ('                        set("simulationDistance", defaultSimulationDistance)\n', "preserve simulation distance"),
        ('                        set("maxFps", "60")\n', "preserve selected FPS cap"),
        ('                        set("enableVsync", "false")\n', "preserve V-Sync preference"),
    ):
        if old in game:
            if game.count(old) != 1:
                raise SystemExit(label + ": expected exactly one setting write.")
            game = game.replace(old, "", 1)

    old_log = '                    LoggerBridge.append("▷ [Mobile Performance] active profile: render=$defaultRenderDistance chunks, simulation=$defaultSimulationDistance chunks, Fast graphics, minimal particles, no clouds/shadows, mipmaps=0, FPS cap=60, V-Sync=off")'
    new_log = '                    LoggerBridge.append("▷ [Mobile Performance] Fast graphics, minimal particles, no clouds/shadows, mipmaps=0; preserved render=" + (MCOptions.get("renderDistance") ?: "game default") + " chunks, simulation=" + (MCOptions.get("simulationDistance") ?: "game default") + " chunks, FPS/V-Sync preferences")'
    game = replace_once(game, old_log, new_log, "performance profile diagnostics")

    # Auto mode normally selects Krypton for modern Minecraft. When a compatible
    # Sodium-family renderer stack is installed, prefer MobileGlues because FCL
    # documents it as the compatible option for Sodium/Embeddium. Never override
    # an explicit per-version or global renderer selection.
    old_renderer = """                val targetRenderer = NuxRendererRegistry.resolveRenderer(
                    selectedId = activeSettings.selectedRenderer,
                    mcVersion = mcVersion,
                    nativeLibDir = File(nativeLibDir),
                    context = this
                )"""
    new_renderer = """                val modsDir = File(gameDir, "mods")
                val modNamesForRenderer = buildList {
                    addAll(installedMods.map { it.lowercase() })
                    runCatching {
                        modsDir.listFiles()
                            ?.filter { it.isFile && it.extension.equals("jar", ignoreCase = true) }
                            ?.map { it.name.lowercase() }
                            ?.let { addAll(it) }
                    }
                }
                val hasSodiumFamily = modNamesForRenderer.any { name ->
                    name.contains("sodium") ||
                        name.contains("embeddium") ||
                        name.contains("rubidium") ||
                        name.contains("iris")
                }
                val mobileGluesBundled = File(nativeLibDir, "libmobileglues.so").isFile
                val autoRendererSelection = if (
                    activeSettings.selectedRenderer.equals("auto", ignoreCase = true) &&
                    hasSodiumFamily &&
                    mobileGluesBundled &&
                    NuxRendererRegistry.isSupportedForVersion(NuxRendererRegistry.RENDERER_MOBILEGLUES, mcVersion)
                ) {
                    LoggerBridge.append("▷ [Performance] Sodium-family mod detected; selecting MobileGlues for this compatible Minecraft version.")
                    "mobileglues"
                } else {
                    activeSettings.selectedRenderer
                }

                val targetRenderer = NuxRendererRegistry.resolveRenderer(
                    selectedId = autoRendererSelection,
                    mcVersion = mcVersion,
                    nativeLibDir = File(nativeLibDir),
                    context = this
                )"""
    game = replace_once(game, old_renderer, new_renderer, "Sodium-aware MobileGlues renderer selection")

    for token in (
        'set("clouds", "false")',
        'set("entityShadows", "false")',
        'set("particles", "2")',
        'val hasSodiumFamily = modNamesForRenderer.any',
        'NuxRendererRegistry.RENDERER_MOBILEGLUES',
        'selectedId = autoRendererSelection',
        'FPS/V-Sync preferences',
    ):
        if token not in game:
            raise SystemExit("Minecraft optimization verification failed: " + token)

    for forbidden in (
        'set("renderDistance", defaultRenderDistance)',
        'set("simulationDistance", defaultSimulationDistance)',
        'set("maxFps", "60")',
        'set("enableVsync", "false")',
    ):
        if forbidden in game:
            raise SystemExit("Automatic optimization still overrides player preference: " + forbidden)

    game_path.write_text(game, encoding="utf-8")
    print("BOUNTY CLIENT 1.2.01: automatic optimization no longer reduces render/simulation distance or caps FPS at 60.")
    print("Existing game graphics options (Fast graphics, minimal particles, clouds/shadows off, mipmaps 0) remain applied when the switch is enabled.")
    print("Auto renderer selects MobileGlues for Sodium/Embeddium/Rubidium/Iris only when bundled and version-compatible; manual renderer selections are preserved.")


if __name__ == "__main__":
    main()


# 2. Compiler fixes from the actual Kotlin release compilations.
# Run after all UI patches so imports and declarations match the final generated sources.
import re

def add_kotlin_import(source: str, package: str) -> str:
    line = "import " + package
    # Compare complete import lines; a substring test mistakes animateFloatAsState
    # for animateFloat and silently misses the required extension.
    if line not in {item.strip() for item in source.splitlines()}:
        first = source.find("\n")
        if first < 0:
            raise SystemExit("Cannot add Kotlin import to malformed source: " + package)
        source = source[:first + 1] + "\n" + line + "\n" + source[first + 1:]
    return source

def write_kotlin(rel: str, source: str) -> None:
    (JAVA / rel).write_text(source, encoding="utf-8")

# Nux dialog: use the composition local directly throughout. This avoids
# duplicate local vals and also fixes references which escaped the NuxDialog scope.
nux_path = JAVA / "ui/components/NuxComponents.kt"
nux = require(nux_path)
nux = re.sub(
    r"(?m)^\s*val\s+accountDarkGlass\s*=\s*LocalBLAccountDarkGlass\.current\s*\n",
    "",
    nux
)
nux = re.sub(r"\baccountDarkGlass\b", "LocalBLAccountDarkGlass.current", nux)
nux = add_kotlin_import(nux, "androidx.compose.animation.core.animateFloat")
write_kotlin("ui/components/NuxComponents.kt", nux)

# Download progress uses animateFloat extension itself.
download = add_kotlin_import(
    require(JAVA / "ui/dialogs/NuxDownloadProgressDialog.kt"),
    "androidx.compose.animation.core.animateFloat"
)
write_kotlin("ui/dialogs/NuxDownloadProgressDialog.kt", download)

# Replace all existing Gold / BarLine declarations by a single canonical pair.
toolbar_path = JAVA / "ui/screens/ControlEditorToolbar.kt"
toolbar = require(toolbar_path)
kept = []
for line in toolbar.splitlines(keepends=True):
    if re.match(r"^\s*(?:private\s+)?val\s+(?:Gold|BarLine)\s*(?::\s*Color)?\s*=", line):
        continue
    kept.append(line)
toolbar = "".join(kept)
imports = list(re.finditer(r"(?m)^import [^\n]+$", toolbar))
if not imports:
    raise SystemExit("Cannot locate imports in ControlEditorToolbar.")
insert_at = imports[-1].end()
toolbar = (
    toolbar[:insert_at]
    + "\n\nprivate val Gold = Color(0xFFBDE8FF)\n"
      "private val BarLine = Color(0x88D5F0FF)\n"
    + toolbar[insert_at:]
)
write_kotlin("ui/screens/ControlEditorToolbar.kt", toolbar)

# Mods: define a fresh NestedScrollConnection beside the root Column that uses it.
# The old connection was introduced in a stale local scope by the source migration.
mods_path = JAVA / "ui/screens/ModsScreen.kt"
mods = require(mods_path)
mods_path = JAVA / "ui/screens/ModsScreen.kt"
mods = require(mods_path)
nested_anchor = ".nestedScroll(headerScrollConnection)"
if mods.count(nested_anchor) != 1:
    raise SystemExit("Cannot locate the migrated Mods nested-scroll modifier.")
if "val bountyHeaderScrollConnection =" not in mods:
    nested_pos = mods.find(nested_anchor)
    column_pos = mods.rfind("    Column(", 0, nested_pos)
    if column_pos < 0:
        raise SystemExit("Cannot locate the root Mods Column before nestedScroll.")
    connection = """    var bountyHeaderCompactVisible by remember { mutableStateOf(true) }
    var bountyHeaderScrollDistance by remember { mutableFloatStateOf(0f) }
    val bountyHeaderScrollThreshold = with(LocalDensity.current) { 14.dp.toPx() }
    val bountyHeaderScrollConnection = remember(bountyHeaderScrollThreshold) {
        object : NestedScrollConnection {
            override fun onPostScroll(
                consumed: Offset,
                available: Offset,
                source: NestedScrollSource
            ): Offset {
                if (source == NestedScrollSource.UserInput) {
                    bountyHeaderScrollDistance += consumed.y + available.y
                    if (bountyHeaderScrollDistance <= -bountyHeaderScrollThreshold) {
                        bountyHeaderCompactVisible = false
                        bountyHeaderScrollDistance = 0f
                    } else if (bountyHeaderScrollDistance >= bountyHeaderScrollThreshold) {
                        bountyHeaderCompactVisible = true
                        bountyHeaderScrollDistance = 0f
                    }
                }
                return Offset.Zero
            }
        }
    }

"""
    mods = mods[:column_pos] + connection + mods[column_pos:]
mods = mods.replace(
    ".nestedScroll(headerScrollConnection)",
    ".nestedScroll(bountyHeaderScrollConnection)"
)
mods = mods.replace(
    "visible = compactHeaderVisible,",
    "visible = bountyHeaderCompactVisible,"
)
mods = mods.replace(
    """LaunchedEffect(activeType, mainMode) {
        headerScrollDistance = 0f
        compactHeaderVisible = true
    }""",
    """LaunchedEffect(activeType, mainMode) {
        headerScrollDistance = 0f
        compactHeaderVisible = true
        bountyHeaderCompactVisible = true
        bountyHeaderScrollDistance = 0f
    }"""
)
for token in (
    "val bountyHeaderScrollConnection =",
    ".nestedScroll(bountyHeaderScrollConnection)",
    "visible = bountyHeaderCompactVisible,",
):
    if token not in mods:
        raise SystemExit("Mods scroll compile repair failed: " + token)
write_kotlin("ui/screens/ModsScreen.kt", mods)

# Correct the stretch helper call and stale BL-Menu toggle names.
settings_path = JAVA / "ui/screens/SettingsScreen.kt"
settings = require(settings_path).replace(
    "BLStretchLiquidGlassSettingsGroup {",
    "StretchLiquidGlassSettingsGroup {"
)
if "BLStretchLiquidGlassSettingsGroup" in settings or "private fun StretchLiquidGlassSettingsGroup(" not in settings:
    raise SystemExit("Settings screen points to an unavailable stretch group.")
write_kotlin("ui/screens/SettingsScreen.kt", settings)

menu_path = JAVA / "BLClientBMenu.kt"
menu = require(menu_path).replace("BMenuToggle(", "BMenuSettingToggle(")
if "BMenuToggle(" in menu or "private fun BMenuSettingToggle(" not in menu:
    raise SystemExit("BL-Menu toggle repair failed.")
write_kotlin("BLClientBMenu.kt", menu)

# Recovery screen: close its outer Box before top-level helper functions.
crash_path = JAVA / "ui/components/AmberCrashPanel.kt"
crash = require(crash_path)
crash_header = "@Composable\nprivate fun CrashHeader("
if crash.count(crash_header) != 1:
    raise SystemExit("Cannot locate CrashHeader.")
if "}\n\n@Composable\nprivate fun CrashHeader(" not in crash:
    crash = crash.replace(crash_header, "}\n\n" + crash_header, 1)
wrong_tail = "\n    }\n    }\n}\n\n/** Kolom kiri: penjelasan crash"
right_tail = "\n    }\n}\n\n/** Kolom kiri: penjelasan crash"
if wrong_tail in crash:
    crash = crash.replace(wrong_tail, right_tail, 1)
write_kotlin("ui/components/AmberCrashPanel.kt", crash)

presets_path = JAVA / "ui/dialogs/NuxControlPresetsDialog.kt"
presets = add_kotlin_import(
    require(presets_path),
    "androidx.compose.ui.graphics.Color"
)
write_kotlin("ui/dialogs/NuxControlPresetsDialog.kt", presets)

loading_path = JAVA / "ui/components/GameLoadingOverlay.kt"
loading = require(loading_path)
for package in (
    "androidx.compose.foundation.layout.size",
    "androidx.compose.foundation.layout.width",
    "androidx.compose.foundation.layout.widthIn",
):
    loading = add_kotlin_import(loading, package)
write_kotlin("ui/components/GameLoadingOverlay.kt", loading)

# Validate exact import lines and repaired symbols before Gradle compilation.
for rel, required in (
    ("ui/components/NuxComponents.kt", ("import androidx.compose.animation.core.animateFloat", "LocalBLAccountDarkGlass.current")),
    ("ui/dialogs/NuxDownloadProgressDialog.kt", ("import androidx.compose.animation.core.animateFloat",)),
    ("ui/screens/ControlEditorToolbar.kt", ("private val Gold = Color(0xFFBDE8FF)", "private val BarLine = Color(0x88D5F0FF)")),
    ("ui/screens/ModsScreen.kt", ("bountyHeaderScrollConnection", "bountyHeaderCompactVisible")),
    ("ui/screens/SettingsScreen.kt", ("StretchLiquidGlassSettingsGroup {", "private fun StretchLiquidGlassSettingsGroup(")),
    ("BLClientBMenu.kt", ("BMenuSettingToggle(", "private fun BMenuSettingToggle(")),
    ("ui/components/AmberCrashPanel.kt", ("private fun CrashHeader(", "private fun CrashGlassSurface(")),
    ("ui/dialogs/NuxControlPresetsDialog.kt", ("import androidx.compose.ui.graphics.Color",)),
    ("ui/components/GameLoadingOverlay.kt", ("import androidx.compose.foundation.layout.widthIn",)),
):
    content = require(JAVA / rel)
    for token in required:
        if token not in content:
            raise SystemExit("Post-migration Kotlin validation failed in " + rel + ": " + token)

print("BOUNTY CLIENT 1.2.01: fixed remaining Kotlin compile failures in account dialogs, animations, control-editor palette, and Mods scroll scope.")
