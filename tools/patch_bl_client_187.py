#!/usr/bin/env python3
"""Restore the BOUNTY 1.2.0 Home scene and apply neutral transparent Liquid Glass."""

from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]
CUSTOM = ROOT / "BL-CLIENT-ANDROID"
JAVA = ROOT / "third_party/AmberLauncher/app/src/main/java/com/israadev/nuxlauncher"
UI = JAVA / "ui/screens"
APP = ROOT / "third_party/AmberLauncher/app"


def require(path: Path) -> str:
    if not path.is_file():
        raise SystemExit(f"Required source is missing: {path}")
    return path.read_text(encoding="utf-8")


def replace_once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count == 0 and new in source:
        return source
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one anchor, found {count}")
    return source.replace(old, new, 1)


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
    raise SystemExit("Could not match the HomeScene call parentheses.")


# Re-copy the exact 1.2.0 Home and navigation source after the legacy global color pass.
# This keeps the original Home layout and its light text instead of inheriting opaque/dark colors.
for name in ("BLHomeScene.kt",):
    source = CUSTOM / name
    if not source.is_file():
        raise SystemExit(f"Required 1.2.0 Home source is missing: {source}")
    shutil.copy2(source, UI / name)

# Wire the custom Home screen into the real Dashboard route. The branding migration may
# already rename HomeScene before this patch runs, so handle both pristine and pre-wired calls.
dashboard_path = UI / "DashboardScreen.kt"
dashboard = require(dashboard_path)
home_calls = list(re.finditer(r"(?m)^\s*HomeScene\s*\(", dashboard))
bl_home_calls = list(re.finditer(r"(?m)^\s*BLHomeScene\s*\(", dashboard))
if len(home_calls) == 1 and not bl_home_calls:
    start = home_calls[0].start()
    opening = dashboard.find("(", start)
    end = matching_call_end(dashboard, opening)
    call = dashboard[start:end]
    call = re.sub(r"\bHomeScene(?=\s*\()", "BLHomeScene", call, count=1)
elif not home_calls and len(bl_home_calls) == 1:
    start = bl_home_calls[0].start()
    opening = dashboard.find("(", start)
    end = matching_call_end(dashboard, opening)
    call = dashboard[start:end]
elif home_calls or len(bl_home_calls) != 1:
    raise SystemExit(
        f"Expected exactly one Home entry (upstream or BOUNTY), found upstream={len(home_calls)}, bounty={len(bl_home_calls)}"
    )

# Ensure installed versions can be selected from the Home cards regardless of which
# historical migration first renamed the composable.
if "instances =" not in call:
    call = replace_once(
        call,
        "instance = selectedInstance,",
        "instance = selectedInstance,\n                            instances = instances,",
        "connect installed instances to restored Home"
    )
if "selectedInstanceId =" not in call:
    call = replace_once(
        call,
        "instances = instances,",
        "instances = instances,\n                            selectedInstanceId = selectedInstance?.id,",
        "connect Home selected instance state"
    )
if "onSelectInstance =" not in call:
    call = replace_once(
        call,
        "selectedInstanceId = selectedInstance?.id,",
        "selectedInstanceId = selectedInstance?.id,\n                            onSelectInstance = { selectedForHome -> InstanceManager.selectInstance(selectedForHome) },",
        "connect installed-version selection callback"
    )

# First-run onboarding has been removed. The Home help affordance remains harmless.
if re.search(r"onOpenHelp\s*=\s*\{\s*showBlGuide\s*=\s*true\s*\}", call):
    call = re.sub(r"onOpenHelp\s*=\s*\{\s*showBlGuide\s*=\s*true\s*\}", "onOpenHelp = {}", call, count=1)
elif "onOpenHelp =" not in call:
    call = replace_once(
        call,
        "onOpenAbout = { showAboutDialog = true },",
        "onOpenAbout = { showAboutDialog = true },\n                            onOpenHelp = {},",
        "disable removed first-run onboarding affordance"
    )

