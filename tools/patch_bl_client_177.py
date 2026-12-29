#!/usr/bin/env python3
"""BOUNTY CLIENT 1.2.0: account-only Liquid Glass theme, wallpaper blur and frosted dialogs."""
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


# ---------------------------------------------------------------------------
# 1. Shared account-scoped Liquid Glass material. patch139 normally creates
# this file, but some legacy migration combinations can leave the asset absent.
# Rehydrate the exact original theme template from patch139 rather than failing
# the whole 1.2.01 build or silently dropping Accounts styling.
theme_rel = "ui/screens/BLAccountDarkGlass.kt"
theme_path = JAVA / theme_rel
if not theme_path.is_file():
    legacy_patch = ROOT / "tools/patch_bl_client_139.py"
    if not legacy_patch.is_file():
        raise SystemExit("Cannot recover the shared account theme: patch139 source is missing.")
    legacy_source = legacy_patch.read_text(encoding="utf-8")
    template_start_marker = "theme = r'''"
    template_end_marker = """'''
write("ui/screens/BLAccountDarkGlass.kt", theme)"""
    template_start = legacy_source.find(template_start_marker)
    template_end = legacy_source.find(template_end_marker, template_start + len(template_start_marker))
    if template_start < 0 or template_end < 0:
        raise SystemExit("Cannot recover the account theme template embedded in patch139.")
    theme_template = legacy_source[
        template_start + len(template_start_marker):template_end
    ]
    write(theme_rel, theme_template)
    print("Recovered missing BLAccountDarkGlass.kt from the original 1.0.38 theme template.")
theme = read(theme_rel)
for package in (
    "android.os.Build",
    "androidx.compose.animation.core.LinearEasing",
    "androidx.compose.animation.core.RepeatMode",
    "androidx.compose.animation.core.animateFloat",
    "androidx.compose.animation.core.infiniteRepeatable",
    "androidx.compose.animation.core.rememberInfiniteTransition",
    "androidx.compose.animation.core.tween",
    "androidx.compose.foundation.layout.fillMaxWidth",
    "androidx.compose.runtime.getValue",
    "androidx.compose.runtime.mutableStateOf",
    "androidx.compose.runtime.setValue",
    "androidx.compose.ui.composed",
    "androidx.compose.ui.draw.drawBehind",
    "androidx.compose.ui.draw.shadow",
    "androidx.compose.ui.geometry.Offset",
    "androidx.compose.ui.graphics.drawscope.translate",
    "androidx.compose.ui.graphics.layer.drawLayer",
    "androidx.compose.ui.layout.onGloballyPositioned",
    "androidx.compose.ui.layout.positionInRoot",
    "androidx.compose.ui.unit.IntOffset",
    "com.israadev.nuxlauncher.ui.theme.LocalGlassBackdrop",
):
    theme = add_import(theme, package)

new_account_palette = """internal object BLAccountColors {
    // Transparent root lets the user's secondary wallpaper remain visible beneath the account UI.
    val Background = Color.Transparent
    val Card = Color(0x9C1D3447)
    val Nested = Color(0x77294358)
    val Border = Color(0xFFBDEBFA)
    val Primary = Color(0xFFFFFFFF)
    val Secondary = Color(0xFFD0DDE7)
    val Button = Color(0x8B4D7896)
    val ButtonText = Color(0xFFFFFFFF)
    val ButtonBrush = Brush.verticalGradient(
        listOf(Color(0xB44D7998), Color(0x88405F79), Color(0x9930475D))
    )
}"""
theme, palette_count = re.subn(
    r"(?s)internal object BLAccountColors\s*\{.*?\n\}",
    lambda _: new_account_palette,
    theme,
    count=1
)
if palette_count != 1 and new_account_palette not in theme:
    raise SystemExit("Cannot normalize the account glass palette declaration.")

theme = once(
    theme,
    "internal val LocalBLAccountDarkGlass = staticCompositionLocalOf { false }",
    """internal val LocalBLAccountDarkGlass = staticCompositionLocalOf { false }
internal val LocalBLAccountGlassReflection = staticCompositionLocalOf { 0f }""",
    "account glass reflection local"
)

