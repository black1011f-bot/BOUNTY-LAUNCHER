#!/usr/bin/env python3
"""BOUNTY CLIENT 1.2.0: finish responsive BL-Menu and Liquid Glass media surfaces."""
from __future__ import annotations

from pathlib import Path
import base64
import io
from PIL import Image
import re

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
    r"(?m)^(?P<indent>[ \t]*)\.fillMaxHeight\(0\.94f\)\n"
    r"(?P=indent)\.fillMaxWidth\(0\.62f\)\n"
    r"(?P=indent)\.widthIn\(max = 420\.dp\)"
)
width_match, width_count = width_pattern.subn(
    lambda m: (
        m.group("indent") + ".fillMaxHeight(0.92f)\n" +
        m.group("indent") + ".fillMaxWidth(0.88f)\n" +
        m.group("indent") + ".widthIn(min = 300.dp, max = 520.dp)"
    ),
    b,
    count=1,
)
if width_count == 1:
    b = width_match
elif "fillMaxWidth(0.88f)" not in b or "widthIn(min = 300.dp, max = 520.dp)" not in b:
    raise SystemExit("Cannot locate the BL-Menu panel width; refusing an unsafe layout edit.")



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
    "androidx.compose.ui.graphics.graphicsLayer",
    "androidx.compose.foundation.Canvas",
    "androidx.compose.ui.geometry.Offset",
    "androidx.compose.animation.core.animateFloatAsState",
):
    add_import(download, package)
d = require(download)
d, card_fill_count = re.subn(
    r"Color\(0xED08090B\)",
    "Color(0xB20A1018)",
    d
)
if card_fill_count == 0 and "Color(0xB20A1018)" not in d:
    fill_lines = [
        f"{i + 1}: {line.strip()}"
        for i, line in enumerate(d.splitlines())
        if ".background(" in line or "Color(" in line and "0x" in line
    ]
    raise SystemExit("Cannot set the download card's translucent fill. Candidate lines: " + repr(fill_lines[:80]))

if "val downloadGlassReflection by animateFloatAsState" not in d:
    anchor = """    val percent = (fraction * 100f).toInt()
"""
    state = anchor + """    val downloadGlassReflection by animateFloatAsState(
        targetValue = 0.15f + fraction * 0.78f,
        label = "download-glass-reflection"
    )
"""
    if d.count(anchor) != 1:
        raise SystemExit("Cannot locate the download-progress percentage state.")
    d = d.replace(anchor, state, 1)


if "bounty_background_secondary" not in d:
    function_start = d.find("fun NuxDownloadProgressDialog(")
    box_token = d.find("BoxWithConstraints", function_start)
    brace_index = d.find("{", box_token) if box_token >= 0 else -1
    if function_start < 0 or box_token < 0 or brace_index < 0:
        raise SystemExit("Cannot locate the download dialog's full-screen BoxWithConstraints.")
    backdrop = """ 
        Image(
            painter = painterResource(com.israadev.nuxlauncher.R.drawable.bounty_background_secondary),
            contentDescription = null,
            contentScale = ContentScale.Crop,
            modifier = Modifier.matchParentSize().blur(15.dp).graphicsLayer(alpha = 0.30f)
        )
        Box(
            Modifier.matchParentSize().background(
                Brush.verticalGradient(
                    listOf(Color(0xB6070A12), Color(0x96101A28))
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
"""
    d = d[:brace_index + 1] + backdrop + d[brace_index + 1:]

if "Color(0xB20A1018)" not in d:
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
# Turn the onboarding primary action into a real translucent glass control too.
old_primary_button = """                        Button(
                            onClick = { if (pageIndex < pages.lastIndex) pageIndex++ else complete() },
                            shape = RoundedCornerShape(12.dp),
                            colors = ButtonDefaults.buttonColors(containerColor = Color(0xFF353D47), contentColor = Color.White)
                        ) {"""
new_primary_button = """                        OutlinedButton(
                            onClick = { if (pageIndex < pages.lastIndex) pageIndex++ else complete() },
                            shape = RoundedCornerShape(12.dp),
                            border = androidx.compose.foundation.BorderStroke(1.dp, Color.White.copy(alpha = 0.42f)),
                            colors = ButtonDefaults.outlinedButtonColors(
                                containerColor = Color.White.copy(alpha = 0.10f),
                                contentColor = Color.White
                            )
                        ) {"""
if old_primary_button in s:
    s = s.replace(old_primary_button, new_primary_button, 1)
