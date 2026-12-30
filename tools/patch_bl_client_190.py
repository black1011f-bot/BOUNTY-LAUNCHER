#!/usr/bin/env python3
"""BOUNTY Launcher 1.2.01: Home-matched Liquid Glass Stretch workspace and preference normalization."""

from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher"
UI = JAVA / "ui/screens"
CUSTOM = ROOT / "BL-CLIENT-ANDROID"


def require(path: Path) -> str:
    if not path.is_file():
        raise SystemExit(f"Required Stretch source is missing: {path}")
    return path.read_text(encoding="utf-8")


# Copy the reviewed Liquid Glass screen and normalized preference model only after the
# older upstream UI and native Stretch implementation have been applied.
screen_source = require(CUSTOM / "BLStretchSettingsScreen.kt")
prefs_source = require(CUSTOM / "BLStretchPrefs.kt")

required_screen = (
    "fun BLStretchSettingsScreen(",
    ".blHomeGlass(cardShape)",
    ".blHomeGlass(controlShape",
    "SliderDefaults.colors(",
    "SwitchDefaults.colors(",
    "BLStretchPrefs.save(context, safe)",
    'if (cfg.mode == "proportional")',
    "valueRange = 50f..150f",
)
for token in required_screen:
    if token not in screen_source:
        raise SystemExit("Stretch Liquid Glass screen is missing: " + token)
if ".background(Color.Black)" in screen_source or ".amberGlass(" in screen_source:
    raise SystemExit("Stretch still contains the opaque legacy background/material.")

required_prefs = (
    "private fun bounded(",
    'val mode = p.getString("mode", "free")',
    'heightPercent = if (mode == "proportional") width else storedHeight',
    'val height = if (mode == "proportional") width',
    "ACTION_STRETCH_CHANGED",
    "sendBroadcast",
)
for token in required_prefs:
    if token not in prefs_source:
        raise SystemExit("Stretch preference normalization is missing: " + token)

home = require(UI / "BLHomeScene.kt")
if "internal fun Modifier.blHomeGlass(" not in home or "LocalGlassBackdrop.current" not in home:
    raise SystemExit("The shared Home Liquid Glass material is unavailable.")

screen_target = UI / "BLStretchSettingsScreen.kt"
prefs_target = JAVA / "core/settings/BLStretchPrefs.kt"
screen_target.parent.mkdir(parents=True, exist_ok=True)
prefs_target.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(CUSTOM / "BLStretchSettingsScreen.kt", screen_target)
shutil.copy2(CUSTOM / "BLStretchPrefs.kt", prefs_target)

# Stretch must render in the Dashboard's common secondary-wallpaper / blur composition.
dashboard_path = UI / "DashboardScreen.kt"
dashboard = require(dashboard_path)

# The menu item is keyed as "stretch". Normalize legacy duplicate branches and
# keep exactly one real page route before the generic Settings fallback.
import re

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
    raise SystemExit("Could not match the Dashboard BLStretchSettingsScreen call.")

route_pattern = re.compile(r'(?m)^(\s*)"stretch"\s*->\s*BLStretchSettingsScreen\s*\(')
route_matches = list(route_pattern.finditer(dashboard))
if not route_matches:
    route_anchor = '                            "versions" -> BLVersionsPage('
    if dashboard.count(route_anchor) != 1:
        raise SystemExit("Cannot safely locate the Dashboard content switch to register Stretch.")
    route = """                            "stretch" -> BLStretchSettingsScreen(
                                onNavigateBack = { currentTab = "home" },
                                modifier = Modifier.fillMaxSize()
                            )
"""
    dashboard = dashboard.replace(route_anchor, route + route_anchor, 1)
    route_matches = list(route_pattern.finditer(dashboard))

if len(route_matches) > 1:
    candidates = []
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
        score = sum(token in block for token in (
            "onNavigateBack =",
            'onNavigateBack = { currentTab = "home" }',
            "modifier = Modifier.fillMaxSize()",
        ))
        candidates.append((score, len(block), index, line_start, line_end))

    best = max(candidates, key=lambda item: (item[0], item[1], -item[2]))
    keep_index = best[2]
    for score, length, index, line_start, line_end in sorted(candidates, key=lambda item: item[3], reverse=True):
        if index != keep_index:
            dashboard = dashboard[:line_start] + dashboard[line_end:]

    route_matches = list(route_pattern.finditer(dashboard))
    print(
        f"Dashboard Stretch routes normalized: {len(candidates)} historical branches -> "
        f"{len(route_matches)} active branch (kept candidate {keep_index + 1})."
    )

if len(route_matches) != 1:
    raise SystemExit(f"Dashboard must have exactly one dedicated Stretch route; found {len(route_matches)}.")
if 'LocalGlassBackdrop provides (if (liquid) blurBackdrop else null)' not in dashboard:
    raise SystemExit("Stretch is not hosted by the shared glass backdrop provider.")
