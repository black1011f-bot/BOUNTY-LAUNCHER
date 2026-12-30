#!/usr/bin/env python3
"""BOUNTY CLIENT 1.2.0: distribute the user's two wallpapers and finish the Home screen."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher"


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


# The Home screen uses the winter wallpaper as its single, full-screen background.
# Other sections switch to the second user photo instead of drawing both photos at once.
dashboard = JAVA / "ui/screens/DashboardScreen.kt"
d = require(dashboard)
# Insert the second wallpaper immediately after the single root HomeBackground() call.
# Older patch revisions changed its arguments/formatting, so match the Kotlin call structurally.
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
    raise SystemExit("Could not match the root HomeBackground() call.")

# Brand migration replaces the original wallpaper composable with a black root Box.
# Restore both user-photo slots explicitly so Home and every non-Home route show the supplied image.
has_secondary = "R.drawable.bounty_background_secondary" in d
has_primary = "R.drawable.bounty_background_primary" in d
has_non_home_guard = re.search(r'if\s*\(\s*currentTab\s*!=\s*"home"\s*\)', d) is not None

if not (has_secondary and has_primary and has_non_home_guard):
    root_black_box = "Box(Modifier.fillMaxSize().background(Color(0xFF080A0D)))"
    wallpaper_box = """                Box(Modifier.fillMaxSize()) {
                    if (currentTab != "home") {
                        Image(
                            painter = painterResource(id = R.drawable.bounty_background_secondary),
                            contentDescription = null,
                            contentScale = ContentScale.Crop,
                            modifier = Modifier.fillMaxSize()
                        )
                    } else {
                        Image(
                            painter = painterResource(id = R.drawable.bounty_background_primary),
                            contentDescription = null,
                            contentScale = ContentScale.Crop,
                            modifier = Modifier.fillMaxSize()
                        )
                    }
                }"""
    if root_black_box in d:
        if d.count(root_black_box) != 1:
            raise SystemExit(f"Expected one branded Dashboard root background Box, found {d.count(root_black_box)}")
        d = d.replace(root_black_box, wallpaper_box, 1)
    else:
        matches = list(re.finditer(r"\bHomeBackground\s*\(", d))
        if len(matches) != 1:
            raise SystemExit(
                "Cannot restore both user wallpaper routes: expected the branded root Box or one HomeBackground call."
            )
        open_paren = d.find("(", matches[0].start())
        call_end = matching_call_end(d, open_paren)
        secondary_section = """
                if (currentTab != "home") {
                    Image(
                        painter = painterResource(id = R.drawable.bounty_background_secondary),
                        contentDescription = null,
                        contentScale = ContentScale.Crop,
                        modifier = Modifier.fillMaxSize()
                    )
                }"""
        d = d[:call_end] + secondary_section + d[call_end:]

if "R.drawable.bounty_background_secondary" not in d or "R.drawable.bounty_background_primary" not in d:
    raise SystemExit("Dashboard is missing one of the user's two wallpaper resource routes.")
if not re.search(r'if\s*\(\s*currentTab\s*!=\s*"home"\s*\)', d):
    raise SystemExit("The user's secondary wallpaper is not restricted to non-Home sections.")

for required_import in (
    "import androidx.compose.foundation.Image",
    "import androidx.compose.ui.layout.ContentScale",
    "import androidx.compose.ui.draw.blur",
    "import androidx.compose.ui.res.painterResource",
    "import com.israadev.nuxlauncher.R",
):
    if required_import not in d:
        first_newline = d.find("\n")
        if first_newline < 0:
            raise SystemExit("DashboardScreen package declaration is missing.")
        d = d[:first_newline + 1] + "\n" + required_import + d[first_newline + 1:]
dashboard.write_text(d, encoding="utf-8")


# Keep the welcome animation on one image at a time: use the primary photo only.
# The other photo appears on separate app sections and dialogs, not as a translucent collage.
splash = JAVA / "ui/screens/BLLaunchExperience.kt"
s = require(splash)
secondary_state = """    var secondaryWallpaperVisible by remember { mutableStateOf(false) }
    val secondaryWallpaperAlpha by animateFloatAsState(
        targetValue = if (secondaryWallpaperVisible) 0.34f else 0.12f,
        animationSpec = tween(4200, easing = FastOutSlowInEasing),
        label = "bounty-secondary-wallpaper-crossfade"
    )
    LaunchedEffect(Unit) {
        while (true) {
            delay(4200)
            secondaryWallpaperVisible = !secondaryWallpaperVisible
        }
    }
"""
secondary_image = """        Image(
            painter = painterResource(com.israadev.nuxlauncher.R.drawable.bounty_background_secondary),
            contentDescription = null,
            contentScale = ContentScale.Crop,
            modifier = Modifier.fillMaxSize()
                .graphicsLayer(alpha = secondaryWallpaperAlpha)
                .blur(18.dp)
        )
"""
if "secondaryWallpaperAlpha" in s:
    s = replace_once(s, secondary_state, "", "remove welcome wallpaper crossfade state")
    s = replace_once(s, secondary_image, "", "remove welcome wallpaper overlay")
elif "R.drawable.bounty_background_secondary" in s:
    raise SystemExit("Welcome screen still contains a second-photo overlay.")
if "R.drawable.bounty_background_primary" not in s:
    raise SystemExit("The user's primary wallpaper is missing from the welcome screen.")
if "secondaryWallpaperAlpha" in s or "R.drawable.bounty_background_secondary" in s:
    raise SystemExit("The welcome screen must not combine the two wallpaper images.")
s = s.replace("import androidx.compose.ui.draw.blur\n", "")
s = s.replace("import androidx.compose.ui.graphics.graphicsLayer\n", "")
splash.write_text(s, encoding="utf-8")


# Fail closed if this final patch did not preserve the new Home layout and separate photos.
home = require(JAVA / "ui/screens/BLHomeScene.kt")
for token in (
    ".verticalScroll(homeScrollState)",
    "Общий анимированный фон рисуется DashboardScreen под всеми разделами.",
    ".blLiquidGlass(shape, selected = primary)",
    ".blLiquidGlass(shape, selected = selected)",
    'text = "УСТАНОВЛЕННЫЕ ВЕРСИИ"',
    'label = "Моды и текстурпаки"',
    'label = "Играть"',
):
    if token not in home:
        raise SystemExit(f"The new Liquid Glass Home screen is missing: {token}")
if "R.drawable.bounty_background_primary" not in s or "R.drawable.bounty_background_secondary" in s:
    raise SystemExit("The welcome animation must render only the primary wallpaper.")
print("BOUNTY CLIENT 1.2.0: Home screen uses a single winter wallpaper and scroll-aware Liquid Glass; other sections use the separate portrait wallpaper; no two-photo collage.")
