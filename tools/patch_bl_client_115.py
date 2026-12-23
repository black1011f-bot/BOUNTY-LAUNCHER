#!/usr/bin/env python3
"""BOUNTY CLIENT 1.0.14: remove the left rail and make the BL hamburger the global section navigator."""
from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = "src/main/java/com/israadev/nuxlauncher"

def read(rel: str) -> str:
    path = APP / rel
    if not path.is_file():
        raise SystemExit("1.0.14 required source is missing: " + rel)
    return path.read_text(encoding="utf-8")

def write(rel: str, content: str) -> None:
    path = APP / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")

# A. Install the BOUNTY-owned chrome after the earlier desktop-rail patch stages.
chrome_source = ROOT / "BL-CLIENT-ANDROID/BLLauncherChrome.kt"
if not chrome_source.is_file():
    raise SystemExit("The animated BOUNTY hamburger navigation source is missing.")
chrome = chrome_source.read_text(encoding="utf-8")
for required in (
    "fun BLNavigationMenu(",
    "Icons.Outlined.Menu",
    "slideInHorizontally",
    "slideOutHorizontally",
    "delayMillis = index * 24",
    "private fun BLQuickNavRow("
):
    if required not in chrome:
        raise SystemExit("The animated BL hamburger menu is incomplete: " + required)
for forbidden in (
    "modifier = modifier.fillMaxWidth().height(82.dp)",
    "Navigation rail",
    "Surface("
):
    # The new chrome still uses Surface for its floating hamburger/menu; only forbid
    # a visible sidebar by checking the legacy sidebar function body below.
    pass
sidebar_start = chrome.find("fun BLLauncherSidebar(")
sidebar_end = chrome.find("\n}\n", sidebar_start)
if sidebar_start < 0 or sidebar_end < 0:
    raise SystemExit("The legacy sidebar compatibility function is missing.")
sidebar_body = chrome[sidebar_start:sidebar_end]
if "Surface(" in sidebar_body or "fillMaxWidth()" in sidebar_body:
    raise SystemExit("The old left navigation panel is still rendered.")
chrome_target = APP / JAVA / "ui/screens/BLLauncherChrome.kt"
chrome_target.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(chrome_source, chrome_target)

# B. Remove the sidebar injected by the older branding script from both dashboard branches.
dashboard_rel = JAVA + "/ui/screens/DashboardScreen.kt"
dashboard = read(dashboard_rel)
dashboard, removed_rails = re.subn(
    r'(?ms)^[ \t]*BLLauncherSidebar\(\n[\s\S]*?^[ \t]*\)[ \t]*\n',
    '',
    dashboard
)
if removed_rails < 1:
    raise SystemExit("The injected left navigation panel was not found in DashboardScreen.")
dashboard = re.sub(
    r'(?m)^[ \t]*val blRailWidth = blLauncherSidebarWidth\([^\n]*\)\s*\n',
    '',
    dashboard
)
dashboard = re.sub(r'\s*\+\s*blRailWidth', '', dashboard)
if "BLLauncherSidebar(" in dashboard or "blRailWidth" in dashboard:
    raise SystemExit("A left-panel call or reserved sidebar width remains in DashboardScreen.")

# C. One navigation callback serves the main launcher and the control editor.
callback_anchor = '    val (leftInset, rightInset) = rememberCameraSideInsets()\n'
callback = """    val openBLSection: (String) -> Unit = { route ->
        when (route) {
            "mods" -> {
                modsInitialType = "mods"
                modsBackTab = "home"
                currentTab = "mods"
            }
            "about" -> currentTab = "settings"
            else -> currentTab = route
        }
    }
"""
if "val openBLSection: (String) -> Unit" not in dashboard:
    if dashboard.count(callback_anchor) != 1:
        raise SystemExit("The shared camera inset declaration was not found exactly once.")
    dashboard = dashboard.replace(callback_anchor, callback_anchor + callback, 1)

# The GUI editor is an early-return route, so put the same hamburger over that screen too.
gui_start = dashboard.find('if (currentTab == "gui_editor")')
gui_else = dashboard.find("\n    } else {", gui_start)
if gui_start < 0 or gui_else < 0:
    raise SystemExit("Could not locate the full-screen control editor branch.")