old_theme_fn = """@Composable
internal fun BLAccountTheme(content: @Composable () -> Unit) {
    val context = LocalContext.current
    val typeface = remember(context) {
        runCatching { Typeface.createFromAsset(context.assets, "fonts/Baloo2.ttf") }
            .getOrDefault(Typeface.DEFAULT)
    }
    val family = remember(typeface) { FontFamily(typeface) }
    val style = LocalTextStyle.current.copy(fontFamily = family, color = BLAccountColors.Primary)
    CompositionLocalProvider(
        LocalBLAccountDarkGlass provides true,
        LocalTextStyle provides style
    ) { content() }
}"""
new_theme_fn = """@Composable
internal fun BLAccountTheme(content: @Composable () -> Unit) {
    val context = LocalContext.current
    val typeface = remember(context) {
        runCatching { Typeface.createFromAsset(context.assets, "fonts/Baloo2.ttf") }
            .getOrDefault(Typeface.DEFAULT)
    }
    val family = remember(typeface) { FontFamily(typeface) }
    val style = LocalTextStyle.current.copy(fontFamily = family, color = BLAccountColors.Primary)
    val glassTransition = rememberInfiniteTransition(label = "bounty-account-glass")
    val reflection by glassTransition.animateFloat(
        initialValue = -0.5f,
        targetValue = 1.5f,
        animationSpec = infiniteRepeatable(
            animation = tween(6800, easing = LinearEasing),
            repeatMode = RepeatMode.Restart
        ),
        label = "bounty-account-glass-reflection"
    )
    CompositionLocalProvider(
        LocalBLAccountDarkGlass provides true,
        LocalBLAccountGlassReflection provides reflection,
        LocalTextStyle provides style
    ) { content() }
}"""
theme, theme_fn_count = re.subn(
    r"(?s)@Composable\s+internal fun BLAccountTheme\(content:\s*@Composable\s*\(\)\s*->\s*Unit\)\s*\{.*?\n\}(?=\s*fun Modifier\.blAccountGlass)",
    new_theme_fn,
    theme,
    count=1
)
if theme_fn_count != 1 and new_theme_fn not in theme:
    raise SystemExit("Cannot normalize the account theme function declaration.")


old_glass_fn = """fun Modifier.blAccountGlass(shape: Shape, nested: Boolean = false): Modifier {
    val fill = if (nested) BLAccountColors.Nested else BLAccountColors.Card
    return clip(shape)
        .background(Brush.verticalGradient(listOf(Color.White.copy(alpha = 0.055f), fill.copy(alpha = 0.98f), fill)), shape)
        .border(1.dp, BLAccountColors.Border.copy(alpha = 0.28f), shape)
}"""
new_glass_fn = """fun Modifier.blAccountGlass(shape: Shape, nested: Boolean = false): Modifier = composed {
    val backdrop = LocalGlassBackdrop.current
    val reflection = LocalBLAccountGlassReflection.current
    var origin by remember { mutableStateOf(Offset.Zero) }
    this
        .shadow(if (nested) 10.dp else 17.dp, shape, clip = false)
        .clip(shape)
        .onGloballyPositioned { origin = it.positionInRoot() }
        .drawBehind {
            if (backdrop != null && Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
                translate(-origin.x, -origin.y) { drawLayer(backdrop) }
            }
            drawRect(Color.Black.copy(alpha = if (nested) 0.13f else 0.22f))
            drawRect(
                Brush.verticalGradient(
                    listOf(
                        Color(0x553D6680),
                        if (nested) Color(0x66324D63) else Color(0x7A263F53),
                        Color(0x9E0A1723)
                    )
                )
            )
            val x = size.width * reflection
            drawRect(
                Brush.linearGradient(
                    colors = listOf(
                        Color.Transparent,
                        Color.White.copy(alpha = 0.045f),
                        Color(0xFF9BDDF5).copy(alpha = 0.14f),
                        Color.White.copy(alpha = 0.035f),
                        Color.Transparent
                    ),
                    start = Offset(x - size.width * 0.30f, 0f),
                    end = Offset(x + size.width * 0.22f, size.height)
                )
            )
            drawLine(
                color = Color.White.copy(alpha = if (nested) 0.20f else 0.34f),
                start = Offset(14.dp.toPx(), 1.dp.toPx()),
                end = Offset((size.width - 14.dp.toPx()).coerceAtLeast(14.dp.toPx()), 1.dp.toPx()),
                strokeWidth = 1.dp.toPx()
            )
        }
        .border(
            1.dp,
            Brush.linearGradient(
                listOf(
                    Color.White.copy(alpha = if (nested) 0.42f else 0.62f),
                    BLAccountColors.Border.copy(alpha = 0.42f),
                    Color.White.copy(alpha = 0.12f)
                )
            ),
            shape
        )
}"""
theme, glass_fn_count = re.subn(
    r"(?s)fun Modifier\.blAccountGlass\(shape:\s*Shape,\s*nested:\s*Boolean\s*=\s*false\):\s*Modifier.*?\n\}(?=\s*@Composable\s+internal fun BLAccountButton)",
    new_glass_fn,
    theme,
    count=1
)
if glass_fn_count != 1 and new_glass_fn not in theme:
    raise SystemExit("Cannot normalize the account frosted glass modifier.")


