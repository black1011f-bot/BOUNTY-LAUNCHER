#!/usr/bin/env python3
"""New World Craft 1.2.02: Home Liquid Glass for BL-Features and safe diagnostics."""

from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher"
UI = JAVA / "ui/screens"
CONTROL = JAVA / "ui/control"
CUSTOM = ROOT / "BL-CLIENT-ANDROID"


def require(path: Path) -> str:
    if not path.is_file():
        raise SystemExit(f"Required BL-Features source is missing: {path}")
    return path.read_text(encoding="utf-8")


# Stage the reviewed NWC feature sources before validating or compiling them.
# The historical base tree may contain an older opaque screen with no Home glass calls.
screen_source = require(CUSTOM / "BLFeaturesScreen.kt")
overlay_source = require(CUSTOM / "BLFeaturesOverlay.kt")
screen_target = UI / "BLFeaturesScreen.kt"
overlay_target = CONTROL / "BLFeaturesOverlay.kt"
screen_target.parent.mkdir(parents=True, exist_ok=True)
overlay_target.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(CUSTOM / "BLFeaturesScreen.kt", screen_target)
shutil.copy2(CUSTOM / "BLFeaturesOverlay.kt", overlay_target)

screen = require(screen_target)
overlay = require(overlay_target)
home = require(UI / "BLHomeScene.kt")
dashboard_path = UI / "DashboardScreen.kt"
dashboard = require(dashboard_path)

# 1. Ensure the final compiled feature screen is using exactly the shared Home material.
for token in (
    "fun BLFeaturesScreen(",
    ".blHomeGlass(shape)",
    ".blHomeGlass(iconShape)",
    ".blHomeGlass(previewShape)",
    ".blHomeGlass(RoundedCornerShape(11.dp), selected = true)",
    "withContext(Dispatchers.IO) { probeBLAccess(context) }",
    'BLAccessItem("CPU: загрузка процессора"',
    "TCP RTT до сервера",
):
    if token not in screen:
        raise SystemExit("BL-Features Liquid Glass/bug fix is missing: " + token)

for forbidden in (
    "Color(0x4A070E16)",
    "val x = size.width * sheen",
    "Color(0xEE141414)",
    "CPU: общая и покорная нагрузка",
):
    if forbidden in screen:
        raise SystemExit("Old BL-Features visual/diagnostic issue remains: " + forbidden)

if "internal fun Modifier.blHomeGlass(" not in home or "LocalGlassBackdrop.current" not in home:
    raise SystemExit("Home's shared backdrop-sampling glass helper is unavailable.")

# 2. Keep the actual in-game feature HUD on the same translucent white glass.
for token in (
    "import com.israadev.nuxlauncher.ui.screens.blHomeGlass",
    "Modifier.blHomeGlass(shape)",
    "Modifier.blHomeGlass(shape, selected = active)",
    "fun clearPressedKeys()",
    "fun clickRates(",
):
    if token not in overlay:
        raise SystemExit("BL-Features in-game HUD glass/telemetry is missing: " + token)
if "0xEE141414" in overlay or "0xFF292929" in overlay:
    raise SystemExit("The old opaque black in-game Feature HUD is still present.")

# 3. Fix the route in Dashboard and include Features in the same blur/backdrop path as Home.
route_re = re.compile(r'(?m)^([ \t]*)"features"[ \t]*->[ \t]*BLFeaturesScreen\(')
routes = list(route_re.finditer(dashboard))
if len(routes) == 0:
    route = '                            "features" -> BLFeaturesScreen(onNavigateBack = { currentTab = "home" }, modifier = Modifier.fillMaxSize())\n'
    anchor = '                            else -> SettingsScreen('
    if dashboard.count(anchor) != 1:
        raise SystemExit("Cannot locate Dashboard's default Settings route for BL-Features.")
    dashboard = dashboard.replace(anchor, route + anchor, 1)
elif len(routes) != 1:
    raise SystemExit(f"Dashboard contains {len(routes)} BL-Features routes; refusing ambiguous rewrite.")

if re.search(r'(?m)^\s*if\s*\(\s*currentTab\s*==\s*"features"', dashboard):
    raise SystemExit("BL-Features is still intercepted by an early route outside shared Dashboard composition.")

liquid_match = re.search(r'(?m)^[ \t]*val liquid = .*$', dashboard)
if liquid_match is None:
    raise SystemExit("Dashboard shared Liquid Glass condition is missing.")
liquid_line = liquid_match.group(0)
if 'currentTab == "features"' not in liquid_line:
    if 'currentTab == "versions" ||' not in liquid_line:
        raise SystemExit("Cannot safely enable the blurred user wallpaper for BL-Features.")
    liquid_line = liquid_line.replace(
        'currentTab == "versions" ||',
        'currentTab == "versions" || currentTab == "features" ||',
        1
    )
dashboard = dashboard[:liquid_match.start()] + liquid_line + dashboard[liquid_match.end():]

if 'LocalGlassBackdrop provides (if (liquid) blurBackdrop else null)' not in dashboard:
    raise SystemExit("BL-Features is not hosted by Dashboard's shared glass backdrop.")
if "R.drawable.bounty_background_secondary" not in dashboard:
    raise SystemExit("The user's secondary wallpaper is missing from Dashboard.")
if len(list(route_re.finditer(dashboard))) != 1:
    raise SystemExit("Dashboard must have exactly one BL-Features route.")
dashboard_path.write_text(dashboard, encoding="utf-8")

print(
    "BOUNTY Launcher 1.2.01: BL-Features and its in-game HUD use shared Home Liquid Glass; "
    "the page uses the shared blurred user wallpaper, white glass cards, controls and preview. "
    "System sensor probes run on Dispatchers.IO. The Features route is explicitly inside "
    "the common Dashboard composition and participates in the blur path. No APK was built."
)
