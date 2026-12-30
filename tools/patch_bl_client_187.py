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
for name in ("BLHomeScene.kt", "BLLauncherChrome.kt"):
    source = CUSTOM / name
    if not source.is_file():
        raise SystemExit(f"Required 1.2.0 Home source is missing: {source}")
    shutil.copy2(source, UI / name)

# Wire the custom Home screen into the real Dashboard route. Previously the file existed
# in the build but DashboardScreen still called the upstream HomeScene(), so users never saw it.
dashboard_path = UI / "DashboardScreen.kt"
dashboard = require(dashboard_path)
home_calls = list(re.finditer(r"(?m)^\s*HomeScene\s*\(", dashboard))
if len(home_calls) == 1:
    start = home_calls[0].start()
    opening = dashboard.find("(", start)
    end = matching_call_end(dashboard, opening)
    call = dashboard[start:end]
    call = re.sub(r"\bHomeScene(?=\s*\()", "BLHomeScene", call, count=1)
    call = replace_once(
        call,
        "instance = selectedInstance,",
        """instance = selectedInstance,
                            instances = instances,
                            selectedInstanceId = selectedInstance?.id,
                            onSelectInstance = { selectedForHome -> InstanceManager.selectInstance(selectedForHome) },""",
        "connect installed instances to restored Home"
    )
    call = replace_once(
        call,
        "onOpenAbout = { showAboutDialog = true },",
        """onOpenAbout = { showAboutDialog = true },
                            onOpenHelp = {},""",
        "connect Home compatibility help callback"
    )
    dashboard = dashboard[:start] + call + dashboard[end:]
elif len(home_calls) != 0:
    raise SystemExit(f"Expected one upstream HomeScene call before migration; found {len(home_calls)}")

if len(re.findall(r"(?m)^\s*BLHomeScene\s*\(", dashboard)) != 1:
    raise SystemExit("DashboardScreen does not route the Home tab to exactly one BLHomeScene.")
if re.search(r"(?m)^\s*HomeScene\s*\(", dashboard):
    raise SystemExit("An upstream HomeScene call remains active after migration.")
if "onSelectInstance = { selectedForHome -> InstanceManager.selectInstance(selectedForHome) }" not in dashboard:
    raise SystemExit("Restored Home is missing its installed-version selection callback.")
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
private fun Modifier.blHomeGlass(shape: Shape, selected: Boolean = false): Modifier = composed {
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
    "private fun Modifier.blHomeGlass(",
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
chrome_replacements = {
    "private val BLNavBlack = Color(0xA64A6078)": "private val BLNavBlack = Color.White.copy(alpha = 0.14f)",
    "private val BLNavSurface = Color(0x6B6A88A8)": "private val BLNavSurface = Color.White.copy(alpha = 0.24f)",
    "private val BLNavLine = Color(0x66D5E4F4)": "private val BLNavLine = Color.White.copy(alpha = 0.30f)",
    "private val BLNavWhite = Color(0xFFF4F6F8)": "private val BLNavWhite = Color.White",
    "private val BLNavMuted = Color(0xFF9AA4B0)": "private val BLNavMuted = Color.White.copy(alpha = 0.72f)",
    'color = if (selected) Color.White else Color(0xFFE0E4E9),': 'color = Color.White.copy(alpha = if (selected) 0.98f else 0.78f),',
}
for old, new in chrome_replacements.items():
    chrome = replace_once(chrome, old, new, "Home navigation glass palette")

chrome = chrome.replace('tint = Color(0xFF263440)', 'tint = Color.White')
chrome = chrome.replace('"BL-CLIENT"', '"BOUNTY LAUNCHER"')
chrome = chrome.replace('"РАЗДЕЛЫ КЛИЕНТА"', '"РАЗДЕЛЫ ЛАУНЧЕРА"')
if "0xA64A6078" in chrome or "0x6B6A88A8" in chrome:
    raise SystemExit("The Home navigation still contains its blue-tinted palette.")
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

print("BOUNTY Launcher 1.2.01: restored the 1.2.0 Home route, connected instance selection and actions, removed the dark-blue Home overlay, applied transparent white backdrop glass, and verified both user wallpaper resources. No APK was built.")