dashboard = dashboard[:start] + call + dashboard[end:]

# Remove the legacy first-run tutorial state/action/dialog inserted by branding.
# The Dashboard template has changed indentation more than once, so match the code shape,
# not one exact whitespace layout.
dashboard = re.sub(
    r"(?m)^\s*var\s+showBlGuide\s+by\s+remember\s*\{\s*mutableStateOf\(false\)\s*\}\s*\n?",
    "",
    dashboard
)
dashboard = re.sub(
    r"onOpenHelp\s*=\s*\{\s*showBlGuide\s*=\s*true\s*\}",
    "onOpenHelp = {}",
    dashboard
)
dashboard = re.sub(
    r"(?ms)^\s*if\s*\(showBlGuide\)\s*\{.*?^\s*\}\s*",
    "",
    dashboard
)

if len(re.findall(r"(?m)^\s*BLHomeScene\s*\(", dashboard)) != 1:
    raise SystemExit("DashboardScreen does not route the Home tab to exactly one BLHomeScene.")
if re.search(r"(?m)^\s*HomeScene\s*\(", dashboard):
    raise SystemExit("An upstream HomeScene call remains active after migration.")
if "onSelectInstance = { selectedForHome -> InstanceManager.selectInstance(selectedForHome) }" not in dashboard:
    raise SystemExit("Restored Home is missing its installed-version selection callback.")
if "showBlGuide" in dashboard or "BLGuideDialog" in dashboard:
    raise SystemExit("A first-launch onboarding hook remains in DashboardScreen.")
liquid_expression = 'val liquid = (currentTab == "home" || currentTab == "versions" || AmberUi.style == AmberStyle.LIQUID) && Build.VERSION.SDK_INT >= Build.VERSION_CODES.S'
legacy_liquid_expression = "val liquid = AmberUi.style == AmberStyle.LIQUID && Build.VERSION.SDK_INT >= Build.VERSION_CODES.S"
if legacy_liquid_expression in dashboard:
    dashboard = replace_once(
        dashboard,
        legacy_liquid_expression,
        liquid_expression,
        "enable Liquid Glass backdrop for Home independently of other sections"
    )
elif "val liquid = false" in dashboard:
    # The historical branding migration disables the upstream Liquid Glass flag.
    # BOUNTY/NWC Home and Versions require the backdrop regardless of that flag.
    dashboard = replace_once(
        dashboard,
        "val liquid = false",
        liquid_expression,
        "restore Home and Versions Liquid Glass after the legacy branding migration"
    )
elif liquid_expression not in dashboard:
    raise SystemExit("Cannot locate Dashboard Liquid Glass flag in either upstream or branded form.")
dashboard_path.write_text(dashboard, encoding="utf-8")

# Use the user's primary image as the existing full-screen Dashboard wallpaper.
# Remove only the extra dark-blue gradient that sat on top of it on the Home tab.
home_path = UI / "BLHomeScene.kt"
home = require(home_path)
tinted_overlay = """        // Один фон на экран: пользовательский зимний кадр уже установлен общим слоем DashboardScreen.
        // Общий анимированный фон рисуется DashboardScreen под всеми разделами.
        // Не добавляем вторую фотографию поверх него — стеклянные панели показывают фон сквозь себя.
        Box(
            Modifier.fillMaxSize().background(
                Brush.verticalGradient(
                    0f to Color(0x16070D16),
                    0.48f to Color(0x08070D16),
                    1f to Color(0x44050A12)
                )
            )
        )

"""
home = replace_once(home, tinted_overlay, "", "remove dark-blue overlay from the Home wallpaper")

