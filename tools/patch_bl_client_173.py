#!/usr/bin/env python3
"""BOUNTY CLIENT 1.2.0: Liquid Glass control-editor chrome, without changing game controls."""
from pathlib import Path
import re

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
        raise SystemExit("Cannot add import to malformed control editor source.")
    return source[:first + 1] + "\n" + line + "\n" + source[first + 1:]


def replace_once(source: str, old: str, new: str, description: str) -> str:
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"Expected one {description}, found {count}.")
    return source.replace(old, new, 1)


def replace_optional(source: str, old: str, new: str, description: str) -> str:
    count = source.count(old)
    if count == 1:
        return source.replace(old, new, 1)
    if count == 0:
        if new in source:
            return source
        print(f"Skipped optional {description}: this screen already uses a different layout.")
        return source
    raise SystemExit(f"Expected at most one {description}, found {count}.")


# 1) Floating toolbar and corner controls in the layout editor.
toolbar = JAVA / "ui/screens/ControlEditorToolbar.kt"
s = require(toolbar)
for package in (
    "androidx.compose.animation.core.LinearEasing",
    "androidx.compose.animation.core.RepeatMode",
    "androidx.compose.animation.core.animateFloat",
    "androidx.compose.animation.core.infiniteRepeatable",
    "androidx.compose.animation.core.rememberInfiniteTransition",
    "androidx.compose.animation.core.tween",
    "androidx.compose.ui.draw.blur",
    "androidx.compose.ui.draw.drawBehind",
    "androidx.compose.ui.draw.shadow",
    "androidx.compose.ui.graphics.Brush",
):
    s = add_import(s, package)

# Older global theme migrations may already have changed the five values while
# keeping their declaration names. Normalize the declaration values individually.
palette = {
    "Gold": "Color(0xFFBDE8FF)",
    "Ink": "Color(0xFF10202D)",
    "BarDark": "Color(0xB90A1723)",
    "BarLine": "Color(0x88D5F0FF)",
    "ButtonDark": "Color(0x80415C72)",
}
missing_palette = []
for name, color in palette.items():
    pattern = re.compile(r"(?m)^private val " + re.escape(name) + r"\s*=\s*Color\([^)]*\)\s*$")
    matches = list(pattern.finditer(s))
    if len(matches) == 1:
        s = pattern.sub("private val " + name + " = " + color, s, count=1)
    elif len(matches) == 0:
        if re.search(r"\b" + re.escape(name) + r"\b", s):
            missing_palette.append("private val " + name + " = " + color)
    else:
        raise SystemExit(f"Expected one {name} control-editor palette declaration, found {len(matches)}.")

if missing_palette:
    import_lines = list(re.finditer(r"(?m)^import [^\n]+$", s))
    if not import_lines:
        raise SystemExit("Cannot insert the missing control editor palette declarations.")
    insert_at = import_lines[-1].end()
    s = s[:insert_at] + "\n\n" + "\n".join(missing_palette) + s[insert_at:]
if not all(("private val " + name + " = " + color) in s for name, color in palette.items()):
    raise SystemExit("Control editor Liquid Glass palette could not be normalized.")

# Only the editor's floating tools are restyled. Their sizes, click handlers and callbacks stay intact.
start = s.find("@Composable\nprivate fun EditorBar(")
if start < 0:
    raise SystemExit("Cannot find the control editor toolbar surface.")
