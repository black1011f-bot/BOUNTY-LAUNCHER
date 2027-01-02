#!/usr/bin/env python3
"""NWC 1.2.06 LUMINA FULL UI: coherent glass surfaces, controls, typography and dialogs."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher"
UI = JAVA / "ui"
SCREENS = UI / "screens"
DIALOGS = UI / "dialogs"
COMPONENTS = UI / "components"
THEME = UI / "theme"
VERSION_FILE = ROOT / "BL_CLIENT_VERSION"
ROOT_VERSION = ROOT / "VERSION"
GRADLE = APP / "build.gradle.kts"

FILES = {
    "tokens": THEME / "NuxDesignTokens.kt",
    "amber_theme": THEME / "AmberTheme.kt",
    "amber_ui": THEME / "AmberUi.kt",
    "amber_glass": THEME / "AmberGlass.kt",
    "design": SCREENS / "BLDesignSystem.kt",
    "nux_components": COMPONENTS / "NuxComponents.kt",
    "nux_settings": COMPONENTS / "NuxSettingParts.kt",
    "amber_parts": COMPONENTS / "AmberParts.kt",
    "amber_page": COMPONENTS / "AmberPage.kt",
    "amber_dialogs": COMPONENTS / "AmberDialogs.kt",
    "screen_parts": SCREENS / "AmberScreenParts.kt",
    "accounts": SCREENS / "AccountsScreen.kt",
    "mods": SCREENS / "ModsScreen.kt",
    "create": SCREENS / "CreateInstanceScreen.kt",
    "settings": SCREENS / "SettingsScreen.kt",
    "mod_detail": SCREENS / "ModDetailPopup.kt",
    "edit_instance": DIALOGS / "NuxEditInstanceDialog.kt",
    "instance_picker": DIALOGS / "NuxInstancePickerDialog.kt",
    "delete_instance": DIALOGS / "NuxDeleteInstanceDialog.kt",
    "download": DIALOGS / "NuxDownloadProgressDialog.kt",
    "game_menu": DIALOGS / "GameMenuSheet.kt",
    "game_menu_parts": DIALOGS / "GameMenuParts.kt",
    "bmenu": JAVA / "BLClientBMenu.kt",
}

for key in ("tokens", "amber_theme", "amber_ui", "amber_glass", "design",
            "nux_components", "nux_settings", "amber_parts", "amber_page",
            "amber_dialogs", "screen_parts", "accounts", "mods", "create",
            "settings", "mod_detail", "edit_instance", "instance_picker",
            "delete_instance", "download", "bmenu", "game_menu", "game_menu_parts"):
    if not FILES[key].is_file():
        # Some launcher revisions keep the game menu source under screens.
        if key == "game_menu":
            alt = SCREENS / "GameMenuSheet.kt"
            if alt.is_file():
                FILES[key] = alt
                continue
        if key == "game_menu_parts":
            alt = SCREENS / "GameMenuParts.kt"
            if alt.is_file():
                FILES[key] = alt
                continue
        if key in ("game_menu", "game_menu_parts"):
            continue
        raise SystemExit("Required LUMINA source is missing: " + str(FILES[key]))

def read(key):
    return FILES[key].read_text(encoding="utf-8")

def write(key, content):
    FILES[key].write_text(content, encoding="utf-8")

def add_import(source, package):
    line = "import " + package
    if line not in source:
        idx = source.find("\n")
        if idx < 0:
            raise SystemExit("Malformed Kotlin source while adding " + line)
        source = source[:idx + 1] + "\n" + line + "\n" + source[idx + 1:]
    return source

def matching_brace(source, opening):
    depth = 0
    i = opening
    quote = None
    triple = False
    escaped = False
    line_comment = False
    block_comment = False
    while i < len(source):
        if line_comment:
            if source[i] == "\n":
                line_comment = False
            i += 1
            continue
        if block_comment:
            if source.startswith("*/", i):
                block_comment = False
                i += 2
            else:
                i += 1
            continue
        if quote is not None:
            if triple:
                if source.startswith('"""', i):
                    quote = None
                    triple = False
                    i += 3
                else:
                    i += 1
                continue
            ch = source[i]
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == quote:
                quote = None
            i += 1
            continue
        if source.startswith("//", i):
            line_comment = True
            i += 2
            continue
        if source.startswith("/*", i):
            block_comment = True
            i += 2
            continue
        if source.startswith('"""', i):
            quote = '"'
            triple = True
            i += 3
            continue
        ch = source[i]
        if ch in ('"', "'"):
            quote = ch
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    raise SystemExit("Could not match Kotlin braces.")

def replace_function_body(source, name, body):
    marker = "fun " + name + "("
    start = source.find(marker)
    if start < 0:
        raise SystemExit("Required Kotlin composable is missing: " + name)
    sig_end = source.find(") {", start)
    if sig_end < 0:
        raise SystemExit("Could not locate function body for " + name)
    opening = sig_end + 2
    close = matching_brace(source, opening)
    return source[:opening] + body + source[close + 1:]

def replace_once(source, old, new, label):
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"Expected one anchor for {label}, found {count}")
    return source.replace(old, new, 1)

