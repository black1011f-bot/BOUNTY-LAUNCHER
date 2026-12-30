#!/usr/bin/env python3
"""BOUNTY Launcher 1.2.01: minimal app-entry splash with the user's wallpaper and black loading bar."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JAVA = ROOT / "third_party/AmberLauncher/app/src/main/java/com/israadev/nuxlauncher"


def require(path: Path) -> str:
    if not path.is_file():
        raise SystemExit("Required app-entry splash source is missing: " + str(path))
    return path.read_text(encoding="utf-8")


def add_import(source: str, package: str) -> str:
    line = "import " + package
    if line in source:
        return source
    first = source.find("\n")
    if first < 0:
        raise SystemExit("Cannot add import to an invalid Kotlin source.")
    return source[:first + 1] + "\n" + line + "\n" + source[first + 1:]


path = JAVA / "ui/screens/BLLaunchExperience.kt"
source = require(path)

# patch180 creates this generated file after cleaning the first-visit wallpaper.
start_marker = "@Composable\nprivate fun BLIntroSplash() = BLAccountTheme {"
start = source.find(start_marker)
if start < 0:
    raise SystemExit("Cannot locate the generated app-entry splash from patch180.")
end_marker = "\nprivate data class GuidePage("
end = source.find(end_marker, start + len(start_marker))
if end < 0:
    raise SystemExit("Cannot locate the end of BLIntroSplash before GuidePage.")
existing = source[start:end]

# Keep only the user's primary wallpaper and one indeterminate loading bar.
# There is intentionally no logo, text, percentage, icon, card, button or onboarding content.
minimal_splash = """@Composable
private fun BLIntroSplash() {
    val transition = rememberInfiniteTransition(label = "bounty-entry-loading")
    val position by transition.animateFloat(
        initialValue = 0f,
        targetValue = 1f,
        animationSpec = infiniteRepeatable(
            animation = tween(1250, easing = LinearEasing),
            repeatMode = RepeatMode.Restart
        ),
        label = "bounty-entry-loading-position"
    )

    BoxWithConstraints(Modifier.fillMaxSize()) {
        Image(
            painter = painterResource(com.israadev.nuxlauncher.R.drawable.bounty_background_primary),
            contentDescription = null,
            contentScale = ContentScale.Crop,
            modifier = Modifier.fillMaxSize()
        )

        BoxWithConstraints(
            modifier = Modifier
                .align(Alignment.BottomCenter)
                .padding(bottom = 48.dp)
                .width(172.dp)
                .height(4.dp)
                .clip(CircleShape)
                .background(Color.White.copy(alpha = 0.42f))
        ) {
            val segmentWidth = maxWidth * 0.28f
            Box(
                modifier = Modifier
                    .align(Alignment.CenterStart)
                    .offset(x = (maxWidth + segmentWidth) * position - segmentWidth)
                    .width(segmentWidth)
                    .fillMaxHeight()
                    .clip(CircleShape)
                    .background(Color(0xFF08090B))
            )
        }
    }
}
"""

# Ensure source baseline has not changed unexpectedly before replacing the entire composable.
if "BLGuideDialog(onDismiss: () -> Unit)" not in source:
    raise SystemExit("First-run guide declaration is missing; refusing to replace the wrong screen.")
source = source[:start] + minimal_splash + source[end:]

for package in (
    "androidx.compose.animation.core.LinearEasing",
    "androidx.compose.animation.core.RepeatMode",
    "androidx.compose.animation.core.animateFloat",
    "androidx.compose.animation.core.infiniteRepeatable",
    "androidx.compose.animation.core.rememberInfiniteTransition",
    "androidx.compose.animation.core.tween",
    "androidx.compose.foundation.layout.BoxWithConstraints",
    "androidx.compose.foundation.layout.fillMaxHeight",
    "androidx.compose.foundation.layout.offset",
    "androidx.compose.foundation.layout.width",
):
    source = add_import(source, package)

path.write_text(source, encoding="utf-8")

# Static validation of the final splash only; keep first-run tutorial and startup timer intact.
start = source.find("@Composable\nprivate fun BLIntroSplash() {")
end = source.find(end_marker, start + 1)
if start < 0 or end < 0:
    raise SystemExit("Minimal splash was not written correctly.")
final_splash = source[start:end]

for token in (
    "R.drawable.bounty_background_primary",
    "bounty-entry-loading-position",
    "Color(0xFF08090B)",
    "Color.White.copy(alpha = 0.42f)",
    "repeatMode = RepeatMode.Restart",
):
    if token not in final_splash:
        raise SystemExit("Minimal app-entry splash validation failed: " + token)

for forbidden in (
    "Text(",
    "Icon(",
    "Button(",
    "BLAccountTheme",
    "blLiquidGlass",
    "bounty_background_secondary",
    "painterResource(com.israadev.nuxlauncher.R.drawable.bl_loading_background)",
):
    if forbidden in final_splash:
        raise SystemExit("The app-entry splash still contains an unwanted element: " + forbidden)

if "delay(1500)" not in source or "guideController.start()" not in source:
    raise SystemExit("Startup timing or the separate first-run guide flow was modified unexpectedly.")

print(
    "BOUNTY Launcher 1.2.01: app entry now displays only the user's primary wallpaper and a smooth, "
    "indeterminate black loading segment on a subtle translucent track. Startup timing, sound and the "
    "separate first-run tutorial flow are unchanged."
)
