#!/usr/bin/env python3
"""BOUNTY CLIENT 1.0.45 version step. BOUNTY TOOLS has been removed."""
from pathlib import Path
import os
import re

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"

if os.environ.get("GITHUB_REF_NAME", "") != "bl-client-1.0.44-mineutils-test":
    raise SystemExit("Refusing to apply the isolated TEST version step outside its branch.")

version_file = ROOT / "BL_CLIENT_VERSION"
version_file.write_text("1.0.45\n", encoding="utf-8")

gradle_path = APP / "build.gradle.kts"
gradle = gradle_path.read_text(encoding="utf-8")
gradle, count = re.subn(
    r"(?m)^(\s*versionCode\s*=\s*)\d+\s*$",
    r"\g<1>1000045",
    gradle
)
if count != 1:
    raise SystemExit("Expected exactly one Gradle versionCode assignment.")
gradle = gradle.replace('?: "1.0.43"', '?: "1.0.45"')
if '?: "1.0.45"' not in gradle:
    raise SystemExit("Could not set Gradle versionName to 1.0.45.")
if "BLMineUtilsScreen" in gradle:
    raise SystemExit("Unexpected MineUtils build reference found in Gradle.")
gradle_path.write_text(gradle, encoding="utf-8")

print("BOUNTY CLIENT 1.0.45 version metadata applied; BOUNTY TOOLS screen and menu route are no longer installed.")