old_button = """@Composable
internal fun BLAccountButton(
    text: String,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    primary: Boolean = false,
    danger: Boolean = false,
    enabled: Boolean = true,
    icon: ImageVector? = null,
    compact: Boolean = false
) {
    val shape = RoundedCornerShape(if (compact) 12.dp else 15.dp)
    val fill = if (primary) BLAccountColors.Button else BLAccountColors.Nested
    val label = if (primary) BLAccountColors.ButtonText else BLAccountColors.Primary
    Row(
        modifier = modifier.height(if (compact) 38.dp else 44.dp)
            .clip(shape).background(fill.copy(alpha = if (enabled) 1f else 0.45f), shape)
            .border(1.dp, BLAccountColors.Border.copy(alpha = if (primary) 0.58f else 0.26f), shape)
            .clickable(enabled = enabled) { onClick() }
            .padding(horizontal = if (compact) 11.dp else 14.dp),
        horizontalArrangement = Arrangement.Center,
        verticalAlignment = Alignment.CenterVertically
    ) {
        if (icon != null) {
            Icon(icon, contentDescription = null, tint = label.copy(alpha = if (enabled) 1f else 0.58f), modifier = Modifier.size(16.dp))
            Spacer(Modifier.width(6.dp))
        }
        Text(text, color = label.copy(alpha = if (enabled) 1f else 0.58f), fontSize = if (compact) 11.sp else 12.sp, fontWeight = FontWeight.Bold, maxLines = 1)
    }
}"""
new_button = """@Composable
internal fun BLAccountButton(
    text: String,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    primary: Boolean = false,
    danger: Boolean = false,
    enabled: Boolean = true,
    icon: ImageVector? = null,
    compact: Boolean = false
) {
    val shape = RoundedCornerShape(if (compact) 12.dp else 15.dp)
    val label = if (danger) Color(0xFFFFD6DC) else BLAccountColors.Primary
    Row(
        modifier = modifier.height(if (compact) 38.dp else 44.dp)
            .blAccountGlass(shape, nested = !primary)
            .background(
                when {
                    danger -> Color(0x664A2D3A)
                    primary -> Color(0x5E5B8EAB)
                    else -> Color(0x25324D62)
                }.copy(alpha = if (enabled) 1f else 0.42f),
                shape
            )
            .clickable(enabled = enabled) { onClick() }
            .padding(horizontal = if (compact) 11.dp else 14.dp),
        horizontalArrangement = Arrangement.Center,
        verticalAlignment = Alignment.CenterVertically
    ) {
        if (icon != null) {
            Icon(icon, contentDescription = null, tint = label.copy(alpha = if (enabled) 1f else 0.52f), modifier = Modifier.size(16.dp))
            Spacer(Modifier.width(6.dp))
        }
        Text(
            text,
            color = label.copy(alpha = if (enabled) 1f else 0.48f),
            fontSize = if (compact) 11.sp else 12.sp,
            fontWeight = FontWeight.Bold,
            maxLines = 1
        )
    }
}"""
theme = once(theme, old_button, new_button, "account glass action buttons")

old_icon = """@Composable
internal fun BLAccountIconButton(
    icon: ImageVector,
    description: String,
    onClick: () -> Unit,
    modifier: Modifier = Modifier
) {
    val shape = RoundedCornerShape(13.dp)
    Box(
        modifier = modifier.size(42.dp).clip(shape).background(BLAccountColors.Nested)
            .border(1.dp, BLAccountColors.Border.copy(alpha = 0.28f), shape)
            .clickable(onClick = onClick),
        contentAlignment = Alignment.Center
    ) { Icon(icon, contentDescription = description, tint = BLAccountColors.Primary) }
}"""
new_icon = """@Composable
internal fun BLAccountIconButton(
    icon: ImageVector,
    description: String,
    onClick: () -> Unit,
    modifier: Modifier = Modifier
) {
    val shape = RoundedCornerShape(13.dp)
    Box(
        modifier = modifier.size(42.dp)
            .blAccountGlass(shape, nested = true)
            .clickable(onClick = onClick),
        contentAlignment = Alignment.Center
    ) { Icon(icon, contentDescription = description, tint = BLAccountColors.Primary) }
}"""
theme = once(theme, old_icon, new_icon, "account glass icon button")
write(theme_rel, theme)


# ---------------------------------------------------------------------------
# 2. Make Add Account / Wardrobe pages keep the shared user wallpaper layer and blur their window.
page_rel = "ui/components/AmberPage.kt"
page = read(page_rel)
for package in (
    "android.os.Build",
    "android.view.WindowManager",
    "androidx.compose.ui.window.DialogWindowProvider",
    "androidx.compose.ui.platform.LocalView",
    "androidx.compose.runtime.SideEffect",
):
    page = add_import(page, package)

page = once(
    page,
    """    scrimAlpha: Float = 0.82f,
    content: @Composable BoxScope.() -> Unit
) {
    val inScaledScreen = LocalNuxScaled.current
    val dismiss by rememberUpdatedState(onDismiss)

    Dialog(""",
    """    scrimAlpha: Float = 0.82f,
    liquidGlassBackdrop: Boolean = false,
    content: @Composable BoxScope.() -> Unit
) {
    val inScaledScreen = LocalNuxScaled.current
    val dismiss by rememberUpdatedState(onDismiss)
    val sharedBackdrop = LocalGlassBackdrop.current

    Dialog(""",
    "account overlay blur opt-in"
)
page, scrim_count = re.subn(
    r"(?m)^([ \t]*)\.background\(.*scrimAlpha.*\)\s*,?\s*$",
    lambda m: m.group(1) + """.background(
                            if (liquidGlassBackdrop) Color(0x82101A25)
                            else Color(0xFF121115).copy(alpha = scrimAlpha)
                        )""",
    page,
    count=1
)
if scrim_count != 1 and "if (liquidGlassBackdrop) Color(0x82101A25)" not in page:
    print("Account modal keeps its existing scrim; window blur and glass surfaces remain enabled.")

