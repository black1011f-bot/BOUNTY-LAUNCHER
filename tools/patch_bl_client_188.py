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

# Connect the existing "Версии" navigation item to exactly one real Versions route.
# Several historical migrations inserted their own branch; de-duplicate the active
# Dashboard when-case while keeping the route with the most complete callbacks.
dashboard_path = UI / "DashboardScreen.kt"
dashboard = require(dashboard_path)

def matching_call_end(source: str, opening: int) -> int:
    depth = 0
    state = "code"
    escaped = False
    i = opening
    while i < len(source):
        ch = source[i]
        nxt = source[i + 1] if i + 1 < len(source) else ""
        if state == "line_comment":
            if ch == "\n":
                state = "code"
        elif state == "block_comment":
            if ch == "*" and nxt == "/":
                state = "code"
                i += 1
        elif state == "string":
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                state = "code"
        elif state == "char":
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == "'":
                state = "code"
        else:
            if ch == "/" and nxt == "/":
                state = "line_comment"
                i += 1
            elif ch == "/" and nxt == "*":
                state = "block_comment"
                i += 1
            elif ch == '"':
                state = "string"
            elif ch == "'":
                state = "char"
            elif ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0:
                    return i + 1
        i += 1
    raise SystemExit("Could not match the Dashboard BLVersionsPage call.")

import re
route_pattern = re.compile(r'(?m)^(\s*)"versions"\s*->\s*BLVersionsPage\s*\(')
route_matches = list(route_pattern.finditer(dashboard))

if not route_matches:
    route = """                            "versions" -> BLVersionsPage(
                                instances = instances,
                                selectedId = selectedInstance?.id,
                                onSelect = { version ->
                                    InstanceManager.selectInstance(version)
                                    currentTab = "home"
                                },
                                onCreate = { currentTab = "create_instance" },
                                onEdit = { version ->
                                    InstanceManager.selectInstance(version)
                                    showEditInstanceDialog = true
                                },
                                onPlay = { version -> startInstance(version) },
                                onDelete = { version -> instanceToDelete = version },
                                onNavigateBack = { currentTab = "home" },
                                modifier = Modifier.fillMaxSize()
                            )
"""
    route_anchor = '                            "mods" -> ModsScreen('
    if dashboard.count(route_anchor) != 1:
        raise SystemExit("Could not locate the Dashboard route insertion point for Versions.")
    if "showEditInstanceDialog" not in dashboard or "instanceToDelete" not in dashboard or "startInstance" not in dashboard:
        raise SystemExit("Dashboard is missing an existing version edit, delete, or launch callback.")
    dashboard = dashboard.replace(route_anchor, route + route_anchor, 1)
else:
    candidates = []
    required_callbacks = (
        "instances = instances",
        "selectedId = selectedInstance?.id",
        "onSelect =",
        "onCreate =",
        "onEdit =",
        "onPlay =",
        "onDelete =",
    )
    for index, match in enumerate(route_matches):
        opening = dashboard.find("(", match.start())
        call_end = matching_call_end(dashboard, opening)
        line_start = dashboard.rfind("\n", 0, match.start()) + 1
        line_end = dashboard.find("\n", call_end)
        if line_end < 0:
            line_end = len(dashboard)
        else:
            line_end += 1
        block = dashboard[line_start:line_end]
        score = sum(token in block for token in required_callbacks)
        candidates.append((score, len(block), index, line_start, line_end, block))

    best = max(candidates, key=lambda item: (item[0], item[1], -item[2]))
    if best[0] < len(required_callbacks):
        raise SystemExit(
            "No complete Versions route found; callback coverage scores were "
            + repr([item[0] for item in candidates])
        )

    # Remove duplicate branches from the same Dashboard switch, keeping the
    # most complete route with selection, create, edit, play, delete and back actions.
    keep_index = best[2]
    for score, length, index, line_start, line_end, block in sorted(candidates, key=lambda item: item[3], reverse=True):
        if index != keep_index:
            dashboard = dashboard[:line_start] + dashboard[line_end:]

    if len(route_pattern.findall(dashboard)) != 1:
        raise SystemExit("Dashboard still contains duplicate Versions branches after migration cleanup.")
    retained_match = route_pattern.search(dashboard)
    retained_opening = dashboard.find("(", retained_match.start())
    retained_end = matching_call_end(dashboard, retained_opening)
    retained_line_start = dashboard.rfind("\\n", 0, retained_match.start()) + 1
    retained_call = dashboard[retained_line_start:retained_end]
    if "onNavigateBack =" not in retained_call:
        back_anchor = "modifier = Modifier.fillMaxSize()"
        if retained_call.count(back_anchor) != 1:
            raise SystemExit("The retained Versions route has no unique modifier anchor for its Back action.")
        retained_call = retained_call.replace(
            back_anchor,
            'onNavigateBack = { currentTab = "home" },\\n' + back_anchor,
            1
        )
        dashboard = dashboard[:retained_line_start] + retained_call + dashboard[retained_end:]
    print(
        f"Dashboard Versions routes normalized: {len(route_matches)} historical branches -> 1 complete active route "
        f"(kept candidate {keep_index + 1}, callback score {best[0]}/{len(required_callbacks)})."
    )

if 'onNavigateBack = { currentTab = "home" }' not in dashboard:
    raise SystemExit("Versions route does not return to Home.")
dashboard_path.write_text(dashboard, encoding="utf-8")

target_path.parent.mkdir(parents=True, exist_ok=True)
target_path.write_text(source, encoding="utf-8")

print(
    "BOUNTY Launcher 1.2.01: Versions page now uses the same white translucent Home glass, "
    "the shared blurred user wallpaper, clear text, reflective borders and transparent buttons. "
    "No APK was built."
)
