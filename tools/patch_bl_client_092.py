#!/usr/bin/env python3
"""BL-Client 0.9.2 liquid-glass UI finishing pass."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party" / "AmberLauncher" / "app"

def read(rel):
    p = APP / rel
    if not p.is_file():
        raise SystemExit(f"BL-Client 0.9.2 missing source: {rel}")
    return p.read_text(encoding="utf-8")

def write(rel, text):
    (APP / rel).write_text(text, encoding="utf-8")

def once(source, old, new, label):
    n = source.count(old)
    if n == 0 and new in source:
        return source
    if n != 1:
        raise SystemExit(f"{label}: expected exactly one anchor, found {n}")
    return source.replace(old, new, 1)

def color_property(source, name, value):
    pattern = r"^(\s*val " + re.escape(name) + r": Color = ).*$"
    result, count = re.subn(pattern, lambda m: m.group(1) + value, source, count=1, flags=re.MULTILINE)
    if count != 1:
        raise SystemExit(f"Glass menu palette: {name} not found")
    return result

# Shared dialog system: semi-transparent panel, a soft top sheen, existing gradient rim.
rel = "src/main/java/com/israadev/nuxlauncher/ui/components/NuxComponents.kt"
s = read(rel)
s = once(s, "backgroundColor = NuxColors.Panel,", "backgroundColor = Color(0xD90A0A0A),", "global NuxDialog glass fill")
old = """                NuxCard(
                    modifier = shownModifier,
                    backgroundColor = Color(0xD90A0A0A),
                    borderBrush = dialogEdge,
                    cornerRadius = (24.dp).resp(),
                    fillMaxHeight = fillMaxHeight
                ) {
                    content()
                }"""
new = """                NuxCard(
                    modifier = shownModifier,
                    backgroundColor = Color(0xD90A0A0A),
                    borderBrush = dialogEdge,
                    cornerRadius = (24.dp).resp(),
                    fillMaxHeight = fillMaxHeight
                ) {
                    Box(
                        modifier = Modifier.fillMaxWidth().background(
                            Brush.verticalGradient(
                                listOf(
                                    Color.White.copy(alpha = 0.105f),
                                    Color.Transparent,
                                    Color.Black.copy(alpha = 0.12f)
                                )
                            )
                        )
                    ) {
                        content()
                    }
                }"""
s = once(s, old, new, "NuxDialog glass highlight")
write(rel, s)

# Semi-transparent glass palette for the in-game menu and its touch-friendly controls.
rel = "src/main/java/com/israadev/nuxlauncher/ui/dialogs/GameMenuParts.kt"
s = read(rel)
for name, value in [
    ("surface", "Color(0xD90A0A0A)"),
    ("container", "Color(0x99141414)"),
    ("containerHigh", "Color(0xB3222222)"),
    ("onSurface", "Color.White"),
    ("onSurfaceVariant", "Color(0xFFD4D4D4)"),
    ("outline", "Color.White.copy(alpha = 0.34f)"),
    ("outlineVariant", "Color.White.copy(alpha = 0.19f)"),
    ("primary", "Color.White"),
    ("onPrimary", "Color.Black"),
    ("primaryContainer", "Color.White.copy(alpha = 0.22f)"),
    ("onPrimaryContainer", "Color.White"),
    ("accentSoft", "Color.White"),
    ("errorContainer", "Color(0xB3262626)"),
    ("onErrorContainer", "Color.White"),
]:
    s = color_property(s, name, value)
write(rel, s)

# Glass panels on top of the live Minecraft image in the landscape in-game menu.
rel = "src/main/java/com/israadev/nuxlauncher/ui/dialogs/GameMenuSheet.kt"
s = read(rel)
if "import androidx.compose.ui.graphics.Brush" not in s:
    s = once(s, "import androidx.compose.ui.graphics.Color\n",
             "import androidx.compose.ui.graphics.Brush\nimport androidx.compose.ui.graphics.Color\n",
             "game menu glass Brush import")
s = once(
    s,
    """.background(Color(0xE90A0C10))
            .border(1.dp, Color.White.copy(alpha = 0.22f), shape)""",
    """.background(
                Brush.verticalGradient(
                    listOf(
                        Color.White.copy(alpha = 0.13f),
                        Color(0xC80A0A0A),
                        Color(0xA60A0A0A)
                    )
                ),
                shape
            )
            .border(
                1.dp,
                Brush.linearGradient(
                    listOf(
                        Color.White.copy(alpha = 0.46f),
                        Color.White.copy(alpha = 0.12f),
                        Color.White.copy(alpha = 0.30f)
                    )
                ),
                shape
            )""",
    "in-game glass module cards"
)
s = s.replace(".background(Color(0x33070A0E))", ".background(Color(0x44000000))", 1)
write(rel, s)

# Exit confirmation and game console receive the same translucent monochrome treatment.
rel = "src/main/java/com/israadev/nuxlauncher/ui/dialogs/GameDialogs.kt"
s = read(rel)
if "import androidx.compose.ui.graphics.Brush" not in s:
    s = once(s, "import androidx.compose.ui.graphics.Color\n",
             "import androidx.compose.ui.graphics.Brush\nimport androidx.compose.ui.graphics.Color\n",
             "game dialogs Brush import")
s = once(
    s,
    ".background(Amber.Panel)\n                    .border(1.dp, Amber.Line, shape)",
    """.background(
                        Brush.verticalGradient(
                            listOf(
                                Color.White.copy(alpha = 0.13f),
                                Color(0xD90A0A0A),
                                Color(0xB8080808)
                            )
                        ),
                        shape
                    )
                    .border(
                        1.dp,
                        Brush.linearGradient(
                            listOf(Color.White.copy(alpha = 0.46f), Color.White.copy(alpha = 0.12f))
                        ),
                        shape
                    )""",
    "exit confirmation glass card"
)
s = s.replace('text = "Keluar dari game?"', 'text = "Выйти из игры?"', 1)
s = s.replace(
    'text = "Minecraft akan dihentikan dan kamu kembali ke launcher. Dunia yang belum tersimpan bisa hilang."',
    'text = "Minecraft будет закрыт, и ты вернёшься в клиент. Несохранённый мир может быть потерян."', 1
)
s = s.replace('PillButton(label = "Batal", filled = false, onClick = onCancel)',
              'PillButton(label = "ОТМЕНА", filled = false, onClick = onCancel)', 1)
s = s.replace('PillButton(label = "Keluar", filled = true, onClick = onConfirm)',
              'PillButton(label = "ВЫЙТИ", filled = true, onClick = onConfirm)', 1)
s = s.replace(
    ".background(if (filled) Amber.Danger else Amber.Fill)\n            .border(1.dp, if (filled) Amber.DangerSoft else Amber.LineStrong, shape)",
    """.background(if (filled) Color.White else Color.White.copy(alpha = 0.085f))
            .border(1.dp, if (filled) Color.White else Color.White.copy(alpha = 0.34f), shape)""", 1
)
s = s.replace("color = if (filled) Amber.Ink else Amber.Text,", "color = if (filled) Color.Black else Color.White,", 1)
s = once(
    s,
    ".background(Amber.Glass)\n            .border(1.dp, Amber.Line, shape)",
    """.background(
                Brush.verticalGradient(
                    listOf(Color.White.copy(alpha = 0.12f), Color(0xB80A0A0A), Color(0x990A0A0A))
                ),
                shape
            )
            .border(
                1.dp,
                Brush.linearGradient(
                    listOf(Color.White.copy(alpha = 0.38f), Color.White.copy(alpha = 0.12f))
                ),
                shape
            )""",
    "in-game console glass"
)
s = s.replace(
    """    val color = when {
        text.contains("error", ignoreCase = true) ||
            text.contains("exception", ignoreCase = true) ||
            text.contains("fatal", ignoreCase = true) -> Amber.DangerSoft
        text.startsWith("[Amber") -> Amber.YellowSoft
        else -> Color(0xFFD8D6CC)
    }""",
    """    val color = when {
        text.contains("error", ignoreCase = true) ||
            text.contains("exception", ignoreCase = true) ||
            text.contains("fatal", ignoreCase = true) -> Color.White
        else -> Color.White.copy(alpha = 0.86f)
    }""",
    1
)
write(rel, s)

# HUD controls: translucent black keycaps, brighter glass rim, keep Canvas-only rendering.
rel = "src/main/java/com/israadev/nuxlauncher/ui/control/ControlSkin.kt"
s = read(rel)
for old, new, label in [
    ("spec.system -> Color(0xE610141A).copy(alpha = 0.90f)",
     "spec.system -> Color(0xA6090909).copy(alpha = 0.94f)", "system HUD glass fill"),
    ("else -> Color(0xD90D131B).copy(alpha = (0.62f + 0.28f * opacity) * fade)",
     "else -> Color(0xA6090909).copy(alpha = (0.70f + 0.26f * opacity) * fade)", "HUD glass fill"),
    ("else -> Color(0xFFE9EDF1).copy(alpha = (0.22f + 0.18f * opacity) * fade)",
     "else -> Color.White.copy(alpha = (0.38f + 0.22f * opacity) * fade)", "HUD glass rim"),
    ("Color.Black.copy(alpha = 0.30f * (0.4f + 0.6f * k) * dim)",
     "Color.Black.copy(alpha = 0.46f * (0.4f + 0.6f * k) * dim)", "HUD menu pill fill"),
    ("color = Color.White.copy(alpha = 0.14f * dim),",
     "color = Color.White.copy(alpha = 0.30f * dim),", "HUD menu pill rim"),
    ("color = Color.White.copy(alpha = 0.16f * dim),",
     "color = Color.White.copy(alpha = 0.24f * dim),", "HUD menu pill divider"),
]:
    s = once(s, old, new, label)
s = s.replace(
    "Color(0xD90D131B).copy(alpha = (0.64f + 0.25f * level) * fade)",
    "Color(0xA6090909).copy(alpha = (0.70f + 0.26f * level) * fade)", 1
)
s = s.replace(
    "else -> Color(0xFFE9EDF1).copy(alpha = (0.26f + 0.16f * level) * fade)",
    "else -> Color.White.copy(alpha = (0.36f + 0.22f * level) * fade)", 1
)
write(rel, s)

print("BL-Client 0.9.2 liquid glass dialogs, download/loading scenes, in-game menu, console and HUD applied.")