# Add a real backdrop-glass material for Home only. DashboardScreen already records and
# blurs the wallpaper in LocalGlassBackdrop, so these cards sample the user's image behind them.
imports = (
    "import android.os.Build",
    "import androidx.compose.foundation.border",
    "import androidx.compose.ui.composed",
    "import androidx.compose.ui.draw.drawBehind",
    "import androidx.compose.ui.geometry.Offset",
    "import androidx.compose.ui.graphics.Shape",
    "import androidx.compose.ui.graphics.drawscope.translate",
    "import androidx.compose.ui.graphics.layer.drawLayer",
    "import androidx.compose.ui.layout.positionInRoot",
    "import com.israadev.nuxlauncher.ui.theme.LocalGlassBackdrop",
)
for imp in imports:
    line = "import " + imp
    if line not in home:
        package_end = home.find("\n")
        if package_end < 0:
            raise SystemExit("BLHomeScene package declaration is missing.")
        home = home[:package_end + 1] + "\n" + line + home[package_end + 1:]

glass_helper = """/**
 * Neutral iOS-like white glass used only on the Home screen.
 * It samples the already blurred user wallpaper instead of painting a dark or blue card.
 */
internal fun Modifier.blHomeGlass(shape: Shape, selected: Boolean = false): Modifier = composed {
    val backdrop = LocalGlassBackdrop.current
    var glassOrigin by remember { mutableStateOf(Offset.Zero) }
    this
        .shadow(if (selected) 16.dp else 9.dp, shape, clip = false)
        .clip(shape)
        .then(
            if (backdrop != null && Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
                Modifier
                    .onGloballyPositioned { glassOrigin = it.positionInRoot() }
                    .drawBehind {
                        translate(-glassOrigin.x, -glassOrigin.y) {
                            drawLayer(backdrop)
                        }
                        drawRect(Color.White.copy(alpha = if (selected) 0.17f else 0.095f))
                        drawRect(
                            Brush.verticalGradient(
                                listOf(
                                    Color.White.copy(alpha = if (selected) 0.13f else 0.075f),
                                    Color.White.copy(alpha = 0.018f),
                                    Color.White.copy(alpha = 0.055f)
                                )
                            )
                        )
                    }
            } else {
                Modifier.background(
                    Brush.verticalGradient(
                        listOf(
                            Color.White.copy(alpha = if (selected) 0.19f else 0.12f),
                            Color.White.copy(alpha = 0.045f),
                            Color.White.copy(alpha = 0.075f)
                        )
                    ),
                    shape
                )
            }
        )
        .border(
            1.dp,
            Brush.linearGradient(
                listOf(
                    Color.White.copy(alpha = if (selected) 0.58f else 0.40f),
                    Color.White.copy(alpha = 0.16f),
                    Color.White.copy(alpha = 0.32f)
                )
            ),
            shape
        )
}

"""
if "private fun Modifier.blHomeGlass(" not in home:
    home = replace_once(
        home,
        "@Composable\nfun BLHomeScene(",
        glass_helper + "@Composable\nfun BLHomeScene(",
        "insert Home-only true backdrop glass material"
    )
home = home.replace(".blLiquidGlass(", ".blHomeGlass(")

# Brand labels on the restored screen.
home = home.replace('"CLIENT  /  MINECRAFT JAVA"', '"LAUNCHER  /  MINECRAFT JAVA"')
home = home.replace('"BOUNTY CLIENT"', '"BOUNTY LAUNCHER"')
home = home.replace('"BOUNTY CLIENT  •  ARM64"', '"BOUNTY LAUNCHER  •  ARM64"')

required_home = (
    "internal fun Modifier.blHomeGlass(",
    "LocalGlassBackdrop.current",
    "drawLayer(backdrop)",
    ".verticalScroll(homeScrollState)",
    'text = "УСТАНОВЛЕННЫЕ ВЕРСИИ"',
    'label = "Играть"',
    'label = "Моды и текстурпаки"',
    "BOUNTY LAUNCHER",
)
for token in required_home:
    if token not in home:
        raise SystemExit(f"Restored Home is missing required feature: {token}")
if "0x16070D16" in home or "0x08070D16" in home or "0x44050A12" in home:
    raise SystemExit("The old dark-blue Home overlay is still present.")
