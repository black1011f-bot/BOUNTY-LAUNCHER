#!/usr/bin/env python3
"""BOUNTY Launcher 1.2.01: apply Home-matched Liquid Glass to the Versions workspace."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher"
UI = JAVA / "ui/screens"
CUSTOM = ROOT / "BL-CLIENT-ANDROID"


def require(path: Path) -> str:
    if not path.is_file():
        raise SystemExit(f"Required source is missing: {path}")
    return path.read_text(encoding="utf-8")


# Copy the reviewed source only after the legacy global style patches have completed.
# This keeps the Versions page on the same translucent-white Home glass material.
source_path = CUSTOM / "BLVersionsScreen.kt"
target_path = UI / "BLVersionsScreen.kt"
source = require(source_path)

required_source = (
    "private val BLVText = Color.White",
    "private fun BLVSelectedVersionCard(",
    "private fun BLVSearchField(",
    "private fun BLVFilterChip(",
    "private fun BLVInstallChip(",
    "private fun BLVVersionCard(",
    "private fun BLVEmptyPanel(",
    ".blHomeGlass(",
    'textStyle = TextStyle(color = BLVText',
    'colors = ButtonDefaults.buttonColors(containerColor = Color.Transparent, contentColor = Color.White)',
)
for token in required_source:
    if token not in source:
        raise SystemExit("Versions Liquid Glass source is missing: " + token)

if "BLWinterVersionsBackground(Modifier.fillMaxSize())" in source:
    raise SystemExit("Versions still draws its old opaque winter canvas over the user wallpaper.")
if "0f to Color(0xA600050A)" in source or "1f to Color(0xB800050A)" in source:
    raise SystemExit("Versions still draws the old dark full-screen scrim.")
glass_count = source.count(".blHomeGlass(")
if glass_count < 14:
    raise SystemExit(f"Expected Home-style glass on the Versions controls and cards; found {glass_count} surfaces.")

home_scene = require(UI / "BLHomeScene.kt")
if "internal fun Modifier.blHomeGlass(" not in home_scene:
    raise SystemExit("Shared Home glass material is unavailable to the Versions screen.")

dashboard_path = UI / "DashboardScreen.kt"
dashboard = require(dashboard_path)
if 'val liquid = (currentTab == "home" || currentTab == "versions" || AmberUi.style == AmberStyle.LIQUID)' not in dashboard:
    raise SystemExit("Dashboard does not prepare the blurred wallpaper backdrop for the Versions tab.")
if "R.drawable.bounty_background_secondary" not in dashboard or 'if (currentTab != "home")' not in dashboard:
    raise SystemExit("Dashboard does not place the user's secondary wallpaper behind non-Home sections.")

resources = APP / "src/main/res/drawable-nodpi"
for filename in ("bounty_background_primary.webp", "bounty_background_secondary.webp"):
    path = resources / filename
    if not path.is_file() or path.stat().st_size <= 0:
        raise SystemExit(f"The user's wallpaper asset is missing: {path}")

# Connect the existing "Версии" navigation item to the actual Versions page.
# This route was missing from the upstream Dashboard switch, so the menu item could
# otherwise fall through to SettingsScreen instead of showing the designed workspace.
dashboard_path = UI / "DashboardScreen.kt"
dashboard = require(dashboard_path)
if '"versions" -> BLVersionsPage(' not in dashboard:
    route = """                            "versions" -> BLVersionsPage(
                                instances = instances,
                                selectedId = selectedInstance?.id,
                                onSelect = { version -> InstanceManager.selectInstance(version) },
                                onCreate = { currentTab = "create_instance" },
                                onEdit = { version ->
                                    InstanceManager.selectInstance(version)
                                    showEditInstanceDialog = true
                                },
                                onPlay = { version -> startInstance(version) },
                                onDelete = { version -> instanceToDelete = version },
                                onNavigateBack = { currentTab = "home" },
                                modifier = Modifier.fillMaxSize()
                            )
"""
    route_anchor = '                            "mods" -> ModsScreen('
    if dashboard.count(route_anchor) != 1:
        raise SystemExit("Could not locate the Dashboard route insertion point for Versions.")
    if "showEditInstanceDialog" not in dashboard or "instanceToDelete" not in dashboard or "startInstance" not in dashboard:
        raise SystemExit("Dashboard is missing an existing version edit, delete, or launch callback.")
    dashboard = dashboard.replace(route_anchor, route + route_anchor, 1)
elif dashboard.count('"versions" -> BLVersionsPage(') != 1:
    import re
    occurrences = list(re.finditer(r'"versions"\s*->\s*BLVersionsPage\s*\(', dashboard))
    for occurrence_index, occurrence in enumerate(occurrences, 1):
        line_no = dashboard.count("\n", 0, occurrence.start()) + 1
        context_start = max(0, dashboard.rfind("\n", 0, occurrence.start() - 240))
        context_end = dashboard.find("\n", occurrence.start() + 500)
        print(f"Versions route occurrence {occurrence_index} at line {line_no}:")
        print(dashboard[context_start:context_end if context_end >= 0 else occurrence.start() + 900])
    raise SystemExit(f"Dashboard contains {len(occurrences)} Versions routes; see generated source contexts above.")
if 'onNavigateBack = { currentTab = "home" }' not in dashboard:
    raise SystemExit("Versions route does not return to Home.")
dashboard_path.write_text(dashboard, encoding="utf-8")

target_path.parent.mkdir(parents=True, exist_ok=True)
target_path.write_text(source, encoding="utf-8")

print(
    "BOUNTY Launcher 1.2.01: Versions page now uses the same white translucent Home glass, "
    "the shared blurred user wallpaper, clear text, reflective borders and transparent buttons. "
    "No APK was built."
)
