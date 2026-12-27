#!/usr/bin/env python3
"""BL-Client 1.0.40: Settings screen Dark Glass 5 redesign."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher"

def read(rel):
    p = JAVA / rel
    if not p.is_file():
        raise SystemExit("Missing required source: " + str(p))
    return p.read_text(encoding="utf-8")

def write(rel, data):
    p = JAVA / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(data, encoding="utf-8")

def once(src, old, new, label):
    n = src.count(old)
    if n == 0 and new in src:
        return src
    if n != 1:
        raise SystemExit(label + ": expected exactly one anchor, found " + str(n))
    return src.replace(old, new, 1)

version_file = ROOT / "BL_CLIENT_VERSION"
version = version_file.read_text(encoding="utf-8").strip()
if version == "1.0.40":
    settings = read("ui/screens/SettingsScreen.kt")
    if "BLAccountTheme {" in settings and "BLAccountColors.Background" in settings:
        print("BL-Client 1.0.40 Settings Dark Glass patch already applied.")
        raise SystemExit(0)
if version != "1.0.39":
    raise SystemExit("Expected BL_CLIENT_VERSION 1.0.39, got " + version)
if not (APP / "src/main/assets/fonts/Baloo2.ttf").is_file():
    raise SystemExit("Baloo 2 font asset is missing.")
if not (JAVA / "ui/screens/BLAccountDarkGlass.kt").is_file():
    raise SystemExit("Shared Dark Glass 5 theme from 1.0.38 is missing.")

# A. Apply the theme only while SettingsScreen is composed. All settings state,
# callbacks, persistence, search, categories and navigation remain unchanged.
rel = "ui/screens/SettingsScreen.kt"
s = read(rel)
settings_fn = s.find("fun SettingsScreen(")
body_start = s.find(") {", settings_fn)
if settings_fn < 0 or body_start < 0:
    raise SystemExit("SettingsScreen function body not found.")
theme_open = """
    MaterialTheme(
        colorScheme = darkColorScheme(
            primary = Color.White,
            onPrimary = Color(0xFF050505),
            secondary = Color.White,
            onSecondary = Color(0xFF050505),
            background = Color(0xFF050505),
            onBackground = Color.White,
            surface = Color(0xFF141414),
            onSurface = Color.White,
            surfaceVariant = Color(0xFF292929),
            onSurfaceVariant = Color(0xFFBDBDBD),
            outline = Color(0xFFBDBDBD)
        )
    ) {
    BLAccountTheme {
"""
s = s[:body_start + 3] + theme_open + s[body_start + 3:]
settings_constant = s.find("private const val KEYBOARD_MOUSE_DESC", settings_fn)
function_close = s.rfind("\n}", settings_fn, settings_constant)
if settings_constant < 0 or function_close < 0:
    raise SystemExit("SettingsScreen end boundary not found.")
s = s[:function_close] + "\n    }\n    }\n" + s[function_close:]
s = once(
    s,
    """    Column(
        modifier = modifier
            .fillMaxSize()
            .padding(""",
    """    Column(
        modifier = modifier
            .fillMaxSize()
            .background(BLAccountColors.Background)
            .padding(""",
    "Settings root background"
)
# Remove the old accent colors from this screen while retaining all setting values and actions.
color_map = {
    "AmberUi.TextDim": "BLAccountColors.Secondary",
    "AmberUi.Text": "BLAccountColors.Primary",
    "AmberUi.AccentEdge": "BLAccountColors.Border.copy(alpha = 0.34f)",
    "AmberUi.Accent": "BLAccountColors.Button",
    "AmberUi.OutlineStrong": "BLAccountColors.Border.copy(alpha = 0.28f)",
    "NuxColors.SageGreen": "BLAccountColors.Primary",
    "NuxColors.ForestGreen": "BLAccountColors.Button",
    "NuxColors.MintGreen": "BLAccountColors.Primary",
    "NuxColors.DarkGray": "BLAccountColors.Primary",
    "NuxColors.GrayNeutral": "BLAccountColors.Secondary",
    "NuxColors.YellowPale": "BLAccountColors.Secondary",
    "NuxColors.SurfaceInput": "BLAccountColors.Nested",
    "NuxColors.SurfaceElevated": "BLAccountColors.Card",
    "NuxColors.CardBorder": "BLAccountColors.Border.copy(alpha = 0.28f)",
    "NuxColors.Ink": "BLAccountColors.ButtonText",
    "NuxColors.AmberDark": "BLAccountColors.Secondary",
    "NuxColors.Amber": "BLAccountColors.Button"
}
for old, new in color_map.items():
    s = s.replace(old, new)
if "BLAccountTheme {" not in s or "BLAccountColors.Background" not in s:
    raise SystemExit("SettingsScreen theme wrapper validation failed.")
write(rel, s)

# B. Make NuxButton and NuxCard adopt the scoped theme; all other screens retain their original look.
rel = "ui/components/NuxComponents.kt"
s = read(rel)
if "import com.israadev.nuxlauncher.ui.screens.BLAccountColors" not in s:
    raise SystemExit("Account color imports from 1.0.38 are missing in NuxComponents.")
if "import com.israadev.nuxlauncher.ui.screens.blAccountGlass" not in s:
    s = s.replace(
        "import com.israadev.nuxlauncher.ui.screens.LocalBLAccountDarkGlass\n",
        "import com.israadev.nuxlauncher.ui.screens.LocalBLAccountDarkGlass\nimport com.israadev.nuxlauncher.ui.screens.blAccountGlass\n",
        1
    )
# NuxCard is account-scoped: opaque #141414 glass with a translucent silver border.
# Earlier 0.9.4 transforms NuxCard to amberGlass(shape), so match the post-pipeline source.
s = once(
    s,
    """    Box(
        modifier = cardModifier
            .amberGlass(shape)
            .clip(shape)
    ) {""",
    """    val accountDarkGlass = LocalBLAccountDarkGlass.current
    Box(
        modifier = cardModifier
            .then(if (accountDarkGlass) Modifier.blAccountGlass(shape) else Modifier.amberGlass(shape))
            .clip(shape)
    ) {""",
    "NuxCard account Dark Glass surface"
)
# NuxButton has been transformed by earlier patches. Patch it by function structure,
# not a brittle full-block snapshot, and leave all non-settings calls unchanged.
button_start = s.find("fun NuxButton(")
button_end = s.find("\n}\n", button_start)
if button_start < 0 or button_end < 0:
    raise SystemExit("NuxButton function boundary not found.")
button = s[button_start:button_end]
if "LocalBLAccountDarkGlass.current" not in button:
    interaction_anchor = "    val focusedState = interactionSource.collectIsFocusedAsState()"
    if interaction_anchor not in button:
        raise SystemExit("NuxButton interaction state anchor not found.")
    button = button.replace(
        interaction_anchor,
        interaction_anchor + "\n    val accountDarkGlass = LocalBLAccountDarkGlass.current",
        1
    )
else:
    raise SystemExit("NuxButton unexpectedly already contains the scoped theme.")
# Keep the existing non-settings text-color calculation; override it only inside SettingsScreen.
shape_anchor = "    val shape = RoundedCornerShape(cornerRadius)"
if shape_anchor not in button:
    raise SystemExit("NuxButton shape anchor not found.")
resolved_text = """    val resolvedTextColor = if (accountDarkGlass) {
        if (!enabled) BLAccountColors.Secondary.copy(alpha = 0.6f)
        else if (filled) BLAccountColors.ButtonText else BLAccountColors.Primary
    } else textColor
"""
button = button.replace(shape_anchor, resolved_text + shape_anchor, 1)
button = button.replace(
    "LocalContentColor provides textColor",
    "LocalContentColor provides resolvedTextColor",
    1
)
if "LocalContentColor provides resolvedTextColor" not in button:
    raise SystemExit("NuxButton content-color provider anchor not found.")
# The pinned source uses glassOrFill after the 0.9.4 patch.
glass_start = button.find("    val glassOrFill =")
if glass_start >= 0:
    glass_end = re.search(r"(?m)^    \}$", button[glass_start:])
    if glass_end is None:
        raise SystemExit("NuxButton glassOrFill block end not found.")
    glass_end = glass_start + glass_end.end()
    glass_replacement = """    val glassOrFill = if (accountDarkGlass) {
        if (filled && enabled) Modifier.background(BLAccountColors.Button, shape)
        else Modifier.blAccountGlass(shape)
    } else if (filled && enabled) {
        Modifier.background(Color.White, shape)
    } else {
        Modifier.amberGlass(shape)
    }"""
    button = button[:glass_start] + glass_replacement + button[glass_end:]
else:
    raise SystemExit("NuxButton glassOrFill block not found in pinned source.")
# Monochrome press feedback is also scoped to SettingsScreen.
button = re.sub(
    r"(?m)^    val pressTint = if \(filled\).*?$",
    "    val pressTint = if (accountDarkGlass) Color.White.copy(alpha = 0.12f) else if (filled) Color.Black.copy(alpha = 0.14f) else Color.White.copy(alpha = 0.10f)",
    button,
    count=1
)
s = s[:button_start] + button + s[button_end:]
# NuxBadge and NuxTextField are also used by settings dialogs and editable values.
badge_start = s.find("fun NuxBadge(")
badge_end = s.find("\n}\n", badge_start)
if badge_start < 0 or badge_end < 0:
    raise SystemExit("NuxBadge block not found.")
badge = s[badge_start:badge_end]
badge = badge.replace(
    "    val shape = RoundedCornerShape((8.dp).resp())\n    val effectiveBorderColor = borderColor ?: NuxColors.CardBorder",
    """    val accountDarkGlass = LocalBLAccountDarkGlass.current
    val shape = RoundedCornerShape((8.dp).resp())
    val effectiveBackground = if (accountDarkGlass) BLAccountColors.Nested else backgroundColor
    val effectiveTextColor = if (accountDarkGlass) BLAccountColors.Primary else textColor
    val effectiveBorderColor = if (accountDarkGlass) BLAccountColors.Border.copy(alpha = 0.28f)
        else borderColor ?: NuxColors.CardBorder"""
)
badge = badge.replace(".background(backgroundColor, shape)", ".background(effectiveBackground, shape)")
badge = badge.replace("color = textColor,", "color = effectiveTextColor,")
s = s[:badge_start] + badge + s[badge_end:]

field_start = s.find("fun NuxTextField(")
field_end = s.find("\n}\n", field_start)
if field_start < 0 or field_end < 0:
    raise SystemExit("NuxTextField block not found.")
field = s[field_start:field_end]
field = field.replace(
    """    val shape = RoundedCornerShape((14.dp).resp())
    val resolvedTextStyle = textStyle ?: TextStyle(
        color = NuxColors.DarkGray,
        fontSize = (14.sp).resp(),
        fontWeight = FontWeight.SemiBold
    )""",
    """    val accountDarkGlass = LocalBLAccountDarkGlass.current
    val shape = RoundedCornerShape((14.dp).resp())
    val resolvedTextStyle = (textStyle ?: TextStyle(
        color = NuxColors.DarkGray,
        fontSize = (14.sp).resp(),
        fontWeight = FontWeight.SemiBold
    )).let { if (accountDarkGlass) it.copy(color = BLAccountColors.Primary) else it }"""
)
field = field.replace(
    ".background(NuxColors.SurfaceInput, shape)",
    ".background(if (accountDarkGlass) BLAccountColors.Nested else NuxColors.SurfaceInput, shape)"
)
field = field.replace(
    ".border(NuxSizes.GlassBorder, NuxColors.CardBorder, shape)",
    ".border(NuxSizes.GlassBorder, if (accountDarkGlass) BLAccountColors.Border.copy(alpha = 0.28f) else NuxColors.CardBorder, shape)"
)
field = field.replace(
    "color = NuxColors.GrayNeutral.copy(alpha = 0.7f)",
    "color = if (accountDarkGlass) BLAccountColors.Secondary.copy(alpha = 0.8f) else NuxColors.GrayNeutral.copy(alpha = 0.7f)"
)
field = field.replace(
    "cursorBrush = SolidColor(NuxColors.Yellow)",
    "cursorBrush = SolidColor(if (accountDarkGlass) BLAccountColors.Primary else NuxColors.Yellow)"
)
s = s[:field_start] + field + s[field_end:]
write(rel, s)

# C. Restyle setting rows, tabs, switches and sliders without changing their callbacks.
rel = "ui/components/NuxSettingParts.kt"
s = read(rel)
package_line = "package com.israadev.nuxlauncher.ui.components\n"
if "import com.israadev.nuxlauncher.ui.screens.BLAccountColors" not in s:
    if package_line not in s:
        raise SystemExit("NuxSettingParts package declaration not found for theme imports.")
    s = s.replace(
        package_line,
        package_line + "\nimport com.israadev.nuxlauncher.ui.screens.BLAccountColors\n",
        1
    )
if "import com.israadev.nuxlauncher.ui.screens.LocalBLAccountDarkGlass" not in s:
    s = s.replace(
        "import com.israadev.nuxlauncher.ui.screens.BLAccountColors\n",
        "import com.israadev.nuxlauncher.ui.screens.BLAccountColors\nimport com.israadev.nuxlauncher.ui.screens.LocalBLAccountDarkGlass\n",
        1
    )
setting_map = {
    "AmberUi.TextDim": "if (LocalBLAccountDarkGlass.current) BLAccountColors.Secondary else AmberUi.TextDim",
    "AmberUi.Text": "if (LocalBLAccountDarkGlass.current) BLAccountColors.Primary else AmberUi.Text",
    "AmberUi.AccentBrush": "if (LocalBLAccountDarkGlass.current) BLAccountColors.ButtonBrush else AmberUi.AccentBrush",
    "AmberUi.AccentEdge": "if (LocalBLAccountDarkGlass.current) BLAccountColors.Border.copy(alpha = 0.42f) else AmberUi.AccentEdge",
    "AmberUi.OutlineStrong": "if (LocalBLAccountDarkGlass.current) BLAccountColors.Border.copy(alpha = 0.28f) else AmberUi.OutlineStrong",
    "AmberUi.GhostFill": "if (LocalBLAccountDarkGlass.current) BLAccountColors.Nested else AmberUi.GhostFill",
    "AmberUi.BorderStrong": "if (LocalBLAccountDarkGlass.current) BLAccountColors.Border.copy(alpha = 0.24f) else AmberUi.BorderStrong",
    "AmberUi.SurfaceRaised": "if (LocalBLAccountDarkGlass.current) BLAccountColors.Card else AmberUi.SurfaceRaised",
    "AmberUi.Border": "if (LocalBLAccountDarkGlass.current) BLAccountColors.Border.copy(alpha = 0.20f) else AmberUi.Border",
    "AmberUi.Accent": "if (LocalBLAccountDarkGlass.current) BLAccountColors.Button else AmberUi.Accent",
    "AmberUi.Danger": "if (LocalBLAccountDarkGlass.current) BLAccountColors.Secondary else AmberUi.Danger"
}
setting_map["AmberUi.AccentSoft"] = "if (LocalBLAccountDarkGlass.current) BLAccountColors.Secondary else AmberUi.AccentSoft"
for old, new in setting_map.items():
    s = re.sub(re.escape(old) + r"\b", lambda _m, value=new: value, s)
# Selected chips/tabs are white, so their labels and icons use near-black for contrast.
s = s.replace(
    """            color = if (LocalBLAccountDarkGlass.current) BLAccountColors.Primary else AmberUi.Text,
            fontSize = 12.sp,""",
    """            color = if (LocalBLAccountDarkGlass.current && selected) BLAccountColors.ButtonText
                else if (LocalBLAccountDarkGlass.current) BLAccountColors.Primary else AmberUi.Text,
            fontSize = 12.sp,""",
    1
)
s = s.replace(
    "tint = if (selected) Color.White else if (LocalBLAccountDarkGlass.current) BLAccountColors.Secondary else AmberUi.AccentSoft,",
    "tint = if (LocalBLAccountDarkGlass.current && selected) BLAccountColors.ButtonText else if (selected) Color.White else if (LocalBLAccountDarkGlass.current) BLAccountColors.Secondary else AmberUi.AccentSoft,"
)
# The tab label is the next selected-state text after SettingTabButton.
tab_start = s.find("private fun SettingTabButton(")
tab_end = s.find("\n}\n", tab_start)
if tab_start < 0 or tab_end < 0:
    raise SystemExit("SettingTabButton block not found.")
block = s[tab_start:tab_end]
block = block.replace(
    "color = if (LocalBLAccountDarkGlass.current) BLAccountColors.Primary else AmberUi.Text,",
    "color = if (LocalBLAccountDarkGlass.current && selected) BLAccountColors.ButtonText else if (LocalBLAccountDarkGlass.current) BLAccountColors.Primary else AmberUi.Text,"
)
s = s[:tab_start] + block + s[tab_end:]
# Slider track, thumb and ticks become monochrome.
s = s.replace(
    "activeTrackColor = if (LocalBLAccountDarkGlass.current) BLAccountColors.Secondary else AmberUi.AccentSoft,",
    "activeTrackColor = if (LocalBLAccountDarkGlass.current) BLAccountColors.Button else AmberUi.AccentSoft,"
)
s = s.replace(
    "inactiveTrackColor = if (LocalBLAccountDarkGlass.current) BLAccountColors.Border.copy(alpha = 0.20f) else AmberUi.BorderStrong,",
    "inactiveTrackColor = if (LocalBLAccountDarkGlass.current) BLAccountColors.Border.copy(alpha = 0.28f) else AmberUi.BorderStrong,"
)
if "LocalBLAccountDarkGlass.current" not in s or "BLAccountColors." not in s:
    raise SystemExit("Settings row controls did not receive scoped Dark Glass colors.")
write(rel, s)

# D. Restyle shared settings navigation, cards, search and action pills.
rel = "ui/screens/AmberScreenParts.kt"
s = read(rel)
if "LocalBLAccountDarkGlass" not in s:
    # Same package as BLAccountDarkGlass.kt, so no imports are needed.
    pass
s = s.replace(".amberGlass(shape)", ".then(if (LocalBLAccountDarkGlass.current) Modifier.blAccountGlass(shape) else Modifier.amberGlass(shape))")
s = s.replace(".amberGlass(CircleShape)", ".then(if (LocalBLAccountDarkGlass.current) Modifier.blAccountGlass(CircleShape) else Modifier.amberGlass(CircleShape))")
# Neutralize the legacy palette inside this component file; non-settings screens do not inherit the local flag.
screen_map = {
    "AmberUi.TextDim": "if (LocalBLAccountDarkGlass.current) BLAccountColors.Secondary else AmberUi.TextDim",
    "AmberUi.Text": "if (LocalBLAccountDarkGlass.current) BLAccountColors.Primary else AmberUi.Text",
    "AmberUi.AccentBrush": "if (LocalBLAccountDarkGlass.current) BLAccountColors.ButtonBrush else AmberUi.AccentBrush",
    "AmberUi.AccentEdge": "if (LocalBLAccountDarkGlass.current) BLAccountColors.Border.copy(alpha = 0.38f) else AmberUi.AccentEdge",
    "AmberUi.AccentSoft": "if (LocalBLAccountDarkGlass.current) BLAccountColors.Secondary else AmberUi.AccentSoft",
    "AmberUi.OutlineStrong": "if (LocalBLAccountDarkGlass.current) BLAccountColors.Border.copy(alpha = 0.28f) else AmberUi.OutlineStrong",
    "AmberUi.BorderStrong": "if (LocalBLAccountDarkGlass.current) BLAccountColors.Border.copy(alpha = 0.24f) else AmberUi.BorderStrong",
    "AmberUi.SurfaceRaised": "if (LocalBLAccountDarkGlass.current) BLAccountColors.Card else AmberUi.SurfaceRaised",
    "AmberUi.GhostFill": "if (LocalBLAccountDarkGlass.current) BLAccountColors.Nested else AmberUi.GhostFill",
    "AmberUi.Border": "if (LocalBLAccountDarkGlass.current) BLAccountColors.Border.copy(alpha = 0.22f) else AmberUi.Border",
    "AmberUi.Accent": "if (LocalBLAccountDarkGlass.current) BLAccountColors.Button else AmberUi.Accent",
    "AmberUi.Danger": "if (LocalBLAccountDarkGlass.current) BLAccountColors.Secondary else AmberUi.Danger"
}
for old, new in screen_map.items():
    s = re.sub(re.escape(old) + r"\b", lambda _m, value=new: value, s)
# Active Settings destination is a white pill; use dark text for contrast.
s = s.replace(
    """text = activeLabel,
                        color = if (LocalBLAccountDarkGlass.current) BLAccountColors.Primary else AmberUi.Text,""",
    """text = activeLabel,
                        color = if (LocalBLAccountDarkGlass.current) BLAccountColors.ButtonText else AmberUi.Text,"""
)
s = s.replace(
    """imageVector = activeIcon ?: icon,
                        contentDescription = null,
                        tint = if (LocalBLAccountDarkGlass.current) BLAccountColors.Primary else AmberUi.Text,""",
    """imageVector = activeIcon ?: icon,
                        contentDescription = null,
                        tint = if (LocalBLAccountDarkGlass.current) BLAccountColors.ButtonText else AmberUi.Text,"""
)
s = s.replace(
    ".background(if (LocalBLAccountDarkGlass.current) BLAccountColors.Card else AmberUi.SurfaceRaised, CircleShape)",
    ".background(if (LocalBLAccountDarkGlass.current) BLAccountColors.Button else AmberUi.SurfaceRaised, CircleShape)",
    1
)
# Selected sidebar item has a white background, therefore black label/icon.
s = s.replace(
    "tint = if (selected) Color.White else if (LocalBLAccountDarkGlass.current) BLAccountColors.Secondary else AmberUi.AccentSoft,",
    "tint = if (LocalBLAccountDarkGlass.current && selected) BLAccountColors.ButtonText else if (selected) Color.White else if (LocalBLAccountDarkGlass.current) BLAccountColors.Secondary else AmberUi.AccentSoft,"
)
s = s.replace(
    """text = label,
            color = if (LocalBLAccountDarkGlass.current) BLAccountColors.Primary else AmberUi.Text,""",
    """text = label,
            color = if (LocalBLAccountDarkGlass.current && selected) BLAccountColors.ButtonText else if (LocalBLAccountDarkGlass.current) BLAccountColors.Primary else AmberUi.Text,"""
)
# Filled action pills use white fill with dark text; outlined pills stay glass.
s = s.replace(
    "tint = if (danger) if (LocalBLAccountDarkGlass.current) BLAccountColors.Secondary else AmberUi.Danger else if (LocalBLAccountDarkGlass.current) BLAccountColors.Primary else AmberUi.Text,",
    "tint = if (LocalBLAccountDarkGlass.current && filled && !danger) BLAccountColors.ButtonText else if (danger) if (LocalBLAccountDarkGlass.current) BLAccountColors.Secondary else AmberUi.Danger else if (LocalBLAccountDarkGlass.current) BLAccountColors.Primary else AmberUi.Text,"
)
s = s.replace(
    "color = if (danger) if (LocalBLAccountDarkGlass.current) BLAccountColors.Secondary else AmberUi.Danger else if (LocalBLAccountDarkGlass.current) BLAccountColors.Primary else AmberUi.Text,",
    "color = if (LocalBLAccountDarkGlass.current && filled && !danger) BLAccountColors.ButtonText else if (danger) if (LocalBLAccountDarkGlass.current) BLAccountColors.Secondary else AmberUi.Danger else if (LocalBLAccountDarkGlass.current) BLAccountColors.Primary else AmberUi.Text,"
)
if "Modifier.blAccountGlass" not in s or "BLAccountColors" not in s:
    raise SystemExit("Settings navigation/card style validation failed.")
write(rel, s)

# E. Convert the custom-drawn sliders/toggles to the same white/grey control language.
rel = "ui/components/AmberParts.kt"
s = read(rel)
if "import com.israadev.nuxlauncher.ui.screens.BLAccountColors" not in s:
    s = s.replace(
        "import com.israadev.nuxlauncher.ui.theme.Amber\n",
        "import com.israadev.nuxlauncher.ui.theme.Amber\nimport com.israadev.nuxlauncher.ui.screens.BLAccountColors\nimport com.israadev.nuxlauncher.ui.screens.LocalBLAccountDarkGlass\n",
        1
    )
# AmberToggle uses its own drawing, so explicitly choose colors from the scoped theme.
s = s.replace("    val callback by rememberUpdatedState(onChange)\n", "    val darkGlass = LocalBLAccountDarkGlass.current\n    val callback by rememberUpdatedState(onChange)\n", 1)
s = s.replace("if (checked) {\n                    drawRoundRect(color = Amber.Yellow,", "if (checked) {\n                    drawRoundRect(color = if (darkGlass) BLAccountColors.Button else Amber.Yellow,", 1)
s = s.replace("drawRoundRect(color = Amber.Fill,", "drawRoundRect(color = if (darkGlass) BLAccountColors.Nested else Amber.Fill,", 1)
s = s.replace("color = Amber.LineStrong,", "color = if (darkGlass) BLAccountColors.Border.copy(alpha = 0.30f) else Amber.LineStrong,", 1)
s = s.replace("color = if (checked) Amber.Ink else Amber.TextDim,", "color = if (darkGlass && checked) BLAccountColors.ButtonText else if (darkGlass) BLAccountColors.Secondary else if (checked) Amber.Ink else Amber.TextDim,", 1)
# Custom-drawn slider.
s = s.replace("    val change by rememberUpdatedState(onChange)\n", "    val darkGlass = LocalBLAccountDarkGlass.current\n    val change by rememberUpdatedState(onChange)\n", 1)
s = s.replace("drawLine(Amber.LineStrong, Offset(pad, y), Offset(pad + span, y), sw, StrokeCap.Round)", "drawLine(if (darkGlass) BLAccountColors.Border.copy(alpha = 0.30f) else Amber.LineStrong, Offset(pad, y), Offset(pad + span, y), sw, StrokeCap.Round)")
s = s.replace("drawLine(Amber.Yellow, Offset(pad, y), Offset(pad + span * frac, y), sw, StrokeCap.Round)", "drawLine(if (darkGlass) BLAccountColors.Button else Amber.Yellow, Offset(pad, y), Offset(pad + span * frac, y), sw, StrokeCap.Round)")
s = s.replace("drawCircle(Amber.YellowTint, 10.dp.toPx(), c)", "drawCircle(if (darkGlass) BLAccountColors.Button.copy(alpha = 0.20f) else Amber.YellowTint, 10.dp.toPx(), c)")
s = s.replace("drawCircle(Amber.Yellow, 6.5.dp.toPx(), c)", "drawCircle(if (darkGlass) BLAccountColors.Button else Amber.Yellow, 6.5.dp.toPx(), c)")
if "LocalBLAccountDarkGlass" not in s or "BLAccountColors.Button" not in s:
    raise SystemExit("Custom control palette validation failed.")
write(rel, s)

# F. Version bump for the isolated TEST branch; stable release files remain untouched.
gradle_path = APP / "build.gradle.kts"
gradle = gradle_path.read_text(encoding="utf-8")
gradle, count = re.subn(r"(?m)^(\s*versionCode\s*=\s*)1000039\s*$", r"\g<1>1000040", gradle)
if count != 1:
    raise SystemExit("Expected exactly one Gradle versionCode 1000039, found " + str(count))
lines = gradle.splitlines()
idx = next((i for i, line in enumerate(lines) if 'versionName = System.getenv("AMBER_VERSION_NAME")' in line), -1)
if idx < 0 or idx + 1 >= len(lines) or not lines[idx + 1].strip().startswith("?:"):
    raise SystemExit("Gradle versionName fallback not found.")
indent = lines[idx + 1][:len(lines[idx + 1]) - len(lines[idx + 1].lstrip())]
lines[idx + 1] = indent + '?: "1.0.40"'
gradle_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
version_file.write_text("1.0.40\n", encoding="utf-8")

# Static integration assertions before Gradle starts.
settings = read("ui/screens/SettingsScreen.kt")
parts = read("ui/components/NuxSettingParts.kt")
buttons = read("ui/components/NuxComponents.kt")
screen_parts = read("ui/screens/AmberScreenParts.kt")
for token in ("BLAccountTheme {", "BLAccountColors.Background", "darkColorScheme"):
    if token not in settings: raise SystemExit("Settings screen check failed: " + token)
for token in ("LocalBLAccountDarkGlass", "BLAccountColors.Primary", "SettingSliderRow", "SettingSwitchRow"):
    if token not in parts: raise SystemExit("Settings controls check failed: " + token)
for token in ("accountDarkGlass", "BLAccountColors.ButtonText", "blAccountGlass"):
    if token not in buttons: raise SystemExit("Button style check failed: " + token)
for token in ("Modifier.blAccountGlass", "BLAccountColors.ButtonText"):
    if token not in screen_parts: raise SystemExit("Settings window/navigation check failed: " + token)
print("BL-Client 1.0.40 Settings Dark Glass 5 validated: #050505 background, #141414 cards, #292929 nested controls, translucent borders, white/black buttons, monochrome sliders/switches and Baloo 2.")
