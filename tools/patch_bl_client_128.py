#!/usr/bin/env python3
"""BOUNTY CLIENT 1.0.30: integrate the built-in local BL-Aim Lab mouse test."""
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher"

def read(path: Path) -> str:
    if not path.is_file():
        raise SystemExit("Required BL-Aim Lab integration source is missing: " + str(path))
    return path.read_text(encoding="utf-8")

def write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")

# 1. Copy the complete BOUNTY-owned Compose screen into the Android client.
screen_source = ROOT / "BL-CLIENT-ANDROID/BLAimLabScreen.kt"
screen_target = JAVA / "ui/screens/BLAimLabScreen.kt"
screen = read(screen_source)
for token in (
    "fun BLAimLabScreen(",
    "PointerType.Mouse",
    "latestMouseMove",
    "latestMouseClick",
    "ПУТЬ МЫШИ",
    "Генератор блочной Minecraft-арены и автоматический запуск одиночного мира пока не подключены."
):
    if token not in screen:
        raise SystemExit("BL-Aim Lab screen is missing required behavior or honest status text: " + token)
shutil.copy2(screen_source, screen_target)

# 2. Ensure the shared hamburger contains the Aim Lab item and maps its label to a real route.
chrome_path = JAVA / "ui/screens/BLLauncherChrome.kt"
chrome = read(chrome_path)
item = 'BLQuickNavItem("Aim Lab", "aimlab", Icons.Outlined.GpsFixed)'
if item not in chrome:
    anchor = '    BLQuickNavItem("Прицел", "crosshair", Icons.Outlined.Adjust),\n'
    if chrome.count(anchor) != 1:
        raise SystemExit("Could not locate the Crosshair item in the shared hamburger.")
    chrome = chrome.replace(anchor, anchor + "    " + item + ",\n", 1)

route = '    "Aim Lab" -> "aimlab"\n'
if route not in chrome:
    anchor = '    "Прицел" -> "crosshair"\n'
    if chrome.count(anchor) != 1:
        raise SystemExit("Could not locate the Crosshair route in the hamburger mapper.")
    chrome = chrome.replace(anchor, anchor + route, 1)
write(chrome_path, chrome)

# 3. Connect the route to DashboardScreen, the same navigation stack used by all sections.
dashboard_path = JAVA / "ui/screens/DashboardScreen.kt"
dashboard = read(dashboard_path)
route_block = '''                            "aimlab" -> BLAimLabScreen(
                                onNavigateBack = { currentTab = "home" },
                                modifier = Modifier.fillMaxSize()
                            )
'''
anchor = '                            "mods" -> ModsScreen(\n'
if '"aimlab" -> BLAimLabScreen(' not in dashboard:
    if dashboard.count(anchor) != 1:
        raise SystemExit("Could not safely locate the DashboardScreen route insertion point.")
    dashboard = dashboard.replace(anchor, route_block + anchor, 1)
if dashboard.count('"aimlab" -> BLAimLabScreen(') != 1:
    raise SystemExit("DashboardScreen must contain exactly one Aim Lab route.")
write(dashboard_path, dashboard)

# 4. Final integration assertions.
chrome = read(chrome_path)
dashboard = read(dashboard_path)
if item not in chrome or route not in chrome:
    raise SystemExit("Aim Lab is not connected to the shared hamburger navigation.")
if '"aimlab" -> BLAimLabScreen(' not in dashboard or "BLAimLabScreen(" not in screen_target.read_text(encoding="utf-8"):
    raise SystemExit("Aim Lab navigation does not lead to the implemented screen.")
print("BOUNTY CLIENT 1.0.30: BL-Aim Lab added to the hamburger and DashboardScreen; local physical-mouse test is connected.")
