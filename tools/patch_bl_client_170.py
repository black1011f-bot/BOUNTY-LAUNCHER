#!/usr/bin/env python3
"""BOUNTY CLIENT 1.2.01: polish the actual custom Minecraft download glass panel."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JAVA = ROOT / "third_party/AmberLauncher/app/src/main/java/com/israadev/nuxlauncher"


def require(path: Path) -> str:
    if not path.is_file():
        raise SystemExit(f"Required source is missing: {path}")
    return path.read_text(encoding="utf-8")


def add_import(source: str, package: str) -> str:
    line = "import " + package
    if line in source:
        return source
    first = source.find("\n")
    if first < 0:
        raise SystemExit("Cannot add Kotlin import to malformed download dialog.")
    return source[:first + 1] + "\n" + line + "\n" + source[first + 1:]


download = JAVA / "ui/dialogs/NuxDownloadProgressDialog.kt"
d = require(download)

# This project uses its own full-screen download dialog (BoxWithConstraints,
# BLDownloadCard and DownloadMiniBar), not AmberLauncher's retired ProgressCard API.
if "BoxWithConstraints(Modifier.fillMaxSize())" not in d:
    raise SystemExit("The current BOUNTY download dialog was not generated.")

for package in (
    "androidx.compose.animation.core.LinearEasing",
    "androidx.compose.animation.core.animateFloat",
    "androidx.compose.animation.core.infiniteRepeatable",
    "androidx.compose.animation.core.rememberInfiniteTransition",
    "androidx.compose.animation.core.tween",
    "androidx.compose.ui.draw.drawBehind",
    "androidx.compose.ui.draw.shadow",
    "androidx.compose.ui.geometry.Offset",
):
    d = add_import(d, package)

# Use the second supplied wallpaper, softly blurred behind the information card.
if "R.drawable.bounty_background_secondary" not in d:
    raise SystemExit("The download screen is missing the user's secondary wallpaper.")
d = d.replace(
    ".blur(13.dp).graphicsLayer(alpha = 0.78f)",
    ".blur(9.dp).graphicsLayer(alpha = 0.82f)",
    1
)
if ".blur(9.dp).graphicsLayer(alpha = 0.82f)" not in d:
    raise SystemExit("Cannot verify the download wallpaper blur.")

# A continuously moving sheen on the card. It is decorative only and does not
# modify the real progress, pause/resume, cancel, speed, byte count or ETA state.
if "download-card-iridescence-position" not in d:
    percent_anchor = "    val percent = (fraction * 100f).toInt()\n"
    if d.count(percent_anchor) != 1:
        raise SystemExit("Cannot locate the download percentage state.")
    state = percent_anchor + """    val downloadGlassTransition = rememberInfiniteTransition(label = "download-card-iridescence")
    val downloadGlassSheen by downloadGlassTransition.animateFloat(
        initialValue = -0.35f,
        targetValue = 1.35f,
        animationSpec = infiniteRepeatable(
            animation = tween(5600, easing = LinearEasing)
        ),
        label = "download-card-iridescence-position"
    )
"""
    d = d.replace(percent_anchor, state, 1)

old_card = """                    .clip(RoundedCornerShape(20.dp))
                    .background(Color(0xED08090B))
                    .border(1.dp, Color.White.copy(alpha = 0.20f), RoundedCornerShape(20.dp))
                    .padding(horizontal = if (compact) 15.dp else 22.dp, vertical = if (compact) 12.dp else 18.dp),"""
new_card = """                    .shadow(26.dp, RoundedCornerShape(20.dp), clip = false)
                    .clip(RoundedCornerShape(20.dp))
                    .background(
                        Brush.verticalGradient(
                            listOf(
                                Color(0xDDF5F8FB),
                                Color(0xBFE1ECF3),
                                Color(0xD2EDF3F7)
                            )
                        ),
                        RoundedCornerShape(20.dp)
                    )
                    .drawBehind {
                        val x = size.width * downloadGlassSheen
                        drawRect(
                            brush = Brush.linearGradient(
                                colors = listOf(
                                    Color.Transparent,
                                    Color.White.copy(alpha = 0.12f),
                                    Color(0xFF9BDFFF).copy(alpha = 0.13f),
                                    Color.White.copy(alpha = 0.045f),
                                    Color.Transparent
                                ),
                                start = Offset(x - size.width * 0.34f, 0f),
                                end = Offset(x + size.width * 0.34f, size.height)
                            )
                        )
                        drawLine(
                            color = Color.White.copy(alpha = 0.62f),
                            start = Offset(15.dp.toPx(), 1.dp.toPx()),
                            end = Offset((size.width - 15.dp.toPx()).coerceAtLeast(15.dp.toPx()), 1.dp.toPx()),
                            strokeWidth = 1.dp.toPx()
                        )
                    }
                    .border(
                        1.dp,
                        Brush.linearGradient(
                            listOf(
                                Color.White.copy(alpha = 0.92f),
                                Color(0xFF9DB6C9).copy(alpha = 0.58f),
                                Color.White.copy(alpha = 0.42f)
                            )
                        ),
                        RoundedCornerShape(20.dp)
                    )
                    .padding(horizontal = if (compact) 15.dp else 22.dp, vertical = if (compact) 12.dp else 18.dp),"""
if old_card in d:
    d = d.replace(old_card, new_card, 1)
elif ".shadow(26.dp, RoundedCornerShape(20.dp)" not in d or "downloadGlassSheen" not in d:
    raise SystemExit("Cannot locate the actual download card; refusing to alter unrelated components.")

# The compact download bar uses the same pale translucent glass material.
mini_start = d.find("fun DownloadMiniBar(")
if mini_start < 0:
    raise SystemExit("The compact download bar function is missing.")
mini_end = d.find("\\n}\\n", mini_start)
if mini_end < 0:
    raise SystemExit("Cannot locate the end of DownloadMiniBar.")
mini = d[mini_start:mini_end]
for old_fill in (
    ".background(Color(0xD90A0A0A), shape)",
    ".background(Color(0xDDF2F5F8), shape)",
    ".background(Color(0xA64A6078), shape)",
):
    mini = mini.replace(old_fill, ".background(Color(0xBCEAF2F8), shape)", 1)
d = d[:mini_start] + mini + d[mini_end:]
d = d.replace(
    ".background(Color(0xDDF2F5F8), shape)",
    ".background(Color(0xBCEAF2F8), shape)",
    1
)
d = d.replace(
    ".background(Color(0xA64A6078), shape)",
    ".background(Color(0xBCEAF2F8), shape)",
    1
)
d = d.replace(
    ".border(1.dp, Color.White.copy(alpha = 0.24f), shape)",
    ".border(1.dp, Brush.linearGradient(listOf(Color.White.copy(alpha = 0.80f), Color(0xFF9DB6C9).copy(alpha = 0.48f))), shape)",
    1
)

download.write_text(d, encoding="utf-8")

for token in (
    "R.drawable.bounty_background_secondary",
    ".blur(9.dp).graphicsLayer(alpha = 0.82f)",
    "download-card-iridescence-position",
    ".shadow(26.dp, RoundedCornerShape(20.dp)",
    "Color(0xDDF5F8FB)",
    "Color(0xBCEAF2F8)",
    "downloadGlassSheen",
):
    if token not in d:
        raise SystemExit("Liquid Glass download screen verification failed: " + token)

print("BOUNTY CLIENT 1.2.01: download screen uses the user's secondary wallpaper, soft blur, translucent glass, depth, a moving highlight, and a compact matching glass bar.")
