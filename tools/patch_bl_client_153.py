#!/usr/bin/env python3
"""BOUNTY CLIENT 1.0.49 cleanup: remove community-site buttons and BOUNTY TOOLS."""
from pathlib import Path
import os
import re

ROOT = Path(__file__).resolve().parents[1]
JAVA = ROOT / "third_party/AmberLauncher/app/src/main/java/com/israadev/nuxlauncher"

if os.environ.get("GITHUB_REF_NAME", "") != "bl-client-1.0.44-mineutils-test":
    raise SystemExit("Refusing to apply BOUNTY CLIENT 1.0.49 cleanup outside the isolated TEST branch.")

def read(rel: str) -> str:
    path = JAVA / rel
    if not path.is_file():
        raise SystemExit("Required Android source missing: " + rel)
    return path.read_text(encoding="utf-8")

def write(rel: str, data: str) -> None:
    path = JAVA / rel
    path.write_text(data, encoding="utf-8")

def matching_brace(source: str, opening: int) -> int:
    depth, state, i = 0, "code", opening
    while i < len(source):
        ch = source[i]
        nxt = source[i + 1] if i + 1 < len(source) else ""
        if state == "code":
            if ch == '"':
                state = "string"
            elif ch == "'":
                state = "char"
            elif ch == "/" and nxt == "/":
                state = "line"
                i += 1
            elif ch == "/" and nxt == "*":
                state = "block"
                i += 1
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    return i
        elif state == "string":
            if ch == "\\":
                i += 1
            elif ch == '"':
                state = "code"
        elif state == "char":
            if ch == "\\":
                i += 1
            elif ch == "'":
                state = "code"
        elif state == "line":
            if ch == "\n":
                state = "code"
        elif state == "block":
            if ch == "*" and nxt == "/":
                state = "code"
                i += 1
        i += 1
    raise SystemExit("Could not safely match a Kotlin code block.")

# 1) Remove the BOUNTY TOOLS navigation item, route, and compiled screen.
chrome_path = JAVA / "ui/screens/BLLauncherChrome.kt"
chrome = chrome_path.read_text(encoding="utf-8")
chrome = chrome.replace('    BLQuickNavItem("BOUNTY TOOLS", "mineutils"),\n', "")
if "BOUNTY TOOLS" in chrome or '"mineutils"' in chrome or '"MineUtils"' in chrome:
    raise SystemExit("BOUNTY TOOLS navigation entry remains in BLLauncherChrome.")
write("ui/screens/BLLauncherChrome.kt", chrome)

dashboard_path = JAVA / "ui/screens/DashboardScreen.kt"
dashboard = dashboard_path.read_text(encoding="utf-8")
dashboard, route_count = re.subn(
    r'(?m)^\s*"mineutils"\s*->\s*BLMineUtilsScreen\([^\n]*\)\s*\n',
    "",
    dashboard
)
if "BLMineUtilsScreen" in dashboard or '"mineutils"' in dashboard.lower():
    raise SystemExit("BOUNTY TOOLS route remains in DashboardScreen.")
write("ui/screens/DashboardScreen.kt", dashboard)

mineutils_screen = JAVA / "ui/screens/BLMineUtilsScreen.kt"
if mineutils_screen.exists():
    mineutils_screen.unlink()

# 2) Remove the old external-site buttons injected into the Mods page.
mods = read("ui/screens/ModsScreen.kt")
marker = "// External community libraries. Files downloaded there can be imported with the"
if marker in mods:
    marker_pos = mods.index(marker)
    block_token = 'if (mainMode == "browse" && !worldsTab) {'
    block_start = mods.find(block_token, marker_pos)
    if block_start < 0:
        raise SystemExit("Could not locate the old Planet Minecraft/Minecraft Inside Mods buttons.")
    opening = mods.find("{", block_start)
    closing = matching_brace(mods, opening)
    line_start = mods.rfind("\n", 0, marker_pos) + 1
    end = closing + 1
    if end < len(mods) and mods[end] == "\n":
        end += 1
    mods = mods[:line_start] + mods[end:]
elif "PLANET MINECRAFT" in mods or "MINECRAFT INSIDE" in mods:
    raise SystemExit("Legacy external-site buttons remain but their insertion anchor is missing.")

# Remove the two embedded catalog source chips while preserving Modrinth,
# CurseForge, Horizon, and the user's local content.
planet_chip = '        ModsSourceChip(\n            selected = selectedSource == SOURCE_PLANET_MINECRAFT,'
inside_chip = '        ModsSourceChip(\n            selected = selectedSource == SOURCE_MINECRAFT_INSIDE,'
if planet_chip in mods:
    start = mods.index(planet_chip)
    end = mods.find('        ModsSourceChip(\n            selected = localSelected,', start)
    if end < 0 or inside_chip not in mods[start:end]:
        raise SystemExit("Could not isolate both community source chips without touching other catalog buttons.")
    mods = mods[:start] + mods[end:]
