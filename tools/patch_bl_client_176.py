#!/usr/bin/env python3
"""BOUNTY CLIENT 1.2.0: Liquid Glass Mods workspace and direction-aware collapsing header."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher"


def require(path: Path) -> str:
    if not path.is_file():
        raise SystemExit("Required Android source is missing: " + str(path))
    return path.read_text(encoding="utf-8")


def write(path: Path, source: str) -> None:
    path.write_text(source, encoding="utf-8")


def replace_once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count == 0 and new in source:
        return source
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one anchor, found {count}")
    return source.replace(old, new, 1)


def close_animated_container(source: str, start_marker: str, indent: int, label: str) -> str:
    start = source.find(start_marker)
    if start < 0:
        if label + " wrapper already closed" in source:
            return source
        raise SystemExit(label + ": opening container not found.")
    # The composable call's lambda follows the first ')' after its marker.
    call_end = source.find(") {", start)
    if call_end < 0:
        raise SystemExit(label + ": composable lambda opener not found.")
    close_pattern = re.compile(r"(?m)^" + (" " * indent) + r"}\s*$")
    close = close_pattern.search(source, call_end + 3)
    if close is None:
        raise SystemExit(label + ": matching composable close brace not found.")
    line_end = source.find("\n", close.end())
    if line_end < 0:
        line_end = len(source)
    insertion = "\n" + (" " * indent) + "}  // " + label + " wrapper already closed"
    return source[:line_end] + insertion + source[line_end:]


def add_import(source: str, name: str) -> str:
    line = "import " + name
    if line in source:
        return source
    first = source.find("\n")
    if first < 0:
        raise SystemExit("Kotlin package declaration is missing while adding " + name)
    return source[:first + 1] + "\n" + line + source[first + 1:]


mods_path = JAVA / "ui/screens/ModsScreen.kt"
mods = require(mods_path)

# 1. Make the user's shared secondary wallpaper visible through translucent surfaces.
# DashboardScreen already owns the single wallpaper image; do not draw a duplicate here.
# Some previous source variants already define a ModsDarkGlass palette; normalize
# only declarations that exist. The pinned upstream screen does not define this
# object, so the shared Liquid Glass modifier below owns the actual surface colors.
if "private object ModsDarkGlass {" in mods:
    palette = {
        "Background": "Color(0xFF07111B)",
        "Surface": "Color(0x99152534)",
        "SurfaceRaised": "Color(0xC42B4357)",
        "Outline": "Color(0x72C9E9F7)",
        "OutlineStrong": "Color(0xD9EAF8FF)",
        "Text": "Color(0xFFFFFFFF)",
        "TextDim": "Color(0xFFD0DDE7)",
        "Accent": "Color(0xFFF5FAFF)",
        "AccentSoft": "Color(0xFF9DE1F7)",
        "AccentEdge": "Color(0xAA8CD8F2)",
        "DarkGray": "Color(0xFFFFFFFF)",
        "GrayNeutral": "Color(0xFFD0DDE7)",
        "CardBorder": "Color(0x88D4ECF8)",
        "SurfaceElevated": "Color(0xA72A4053)",
        "Yellow": "Color(0xFFEAF7FF)",
        "YellowPale": "Color(0x2799DFF5)",
        "ErrorRed": "Color(0xFFD9AEB6)",
    }
    for name, value in palette.items():
        pattern = re.compile(r"(?m)^(\s*val\s+" + re.escape(name) + r"\s*=\s*)Color\([^)]*\)")
        mods, _ = pattern.subn(lambda m: m.group(1) + value, mods, count=1)

# A shared glass modifier replaces opaque legacy pills/cards without changing their actions.
if "private fun Modifier.modsLiquidGlass(" not in mods:
    helper = r'''
private fun Modifier.modsLiquidGlass(
    shape: androidx.compose.ui.graphics.Shape,
    selected: Boolean = false
): Modifier {
    val fill = if (selected) {
        listOf(Color(0xB52B4A60), Color(0xA51D3548), Color(0xC20D1B29))
    } else {
        listOf(Color(0x9C24394B), Color(0x88192D3F), Color(0xB20B1723))
    }
    return this
        .shadow(if (selected) 15.dp else 10.dp, shape, clip = false)
        .clip(shape)
        .background(Brush.linearGradient(fill), shape)
        .border(
            1.dp,
            Brush.linearGradient(
                listOf(
                    Color.White.copy(alpha = 0.68f),
                    Color(0xFF9EDCF4).copy(alpha = 0.52f),
                    Color.White.copy(alpha = 0.13f)
                )
            ),
            shape
        )
}
'''
    marker = "private fun getMimeTypesForType("
    if mods.count(marker) != 1:
        raise SystemExit("Cannot locate a stable top-level insertion point in ModsScreen.")
    mods = mods.replace(marker, helper + "\n" + marker, 1)


# 2. Track actual list scroll direction. A downward content swipe collapses the
# toolbar; scrolling back toward the top reveals it. A small threshold prevents flicker.
state_anchor = """    val context = LocalContext.current
    val scope = rememberCoroutineScope()"""
state_replacement = """    val context = LocalContext.current
    val scope = rememberCoroutineScope()

    var compactHeaderVisible by remember { mutableStateOf(true) }
    var headerScrollDistance by remember { mutableFloatStateOf(0f) }
    val headerScrollThreshold = with(LocalDensity.current) { 14.dp.toPx() }
    val modsGlassTransition = rememberInfiniteTransition(label = "mods-liquid-glass")
    val modsGlassReflection by modsGlassTransition.animateFloat(
        initialValue = -0.45f,
        targetValue = 1.45f,
        animationSpec = infiniteRepeatable(
            animation = tween(6200, easing = LinearEasing),
            repeatMode = RepeatMode.Restart
        ),
        label = "mods-liquid-glass-reflection"
    )
    val headerScrollConnection = remember(headerScrollThreshold) {
        object : NestedScrollConnection {
            override fun onPostScroll(
                consumed: Offset,
                available: Offset,
                source: NestedScrollSource
            ): Offset {
                if (source == NestedScrollSource.UserInput) {
                    val delta = consumed.y + available.y
                    if (abs(delta) >= 0.5f) {
                        headerScrollDistance += delta
                        if (headerScrollDistance <= -headerScrollThreshold) {
                            compactHeaderVisible = false
                            headerScrollDistance = 0f
                        } else if (headerScrollDistance >= headerScrollThreshold) {
                            compactHeaderVisible = true
                            headerScrollDistance = 0f
                        }
                    }
                }
                return Offset.Zero
            }
        }
    }
