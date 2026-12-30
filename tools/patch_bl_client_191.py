#!/usr/bin/env python3
"""BOUNTY Launcher 1.2.01: Home-style Liquid Glass FPS page and explicit Dashboard routing."""

from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher"
UI = JAVA / "ui/screens"
CUSTOM = ROOT / "BL-CLIENT-ANDROID"


def require(path: Path) -> str:
    if not path.is_file():
        raise SystemExit(f"Required FPS source is missing: {path}")
    return path.read_text(encoding="utf-8")


def route_pattern(key: str) -> re.Pattern:
    return re.compile(
        rf'(?ms)^[ \t]*"{re.escape(key)}"[ \t]*->[ \t]*[A-Za-z_][A-Za-z0-9_]*[ \t]*\([\s\S]*?^[ \t]*\)[ \t]*\n?'
    )


def canonical_fps_route(key: str) -> str:
    return f'''                            "{key}" -> BLFpsSettingsScreen(
                                onNavigateBack = {{ currentTab = "home" }},
                                modifier = Modifier.fillMaxSize(),
                                instance = selectedInstance
                            )
'''


# The Home scene owns the common blurred user wallpaper and glass material.
home = require(UI / "BLHomeScene.kt")
if "internal fun Modifier.blHomeGlass(" not in home or "LocalGlassBackdrop.current" not in home:
    raise SystemExit("The shared Home Liquid Glass helper is unavailable.")

# Copy the revised FPS screen after earlier branding/navigation patches have run.
screen_source = require(CUSTOM / "BLFpsSettingsScreen.kt")
for token in (
    "fun BLFpsSettingsScreen(",
    ".blHomeGlass(shape)",
    ".blHomeGlass(shape, selected = selected)",
    "BLGraphicsPrefs.readOptions(context, gameDir)",
    "BLGraphicsPrefs.writeOptions(gameDir, next)",
    "Text(\"FPS\"",
    "Text(\"ПРОФИЛЬ ИГРЫ\"",
):
    if token not in screen_source:
        raise SystemExit("FPS Liquid Glass screen is missing: " + token)
for forbidden in (
    "blFpsGlass(",
    "BLFpsGlass.Background",
    "BLFpsGlass.Card",
    ".background(if (selected) BLFpsGlass.Button",
):
    if forbidden in screen_source:
        raise SystemExit("Legacy opaque FPS material remains: " + forbidden)
if screen_source.count(".blHomeGlass(shape)") < 5:
    raise SystemExit("Not all FPS setting panels use the Home glass surface.")

screen_target = UI / "BLFpsSettingsScreen.kt"
screen_target.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(CUSTOM / "BLFpsSettingsScreen.kt", screen_target)

# Explicitly route both the current FPS key and the legacy Graphics key to the same page.
# Without the "fps" case Dashboard falls through to its default SettingsScreen branch.
dashboard_path = UI / "DashboardScreen.kt"
dashboard = require(dashboard_path)
inserted = []
for key in ("fps", "graphics"):
    pattern = route_pattern(key)
    matches = list(pattern.finditer(dashboard))
    canonical = canonical_fps_route(key)
    if len(matches) > 1:
        raise SystemExit(f"Dashboard contains duplicate {key} routes.")
    if matches:
        dashboard = dashboard[:matches[0].start()] + canonical + dashboard[matches[0].end():]
    else:
        inserted.append(canonical)

if inserted:
    anchor = '                            "mods" -> ModsScreen('
    if dashboard.count(anchor) != 1:
        raise SystemExit("Cannot locate the Dashboard screen-switch insertion point for FPS.")
    dashboard = dashboard.replace(anchor, "".join(inserted) + anchor, 1)

for key in ("fps", "graphics"):
    if len(list(route_pattern(key).finditer(dashboard))) != 1:
        raise SystemExit(f"Dashboard must contain exactly one {key} FPS route.")
    if f'"{key}" -> BLFpsSettingsScreen(' not in dashboard:
        raise SystemExit(f"{key} does not route to the unified FPS page.")

# Make sure the FPS route receives the same shared wallpaper and blurred backdrop as Home.
liquid_match = re.search(r'(?m)^[ \t]*val liquid = .*$', dashboard)
if liquid_match is None:
    raise SystemExit("Dashboard shared Liquid Glass condition is missing.")
liquid_line = liquid_match.group(0)
for key in ("fps", "graphics"):
    token = f'currentTab == "{key}"'
    if token not in liquid_line:
        if 'currentTab == "versions" ||' not in liquid_line:
            raise SystemExit("Cannot safely add FPS to the shared Dashboard blur condition.")
        liquid_line = liquid_line.replace(
            'currentTab == "versions" ||',
            f'currentTab == "versions" || {token} ||',
            1
        )
dashboard = dashboard[:liquid_match.start()] + liquid_line + dashboard[liquid_match.end():]

if 'LocalGlassBackdrop provides (if (liquid) blurBackdrop else null)' not in dashboard:
    raise SystemExit("FPS is not composed inside the shared Home wallpaper/backdrop provider.")
if "R.drawable.bounty_background_secondary" not in dashboard:
    raise SystemExit("The secondary user wallpaper is not configured in Dashboard.")
if re.search(r'(?m)^[ \t]*if[ \t]*\([ \t]*currentTab[ \t]*==[ \t]*"(?:fps|graphics)"', dashboard):
    raise SystemExit("FPS is still intercepted by an early route outside the shared backdrop.")
dashboard_path.write_text(dashboard, encoding="utf-8")

# Retain the unified graphics synchronization and ensure renderer settings remain in FPS.
prefs = require(JAVA / "core/settings/BLGraphicsPrefs.kt")
for token in ('"maxFps" to', '"renderDistance" to', '"simulationDistance" to', 'fun readOptions(', 'fun writeOptions('):
    if token not in prefs:
        raise SystemExit("FPS/Graphics synchronization is missing: " + token)

print(
    "BOUNTY Launcher 1.2.01: FPS now uses transparent Home-style Liquid Glass cards, "
    "chips, sliders, switches and text over the shared user wallpaper. Both 'fps' and "
    "'graphics' Dashboard keys open BLFpsSettingsScreen and pass the selected Minecraft "
    "instance, preventing fallback to Settings. Existing options.txt synchronization is preserved. "
    "No APK was built."
)