# ---------------------------------------------------------------------------
# 1. One design-token source of truth for all screens and legacy components.
# ---------------------------------------------------------------------------
tokens = r'''package com.israadev.nuxlauncher.ui.theme

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.lerp
import androidx.compose.ui.unit.dp

/**
 * NWC LUMINA: cool cobalt glass, periwinkle surfaces and violet interaction accent.
 * Legacy aliases are retained so existing feature and settings code keeps its behavior.
 */
object NuxColors {
    val Accent: Color get() = AmberUi.Accent
    val AccentSoft: Color get() = AmberUi.AccentSoft
    val Yellow: Color get() = AmberUi.Accent
    val YellowSoft: Color get() = AmberUi.AccentSoft
    val YellowPale: Color get() = AmberUi.Accent.copy(alpha = 0.22f)
    val YellowMist: Color get() = AmberUi.Accent.copy(alpha = 0.10f)

    val Ink = Color(0xFF0B174A)
    val Background = Color(0xFF142B79)
    val Panel = Color(0xD6536FC2)
    val SurfaceWhite = Color(0x557D98E4)
    val SurfaceElevated = Color(0x777C93DC)
    val SurfaceInput = Color(0x8B718BDC)
    val DarkGray = Color(0xFFFFFFFF)
    val GrayNeutral = Color(0xFFDCE5FF)
    val LightGray = Color(0x61FFFFFF)
    val CardBorder = Color(0x91FFFFFF)
    val ErrorRed = Color(0xFFFF7088)
    val Amber = Color(0xFFFFB86B)
    val AmberDark = Color(0xFFFFD1A1)
    val SkyBlueDark = Color(0xFF8DC9FF)
    val PurpleDark = Color(0xFFD3B9FF)
    val TextPrimary = DarkGray
    val SuccessGreen = Color(0xFF75E8DD)

    val ForestGreen: Color get() = AmberUi.Accent
    val MintGreen: Color get() = AmberUi.AccentSoft
    val SageGreen: Color get() = AmberUi.AccentSoft
    val SoftLime: Color get() = AmberUi.Accent.copy(alpha = 0.20f)
    val LightGreen: Color get() = AmberUi.Accent.copy(alpha = 0.10f)
    val Mint: Color get() = AmberUi.Accent.copy(alpha = 0.20f)
    val MintDark: Color get() = AmberUi.AccentSoft
    val ForestDark = Ink
    val ForestLight = GrayNeutral
    val ForestMuted = GrayNeutral
    val Cream = Background
    val Coral = ErrorRed
    val TextMuted = GrayNeutral
    val SkyBlue = Color(0xFF79B6FF)
}

object NuxSizes {
    val BorderWidth = 1.5.dp
    val GlassBorder = 1.dp
    val CornerRadius = 18.dp
    val CornerRadiusLarge = 22.dp
    val CornerRadiusSmall = 12.dp
    val ShadowOffset = 2.dp
    val BorderDefault = BorderStroke(BorderWidth, NuxColors.CardBorder)
    val ShapeDefault = RoundedCornerShape(CornerRadius)
    val ShapeLarge = RoundedCornerShape(CornerRadiusLarge)
    val ShapeSmall = RoundedCornerShape(CornerRadiusSmall)
}
'''
write("tokens", tokens)

amber_theme = r'''package com.israadev.nuxlauncher.ui.theme

import androidx.compose.ui.graphics.Color

/** Shared NWC LUMINA palette for launcher pages, system dialogs and in-game overlays. */
object Amber {
    val Ink = Color(0xFF142B79)
    val Yellow = Color(0xFF936BFF)
    val YellowSoft = Color(0xFFCDBBFF)
    val YellowTint = Color(0x50936BFF)

    val Panel = Color(0xD6536FC2)
    val Glass = Color(0xA86F85D8)
    val Fill = Color(0x4A8CA9FF)
    val Line = Color(0x78FFFFFF)
    val LineStrong = Color(0xD9FFFFFF)
    val Press = Color(0x45FFFFFF)

    val Text = Color(0xFFFFFFFF)
    val TextDim = Color(0xFFDCE5FF)
    val TextFaint = Color(0xFFB5C4F2)

    val Danger = Color(0xFFFF7088)
    val DangerSoft = Color(0xFFFFB5C2)
    val DangerTint = Color(0x43FF7088)
    val Good = Color(0xFF75E8DD)
}
'''
write("amber_theme", amber_theme)

amber_ui = read("amber_ui")
amber_ui = amber_ui.replace(
    'AmberAccent("navy", "Navy", Color(0xFF1F3380), Color(0xFF8F99C0), Color(0xFFA9BDFF), Color(0xFF0F1A4D)),',
    'accentOf("lumina", "LUMINA", Color(0xFF936BFF), Color(0xFF5F91F6)),'
)
amber_ui = amber_ui.replace(
    'var style by mutableStateOf(AmberStyle.DEFAULT)',
    'var style by mutableStateOf(AmberStyle.LIQUID)'
)
for old, new in (
    ("Color(0x85000000)", "Color(0xA45E70C6)"),
    ("Color(0x14FFFFFF)", "Color(0x557D98E4)"),
    ("Color(0x24FFFFFF)", "Color(0x78FFFFFF)"),
    ("Color(0x40FFFFFF)", "Color(0xC9FFFFFF)"),
    ("Color(0xD11B1720)", "Color(0xA86F85D8)"),
    ("Color(0x3DFFFFFF)", "Color(0x98FFFFFF)"),
    ("Color(0xF2121217)", "Color(0xD6536FC2)"),
    ("Color(0xFFF4F3EE)", "Color(0xFFFFFFFF)"),
    ("Color(0xFFB9B5BC)", "Color(0xFFDCE5FF)"),
    ("Color(0xFFE5575A)", "Color(0xFFFF7088)"),
    ("Color(0xFF121115)", "Color(0xFF142B79)"),
):
    amber_ui = amber_ui.replace(old, new)
write("amber_ui", amber_ui)

amber_glass = read("amber_glass")
amber_glass = amber_glass.replace(
    "0.40f else 0.18f + 0.42f * AmberUi.dim",
    "0.28f else 0.12f + 0.28f * AmberUi.dim"
)
amber_glass = amber_glass.replace("alpha = 0.16f", "alpha = 0.20f", 1)
amber_glass = amber_glass.replace("alpha = 0.03f", "alpha = 0.055f", 1)
amber_glass = amber_glass.replace("alpha = 0.60f * strength", "alpha = 0.72f * strength", 1)
amber_glass = amber_glass.replace("alpha = 0.30f * strength", "alpha = 0.42f * strength", 1)
write("amber_glass", amber_glass)

