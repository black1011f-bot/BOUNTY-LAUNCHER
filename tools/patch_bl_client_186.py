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


# 2. Kotlin compile repairs discovered by the first real release compilation.
# These run after all earlier UI migrations so imports/declarations are normalized
# against the final generated source, not an intermediate source snapshot.
import re

def add_kotlin_import(source: str, package: str) -> str:
    line = "import " + package
    if line in source:
        return source
    first = source.find("\n")
    if first < 0:
        raise SystemExit("Cannot add Kotlin import to malformed source: " + package)
    return source[:first + 1] + "\n" + line + "\n" + source[first + 1:]

def patch_kotlin(rel: str, transform):
    path = JAVA / rel
    source = require(path)
    updated = transform(source)
    if updated != source:
        path.write_text(updated, encoding="utf-8")
    return updated

# Mods screen: patch176 introduced nested-scroll and reflection APIs but missed
# their imports. Add the exact Compose APIs used by the final screen.
def repair_mods(source: str) -> str:
    packages = (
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
    )
    for package in packages:
        source = add_kotlin_import(source, package)
    return source

mods = patch_kotlin("ui/screens/ModsScreen.kt", repair_mods)

# Dashboard's shared wallpaper is hosted in a helper that does not capture
# DashboardScreen.currentTab. Keep the subtle blur unconditional instead of
# referencing an out-of-scope state variable.
dashboard_path = JAVA / "ui/screens/DashboardScreen.kt"
dashboard = require(dashboard_path)
bad_backdrop = '''modifier = if (currentTab == "mods") {
                        Modifier.fillMaxSize().blur(9.dp)
                    } else {
                        Modifier.fillMaxSize()
                    }'''
if bad_backdrop in dashboard:
    dashboard = dashboard.replace(
        bad_backdrop,
        'modifier = Modifier.fillMaxSize().blur(9.dp)',
        1
    )
elif 'modifier = if (currentTab == "mods")' in dashboard:
    dashboard = re.sub(
        r'modifier = if \(currentTab == "mods"\) \{.*?\n\s*\}',
        'modifier = Modifier.fillMaxSize().blur(9.dp)',
        dashboard,
        count=1,
        flags=re.S
    )
if 'modifier = if (currentTab == "mods")' in dashboard:
    raise SystemExit("Dashboard backdrop still references out-of-scope currentTab.")
dashboard_path.write_text(dashboard, encoding="utf-8")

# The stretch group helper is named StretchLiquidGlassSettingsGroup in patch174.
# A later screen migration prefixed only its call site with BL.
settings_path = JAVA / "ui/screens/SettingsScreen.kt"
settings = require(settings_path)
settings = settings.replace(
    "BLStretchLiquidGlassSettingsGroup {",
    "StretchLiquidGlassSettingsGroup {"
)
if "BLStretchLiquidGlassSettingsGroup" in settings:
    raise SystemExit("Settings screen still references the nonexistent BLStretch helper.")
if "private fun StretchLiquidGlassSettingsGroup(" not in settings:
    raise SystemExit("The Stretch Liquid Glass helper is missing from SettingsScreen.")
settings_path.write_text(settings, encoding="utf-8")

# The BL-Menu migration renamed the toggle composable to BMenuSettingToggle,
# while four older call sites still use its former BMenuToggle name.
menu_path = JAVA / "BLClientBMenu.kt"
menu = require(menu_path)
menu = menu.replace("BMenuToggle(", "BMenuSettingToggle(")
if "BMenuToggle(" in menu:
    raise SystemExit("BL-Menu still calls the removed BMenuToggle composable.")
if "private fun BMenuSettingToggle(" not in menu:
    raise SystemExit("The replacement BL-Menu toggle composable is missing.")
menu_path.write_text(menu, encoding="utf-8")

# The recovery page gained a new outer Box around the content, but its matching
# close was inserted after CrashHeader. Close the Box before CrashHeader so that
# CrashHeader and the helper composables remain top-level declarations.
crash_path = JAVA / "ui/components/AmberCrashPanel.kt"
crash = require(crash_path)
crash_header = "@Composable\nprivate fun CrashHeader("
if crash.count(crash_header) != 1:
    raise SystemExit("Cannot locate the single CrashHeader declaration.")
crash = crash.replace(crash_header, "}\n\n" + crash_header, 1)
wrong_tail = "\n    }\n    }\n}\n\n/** Kolom kiri: penjelasan crash"
right_tail = "\n    }\n}\n\n/** Kolom kiri: penjelasan crash"
if wrong_tail in crash:
    crash = crash.replace(wrong_tail, right_tail, 1)
