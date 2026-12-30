#!/usr/bin/env python3
"""BL-Client 1.0.37: Dark Glass 5 FPS screen and bidirectional Minecraft settings sync."""
from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = "src/main/java/com/israadev/nuxlauncher"

version_file = ROOT / "BL_CLIENT_VERSION"
version = version_file.read_text(encoding="utf-8").strip()
fps_source = ROOT / "BL-CLIENT-ANDROID/BLFpsSettingsScreen.kt"
fps_target = APP / JAVA / "ui/screens/BLFpsSettingsScreen.kt"

if version == "1.0.37":
    if fps_target.is_file() and "BLFpsGlass" in fps_target.read_text(encoding="utf-8"):
        print("BL-Client 1.0.37 FPS patch already applied.")
        raise SystemExit(0)

if version != "1.0.36":
    raise SystemExit("Expected BL_CLIENT_VERSION 1.0.36, found " + repr(version))

if not fps_source.is_file() or fps_source.stat().st_size < 12000:
    raise SystemExit("FPS Dark Glass source is missing or incomplete.")

source = fps_source.read_text(encoding="utf-8")
required = (
    "private object BLFpsGlass",
    "val Primary = Color.White",
    "val Secondary = Color.White.copy(alpha = 0.74f)",
    "thumbColor = BLFpsGlass.Primary",
    "activeTrackColor = BLFpsGlass.Primary",
    'Typeface.createFromAsset(context.assets, "fonts/Baloo2.ttf")',
    "LaunchedEffect(instance?.id)",
    "SettingsManager.syncFromDisk()",
    "BLGraphicsPrefs.readOptions",
    "BLGraphicsPrefs.writeOptions",
)
for token in required:
    if token not in source:
        raise SystemExit("FPS source verification failed: " + token)

# Patch 1.0.36 installed the Baloo 2 asset and its OFL license. Reuse that exact font.
font_asset = APP / "src/main/assets/fonts/Baloo2.ttf"
if not font_asset.is_file() or font_asset.stat().st_size < 20000:
    raise SystemExit("Baloo 2 font asset from patch 1.0.36 is missing.")

version_file.write_text("1.0.37\n", encoding="utf-8")

gradle_path = APP / "build.gradle.kts"
gradle = gradle_path.read_text(encoding="utf-8")
gradle, changed = re.subn(
    r"(?m)^(\s*versionCode\s*=\s*)\d+\s*$",
    r"\g<1>1000037",
    gradle
)
if changed != 1:
    raise SystemExit("Could not set Gradle versionCode to 1000037.")

lines = gradle.splitlines()
version_line = next(
    (i for i, line in enumerate(lines)
     if 'versionName = System.getenv("AMBER_VERSION_NAME")' in line),
    -1
)
if version_line < 0 or version_line + 1 >= len(lines):
    raise SystemExit("Could not locate Gradle versionName declaration.")
fallback = lines[version_line + 1]
if not fallback.strip().startswith("?:"):
    raise SystemExit("Unexpected Gradle versionName fallback: " + fallback.strip())
indent = fallback[:len(fallback) - len(fallback.lstrip())]
lines[version_line + 1] = indent + '?: "1.0.37"'
gradle_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

fps_target.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(fps_source, fps_target)

target = fps_target.read_text(encoding="utf-8")
for token in required:
    if token not in target:
        raise SystemExit("Copied FPS source verification failed: " + token)

print("BL-Client 1.0.37: FPS Dark Glass 5, Baloo 2, and bidirectional Minecraft options sync applied.")

# Revalidate 1.2.02 build after legacy color-token compatibility diagnostics.

# Revalidate the legacy Versions color-token normalization before APK assembly.

# Revalidate fixed whitespace matching in legacy Versions theme normalization.