# ---------------------------------------------------------------------------
# 2. Component-level polish: all old screens inherit this material.
# ---------------------------------------------------------------------------
nux = read("nux_components")
nux = add_import(nux, "import androidx.compose.foundation.layout.defaultMinSize")
nux = replace_function_body(nux, "NuxCard", r'''{
    val cardModifier = if (fillMaxHeight) modifier.fillMaxSize() else modifier.fillMaxWidth()
    val shape = RoundedCornerShape(cornerRadius)
    val edge = if (borderBrush != null) {
        Modifier.border(borderWidth, borderBrush, shape)
    } else {
        Modifier.border(borderWidth, borderColor, shape)
    }
    Box(
        modifier = cardModifier
            .clip(shape)
            .background(backgroundColor, shape)
            .then(edge)
    ) {
        content()
    }
}''')
nux = replace_function_body(nux, "NuxButton", r'''{
    val interactionSource = remember { MutableInteractionSource() }
    val pressedState = interactionSource.collectIsPressedAsState()
    val focusedState = interactionSource.collectIsFocusedAsState()
    val shape = RoundedCornerShape(cornerRadius)
    val resolvedContent = when {
        !enabled -> NuxColors.GrayNeutral.copy(alpha = 0.58f)
        contentColor != Color.Unspecified -> contentColor
        backgroundColor.luminance() > 0.68f -> NuxColors.Ink
        else -> NuxColors.DarkGray
    }
    val resolvedBorder = when {
        borderColor != Color.Unspecified -> borderColor
        else -> NuxColors.CardBorder
    }
    Box(
        modifier = modifier
            .clip(shape)
            .background(if (enabled) backgroundColor else NuxColors.SurfaceElevated, shape)
            .border(1.dp, resolvedBorder, shape)
            .drawWithContent {
                drawContent()
                if (enabled && pressedState.value) drawRect(Color.White.copy(alpha = 0.14f))
                if (enabled && focusedState.value) drawGamepadFocusRing()
            }
            .clickable(
                enabled = enabled,
                interactionSource = interactionSource,
                indication = null,
                onClick = onClick
            )
            .defaultMinSize(minHeight = 42.dp)
            .padding(contentPadding),
        contentAlignment = Alignment.Center
    ) {
        androidx.compose.runtime.CompositionLocalProvider(
            androidx.compose.material3.LocalContentColor provides resolvedContent
        ) {
            Row(
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.Center
            ) {
                content()
            }
        }
    }
}''')
nux = nux.replace(
    "color = NuxColors.DarkGray,\n        fontSize = (14.sp).resp(),",
    "color = NuxColors.DarkGray,\n        fontSize = (13.sp).resp(),"
)
nux = nux.replace("cursorBrush = SolidColor(NuxColors.Yellow)", "cursorBrush = SolidColor(NuxColors.AccentSoft)")
nux = nux.replace("RoundedCornerShape((14.dp).resp())", "RoundedCornerShape((14.dp).resp())")
write("nux_components", nux)

# Settings components: better hierarchy, controls and responsive chip sizing.
settings_parts = read("nux_settings")
settings_parts = settings_parts.replace("val shape = RoundedCornerShape(21.dp)", "val shape = RoundedCornerShape(14.dp)")
settings_parts = settings_parts.replace("val shape = RoundedCornerShape(17.dp)", "val shape = RoundedCornerShape(12.dp)")
settings_parts = settings_parts.replace(".height(42.dp)\n            .clip(shape)", ".height(40.dp)\n            .clip(shape)")
settings_parts = settings_parts.replace("fontSize = 15.sp,\n            fontWeight = FontWeight.SemiBold", "fontSize = 13.sp,\n            fontWeight = FontWeight.SemiBold")
settings_parts = settings_parts.replace("fontSize = 12.sp,\n                lineHeight = 16.sp", "fontSize = 10.sp,\n                lineHeight = 14.sp")
settings_parts = settings_parts.replace("checkedTrackColor = AmberUi.Accent,", "checkedTrackColor = AmberUi.Accent,")
settings_parts = settings_parts.replace("thumbColor = Color.White,\n                    activeTrackColor = AmberUi.AccentSoft,", "thumbColor = Color.White,\n                    activeTrackColor = AmberUi.Accent,")
write("nux_settings", settings_parts)

amber_parts = read("amber_parts")
amber_parts = amber_parts.replace(
    "color = if (checked) Amber.Ink else Amber.TextDim,",
    "color = if (checked) Color.White else Amber.TextDim,"
)
amber_parts = amber_parts.replace(
    "color = if (on) Amber.Ink else Amber.TextDim,",
    "color = if (on) Color.White else Amber.TextDim,"
)
amber_parts = amber_parts.replace("val outer = RoundedCornerShape(10.dp)", "val outer = RoundedCornerShape(12.dp)")
amber_parts = amber_parts.replace("val inner = RoundedCornerShape(8.dp)", "val inner = RoundedCornerShape(10.dp)")
write("amber_parts", amber_parts)