s = s[:start] + """@Composable
private fun EditorBar(modifier: Modifier, line: Color, content: @Composable () -> Unit) {
    val transition = rememberInfiniteTransition(label = "bounty-control-toolbar-glass")
    val sheen by transition.animateFloat(
        initialValue = -0.55f,
        targetValue = 1.55f,
        animationSpec = infiniteRepeatable(
            animation = tween(5600, easing = LinearEasing),
            repeatMode = RepeatMode.Restart
        ),
        label = "bounty-control-toolbar-sheen"
    )

    Box(modifier = modifier) {
        // Soft, blurred halo under the translucent surface; no wallpaper or image layer is used.
        Box(
            modifier = Modifier
                .matchParentSize()
                .padding(2.dp)
                .blur(12.dp)
                .background(Color(0x557FC6E8), BarShape)
        )
        Row(
            modifier = Modifier
                .shadow(20.dp, BarShape, clip = false)
                .clip(BarShape)
                .background(
                    Brush.verticalGradient(
                        listOf(
                            Color(0xDDEAF6FF),
                            Color(0xB8263B4D),
                            Color(0xE609141F)
                        )
                    ),
                    BarShape
                )
                .drawBehind {
                    drawRect(
                        brush = Brush.linearGradient(
                            colors = listOf(
                                Color.Transparent,
                                Color.White.copy(alpha = 0.17f),
                                Color(0x397CC9ED),
                                Color.Transparent
                            ),
                            start = Offset(size.width * (sheen - 0.34f), 0f),
                            end = Offset(size.width * (sheen + 0.18f), size.height)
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
                        listOf(
                            Color.White.copy(alpha = 0.62f),
                            line.copy(alpha = 0.78f),
                            Color(0x557CB9DB)
                        )
                    ),
                    BarShape
                )
                // The toolbar still consumes empty-space taps so they cannot reach controls behind it.
                .pointerInput(Unit) { detectTapGestures { } }
                .padding(4.dp),
            horizontalArrangement = Arrangement.spacedBy(4.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            content()
        }
    }
}

@Composable
private fun BarIcon(
    icon: ImageVector,
    description: String,
    fill: Color,
    tint: Color,
    onClick: () -> Unit
) {
    BarButton(fill = fill, onClick = onClick) {
        Icon(imageVector = icon, contentDescription = description, tint = tint, modifier = Modifier.size(18.dp))
    }
}

@Composable
private fun BarButton(fill: Color, onClick: () -> Unit, content: @Composable () -> Unit) {
    Box(
        modifier = Modifier
            .size(34.dp)
            .shadow(8.dp, ButtonShape, clip = false)
            .clip(ButtonShape)
            .background(
                Brush.verticalGradient(
                    listOf(
                        Color.White.copy(alpha = 0.26f),
                        fill.copy(alpha = 0.34f),
                        Color(0x88081520)
                    )
                ),
                ButtonShape
            )
            .drawBehind {
                drawRect(
                    brush = Brush.linearGradient(
                        listOf(
                            Color.White.copy(alpha = 0.15f),
                            Color.Transparent,
                            Color(0x227BC5E8)
                        )
                    )
                )
            }
            .border(
                1.dp,
                Brush.linearGradient(
                    listOf(
                        Color.White.copy(alpha = 0.48f),
                        fill.copy(alpha = 0.64f),
                        Color.White.copy(alpha = 0.12f)
                    )
                ),
                ButtonShape
            )
            .clickable { onClick() },
        contentAlignment = Alignment.Center
    ) {
        content()
    }
}
"""
# Shift the reset icon from a red warning tone to the same cool glass palette.
s = s.replace(
    "BarIcon(Icons.Outlined.RestartAlt, Tr.t(\"Reset\"), Color(0xFF381C1C), Color(0xFFFF8A80), onClick = onReset)",
    "BarIcon(Icons.Outlined.RestartAlt, Tr.t(\"Reset\"), Color(0x665C7184), Color(0xFFDCECF7), onClick = onReset)"
)
# The save action stays the same action and size; only its glass tint changes.
s = s.replace(
    "BarIcon(Icons.Outlined.Save, Tr.t(\"Simpan\"), Gold, Ink, onClick = onSave)",
    "BarIcon(Icons.Outlined.Save, Tr.t(\"Simpan\"), Color(0xFFDCEFFF), Ink, onClick = onSave)"
)
s = s.replace("EditorBar(modifier, line = Gold.copy(alpha = 0.55f))", "EditorBar(modifier, line = Color(0x997FCBED))")
toolbar.write_text(s, encoding="utf-8")


# 2) The view selector above the editor canvas. It changes which existing controls are shown,
#    but does not alter the actual in-game control buttons.
editor = JAVA / "ui/screens/CustomGuiEditorScreen.kt"
s = require(editor)
for package in (
    "androidx.compose.ui.draw.clip",
    "androidx.compose.ui.draw.shadow",
    "androidx.compose.ui.graphics.Brush",
):
    s = add_import(s, package)