if ".blLiquidGlass(" in home:
    raise SystemExit("A Home component still uses the blue-tinted shared glass modifier.")
home_path.write_text(home, encoding="utf-8")

# Give the Home hamburger popup the same clear white-glass language without changing
# any non-Home settings, feature or management screens.
chrome_path = UI / "BLLauncherChrome.kt"
chrome = require(chrome_path)
chrome = replace_once(
    chrome,
    '    var expanded by rememberSaveable { mutableStateOf(false) }',
    '    val homeGlass = currentTab == "home"\n    var expanded by rememberSaveable { mutableStateOf(false) }',
    "detect Home navigation glass mode"
)
chrome = replace_once(
    chrome,
    '                    ) { expanded = !expanded },',
    '                    ) { expanded = !expanded }\n                    .then(if (homeGlass) Modifier.blHomeGlass(RoundedCornerShape(13.dp)) else Modifier),',
    "apply Home glass to hamburger control"
)
chrome = replace_once(
    chrome,
    '                    .heightIn(max = menuMaxHeight),',
    '                    .heightIn(max = menuMaxHeight)\n                        .then(if (homeGlass) Modifier.blHomeGlass(RoundedCornerShape(18.dp)) else Modifier),',
    "apply Home glass to navigation popup"
)
chrome = chrome.replace('color = BLNavBlack,', 'color = if (homeGlass) Color.Transparent else BLNavBlack,')
chrome = replace_once(
    chrome,
    '                                    color = BLNavWhite,',
    '                                    color = if (homeGlass) Color.White else BLNavWhite,',
    "keep Home navigation title white"
)
chrome = replace_once(
    chrome,
    '                                    color = BLNavMuted,',
    '                                    color = if (homeGlass) Color.White.copy(alpha = 0.72f) else BLNavMuted,',
    "keep Home navigation subtitle white"
)
chrome = replace_once(
    chrome,
    '                        Box(Modifier.fillMaxWidth().height(1.dp).background(BLNavLine))',
    '                        Box(Modifier.fillMaxWidth().height(1.dp).background(if (homeGlass) Color.White.copy(alpha = 0.24f) else BLNavLine))',
    "keep Home navigation divider translucent"
)
chrome = replace_once(
    chrome,
    '                                selected = selectedRoute == item.route,',
    '                                selected = selectedRoute == item.route,\n                                homeStyle = homeGlass,',
    "pass Home style to navigation rows"
)
chrome = replace_once(
    chrome,
    '    selected: Boolean,\n    delayMillis: Int,',
    '    selected: Boolean,\n    homeStyle: Boolean,\n    delayMillis: Int,',
    "add Home-only navigation row style"
)
chrome = replace_once(
    chrome,
    '            color = if (selected) BLNavSurface else Color.Transparent,',
    '            color = if (homeStyle) {\n                if (selected) Color.White.copy(alpha = 0.22f) else Color.Transparent\n            } else if (selected) BLNavSurface else Color.Transparent,',
    "use transparent white selection on Home"
)
row_color = re.compile(r'(?m)^(\s*)color = if \(selected\) Color\.White else Color\(0xFF(?:35414D|E0E4E9|263440)\),$')
chrome, row_count = row_color.subn(
    r'\1color = if (homeStyle) Color.White.copy(alpha = if (selected) 0.98f else 0.78f) else if (selected) Color.White else Color(0xFF35414D),',
    chrome,
    count=1
)
if row_count != 1:
    raise SystemExit(f"Could not scope Home navigation text colors; found {row_count} matching rows.")
tint = re.compile(r'(?m)^(\s*)tint = Color\(0xFF263440\),$')
tint_target = "tint = if (homeGlass) Color.White else Color(0xFF263440),"
if tint.search(chrome):
    chrome, tint_count = tint.subn(
        r'\1' + tint_target,
        chrome,
        count=1
    )
    if tint_count != 1:
        raise SystemExit(f"Could not scope Home navigation icon tint; found {tint_count} legacy icons.")
