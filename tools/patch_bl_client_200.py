#!/usr/bin/env python3
"""BOUNTY Launcher 1.2.02: completely remove all first-launch onboarding/tutorial UI."""

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
JAVA = ROOT / "third_party/AmberLauncher/app/src/main/java/com/israadev/nuxlauncher"
SCREENS = JAVA / "ui/screens"


def require(path: Path) -> str:
    if not path.is_file():
        raise SystemExit("Required launcher source is missing: " + str(path))
    return path.read_text(encoding="utf-8")


def remove_imports(source: str, packages: tuple[str, ...]) -> str:
    for package in packages:
        source = source.replace("import " + package + "\n", "")
    return source


# 1. Keep the startup splash, startup sound and 1.5-second timing, but remove
#    SharedPreferences, the first-run flag, the controller and its composition local.
launch_path = SCREENS / "BLLaunchExperience.kt"
launch = require(launch_path)
function_start = "@Composable\nfun BLLaunchExperience(content: @Composable () -> Unit) {"
splash_start = "\n@Composable\nprivate fun BLIntroSplash"
start = launch.find(function_start)
end = launch.find(splash_start, start + len(function_start)) if start >= 0 else -1

clean_launch_function = """@Composable
fun BLLaunchExperience(content: @Composable () -> Unit) {
    var splashVisible by rememberSaveable { mutableStateOf(true) }

    LaunchedEffect(Unit) {
        BLSoundEffects.playStartup()
        delay(1500)
        splashVisible = false
    }

    Box(Modifier.fillMaxSize()) {
        content()
        AnimatedVisibility(
            visible = splashVisible,
            enter = fadeIn(tween(160)),
            exit = fadeOut(tween(280))
        ) {
            BLIntroSplash()
        }
    }
}
"""

if start >= 0 and end > start:
    launch = launch[:start] + clean_launch_function + launch[end:]
elif clean_launch_function not in launch:
    raise SystemExit("Cannot safely locate BLLaunchExperience() to remove first-run onboarding.")

# The five-page welcome/tutorial dialog is the final declaration in this source.
guide_dialog = "\nprivate data class GuidePage("
if guide_dialog in launch:
    launch = launch[:launch.find(guide_dialog)].rstrip() + "\n"
elif "BLGuideDialog" in launch or "GuidePage" in launch:
    raise SystemExit("Unexpected partial first-run dialog remains in BLLaunchExperience.kt.")

launch = remove_imports(
    launch,
    (
        "androidx.activity.compose.BackHandler",
        "androidx.compose.animation.AnimatedContent",
        "androidx.compose.animation.slideInHorizontally",
        "androidx.compose.animation.slideOutHorizontally",
        "androidx.compose.animation.togetherWith",
        "androidx.compose.foundation.Canvas",
        "androidx.compose.material3.Button",
        "androidx.compose.material3.ButtonDefaults",
        "androidx.compose.material3.OutlinedButton",
        "androidx.compose.material3.Surface",
        "com.israadev.nuxlauncher.ui.i18n.Text",
        "androidx.compose.ui.geometry.Offset",
        "androidx.compose.ui.graphics.Brush",
        "androidx.compose.ui.graphics.drawscope.Stroke",
        "androidx.compose.ui.platform.LocalContext",
        "androidx.compose.ui.text.font.FontStyle",
        "androidx.compose.ui.text.font.FontWeight",
        "androidx.compose.ui.unit.sp",
        "androidx.compose.ui.window.Dialog",
        "androidx.compose.ui.window.DialogProperties",
    ),
)
launch = launch.replace(
    "private val BLIntroBlack = Color(0xFF07090C)\n"
    "private val BLIntroWhite = Color(0xFFF4F6F8)\n"
    "private val BLIntroMuted = Color(0xFFB2B8C2)\n\n",
    "",
)
launch_path.write_text(launch, encoding="utf-8")

# 2. Remove all spotlight target tracking and the seven-step overlay from Home.
home_path = SCREENS / "BLHomeScene.kt"
home = require(home_path)
home = home.replace("    val guideController = LocalBLGuideController.current\n", "")
home = re.sub(
    r"\s*\.onGloballyPositioned\s*\{\s*guideController\?\.capture\([^\n]*?\)\s*\}",
    "",
    home,
)
home = home.replace("        guideController?.let { BLSpotlightGuideOverlay(it) }\n", "")
home = remove_imports(
    home,
    (
        "androidx.compose.ui.layout.boundsInRoot",
        "androidx.compose.ui.layout.onGloballyPositioned",
    ),
)
home_path.write_text(home, encoding="utf-8")

# 3. Delete the spotlight guide source from both the app tree and the migration
#    sources, if present. No onboarding implementation is retained in the APK.
for guide_path in list(JAVA.rglob("BLSpotlightGuide.kt")) + [ROOT / "BL-CLIENT-ANDROID/BLSpotlightGuide.kt"]:
    if guide_path.is_file():
        guide_path.unlink()

# 4. Verify the app still has its minimalist user-wallpaper splash and no
#    first-run tutorial, guide controller, spotlight overlay or persisted guide gate.
launch = require(launch_path)
home = require(home_path)
required_launch = (
    "BLSoundEffects.playStartup()",
    "delay(1500)",
    "AnimatedVisibility(",
    "BLIntroSplash()",
    "rememberSaveable",
)
for token in required_launch:
    if token not in launch:
        raise SystemExit("Startup splash behavior was unintentionally removed: " + token)

for token in (
    "first_spotlight_guide_091_done",
    "BLGuideDialog",
    "GuidePage",
    "BLGuideController",
    "LocalBLGuideController",
    "BLSpotlightGuideOverlay",
):
    if token in launch or token in home:
        raise SystemExit("First-launch onboarding reference remains: " + token)

for path in JAVA.rglob("*.kt"):
    source = path.read_text(encoding="utf-8")
    for token in (
        "BLGuideDialog",
        "BLGuideController",
        "LocalBLGuideController",
        "BLSpotlightGuideOverlay",
        "first_spotlight_guide_091_done",
        "showBlGuide",
    ):
        if token in source:
            raise SystemExit(f"First-launch tutorial reference remains in {path}: {token}")

if "R.drawable.bounty_background_primary" not in launch or "Color(0xFF08090B)" not in launch:
    raise SystemExit("The user's wallpaper or black app-entry loading indicator was changed.")

if any(JAVA.rglob("BLSpotlightGuide.kt")):
    raise SystemExit("The spotlight tutorial source file was not removed.")

print(
    "BOUNTY Launcher 1.2.02: removed the five-page first-visit dialog, the seven-step spotlight guide, "
    "the first-run preference gate, all guide state/target tracking and tutorial source files. "
    "The user's wallpaper splash, black progress indicator, startup sound and 1.5-second timing remain."
)