if "R.drawable.bounty_background_secondary" not in dashboard or 'if (currentTab != "home")' not in dashboard:
    raise SystemExit("The user's secondary wallpaper is not configured behind non-Home sections.")

liquid_line = re.search(r'(?m)^[ \t]*val liquid = .*$', dashboard)
if liquid_line is None:
    raise SystemExit("Cannot locate Dashboard's shared Liquid Glass backdrop condition.")
line = liquid_line.group(0)
if 'currentTab == "stretch"' not in line:
    if 'currentTab == "versions" ||' not in line:
        raise SystemExit("Cannot safely enable the shared glass backdrop for Stretch.")
    updated = line.replace(
        'currentTab == "versions" ||',
        'currentTab == "versions" || currentTab == "stretch" ||',
        1
    )
    dashboard = dashboard[:liquid_line.start()] + updated + dashboard[liquid_line.end():]
    dashboard_path.write_text(dashboard, encoding="utf-8")

# Connect Stretch to the actual Minecraft surface-size calculation. Replace the
# whole small method by stable function markers instead of matching whitespace-sensitive
# inner lines from one upstream revision.
game_path = JAVA / "GameActivity.kt"
game = require(game_path)
stretch_import = "import com.israadev.nuxlauncher.core.settings.BLStretchPrefs"
if stretch_import not in game:
    import_anchor = "import com.israadev.nuxlauncher.core.settings.CustomResolution"
    if import_anchor not in game:
        raise SystemExit("Cannot locate GameActivity's CustomResolution import for Stretch.")
    game = game.replace(import_anchor, import_anchor + "\n" + stretch_import, 1)

function_start_marker = "    private fun getScaledDisplayDimensions(): Pair<Int, Int> {"
next_function_marker = "    private fun reapplyTextureBufferSize("
function_start = game.find(function_start_marker)
function_end = game.find(next_function_marker, function_start + len(function_start_marker)) if function_start >= 0 else -1
if function_start < 0 or function_end < 0:
    diagnostic = "\n".join(
        line for line in game.splitlines()
        if "ScaledDisplay" in line or "reapplyTextureBufferSize" in line or "CustomResolution.gameSize" in line
    )
    raise SystemExit("Cannot isolate GameActivity display-size function for Stretch:\n" + diagnostic)

stretch_function = """    private fun getScaledDisplayDimensions(): Pair<Int, Int> {
        val settings = SettingsManager.settings.value
        val ratio = (settings.resolutionRatio / 100f).coerceIn(0.35f, 1.5f)
        val (rawW, rawH) = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
            val bounds = windowManager.currentWindowMetrics.bounds
            Pair(bounds.width(), bounds.height())
        } else {
            val dm = android.util.DisplayMetrics()
            @Suppress("DEPRECATION")
            windowManager.defaultDisplay.getRealMetrics(dm)
            Pair(dm.widthPixels, dm.heightPixels)
        }
        // The game runs in sensorLandscape; always calculate a landscape buffer first.
        val screenW = maxOf(rawW, rawH)
        val screenH = minOf(rawW, rawH)
        // Keep the existing standard-resolution and Custom Resolution paths unchanged.
        val baseSize = if (settings.customResolution) {
            CustomResolution.gameSize(settings, screenW, screenH)
        } else {
            val width = (screenW * ratio).roundToInt()
            val height = (screenH * ratio).roundToInt()
            Pair(width, height)
        }

        // Built-in New World Craft Stretch: apply independent width and height scaling
        // to the actual native Surface/Texture buffer. Disabled mode is byte-for-byte
        // equivalent in dimensions to the old launcher calculation.
        val stretch = BLStretchPrefs.load(this)
        if (!stretch.enabled) return baseSize
        val heightPercent = if (stretch.mode == "proportional") {
            stretch.widthPercent
        } else {
            stretch.heightPercent
        }
        val stretchedWidth = (baseSize.first * (stretch.widthPercent / 100f)).roundToInt().coerceAtLeast(1)
        val stretchedHeight = (baseSize.second * (heightPercent / 100f)).roundToInt().coerceAtLeast(1)
        LoggerBridge.append("▷ [Stretch] enabled: " + stretch.widthPercent + "% x " + heightPercent + "% (" + stretch.mode + "), buffer=" + stretchedWidth + "x" + stretchedHeight)
        return Pair(stretchedWidth, stretchedHeight)
    }

"""
game = game[:function_start] + stretch_function + game[function_end:]
for token in (
    "private fun getScaledDisplayDimensions(): Pair<Int, Int>",
    "val stretch = BLStretchPrefs.load(this)",
    "stretch.widthPercent",
    "stretch.heightPercent",
    'stretch.mode == "proportional"',
    "return baseSize",
    "return Pair(stretchedWidth, stretchedHeight)",
):
    if token not in game:
        raise SystemExit("Native Minecraft Stretch integration is missing: " + token)
game_path.write_text(game, encoding="utf-8")

