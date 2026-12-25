#!/usr/bin/env python3
"""BOUNTY CLIENT 1.0.6: consolidate graphics and performance controls in FPS."""
from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = "src/main/java/com/israadev/nuxlauncher"

def read(rel: str) -> str:
    path = APP / rel
    if not path.is_file():
        raise SystemExit("1.0.6 required source is missing: " + rel)
    return path.read_text(encoding="utf-8")

def write(rel: str, value: str) -> None:
    path = APP / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value, encoding="utf-8")

# Install the combined FPS + Graphics screen and updated phone-first preferences.
for source_name, target_rel in (
    ("BLFpsSettingsScreen.kt", JAVA + "/ui/screens/BLFpsSettingsScreen.kt"),
    ("BLGraphicsPrefs.kt", JAVA + "/core/settings/BLGraphicsPrefs.kt"),
):
    source = ROOT / "BL-CLIENT-ANDROID" / source_name
    if not source.is_file() or source.stat().st_size < 3000:
        raise SystemExit("Missing or incomplete 1.0.6 source: " + source_name)
    target = APP / target_rel
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)

# Route both legacy destinations to the same unified screen.
dashboard_rel = JAVA + "/ui/screens/DashboardScreen.kt"
dashboard = read(dashboard_rel)
old_graphics = '''                            "graphics" -> BLGraphicsSettingsScreen(
                                onNavigateBack = { currentTab = "home" },
                                modifier = Modifier.fillMaxSize()
                            )
'''
new_graphics = '''                            "graphics" -> BLFpsSettingsScreen(
                                onNavigateBack = { currentTab = "home" },
                                modifier = Modifier.fillMaxSize()
                            )
'''
if old_graphics in dashboard:
    dashboard = dashboard.replace(old_graphics, new_graphics, 1)
elif new_graphics not in dashboard:
    raise SystemExit("Could not redirect the old Graphics route to FPS.")
write(dashboard_rel, dashboard)

# Remove the separate Graphics item from the navigation rail; all controls now live in FPS.
chrome_rel = JAVA + "/ui/screens/BLLauncherChrome.kt"
chrome = read(chrome_rel)
chrome, removed = re.subn(
    r'^\s*MobileNavItem\("Графика",\s*"graphics",\s*Icons\.Outlined\.Tune\),\s*\n',
    '',
    chrome,
    count=1,
    flags=re.MULTILINE
)
if removed == 0 and 'MobileNavItem("Графика", "graphics", Icons.Outlined.Tune)' in chrome:
    raise SystemExit("Could not remove the duplicate Graphics navigation item.")
write(chrome_rel, chrome)

# Guard the key integration points before Gradle compilation.
fps = read(JAVA + "/ui/screens/BLFpsSettingsScreen.kt")
prefs = read(JAVA + "/core/settings/BLGraphicsPrefs.kt")
for required in (
    'Text("FPS"',
    'Text("ПРОФИЛЬ ИГРЫ"',
    'config.fpsLimit',
    'config.renderDistance',
    'config.graphicsPreset',
    'settings.resolutionRatio',
):
    if required not in fps:
        raise SystemExit("Unified FPS screen is missing: " + required)
if not any(marker in fps for marker in (
    'BLGraphicsPrefs.save(context, config)',
    'BLGraphicsPrefs.save(context, updated)',
    'BLGraphicsPrefs.save(context, synced)',
)):
    raise SystemExit("Unified FPS screen must persist and restore the active graphics profile.")
for required in (
    'val fpsLimit: Int',
    'setOption("maxFps"',
    'setOption("renderDistance"',
    'setOption("graphicsMode"',
):
    if required not in prefs:
        raise SystemExit("FPS/Graphics options integration is missing: " + required)
if 'MobileNavItem("Графика", "graphics", Icons.Outlined.Tune)' in chrome:
    raise SystemExit("Separate Graphics navigation item is still present.")

print("BL-Client 1.0.6: unified FPS/Graphics screen, FPS cap, editable presets, and phone-first defaults applied.")