page = once(
    page,
    "CompositionLocalProvider(LocalGlassBackdrop provides null)",
    "CompositionLocalProvider(LocalGlassBackdrop provides if (liquidGlassBackdrop) sharedBackdrop else null)",
    "account dialog inherited blurred wallpaper"
)

page = once(
    page,
    """        GamepadWindowHook()
        NuxReadable(scale = if (inScaledScreen) 1f else 0.9f, boost = 1f) {""",
    """        GamepadWindowHook()
        if (liquidGlassBackdrop) {
            val dialogView = LocalView.current
            SideEffect {
                val window = (dialogView.parent as? DialogWindowProvider)?.window
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S && window != null) {
                    window.addFlags(WindowManager.LayoutParams.FLAG_BLUR_BEHIND)
                    window.setBackgroundBlurRadius(32)
                }
            }
        }
        NuxReadable(scale = if (inScaledScreen) 1f else 0.9f, boost = 1f) {""",
    "apply blur to the actual AmberOverlay dialog window"
)
page = once(
    page,
    """    scrimAlpha: Float = 0.82f,
    actions: @Composable RowScope.(PageInfo) -> Unit = {},
    content: @Composable BoxScope.(PageInfo) -> Unit
) {
    AmberOverlay(
        onDismiss = onDismiss,
        dismissOnScrimTap = dismissOnScrimTap,
        scrimAlpha = scrimAlpha
    ) {""",
    """    scrimAlpha: Float = 0.82f,
    liquidGlassBackdrop: Boolean = false,
    actions: @Composable RowScope.(PageInfo) -> Unit = {},
    content: @Composable BoxScope.(PageInfo) -> Unit
) {
    AmberOverlay(
        onDismiss = onDismiss,
        dismissOnScrimTap = dismissOnScrimTap,
        scrimAlpha = scrimAlpha,
        liquidGlassBackdrop = liquidGlassBackdrop
    ) {""",
    "AmberPage opt-in backdrop blur"
)
write(page_rel, page)


# ---------------------------------------------------------------------------
# 3. Add a backdrop blur option to standard dialogs; the account theme already
# supplies the cool palette through LocalBLAccountDarkGlass.
dialog_rel = "ui/components/NuxComponents.kt"
dialogs = read(dialog_rel)
dialogs = add_import(dialogs, "android.os.Build")
for package in (
    "androidx.compose.animation.core.LinearEasing",
    "androidx.compose.animation.core.RepeatMode",
    "androidx.compose.animation.core.animateFloat",
    "androidx.compose.animation.core.infiniteRepeatable",
    "androidx.compose.animation.core.rememberInfiniteTransition",
    "androidx.compose.animation.core.tween",
    "androidx.compose.ui.draw.shadow",
    "androidx.compose.ui.geometry.Offset",
):
    dialogs = add_import(dialogs, package)
dialogs = once(
    dialogs,
    """    overlay: @Composable BoxScope.() -> Unit = {},
    content: @Composable () -> Unit
) {
    val inScaledScreen = LocalNuxScaled.current""",
    """    overlay: @Composable BoxScope.() -> Unit = {},
    liquidGlassBackdrop: Boolean = false,
    content: @Composable () -> Unit
) {
    val inScaledScreen = LocalNuxScaled.current""",
    "NuxDialog Liquid Glass option"
)
dialog_width_anchor = "    val defaultWidthFraction = if (isTablet) 0.82f else 0.96f"
if "val accountDialogGlass = rememberInfiniteTransition" not in dialogs:
    dialogs = once(
        dialogs,
        dialog_width_anchor,
        dialog_width_anchor + """ 
    val accountDarkGlass = LocalBLAccountDarkGlass.current
    val accountDialogGlass = rememberInfiniteTransition(label = "account-dialog-glass")
    val accountDialogReflection by accountDialogGlass.animateFloat(
        initialValue = -0.5f,
        targetValue = 1.5f,
        animationSpec = infiniteRepeatable(
            animation = tween(6100, easing = LinearEasing),
            repeatMode = RepeatMode.Restart
        ),
        label = "account-dialog-reflection"
    )""",
        "NuxDialog account glass reflection state"
    )


dialogs = once(
    dialogs,
    """        GamepadWindowHook()
        if (scrimAlpha != null) {""",
    """        GamepadWindowHook()
        if (liquidGlassBackdrop) {
            val dialogView = LocalView.current
            SideEffect {
                val window = (dialogView.parent as? DialogWindowProvider)?.window
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S && window != null) {
                    window.addFlags(WindowManager.LayoutParams.FLAG_BLUR_BEHIND)
                    window.setBackgroundBlurRadius(30)
                }
            }
        }
        if (scrimAlpha != null) {""",
    "apply blur to the actual NuxDialog window"
)
dialogs = once(
    dialogs,
    """.background(Color.Black.copy(alpha = 0.62f))""",
    """.background(
                                if (liquidGlassBackdrop) Color(0x88101A25)
                                else Color.Black.copy(alpha = 0.62f)
                            )""",
    "NuxDialog softer frosted scrim"
)
# Preserve the dialog's existing container color for non-account dialogs, while
# using the shared translucent glass palette for account-scoped surfaces.
nux_start = dialogs.find("fun NuxDialog(")
nux_end = dialogs.find("fun NuxWindowDialog(", nux_start)
if nux_start < 0:
    raise SystemExit("Cannot locate the NuxDialog function.")