amber_page = read("amber_page")
amber_page = amber_page.replace(
    ".background(Color(0xFF121115).copy(alpha = scrimAlpha))",
    ".background(Color(0xFF08194B).copy(alpha = scrimAlpha))"
)
# Bar: modern rectangle instead of stacking several oversized capsules.
amber_page = amber_page.replace(
    ".height(48.dp)\n                    .clip(CircleShape)\n                    .amberGlass(CircleShape)",
    ".height(44.dp)\n                    .clip(RoundedCornerShape(16.dp))\n                    .amberGlass(RoundedCornerShape(16.dp))",
    1
)
amber_page = amber_page.replace(
    ".height(40.dp)\n                        .clip(CircleShape)\n                        .background(AmberUi.SurfaceRaised, CircleShape)\n                        .border(1.dp, AmberUi.OutlineStrong, CircleShape)",
    ".height(38.dp)\n                        .clip(RoundedCornerShape(13.dp))\n                        .background(AmberUi.SurfaceRaised, RoundedCornerShape(13.dp))\n                        .border(1.dp, AmberUi.OutlineStrong, RoundedCornerShape(13.dp))",
    1
)
amber_page = amber_page.replace(
    ".height(48.dp)\n            .clip(CircleShape)\n            .amberGlass(CircleShape)\n            .padding(horizontal = 16.dp)",
    ".height(46.dp)\n            .clip(RoundedCornerShape(15.dp))\n            .amberGlass(RoundedCornerShape(15.dp))\n            .padding(horizontal = 14.dp)",
    1
)
amber_page = amber_page.replace(
    ".height(36.dp)\n            .clip(CircleShape)",
    ".height(36.dp)\n            .clip(RoundedCornerShape(12.dp))",
    1
)
amber_page = amber_page.replace(
    "Modifier.background(AmberUi.AccentBrush, CircleShape)\n                        .border(1.dp, AmberUi.AccentEdge, CircleShape)",
    "Modifier.background(AmberUi.AccentBrush, RoundedCornerShape(12.dp))\n                        .border(1.dp, AmberUi.AccentEdge, RoundedCornerShape(12.dp))",
    1
)
amber_page = amber_page.replace(
    ".height(52.dp)\n            .amberPress()\n            .clip(CircleShape)",
    ".height(48.dp)\n            .amberPress()\n            .clip(RoundedCornerShape(16.dp))",
    1
)
amber_page = amber_page.replace(
    ".background(AmberUi.Danger.copy(alpha = 0.08f), CircleShape)\n                        .border(1.dp, AmberUi.Danger.copy(alpha = 0.55f), CircleShape)",
    ".background(AmberUi.Danger.copy(alpha = 0.12f), RoundedCornerShape(16.dp))\n                        .border(1.dp, AmberUi.Danger.copy(alpha = 0.62f), RoundedCornerShape(16.dp))",
    1
)
amber_page = amber_page.replace(
    ".height(height)\n            .clip(CircleShape)\n            .background(if (filled) AmberUi.AccentBrush else SolidColor(AmberUi.GhostFill), CircleShape)\n            .border(\n                1.dp,\n                if (filled) AmberUi.AccentEdge else AmberUi.OutlineStrong,\n                CircleShape\n            )",
    ".height(height)\n            .clip(RoundedCornerShape(14.dp))\n            .background(if (filled) AmberUi.AccentBrush else SolidColor(AmberUi.SurfaceRaised), RoundedCornerShape(14.dp))\n            .border(\n                1.dp,\n                if (filled) AmberUi.AccentEdge else AmberUi.OutlineStrong,\n                RoundedCornerShape(14.dp)\n            )",
    1
)
amber_page = amber_page.replace("val shape = RoundedCornerShape(24.dp)", "val shape = RoundedCornerShape(18.dp)")
write("amber_page", amber_page)

amber_dialogs = read("amber_dialogs")
amber_dialogs = amber_dialogs.replace("val shape = RoundedCornerShape(12.dp)", "val shape = RoundedCornerShape(14.dp)", 1)
amber_dialogs = amber_dialogs.replace("else -> Amber.Ink", "else -> Amber.Text")
write("amber_dialogs", amber_dialogs)

