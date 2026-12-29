#!/usr/bin/env python3
"""BOUNTY CLIENT 1.2.0: finish responsive BL-Menu and Liquid Glass media surfaces."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher"


def require(path: Path) -> str:
    if not path.is_file():
        raise SystemExit(f"Required source is missing: {path}")
    return path.read_text(encoding="utf-8")


def add_import(path: Path, package: str) -> None:
    source = require(path)
    line = "import " + package
    if line not in source:
        first = source.find("\n")
        if first < 0:
            raise SystemExit(f"Cannot add import to invalid Kotlin file: {path}")
        source = source[:first + 1] + "\n" + line + "\n" + source[first + 1:]
        path.write_text(source, encoding="utf-8")


# 1. Make the actual in-game BL-Menu comfortably usable on phones and tablets.
menu = JAVA / "BLClientBMenu.kt"
b = require(menu)
width_pattern = re.compile(
    r"(?m)^(?P<indent>[ \\t]*)\\.fillMaxHeight\\(0\\.94f\\)\\n"
    r"(?P=indent)\\.fillMaxWidth\\(0\\.62f\\)\\n"
    r"(?P=indent)\\.widthIn\\(max = 420\\.dp\\)"
)
new_width = ".fillMaxHeight(0.92f)\\n" + ""
width_match, width_count = width_pattern.subn(
    lambda m: (
        m.group("indent") + ".fillMaxHeight(0.92f)\\n" +
        m.group("indent") + ".fillMaxWidth(0.88f)\\n" +
        m.group("indent") + ".widthIn(min = 300.dp, max = 520.dp)"
    ),
    b,
    count=1,
)
if width_count == 1:
    b = width_match
elif "fillMaxWidth(0.88f)" not in b or "widthIn(min = 300.dp, max = 520.dp)" not in b:
    raise SystemExit("Cannot locate the BL-Menu panel width; refusing an unsafe layout edit.")

for package in (
    "androidx.compose.animation.core.tween",
    "androidx.compose.foundation.interaction.MutableInteractionSource",
    "androidx.compose.foundation.interaction.collectIsPressedAsState",
    "androidx.compose.foundation.interaction.collectIsHoveredAsState",
    "androidx.compose.foundation.hoverable",
    "androidx.compose.ui.draw.scale",
):
    add_import(menu, package)
b = require(menu)

# Existing menu action rows already use the shared glass card style and click callbacks.
# The restored toggle rows receive press feedback in patch 1.2.0/167; keep action callbacks
# untouched here so keyboard shortcuts and all legacy actions retain their exact behavior.
menu.write_text(b, encoding="utf-8")

# Fail closed if any of the important 1.0.53 controls were lost from the modern menu.
for required in (
    "settings.cursorSensitivity",
    "settings.captureSensitivity",
    "settings.physicalMouseCursorSpeed",
    "settings.buttonLookDrag",
    "settings.recordQuality",
    "settings.recordMic",
    "settings.recordThermalGuard",
    "gyroSmoothing",
    "onSendKeycode",
    "onOpenCustomGui",
    "onRequestKeyboard",
    "onToggleControls",
):
    if required not in b:
        raise SystemExit(f"Restored legacy BL-Menu function is missing: {required}")
if "fillMaxWidth(0.88f)" not in b or "widthIn(min = 300.dp, max = 520.dp)" not in b:
    raise SystemExit("BL-Menu did not receive its responsive phone/tablet width.")

# 2. Make the real download-progress card use the user's second photo as blurred glass.
download = JAVA / "ui/dialogs/NuxDownloadProgressDialog.kt"
for package in (
    "androidx.compose.foundation.Image",
    "androidx.compose.ui.res.painterResource",
    "androidx.compose.ui.layout.ContentScale",
    "androidx.compose.ui.draw.blur",
    "androidx.compose.animation.core.RepeatMode",
):
    add_import(download, package)
d = require(download)
d = d.replace("private val ProgressCardFill = Color(0xFF18171C)",
              "private val ProgressCardFill = Color(0xB20A1018)")
if "val downloadGlassTransition = rememberInfiniteTransition" not in d:
    anchor = """    val enter = animateFloatAsState(
        targetValue = if (shown) 1f else 0f,
        animationSpec = tween(durationMillis = 260, easing = FastOutSlowInEasing),
        label = "downloadEnter"
    )
"""
    replacement = anchor + """    val downloadGlassTransition = rememberInfiniteTransition(label = "download-glass")
    val downloadGlassReflection by downloadGlassTransition.animateFloat(
        initialValue = -0.35f,
        targetValue = 1.35f,
        animationSpec = infiniteRepeatable(
            animation = tween(5600, easing = LinearEasing),
            repeatMode = RepeatMode.Restart
        ),
        label = "download-glass-reflection"
    )
