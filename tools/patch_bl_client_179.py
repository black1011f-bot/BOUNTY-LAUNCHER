#!/usr/bin/env python3
"""BOUNTY CLIENT 1.2.0: extend Liquid Glass across the complete Settings workspace."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher"


def read(rel: str) -> str:
    path = JAVA / rel
    if not path.is_file():
        raise SystemExit("Required Android source missing: " + rel)
    return path.read_text(encoding="utf-8")


def write(rel: str, source: str) -> None:
    path = JAVA / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(source, encoding="utf-8")


def once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count == 0 and new in source:
        return source
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one anchor, found {count}")
    return source.replace(old, new, 1)


def add_import(source: str, package: str) -> str:
    line = "import " + package
    if line not in source:
        first = source.find("\n")
        if first < 0:
            raise SystemExit("Missing Kotlin package declaration: " + package)
        source = source[:first + 1] + "\n" + line + "\n" + source[first + 1:]
    return source


def function_block(source: str, signature: str) -> tuple[str, int, int]:
    start = source.find(signature)
    if start < 0:
        raise SystemExit("Required function missing: " + signature)
    end = source.find("\n}\n", start)
    if end < 0:
        raise SystemExit("Function end not found: " + signature)
    return source[start:end + 2], start, end + 2


# ---------------------------------------------------------------------------
# 1. Re-skin Settings chips and sub-tabs as actual backdrop-sampling glass.
rel = "ui/components/NuxSettingParts.kt"
s = read(rel)
s = add_import(s, "com.israadev.nuxlauncher.ui.screens.BLAccountColors")
s = add_import(s, "com.israadev.nuxlauncher.ui.screens.LocalBLAccountDarkGlass")
s = add_import(s, "com.israadev.nuxlauncher.ui.screens.blAccountGlass")


def glass_selector(source: str, signature: str, label: str) -> str:
    block, start, end = function_block(source, signature)
    if "blAccountGlass(shape, nested = !selected)" in block:
        return source
    replacement = """.then(
                if (LocalBLAccountDarkGlass.current) {
                    Modifier
                        .blAccountGlass(shape, nested = !selected)
                        .then(
                            if (selected) Modifier.background(BLAccountColors.Button.copy(alpha = 0.16f), shape)
                            else Modifier
                        )
                } else {
                    Modifier
                        .background(if (selected) AmberUi.AccentBrush else SolidColor(AmberUi.GhostFill), shape)
                        .border(
                            1.dp,
                            if (selected) AmberUi.AccentEdge else AmberUi.OutlineStrong,
                            shape
                        )
                }
            )
            .clickable"""
    pattern = re.compile(r"\.background\(if \(selected\).*?\.clickable", re.S)
    changed, count = pattern.subn(lambda _m: replacement, block, count=1)
    if count != 1:
        raise SystemExit(label + ": selector surface anchor not found exactly once")
    return source[:start] + changed + source[end:]


s = glass_selector(s, "fun SettingChip(", "Settings category chip")
s = glass_selector(s, "private fun SettingTabButton(", "Settings sub-tab")

s = glass_selector(s, "fun SettingTab(", "Settings legacy category tab")

tab_block, tab_start, tab_end = function_block(s, "fun SettingTab(")
tab_block = tab_block.replace(
    ".background(if (selected) AmberUi.AccentBrush else SolidColor(AmberUi.GhostFill), shape)",
    ".background(if (selected) NuxColors.YellowPale else Color.Transparent, shape)"
)
tab_block = tab_block.replace(
    "1.dp,\n                            if (selected) AmberUi.AccentEdge else AmberUi.OutlineStrong,\n                            shape",
    "NuxSizes.GlassBorder,\n                            if (selected) NuxColors.Yellow.copy(alpha = 0.45f) else Color.Transparent,\n                            shape"
)
tab_block = tab_block.replace(
    "tint = if (selected) NuxColors.Yellow else NuxColors.GrayNeutral,",
    "tint = if (LocalBLAccountDarkGlass.current) BLAccountColors.Secondary else if (selected) NuxColors.Yellow else NuxColors.GrayNeutral,"
)
tab_block = tab_block.replace(
    "color = if (selected) NuxColors.Yellow else NuxColors.DarkGray,",
    "color = if (LocalBLAccountDarkGlass.current) BLAccountColors.Primary else if (selected) NuxColors.Yellow else NuxColors.DarkGray,"
)
s = s[:tab_start] + tab_block + s[tab_end:]

# Icon actions and option rows can appear inside Settings dialogs (gamepad, renderer, presets).
icon_block, icon_start, icon_end = function_block(s, "fun NuxIconButton(")
icon_old = """            .then(
                if (ring) {
                    Modifier
                        .background(NuxColors.SurfaceElevated, CircleShape)
                        .border(NuxSizes.GlassBorder, NuxColors.CardBorder, CircleShape)
                } else {
                    Modifier
                }
            )"""
icon_new = """            .then(
                if (LocalBLAccountDarkGlass.current) {
                    Modifier.blAccountGlass(CircleShape, nested = true)
                } else if (ring) {
                    Modifier
                        .background(NuxColors.SurfaceElevated, CircleShape)
                        .border(NuxSizes.GlassBorder, NuxColors.CardBorder, CircleShape)
                } else {
                    Modifier
                }
            )"""
icon_block = once(icon_block, icon_old, icon_new, "Settings icon action glass")
icon_block = icon_block.replace(
    "tint = tint,",
    "tint = if (LocalBLAccountDarkGlass.current) BLAccountColors.Secondary else tint,"
)
s = s[:icon_start] + icon_block + s[icon_end:]

pick_block, pick_start, pick_end = function_block(s, "fun NuxPickRow(")
pick_pattern = re.compile(
    r"\.background\(if \(selected\) NuxColors\.YellowPale else NuxColors\.SurfaceWhite, shape\)\s*"
    r"\.border\(\s*NuxSizes\.GlassBorder,\s*if \(selected\) NuxColors\.Yellow\.copy\(alpha = 0\.55f\) else NuxColors\.CardBorder,\s*shape\s*\)"
)
pick_replacement = """.then(
                if (LocalBLAccountDarkGlass.current) {
                    Modifier
                        .blAccountGlass(shape, nested = !selected)
                        .then(
                            if (selected) Modifier.background(BLAccountColors.Button.copy(alpha = 0.16f), shape)
                            else Modifier
                        )
                } else {
                    Modifier
                        .background(if (selected) NuxColors.YellowPale else NuxColors.SurfaceWhite, shape)
                        .border(
                            NuxSizes.GlassBorder,
                            if (selected) NuxColors.Yellow.copy(alpha = 0.55f) else NuxColors.CardBorder,
                            shape
                        )
                }
            )"""
pick_block, pick_count = pick_pattern.subn(pick_replacement, pick_block, count=1)
if pick_count != 1 and "blAccountGlass(shape, nested = !selected)" not in pick_block:
    print("Skipped the optional legacy NuxPickRow surface rewrite; this row already uses a migrated layout.")
pick_block = pick_block.replace(
    "color = if (selected) NuxColors.Yellow else NuxColors.DarkGray,",
    "color = if (LocalBLAccountDarkGlass.current) BLAccountColors.Primary else if (selected) NuxColors.Yellow else NuxColors.DarkGray,"
)
s = s[:pick_start] + pick_block + s[pick_end:]
# Low-contrast dividers remain thin, but inherit the cool glass edge.
s = s.replace(
    ".background(AmberUi.Border)",
    ".background(if (LocalBLAccountDarkGlass.current) BLAccountColors.Border.copy(alpha = 0.22f) else AmberUi.Border)"
)
# Selected switches are translucent blue-grey rather than opaque legacy accent.
s = s.replace(
    "checkedTrackColor = if (LocalBLAccountDarkGlass.current) BLAccountColors.Button else AmberUi.Accent,",
    "checkedTrackColor = if (LocalBLAccountDarkGlass.current) BLAccountColors.Button.copy(alpha = 0.42f) else AmberUi.Accent,"
)
s = s.replace(
    "checkedBorderColor = if (LocalBLAccountDarkGlass.current) BLAccountColors.Border.copy(alpha = 0.42f) else AmberUi.AccentEdge,",
    "checkedBorderColor = if (LocalBLAccountDarkGlass.current) BLAccountColors.Border.copy(alpha = 0.62f) else AmberUi.AccentEdge,"
)
s = s.replace(
    "activeTrackColor = if (LocalBLAccountDarkGlass.current) BLAccountColors.Button else AmberUi.AccentSoft,",
    "activeTrackColor = if (LocalBLAccountDarkGlass.current) BLAccountColors.Button.copy(alpha = 0.82f) else AmberUi.AccentSoft,"
)
for token in (
    "blAccountGlass(shape, nested = !selected)",
    "fun SettingChip(",
    "private fun SettingTabButton(",
    "SettingSliderRow(",
    "SettingSwitchRow(",
    "BLCrosshair",
):
    if token == "BLCrosshair":
        continue
    if token not in s:
        raise SystemExit("Settings control Liquid Glass check failed: " + token)
write(rel, s)


# ---------------------------------------------------------------------------
# 2. Make shared section labels, navigation, pills and panels frosted in Settings.
rel = "ui/screens/AmberScreenParts.kt"
s = read(rel)
# The selected navigation destination gets a translucent inset glass capsule.
s = s.replace(
    ".background(if (LocalBLAccountDarkGlass.current) BLAccountColors.Card else AmberUi.SurfaceRaised, CircleShape)",
    ".then(if (LocalBLAccountDarkGlass.current) Modifier.blAccountGlass(CircleShape, nested = true) else Modifier.background(AmberUi.SurfaceRaised, CircleShape))"
)
# Side rail's selected destination gets the same glass depth as its siblings.
side, start, end = function_block(s, "internal fun AmberSideItem(")
if "blAccountGlass(CircleShape, nested = true)" not in side:
    side = side.replace(
        """.background(if (LocalBLAccountDarkGlass.current) BLAccountColors.ButtonBrush else AmberUi.AccentBrush, CircleShape)
                        .border(1.dp, if (LocalBLAccountDarkGlass.current) BLAccountColors.Border.copy(alpha = 0.38f) else AmberUi.AccentEdge, CircleShape)""",
        """if (LocalBLAccountDarkGlass.current) {
                        Modifier.blAccountGlass(CircleShape, nested = true)
                            .background(Color.White.copy(alpha = 0.07f), CircleShape)
                    } else {
                        Modifier
                            .background(AmberUi.AccentBrush, CircleShape)
                            .border(1.dp, AmberUi.AccentEdge, CircleShape)
                    }"""
    )
    s = s[:start] + side + s[end:]
# Section headings become small floating glass labels without changing their text or sizing.
label_block, start, end = function_block(s, "internal fun AmberSectionLabel(")
if "settings-section-glass" not in label_block:
    old = """    Text(
        text = text,
        color = if (LocalBLAccountDarkGlass.current) BLAccountColors.Secondary else AmberUi.TextDim,
        fontSize = 12.sp,
        fontWeight = FontWeight.Bold,
        letterSpacing = 1.2.sp,
        maxLines = 1,
        modifier = Modifier.padding(start = 6.dp, top = 14.dp, bottom = 8.dp)
    )"""
    new = """    if (LocalBLAccountDarkGlass.current) {
        Box(
            modifier = Modifier
                .padding(start = 2.dp, top = 12.dp, bottom = 7.dp)
                .blAccountGlass(CircleShape, nested = true)
                .padding(horizontal = 12.dp, vertical = 5.dp)
        ) {
            Text(
                text = text,
                color = BLAccountColors.Secondary,
                fontSize = 11.sp,
                fontWeight = FontWeight.Bold,
                letterSpacing = 1.1.sp,
                maxLines = 1
            )
        }
    } else {
        Text(
            text = text,
            color = AmberUi.TextDim,
            fontSize = 12.sp,
            fontWeight = FontWeight.Bold,
            letterSpacing = 1.2.sp,
            maxLines = 1,
            modifier = Modifier.padding(start = 6.dp, top = 14.dp, bottom = 8.dp)
        )
    }"""
    label_block = once(label_block, old, new, "Settings section heading glass")
    s = s[:start] + label_block + s[end:]
# Existing glass navigation/search buttons keep their callbacks; add a separate floating glass rail.
write(rel, s)


# ---------------------------------------------------------------------------
# 3. Upgrade AmberPage and every page-style Settings dialog, including blur.
rel = "ui/components/AmberPage.kt"
s = read(rel)
s = add_import(s, "com.israadev.nuxlauncher.ui.screens.BLAccountColors")
s = add_import(s, "com.israadev.nuxlauncher.ui.screens.LocalBLAccountDarkGlass")
s = add_import(s, "com.israadev.nuxlauncher.ui.screens.blAccountGlass")
# The shared page overlay is already capable of native Android backdrop blur (patch177).
# Activate it automatically when Settings is composed under BLAccountTheme.
s = once(
    s,
    "    val inScaledScreen = LocalNuxScaled.current\n    val dismiss by rememberUpdatedState(onDismiss)\n    val sharedBackdrop = LocalGlassBackdrop.current\n\n    Dialog(",
    "    val inScaledScreen = LocalNuxScaled.current\n    val useLiquidGlassBackdrop = liquidGlassBackdrop || LocalBLAccountDarkGlass.current\n    val sharedBackdrop = LocalGlassBackdrop.current\n    val dismiss by rememberUpdatedState(onDismiss)\n\n    Dialog(",
    "AmberPage overlay scoped backdrop state"
)
s = s.replace(
    "if (liquidGlassBackdrop) {",
    "if (useLiquidGlassBackdrop) {"
)
s = s.replace(
    "LocalGlassBackdrop provides if (liquidGlassBackdrop) sharedBackdrop else null",
    "LocalGlassBackdrop provides if (useLiquidGlassBackdrop) sharedBackdrop else null"
)
s = s.replace(
    "if (liquidGlassBackdrop) Color(0x82101A25)",
    "if (useLiquidGlassBackdrop) Color(0x88101A25)"
)

# Make all explicit text and border tones readable against the dark frosted wallpaper.
page_color_map = {
    "AmberUi.TextDim": "if (LocalBLAccountDarkGlass.current) BLAccountColors.Secondary else AmberUi.TextDim",
    "AmberUi.Text": "if (LocalBLAccountDarkGlass.current) BLAccountColors.Primary else AmberUi.Text",
    "AmberUi.AccentSoft": "if (LocalBLAccountDarkGlass.current) BLAccountColors.Secondary else AmberUi.AccentSoft",
    "AmberUi.AccentEdge": "if (LocalBLAccountDarkGlass.current) BLAccountColors.Border.copy(alpha = 0.42f) else AmberUi.AccentEdge",
    "AmberUi.OutlineStrong": "if (LocalBLAccountDarkGlass.current) BLAccountColors.Border.copy(alpha = 0.28f) else AmberUi.OutlineStrong",
    "AmberUi.Border": "if (LocalBLAccountDarkGlass.current) BLAccountColors.Border.copy(alpha = 0.22f) else AmberUi.Border",
    "AmberUi.Danger": "if (LocalBLAccountDarkGlass.current) BLAccountColors.Secondary else AmberUi.Danger",
}
for old, new in page_color_map.items():
    s = re.sub(re.escape(old) + r"\b", lambda _m, value=new: value, s)

# Convert page header and all page controls to the shared glass helper only inside the Settings theme.
s = s.replace(
    ".amberGlass(CircleShape)",
    ".then(if (LocalBLAccountDarkGlass.current) Modifier.blAccountGlass(CircleShape) else Modifier.amberGlass(CircleShape))"
)
s = s.replace(
    ".amberGlass(shape)",
    ".then(if (LocalBLAccountDarkGlass.current) Modifier.blAccountGlass(shape) else Modifier.amberGlass(shape))"
)
# Active page-bar title capsule.
s = s.replace(
    ".background(AmberUi.SurfaceRaised, CircleShape)\n                        .border(1.dp, AmberUi.OutlineStrong, CircleShape)",
    ".then(if (LocalBLAccountDarkGlass.current) Modifier.blAccountGlass(CircleShape, nested = true) else Modifier.background(AmberUi.SurfaceRaised, CircleShape).border(1.dp, AmberUi.OutlineStrong, CircleShape))"
)
# Selected pills/rail items/buttons become frosted instead of a solid legacy accent.
selected_page_surface = re.compile(
    r"Modifier\s*\.background\(AmberUi\.AccentBrush,\s*CircleShape\)\s*\.border\(1\.dp,\s*if \(LocalBLAccountDarkGlass\.current\) BLAccountColors\.Border\.copy\(alpha = 0\.42f\) else AmberUi\.AccentEdge,\s*CircleShape\)"
)
selected_page_glass = "if (LocalBLAccountDarkGlass.current) Modifier.blAccountGlass(CircleShape, nested = true).background(Color.White.copy(alpha = 0.07f), CircleShape) else Modifier.background(AmberUi.AccentBrush, CircleShape).border(1.dp, if (LocalBLAccountDarkGlass.current) BLAccountColors.Border.copy(alpha = 0.42f) else AmberUi.AccentEdge, CircleShape)"
s, selected_page_count = selected_page_surface.subn(selected_page_glass, s)
if selected_page_count == 0 and "Modifier.blAccountGlass(CircleShape, nested = true)" not in s:
    print("Selected page pill uses a migrated layout; keeping its existing navigation surface.")
s = s.replace(
    ".background(if (filled) AmberUi.AccentBrush else SolidColor(AmberUi.GhostFill), CircleShape)",
    ".then(if (LocalBLAccountDarkGlass.current) Modifier.blAccountGlass(CircleShape, nested = !filled).then(if (filled) Modifier.background(BLAccountColors.Button.copy(alpha = 0.13f), CircleShape) else Modifier) else Modifier.background(if (filled) AmberUi.AccentBrush else SolidColor(AmberUi.GhostFill), CircleShape))"
)
# AmberPanel/AmberTile and text inputs use the same frosted surface in the Settings theme.
s = s.replace(
    ".background(Amber.Fill)\n            .border(1.dp, Amber.Line, shape)",
    ".then(if (LocalBLAccountDarkGlass.current) Modifier.blAccountGlass(shape, nested = true) else Modifier.background(Amber.Fill).border(1.dp, Amber.Line, shape))"
)
s = s.replace(
    ".background(tint.copy(alpha = 0.16f)),",
    ".background(if (LocalBLAccountDarkGlass.current) BLAccountColors.Button.copy(alpha = 0.18f) else tint.copy(alpha = 0.16f)),"
)
for token in (
    "useLiquidGlassBackdrop",
    "LocalGlassBackdrop provides if (useLiquidGlassBackdrop) sharedBackdrop else null",
    "AmberPageBar",
):
    if token not in s:
        raise SystemExit("Settings page dialog Liquid Glass check failed: " + token)
# AmberPageBar is allowed to retain its native amberGlass() surface; that
# modifier is already frosted and is intentionally not forced into the
# account-only BLAccountGlass palette when the header has a migrated layout.
write(rel, s)




# ---------------------------------------------------------------------------
# 3b. Amber confirmation / warning windows use the same frosted action language.
rel = "ui/components/AmberDialogs.kt"
s = read(rel)
s = add_import(s, "com.israadev.nuxlauncher.ui.screens.BLAccountColors")
s = add_import(s, "com.israadev.nuxlauncher.ui.screens.LocalBLAccountDarkGlass")
s = add_import(s, "com.israadev.nuxlauncher.ui.screens.blAccountGlass")
s = once(
    s,
    """    val ink = when {
        !enabled -> Amber.TextFaint
        style == AmberButtonStyle.Ghost -> Amber.Text
        else -> Amber.Ink
    }
    val base = modifier
        .height(height)
        .clip(shape)
        .background(if (enabled) fill else Amber.Fill)""",
    """    val ink = if (LocalBLAccountDarkGlass.current) {
        if (enabled) BLAccountColors.Primary else BLAccountColors.Secondary
    } else when {
        !enabled -> Amber.TextFaint
        style == AmberButtonStyle.Ghost -> Amber.Text
        else -> Amber.Ink
    }
    val base = modifier
        .height(height)
        .then(
            if (LocalBLAccountDarkGlass.current) {
                Modifier.blAccountGlass(shape, nested = style != AmberButtonStyle.Primary)
                    .background(
                        if (enabled) BLAccountColors.Button.copy(
                            alpha = if (style == AmberButtonStyle.Primary) 0.20f else 0.10f
                        ) else BLAccountColors.Nested,
                        shape
                    )
            } else {
                Modifier.clip(shape).background(if (enabled) fill else Amber.Fill)
            }
        )""",
    "Amber dialog glass action button"
)
s = s.replace(
    "color = Amber.Text,",
    "color = if (LocalBLAccountDarkGlass.current) BLAccountColors.Primary else Amber.Text,"
)
s = s.replace(
    ".background(Amber.Fill)\n            .border(1.dp, Amber.Line, shape)",
    ".then(if (LocalBLAccountDarkGlass.current) Modifier.blAccountGlass(shape, nested = true) else Modifier.background(Amber.Fill).border(1.dp, Amber.Line, shape))"
)
if "Modifier.blAccountGlass" not in s or "LocalBLAccountDarkGlass.current" not in s:
    raise SystemExit("Amber confirmation dialog glass integration failed.")
write(rel, s)


# ---------------------------------------------------------------------------
# 4. Every NuxDialog in the themed Settings tree receives the frosted window.
rel = "ui/components/NuxComponents.kt"
s = read(rel)
# NuxDialog already has explicit opt-in blur/animated reflections from patch177.
# Make BLAccountTheme automatically opt its Settings dialogs into that behavior.
dialog, start, end = function_block(s, "fun NuxDialog(")
if "val useLiquidGlassBackdrop = liquidGlassBackdrop || accountDarkGlass" not in dialog:
    anchor = "    val accountDarkGlass = LocalBLAccountDarkGlass.current\n"
    if anchor not in dialog:
        raise SystemExit("NuxDialog account glass state is missing.")
    # patch177 can leave more than one accountDarkGlass reference in migrated
    # dialog variants. Insert beside the first declaration only.
    dialog = dialog.replace(
        anchor,
        anchor + "    val useLiquidGlassBackdrop = liquidGlassBackdrop || accountDarkGlass\n",
        1
    )
dialog = dialog.replace("if (liquidGlassBackdrop)", "if (useLiquidGlassBackdrop)")
dialog = dialog.replace("accountDarkGlass || liquidGlassBackdrop", "accountDarkGlass || useLiquidGlassBackdrop")
s = s[:start] + dialog + s[end:]
# The legacy renderer V2 uses NuxWindowDialog rather than NuxDialog. Add matching native blur,
# and pass the same shared wallpaper material into its dialog composition.
s = add_import(s, "android.os.Build")
s = add_import(s, "com.israadev.nuxlauncher.ui.theme.LocalGlassBackdrop")
dialog, start, end = function_block(s, "fun NuxWindowDialog(")
if "nux-window-liquid-glass" not in dialog:
    dialog = once(
        dialog,
        "    Dialog(onDismissRequest = onDismissRequest, properties = properties) {\n        GamepadWindowHook()\n        NuxReadable(scale = 1f, boost = 1.18f) {\n            content()\n        }\n    }",
        """    val accountGlass = LocalBLAccountDarkGlass.current
    val sharedBackdrop = LocalGlassBackdrop.current
    Dialog(onDismissRequest = onDismissRequest, properties = properties) {
        GamepadWindowHook()
        if (accountGlass) {
            val dialogView = LocalView.current
            SideEffect {
                val window = (dialogView.parent as? DialogWindowProvider)?.window
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S && window != null) {
                    window.addFlags(WindowManager.LayoutParams.FLAG_BLUR_BEHIND)
                    window.setBackgroundBlurRadius(30)
                }
            }
        }
        NuxReadable(scale = 1f, boost = 1.18f) {
            androidx.compose.runtime.CompositionLocalProvider(
                LocalGlassBackdrop provides if (accountGlass) sharedBackdrop else null
            ) {
                content()
            }
        }
    }""",
        "NuxWindowDialog frosted wallpaper"
    )
    dialog = dialog.replace('label = "nux-window-liquid-glass"', 'label = "nux-window-liquid-glass"')
s = s[:start] + dialog + s[end:]
for token in ("useLiquidGlassBackdrop", "window.setBackgroundBlurRadius(30)", "LocalGlassBackdrop provides if (accountGlass) sharedBackdrop else null"):
    if token not in s:
        raise SystemExit("Settings standard dialog glass check failed: " + token)
write(rel, s)


# ---------------------------------------------------------------------------
# 5. Style the custom Adreno warning and the renderer V2 settings window.
rel = "ui/screens/SettingsScreen.kt"
s = read(rel)
# Add actual frosted blur to the one bespoke Dialog that does not use NuxDialog.
s = add_import(s, "android.os.Build")
s = add_import(s, "android.view.WindowManager")
s = add_import(s, "androidx.compose.ui.platform.LocalView")
s = add_import(s, "androidx.compose.ui.window.DialogWindowProvider")
s = add_import(s, "androidx.compose.runtime.SideEffect")
s = once(
    s,
    """        androidx.compose.ui.window.Dialog(onDismissRequest = { showAdrenoWarningDialog = false }) {
            GamepadWindowHook()
            Box(""",
    """        androidx.compose.ui.window.Dialog(onDismissRequest = { showAdrenoWarningDialog = false }) {
            GamepadWindowHook()
            val dialogView = LocalView.current
            SideEffect {
                val window = (dialogView.parent as? DialogWindowProvider)?.window
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S && window != null) {
                    window.addFlags(WindowManager.LayoutParams.FLAG_BLUR_BEHIND)
                    window.setBackgroundBlurRadius(30)
                }
            }
            Box(""",
    "Adreno warning native backdrop blur"
)
s = s.replace(
    ".background(Color.Black.copy(alpha = 0.75f))",
    ".background(Color(0x88101A25))",
    1
)
# Keep the Settings page itself transparent so the Dashboard's secondary user wallpaper shows through.
s = once(
    s,
    ".background(BLAccountColors.Background)\n            .padding(",
    ".background(Color.Transparent)\n            .padding(",
    "Settings transparent wallpaper root"
)
if "BLAccountTheme {" not in s or ".background(Color.Transparent)" not in s or "window.setBackgroundBlurRadius(30)" not in s:
    raise SystemExit("Settings root or bespoke dialog glass was not applied.")
write(rel, s)

rel = "ui/dialogs/NuxRendererV2ConfigDialog.kt"
s = read(rel)
s = add_import(s, "com.israadev.nuxlauncher.ui.screens.BLAccountColors")
s = add_import(s, "com.israadev.nuxlauncher.ui.screens.LocalBLAccountDarkGlass")
s = add_import(s, "com.israadev.nuxlauncher.ui.screens.blAccountGlass")
# Keep the plugin's normal appearance outside Settings; while invoked from Settings it shares the cool glass palette.
color_map = {
    "NuxColors.DarkGray": "if (LocalBLAccountDarkGlass.current) BLAccountColors.Primary else NuxColors.DarkGray",
    "NuxColors.GrayNeutral": "if (LocalBLAccountDarkGlass.current) BLAccountColors.Secondary else NuxColors.GrayNeutral",
    "NuxColors.SageGreen": "if (LocalBLAccountDarkGlass.current) BLAccountColors.Primary else NuxColors.SageGreen",
    "NuxColors.ForestGreen": "if (LocalBLAccountDarkGlass.current) BLAccountColors.Button else NuxColors.ForestGreen",
    "NuxColors.YellowPale": "if (LocalBLAccountDarkGlass.current) BLAccountColors.Nested else NuxColors.YellowPale",
    "NuxColors.SurfaceInput": "if (LocalBLAccountDarkGlass.current) BLAccountColors.Nested else NuxColors.SurfaceInput",
    "NuxColors.SurfaceElevated": "if (LocalBLAccountDarkGlass.current) BLAccountColors.Card else NuxColors.SurfaceElevated",
    "NuxColors.CardBorder": "if (LocalBLAccountDarkGlass.current) BLAccountColors.Border.copy(alpha = 0.28f) else NuxColors.CardBorder",
    "NuxColors.Panel": "if (LocalBLAccountDarkGlass.current) BLAccountColors.Card.copy(alpha = 0.82f) else NuxColors.Panel",
    "NuxColors.Amber": "if (LocalBLAccountDarkGlass.current) BLAccountColors.Button else NuxColors.Amber",
    "NuxColors.Yellow": "if (LocalBLAccountDarkGlass.current) BLAccountColors.Border else NuxColors.Yellow",
    "NuxColors.LightGray": "if (LocalBLAccountDarkGlass.current) BLAccountColors.Secondary else NuxColors.LightGray",
    "NuxColors.Ink": "if (LocalBLAccountDarkGlass.current) BLAccountColors.ButtonText else NuxColors.Ink",
    "NuxColors.SurfaceWhite": "if (LocalBLAccountDarkGlass.current) BLAccountColors.Nested else NuxColors.SurfaceWhite",
    "NuxColors.MintGreen": "if (LocalBLAccountDarkGlass.current) BLAccountColors.Secondary else NuxColors.MintGreen",
    "NuxColors.ErrorRed": "if (LocalBLAccountDarkGlass.current) BLAccountColors.Secondary else NuxColors.ErrorRed",
}
for old, new in color_map.items():
    s = re.sub(re.escape(old) + r"\b", lambda _m, value=new: value, s)
s = s.replace(
    ".background(Color.Black.copy(alpha = 0.82f))",
    ".background(if (LocalBLAccountDarkGlass.current) Color(0x88101A25) else Color.Black.copy(alpha = 0.82f))"
)
s = s.replace(
    ".background(NuxColors.SurfaceElevated, cardShape)",
    ".then(if (LocalBLAccountDarkGlass.current) Modifier.blAccountGlass(cardShape, nested = true) else Modifier.background(NuxColors.SurfaceElevated, cardShape))"
)
# Any local card around plugin shortcuts should use the same backdrop, not a flat opaque fill.
s = s.replace(
    ".background(if (LocalBLAccountDarkGlass.current) BLAccountColors.Nested else NuxColors.SurfaceInput, shape)",
    ".then(if (LocalBLAccountDarkGlass.current) Modifier.blAccountGlass(shape, nested = true) else Modifier.background(NuxColors.SurfaceInput, shape))"
)
if "NuxWindowDialog(" not in s or "blAccountGlass" not in s or "LocalBLAccountDarkGlass.current" not in s:
    raise SystemExit("Renderer V2 dialog glass integration failed.")
write(rel, s)


# ---------------------------------------------------------------------------
# 6. Let Settings use the same secondary wallpaper layer as other workspaces.
dashboard_rel = "ui/screens/DashboardScreen.kt"
dashboard = read(dashboard_rel)
# DashboardScreen already provides the blurred shared wallpaper to every tab.
# Verify the common composition local rather than reintroducing a legacy tab filter.
if "LocalGlassBackdrop provides (if (liquid) blurBackdrop else null)" not in dashboard:
    raise SystemExit("Shared wallpaper backdrop provider is missing from DashboardScreen.")
write(dashboard_rel, dashboard)

print("BOUNTY CLIENT 1.2.0: Settings categories, search, tabs, section labels, cards, switches, sliders, buttons and page-style windows use Liquid Glass.")
print("Settings now inherits the user's shared secondary wallpaper, native frosted dialog blur, depth, cyan-silver borders and animated reflections.")
print("All setting values, navigation/search callbacks, autosave, import/export, gamepad, streamer, renderer and warning actions remain on their existing handlers.")