# ---------------------------------------------------------------------------
# 3. Shared navigation, search, sidebar, filters and pill buttons.
# ---------------------------------------------------------------------------
screen_parts = read("screen_parts")
screen_parts = replace_function_body(screen_parts, "AmberNavPill", r'''{
    val items = listOf(
        Triple("mods", Icons.Outlined.FileDownload, onMods),
        Triple("accounts", Icons.Outlined.AccountCircle, onAccounts),
        Triple("settings", Icons.Outlined.Tune, onSettings)
    )
    val descriptions = mapOf("mods" to "Mod", "accounts" to "Akun", "settings" to "Pengaturan")
    val shell = RoundedCornerShape(16.dp)
    Row(
        modifier = Modifier
            .height(44.dp)
            .clip(shell)
            .amberGlass(shell)
            .padding(horizontal = 4.dp),
        horizontalArrangement = Arrangement.spacedBy(3.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        AmberRoundIcon(
            icon = Icons.AutoMirrored.Outlined.ArrowBack,
            description = "Kembali ke Home",
            onClick = onBack
        )
        items.forEach { (id, icon, onClick) ->
            if (id == active) {
                Row(
                    modifier = Modifier
                        .height(36.dp)
                        .clip(RoundedCornerShape(12.dp))
                        .background(AmberUi.AccentBrush, RoundedCornerShape(12.dp))
                        .border(1.dp, AmberUi.AccentEdge, RoundedCornerShape(12.dp))
                        .padding(horizontal = 11.dp),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Icon(
                        imageVector = activeIcon ?: icon,
                        contentDescription = null,
                        tint = Color.White,
                        modifier = Modifier.size(16.dp)
                    )
                    Spacer(modifier = Modifier.width(6.dp))
                    Text(
                        text = activeLabel,
                        color = Color.White,
                        fontWeight = FontWeight.Bold,
                        fontSize = 12.sp,
                        maxLines = 1
                    )
                }
            } else {
                AmberRoundIcon(
                    icon = icon,
                    description = descriptions[id] ?: id,
                    onClick = onClick
                )
            }
        }
    }
}''')
screen_parts = replace_function_body(screen_parts, "AmberSearchPill", r'''{
    val shape = RoundedCornerShape(14.dp)
    Row(
        modifier = modifier
            .height(44.dp)
            .clip(shape)
            .amberGlass(shape)
            .padding(start = 13.dp, end = 6.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        Icon(
            imageVector = Icons.Outlined.Search,
            contentDescription = null,
            tint = AmberUi.AccentSoft,
            modifier = Modifier.size(18.dp)
        )
        Spacer(modifier = Modifier.width(8.dp))
        Box(
            modifier = Modifier.weight(1f),
            contentAlignment = Alignment.CenterStart
        ) {
            if (value.isEmpty()) {
                Text(
                    text = placeholder,
                    color = AmberUi.TextDim,
                    fontSize = 12.sp,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis
                )
            }
            BasicTextField(
                value = value,
                onValueChange = onValueChange,
                textStyle = TextStyle(
                    color = AmberUi.Text,
                    fontSize = 13.sp,
                    fontWeight = FontWeight.Medium
                ),
                cursorBrush = SolidColor(AmberUi.AccentSoft),
                singleLine = true,
                modifier = Modifier.fillMaxWidth().textPointer()
            )
        }
        if (value.isNotEmpty()) {
            Box(
                modifier = Modifier
                    .size(32.dp)
                    .clip(RoundedCornerShape(10.dp))
                    .background(AmberUi.SurfaceRaised)
                    .clickable { onValueChange("") },
                contentAlignment = Alignment.Center
            ) {
                Icon(
                    imageVector = Icons.Outlined.Close,
                    contentDescription = Tr.t("Hapus teks"),
                    tint = AmberUi.TextDim,
                    modifier = Modifier.size(16.dp)
                )
            }
        }
    }
}''')
screen_parts = replace_function_body(screen_parts, "AmberSideItem", r'''{
    val shape = RoundedCornerShape(12.dp)
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .height(42.dp)
            .amberPress()
            .clip(shape)
            .then(
                if (selected) {
                    Modifier
                        .background(AmberUi.AccentBrush, shape)
                        .border(1.dp, AmberUi.AccentEdge, shape)
                } else {
                    Modifier.amberGlass(shape)
                }
            )
            .clickable { onClick() }
            .padding(horizontal = 10.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        if (leading != null) {
            Box(modifier = Modifier.size(20.dp), contentAlignment = Alignment.Center) { leading() }
        } else {
            Icon(
                imageVector = icon,
                contentDescription = null,
                tint = if (selected) Color.White else AmberUi.AccentSoft,
                modifier = Modifier.size(17.dp)
            )
        }
        Spacer(modifier = Modifier.width(8.dp))
        Text(
            text = label,
            color = AmberUi.Text,
            fontWeight = if (selected) FontWeight.Bold else FontWeight.Medium,
            fontSize = 11.sp,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis
        )
    }
}''')
screen_parts = replace_function_body(screen_parts, "AmberFilterPill", r'''{
    val shape = RoundedCornerShape(11.dp)
    Row(
        modifier = modifier
            .height(36.dp)
            .clip(shape)
            .amberGlass(shape)
            .clickable { onClick() }
            .padding(horizontal = 10.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        if (label.isNotBlank()) {
            Text(
                text = label,
                color = AmberUi.TextDim,
                fontSize = 10.sp,
                maxLines = 1
            )
            Spacer(modifier = Modifier.width(5.dp))
        }
        Text(
            text = value,
            color = AmberUi.Text,
            fontWeight = FontWeight.Bold,
            fontSize = 11.sp,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
            modifier = Modifier.widthIn(max = 120.dp)
        )
        if (showChevron) {
            Spacer(modifier = Modifier.width(3.dp))
            Icon(
                imageVector = Icons.Outlined.KeyboardArrowDown,
                contentDescription = null,
                tint = AmberUi.TextDim,
                modifier = Modifier.size(15.dp)
            )
        }
    }
}''')
screen_parts = replace_function_body(screen_parts, "AmberPillButton", r'''{
    val shape = RoundedCornerShape(13.dp)
    val fill = when {
        danger && filled -> AmberUi.Danger.copy(alpha = 0.18f)
        filled -> AmberUi.AccentBrush
        else -> SolidColor(AmberUi.SurfaceRaised)
    }
    Row(
        modifier = modifier
            .alpha(if (enabled) 1f else 0.45f)
            .height(40.dp)
            .amberPress(enabled = enabled)
            .clip(shape)
            .background(fill, shape)
            .border(
                1.dp,
                if (danger) AmberUi.Danger.copy(alpha = 0.68f) else if (filled) AmberUi.AccentEdge else AmberUi.OutlineStrong,
                shape
            )
            .clickable(enabled = enabled) { onClick() }
            .padding(horizontal = 13.dp),
        horizontalArrangement = Arrangement.Center,
        verticalAlignment = Alignment.CenterVertically
    ) {
        if (icon != null) {
            Icon(
                imageVector = icon,
                contentDescription = null,
                tint = if (danger) AmberUi.Danger else Color.White,
                modifier = Modifier.size(16.dp)
            )
            Spacer(modifier = Modifier.width(6.dp))
        }
        Text(
            text = text,
            color = if (danger) AmberUi.Danger else Color.White,
            fontWeight = FontWeight.Bold,
            fontSize = 11.sp,
            maxLines = 1
        )
    }
}''')
screen_parts = replace_function_body(screen_parts, "AmberRoundIcon", r'''{
    val shape = CircleShape
    Box(
        modifier = Modifier
            .size(36.dp)
            .clip(shape)
            .amberGlass(shape)
            .clickable { onClick() },
        contentAlignment = Alignment.Center
    ) {
        Icon(
            imageVector = icon,
            contentDescription = Tr.t(description),
            tint = AmberUi.Text,
            modifier = Modifier.size(18.dp)
        )
    }
}''')
screen_parts = replace_function_body(screen_parts, "AmberCard", r'''{
    val shape = RoundedCornerShape(18.dp)
    Column(
        modifier = modifier
            .fillMaxWidth()
            .clip(shape)
            .amberGlass(shape)
            .padding(horizontal = 14.dp, vertical = 5.dp),
        content = content
    )
}''')
write("screen_parts", screen_parts)

