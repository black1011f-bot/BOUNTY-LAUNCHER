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

# Nux dialog: keep the original composable-local capture and remove patch177's duplicate.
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
    r"(?m)^\s*val\s+accountDarkGlass\s*=\s*LocalBLAccountDarkGlass\.current\s*\n",
    nux_dialog
))
for duplicate in reversed(account_decls[1:]):
    nux_dialog = nux_dialog[:duplicate.start()] + nux_dialog[duplicate.end():]
nux = nux[:nux_start] + nux_dialog + nux[nux_end:]
nux = add_kotlin_import(nux, "com.israadev.nuxlauncher.ui.screens.LocalBLAccountDarkGlass")
nux = add_kotlin_import(nux, "androidx.compose.animation.core.animateFloat")
write_kotlin("ui/components/NuxComponents.kt", nux)

download = add_kotlin_import(
    require(JAVA / "ui/dialogs/NuxDownloadProgressDialog.kt"),
    "androidx.compose.animation.core.animateFloat"
)
write_kotlin("ui/dialogs/NuxDownloadProgressDialog.kt", download)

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

# Reuse patch176's one scroll listener; do not shadow it in another Column.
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
root_column_at = mods.find("    Column(\n        modifier = modifier\n", mods_function_start)
if mods_function_start < 0 or root_column_at < 0:
    raise SystemExit("Cannot locate the root ModsScreen layout.")
mods_scope = mods[mods_function_start:root_column_at]
if "val headerScrollConnection = remember(" not in mods_scope:
    state_anchor = "    val context = LocalContext.current\n    val scope = rememberCoroutineScope()"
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
    if state_anchor not in mods_scope:
        raise SystemExit("Cannot restore ModsScreen scroll state at a stable composable scope.")
    mods = mods.replace(state_anchor, state_block, 1)
    mods_function_start = mods.find("fun ModsScreen(")
    root_column_at = mods.find("    Column(\n        modifier = modifier\n", mods_function_start)
    mods_scope = mods[mods_function_start:root_column_at]
if "val headerScrollConnection = remember(" not in mods_scope:
    raise SystemExit("ModsScreen header scroll connection is not in composable scope.")
# Attach the new listener at the root Column even when an earlier UI patch
# removed the old nestedScroll modifier. The state lives immediately above this
# same Column, so both declaration and use share the ModsScreen composable scope.
# Declare the final scroll listener before the later import/detail lambdas
# that reference it. Kotlin local vals are not visible before their declaration.
active_type_anchor = """    val activeType = if (rustEngine && !HorizonContent.supports(activeTypeState) && activeTypeState != WorldInstaller.ITEM_TYPE) {
        HorizonContent.TYPE_SHADERS
    } else {
        activeTypeState
    }"""
active_type_end = mods.find(active_type_anchor, mods_function_start)
if active_type_end < 0:
    raise SystemExit("Cannot locate activeType before placing the Mods header listener.")
insert_at = active_type_end + len(active_type_anchor)
root_header_state = """ 

    var bountyHeaderVisible by remember { mutableStateOf(true) }
    var bountyHeaderScrollDistance by remember { mutableFloatStateOf(0f) }
    val bountyHeaderScrollThreshold = with(LocalDensity.current) { 14.dp.toPx() }
    LaunchedEffect(activeType, mainMode) {
        bountyHeaderScrollDistance = 0f
        bountyHeaderVisible = true
    }
    val bountyHeaderScrollConnection = remember(bountyHeaderScrollThreshold) {
        object : NestedScrollConnection {
            override fun onPostScroll(
                consumed: Offset,
                available: Offset,
                source: NestedScrollSource
            ): Offset {
                if (source == NestedScrollSource.UserInput) {
                    val delta = consumed.y + available.y
                    if (abs(delta) >= 0.5f) {
                        bountyHeaderScrollDistance += delta
                        if (bountyHeaderScrollDistance <= -bountyHeaderScrollThreshold) {
                            bountyHeaderVisible = false
                            bountyHeaderScrollDistance = 0f
                        } else if (bountyHeaderScrollDistance >= bountyHeaderScrollThreshold) {
                            bountyHeaderVisible = true
                            bountyHeaderScrollDistance = 0f
                        }
                    }
                }
                return Offset.Zero
            }
        }
    }

"""
if "val bountyHeaderScrollConnection = remember(" not in mods:
    mods = mods[:insert_at] + root_header_state + mods[insert_at:]
root_column_at = mods.find("    Column(\n        modifier = modifier\n", mods_function_start)
if root_column_at < 0:
    raise SystemExit("Cannot locate the root ModsScreen Column after relocating the header listener.")
mods_prefix = mods[:root_column_at]
mods_tail = mods[root_column_at:]
mods_tail = mods_tail.replace("compactHeaderVisible", "bountyHeaderVisible")
legacy_nested = len(re.findall(r"\.nestedScroll\(headerScrollConnection\)", mods_tail))
if legacy_nested > 1:
    raise SystemExit("Unexpected duplicate legacy ModsScreen nestedScroll attachments: " + str(legacy_nested))
if legacy_nested == 1:
    mods_tail = re.sub(
        r"\.nestedScroll\(headerScrollConnection\)",
        ".nestedScroll(bountyHeaderScrollConnection)",
        mods_tail,
        count=1
    )
    mods = mods_prefix + mods_tail
else:
    # Insert into the root modifier chain after fillMaxSize, before padding.
    root_pad = mods_tail.find(".padding(start = 14.dp, end = 14.dp, top = 12.dp, bottom = 10.dp)")
    root_fill = mods_tail.find(".fillMaxSize()", 0, root_pad if root_pad >= 0 else None)
    if root_pad < 0 or root_fill < 0:
        raise SystemExit("Cannot locate the root ModsScreen modifier chain for nestedScroll.")
    fill_end = root_fill + len(".fillMaxSize()")
    mods_tail = (
        mods_tail[:fill_end]
        + "\n            .nestedScroll(bountyHeaderScrollConnection)"
        + mods_tail[fill_end:]
    )
    mods = mods_prefix + mods_tail
if ".nestedScroll(bountyHeaderScrollConnection)" not in mods:
    raise SystemExit("Root ModsScreen listener relocation did not complete.")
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
crash_header = "@Composable\nprivate fun CrashHeader("
if crash.count(crash_header) != 1:
    raise SystemExit("Cannot locate CrashHeader.")
# patch172 already adds exactly one closing brace for the inner Column and one
# for the outer wallpaper Box before the composable's own closing brace.
expected_tail = "\n    }\n    }\n}\n\n@Composable\nprivate fun CrashHeader("
if expected_tail not in crash:
    raise SystemExit("Recovery Box/Column closing braces differ from patch172 output.")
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
