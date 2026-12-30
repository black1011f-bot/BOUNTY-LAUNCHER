#!/usr/bin/env python3
"""BOUNTY Launcher 1.2.01: restyle the in-game BL-Menu to match Home's white Liquid Glass."""

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
JAVA = ROOT / "third_party/AmberLauncher/app/src/main/java/com/israadev/nuxlauncher"
MENU = JAVA / "BLClientBMenu.kt"


def require(path: Path) -> str:
    if not path.is_file():
        raise SystemExit("Required BL-Menu source is missing: " + str(path))
    return path.read_text(encoding="utf-8")


def add_import(source: str, package: str) -> str:
    line = "import " + package
    if line not in source:
        first = source.find("\n")
        if first < 0:
            raise SystemExit("Cannot add import to an invalid Kotlin source: " + package)
        source = source[:first + 1] + "\n" + line + "\n" + source[first + 1:]
    return source


def set_color(source: str, name: str, argb: str, required: bool = True) -> str:
    pattern = re.compile(
        rf"(?m)^(\s*private\s+val\s+{re.escape(name)}\s*=\s*Color\()[^)]+(\).*)$"
    )
    updated, count = pattern.subn(lambda m: m.group(1) + argb + m.group(2), source, count=1)
    if count == 0 and required:
        raise SystemExit("Required BL-Menu color token is missing: " + name)
    return updated


def replace_function(source: str, marker: str, next_marker: str, replacement: str, label: str) -> str:
    start = source.find(marker)
    if start < 0:
        raise SystemExit(label + ": function start is missing")
    end = source.find(next_marker, start + len(marker))
    if end < 0:
        raise SystemExit(label + ": next function marker is missing")
    return source[:start] + replacement.rstrip() + "\n\n" + source[end:]


b = require(MENU)

# Main menu, card, active and divider tints: neutral translucent white.
for name, argb in (
    ("BMenuSurface", "0xA6F5F8FB"),
    ("BMenuCard", "0x68FFFFFF"),
    ("BMenuLine", "0x77FFFFFF"),
    ("BMenuSelected", "0xA0E9EEF4"),
):
    b = set_color(b, name, argb)

# Keep legible graphite text on the pale glass; update these constants when present.
b = set_color(b, "BMenuText", "0xFF1B2732", required=False)
b = set_color(b, "BMenuMuted", "0xFF64717D", required=False)

# The shared surface used by action rows, setting cards and the tab rail now matches Home:
# translucent white fill, a fine multi-stop glass rim, soft depth and restrained reflections.
glass_helper = """private fun Modifier.bMenuGlassSurface(
    shape: RoundedCornerShape,
    selected: Boolean = false
): Modifier {
    val top = if (selected) Color(0x72FFFFFF) else Color(0x50FFFFFF)
    val middle = if (selected) Color(0x48F5F8FB) else Color(0x2EFFFFFF)
    val bottom = if (selected) Color(0x42E7EDF3) else Color(0x24FFFFFF)
    return this
        .shadow(if (selected) 16.dp else 9.dp, shape, clip = false)
        .clip(shape)
        .background(Brush.verticalGradient(listOf(top, middle, bottom)), shape)
        .border(
            1.dp,
            Brush.linearGradient(
                listOf(
                    Color.White.copy(alpha = if (selected) 0.62f else 0.48f),
                    Color.White.copy(alpha = 0.19f),
                    Color.White.copy(alpha = 0.40f)
                )
            ),
            shape
        )
        .drawWithContent {
            drawRect(
                Brush.linearGradient(
                    colors = listOf(
                        Color.White.copy(alpha = 0.10f),
                        Color.White.copy(alpha = 0.018f),
                        Color.Transparent,
                        Color.White.copy(alpha = 0.035f)
                    ),
                    start = Offset(0f, 0f),
                    end = Offset(size.width, size.height)
                )
            )
            drawContent()
            drawLine(
                color = Color.White.copy(alpha = 0.32f),
                start = Offset(12.dp.toPx(), 1.dp.toPx()),
                end = Offset((size.width - 12.dp.toPx()).coerceAtLeast(12.dp.toPx()), 1.dp.toPx()),
                strokeWidth = 0.8.dp.toPx()
            )
        }
}"""
b = replace_function(
    b,
    "private fun Modifier.bMenuGlassSurface(",
    "@Composable\nprivate fun BMenuAction(",
    glass_helper,
    "replace the old blue/dark glass material"
)

# Increase native backdrop blur behind the transparent in-game dialog. Android 12+
# uses the live Minecraft frame beneath the white glass; older Android falls back to translucency.
if "attrs.blurBehindRadius = 18" in b:
    b = b.replace("attrs.blurBehindRadius = 18", "attrs.blurBehindRadius = 38", 1)