# ---------------------------------------------------------------------------
# 4. Screen-level layout polish while preserving each screen's live state logic.
# ---------------------------------------------------------------------------
design = read("design")
if "fun NWCPageHeading(" not in design:
    anchor = "@Composable\nfun NWCSectionLabel("
    header = r'''@Composable
fun NWCPageHeading(
    title: String,
    subtitle: String,
    modifier: Modifier = Modifier
) {
    val shape = RoundedCornerShape(15.dp)
    Row(
        modifier = modifier
            .fillMaxWidth()
            .padding(bottom = 7.dp)
            .clip(shape)
            .background(Brush.linearGradient(listOf(Color(0xA97E91E1), Color(0x8E526DC0))), shape)
            .border(1.dp, NWCColors.Border, shape)
            .padding(horizontal = 13.dp, vertical = 7.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        Column(
            modifier = Modifier.weight(1f),
            verticalArrangement = Arrangement.spacedBy(1.dp)
        ) {
            Text(
                "NEW WORLD CRAFT  /  LUMINA",
                color = NWCColors.AccentSoft,
                fontSize = 7.sp,
                fontWeight = FontWeight.ExtraBold,
                letterSpacing = 1.1.sp,
                maxLines = 1
            )
            Text(
                title,
                color = NWCColors.Text,
                fontSize = 16.sp,
                lineHeight = 19.sp,
                fontWeight = FontWeight.Black,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis
            )
        }
        Spacer(Modifier.width(10.dp))
        Text(
            subtitle,
            color = NWCColors.Muted,
            fontSize = 8.sp,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis
        )
    }
}

'''
    if anchor not in design:
        raise SystemExit("Cannot add the shared LUMINA page heading to BLDesignSystem.")
    design = design.replace(anchor, header + anchor, 1)

# Refresh the shared NWC colors and glass fills defined by the previous 1.2.05 migration.
for old, new in (
    ("Color(0xFF142B79)", "Color(0xFF142B79)"),
    ("Color(0xFF0D1D59)", "Color(0xFF0B1C54)"),
    ("Color(0xFF24439C)", "Color(0xFF2A4EA5)"),
    ("Color(0xA45E70C6)", "Color(0xA9657CCF)"),
    ("Color(0xB96E7BD0)", "Color(0xBF7C8FDC)"),
    ("Color(0xD46D59F5)", "Color(0xDA8869FF)"),
    ("Color(0x80FFFFFF)", "Color(0x98FFFFFF)"),
    ("Color(0xD9FFFFFF)", "Color(0xE6FFFFFF)"),
    ("Color(0xFF936BFF)", "Color(0xFF936BFF)"),
    ("Color(0xFFF2EAFF)", "Color(0xFFF3EDFF)"),
    ("Color(0xFF9B71FF)", "Color(0xFF9A71FF)"),
    ("Color(0xFF618DFF)", "Color(0xFF5E91F6)"),
):
    design = design.replace(old, new)
write("design", design)

accounts = read("accounts")
# Insert a compact heading under the common top navigation.
needle = '        if (accounts.isEmpty()) {'
if "NWCPageHeading(" not in accounts:
    accounts = replace_once(
        accounts,
        needle,
        '        NWCPageHeading("Аккаунты", "Профили входа и скины")\n\n' + needle,
        "accounts page heading"
    )
accounts = accounts.replace("val shape = RoundedCornerShape(26.dp)", "val shape = RoundedCornerShape(18.dp)", 1)
accounts = accounts.replace("val shape = RoundedCornerShape(30.dp)", "val shape = RoundedCornerShape(20.dp)", 1)
accounts = accounts.replace("modifier = Modifier.size(46.dp)", "modifier = Modifier.size(42.dp)", 1)
accounts = accounts.replace("fontSize = 17.sp,", "fontSize = 14.sp,", 1)
accounts = accounts.replace("fontSize = 14.sp,", "fontSize = 11.sp,", 1)
accounts = accounts.replace("fontSize = 26.sp,", "fontSize = 21.sp,", 1)
accounts = accounts.replace("fontSize = 15.sp,", "fontSize = 12.sp,", 2)
accounts = accounts.replace("fontSize = 13.sp,", "fontSize = 11.sp,", 1)
write("accounts", accounts)

mods = read("mods")
needle = '        if (selectedInstance == null) {'
if "NWCPageHeading(" not in mods:
    mods = replace_once(
        mods,
        needle,
        '        NWCPageHeading(\n            if (mainMode == "browse") "Katalog konten" else "Konten terpasang",\n            "Mod, resource pack, shader, dan world"\n        )\n\n' + needle,
        "mods page heading"
    )
mods = mods.replace("val shape = RoundedCornerShape(24.dp)", "val shape = RoundedCornerShape(18.dp)")
mods = mods.replace("val iconShape = RoundedCornerShape(14.dp)", "val iconShape = RoundedCornerShape(12.dp)")
mods = mods.replace(".height(48.dp)\n            .clip(CircleShape)\n            .amberGlass(CircleShape)", ".height(44.dp)\n            .clip(RoundedCornerShape(14.dp))\n            .amberGlass(RoundedCornerShape(14.dp))")
write("mods", mods)

