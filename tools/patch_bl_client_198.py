#!/usr/bin/env python3
"""BOUNTY Launcher 1.2.01: Home-style white Liquid Glass for Minecraft startup loading."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JAVA = ROOT / "third_party/AmberLauncher/app/src/main/java/com/israadev/nuxlauncher"


def require(path: Path) -> str:
    if not path.is_file():
        raise SystemExit("Required Minecraft startup UI is missing: " + str(path))
    return path.read_text(encoding="utf-8")


def replace_once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count == 0 and new in source:
        return source
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one anchor, found {count}")
    return source.replace(old, new, 1)


path = JAVA / "ui/components/GameLoadingOverlay.kt"
source = require(path)

# This is the overlay shown immediately after the player taps Play.
for token in (
    "fun GameLoadingOverlay(",
    "R.drawable.bounty_background_primary",
    "resolveBountyLoadingStage(latestLog)",
    "bounty-game-loading-sheen",
    "BountyGameLoadingBar(",
    "private fun BountyGameLoadingBar(",
    ".shadow(26.dp, cardShape, clip = false)",
    "showClose: Boolean = true",
):
    if token not in source:
        raise SystemExit("Expected Minecraft startup overlay feature is missing: " + token)

# Soften and blur the user's own wallpaper behind the glass. Keep the top label legible.
source = replace_once(
    source,
    "modifier = Modifier.fillMaxSize().blur(3.dp)",
    "modifier = Modifier.fillMaxSize().blur(6.dp)",
    "increase blur behind the Minecraft startup glass"
)
source = replace_once(
    source,
    """                        Color(0x42050A12),
                        Color(0x65070E18),
                        Color(0x82050A12)""",
    """                        Color(0x3005080C),
                        Color(0x4605080C),
                        Color(0x5A080A0E)""",
    "soften the startup wallpaper scrim"
)

# Convert the central card from blue-gray glass to translucent neutral-white Liquid Glass.
source = replace_once(
    source,
    """                                Color(0xB8324B60),
                                Color(0xA91A2C3D),
                                Color(0xB8152432)""",
    """                                Color(0xB8F8FAFC),
                                Color(0x92E5E9ED),
                                Color(0xAEEEF1F4)""",
    "convert the Minecraft loading card to translucent white glass"
)
source = replace_once(
    source,
    """                                Color.White.copy(alpha = 0.58f),
                                Color(0xFF9BDFFF).copy(alpha = 0.22f),
                                Color.White.copy(alpha = 0.30f)""",
    """                                Color.White.copy(alpha = 0.86f),
                                Color(0xFF7F8992).copy(alpha = 0.42f),
                                Color.White.copy(alpha = 0.62f)""",
    "add fine silver-white glass borders"
)
source = replace_once(
    source,
    """                                    Color.Transparent,
                                    Color.White.copy(alpha = 0.035f),
                                    Color(0xFF9BDFFF).copy(alpha = 0.11f),
                                    Color.White.copy(alpha = 0.055f),
                                    Color.Transparent""",
    """                                    Color.Transparent,
                                    Color.White.copy(alpha = 0.12f),
                                    Color(0xFF8C969F).copy(alpha = 0.075f),
                                    Color.White.copy(alpha = 0.085f),
                                    Color.Transparent""",
    "make the moving card reflection white and silver"
)
source = replace_once(
    source,
    """                                end = Offset(x + size.width * 0.34f, size.height)
                            )
                        )
                    }
                    .padding(horizontal = 20.dp, vertical = 20.dp),""",
    """                                end = Offset(x + size.width * 0.34f, size.height)
                            )
                        )
                        // Thin specular line along the upper glass edge.
                        drawLine(
                            color = Color.White.copy(alpha = 0.72f),
                            start = Offset(18.dp.toPx(), 1.dp.toPx()),
                            end = Offset((size.width - 18.dp.toPx()).coerceAtLeast(18.dp.toPx()), 1.dp.toPx()),
                            strokeWidth = 1.dp.toPx()
                        )
                    }
                    .padding(horizontal = 20.dp, vertical = 20.dp),""",
    "add a fine reflected highlight to the glass edge"
)

# The instance title remains white over the darker wallpaper. Text inside the white card is dark.
source = replace_once(
    source,
    '.background(Color(0xFF9BE2FF).copy(alpha = statusPulse), CircleShape)',
    '.background(Color(0xFF252B31).copy(alpha = statusPulse), CircleShape)',
    "neutralize the status indicator"
)
source = replace_once(
    source,
    'color = Color.White.copy(alpha = 0.76f),\n                        fontSize = labelSize,',
    'color = Color(0xFF68737D),\n                        fontSize = labelSize,',
    "darken the edition label on the white glass card"
)
source = replace_once(
    source,
    'text = "ЗАГРУЗКА MINECRAFT",\n                    color = Color.White,',
    'text = "ЗАГРУЗКА MINECRAFT",\n                    color = Color(0xFF171B20),',
    "darken the main Minecraft loading title"
)
source = replace_once(
    source,
    'color = Color(0xFFEAF8FF),\n                            fontSize = logSize,',
    'color = Color(0xFF252B31),\n                            fontSize = logSize,',
    "darken the live loading stage title"
)
source = replace_once(
    source,
    'color = Color.White.copy(alpha = 0.78f),\n                            fontSize = labelSize,',
    'color = Color(0xFF59636D),\n                            fontSize = labelSize,',
    "darken the live loading stage details"
)
source = replace_once(
    source,
    'color = Color.White.copy(alpha = 0.62f),\n                    fontSize = labelSize,',
    'color = Color(0xFF626D76),\n                    fontSize = labelSize,',
    "darken the startup instruction inside the glass card"
)

# Version/loader chips also become frosted-white rather than blue pills.
source = replace_once(
    source,
    ".background(Color(0x333C83B2))\n            .border(1.dp, Color(0x779BDFFF), CircleShape)",
    ".background(Color(0xA8F5F7F9))\n            .border(1.dp, Color.White.copy(alpha = 0.78f), CircleShape)",
    "make Minecraft version chips white frosted glass"
)
source = replace_once(
    source,
    "color = Color(0xFFEAF8FF),\n            fontSize = 11.sp,",
    "color = Color(0xFF303840),\n            fontSize = 11.sp,",
    "darken text inside version glass chips"
)

# Black/graphite indeterminate progress animation (no fake percentage).
source = replace_once(
    source,
    "color = Color.White.copy(alpha = 0.13f),\n            cornerRadius = radius",
    "color = Color(0x29000000),\n            cornerRadius = radius",
    "make the startup progress track translucent black"
)
source = replace_once(
    source,
    """                    Color.Transparent,
                    Color(0xFF5EB5E5).copy(alpha = glow),
                    Color(0xFFEAF8FF),
                    Color(0xFF83D3F7).copy(alpha = glow),
                    Color.Transparent""",
    """                    Color.Transparent,
                    Color(0xFF090B0D).copy(alpha = glow),
                    Color(0xFF41484F),
                    Color(0xFF171B1F).copy(alpha = glow),
                    Color.Transparent""",
    "replace the cyan loading segment with black graphite"
)

path.write_text(source, encoding="utf-8")

# Fail closed on any mismatch; keep the real loading stage, close action and no-fake-percent behavior.
for token in (
    "R.drawable.bounty_background_primary",
    ".blur(6.dp)",
    "Color(0xB8F8FAFC)",
    "drawLine(",
    "Color(0xFF252B31)",
    "Color(0x29000000)",
    "Color(0xFF090B0D).copy(alpha = glow)",
    "Color(0xFF41484F)",
    "resolveBountyLoadingStage(latestLog)",
    "showClose: Boolean = true",
    "bounty-game-loading-bar-position",
):
    if token not in source:
        raise SystemExit("Minecraft startup Liquid Glass verification failed: " + token)

for old_blue in ("Color(0xFF5EB5E5)", "Color(0xFF83D3F7)", "Color(0xB8324B60)"):
    if old_blue in source:
        raise SystemExit("Old blue/dark loading palette remains: " + old_blue)

print(
    "BOUNTY Launcher 1.2.01: after Play, Minecraft startup now uses the user's blurred wallpaper, "
    "translucent neutral-white glass, fine silver borders and reflections, dark readable labels, "
    "frosted version chips and a moving black/graphite loading segment. Live stages and the close action are preserved."
)
