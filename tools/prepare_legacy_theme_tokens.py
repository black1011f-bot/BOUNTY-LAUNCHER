#!/usr/bin/env python3
"""Normalize current Versions glass colors to ARGB literals for the historical 1.0.41 migration."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "third_party/AmberLauncher/app/src/main/java/com/israadev/nuxlauncher/ui/screens/BLVersionsScreen.kt"

VALUES = {
    # These ARGB literals are the nearest 8-bit equivalents of the existing Color.White.copy() values.
    "BLVBgPanel": "0x1AFFFFFF",      # alpha 0.10
    "BLVCard": "0x1CFFFFFF",         # alpha 0.11
    "BLVCardActive": "0x2EFFFFFF",   # alpha 0.18
    "BLVBorder": "0x57FFFFFF",       # alpha 0.34
    "BLVText": "0xFFFFFFFF",
    "BLVMuted": "0xBDFFFFFF",       # alpha 0.74
    "BLVSoft": "0xE0FFFFFF",         # alpha 0.88
    "BLVAccent": "0x33FFFFFF",       # alpha 0.20
    "BLVDark": "0xFF263440",
}

if not SOURCE.is_file():
    raise SystemExit("Generated BLVersionsScreen.kt is missing before the legacy theme migration.")

source = SOURCE.read_text(encoding="utf-8")
for name, argb in VALUES.items():
    pattern = re.compile(rf"(?m)^(private\\s+val\\s+{name}\\s*=\\s*).*$")
    updated, count = pattern.subn(lambda match: match.group(1) + f"Color({argb})", source, count=1)
    if count != 1:
        raise SystemExit(f"Expected exactly one private color token {name} in BLVersionsScreen.kt; found {count}.")
    source = updated

for name, argb in VALUES.items():
    if f"private val {name} = Color({argb})" not in source:
        raise SystemExit(f"Legacy theme compatibility normalization failed for {name}.")

SOURCE.write_text(source, encoding="utf-8")
print("Normalized all nine BLVersionsScreen private color tokens to ARGB literals for patch142.")
