#!/usr/bin/env python3
"""Finalize the user-visible New World Craft (NWC) Android branding for 1.2.02."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java"
RES = APP / "src/main/res"
STRINGS_FILES = sorted(p for p in RES.rglob("strings.xml") if re.search(r'<string\s+name="app_name"', p.read_text(encoding="utf-8")))
MANIFEST = APP / "src/main/AndroidManifest.xml"

if not APP.is_dir() or not JAVA.is_dir() or not RES.is_dir():
    raise SystemExit("Android app source/resources are missing before NWC branding.")

# Keep the existing applicationId and internal Kotlin package names so 1.2.02
# stays compatible with the launcher installation/update channel. Change only
# human-visible string literals and Android labels.
REPLACEMENTS = (
    ("BOUNTY CLIENT  •  ARM64", "NWC  •  ARM64"),
    ("BOUNTY CLIENT • ARM64", "NWC • ARM64"),
    ("BOUNTY LAUNCHER  •  ARM64", "NWC  •  ARM64"),
    ("BOUNTY LAUNCHER • ARM64", "NWC • ARM64"),
    ("BOUNTY CLIENT", "NEW WORLD CRAFT"),
    ("BOUNTY LAUNCHER", "NEW WORLD CRAFT"),
    ("BOUNTY Launcher", "New World Craft"),
    ("BOUNTY Client", "New World Craft"),
    ("Bounty Client", "New World Craft"),
    ("Bounty Launcher", "New World Craft"),
    ("AmberLauncher", "New World Craft"),
    ("BL-Client", "NWC"),
    ("CLIENT  /  MINECRAFT JAVA", "NEW WORLD CRAFT  /  MINECRAFT JAVA"),
    ("CLIENT / MINECRAFT JAVA", "NEW WORLD CRAFT / MINECRAFT JAVA"),
    ("LAUNCHER  /  MINECRAFT JAVA", "NEW WORLD CRAFT  /  MINECRAFT JAVA"),
    ("LAUNCHER / MINECRAFT JAVA", "NEW WORLD CRAFT / MINECRAFT JAVA"),
)

def rewrite_visible_text(value: str) -> str:
    for old, new in REPLACEMENTS:
        value = value.replace(old, new)
    # Replace the standalone legacy word, never internal keys such as BOUNTY_CLIENT.
    value = re.sub(r"\\bBOUNTY\\b", "NWC", value)
    # Use the compact brand on narrow status/footer labels.
    value = value.replace("NEW WORLD CRAFT  •  ARM64", "NWC  •  ARM64")
    value = value.replace("NEW WORLD CRAFT • ARM64", "NWC • ARM64")
    return value

def kotlin_literal(match: re.Match[str]) -> str:
    token = match.group(0)
    return '"' + rewrite_visible_text(token[1:-1]) + '"'

changed_files = []
for path in JAVA.rglob("*.kt"):
    source = path.read_text(encoding="utf-8")
    updated = re.sub(r'"(?:\\.|[^"\\])*"', kotlin_literal, source)
    if updated != source:
        path.write_text(updated, encoding="utf-8")
        changed_files.append(str(path.relative_to(ROOT)))

for path in RES.rglob("*.xml"):
    source = path.read_text(encoding="utf-8")
    updated = rewrite_visible_text(source)
    if updated != source:
        path.write_text(updated, encoding="utf-8")
        changed_files.append(str(path.relative_to(ROOT)))

if not STRINGS_FILES:
    raise SystemExit("No Android strings.xml files were found.")
for path in STRINGS_FILES:
    source = path.read_text(encoding="utf-8")
    app_name = re.compile(r'(<string\s+name="app_name"[^>]*>).*?(</string>)', re.DOTALL)
    updated, count = app_name.subn(r"\g<1>New World Craft\g<2>", source, count=1)
    if count != 1:
        raise SystemExit(f"Expected one app_name resource in {path}, found {count}.")
    if not re.search(r'<string\s+name="app_short_name"[^>]*>', updated):
        updated = updated.replace(
            "</resources>",
            '    <string name="app_short_name">NWC</string>\n</resources>'
        )
    else:
        updated = re.sub(
            r'(<string\s+name="app_short_name"[^>]*>).*?(</string>)',
            r"\g<1>NWC\g<2>",
            updated,
            count=1,
            flags=re.DOTALL,
        )
    path.write_text(updated, encoding="utf-8")

if not MANIFEST.is_file():
    raise SystemExit("AndroidManifest.xml is missing.")
manifest = MANIFEST.read_text(encoding="utf-8")
manifest = rewrite_visible_text(manifest)
# Ensure all secondary launcher shortcuts shown by Android's file picker use NWC.
MANIFEST.write_text(manifest, encoding="utf-8")

# Verify application label, short form, manifest labels, and user-visible Kotlin
# literals before Gradle packages the application.
for path in STRINGS_FILES:
    source = path.read_text(encoding="utf-8")
    if not re.search(r'<string\s+name="app_name"[^>]*>New World Craft</string>', source):
        raise SystemExit(f"Full NWC app label is not set in {path}.")
    if not re.search(r'<string\s+name="app_short_name"[^>]*>NWC</string>', source):
        raise SystemExit(f"Short NWC label is not set in {path}.")

old_terms = ("BOUNTY CLIENT", "BOUNTY LAUNCHER", "Bounty Launcher", "Bounty Client", "AmberLauncher", "BL-Client")
for path in JAVA.rglob("*.kt"):
    source = path.read_text(encoding="utf-8")
    for literal in re.findall(r'"(?:\\.|[^"\\])*"', source):
        for old in old_terms:
            if old in literal:
                raise SystemExit(f"Old visible brand {old!r} remains in {path.relative_to(ROOT)}: {literal[:160]}")

for old in ("AmberLauncher — Mod", "AmberLauncher — Modpack", "AmberLauncher — Resource Pack", "AmberLauncher — Shaderpack"):
    if old in manifest:
        raise SystemExit(f"Old Android component label remains in manifest: {old}")

print("New World Craft branding applied: full name 'New World Craft', short name 'NWC'.")
print("Launcher display name, app shortcuts and in-app visible brand strings verified.")
print("Android applicationId/internal package names preserved for update compatibility.")
print(f"Updated {len(set(changed_files))} source/resource files.")