"""
mods = replace_once(mods, state_anchor, state_replacement, "scroll-aware Mods header state")

# activeType and mainMode must exist before this reset effect is composed.
active_type_anchor = """    val activeType = if (rustEngine && !HorizonContent.supports(activeTypeState) && activeTypeState != WorldInstaller.ITEM_TYPE) {
        HorizonContent.TYPE_SHADERS
    } else {
        activeTypeState
    }"""
mods = replace_once(
    mods,
    active_type_anchor,
    active_type_anchor + """

    LaunchedEffect(activeType, mainMode) {
        headerScrollDistance = 0f
        compactHeaderVisible = true
    }""",
    "reset collapsing header when Mods category changes"
)

# The root is transparent so the Dashboard's blurred user wallpaper shows through it.
# The root is transparent so DashboardScreen's shared wallpaper is visible.
# The pinned upstream version starts with a plain fillMaxSize/padding modifier;
# later migrated variants may also contain an opaque palette background.
root_column_start = mods.find("    Column(\n        modifier = modifier\n")
if root_column_start < 0:
    raise SystemExit("Cannot locate the root ModsScreen Column.")

root_pad = mods.find(".padding(start = 14.dp, end = 14.dp, top = 12.dp, bottom = 10.dp)", root_column_start)
root_fill = mods.find(".fillMaxSize()", root_column_start, root_pad if root_pad >= 0 else None)
if root_pad < 0 or root_fill < 0:
    raise SystemExit("Cannot locate the root ModsScreen modifier chain.")

root_modifier = mods[root_column_start:root_pad]
if ".nestedScroll(headerScrollConnection)" not in root_modifier:
    fill_end = root_modifier.find(".fillMaxSize()") + len(".fillMaxSize()")
    root_modifier = (
        root_modifier[:fill_end]
        + "\n            .nestedScroll(headerScrollConnection)"
        + root_modifier[fill_end:]
    )
root_modifier = root_modifier.replace(".background(ModsDarkGlass.Background)", ".background(Color.Transparent)")
mods = mods[:root_column_start] + root_modifier + mods[root_pad:]


# 3. Wrap the navigation/source/search toolbar in a compact animated glass strip.
top_row_anchor = """        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(bottom = 10.dp),
            horizontalArrangement = Arrangement.spacedBy(8.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {"""
top_row_replacement = """        AnimatedVisibility(
            visible = compactHeaderVisible,
            enter = fadeIn(animationSpec = tween(180)) +
                slideInVertically(animationSpec = tween(200)) { -it / 2 },
            exit = fadeOut(animationSpec = tween(130)) +
                slideOutVertically(animationSpec = tween(160)) { -it / 2 }
        ) {
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(bottom = 7.dp)
                .shadow(14.dp, RoundedCornerShape(15.dp), clip = false)
                .clip(RoundedCornerShape(15.dp))
                .background(
                    Brush.linearGradient(
                        listOf(Color(0xB8172A3A), Color(0x912E4A5E), Color(0xB20B1723))
                    )
                )
                .drawBehind {
                    val x = size.width * modsGlassReflection
                    drawRect(
                        brush = Brush.linearGradient(
                            colors = listOf(
                                Color.Transparent,
                                Color.White.copy(alpha = 0.055f),
                                Color(0xFF8DDCF7).copy(alpha = 0.105f),
                                Color.White.copy(alpha = 0.035f),
                                Color.Transparent
                            ),
                            start = Offset(x - size.width * 0.28f, 0f),
                            end = Offset(x + size.width * 0.20f, size.height)
                        )
                    )
                    drawLine(
                        color = Color.White.copy(alpha = 0.30f),
                        start = Offset(12.dp.toPx(), 1.dp.toPx()),
                        end = Offset((size.width - 12.dp.toPx()).coerceAtLeast(12.dp.toPx()), 1.dp.toPx()),
                        strokeWidth = 1.dp.toPx()
                    )
                }
                .border(
                    1.dp,
                    Brush.linearGradient(
                        listOf(Color.White.copy(alpha = 0.58f), Color(0xFF9BDDF5), Color.White.copy(alpha = 0.14f))
                    ),
                    RoundedCornerShape(15.dp)
                )
                .padding(horizontal = 4.dp, vertical = 3.dp),
            horizontalArrangement = Arrangement.spacedBy(8.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {"""
mods = replace_once(mods, top_row_anchor, top_row_replacement, "animated Liquid Glass toolbar")
# Close the inserted AnimatedVisibility at the same indentation as its Row.
mods = close_animated_container(
    mods,
    '        AnimatedVisibility(\\n            visible = compactHeaderVisible',
    8,
    "close animated Liquid Glass toolbar"
)

# 4. The complete filter/instance selector row belongs to the collapsible header too.
filter_anchor = """                BoxWithConstraints(
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(bottom = 10.dp)
                ) {"""
filter_replacement = """                AnimatedVisibility(
                    visible = compactHeaderVisible,
                    enter = fadeIn(animationSpec = tween(170)) +
                        slideInVertically(animationSpec = tween(190)) { -it / 3 },
                    exit = fadeOut(animationSpec = tween(120)) +
                        slideOutVertically(animationSpec = tween(150)) { -it / 3 }
                ) {
                BoxWithConstraints(
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(bottom = 8.dp)
                        .shadow(13.dp, RoundedCornerShape(15.dp), clip = false)
                        .clip(RoundedCornerShape(15.dp))
                        .background(
                            Brush.linearGradient(
                                listOf(Color(0xA91A2D3E), Color(0x8B29475A), Color(0xA80A1724))
                            )
                        )
                        .drawBehind {
                            val x = size.width * modsGlassReflection
                            drawRect(
                                brush = Brush.linearGradient(
                                    colors = listOf(
                                        Color.Transparent,
                                        Color.White.copy(alpha = 0.045f),
                                        Color(0xFF9BDDF5).copy(alpha = 0.085f),
                                        Color.Transparent
                                    ),
                                    start = Offset(x - size.width * 0.24f, 0f),
                                    end = Offset(x + size.width * 0.20f, size.height)
                                )
                            )
                            drawLine(
                                color = Color.White.copy(alpha = 0.22f),
                                start = Offset(12.dp.toPx(), 1.dp.toPx()),
                                end = Offset((size.width - 12.dp.toPx()).coerceAtLeast(12.dp.toPx()), 1.dp.toPx()),
                                strokeWidth = 1.dp.toPx()
                            )
                        }
                        .border(
                            1.dp,
                            Brush.linearGradient(
                                listOf(Color.White.copy(alpha = 0.52f), Color(0xFF94D8F3), Color.White.copy(alpha = 0.12f))
                            ),
                            RoundedCornerShape(15.dp)
                        )
                        .padding(horizontal = 5.dp, vertical = 4.dp)
                ) {"""
mods = replace_once(mods, filter_anchor, filter_replacement, "animated Liquid Glass filter panel")
# Close the filter AnimatedVisibility after the BoxWithConstraints lambda.
mods = close_animated_container(
    mods,
    '                AnimatedVisibility(\\n                    visible = compactHeaderVisible',
    16,
    "close animated Liquid Glass filter panel"
)

# 5. Replace the remaining legacy amberGlass shells with the same translucent material.
mods = mods.replace(".amberGlass(CircleShape)", ".modsLiquidGlass(RoundedCornerShape(14.dp))")
mods = mods.replace(".amberGlass(shape)", ".modsLiquidGlass(shape)")

# Verify that the exact components remain available and their click handlers were not removed.
for token in (
    "compactHeaderVisible",
    "headerScrollConnection",
    "NestedScrollSource.UserInput",
    'label = "mods-liquid-glass-reflection"',
    ".nestedScroll(headerScrollConnection)",
    "AnimatedVisibility(",
    ".modsLiquidGlass(shape)",
    "onClick = { onOpenBrowse(activeType) }",
    "onImport = {",
    "onInstall = { quickInstall(hit) }",
    "onToggle = {",
    "onDelete = { itemToDelete = item }",
):
    if token not in mods:
        raise SystemExit("Liquid Glass Mods integration validation failed: " + token)
if ".background(ModsDarkGlass.Background)" in mods:
    raise SystemExit("The Mods screen root is still opaque and hides the user's wallpaper.")
if ".amberGlass(" in mods:
    raise SystemExit("A legacy amberGlass surface remains in the Mods screen.")

write(mods_path, mods)

# 6. Blur the already shared secondary user wallpaper behind Mods; never add a second Image.
dashboard_path = JAVA / "ui/screens/DashboardScreen.kt"
dashboard = require(dashboard_path)
dashboard = add_import(dashboard, "androidx.compose.ui.draw.blur")
dashboard = replace_once(
    dashboard,
    """                    ambient = null,
                    modifier = Modifier.fillMaxSize()
                )""",
    """                    ambient = null,
                    modifier = if (currentTab == "mods") {
                        Modifier.fillMaxSize().blur(9.dp)
                    } else {
                        Modifier.fillMaxSize()
                    }
                )""",
    "blur the shared wallpaper behind Mods"
)
if 'currentTab == "mods"' not in dashboard or ".blur(9.dp)" not in dashboard:
    raise SystemExit("The shared user wallpaper is not blurred behind the Mods workspace.")

write(dashboard_path, dashboard)

print("BOUNTY CLIENT 1.2.0: Mods uses the user's blurred shared wallpaper, translucent Liquid Glass surfaces, reflections and depth.")
print("The toolbar and filter selectors collapse while scrolling down and reappear while scrolling up; installed/search lists and actions are preserved.")
