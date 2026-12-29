#!/usr/bin/env python3
"""BOUNTY CLIENT 1.2.0: Liquid Glass Minecraft download progress screen."""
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

# This is the progress overlay displayed by the Play action when Minecraft is not installed.
# It shows only the user's second photo, softly blurred behind the glass panel.
d = d.replace(
    "modifier = Modifier.matchParentSize().blur(15.dp).graphicsLayer(alpha = 0.30f)",
    "modifier = Modifier.matchParentSize().blur(9.dp).graphicsLayer(alpha = 0.76f)",
    1
)
d = d.replace(
    "listOf(Color(0xB6070A12), Color(0x96101A28))",
    "listOf(Color(0x52070D15), Color(0x78070D15))",
    1
)
if "bounty_background_secondary" not in d:
    raise SystemExit("The download screen is missing the user's secondary wallpaper.")

# Continuously moving sheen on the glass surface. It does not alter download state.
if "download-card-iridescence-position" not in d:
    anchor = "    val percent = (fraction * 100f).toInt()\n"
    if d.count(anchor) != 1:
        raise SystemExit("Cannot locate the download percentage state.")
    state = anchor + """    val glassTransition = rememberInfiniteTransition(label = "download-card-iridescence")
    val glassSheen by glassTransition.animateFloat(
        initialValue = -0.35f,
        targetValue = 1.35f,
        animationSpec = infiniteRepeatable(
            animation = tween(5600, easing = LinearEasing)
        ),
        label = "download-card-iridescence-position"
    )
"""
    d = d.replace(anchor, state, 1)

# Frosted translucent card, polished rim, depth and a moving reflection.
card_old = """                    .graphicsLayer {
                        val e = enter.value
                        alpha = e
                        scaleX = 0.94f + 0.06f * e
                        scaleY = 0.94f + 0.06f * e
                    }
                    .clip(ProgressCardShape)
                    .background(ProgressCardFill, ProgressCardShape)
                    .border(1.dp, AmberUi.OutlineStrong, ProgressCardShape)
                    .padding(if (compact) 14.dp else 20.dp)"""
card_new = """                    .graphicsLayer {
                        val e = enter.value
                        alpha = e
                        scaleX = 0.94f + 0.06f * e
                        scaleY = 0.94f + 0.06f * e
                    }
                    .shadow(26.dp, ProgressCardShape, clip = false)
                    .clip(ProgressCardShape)
                    .background(ProgressCardFill, ProgressCardShape)
                    .background(
                        Brush.verticalGradient(
                            listOf(
                                Color.White.copy(alpha = 0.16f),
                                Color(0xFFEAF2F8).copy(alpha = 0.08f),
                                Color(0xFFB8D0E0).copy(alpha = 0.14f)
                            )
                        ),
                        ProgressCardShape
                    )
                    .border(
                        1.dp,
                        Brush.linearGradient(
                            listOf(
                                Color.White.copy(alpha = 0.94f),
                                Color(0xFF9DB6C9).copy(alpha = 0.56f),
                                Color.White.copy(alpha = 0.82f)
                            )
                        ),
                        ProgressCardShape
                    )
                    .drawBehind {
                        val x = size.width * glassSheen
                        drawRect(
                            brush = Brush.linearGradient(
                                colors = listOf(
                                    Color.Transparent,
                                    Color.White.copy(alpha = 0.12f),
                                    Color(0xFFB8E8F7).copy(alpha = 0.10f),
                                    Color.Transparent
                                ),
                                start = Offset(x - size.width * 0.36f, 0f),
                                end = Offset(x + size.width * 0.36f, size.height)
                            )
                        )
                    }
                    .padding(if (compact) 14.dp else 20.dp)"""
if card_old in d:
    d = d.replace(card_old, card_new, 1)
elif ".shadow(26.dp, ProgressCardShape" not in d:
    raise SystemExit("Cannot find the download card modifier; refusing to alter unrelated UI.")

# Ice-blue progress fill, with no purple accent.
d = d.replace(
    "    val accent = AmberUi.Accent\n    val accentSoft = AmberUi.AccentSoft\n    val ringTrack = AmberUi.Border",
    "    val accent = Color(0xFF78B8DE)\n    val accentSoft = Color(0xFFEAF8FF)\n    val ringTrack = Color.White.copy(alpha = 0.30f)",
    1
)

# The percentage sits over a dark glass tank: retain white contrast after the app-wide
# light palette pass (which otherwise converts every white label to graphite).
d = d.replace(
    "private val TankInnerFill = Color(0xFF101014)",
    "private val TankInnerFill = Color(0xB7284255)",
    1
)
percent_marker = 'text = "$percent%",'
if percent_marker in d:
    percent_start = d.index(percent_marker)
    percent_tail = d[percent_start:]
    if "color = Color(0xFF1B2732)," in percent_tail:
        d = d[:percent_start] + percent_tail.replace(
            "color = Color(0xFF1B2732),", "color = Color.White,", 1
        )
    elif "color = Color.White," not in percent_tail[:500]:
        raise SystemExit("Cannot preserve percentage contrast in the liquid progress tank.")

d = add_import(d, "androidx.compose.ui.draw.shadow")
download.write_text(d, encoding="utf-8")

for token in (
    "bounty_background_secondary",
    ".blur(9.dp)",
    "download-card-iridescence-position",
    ".shadow(26.dp, ProgressCardShape",
    "Brush.linearGradient(",
    "Color(0xFF78B8DE)",
):
    if token not in d:
        raise SystemExit("Liquid Glass download screen verification failed: " + token)

print("BOUNTY CLIENT 1.2.0: Play download progress overlay uses the user's secondary wallpaper, frosted glass, depth, a moving reflection, and cool blue progress liquid.")
