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
nux_start = nux.find("fun NuxDialog(")
nux_end = nux.find("fun NuxWindowDialog(", nux_start)
if nux_start < 0:
    raise SystemExit("Cannot locate NuxDialog for account glass normalization.")
if nux_end < 0:
    nux_end = len(nux)
nux_dialog = nux[nux_start:nux_end]
account_decls = list(re.finditer(
    r"(?m)^\\s*val\\s+accountDarkGlass\\s*=\\s*LocalBLAccountDarkGlass\\.current\\s*\\n",
    nux_dialog
))
# patch139 owns the composable-local capture. patch177 must not add another
# declaration in the same NuxDialog scope.
for duplicate in reversed(account_decls[1:]):
    nux_dialog = nux_dialog[:duplicate.start()] + nux_dialog[duplicate.end():]
nux = nux[:nux_start] + nux_dialog + nux[nux_end:]
nux = add_kotlin_import(nux, "com.israadev.nuxlauncher.ui.screens.LocalBLAccountDarkGlass")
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
    if re.match(r"^\\s*(?:private\\s+)?val\\s+(?:Gold|BarLine)\\s*(?::\\s*Color)?\\s*=", line):
        continue
    kept.append(line)
toolbar = "".join(kept)
imports = list(re.finditer(r"(?m)^import [^\\n]+$", toolbar))
if not imports:
    raise SystemExit("Cannot locate imports in ControlEditorToolbar.")
insert_at = imports[-1].end()
toolbar = (
    toolbar[:insert_at]
    + "\\n\\nprivate val Gold = Color(0xFFBDE8FF)\\n"
      "private val BarLine = Color(0x88D5F0FF)\\n"
    + toolbar[insert_at:]
)
write_kotlin("ui/screens/ControlEditorToolbar.kt", toolbar)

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

# patch 176 installs the single scroll state and NestedScrollConnection at
# the top of ModsScreen. Keep that one connection in the root modifier; creating
# another listener in a nested Column produced references outside its state scope.
mods_path = JAVA / "ui/screens/ModsScreen.kt"
mods = require(mods_path)
for package in (
    "androidx.compose.animation.AnimatedVisibility",
    "androidx.compose.animation.fadeIn",
    "androidx.compose.animation.fadeOut",
    "androidx.compose.animation.slideInVertically",
    "androidx.compose.animation.slideOutVertically",
    "androidx.compose.animation.core.LinearEasing",
    "androidx.compose.animation.core.RepeatMode",
    "androidx.compose.animation.core.animateFloat",
    "androidx.compose.animation.core.infiniteRepeatable",
    "androidx.compose.animation.core.rememberInfiniteTransition",
    "androidx.compose.animation.core.tween",
    "androidx.compose.ui.draw.drawBehind",
    "androidx.compose.ui.draw.shadow",
    "androidx.compose.ui.geometry.Offset",
    "androidx.compose.ui.input.nestedscroll.NestedScrollConnection",
    "androidx.compose.ui.input.nestedscroll.NestedScrollSource",
    "androidx.compose.ui.input.nestedscroll.nestedScroll",
    "androidx.compose.ui.platform.LocalDensity",
    "kotlin.math.abs",
):
    mods = add_kotlin_import(mods, package)

mods_function_start = mods.find("fun ModsScreen(")
root_column_at = mods.find("    Column(\\n        modifier = modifier\\n", mods_function_start)
if mods_function_start < 0 or root_column_at < 0:
    raise SystemExit("Cannot locate the root ModsScreen layout.")