# This one-time 1.2.02 release upgrade is offered only to installations already
# running 1.2.01. Older builds are intentionally outside the supported upgrade path.
update_checker_path = JAVA / "core/update/UpdateChecker.kt"
update_checker = require(update_checker_path)
cached_anchor = """    fun evaluateCached(context: Context): Result? {
        val cache = UpdateStore.readCache(context) ?: return null"""
cached_guard = """    fun evaluateCached(context: Context): Result? {
        if (currentVersionName(context) != "1.2.01") return Result.UpToDate
        val cache = UpdateStore.readCache(context) ?: return null"""
if cached_anchor in update_checker:
    update_checker = update_checker.replace(cached_anchor, cached_guard, 1)
elif "if (currentVersionName(context) != \"1.2.01\") return Result.UpToDate" not in update_checker:
    raise SystemExit("Cannot safely limit cached app updates to installed version 1.2.01.")
network_anchor = """        val name = currentVersionName(app)
        val current = currentVersion(name)"""
network_guard = """        val name = currentVersionName(app)
        if (name != "1.2.01") return@withContext Result.UpToDate
        val current = currentVersion(name)"""
if network_anchor in update_checker:
    update_checker = update_checker.replace(network_anchor, network_guard, 1)
elif "if (name != \"1.2.01\") return@withContext Result.UpToDate" not in update_checker:
    raise SystemExit("Cannot safely limit network app updates to installed version 1.2.01.")
for token in (
    'if (currentVersionName(context) != "1.2.01") return Result.UpToDate',
    'if (name != "1.2.01") return@withContext Result.UpToDate',
):
    if token not in update_checker:
        raise SystemExit("The 1.2.02 update eligibility guard is missing: " + token)
update_checker_path.write_text(update_checker, encoding="utf-8")

# Confirm the launcher menu points to the same page key. Older menu migrations
# sometimes replaced the item list, so normalize the route entry by its stable key.
chrome_path = UI / "BLLauncherChrome.kt"
chrome = require(chrome_path)
stretch_item_pattern = re.compile(
    r'(?m)^(\s*)BLQuickNavItem\(\s*"([^"]*)"\s*,\s*"stretch"\s*\),?\s*

print(
    "New World Craft 1.2.02: Stretch now uses the Home shared wallpaper and white Liquid Glass "
    "cards, controls, text and borders. Preferences are normalized on load/save, including "
    "proportional mode, and slider values are guarded against invalid floats. Native game "
    "resolution scaling and next-launch application are preserved. No APK was built."
)

)
stretch_items = list(stretch_item_pattern.finditer(chrome))
if stretch_items:
    first = stretch_items[0]
    indent = first.group(1)
    normalized_item = indent + 'BLQuickNavItem("Растяг", "stretch"),'
    chrome = chrome[:first.start()] + normalized_item + chrome[first.end():]
    for duplicate in reversed(stretch_items[1:]):
        chrome = chrome[:duplicate.start()] + chrome[duplicate.end():]
else:
    fps_anchor = re.search(r'(?m)^(\s*)BLQuickNavItem\(\s*"FPS"\s*,\s*"fps"\s*\),?\s*

print(
    "New World Craft 1.2.02: Stretch now uses the Home shared wallpaper and white Liquid Glass "
    "cards, controls, text and borders. Preferences are normalized on load/save, including "
    "proportional mode, and slider values are guarded against invalid floats. Native game "
    "resolution scaling and next-launch application are preserved. No APK was built."
)
, chrome)
    management_anchor = re.search(
        r'(?m)^(\s*)BLQuickNavItem\(\s*"Управление"\s*,\s*"gui_editor"\s*\),?\s*

print(
    "New World Craft 1.2.02: Stretch now uses the Home shared wallpaper and white Liquid Glass "
    "cards, controls, text and borders. Preferences are normalized on load/save, including "
    "proportional mode, and slider values are guarded against invalid floats. Native game "
    "resolution scaling and next-launch application are preserved. No APK was built."
)
,
        chrome
    )
    anchor = fps_anchor or management_anchor
    if anchor is None:
        raise SystemExit("Cannot find a stable position in BLQuickNavItems to add the Stretch route.")
    indent = anchor.group(1)
    insert_at = anchor.start() if fps_anchor else anchor.end()
    item = indent + 'BLQuickNavItem("Растяг", "stretch"),\n'
    if not fps_anchor:
        item = "\n" + item
    chrome = chrome[:insert_at] + item + chrome[insert_at:]

if '"stretch"' not in chrome or 'BLQuickNavItem("Растяг", "stretch")' not in chrome:
    raise SystemExit("The Stretch navigation item could not be normalized to its Russian label.")
chrome_path.write_text(chrome, encoding="utf-8")

print(
    "New World Craft 1.2.02: Stretch now uses the Home shared wallpaper and white Liquid Glass "
    "cards, controls, text and borders. Preferences are normalized on load/save, including "
    "proportional mode, and slider values are guarded against invalid floats. Native game "
    "resolution scaling and next-launch application are preserved. No APK was built."
)