elif tint_target not in chrome and "tint = Color.White," not in chrome:
    raise SystemExit("Home navigation icon tint is neither the legacy blue nor the current neutral white.")
# The current NWC navigation already uses a white menu icon; do not rewrite it unnecessarily.
chrome_path.write_text(chrome, encoding="utf-8")

# Confirm both user-provided backgrounds have been decoded into Android resources.
resources = APP / "src/main/res/drawable-nodpi"
for filename in (
    "bl_home_background.webp",
    "bounty_background_primary.webp",
    "bounty_background_secondary.webp",
):
    path = resources / filename
    if not path.is_file() or path.stat().st_size <= 0:
        raise SystemExit(f"User wallpaper resource is missing: {path}")

# The Home screen uses the primary wallpaper under the UI; the existing Dashboard route
# keeps the secondary wallpaper for non-Home sections.
if "HomeBackground(" not in dashboard or 'if (currentTab != "home")' not in dashboard:
    raise SystemExit("Dashboard no longer has the shared wallpaper layer and separate section background route.")
if 'val liquid = (currentTab == "home" || currentTab == "versions" || AmberUi.style == AmberStyle.LIQUID)' not in dashboard:
    raise SystemExit("Home does not enable its own blurred Liquid Glass backdrop.")
if "homeStyle = homeGlass" not in chrome or ".blHomeGlass(RoundedCornerShape(18.dp))" not in chrome:
    raise SystemExit("The Home hamburger popup did not receive the translucent glass material.")

print("BOUNTY Launcher 1.2.01: restored the 1.2.0 Home route, connected instance selection and actions, removed the dark-blue Home overlay, applied transparent white backdrop glass, and verified both user wallpaper resources. No APK was built.")
)
tint_target = "tint = if (homeGlass) Color.White else Color(0xFF263440),"
if tint.search(chrome):
    chrome, tint_count = tint.subn(
        r'\1' + tint_target,
        chrome,
        count=1
    )
    if tint_count != 1:
        raise SystemExit(f"Could not scope Home navigation icon tint; found {tint_count} legacy icons.")
elif tint_target not in chrome and "tint = Color.White," not in chrome:
    raise SystemExit("Home navigation icon tint is neither the legacy blue nor the current neutral white.")
# The current NWC navigation already uses a white menu icon; do not rewrite it unnecessarily.
chrome_path.write_text(chrome, encoding="utf-8")

# Confirm both user-provided backgrounds have been decoded into Android resources.
resources = APP / "src/main/res/drawable-nodpi"
for filename in (
    "bl_home_background.webp",
    "bounty_background_primary.webp",
    "bounty_background_secondary.webp",
):
    path = resources / filename
    if not path.is_file() or path.stat().st_size <= 0:
        raise SystemExit(f"User wallpaper resource is missing: {path}")

# The Home screen uses the primary wallpaper under the UI; the existing Dashboard route
# keeps the secondary wallpaper for non-Home sections.
if "HomeBackground(" not in dashboard or 'if (currentTab != "home")' not in dashboard:
    raise SystemExit("Dashboard no longer has the shared wallpaper layer and separate section background route.")
if 'val liquid = (currentTab == "home" || currentTab == "versions" || AmberUi.style == AmberStyle.LIQUID)' not in dashboard:
    raise SystemExit("Home does not enable its own blurred Liquid Glass backdrop.")
if "homeStyle = homeGlass" not in chrome or ".blHomeGlass(RoundedCornerShape(18.dp))" not in chrome:
    raise SystemExit("The Home hamburger popup did not receive the translucent glass material.")

print("BOUNTY Launcher 1.2.01: restored the 1.2.0 Home route, connected instance selection and actions, removed the dark-blue Home overlay, applied transparent white backdrop glass, and verified both user wallpaper resources. No APK was built.")
