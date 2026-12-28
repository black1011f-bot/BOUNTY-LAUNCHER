#!/usr/bin/env python3
"""BOUNTY CLIENT 1.2.0: final Liquid Glass, click and section-scroll polish."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher"

def add_import(path: Path, package: str) -> None:
    if not path.is_file():
        raise SystemExit(f"Cannot add {package}; missing {path}")
    s = path.read_text(encoding="utf-8")
    line = "import " + package
    if line not in s:
        i = s.find("\n")
        if i < 0:
            raise SystemExit(f"Invalid Kotlin source: {path}")
        s = s[:i + 1] + "\n" + line + "\n" + s[i + 1:]
        path.write_text(s, encoding="utf-8")

# 1. Full-screen background footage receives a subtle frosted treatment underneath the glass UI.
dashboard = JAVA / "ui/screens/DashboardScreen.kt"
add_import(dashboard, "androidx.compose.ui.draw.blur")
s = dashboard.read_text(encoding="utf-8")
video_layer = """                onFailed = { videoFailed = true },
                modifier = Modifier.fillMaxSize()
            )"""
video_layer_glass = """                onFailed = { videoFailed = true },
                modifier = Modifier.fillMaxSize().blur(2.dp)
            )"""
if video_layer in s:
    s = s.replace(video_layer, video_layer_glass, 1)
elif video_layer_glass not in s:
    raise SystemExit("Cannot apply the frosted wallpaper layer to the home video.")
dashboard.write_text(s, encoding="utf-8")

# 2. Apply the same frosted wallpaper behind the new in-game menu and lighten the glass.
menu = JAVA / "BLClientBMenu.kt"
add_import(menu, "androidx.compose.ui.draw.blur")
add_import(menu, "androidx.compose.animation.core.animateFloatAsState")
add_import(menu, "androidx.compose.foundation.interaction.MutableInteractionSource")
add_import(menu, "androidx.compose.foundation.interaction.collectIsPressedAsState")
add_import(menu, "androidx.compose.ui.graphics.graphicsLayer")
b = menu.read_text(encoding="utf-8")
b = b.replace("private val BMenuSurface = Color(0xE8F0F4F8)",
              "private val BMenuSurface = Color(0xBFEAF1F7)")
b = b.replace("private val BMenuCard = Color(0xBFFFFFFF)",
              "private val BMenuCard = Color(0x8FFFFFFF)")
b = b.replace("private val BMenuLine = Color(0x66818E9B)",
              "private val BMenuLine = Color(0x66818E9B)")
old_bg = """                    modifier = Modifier.fillMaxSize()
                )
            }

            // Only taps outside the panel dismiss this menu"""
new_bg = """                    modifier = Modifier.fillMaxSize().blur(2.dp)
                )
            }

            // Only taps outside the panel dismiss this menu"""
if old_bg in b:
    b = b.replace(old_bg, new_bg, 1)
elif "modifier = Modifier.fillMaxSize().blur(2.dp)" not in b:
    raise SystemExit("Cannot apply the frosted wallpaper treatment behind the in-game menu.")

# Animate every common modern BL-Menu action on press. The action and callback remain unchanged.
action_start = b.find("private fun BMenuAction(")
action_end = b.find("@Composable\nprivate fun BMenuTabBar", action_start)
if action_start < 0 or action_end < 0:
    raise SystemExit("Cannot locate the shared BL-Menu action component.")
action = b[action_start:action_end]
action = action.replace(
    "    val shape = RoundedCornerShape(13.dp)\n",
    """    val shape = RoundedCornerShape(13.dp)
    val interactionSource = remember { MutableInteractionSource() }
    val pressed by interactionSource.collectIsPressedAsState()
    val actionScale by animateFloatAsState(
        targetValue = if (pressed) 0.975f else 1f,
        animationSpec = androidx.compose.animation.core.tween(125),
        label = "bounty-bmenu-action-press"
    )
""", 1)
action = action.replace(
    ".clickable(onClick = onClick)\n            .padding(horizontal = 10.dp, vertical = 9.dp)",
    """.clickable(
                interactionSource = interactionSource,
                indication = null,
                onClick = onClick
            )
            .graphicsLayer { scaleX = actionScale; scaleY = actionScale }
            .padding(horizontal = 10.dp, vertical = 9.dp)""", 1)
if "bounty-bmenu-action-press" not in action or "actionScale" not in action:
    raise SystemExit("The BL-Menu press animation was not attached to its shared action component.")
b = b[:action_start] + action + b[action_end:]
menu.write_text(b, encoding="utf-8")

# 3. Complete the versions page scroll and entrance animation imports after the 1.2.0 migration.
versions = JAVA / "ui/screens/BLVersionsScreen.kt"
for imp in (
    "androidx.compose.animation.AnimatedVisibility",
    "androidx.compose.animation.fadeIn",
    "androidx.compose.animation.fadeOut",
    "androidx.compose.animation.slideInVertically",
    "androidx.compose.animation.core.tween",
    "androidx.compose.foundation.verticalScroll",
):
    add_import(versions, imp)
v = versions.read_text(encoding="utf-8")
if ".verticalScroll(rememberScrollState())" not in v:
    anchor = """            modifier = Modifier.fillMaxSize()
                .padding(start = 15.dp, end = 15.dp, top = 13.dp, bottom = 8.dp),"""
    replacement = """            modifier = Modifier.fillMaxSize()
                .verticalScroll(rememberScrollState())
                .padding(start = 15.dp, end = 15.dp, top = 13.dp, bottom = 8.dp),"""
    if anchor not in v:
        raise SystemExit("Cannot make the full versions section scroll instead of pinning its header.")
    v = v.replace(anchor, replacement, 1)
if "AnimatedVisibility(" in v and "import androidx.compose.animation.AnimatedVisibility" not in v:
    raise SystemExit("Version-card entry animation import is missing.")
# Translate visible category names instead of leaving interface terms in English.
v = v.replace('RELEASE("Release")', 'RELEASE("Релиз")')
v = v.replace('SNAPSHOT("Snapshot")', 'SNAPSHOT("Снапшот")')
v = v.replace('BETA("Beta")', 'BETA("Бета")')
v = v.replace('ALPHA("Alpha")', 'ALPHA("Альфа")')
versions.write_text(v, encoding="utf-8")

# Check that the 1.2.0 scroll migration is active and the controls editor is still untouched.
if ".verticalScroll(rememberScrollState())" not in versions.read_text(encoding="utf-8"):
    raise SystemExit("The versions page header is still fixed outside the scroll container.")
if "BMenuSettingSlider" not in menu.read_text(encoding="utf-8"):
    raise SystemExit("The full old BL-Menu settings were not included.")
print("BOUNTY CLIENT 1.2.0: frosted home/in-game wallpaper, animated modern menu actions, and scrolling version header applied.")


# Continue with the first-run overlay and remaining legacy menu settings.
import runpy
runpy.run_path(str(ROOT / "tools/patch_bl_client_165.py"), run_name="__main__")
