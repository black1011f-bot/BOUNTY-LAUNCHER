#!/usr/bin/env python3
"""BOUNTY CLIENT 0.9.8: rebuild the home screen and install the user's home wallpaper."""
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = "src/main/java/com/israadev/nuxlauncher"

def read(rel: str) -> str:
    path = APP / rel
    if not path.is_file():
        raise SystemExit("0.9.8 required source is missing: " + rel)
    return path.read_text(encoding="utf-8")

def write(rel: str, value: str) -> None:
    path = APP / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value, encoding="utf-8")

# Copy the exact BOUNTY-owned home implementation after the upstream branding patches.
source_home = ROOT / "BL-CLIENT-ANDROID/BLHomeScene.kt"
target_home = APP / JAVA / "ui/screens/BLHomeScene.kt"
if not source_home.is_file() or source_home.stat().st_size < 1000:
    raise SystemExit("BOUNTY 0.9.8 home screen source is missing or incomplete.")
target_home.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(source_home, target_home)

# Confirm the supplied image is a decodable landscape image before Android packages it.
source_background = ROOT / "BL-CLIENT-ANDROID/assets/bl_home_background.webp"
if not source_background.is_file() or source_background.stat().st_size < 5000:
    raise SystemExit("The user's new BOUNTY home background is missing or unexpectedly small.")
try:
    from PIL import Image
    with Image.open(source_background) as image:
        image.verify()
    with Image.open(source_background) as image:
        if image.width < 900 or image.height < 500 or image.width <= image.height:
            raise SystemExit("The BOUNTY home background must be a landscape image of at least 900x500.")
except Exception as exc:
    raise SystemExit("The BOUNTY home background cannot be decoded: " + str(exc))

target_background = APP / "src/main/res/drawable-nodpi/bl_home_background.webp"
target_background.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(source_background, target_background)

# Supply the downloaded-instance list and selection callback to the BOUNTY home.
dashboard_rel = JAVA + "/ui/screens/DashboardScreen.kt"
dashboard = read(dashboard_rel)
anchor = """                        BLHomeScene(
                            instance = selectedInstance,"""
replacement = """                        BLHomeScene(
                            instance = selectedInstance,
                            instances = instances,
                            selectedInstanceId = selectedInstance?.id,
                            onSelectInstance = { selected -> InstanceManager.selectInstance(selected) },"""
if anchor in dashboard:
    dashboard = dashboard.replace(anchor, replacement, 1)
elif "onSelectInstance = { selected -> InstanceManager.selectInstance(selected) }" not in dashboard:
    raise SystemExit("Dashboard BLHomeScene call anchor was not found.")
write(dashboard_rel, dashboard)

# Guard the requested layout against accidental reintroduction of the old main-page blocks.
home_text = target_home.read_text(encoding="utf-8")
for forbidden in ("ТВОЯ ИГРА.", "СОСТОЯНИЕ ИГРЫ", "СОЗДАТЬ НОВУЮ СБОРКУ", "УПРАВЛЕНИЕ</"):
    if forbidden in home_text:
        raise SystemExit("Old home-page element remains: " + forbidden)
# The BOUNTY 1.1.0 home uses the shared looping video layer; a static background
# drawable is intentionally no longer referenced by the home screen.
for required in ("УСТАНОВЛЕННЫЕ ВЕРСИИ", "Добавить версию",
                 "Моды и текстурпаки", "HomeHamburgerButton", "HomeInstalledVersionRow"):
    if required not in home_text:
        raise SystemExit("Required new home-page element is missing: " + required)

print("BOUNTY CLIENT 0.9.8 home layout applied: new landscape wallpaper, installed versions, Play/Add-ons buttons, compact menu and skin profile.")