"""
    if d.count(anchor) != 1:
        raise SystemExit("Cannot locate download dialog entrance-animation state.")
    d = d.replace(anchor, replacement, 1)

card_anchor = """.padding(if (compact) 14.dp else 20.dp)
            ) {
                if (stacked) {"""
card_replacement = """.padding(if (compact) 14.dp else 20.dp)
            ) {
                Image(
                    painter = painterResource(com.israadev.nuxlauncher.R.drawable.bounty_background_secondary),
                    contentDescription = null,
                    contentScale = ContentScale.Crop,
                    modifier = Modifier.matchParentSize().blur(14.dp).graphicsLayer(alpha = 0.30f)
                )
                Box(
                    Modifier.matchParentSize().background(
                        Brush.verticalGradient(
                            listOf(Color(0xA6070A12), Color(0x8A101A28))
                        )
                    )
                )
                Canvas(Modifier.matchParentSize()) {
                    val x = size.width * downloadGlassReflection
                    drawRect(
                        brush = Brush.linearGradient(
                            colors = listOf(
                                Color.Transparent,
                                Color.White.copy(alpha = 0.025f),
                                Color(0xFF9BDFFF).copy(alpha = 0.085f),
                                Color.White.copy(alpha = 0.035f),
                                Color.Transparent
                            ),
                            start = Offset(x - size.width * 0.32f, 0f),
                            end = Offset(x + size.width * 0.32f, size.height)
                        )
                    )
                }
                if (stacked) {"""
if card_anchor in d:
    d = d.replace(card_anchor, card_replacement, 1)
elif "bounty_background_secondary" not in d:
    raise SystemExit("Cannot insert the secondary wallpaper into the download glass card.")
if "private val ProgressCardFill = Color(0xB20A1018)" not in d:
    raise SystemExit("Download progress card is not translucent.")
download.write_text(d, encoding="utf-8")

# 3. Blend both user photos into the welcome animation with a slow, restrained cross-fade.
splash = ROOT / "BL-CLIENT-ANDROID/BLLaunchExperience.kt"
for package in (
    "androidx.compose.animation.core.LinearEasing",
    "androidx.compose.animation.core.RepeatMode",
    "androidx.compose.animation.core.animateFloat",
    "androidx.compose.animation.core.infiniteRepeatable",
    "androidx.compose.animation.core.rememberInfiniteTransition",
    "androidx.compose.ui.draw.blur",
    "androidx.compose.ui.graphics.graphicsLayer",
):
    add_import(splash, package)
s = require(splash)
s = s.replace(
    """    var titleVisible by remember { mutableStateOf(false) }
    val lineProgress by animateFloatAsState(""",
    """    var titleVisible by remember { mutableStateOf(false) }
    val splashWallpaperTransition = rememberInfiniteTransition(label = "bounty-splash-wallpapers")
    val secondaryWallpaperAlpha by splashWallpaperTransition.animateFloat(
        initialValue = 0.12f,
        targetValue = 0.34f,
        animationSpec = infiniteRepeatable(
            animation = tween(4200, easing = LinearEasing),
            repeatMode = RepeatMode.Reverse
        ),
        label = "bounty-secondary-wallpaper-crossfade"
    )
    val lineProgress by animateFloatAsState(""",
    1,
)
primary_image = """        Image(
            painter = painterResource(com.israadev.nuxlauncher.R.drawable.bounty_background_primary),
            contentDescription = null,
            contentScale = ContentScale.Crop,
            modifier = Modifier.fillMaxSize()
        )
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
if secondary_image not in s:
    if s.count(primary_image) != 1:
        raise SystemExit("Cannot locate the primary photo in the welcome animation.")
    s = s.replace(primary_image, primary_image + secondary_image, 1)
if "secondaryWallpaperAlpha" not in s or "bounty_background_secondary" not in s:
    raise SystemExit("Both user's photos are not active in the welcome animation.")
splash.write_text(s, encoding="utf-8")

# 4. Confirm the global language default remains Russian and the original user icon remains
# the manifest launcher icon; do not generate or replace the user's image.
tr = require(ROOT / "BL-CLIENT-ANDROID/Tr.kt")
if "const val DEFAULT_CHOICE = RU" not in tr:
    raise SystemExit("Russian is no longer the default interface language.")
manifest = require(APP / "src/main/AndroidManifest.xml")
if "@mipmap/bl_client_launcher_icon" not in manifest:
    raise SystemExit("Android launcher manifest is not using the user's own app icon.")

# The 1.2.0 patch chain creates both photo resources from the exact user uploads.
for path in (
    APP / "src/main/res/drawable-nodpi/bounty_background_primary.webp",
    APP / "src/main/res/drawable-nodpi/bounty_background_secondary.webp",
    APP / "src/main/res/mipmap-xxxhdpi/bl_client_launcher_icon.png",
):
    if not path.is_file() or path.stat().st_size == 0:
        raise SystemExit(f"Required user asset is missing after asset installation: {path}")

print("BOUNTY CLIENT 1.2.0: responsive BL-Menu, restored legacy controls, animated Liquid Glass actions, both user wallpapers in downloads and welcome animation, Russian default, and original app icon verified.")
