#!/usr/bin/env python3
"""BOUNTY Launcher 1.2.01: Home-matched Liquid Glass Stretch workspace and preference normalization."""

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
        raise SystemExit(f"Required Stretch source is missing: {path}")
    return path.read_text(encoding="utf-8")


# Copy the reviewed Liquid Glass screen and normalized preference model only after the
# older upstream UI and native Stretch implementation have been applied.
screen_source = require(CUSTOM / "BLStretchSettingsScreen.kt")
prefs_source = require(CUSTOM / "BLStretchPrefs.kt")

required_screen = (
    "fun BLStretchSettingsScreen(",
    ".blHomeGlass(cardShape)",
    ".blHomeGlass(controlShape",
    "SliderDefaults.colors(",
    "SwitchDefaults.colors(",
    "BLStretchPrefs.save(context, safe)",
    'if (cfg.mode == "proportional")',
    "valueRange = 50f..150f",
)
for token in required_screen:
    if token not in screen_source:
        raise SystemExit("Stretch Liquid Glass screen is missing: " + token)
if ".background(Color.Black)" in screen_source or ".amberGlass(" in screen_source:
    raise SystemExit("Stretch still contains the opaque legacy background/material.")

required_prefs = (
    "private fun bounded(",
    'val mode = p.getString("mode", "free")',
    'heightPercent = if (mode == "proportional") width else storedHeight',
    'val height = if (mode == "proportional") width',
)
for token in required_prefs:
    if token not in prefs_source:
        raise SystemExit("Stretch preference normalization is missing: " + token)

home = require(UI / "BLHomeScene.kt")
if "internal fun Modifier.blHomeGlass(" not in home or "LocalGlassBackdrop.current" not in home:
    raise SystemExit("The shared Home Liquid Glass material is unavailable.")

screen_target = UI / "BLStretchSettingsScreen.kt"
prefs_target = JAVA / "core/settings/BLStretchPrefs.kt"
screen_target.parent.mkdir(parents=True, exist_ok=True)
prefs_target.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(CUSTOM / "BLStretchSettingsScreen.kt", screen_target)
shutil.copy2(CUSTOM / "BLStretchPrefs.kt", prefs_target)

# Stretch must render in the Dashboard's common secondary-wallpaper / blur composition.
dashboard_path = UI / "DashboardScreen.kt"
dashboard = require(dashboard_path)

# The menu item is keyed as "stretch". Register that exact key in the main content
# switch before the generic Settings fallback, otherwise tapping Stretch opens Settings.
stretch_route = '                            "stretch" -> BLStretchSettingsScreen('
if stretch_route not in dashboard:
    route_anchor = '                            "versions" -> BLVersionsPage('
    if dashboard.count(route_anchor) != 1:
        raise SystemExit("Cannot safely locate the Dashboard content switch to register Stretch.")
    route = """                            "stretch" -> BLStretchSettingsScreen(
                                onNavigateBack = { currentTab = "home" },
                                modifier = Modifier.fillMaxSize()
                            )
"""
    dashboard = dashboard.replace(route_anchor, route + route_anchor, 1)

if dashboard.count(stretch_route) != 1:
    raise SystemExit("Dashboard must have exactly one dedicated Stretch route.")
if 'LocalGlassBackdrop provides (if (liquid) blurBackdrop else null)' not in dashboard:
    raise SystemExit("Stretch is not hosted by the shared glass backdrop provider.")
if "R.drawable.bounty_background_secondary" not in dashboard or 'if (currentTab != "home")' not in dashboard:
    raise SystemExit("The user's secondary wallpaper is not configured behind non-Home sections.")

liquid_line = re.search(r'(?m)^[ \t]*val liquid = .*$', dashboard)
if liquid_line is None:
    raise SystemExit("Cannot locate Dashboard's shared Liquid Glass backdrop condition.")
line = liquid_line.group(0)
if 'currentTab == "stretch"' not in line:
    if 'currentTab == "versions" ||' not in line:
        raise SystemExit("Cannot safely enable the shared glass backdrop for Stretch.")
    updated = line.replace(
        'currentTab == "versions" ||',
        'currentTab == "versions" || currentTab == "stretch" ||',
        1
    )
    dashboard = dashboard[:liquid_line.start()] + updated + dashboard[liquid_line.end():]
    dashboard_path.write_text(dashboard, encoding="utf-8")

# Retain the native resolution scaling path: this is a built-in client feature, not a mod.
game = require(JAVA / "GameActivity.kt")
for token in (
    "val stretch = BLStretchPrefs.load(this)",
    "stretch.widthPercent",
    "stretch.heightPercent",
    'stretch.mode == "proportional"',
):
    if token not in game:
        raise SystemExit("Native Minecraft Stretch integration is missing: " + token)

# Confirm that the launcher menu and dashboard still point to the same page key.
chrome = require(UI / "BLLauncherChrome.kt")
if '"stretch"' not in chrome or "Настройка растяга" not in chrome:
    raise SystemExit("The Stretch navigation item is missing or has lost its Russian label.")

print(
    "BOUNTY Launcher 1.2.01: Stretch now uses the Home shared wallpaper and white Liquid Glass "
    "cards, controls, text and borders. Preferences are normalized on load/save, including "
    "proportional mode, and slider values are guarded against invalid floats. Native game "
    "resolution scaling and next-launch application are preserved. No APK was built."
)
