#!/usr/bin/env python3
"""BOUNTY CLIENT 1.2.0: Liquid Glass display-stretch/resolution settings with the user's wallpaper."""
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
        raise SystemExit("Cannot add import to malformed settings screen.")
    return source[:first + 1] + "\n" + line + "\n" + source[first + 1:]


settings = JAVA / "ui/screens/SettingsScreen.kt"
s = require(settings)

# Separate the real group call from a possible helper-function declaration left
# by an earlier attempt. The previous guard conflated these two and could skip
# installation when only one of them existed.
group_pattern = re.compile(r'SettingsGroup\s*\(\s*(?:label\s*=\s*)?"(?:Resolusi dan FPS|Разрешение и экран)"\s*\)\s*\{')
s, group_count = group_pattern.subn("StretchLiquidGlassSettingsGroup {", s, count=1)
if group_count == 0 and "StretchLiquidGlassSettingsGroup {" not in s:
    labels = re.findall(r'SettingsGroup\s*\(\s*(?:label\s*=\s*)?"([^"]+)"', s)
    raise SystemExit("Cannot find the display stretch settings group call; found groups: " + repr(labels[:40]))

for package in (
    "androidx.compose.animation.core.LinearEasing",
    "androidx.compose.animation.core.RepeatMode",
    "androidx.compose.animation.core.animateFloat",
    "androidx.compose.animation.core.infiniteRepeatable",
    "androidx.compose.animation.core.rememberInfiniteTransition",
    "androidx.compose.animation.core.tween",
    "androidx.compose.ui.draw.blur",
    "androidx.compose.ui.draw.clip",
    "androidx.compose.ui.draw.drawBehind",
    "androidx.compose.ui.draw.shadow",
    "androidx.compose.foundation.Image",
    "androidx.compose.ui.res.painterResource",
    "androidx.compose.ui.layout.ContentScale",
    "androidx.compose.ui.graphics.Brush",
):
    s = add_import(s, package)

if "private fun StretchLiquidGlassSettingsGroup(" not in s:
    anchor = "@Composable\nprivate fun SettingsGroup("
    if s.count(anchor) != 1:
        raise SystemExit("Cannot locate SettingsGroup helper to insert the stretch glass component.")
    helper = "\n/**\n * Display stretch / resolution group: the user's secondary wallpaper is used only here.\n * The photograph is blurred beneath a dark translucent glass layer; no other settings group changes.\n */\n@Composable\nprivate fun StretchLiquidGlassSettingsGroup(content: @Composable ColumnScope.() -> Unit) {\n    val shape = RoundedCornerShape(20.dp)\n    val shineTransition = rememberInfiniteTransition(label = \"bounty-stretch-glass\")\n    val shinePosition by shineTransition.animateFloat(\n        initialValue = -0.45f,\n        targetValue = 1.45f,\n        animationSpec = infiniteRepeatable(\n            animation = tween(7200, easing = LinearEasing),\n            repeatMode = RepeatMode.Restart\n        ),\n        label = \"bounty-stretch-glass-reflection\"\n    )\n\n    Column(modifier = Modifier.fillMaxWidth()) {\n        AmberSectionLabel(\"Resolusi dan FPS\")\n        Box(\n            modifier = Modifier\n                .fillMaxWidth()\n                .shadow(22.dp, shape, clip = false)\n                .clip(shape)\n        ) {\n            Image(\n                painter = painterResource(R.drawable.bounty_background_secondary),\n                contentDescription = null,\n                contentScale = ContentScale.Crop,\n                modifier = Modifier\n                    .matchParentSize()\n                    .blur(10.dp)\n            )\n            Box(\n                modifier = Modifier\n                    .matchParentSize()\n                    .background(\n                        Brush.verticalGradient(\n                            listOf(\n                                Color(0x713C566B),\n                                Color(0x9B101D29),\n                                Color(0xC20A121C)\n                            )\n                        )\n                    )\n            )\n            Column(\n                modifier = Modifier\n                    .fillMaxWidth()\n                    .background(\n                        Brush.verticalGradient(\n                            listOf(\n                                Color(0x6E172A39),\n                                Color(0x71111E2B),\n                                Color(0x86101A25)\n                            )\n                        ),\n                        shape\n                    )\n                    .drawBehind {\n                        val x = size.width * shinePosition\n                        drawRect(\n                            brush = Brush.linearGradient(\n                                colors = listOf(\n                                    Color.Transparent,\n                                    Color.White.copy(alpha = 0.075f),\n                                    Color(0x337CC7E8),\n                                    Color.Transparent\n                                ),\n                                start = androidx.compose.ui.geometry.Offset(x - size.width * 0.30f, 0f),\n                                end = androidx.compose.ui.geometry.Offset(x + size.width * 0.18f, size.height)\n                            )\n                        )\n                        drawLine(\n                            color = Color.White.copy(alpha = 0.22f),\n                            start = androidx.compose.ui.geometry.Offset(18.dp.toPx(), 1.dp.toPx()),\n                            end = androidx.compose.ui.geometry.Offset(\n                                (size.width - 18.dp.toPx()).coerceAtLeast(18.dp.toPx()),\n                                1.dp.toPx()\n                            ),\n                            strokeWidth = 1.dp.toPx()\n                        )\n                    }\n                    .border(\n                        1.dp,\n                        Brush.linearGradient(\n                            listOf(\n                                Color.White.copy(alpha = 0.50f),\n                                Color(0xAA9EDCF6),\n                                Color.White.copy(alpha = 0.13f)\n                            )\n                        ),\n                        shape\n                    )\n                    .padding(14.dp),\n                verticalArrangement = Arrangement.spacedBy(0.dp),\n                content = content\n            )\n        }\n    }\n}\n\n"
    s = s.replace(anchor, helper + "\n\n" + anchor, 1)

settings.write_text(s, encoding="utf-8")

# Fail closed on the complete group call and its wallpaper/glass material.
s = require(settings)
for token in (
    "StretchLiquidGlassSettingsGroup {",
    "private fun StretchLiquidGlassSettingsGroup(",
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
