#!/usr/bin/env python3
"""BOUNTY CLIENT 1.0.47 TEST: isolate package identity so it installs beside the stable app."""
from pathlib import Path
import os
import re

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"

branch = os.environ.get("GITHUB_REF_NAME", "")
if branch != "bl-client-1.0.44-mineutils-test":
    raise SystemExit(
        "Refusing to apply the side-by-side test package outside "
        "bl-client-1.0.44-mineutils-test (got " + repr(branch) + ")."
    )

version_file = ROOT / "BL_CLIENT_VERSION"
current_version = version_file.read_text(encoding="utf-8").strip()
if current_version != "1.0.46":
    raise SystemExit("Expected BL_CLIENT_VERSION 1.0.46 before isolated test patch, got " + repr(current_version))

gradle_path = APP / "build.gradle.kts"
gradle = gradle_path.read_text(encoding="utf-8")

prod_id = 'applicationId = "com.bountygaming.blclient"'
test_id = 'applicationId = "com.bountygaming.blclient.test"'
if gradle.count(prod_id) == 1:
    gradle = gradle.replace(prod_id, test_id, 1)
elif gradle.count(test_id) != 1:
    raise SystemExit("Expected exactly one BOUNTY CLIENT applicationId anchor.")

gradle, count = re.subn(
    r"(?m)^(\s*versionCode\s*=\s*)1000046\s*$",
    r"\g<1>1000047",
    gradle
)
if count == 0 and "versionCode = 1000047" in gradle:
    pass
elif count != 1:
    raise SystemExit(f"Expected one test versionCode 1000046, found {count}")

if '?: "1.0.46"' in gradle:
    gradle = gradle.replace('?: "1.0.46"', '?: "1.0.47"', 1)
elif '?: "1.0.47"' not in gradle:
    raise SystemExit("Could not update Gradle versionName to 1.0.47")

if test_id not in gradle or prod_id in gradle:
    raise SystemExit("Gradle applicationId is not isolated to the test package.")

strings_path = APP / "src/main/res/values/strings.xml"
strings = strings_path.read_text(encoding="utf-8")
old_label = '<string name="app_name">BL-CLIENT</string>'
new_label = '<string name="app_name">BL-CLIENT TEST</string>'
if old_label in strings:
    strings = strings.replace(old_label, new_label, 1)
elif new_label not in strings:
    raise SystemExit("Could not find the BL-CLIENT application label.")
if strings.count(new_label) != 1:
    raise SystemExit("Expected exactly one BL-CLIENT TEST launcher label.")

gradle_path.write_text(gradle, encoding="utf-8")
strings_path.write_text(strings, encoding="utf-8")
version_file.write_text("1.0.47\n", encoding="utf-8")

# Fail early if any of the intended test-only identity settings drift.
assert 'applicationId = "com.bountygaming.blclient.test"' in gradle
assert "versionCode = 1000047" in gradle
assert '?: "1.0.47"' in gradle
assert new_label in strings

print("BOUNTY CLIENT 1.0.47 TEST: isolated package com.bountygaming.blclient.test (side-by-side install), distinct TEST app label, ARM64 build unchanged.")
