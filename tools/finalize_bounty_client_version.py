#!/usr/bin/env python3
"""Restore the public 1.2.01 version after replaying the historical 1.0.x migrations."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
VERSION_FILE = ROOT / "BL_CLIENT_VERSION"
GRADLE_FILE = APP / "build.gradle.kts"
TARGET_VERSION = "1.2.01"
TARGET_VERSION_CODE = 1_002_001

if not VERSION_FILE.is_file() or VERSION_FILE.read_text(encoding="utf-8").strip() not in {"1.2.0", TARGET_VERSION}:
    found = VERSION_FILE.read_text(encoding="utf-8").strip() if VERSION_FILE.is_file() else "<missing>"
    raise SystemExit(f"Expected the legacy migration chain to finish at 1.2.0, found {found!r}")
if not GRADLE_FILE.is_file():
    raise SystemExit(f"Android Gradle file is missing: {GRADLE_FILE}")

gradle = GRADLE_FILE.read_text(encoding="utf-8")
if 'applicationIdSuffix = ".featuretest"' not in gradle:
    raise SystemExit("Refusing to finalize version metadata outside the isolated feature-test package.")

version_code_matches = list(re.finditer(r"(?m)^(\s*versionCode\s*=\s*)(\d+)(\s*)$", gradle))
if len(version_code_matches) != 1:
    raise SystemExit(f"Expected exactly one Gradle versionCode, found {len(version_code_matches)}")
match = version_code_matches[0]
current_code = int(match.group(2))
if current_code not in {1_002_000, TARGET_VERSION_CODE}:
    raise SystemExit(f"Expected versionCode 1002000 before 1.2.01, found {current_code}")
if current_code != TARGET_VERSION_CODE:
    gradle = gradle[:match.start()] + match.group(1) + str(TARGET_VERSION_CODE) + match.group(3) + gradle[match.end():]

# Gradle's versionName expression spans two lines: the environment-variable
# expression is on the first line and its 1.2.x fallback is on the next one.
version_name_matches = list(re.finditer(
    r'(?ms)^(\s*versionName\s*=.*?^\s*\?:\s*")([^"]+)(".*?$)',
    gradle
))
if len(version_name_matches) != 1:
    raise SystemExit(f"Expected exactly one Gradle versionName fallback, found {len(version_name_matches)}")
match = version_name_matches[0]
if match.group(2) not in {"1.2.0", TARGET_VERSION}:
    raise SystemExit(f"Expected versionName 1.2.0 before 1.2.01, found {match.group(2)!r}")
if match.group(2) != TARGET_VERSION:
    gradle = gradle[:match.start()] + match.group(1) + TARGET_VERSION + match.group(3) + gradle[match.end():]

if f"versionCode = {TARGET_VERSION_CODE}" not in gradle or f'?: "{TARGET_VERSION}"' not in gradle:
    raise SystemExit("Could not verify final 1.2.01 Android version metadata.")

GRADLE_FILE.write_text(gradle, encoding="utf-8")
VERSION_FILE.write_text(TARGET_VERSION + "\n", encoding="utf-8")
print(f"Final Android version metadata restored: {TARGET_VERSION} (versionCode {TARGET_VERSION_CODE}).")