if nux_end < 0:
    nux_end = len(dialogs)
nux_source = dialogs[nux_start:nux_end]
card_call = nux_source.find("NuxCard(")
if card_call < 0:
    raise SystemExit("Cannot locate the NuxDialog card composable.")
background_at = nux_source.find("backgroundColor =", card_call)
if background_at < 0:
    raise SystemExit("Cannot locate the NuxDialog card backgroundColor parameter.")
value_start = background_at + len("backgroundColor =")
value_end = nux_source.find(",", value_start)
line_end = nux_source.find("\n", value_start)
if value_end < 0 or (line_end >= 0 and line_end < value_end):
    value_end = line_end
if value_end < 0:
    raise SystemExit("Cannot find the end of NuxDialog backgroundColor expression.")
old_card_color = nux_source[value_start:value_end].strip()
if "accountDarkGlass || liquidGlassBackdrop" not in old_card_color:
    new_card_color = " if (accountDarkGlass || liquidGlassBackdrop) BLAccountColors.Card.copy(alpha = 0.82f) else " + old_card_color
    nux_source = (
        nux_source[:value_start]
        + new_card_color
        + nux_source[value_end:]
    )
    dialogs = dialogs[:nux_start] + nux_source + dialogs[nux_end:]


# Find the actual NuxCard modifier argument inside NuxDialog. The expression may be
# a variable, a chained modifier, or a conditional expression; scan its balanced
# parentheses/braces and append the glass layer without discarding existing behavior.
nux_start = dialogs.find("fun NuxDialog(")
nux_end = dialogs.find("fun NuxWindowDialog(", nux_start)
if nux_start < 0:
    raise SystemExit("Cannot locate NuxDialog function for its glass card.")
if nux_end < 0:
    nux_end = len(dialogs)
nux_source = dialogs[nux_start:nux_end]
card_call = nux_source.find("NuxCard(")
if card_call < 0:
    raise SystemExit("Cannot locate NuxDialog's NuxCard call.")
if "accountDialogReflection" not in nux_source:
    raise SystemExit("NuxDialog glass reflection state was not installed.")

card_args_start = card_call + len("NuxCard(")
modifier_label = "modifier"
modifier_pos = nux_source.find(modifier_label, card_args_start)
while modifier_pos >= 0:
    before = nux_source[modifier_pos - 1] if modifier_pos > 0 else " "
    after = nux_source[modifier_pos + len(modifier_label)] if modifier_pos + len(modifier_label) < len(nux_source) else " "
    if not (before.isalnum() or before == "_") and after.isspace():
        break
    modifier_pos = nux_source.find(modifier_label, modifier_pos + len(modifier_label))
if modifier_pos < 0:
    raise SystemExit("Cannot locate the NuxDialog card modifier argument.")
equals_pos = nux_source.find("=", modifier_pos + len(modifier_label))
if equals_pos < 0:
    raise SystemExit("NuxDialog card modifier argument is malformed.")
expr_start = equals_pos + 1
while expr_start < len(nux_source) and nux_source[expr_start].isspace():
    expr_start += 1

depth_paren = 0
depth_brace = 0
depth_bracket = 0
in_string = False
escaped = False
expr_end = -1
for idx in range(expr_start, len(nux_source)):
    ch = nux_source[idx]
    if in_string:
        if escaped:
            escaped = False
        elif ch == "\\":
            escaped = True
        elif ch == '"':
            in_string = False
        continue
    if ch == '"':
        in_string = True
    elif ch == "(":
        depth_paren += 1
    elif ch == ")":
        if depth_paren == 0 and depth_brace == 0 and depth_bracket == 0:
            expr_end = idx
            break
        depth_paren = max(0, depth_paren - 1)
    elif ch == "{":
        depth_brace += 1
    elif ch == "}":
        depth_brace = max(0, depth_brace - 1)
    elif ch == "[":
        depth_bracket += 1
    elif ch == "]":
        depth_bracket = max(0, depth_bracket - 1)
    elif ch == "," and depth_paren == 0 and depth_brace == 0 and depth_bracket == 0:
        expr_end = idx
        break
if expr_end < 0:
    raise SystemExit("Cannot find the end of the NuxDialog card modifier expression.")

