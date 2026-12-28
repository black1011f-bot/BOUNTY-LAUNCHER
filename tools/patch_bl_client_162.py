#!/usr/bin/env python3
"""BOUNTY Launcher 1.1.0: white Liquid Glass theme for all app surfaces and BL-Menu."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher"

PALETTE = {
    "Color(0xB04D637D)": "Color(0xDCEEF3F8)",
    "Color(0x884D6783)": "Color(0xBFFFFFFF)",
    "Color(0x994D6783)": "Color(0xC7FFFFFF)",
    "Color(0xA64F647D)": "Color(0xDDEEF3F8)",
    "Color(0x884F647D)": "Color(0xB8FFFFFF)",
    "Color(0x664F647D)": "Color(0x9FFFFFFF)",
    "Color(0xAA6D8AA8)": "Color(0xDDE3EAF1)",
    "Color(0xA66D8AA8)": "Color(0xDDE5EBF1)",
    "Color(0xB85B7897)": "Color(0xE8F7F9FC)",
    "Color(0x885B7897)": "Color(0xDDF7F9FC)",
    "Color(0x66485E77)": "Color(0xAFFFFFFF)",
    "Color(0x66475F78)": "Color(0xA8E8EEF4)",
    "Color(0xFF536B86)": "Color(0xFFE0E7EE)",
    "Color(0xA64A6078)": "Color(0xDDF2F5F8)",
    "Color(0x6B6A88A8)": "Color(0xB8E7EDF3)",
    "Color(0xFF9AA4B0)": "Color(0xFF687583)",
    "Color(0xFFE0E4E9)": "Color(0xFF35414D)",
    "Color(0xFFF4F6F8)": "Color(0xFF17212B)",
    "Color(0xFFE5EDF5)": "Color(0xFF26323E)",
    "Color(0xFFD4D9E1)": "Color(0xFF35414D)",
    "Color(0xFFADB6C1)": "Color(0xFF687583)",
    "Color(0xFFB2B8C2)": "Color(0xFF687583)",
    "Color(0xFF07090C)": "Color(0xFFF6F8FA)",
    "Color(0xFF08090B)": "Color(0xFFF5F7FA)",
    "Color(0xFF101318)": "Color(0xDCEEF3F8)",
    "Color(0xFF191D24)": "Color(0xBFFFFFFF)",
    "Color(0xFF303640)": "Color(0x557A8794)",
    "Color(0xFF303741)": "Color(0x667A8794)",
    "Color(0xFF20252D)": "Color(0xB8FFFFFF)",
    "Color(0xFF39414B)": "Color(0x668A98A6)",
    "Color(0xFF080A0D)": "Color(0xFFF5F7FA)",
    "Color(0xFF080808)": "Color(0xFFF4F7FA)",
    "Color(0xFF050505)": "Color(0xFFF5F7FA)",
    "Color(0xFF141414)": "Color(0xBFFFFFFF)",
    "Color(0xFF292929)": "Color(0xAFFFFFFF)",
    "Color(0xFF252B33)": "Color(0xC8FFFFFF)",
    "Color(0xFF0F1115)": "Color(0xFFF4F7FA)",
}

def edit(path: Path) -> None:
    if not path.is_file():
        return
    s = path.read_text(encoding="utf-8")
    for old, new in PALETTE.items():
        s = s.replace(old, new)

    # Text and icons use graphite ink. Preserve white borders, highlights and glass reflections.
    s = s.replace("color = Color.White.copy", "color = Color(0xFF263440).copy")
    s = s.replace("tint = Color.White.copy", "tint = Color(0xFF263440).copy")
    s = s.replace("val ButtonText = Color.White", "val ButtonText = Color(0xFF17212B)")
    s = s.replace("val ButtonText = Color(0xFFF5F7FA)", "val ButtonText = Color(0xFF17212B)")
    s = re.sub(r"(?m)(\bcolor\s*=\s*)Color\.White(?=\s*[,\)])",
               r"\1Color(0xFF1B2732)", s)
    s = re.sub(r"(?m)(\btint\s*=\s*)Color\.White(?=\s*[,\)])",
               r"\1Color(0xFF263440)", s)
    s = re.sub(r"(?m)(\bcontentColor\s*=\s*)Color\.White(?=\s*[,\)])",
               r"\1Color(0xFF1B2732)", s)

    s = s.replace('private val BLNavBlack = Color(0xA64A6078)',
                  'private val BLNavBlack = Color(0xDCEEF3F8)')
    s = s.replace('private val BLNavWhite = Color(0xFFF4F6F8)',
                  'private val BLNavWhite = Color(0xFF17212B)')
    s = s.replace('private val BLNavMuted = Color(0xFF9AA4B0)',
                  'private val BLNavMuted = Color(0xFF687583)')
    s = s.replace('private val BMenuSurface = Color(0x8E4D637D)',
                  'private val BMenuSurface = Color(0xE8F0F4F8)')
    s = s.replace('private val BMenuCard = Color(0x664D6783)',
                  'private val BMenuCard = Color(0xBFFFFFFF)')
    s = s.replace('private val BMenuLine = Color(0x66D5E4F4)',
                  'private val BMenuLine = Color(0x66818E9B)')
    s = s.replace('private val BMenuSelected = Color(0xA66D8AA8)',
                  'private val BMenuSelected = Color(0xDDE3EAF1)')
    s = s.replace('private val BLDownloadCard = Color(0xA64A6078)',
                  'private val BLDownloadCard = Color(0xE8F1F5F8)')
    s = s.replace('background(Color.Black.copy(alpha = 0.40f))',
                  'background(Color(0x660E1822))')
    s = s.replace('"BL-CLIENT"', '"BOUNTY LAUNCHER"')
    s = s.replace('"BL-Client"', '"Bounty Launcher"')
    s = s.replace('"BL-Client —', '"Bounty Launcher —')
    path.write_text(s, encoding="utf-8")

# Shared glass material: frosted white tint, depth, a fine rim and a slow moving highlight.
design = JAVA / "ui/screens/BLDesignSystem.kt"
if design.is_file():
    d = design.read_text(encoding="utf-8")
    imports = [
        "androidx.compose.animation.core.LinearEasing",
        "androidx.compose.animation.core.RepeatMode",
        "androidx.compose.animation.core.animateFloat",
        "androidx.compose.animation.core.infiniteRepeatable",
        "androidx.compose.animation.core.tween",
        "androidx.compose.runtime.getValue",
        "androidx.compose.animation.core.rememberInfiniteTransition",
        "androidx.compose.ui.draw.drawWithContent",
        "androidx.compose.ui.draw.shadow",
        "androidx.compose.ui.geometry.Offset",
    ]
    first = d.find("\n")
    for imp in imports:
        line = "import " + imp
        if line not in d:
            d = d[:first + 1] + "\n" + line + "\n" + d[first + 1:]
            first = d.find("\n")

    glass_start = d.find("/** Reusable translucent glass surface")
    glass_end = d.find("@Composable\nfun BLBrandFont", glass_start)
    if glass_start >= 0 and glass_end > glass_start:
        glass = """/**
 * White Liquid Glass surface with transparency, depth, a polished edge and moving reflections.
 * Semi-transparent layers keep a future user-provided video wallpaper visible underneath.
 */
