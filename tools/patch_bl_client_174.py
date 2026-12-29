#!/usr/bin/env python3
"""BOUNTY CLIENT 1.2.0: Liquid Glass display-stretch/resolution settings with the user's wallpaper."""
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
        raise SystemExit("Cannot add import to malformed settings screen.")
    return source[:first + 1] + "\n" + line + "\n" + source[first + 1:]


settings = JAVA / "ui/screens/SettingsScreen.kt"
s = require(settings)

# The user calls this the "stretch" section: in the existing settings UI this is the
# "Resolusi dan FPS" group, including custom aspect ratio / stretched resolution.
if "StretchLiquidGlassSettingsGroup" not in s:
    s = s.replace(
        'SettingsGroup("Resolusi dan FPS") {',
        'StretchLiquidGlassSettingsGroup {',
        1
    )
    if 'SettingsGroup("Resolusi dan FPS") {' in s:
        raise SystemExit("The display stretch settings group was not replaced.")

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
    ):
        s = add_import(s, package)

    anchor = """/** Satu kelompok pengaturan: judul kecil + kartu panjang. Saat mencari, baris tampil sendiri-sendiri. */"""
    helper = r'''
/**
 * Display stretch / resolution group: the user's secondary wallpaper is used only here.
 * The photograph is blurred beneath a dark translucent glass layer; no other settings group changes.
 */
@Composable
private fun StretchLiquidGlassSettingsGroup(content: @Composable ColumnScope.() -> Unit) {
    val shape = RoundedCornerShape(20.dp)
    val shineTransition = rememberInfiniteTransition(label = "bounty-stretch-glass")
    val shinePosition by shineTransition.animateFloat(
        initialValue = -0.45f,
        targetValue = 1.45f,
        animationSpec = infiniteRepeatable(
            animation = tween(7200, easing = LinearEasing),
            repeatMode = RepeatMode.Restart
        ),
        label = "bounty-stretch-glass-reflection"
    )

    Column(modifier = Modifier.fillMaxWidth()) {
        AmberSectionLabel("Resolusi dan FPS")
        Box(
            modifier = Modifier
                .fillMaxWidth()
                .shadow(22.dp, shape, clip = false)
                .clip(shape)
        ) {
            Image(
                painter = painterResource(R.drawable.bounty_background_secondary),
                contentDescription = null,
                contentScale = ContentScale.Crop,
                modifier = Modifier
                    .matchParentSize()
                    .blur(10.dp)
            )
            Box(
                modifier = Modifier
                    .matchParentSize()
                    .background(
                        Brush.verticalGradient(
                            listOf(
                                Color(0x713C566B),
                                Color(0x9B101D29),
                                Color(0xC20A121C)
                            )
                        )
                    )
            )
            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .background(
                        Brush.verticalGradient(
                            listOf(
                                Color(0x6E172A39),
                                Color(0x71111E2B),
                                Color(0x86101A25)
                            )
                        ),
                        shape
                    )
                    .drawBehind {
                        val x = size.width * shinePosition
                        drawRect(
                            brush = Brush.linearGradient(
                                colors = listOf(
                                    Color.Transparent,
                                    Color.White.copy(alpha = 0.075f),
                                    Color(0x337CC7E8),
                                    Color.Transparent
                                ),
                                start = androidx.compose.ui.geometry.Offset(x - size.width * 0.30f, 0f),
                                end = androidx.compose.ui.geometry.Offset(x + size.width * 0.18f, size.height)
                            )
                        )
                        drawLine(
                            color = Color.White.copy(alpha = 0.22f),
                            start = androidx.compose.ui.geometry.Offset(18.dp.toPx(), 1.dp.toPx()),
                            end = androidx.compose.ui.geometry.Offset(
                                (size.width - 18.dp.toPx()).coerceAtLeast(18.dp.toPx()),
                                1.dp.toPx()
                            ),
                            strokeWidth = 1.dp.toPx()
                        )
                    }
                    .border(
                        1.dp,
                        Brush.linearGradient(
                            listOf(
                                Color.White.copy(alpha = 0.50f),
                                Color(0xAA9EDCF6),
                                Color.White.copy(alpha = 0.13f)
                            )
                        ),
                        shape
                    )
                    .padding(14.dp),
                verticalArrangement = Arrangement.spacedBy(0.dp),
                content = content
            )
        }
    }
}

'''
    if s.count(anchor) != 1:
        raise SystemExit("Cannot locate the settings-group helper insertion point.")
    s = s.replace(anchor, helper + anchor, 1)
    settings.write_text(s, encoding="utf-8")

# A hard fail makes workflow logs clear if the target group or photo resource is missing.
s = require(settings)
for token in (
    'StretchLiquidGlassSettingsGroup {',
    'AmberSectionLabel("Resolusi dan FPS")',
    "R.drawable.bounty_background_secondary",
    'label = "bounty-stretch-glass-reflection"',
    ".blur(10.dp)",
    ".shadow(22.dp, shape, clip = false)",
):
    if token not in s:
        raise SystemExit(f"Display stretch Liquid Glass implementation is incomplete: {token}")

print("BOUNTY CLIENT 1.2.0: display stretch/resolution settings use the secondary user wallpaper and Liquid Glass.")
print("Only the 'Resolusi dan FPS' group is restyled; setting values, sliders, choices, callbacks and persistence are unchanged.")
