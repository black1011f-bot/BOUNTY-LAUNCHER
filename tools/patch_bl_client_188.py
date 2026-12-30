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

target_path.parent.mkdir(parents=True, exist_ok=True)
target_path.write_text(source, encoding="utf-8")

print(
    "BOUNTY Launcher 1.2.01: Versions page now uses the same white translucent Home glass, "
    "the shared blurred user wallpaper, clear text, reflective borders and transparent buttons. "
    "No APK was built."
)