elif "onClick = { if (pageIndex < pages.lastIndex) pageIndex++ else complete() }" not in s or "outlinedButtonColors(" not in s:
    raise SystemExit("Cannot convert the onboarding primary action to Liquid Glass safely.")
splash.write_text(s, encoding="utf-8")

# 4. Glassify the cancel action and compact download bar without changing download callbacks.
cancel_anchor = """                        Button(onClick = onCancel, modifier = Modifier.weight(1f).height(46.dp),
                            shape = RoundedCornerShape(13.dp),
                            colors = ButtonDefaults.buttonColors(containerColor = Color.White, contentColor = Color.Black)) {"""
cancel_replacement = """                        OutlinedButton(onClick = onCancel, modifier = Modifier.weight(1f).height(46.dp),
                            shape = RoundedCornerShape(13.dp),
                            border = androidx.compose.foundation.BorderStroke(1.dp, Color.White.copy(alpha = 0.42f)),
                            colors = ButtonDefaults.outlinedButtonColors(
                                containerColor = Color.White.copy(alpha = 0.10f), contentColor = Color.White
                            )) {"""
if cancel_anchor in d:
    d = d.replace(cancel_anchor, cancel_replacement, 1)
elif "OutlinedButton(onClick = onCancel" not in d:
    raise SystemExit("Cannot locate the download cancel control for Liquid Glass conversion.")
d = d.replace("color = Color(0xD90A0A0A), shape = RoundedCornerShape(15.dp)",
              "color = Color(0xA60A1018), shape = RoundedCornerShape(15.dp)", 1)
d = d.replace("trackColor = Color(0xFF303741)",
              "trackColor = Color(0x55303A48)", 1)
download.write_text(d, encoding="utf-8")

# The earlier wallpaper patch copies the intro source before this final pass. Copy the
# fully updated two-photo/cross-fade splash now so the compiled APK uses the same source.
app_splash = JAVA / "ui/screens/BLLaunchExperience.kt"
app_splash.parent.mkdir(parents=True, exist_ok=True)
app_splash.write_text(s, encoding="utf-8")

# 5. Confirm Russian, app icon, both wallpapers, copied intro and glass action states.


# 5. Confirm the global language default remains Russian and the exact user icon remains
# the manifest launcher icon; do not generate or replace the user's image.
tr = require(ROOT / "BL-CLIENT-ANDROID/Tr.kt")
if "const val DEFAULT_CHOICE = RU" not in tr:
    raise SystemExit("Russian is no longer the default interface language.")
manifest = require(APP / "src/main/AndroidManifest.xml")
if "@mipmap/bl_client_launcher_icon" not in manifest:
    raise SystemExit("Android launcher manifest is not using the user's own app icon.")

# Confirm the exact icon source is high-resolution and was installed as the density master.
icon_source = ROOT / "BL-CLIENT-ANDROID/assets/bounty_launcher_icon_arm64.webp.b64"
icon_bytes = base64.b64decode(icon_source.read_text(encoding="ascii").strip(), validate=True)
with Image.open(io.BytesIO(icon_bytes)) as user_icon:
    user_icon.load()
    if user_icon.format != "WEBP" or user_icon.width != user_icon.height or user_icon.width < 256:
        raise SystemExit(f"New user app icon must be square WebP >=256px; got {user_icon.format} {user_icon.size}.")
app_splash = require(JAVA / "ui/screens/BLLaunchExperience.kt")
if "secondaryWallpaperAlpha" not in app_splash or "bounty_background_secondary" not in app_splash:
    raise SystemExit("The compiled app splash has not received both user wallpapers.")
if "OutlinedButton(" not in app_splash or "outlinedButtonColors(" not in app_splash:
    raise SystemExit("The splash primary action is not using the Liquid Glass button style.")

# The 1.2.0 patch chain creates both photo resources from the exact user uploads.
for path in (
    APP / "src/main/res/drawable-nodpi/bounty_background_primary.webp",
    APP / "src/main/res/drawable-nodpi/bounty_background_secondary.webp",
    APP / "src/main/res/mipmap-xxxhdpi/bl_client_launcher_icon.png",
):
    if not path.is_file() or path.stat().st_size == 0:
        raise SystemExit(f"Required user asset is missing after asset installation: {path}")

print("BOUNTY CLIENT 1.2.0: responsive BL-Menu, restored legacy controls, translucent animated glass buttons, two user wallpapers across screens and dialogs, Russian default, and the new user icon source verified.")