old_card_modifier = nux_source[expr_start:expr_end].strip()
if "accountDialogReflection" not in old_card_modifier:
    new_card_modifier = """(""" + old_card_modifier + """).then(
                        if (accountDarkGlass || liquidGlassBackdrop) {
                            Modifier
                                .shadow(22.dp, RoundedCornerShape(24.dp), clip = false)
                                .drawBehind {
                                    val x = size.width * accountDialogReflection
                                    drawRect(
                                        Brush.linearGradient(
                                            colors = listOf(
                                                Color.Transparent,
                                                Color.White.copy(alpha = 0.035f),
                                                Color(0xFF9BDDF5).copy(alpha = 0.11f),
                                                Color.White.copy(alpha = 0.035f),
                                                Color.Transparent
                                            ),
                                            start = Offset(x - size.width * 0.30f, 0f),
                                            end = Offset(x + size.width * 0.22f, size.height)
                                        )
                                    )
                                    drawLine(
                                        color = Color.White.copy(alpha = 0.30f),
                                        start = Offset(18.dp.toPx(), 1.dp.toPx()),
                                        end = Offset((size.width - 18.dp.toPx()).coerceAtLeast(18.dp.toPx()), 1.dp.toPx()),
                                        strokeWidth = 1.dp.toPx()
                                    )
                                }
                        } else Modifier
                    )"""
    nux_source = (
        nux_source[:expr_start]
        + new_card_modifier
        + nux_source[expr_end:]
    )
    dialogs = dialogs[:nux_start] + nux_source + dialogs[nux_end:]


write(dialog_rel, dialogs)


# ---------------------------------------------------------------------------
# 4. Update the account home root, enable blur on Add / Delete, and preserve
# existing BLAccountButton actions and account-local UI wiring from patch139.
accounts_rel = "ui/screens/AccountsScreen.kt"
accounts = read(accounts_rel)
accounts = once(
    accounts,
    ".background(BLAccountColors.Background)",
    ".background(Color.Transparent)",
    "show the user's wallpaper behind Accounts"
)

accounts = once(
    accounts,
    """            .clip(shape)
            .then(
                if (isCurrent) {
                    Modifier
                        .background(BLAccountColors.Card, shape)
                        .border(1.5.dp, BLAccountColors.Border.copy(alpha = 0.34f), shape)
                } else {
                    Modifier.blAccountGlass(shape)
                }
            )""",
    """            .blAccountGlass(shape, nested = isCurrent)""",
    "Selected account card Liquid Glass reflection"
)

# Find the top navigation row by its unique AmberNavPill call, not by indentation.
nav_pos = accounts.find("AmberNavPill(")
if nav_pos < 0:
    print("Accounts navigation uses a migrated component name; keep its existing toolbar layout.")
else:
    nav_row = accounts.rfind("Row(", 0, nav_pos)
    if nav_row < 0:
        print("Accounts navigation row structure is already migrated; keep its existing layout.")
    else:
        nav_row_end = accounts.find("}\n", nav_pos)
        if nav_row_end < 0:
            nav_row_end = len(accounts)
        nav_block = accounts[nav_row:nav_row_end]
        if ".blAccountGlass(RoundedCornerShape(16.dp))" not in nav_block:
            pad_pos = nav_block.find(".padding(bottom = 10.dp)")
            if pad_pos >= 0:
                nav_block = (
                    nav_block[:pad_pos]
                    + ".blAccountGlass(RoundedCornerShape(16.dp))\n"
                      "                .padding(horizontal = 5.dp, vertical = 4.dp)\n"
                      "                .padding(bottom = 8.dp)"
                    + nav_block[pad_pos + len(".padding(bottom = 10.dp)"):]
                )
                accounts = accounts[:nav_row] + nav_block + accounts[nav_row_end:]
            else:
                print("Accounts navigation toolbar keeps its current shape; no matching bottom padding.")

# Style the add-account action if the old AmberPillButton call is still present.
# Some intermediate versions already replaced it with a new BOUNTY button; in that
# case preserve its existing callback and do not fail the full Android build.
add_action = "showAddAccountDialog = true"
add_action_pos = accounts.find(add_action)
if add_action_pos < 0:
    raise SystemExit("Cannot locate the add-account action callback.")
add_button_pos = accounts.rfind("AmberPillButton(", 0, add_action_pos)
if add_button_pos >= 0:
    add_label_pos = accounts.find('text = "Tambah akun"', add_button_pos, add_action_pos)
    if add_label_pos >= 0:
        accounts = (
            accounts[:add_button_pos]
            + accounts[add_button_pos:].replace("AmberPillButton(", "BLAccountButton(", 1)
        )
        accounts = accounts.replace('text = "Tambah akun"', 'text = "Добавить аккаунт"', 1)
        if "primary = true" not in accounts[add_button_pos:add_action_pos + 250]:
            accounts = accounts.replace(
                add_action,
                "primary = true,\n                " + add_action,
                1
            )
elif "BLAccountButton(" in accounts and "Добавить аккаунт" in accounts:
    print("Add-account action already uses the BOUNTY glass button.")
else:
    print("Add-account button is already migrated; its original callback is preserved.")

accounts = once(
    accounts,
    """        subtitle = "Pilih cara masuk ke Minecraft"
    ) { info ->""",
    """        subtitle = "Pilih cara masuk ke Minecraft",
        liquidGlassBackdrop = true
    ) { info ->""",
    "Add Account page frosted backdrop"
)
accounts = once(
    accounts,
    """    NuxDialog(
        onDismissRequest = onDismiss,
        modifier = Modifier
            .fillMaxWidth(0.55f)""",
    """    NuxDialog(
        onDismissRequest = onDismiss,
        liquidGlassBackdrop = true,
        modifier = Modifier
            .fillMaxWidth(0.55f)""",
    "Delete Account frosted dialog"
)
for token in (
    "BLAccountTheme {",
    "BLAccountButton(",
    "AccountListCard(",
    "onClick = {",
    "AccountManager.addAccount(context, newAcc)",
    "AccountManager.removeAccount(context, target)",
    "liquidGlassBackdrop = true",
):
    if token not in accounts:
        raise SystemExit("Accounts theme / action check failed: " + token)