elif right_tail not in crash:
    raise SystemExit("Cannot normalize the recovery panel wrapper braces.")
crash_path.write_text(crash, encoding="utf-8")

# Control editor palette: patch173's pre-migration regex can add a second
# declaration when an earlier source uses ': Color'. Keep the first definition.
toolbar_path = JAVA / "ui/screens/ControlEditorToolbar.kt"
toolbar = require(toolbar_path)
seen_palette = set()
kept_lines = []
for line in toolbar.splitlines(keepends=True):
    match = re.match(
        r"^private val (Gold|BarLine)\s*(?::\s*Color)?\s*=\s*Color\(.*\)\s*$",
        line.rstrip("\r\n")
    )
    if match:
        name = match.group(1)
        if name in seen_palette:
            continue
        seen_palette.add(name)
    kept_lines.append(line)
toolbar = "".join(kept_lines)
for name in ("Gold", "BarLine"):
    if name not in seen_palette:
        raise SystemExit("Control editor palette declaration is missing: " + name)
toolbar_path.write_text(toolbar, encoding="utf-8")

# Account dialogs accidentally receive the same local flag twice when the
# account theme migration has already added it. Keep one declaration.
def dedupe_account_flag(source: str) -> str:
    needle = "val accountDarkGlass = LocalBLAccountDarkGlass.current"
    first = source.find(needle)
    if first < 0:
        raise SystemExit("NuxDialog account glass flag is missing.")
    tail = source[first + len(needle):].replace(needle, "", 1)
    return source[:first + len(needle)] + tail

nux_path = JAVA / "ui/components/NuxComponents.kt"
nux = dedupe_account_flag(require(nux_path))
nux = add_kotlin_import(nux, "androidx.compose.animation.core.animateFloat")
nux_path.write_text(nux, encoding="utf-8")

# These screens use animateFloat/width/size/widthIn and Color in their
# Liquid Glass drawing code. Normalize imports after the preceding patches.
download_path = JAVA / "ui/dialogs/NuxDownloadProgressDialog.kt"
download = add_kotlin_import(require(download_path), "androidx.compose.animation.core.animateFloat")
download_path.write_text(download, encoding="utf-8")

preset_path = JAVA / "ui/dialogs/NuxControlPresetsDialog.kt"
presets = add_kotlin_import(require(preset_path), "androidx.compose.ui.graphics.Color")
preset_path.write_text(presets, encoding="utf-8")

loading_path = JAVA / "ui/components/GameLoadingOverlay.kt"
loading = require(loading_path)
for package in (
    "androidx.compose.foundation.layout.size",
    "androidx.compose.foundation.layout.width",
    "androidx.compose.foundation.layout.widthIn",
):
    loading = add_kotlin_import(loading, package)
loading_path.write_text(loading, encoding="utf-8")

# Compile-oriented assertions: fail the patch itself if any known root cause
# reappears before Gradle has to spend time compiling.
for rel, required in (
    ("ui/screens/ModsScreen.kt", ("NestedScrollConnection", "rememberInfiniteTransition", "drawBehind")),
    ("ui/screens/DashboardScreen.kt", (".blur(9.dp)",)),
    ("ui/screens/SettingsScreen.kt", ("StretchLiquidGlassSettingsGroup {", "private fun StretchLiquidGlassSettingsGroup(")),
    ("BLClientBMenu.kt", ("BMenuSettingToggle(", "private fun BMenuSettingToggle(")),
    ("ui/components/AmberCrashPanel.kt", ("private fun CrashHeader(", "private fun CrashGlassSurface(")),
    ("ui/components/NuxComponents.kt", ("animateFloat", "accountDarkGlass")),
    ("ui/dialogs/NuxControlPresetsDialog.kt", ("import androidx.compose.ui.graphics.Color",)),
    ("ui/dialogs/NuxDownloadProgressDialog.kt", ("import androidx.compose.animation.core.animateFloat",)),
    ("ui/components/GameLoadingOverlay.kt", ("import androidx.compose.foundation.layout.widthIn",)),
):
    content = require(JAVA / rel)
    for token in required:
        if token not in content:
            raise SystemExit("Post-migration Kotlin validation failed in " + rel + ": " + token)

print("BOUNTY CLIENT 1.2.01: repaired the compiler issues in BL-Menu, Mods, Settings, recovery, loading, presets, account dialogs and control editor.")