gui_chunk = dashboard[gui_start:gui_else]
if "BLNavigationMenu(" not in gui_chunk:
    box_close = gui_chunk.rfind("\n        }")
    if box_close < 0:
        raise SystemExit("Could not locate the control editor overlay container.")
    gui_menu = """
            BLNavigationMenu(
                currentTab = currentTab,
                modifier = Modifier.align(Alignment.TopEnd)
                    .padding(top = 14.dp, end = 18.dp)
                    .zIndex(90f),
                onNavigate = openBLSection
            )"""
    gui_chunk = gui_chunk[:box_close] + gui_menu + gui_chunk[box_close:]
    dashboard = dashboard[:gui_start] + gui_chunk + dashboard[gui_else:]

# All other sections get the same compact hamburger in the top-right corner.
marker = "// Beberapa partikel efek di atas UI"
menu_overlay = """            if (currentTab != "home") {
                BLNavigationMenu(
                    currentTab = currentTab,
                    modifier = Modifier.align(Alignment.TopEnd)
                        .padding(top = 14.dp, end = 18.dp)
                        .zIndex(90f),
                    onNavigate = openBLSection
                )
            }

"""
if "BLNavigationMenu(" not in dashboard[dashboard.find(marker):] if marker in dashboard else True:
    if dashboard.count(marker) != 1:
        raise SystemExit("Could not locate the dashboard overlay layer for the global menu.")
    dashboard = dashboard.replace(marker, menu_overlay + marker, 1)
if "BLNavigationMenu(" not in dashboard:
    raise SystemExit("The global hamburger was not connected to the dashboard.")
if "blRailWidth" in dashboard or "BLLauncherSidebar(" in dashboard:
    raise SystemExit("The old sidebar is still referenced after cleanup.")

# Alignment no longer reserves space for the removed navigation panel.
if "startInset = leftInset +" in dashboard:
    raise SystemExit("The home screen still reserves horizontal space for the old rail.")

# Add the zIndex import only when this dashboard revision does not already import it.
if "import androidx.compose.ui.zIndex" not in dashboard:
    dashboard = dashboard.replace(
        "import androidx.compose.ui.Modifier\n",
        "import androidx.compose.ui.Modifier\nimport androidx.compose.ui.zIndex\n",
        1
    )

write(dashboard_rel, dashboard)

# D. Copy the completed English dictionary after older translation stages have copied their versions.
en_source = ROOT / "BL-CLIENT-ANDROID/assets/bl_en_ui.tsv"
if not en_source.is_file():
    raise SystemExit("The English UI dictionary source is missing.")
en_lines = en_source.read_text(encoding="utf-8").splitlines()
menu_translations = [
    ("РАЗДЕЛЫ КЛИЕНТА", "CLIENT SECTIONS"),
    ("Открыть меню", "Open menu"),
    ("Закрыть меню", "Close menu"),
    ("Главная", "Home"),
    ("Версии", "Versions"),
    ("Управление", "Controls"),
    ("Растяг", "Stretch"),
    ("FPS", "FPS"),
    ("Моды и текстурпаки", "Mods & resource packs"),
    ("Аккаунты", "Accounts"),
    ("Прицел", "Crosshair"),
    ("Настройки", "Settings"),
    ("О клиенте", "About client")
]
for key, value in menu_translations:
    replacement = key + "\t" + value
    matches = [i for i, line in enumerate(en_lines) if line.partition("\t")[0] == key]
    if matches:
        en_lines[matches[0]] = replacement
        for index in reversed(matches[1:]):
            del en_lines[index]
    else:
        en_lines.append(replacement)
en_source.write_text("\n".join(en_lines) + "\n", encoding="utf-8")
en_target = APP / "src/main/assets/bl_en_ui.tsv"
en_target.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(en_source, en_target)

# E. Final guards: no visible left rail, one animated hamburger on every non-home route,
# and the existing home hamburger remains the only menu trigger on the home screen.
if "fun BLLauncherSidebar(" not in chrome or "Intentionally empty" not in chrome:
    raise SystemExit("The legacy rail compatibility function is not disabled.")
if "BLNavigationMenu(" not in gui_chunk or "BLNavigationMenu(" not in dashboard:
    raise SystemExit("Not every launcher route has an animated hamburger.")
for key, value in menu_translations:
    if f"{key}\t{value}" not in en_target.read_text(encoding="utf-8"):
        raise SystemExit("Missing English menu translation: " + key)
print("BOUNTY CLIENT 1.0.14: left navigation panel fully removed, animated BL hamburger shared across all sections, RU/EN menu labels installed.")
