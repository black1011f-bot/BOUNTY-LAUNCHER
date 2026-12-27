#!/usr/bin/env python3
"""BL-Client 1.0.47 release identity/version step; keep production package and label."""
from pathlib import Path
import re
ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
version_file = ROOT / "BL_CLIENT_VERSION"
if version_file.read_text(encoding="utf-8").strip() != "1.0.46":
    raise SystemExit("Expected BL_CLIENT_VERSION 1.0.46 before release patch 1.0.47.")
gradle_path = APP / "build.gradle.kts"
gradle = gradle_path.read_text(encoding="utf-8")
if 'applicationId = "com.bountygaming.blclient"' not in gradle:
    raise SystemExit("Stable BL-Client applicationId is missing.")
if 'applicationId = "com.bountygaming.blclient.test"' in gradle:
    raise SystemExit("Refusing to ship a TEST package as a stable release.")
gradle, count = re.subn(r"(?m)^(\s*versionCode\s*=\s*)1000046\s*$", r"\g<1>1000047", gradle)
if count == 0 and "versionCode = 1000047" not in gradle:
    raise SystemExit("Could not bump stable versionCode to 1000047.")
gradle = gradle.replace('?: "1.0.46"', '?: "1.0.47"')
if '?: "1.0.47"' not in gradle:
    raise SystemExit("Could not set stable versionName to 1.0.47.")
gradle_path.write_text(gradle, encoding="utf-8")
strings_path = APP / "src/main/res/values/strings.xml"
strings = strings_path.read_text(encoding="utf-8")
if '<string name="app_name">BL-Client</string>' not in strings:
    raise SystemExit("Stable launcher label must be BL-Client.")
version_file.write_text("1.0.47\n", encoding="utf-8")
print("BL-Client 1.0.47 release identity verified; production package retained.")