@Composable
fun Modifier.blLiquidGlass(shape: Shape, selected: Boolean = false): Modifier {
    val transition = rememberInfiniteTransition(label = "bounty-glass-reflection")
    val reflection by transition.animateFloat(
        initialValue = -0.25f,
        targetValue = 1.25f,
        animationSpec = infiniteRepeatable(
            animation = tween(5600, easing = LinearEasing),
            repeatMode = RepeatMode.Restart
        ),
        label = "bounty-glass-reflection-position"
    )
    val top = if (selected) 0.78f else 0.64f
    return this
        .shadow(if (selected) 16.dp else 10.dp, shape, clip = false)
        .clip(shape)
        .background(
            Brush.verticalGradient(
                listOf(
                    Color.White.copy(alpha = top),
                    Color(0xFFF9FBFD).copy(alpha = 0.48f),
                    Color(0xFFE5ECF3).copy(alpha = 0.62f)
                )
            ),
            shape
        )
        .border(
            1.dp,
            Brush.linearGradient(
                listOf(
                    Color.White.copy(alpha = 0.96f),
                    Color(0xFF9EADBC).copy(alpha = 0.42f),
                    Color.White.copy(alpha = 0.82f)
                )
            ),
            shape
        )
        .drawWithContent {
            drawContent()
            val x = size.width * reflection
            drawRect(
                brush = Brush.linearGradient(
                    colors = listOf(
                        Color.Transparent,
                        Color.White.copy(alpha = 0.07f),
                        Color.White.copy(alpha = 0.20f),
                        Color.Transparent
                    ),
                    start = Offset(x - size.width * 0.34f, 0f),
                    end = Offset(x + size.width * 0.34f, size.height)
                )
            )
        }
}

