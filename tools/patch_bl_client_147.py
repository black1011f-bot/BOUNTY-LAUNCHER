#!/usr/bin/env python3
"""BOUNTY CLIENT 1.0.45 test patch: immersive MineUtils web tools section."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher"

def read(path):
    p = JAVA / path
    if not p.is_file():
        raise SystemExit("Missing Android source: " + path)
    return p.read_text(encoding="utf-8")

def write(path, content):
    p = JAVA / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")

def once(source, old, new, label):
    count = source.count(old)
    if count == 0 and new in source:
        return source
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one anchor, found {count}")
    return source.replace(old, new, 1)

# Install the native Compose screen after the existing 1.0.43 patch chain.
source = ROOT / "BL-CLIENT-ANDROID/BLMineUtilsScreen.kt"
if not source.is_file():
    raise SystemExit("BLMineUtilsScreen.kt is missing")
target = JAVA / "ui/screens/BLMineUtilsScreen.kt"
target.parent.mkdir(parents=True, exist_ok=True)
target.write_text(source.read_text(encoding="utf-8"), encoding="utf-8")

# Add a dedicated route to the launcher navigation menu.
chrome_path = JAVA / "ui/screens/BLLauncherChrome.kt"
chrome = chrome_path.read_text(encoding="utf-8")
chrome = once(
    chrome,
    '    BLQuickNavItem("BL-Features", "features"),\n',
    '    BLQuickNavItem("BL-Features", "features"),\n    BLQuickNavItem("BOUNTY TOOLS", "mineutils"),\n',
    "MineUtils navigation item"
)
chrome_path.write_text(chrome, encoding="utf-8")

# Open MineUtils as its own immersive full-screen section.
dashboard_path = JAVA / "ui/screens/DashboardScreen.kt"
dashboard = dashboard_path.read_text(encoding="utf-8")
route = '"mineutils" -> BLMineUtilsScreen(onNavigateBack = { currentTab = "home" }, modifier = Modifier.fillMaxSize())'
if route not in dashboard:
    pattern = re.compile(r'(?m)^(\s*)else -> SettingsScreen\(')
    dashboard, count = pattern.subn(
        lambda m: m.group(1) + route + "\n" + m.group(1) + "else -> SettingsScreen(",
        dashboard,
        count=1
    )
    if count != 1:
        raise SystemExit("Could not locate DashboardScreen route switch for MineUtils")
dashboard_path.write_text(dashboard, encoding="utf-8")

# Version this isolated test build; stable release and 1.0.43 test branch stay unchanged.
(ROOT / "BL_CLIENT_VERSION").write_text("1.0.45\n", encoding="utf-8")
gradle_path = APP / "build.gradle.kts"
gradle = gradle_path.read_text(encoding="utf-8")
gradle, count = re.subn(r"(?m)^(\s*versionCode\s*=\s*)\d+\s*$", r"\g<1>1000045", gradle)
if count != 1:
    raise SystemExit("Expected exactly one Gradle versionCode assignment")
gradle = gradle.replace('?: "1.0.43"', '?: "1.0.45"')
if "1.0.45" not in gradle:
    raise SystemExit("Could not update Gradle versionName to 1.0.45")
gradle_path.write_text(gradle, encoding="utf-8")

print("BOUNTY CLIENT 1.0.45 TEST: fullscreen landscape BOUNTY TOOLS with embedded Chunkbase and MineUtils, Dark Glass 5 controls, navigation, uploads and downloads.")