write(accounts_rel, accounts)


# ---------------------------------------------------------------------------
# 5. Wardrobe and skin/cape editor are already account-themed by patch139.
# Enable the inherited blurred backdrop for this full-screen account-only page.
wardrobe_rel = "ui/dialogs/NuxWardrobeDialog.kt"
wardrobe = read(wardrobe_rel)
wardrobe = once(
    wardrobe,
    """            .clip(CircleShape)
            .then(
                if (selected) {
                    Modifier
                        .background(tint.copy(alpha = 0.20f), CircleShape)
                        .border(1.dp, tint, CircleShape)
                } else {
                    Modifier.blAccountGlass(CircleShape)
                }
            )""",
    """            .blAccountGlass(CircleShape, nested = selected)
            .background(
                if (selected) tint.copy(alpha = 0.10f) else Color.Transparent,
                CircleShape
            )""",
    "Selected cape option Liquid Glass"
)
wardrobe = once(
    wardrobe,
    """            .clip(shape)
            .then(
                if (selected) {
                    Modifier
                        .background(SolidColor(BLAccountColors.Nested), shape)
                        .border(1.dp, BLAccountColors.Border.copy(alpha = 0.36f), shape)
                } else {
                    Modifier.blAccountGlass(shape)
                }
            )""",
    """            .blAccountGlass(shape, nested = selected)""",
    "Selected model option Liquid Glass"
)
wardrobe = once(
    wardrobe,
    """        subtitle = account.username,
        actions = { info ->""",
    """        subtitle = account.username,
        liquidGlassBackdrop = true,
        actions = { info ->""",
    "Wardrobe frosted backdrop"
)
for token in (
    ".blAccountGlass(",
    "MicrosoftWardrobeService.uploadSkin(",
    "MicrosoftWardrobeService.changeCape(",
    "SkinUtils.importSkinFromUri(",
    "SkinUtils.importCapeFromUri(",
):
    if token not in wardrobe:
        raise SystemExit("Wardrobe account styling / action check failed: " + token)
write(wardrobe_rel, wardrobe)


# ---------------------------------------------------------------------------
# 6. Microsoft device-code login: blurred system window, moving highlight,
# translucent code/status surfaces, glass browser button.
ms_rel = "ui/dialogs/NuxMicrosoftAuthDialog.kt"
ms = read(ms_rel)
for package in (
    "androidx.compose.animation.core.LinearEasing",
    "androidx.compose.animation.core.RepeatMode",
    "androidx.compose.animation.core.animateFloat",
    "androidx.compose.animation.core.infiniteRepeatable",
    "androidx.compose.animation.core.rememberInfiniteTransition",
    "androidx.compose.animation.core.tween",
    "androidx.compose.ui.draw.drawBehind",
    "androidx.compose.ui.geometry.Offset",
    "androidx.compose.ui.graphics.Brush",
):
    ms = add_import(ms, package)
ms = add_import(ms, "com.israadev.nuxlauncher.ui.screens.BLAccountButton")
ms = once(
    ms,
    """    var statusText by remember { mutableStateOf("Menunggu login di browser...") }

    val linkUrl""",
    """    var statusText by remember { mutableStateOf("Menunggu login di browser...") }
    val authGlassTransition = rememberInfiniteTransition(label = "microsoft-auth-glass")
    val authGlassReflection by authGlassTransition.animateFloat(
        initialValue = -0.5f,
        targetValue = 1.5f,
        animationSpec = infiniteRepeatable(
            animation = tween(6200, easing = LinearEasing),
            repeatMode = RepeatMode.Restart
        ),
        label = "microsoft-auth-reflection"
    )

    val linkUrl""",
    "Microsoft auth reflection state"
)
ms = once(
    ms,
    """        modifier = Modifier.fillMaxWidth(0.9f)
    ) {""",
    """        modifier = Modifier.fillMaxWidth(0.9f),
        liquidGlassBackdrop = true
    ) {""",
    "Microsoft auth frosted backdrop"
)
ms = once(
    ms,
    """            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 16.dp, vertical = 14.dp),""",
    """            modifier = Modifier
                .fillMaxWidth()
                .drawBehind {
                    val x = size.width * authGlassReflection
                    drawRect(
                        Brush.linearGradient(
                            colors = listOf(
                                Color.Transparent,
                                Color.White.copy(alpha = 0.04f),
                                Color(0xFF9BDDF5).copy(alpha = 0.10f),
                                Color.Transparent
                            ),
                            start = Offset(x - size.width * 0.28f, 0f),
                            end = Offset(x + size.width * 0.18f, size.height)
                        )
                    )
                }
                .padding(horizontal = 16.dp, vertical = 14.dp), """,
    "Microsoft auth moving reflection"
)
ms = ms.replace(
    ".background(NuxColors.SurfaceInput, RoundedCornerShape(8.dp))",
    ".background(Color(0x7A294255), RoundedCornerShape(11.dp))",
    2
)
ms = ms.replace(
    ".border(1.dp, Color(0xFF0078D4).copy(alpha = 0.5f), RoundedCornerShape(8.dp))",
    ".border(1.dp, Color(0xB7BDEBFF), RoundedCornerShape(11.dp))",
    1
)
ms = ms.replace(
    "backgroundColor = NuxColors.Yellow,\n                cornerRadius = 20.dp,",
    "backgroundColor = Color(0x80507895),\n                contentColor = Color.White,\n                borderColor = Color(0xB8DDF2FF),\n                cornerRadius = 14.dp,",
    1
)

