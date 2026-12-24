#!/usr/bin/env python3
"""BOUNTY CLIENT 1.0.2: dedicated Java graphics screen and options.txt integration."""
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = "src/main/java/com/israadev/nuxlauncher"

def read(rel: str) -> str:
    path = APP / rel
    if not path.is_file():
        raise SystemExit("1.0.2 required source is missing: " + rel)
    return path.read_text(encoding="utf-8")

def write(rel: str, value: str) -> None:
    path = APP / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value, encoding="utf-8")

def once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count == 0 and new in source:
        return source
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one anchor, found {count}")
    return source.replace(old, new, 1)

# A. Install the separate graphics page and its persisted Java options model.
for source_name, target_rel in (
    ("BLGraphicsSettingsScreen.kt", JAVA + "/ui/screens/BLGraphicsSettingsScreen.kt"),
    ("BLGraphicsPrefs.kt", JAVA + "/core/settings/BLGraphicsPrefs.kt"),
):
    source = ROOT / "BL-CLIENT-ANDROID" / source_name
    if not source.is_file() or source.stat().st_size < 1000:
        raise SystemExit("Missing or incomplete BOUNTY graphics source: " + source_name)
    target = APP / target_rel
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)

# B. Add a dedicated route beside FPS; do not merge graphics and performance settings.
dashboard_rel = JAVA + "/ui/screens/DashboardScreen.kt"
dashboard = read(dashboard_rel)
route = '''                            "graphics" -> BLGraphicsSettingsScreen(
                                onNavigateBack = { currentTab = "home" },
                                modifier = Modifier.fillMaxSize()
                            )
'''
anchor = '                            "fps" -> BLFpsSettingsScreen('
if route.strip() not in dashboard:
    dashboard = once(dashboard, anchor, route + anchor, "dedicated Graphics route")
write(dashboard_rel, dashboard)

# C. Apply user-selected graphics options after the launcher's low-end defaults, before Minecraft reads options.txt.
game_rel = "src/main/java/com/israadev/nuxlauncher/GameActivity.kt"
game = read(game_rel)
imp = "import com.israadev.nuxlauncher.core.settings.BLGraphicsPrefs"
if imp not in game:
    game = once(
        game,
        "import com.israadev.nuxlauncher.core.game.MCOptions\n",
        "import com.israadev.nuxlauncher.core.game.MCOptions\n" + imp + "\n",
        "graphics preferences import"
    )
game = once(
    game,
    '''                    set("overrideWidth", "$targetWidth")''',
    '''                    BLGraphicsPrefs.applyToOptions(this@GameActivity) { key, value ->
                        MCOptions.set(key, value)
                    }

                    set("overrideWidth", "$targetWidth")''',
    "apply graphics preferences after automatic mobile options"
)
write(game_rel, game)

# D. Add the Graphics page to the existing landscape navigation rail.
chrome_rel = JAVA + "/ui/screens/BLLauncherChrome.kt"
chrome = read(chrome_rel)
rail_item = '        MobileNavItem("Графика", "graphics", Icons.Outlined.Tune),\n'
rail_anchor = '        MobileNavItem("FPS", "fps", Icons.Outlined.Speed),\n'
if rail_item.strip() not in chrome:
    chrome = once(chrome, rail_anchor, rail_anchor + rail_item, "Graphics navigation item")
write(chrome_rel, chrome)

# E. Copy the updated English dictionary used by Tr for the client-owned Russian labels.
en_source = ROOT / "BL-CLIENT-ANDROID/assets/bl_en_ui.tsv"
if not en_source.is_file():
    raise SystemExit("English UI dictionary source is missing.")
en_target = APP / "src/main/assets/bl_en_ui.tsv"
en_target.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(en_source, en_target)

# F. Guard that the user-facing menu and the actual Java options path are connected.
home = read(JAVA + "/ui/screens/BLHomeScene.kt")
chrome = read(JAVA + "/ui/screens/BLLauncherChrome.kt")
# The current BOUNTY home uses the shared animated hamburger menu, not the legacy
# HomeMenuRow list. Validate the real route in the dashboard and the shared nav API.
for required in (
    "BLNavigationMenu(",
    "onNavigate = onNavigate",
):
    if required not in home:
        raise SystemExit("Shared BOUNTY home navigation is incomplete: " + required)
if not any(token in chrome for token in (
    'MobileNavItem("FPS", "fps"',
    'MobileNavItem("Графика", "graphics"',
    'BLQuickNavItem("FPS", "fps"',
    'BLQuickNavItem("Графика", "graphics"',
)):
    raise SystemExit("Shared hamburger menu has no FPS/Graphics destination.")
for required in (
    '"graphics" -> BLGraphicsSettingsScreen(',
    "BLGraphicsPrefs.applyToOptions(this@GameActivity)",
    'setOption("renderDistance"',
    'setOption("simulationDistance"',
    'setOption("graphicsPreset"',
    'setOption("renderClouds"',
    'setOption("particles"',
    'setOption("entityShadows"',
):
    haystack = dashboard + "\n" + game + "\n" + read(JAVA + "/core/settings/BLGraphicsPrefs.kt")
    if required not in haystack:
        raise SystemExit("Graphics integration is incomplete: " + required)

print("BL-Client 1.0.2: dedicated Graphics page, adaptive presets, Java options.txt application, and navigation integration applied.")