settings = read("settings")
needle = "        if (chipNav) {"
if "NWCPageHeading(" not in settings:
    settings = replace_once(
        settings,
        needle,
        '        if (!embedded) NWCPageHeading("Pengaturan", "Kontrol, tampilan, performa, dan input")\n\n' + needle,
        "settings page heading"
    )
# Renderer choice cards currently use tiny six-dp corners; align with LUMINA controls.
settings = settings.replace("RoundedCornerShape(6.dp)", "RoundedCornerShape(12.dp)")
settings = settings.replace("RoundedCornerShape(4.dp)", "RoundedCornerShape(8.dp)")
write("settings", settings)

create = read("create")
create = create.replace(
    ".height(48.dp)\n                    .clip(CircleShape)\n                    .amberGlass(CircleShape)\n                    .padding(start = 18.dp, end = 4.dp)",
    ".height(44.dp)\n                    .clip(RoundedCornerShape(15.dp))\n                    .amberGlass(RoundedCornerShape(15.dp))\n                    .padding(start = 13.dp, end = 4.dp)",
    1
)
create = create.replace("val shape = RoundedCornerShape(24.dp)", "val shape = RoundedCornerShape(18.dp)")
create = create.replace("val iconShape = RoundedCornerShape(14.dp)", "val iconShape = RoundedCornerShape(12.dp)")
create = create.replace(
    ".height(40.dp)\n            .clip(CircleShape)\n            .then(\n                if (selected) {",
    ".height(38.dp)\n            .clip(RoundedCornerShape(12.dp))\n            .then(\n                if (selected) {",
    1
)
create = create.replace("Modifier.background(AmberUi.AccentBrush, CircleShape)\n                        .border(1.dp, AmberUi.AccentEdge, CircleShape)",
                      "Modifier.background(AmberUi.AccentBrush, RoundedCornerShape(12.dp))\n                        .border(1.dp, AmberUi.AccentEdge, RoundedCornerShape(12.dp))",1)
write("create", create)

# Card and popup windows that have their own shapes/fills rather than using AmberPage.
mod_detail = read("mod_detail")
mod_detail = mod_detail.replace("RoundedCornerShape(26.dp)", "RoundedCornerShape(18.dp)")
mod_detail = mod_detail.replace("RoundedCornerShape(24.dp)", "RoundedCornerShape(18.dp)")
mod_detail = mod_detail.replace("RoundedCornerShape(20.dp)", "RoundedCornerShape(16.dp)")
write("mod_detail", mod_detail)

edit_instance = read("edit_instance")
edit_instance = edit_instance.replace("RoundedCornerShape(28.dp)", "RoundedCornerShape(18.dp)")
edit_instance = edit_instance.replace("RoundedCornerShape(24.dp)", "RoundedCornerShape(18.dp)")
write("edit_instance", edit_instance)

instance_picker = read("instance_picker")
instance_picker = instance_picker.replace("RoundedCornerShape(24.dp)", "RoundedCornerShape(18.dp)")
instance_picker = instance_picker.replace("RoundedCornerShape(20.dp)", "RoundedCornerShape(16.dp)")
write("instance_picker", instance_picker)

delete_instance = read("delete_instance")
delete_instance = delete_instance.replace("RoundedCornerShape(24.dp)", "RoundedCornerShape(18.dp)")
write("delete_instance", delete_instance)

download = read("download")
download = download.replace("RoundedCornerShape(28.dp)", "RoundedCornerShape(20.dp)")
download = download.replace("RoundedCornerShape(24.dp)", "RoundedCornerShape(18.dp)")
write("download", download)

# ---------------------------------------------------------------------------
# 5. Consistent type and surface tokens across the whole launcher UI.
# ---------------------------------------------------------------------------
old_palette = {
    "0xFF0B0E13": "0xFF142B79",
    "0xFF0D1011": "0xFF142B79",
    "0xFF080B0C": "0xFF0B1C54",
    "0xFF050A14": "0xFF0B1C54",
    "0xFF080D18": "0xFF142B79",
    "0xFF111B2B": "0xFF2A4EA5",
    "0xFF14191A": "0xFF2A4EA5",
    "0xFF111516": "0xFF213B8D",
    "0xFF1B2021": "0xA9657CCF",
    "0xFF252B2B": "0xBF7C8FDC",
    "0xFF3B2A23": "0xDA8869FF",
    "0xFF3A4140": "0x98FFFFFF",
    "0xFF6B5144": "0xFFD3C5FF",
    "0xFFF0784F": "0xFF936BFF",
    "0xFFFFC5A8": "0xFFF3EDFF",
    "0xFF23140F": "0xFF28175F",
    "0xFFF0E9DF": "0xFFFFFFFF",
    "0xFFB2A89C": "0xFFDCE5FF",
    "0xFFF06B63": "0xFFFF7088",
    "0xFF91C8B2": "0xFF79B6FF",
    "0xFF414947": "0xFF7C8FD2",
    "0xFF344152": "0x98FFFFFF",
    "0xFFD8F36A": "0xFF936BFF",
    "0xFFE7F8A8": "0xFFF3EDFF",
    "0xFF151C0A": "0xFF28175F",
    "0xFF536273": "0xFFB8C6F5",
    "0xFF9DA9B7": "0xFFDCE5FF",
    "0xFFBDEB82": "0xFF79B6FF",
    "0xFF78B8DE": "0xFF79B6FF",
    "0xFF0F1115": "0xFF142B79",
    "0xFF18171C": "0xFF1D347F",
    "0xFF101014": "0xFF142B79",
}
palette_pattern = re.compile("|".join(re.escape(k) for k in sorted(old_palette, key=len, reverse=True)))
font_asset = re.compile(
    r'FontFamily\(android\.graphics\.Typeface\.createFromAsset\(context\.assets,\s*"fonts/Baloo2\.ttf"\)\)'
)
restyled = 0
for path in UI.rglob("*.kt"):
    source = path.read_text(encoding="utf-8", errors="replace")
    updated = palette_pattern.sub(lambda m: old_palette[m.group(0)], source)
    updated = font_asset.sub("FontFamily.SansSerif", updated)
    updated = updated.replace("FontFamily.Default", "FontFamily.SansSerif")
    # Normalize the family of common surface shapes, but leave circular icons and in-game controls intact.
    for old, new in (
        ("RoundedCornerShape(30.dp)", "RoundedCornerShape(20.dp)"),
        ("RoundedCornerShape(28.dp)", "RoundedCornerShape(20.dp)"),
        ("RoundedCornerShape(26.dp)", "RoundedCornerShape(18.dp)"),
        ("RoundedCornerShape(24.dp)", "RoundedCornerShape(18.dp)"),
        ("RoundedCornerShape(22.dp)", "RoundedCornerShape(16.dp)"),
        ("RoundedCornerShape(21.dp)", "RoundedCornerShape(14.dp)"),
        ("RoundedCornerShape(20.dp)", "RoundedCornerShape(16.dp)"),
        ("RoundedCornerShape(17.dp)", "RoundedCornerShape(13.dp)"),
    ):
        updated = updated.replace(old, new)
    if updated != source:
        if "FontFamily.SansSerif" in updated and "import androidx.compose.ui.text.font.FontFamily" not in updated:
            updated = add_import(updated, "androidx.compose.ui.text.font.FontFamily")
        path.write_text(updated, encoding="utf-8")
        restyled += 1