elif "attrs.blurBehindRadius = 38" not in b:
    raise SystemExit("Cannot locate the native BL-Menu backdrop blur radius.")
if "menuWindow.setBackgroundBlurRadius(16)" in b:
    b = b.replace("menuWindow.setBackgroundBlurRadius(16)", "menuWindow.setBackgroundBlurRadius(32)", 1)
elif "menuWindow.setBackgroundBlurRadius(32)" not in b:
    raise SystemExit("Cannot locate the native BL-Menu background blur call.")

# Black controls: thumb, active rail and active ticks are black; inactive rail remains
# faint charcoal so its bounds are visible on the translucent white slider card.
b = add_import(b, "androidx.compose.material3.SliderDefaults")
b = add_import(b, "androidx.compose.material3.SwitchDefaults")
slider_colors = """            colors = SliderDefaults.colors(
                thumbColor = Color(0xFF08090B),
                activeTrackColor = Color(0xFF08090B),
                activeTickColor = Color(0xFF08090B),
                inactiveTrackColor = Color(0x3808090B),
                inactiveTickColor = Color(0x2208090B),
                disabledThumbColor = Color(0xFF7A828A),
                disabledActiveTrackColor = Color(0xFF7A828A),
                disabledInactiveTrackColor = Color(0x227A828A)
            )"""
slider_anchor = """            valueRange = range.first.toFloat()..range.last.toFloat(),
            enabled = enabled
        )"""
slider_replacement = """            valueRange = range.first.toFloat()..range.last.toFloat(),
            enabled = enabled,
""" + slider_colors + """
        )"""
if slider_anchor in b:
    b = b.replace(slider_anchor, slider_replacement, 1)
elif slider_colors not in b:
    raise SystemExit("Cannot add the black Liquid Glass slider palette to BMenuSettingSlider.")

switch_anchor = "Switch(checked = checked, onCheckedChange = null)"
switch_replacement = """Switch(
            checked = checked,
            onCheckedChange = null,
            colors = SwitchDefaults.colors(
                checkedThumbColor = Color(0xFF08090B),
                checkedTrackColor = Color(0xFFE4E9EE),
                checkedBorderColor = Color(0xFF08090B),
                uncheckedThumbColor = Color(0xFF65717D),
                uncheckedTrackColor = Color(0x55FFFFFF),
                uncheckedBorderColor = Color(0x66717D89)
            )
        )"""
if switch_anchor in b:
    b = b.replace(switch_anchor, switch_replacement, 1)
elif switch_replacement not in b:
    raise SystemExit("Cannot apply the graphite switch controls to BMenuSettingToggle.")

# Verify that every page-level interactive card and the tab rail still use the common glass.
required = (
    "private val BMenuSurface = Color(0xA6F5F8FB)",
    "private val BMenuCard = Color(0x68FFFFFF)",
    "private val BMenuLine = Color(0x77FFFFFF)",
    "private val BMenuSelected = Color(0xA0E9EEF4)",
    "private fun Modifier.bMenuGlassSurface(",
    "Color.White.copy(alpha = if (selected) 0.62f else 0.48f)",
    "Color.White.copy(alpha = 0.32f)",
    "attrs.blurBehindRadius = 38",
    "menuWindow.setBackgroundBlurRadius(32)",
    "SliderDefaults.colors(",
    "thumbColor = Color(0xFF08090B)",
    "activeTrackColor = Color(0xFF08090B)",
    "inactiveTrackColor = Color(0x3808090B)",
    "SwitchDefaults.colors(",
    "\"Быстрые клавиши Minecraft\"",
    "settings.cursorSensitivity",
    "settings.recordQuality",
    "onSendKeycode",
    "ScreenRecorder.hold(ScreenRecorder.Hold.MENU)",
    ".bMenuGlassSurface(RoundedCornerShape(16.dp))",
)
for token in required:
    if token not in b:
        raise SystemExit("BL-Menu Liquid Glass verification failed: " + token)

# Preserve the interaction graph and confirm all setting sliders share the black palette.
if b.count("SliderDefaults.colors(") != 1:
    raise SystemExit("Expected one shared setting-slider palette in BL-Menu.")
if "onValueChange = { onValueChange(it.roundToInt()) }" not in b:
    raise SystemExit("The BL-Menu slider callback was changed.")
if "fun cancelCapture()" not in b or "LaunchedEffect(visible)" not in b:
    raise SystemExit("BL-Menu key-capture or visibility cleanup was changed.")

MENU.write_text(b, encoding="utf-8")
print(
    "BOUNTY Launcher 1.2.01: BL-Menu now uses translucent white Home-style glass cards, "
    "reflective rims and stronger native background blur. Sliders use black thumbs/tracks; "
    "switches use graphite controls. Existing menu pages and gameplay callbacks are preserved."
)