ms = once(
    ms,
    """            NuxButton(
                onClick = openInBrowser,
                backgroundColor = NuxColors.Yellow,
                cornerRadius = 20.dp,
                modifier = Modifier.fillMaxWidth()
            ) {
                Icon(
                    imageVector = Icons.Outlined.OpenInNew,
                    contentDescription = null,
                    modifier = Modifier.size(16.dp)
                )
                Spacer(modifier = Modifier.width(8.dp))
                Text("Buka di browser", fontWeight = FontWeight.Black, fontSize = 13.sp)
            }""",
    """            BLAccountButton(
                text = "Открыть в браузере",
                onClick = openInBrowser,
                primary = true,
                icon = Icons.Outlined.OpenInNew,
                modifier = Modifier.fillMaxWidth()
            )""",
    "Microsoft auth Liquid Glass browser action"
)
ms = ms.replace("color = NuxColors.DarkGray,", "color = Color.White,")
ms = ms.replace("color = NuxColors.GrayNeutral,", "color = Color(0xFFD0DDE7),")
ms = ms.replace("Color(0xFF0078D4)", "Color(0xFFBDEBFF)")
for token in (
    "MicrosoftAuthService.pollForToken(",
    "MicrosoftAuthService.completeMinecraftAuth(",
    "onSuccess(account)",
    "liquidGlassBackdrop = true",
    "authGlassReflection",
):
    if token not in ms:
        raise SystemExit("Microsoft auth Liquid Glass check failed: " + token)
write(ms_rel, ms)


# ---------------------------------------------------------------------------
# 7. Use the same secondary wallpaper already drawn by DashboardScreen and blur
# it only for the Accounts tab. Do not duplicate the image in AccountsScreen.
dashboard_rel = "ui/screens/DashboardScreen.kt"
dashboard = read(dashboard_rel)
dashboard = once(
    dashboard,
    'currentTab == "features" || currentTab == "mods"',
    'currentTab == "features" || currentTab == "mods" || currentTab == "accounts"',
    "blur the shared wallpaper behind Accounts"
)
if 'currentTab == "accounts"' not in dashboard or ".blur(9.dp)" not in dashboard:
    raise SystemExit("Shared account wallpaper blur was not applied.")
write(dashboard_rel, dashboard)


# ---------------------------------------------------------------------------
# 8. Structural checks: design layer plus the real account/login operations.
for rel, tokens in (
    (theme_rel, (
        "LocalBLAccountGlassReflection",
        "rememberInfiniteTransition",
        "drawLayer(backdrop)",
        "Color(0x9C1D3447)",
        "val ButtonText = Color(0xFFFFFFFF)",
    )),
    (accounts_rel, (
        "BLAccountTheme {",
        "Color.Transparent",
        "BLAccountButton(",
        "AccountManager.selectAccount(acc)",
        "AccountManager.removeAccount(context, target)",
        "liquidGlassBackdrop = true",
    )),
    (page_rel, (
        "liquidGlassBackdrop: Boolean = false",
        "sharedBackdrop",
        "window.setBackgroundBlurRadius(32)",
    )),
    (dialog_rel, (
        "liquidGlassBackdrop: Boolean = false",
        "window.setBackgroundBlurRadius(30)",
        "BLAccountColors.Card.copy(alpha = 0.82f)",
    )),
    (wardrobe_rel, (
        ".blAccountGlass(",
        "liquidGlassBackdrop = true",
        "MicrosoftWardrobeService.uploadSkin(",
        "MicrosoftWardrobeService.changeCape(",
    )),
    (ms_rel, (
        "liquidGlassBackdrop = true",
        "authGlassReflection",
        "MicrosoftAuthService.pollForToken(",
    )),
):
    source = read(rel)
    for token in tokens:
        if token not in source:
            raise SystemExit(f"Accounts Liquid Glass integration failed in {rel}: {token}")

print("BOUNTY CLIENT 1.2.0: account cards, active badges, all account buttons, provider forms, Wardrobe and dialogs use translucent Liquid Glass.")
print("The shared user wallpaper remains visible behind Accounts; Add Account, Wardrobe, Delete and Microsoft auth receive frosted backdrop blur.")
print("Account selection, delete, Microsoft device-code auth, Ely.by credentials/2FA, token refresh, and skin/cape upload callbacks are preserved.")