s = replace_optional(
    s,
    """.background(Color(0xFF171717), RoundedCornerShape(10.dp))
                    .border(1.5.dp, Color(0xFF2E2E2E), RoundedCornerShape(10.dp))
                    .padding(horizontal = 6.dp, vertical = 4.dp),""",
    """.shadow(16.dp, RoundedCornerShape(12.dp), clip = false)
                    .clip(RoundedCornerShape(12.dp))
                    .background(
                        Brush.verticalGradient(
                            listOf(Color(0xD925394A), Color(0xC00D1924), Color(0xE609141F))
                        ),
                        RoundedCornerShape(12.dp)
                    )
                    .drawBehind {
                        drawRect(
                            Brush.linearGradient(
                                listOf(Color.White.copy(alpha = 0.15f), Color.Transparent, Color(0x267EC7E9))
                            )
                        )
                    }
                    .border(
                        1.dp,
                        Brush.linearGradient(
                            listOf(Color.White.copy(alpha = 0.52f), Color(0x887FCBED), Color.White.copy(alpha = 0.12f))
                        ),
                        RoundedCornerShape(12.dp)
                    )
                    .padding(horizontal = 6.dp, vertical = 4.dp), """,
    "control editor view-selector glass rail"
)
s = replace_optional(
    s,
    """.background(if (chosen) Color(0xFFFFD60A) else Color(0xFF262626), RoundedCornerShape(6.dp))
                            .clickable {""",
    """.clip(RoundedCornerShape(8.dp))
                            .background(
                                Brush.verticalGradient(
                                    if (chosen) {
                                        listOf(Color(0xE8E8F7FF), Color(0xC0B9E0F5), Color(0xA56F9AB8))
                                    } else {
                                        listOf(Color(0xB13C5368), Color(0x93213343), Color(0xA50C1722))
                                    }
                                ),
                                RoundedCornerShape(8.dp)
                            )
                            .drawBehind {
                                drawRect(
                                    Brush.linearGradient(
                                        listOf(
                                            Color.White.copy(alpha = if (chosen) 0.18f else 0.08f),
                                            Color.Transparent,
                                            Color(0x1E9DD8F1)
                                        )
                                    )
                                )
                            }
                            .border(
                                1.dp,
                                if (chosen) Color.White.copy(alpha = 0.62f) else Color.White.copy(alpha = 0.22f),
                                RoundedCornerShape(8.dp)
                            )
                            .clickable {""",
    "control editor view-selector chip"
)
s = s.replace(
    "color = if (chosen) Color(0xFF111111) else Color.White,",
    "color = if (chosen) Color(0xFF10202D) else Color(0xFFEAF5FC),",
    1
)
editor.write_text(s, encoding="utf-8")


# 3) Glass surfaces for saved-layout cards and the in-progress-edit banner.
#    All AmberButton widgets and their callbacks/variants are deliberately left as-is.
presets = JAVA / "ui/dialogs/NuxControlPresetsDialog.kt"
s = require(presets)
for package in (
    "androidx.compose.ui.draw.drawBehind",
    "androidx.compose.ui.draw.shadow",
    "androidx.compose.ui.graphics.Brush",
):
    s = add_import(s, package)

s = replace_optional(
    s,
    ".background(Amber.Yellow.copy(alpha = 0.16f)),",
    ".background(Color(0x447AB6D5)),",
    "preset-dialog header glass icon fill"
)
s = replace_optional(
    s,
    'AmberIcon(\"gear\", if (shortScreen) 18.dp else 22.dp, Amber.Yellow)',
    'AmberIcon(\"gear\", if (shortScreen) 18.dp else 22.dp, Color(0xFFDDF3FF))',
    "preset-dialog header glass icon tint"
)
s = replace_optional(
    s,
    """.background(Amber.Yellow.copy(alpha = 0.10f), bannerShape)
                            .border(1.dp, Amber.Yellow.copy(alpha = 0.5f), bannerShape)""",
    """.shadow(12.dp, bannerShape, clip = false)
                            .background(
                                Brush.verticalGradient(
                                    listOf(Color(0x664A718A), Color(0x77203343), Color(0x88101B27))
                                ),
                                bannerShape
                            )
                            .drawBehind {
                                drawRect(
                                    Brush.linearGradient(
                                        listOf(Color.White.copy(alpha = 0.15f), Color.Transparent, Color(0x267FC9EB))
                                    )
                                )
                            }
                            .border(
                                1.dp,
                                Brush.linearGradient(
                                    listOf(Color.White.copy(alpha = 0.44f), Color(0xAA8CD6F4), Color.White.copy(alpha = 0.12f))
                                ),
                                bannerShape
                            )""",
    "editing-preset glass banner"
)
s = replace_optional(
    s,
    """.fillMaxWidth()
            .background(Amber.Fill, shape)
            .border(1.dp, if (active) Amber.Yellow.copy(alpha = 0.6f) else Amber.Line, shape)
            .padding(12.dp)""",
    """.fillMaxWidth()
            .shadow(16.dp, shape, clip = false)
            .clip(shape)
            .background(
                Brush.verticalGradient(
                    listOf(Color(0xD8273A4B), Color(0xB7152534), Color(0xD60A121C))
                ),
                shape
            )
            .drawBehind {
                drawRect(
                    Brush.linearGradient(
                        listOf(Color.White.copy(alpha = 0.15f), Color.Transparent, Color(0x247FC5E8))
                    )
                )
            }
            .border(
                1.dp,
                Brush.linearGradient(
                    listOf(
                        Color.White.copy(alpha = 0.42f),
                        if (active) Color(0xFFB6E9FF).copy(alpha = 0.76f) else Color(0x779CC4DC),
                        Color.White.copy(alpha = 0.12f)
                    )
                ),
                shape
            )
            .padding(12.dp)""",
    "saved-layout glass card"
)
presets.write_text(s, encoding="utf-8")

print("Applied BOUNTY CLIENT Liquid Glass control-editor chrome.")
print("Preserved game HUD controls, control hitboxes, editor callbacks, layout persistence and preset actions.")
print("No background images or wallpaper resources were added to control management.")