"""
        d = d[:glass_start] + glass + d[glass_end:]
    elif "bounty-glass-reflection-position" not in d:
        raise SystemExit("Cannot find the shared glass modifier in BLDesignSystem.kt")
    d = d.replace("color = Color(0xFFF4F6F8)", "color = Color(0xFF17212B)")
    d = d.replace("color = Color(0xFFADB6C1)", "color = Color(0xFF687583)")
    design.write_text(d, encoding="utf-8")

# Run the same visual pass across every launcher section, dialog and shared component.
for base in (JAVA / "ui/screens", JAVA / "ui/dialogs", JAVA / "ui/components"):
    if base.exists():
        for path in base.rglob("*.kt"):
            edit(path)
for name in ("BLClientBMenu.kt", "GameActivity.kt", "MainActivity.kt"):
    edit(JAVA / name)

# Android Material surfaces and text use the matching light color scheme.
main = JAVA / "MainActivity.kt"
if main.is_file():
    s = main.read_text(encoding="utf-8")
    s = s.replace("darkColorScheme(", "lightColorScheme(")
    s = s.replace("darkColorScheme", "lightColorScheme")
    s = s.replace("import androidx.compose.material3.lightColorScheme",
                  "import androidx.compose.material3.lightColorScheme")
    s = s.replace("background = Color.Transparent", "background = Color(0xFFF4F7FA)")
    s = s.replace("onBackground = Color.White", "onBackground = Color(0xFF1B2732)")
    s = s.replace("onSurface = Color.White", "onSurface = Color(0xFF1B2732)")
    s = s.replace("onPrimary = Color.White", "onPrimary = Color(0xFF17212B)")
    s = s.replace("onSecondary = Color.White", "onSecondary = Color(0xFF263440)")
    s = s.replace("onPrimaryContainer = Color.White", "onPrimaryContainer = Color(0xFF17212B)")
    s = s.replace("onSecondaryContainer = Color.White", "onSecondaryContainer = Color(0xFF263440)")
    main.write_text(s, encoding="utf-8")

for xml in (APP / "src/main/res/values/themes.xml",
            APP / "src/main/res/values/styles.xml"):
    if xml.is_file():
        x = xml.read_text(encoding="utf-8")
        x = x.replace("#08090B", "#F5F7FA").replace("#080808", "#F5F7FA")
        xml.write_text(x, encoding="utf-8")

strings = APP / "src/main/res/values/strings.xml"
if strings.is_file():
    x = strings.read_text(encoding="utf-8").replace(
        '<string name="app_name">BL-Client</string>',
        '<string name="app_name">Bounty Launcher</string>'
    )
    strings.write_text(x, encoding="utf-8")
manifest = APP / "src/main/AndroidManifest.xml"
if manifest.is_file():
    x = manifest.read_text(encoding="utf-8")
    x = x.replace("BL-Client", "Bounty Launcher").replace("BL-CLIENT", "BOUNTY LAUNCHER")
    manifest.write_text(x, encoding="utf-8")

bmenu = JAVA / "BLClientBMenu.kt"
if bmenu.is_file():
    x = bmenu.read_text(encoding="utf-8")
    # The preceding legacy-menu patch may leave either of two translucent blue
    # palette revisions. Normalize the menu tokens directly rather than relying
    # on one exact prior color literal.
    x, surface_count = re.subn(
        r"(?m)^(\\s*private val BMenuSurface = Color\\()0x[0-9A-Fa-f]{8}(\\)\\s*)$",
        r"\\g<1>0xE8F0F4F8\\g<2>",
        x,
        count=1
    )
    x, card_count = re.subn(
        r"(?m)^(\\s*private val BMenuCard = Color\\()0x[0-9A-Fa-f]{8}(\\)\\s*)$",
        r"\\g<1>0xBFFFFFFF\\g<2>",
        x,
        count=1
    )
    if surface_count != 1 or card_count != 1:
        raise SystemExit(f"Could not normalize B-Menu glass palette (surface={surface_count}, card={card_count}).")
    x = x.replace("private val BMenuLine = Color(0x66D5E4F4)", "private val BMenuLine = Color(0x66818E9B)")
    x = x.replace("private val BMenuSelected = Color(0xA66D8AA8)", "private val BMenuSelected = Color(0xDDE3EAF1)")
    bmenu.write_text(x, encoding="utf-8")
    if "private val BMenuSurface = Color(0xE8F0F4F8)" not in x:
        raise SystemExit("BL-Menu did not receive its white Liquid Glass surface.")
    if "private val BMenuCard = Color(0xBFFFFFFF)" not in x:
        raise SystemExit("BL-Menu cards did not receive the white glass palette.")
    if '"BL-CLIENT"' in x or '"BL-Client"' in x:
        raise SystemExit("A legacy BL-Client label remains in the in-game menu.")

print("BOUNTY Launcher 1.1.0: white translucent Liquid Glass applied to launcher screens, dialogs and BL-Menu.")