elif inside_chip in mods:
    raise SystemExit("Minecraft Inside source chip remains without the Planet Minecraft anchor.")

# Disable the hidden web catalog route as a safeguard for old in-memory selections.
source_block = '''    val showCommunityWebSource = mainMode == "browse" && !ownContentMode && !rustInstance && !worldsTab &&
         (browseSource == SOURCE_PLANET_MINECRAFT || browseSource == SOURCE_MINECRAFT_INSIDE)
     val sourceLabel = when {
         browseSource == SOURCE_PLANET_MINECRAFT -> "Planet Minecraft"
         browseSource == SOURCE_MINECRAFT_INSIDE -> "Minecraft Inside"
         isCurseForge -> "CurseForge"
         rustHorizon -> "Horizon"
         else -> "Modrinth"
     }'''
source_replacement = '''    val showCommunityWebSource = false
     val sourceLabel = if (isCurseForge) "CurseForge" else if (rustHorizon) "Horizon" else "Modrinth"'''
if source_block in mods:
    mods = mods.replace(source_block, source_replacement, 1)
elif "showCommunityWebSource = false" not in mods:
    raise SystemExit("Could not disable the embedded community website catalog.")

# If the old direct button row survived in a different location, fail rather than
# ship any of the two removed website labels as visible actions.
for forbidden in (
    'text = "PLANET MINECRAFT"',
    'text = "MINECRAFT INSIDE"',
    'label = "Planet Minecraft"',
    'label = "Minecraft Inside"',
):
    if forbidden in mods:
        raise SystemExit("Removed community website control remains in ModsScreen: " + forbidden)
write("ui/screens/ModsScreen.kt", mods)

# 3) Remove Planet Minecraft/Minecraft Inside buttons from the local skin library.
wardrobe = read("ui/dialogs/NuxWardrobeDialog.kt")
skin_marker = 'text = "PLANET MINECRAFT"'
if skin_marker in wardrobe:
    marker_pos = wardrobe.index(skin_marker)
    row_pos = wardrobe.rfind("Row(", 0, marker_pos)
    if row_pos < 0:
        raise SystemExit("Could not locate the skin-library website button row.")
    opening = wardrobe.find("{", row_pos)
    if opening < 0 or opening > marker_pos:
        raise SystemExit("Could not locate the skin-library website button row body.")
    closing = matching_brace(wardrobe, opening)
    row_end = wardrobe.find(")", closing)
    if row_end < 0 or 'text = "MINECRAFT INSIDE"' not in wardrobe[row_pos:row_end + 1]:
        raise SystemExit("Could not safely remove both skin-library website buttons.")
    line_start = wardrobe.rfind("\n", 0, row_pos) + 1
    end = row_end + 1
    if end < len(wardrobe) and wardrobe[end] == "\n":
        end += 1
    wardrobe = wardrobe[:line_start] + wardrobe[end:]
elif 'text = "MINECRAFT INSIDE"' in wardrobe:
    raise SystemExit("Minecraft Inside skin button remains without the Planet Minecraft anchor.")

for forbidden in ('text = "PLANET MINECRAFT"', 'text = "MINECRAFT INSIDE"'):
    if forbidden in wardrobe:
        raise SystemExit("Removed skin-library website button remains: " + forbidden)
write("ui/dialogs/NuxWardrobeDialog.kt", wardrobe)

# 4) Structural verification: these sections and button labels must be absent.
if "BLMineUtilsScreen" in dashboard or "mineutils" in dashboard.lower():
    raise SystemExit("BOUNTY TOOLS remains reachable from DashboardScreen.")
if "BOUNTY TOOLS" in chrome or "mineutils" in chrome.lower():
    raise SystemExit("BOUNTY TOOLS remains reachable from navigation.")
if "PLANET MINECRAFT" in mods or "MINECRAFT INSIDE" in mods:
    raise SystemExit("A Planet Minecraft/Minecraft Inside button remains in ModsScreen.")
if "PLANET MINECRAFT" in wardrobe or "MINECRAFT INSIDE" in wardrobe:
    raise SystemExit("A Planet Minecraft/Minecraft Inside button remains in the skin library.")

print("BOUNTY CLIENT 1.0.49 cleanup verified: Planet Minecraft and Minecraft Inside buttons removed from Mods and skin library; BOUNTY TOOLS menu, route, and screen removed.")