mods_scope = mods[mods_function_start:root_column_at]
state_anchor = "    val context = LocalContext.current\\n    val scope = rememberCoroutineScope()"
state_block = """    val context = LocalContext.current
    val scope = rememberCoroutineScope()

    var compactHeaderVisible by remember { mutableStateOf(true) }
    var headerScrollDistance by remember { mutableFloatStateOf(0f) }
    val headerScrollThreshold = with(LocalDensity.current) { 14.dp.toPx() }
    val modsGlassTransition = rememberInfiniteTransition(label = "mods-liquid-glass")
    val modsGlassReflection by modsGlassTransition.animateFloat(
        initialValue = -0.45f,
        targetValue = 1.45f,
        animationSpec = infiniteRepeatable(
            animation = tween(6200, easing = LinearEasing),
            repeatMode = RepeatMode.Restart
        ),
        label = "mods-liquid-glass-reflection"
    )
    val headerScrollConnection = remember(headerScrollThreshold) {
        object : NestedScrollConnection {
            override fun onPostScroll(
                consumed: Offset,
                available: Offset,
                source: NestedScrollSource
            ): Offset {
                if (source == NestedScrollSource.UserInput) {
                    val delta = consumed.y + available.y
                    if (abs(delta) >= 0.5f) {
                        headerScrollDistance += delta
                        if (headerScrollDistance <= -headerScrollThreshold) {
                            compactHeaderVisible = false
                            headerScrollDistance = 0f
                        } else if (headerScrollDistance >= headerScrollThreshold) {
                            compactHeaderVisible = true
                            headerScrollDistance = 0f
                        }
                    }
                }
                return Offset.Zero
            }
        }
    }"""
if "val headerScrollConnection = remember(" not in mods_scope:
    if state_anchor not in mods_scope:
        raise SystemExit("Cannot find a stable top-level ModsScreen state anchor.")
    mods = mods.replace(state_anchor, state_block, 1)
    root_column_at = mods.find("    Column(\\n        modifier = modifier\\n", mods_function_start)
root_column_end = mods.find(".padding(start = 14.dp, end = 14.dp, top = 12.dp, bottom = 10.dp)", root_column_at)
if root_column_end < 0:
    raise SystemExit("Cannot locate the root ModsScreen padding.")
root_modifier = mods[root_column_at:root_column_end]
if ".nestedScroll(headerScrollConnection)" not in root_modifier:
    fill_end = root_modifier.find(".fillMaxSize()") + len(".fillMaxSize()")
    if fill_end == len(".fillMaxSize()") - 1:
        raise SystemExit("Cannot locate the root ModsScreen fill modifier.")
    root_modifier = root_modifier[:fill_end] + "\\n            .nestedScroll(headerScrollConnection)" + root_modifier[fill_end:]
    mods = mods[:root_column_at] + root_modifier + mods[root_column_end:]
mods = mods.replace(".nestedScroll(bountyModsHeaderConnection)", ".nestedScroll(headerScrollConnection)")
if "val headerScrollConnection = remember(" not in mods_scope and "val headerScrollConnection = remember(" not in mods[mods_function_start:]:
    raise SystemExit("ModsScreen header scroll state is not in composable scope.")
write_kotlin("ui/screens/ModsScreen.kt", mods)

# patch 176's optional blur rewrite targeted a stale HomeBackground call. The
# dashboard already provides the shared blurred wallpaper in the 1.2.01 source.
dashboard_path = JAVA / "ui/screens/DashboardScreen.kt"
dashboard = require(dashboard_path)
dashboard, dashboard_blur_count = re.subn(
    r'modifier\s*=\s*if\s*\(currentTab\s*==\s*"mods"\)\s*\{\s*'
    r'Modifier\.fillMaxSize\(\)\.blur\(9\.dp\)\s*\}\s*else\s*\{\s*'
    r'Modifier\.fillMaxSize\(\)\s*\}',
    "modifier = Modifier.fillMaxSize()",
    dashboard,
    count=1
)
if dashboard_blur_count > 1:
    raise SystemExit("Unexpected duplicate legacy Mods wallpaper blur switches.")
write_kotlin("ui/screens/DashboardScreen.kt", dashboard)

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
crash_header = "@Composable\\nprivate fun CrashHeader("
if crash.count(crash_header) != 1:
    raise SystemExit("Cannot locate CrashHeader.")
# patch172 wraps the old root Column inside Box + inner Column. Its three
# final braces close inner Column, outer Box, and AmberCrashPanel respectively.
expected_tail = "\\n    }\\n    }\\n}\\n\\n/** Kolom kiri: penjelasan crash"
if expected_tail not in crash:
    raise SystemExit("Recovery Box/Column closing braces differ from the validated patch172 output.")
write_kotlin("ui/components/AmberCrashPanel.kt", crash)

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
    ("ui/screens/ModsScreen.kt", ("headerScrollConnection", "compactHeaderVisible", "import androidx.compose.ui.input.nestedscroll.NestedScrollConnection")),
    ("ui/screens/DashboardScreen.kt", ("LocalGlassBackdrop provides (if (liquid) blurBackdrop else null)",)),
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