# The previous pass also includes the in-game NWC B-Menu: keep its translucent game overlay blue-violet.
menu = FILES["bmenu"]
menu_text = menu.read_text(encoding="utf-8")
menu_text = menu_text.replace("Color(0x7A142B79)", "Color(0x8B142B79)")
menu_text = menu_text.replace("Color(0x3D142B79)", "Color(0x5A142B79)")
menu.write_text(menu_text, encoding="utf-8")

# ---------------------------------------------------------------------------
# 6. Version 1.2.06 and build metadata. Stable package/release is untouched.
# ---------------------------------------------------------------------------
VERSION_FILE.write_text("1.2.06\n", encoding="utf-8")
ROOT_VERSION.write_text("1.2.06\n", encoding="utf-8")
gradle = GRADLE.read_text(encoding="utf-8")
codes = list(re.finditer(r"(?m)^(\s*versionCode\s*=\s*)(?:\d[\d_]*)\s*$", gradle))
if len(codes) != 1:
    raise SystemExit("Expected exactly one isolated app versionCode; found " + str(len(codes)))
m = codes[0]
gradle = gradle[:m.start()] + m.group(1) + "1_002_006" + gradle[m.end():]
names = list(re.finditer(r'(?ms)^(\s*versionName\s*=.*?^\s*\?:\s*")([^"]+)(".*?$)', gradle))
if len(names) != 1:
    raise SystemExit("Expected exactly one Gradle versionName fallback; found " + str(len(names)))
m = names[0]
gradle = gradle[:m.start()] + m.group(1) + "1.2.06" + m.group(3) + gradle[m.end():]
if "versionCode = 1_002_006" not in gradle or '?: "1.2.06"' not in gradle:
    raise SystemExit("Gradle version metadata did not update to 1.2.06.")
GRADLE.write_text(gradle, encoding="utf-8")

# No user image/video wallpapers: the background stays a Compose-generated LUMINA scene.
dashboard = SCREENS / "DashboardScreen.kt"
dashboard_text = dashboard.read_text(encoding="utf-8")
if re.search(r"(?<!fun )HomeBackground\s*\(", dashboard_text):
    raise SystemExit("Legacy photo/video HomeBackground call reappeared in DashboardScreen.")
if "NWCGeneratedBackdrop" not in dashboard_text:
    raise SystemExit("Dashboard lost the native generated LUMINA backdrop.")

# Structural/behavior guard: preserve key actions and screen routes.
for path, tokens_required in (
    (FILES["accounts"], ("AccountManager.selectAccount(acc)", "AddAccountModal(", "DeleteAccountDialog(")),
    (FILES["mods"], ("NuxModManager.downloadVersionAndDependencies(", "InstalledItemRow(", "ModrinthHitRow(")),
    (FILES["create"], ("onInstanceCreated(", "onModpackImport(", "CiVersionCard(")),
    (FILES["settings"], ("commitSettings()", "SettingSwitchRow(", "SettingSliderRow(")),
    (FILES["edit_instance"], ("onInstanceUpdated(", "onInstanceDeleted(", "NuxInstanceSettingsDialog(")),
    (FILES["screen_parts"], ("fun AmberPillButton(", "fun AmberNavPill(", "fun AmberSearchPill(")),
):
    content = path.read_text(encoding="utf-8")
    missing = [token for token in tokens_required if token not in content]
    if missing:
        raise SystemExit("Functional UI callback guard failed in " + str(path) + ": " + ", ".join(missing))

VERSION_FILE.write_text("1.2.06\n", encoding="utf-8")
print("NWC 1.2.06 LUMINA FULL UI applied.")
print("Unified glass materials, navigation, search, filters, cards, buttons, switches, sliders, text fields and dialogs.")
print("Polished Accounts, Mods, Settings, Create Instance, profile and download surfaces.")
print("Sans-serif typography normalized across UI; all gameplay/auth/install/save callbacks preserved.")
print("No photo/video wallpaper calls; native LUMINA background retained.")
print("Version 1.2.06 / versionCode 1002006. Restyled source files:", restyled)
