#!/usr/bin/env python3
"""Final NWC 1.2.02 pass: clean Home, readable in-game glass menu, neutral palette and branding."""
from __future__ import annotations

from pathlib import Path
import colorsys
import re

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher"
RES = APP / "src/main/res"
MENU = JAVA / "BLClientBMenu.kt"
HOME = JAVA / "ui/screens/BLHomeScene.kt"
NAV = JAVA / "ui/screens/BLLauncherChrome.kt"
DESIGN = JAVA / "ui/screens/BLDesignSystem.kt"
MANIFEST = APP / "src/main/AndroidManifest.xml"

for required in (APP, JAVA, RES, MENU, HOME, NAV, DESIGN, MANIFEST):
    if not required.exists():
        raise SystemExit("Required NWC source/resource is missing: " + str(required))


def visible_brand(value: str) -> str:
    # Preserve the product's official English name regardless of the UI language.
    rules = (
        (r"(?i)\bBOUNTY\s+CLIENT\b", "New World Craft"),
        (r"(?i)\bBOUNTY\s+LAUNCHER\b", "New World Craft"),
        (r"(?i)\bBounty\s+Client\b", "New World Craft"),
        (r"(?i)\bBounty\s+Launcher\b", "New World Craft"),
        (r"(?i)\bBL[\s-]*CLIENT\b", "NWC"),
        (r"(?i)\bBL\s+Client\b", "NWC"),
        (r"(?i)\bAmberLauncher\b", "New World Craft"),
        (r"(?i)\bBOUNTY\b", "NWC"),
    )
    for pattern, replacement in rules:
        value = re.sub(pattern, replacement, value)
    return value


def rewrite_kotlin_literals(source: str) -> str:
    # Only touch displayed string literals, never Kotlin identifiers/package names.
    literal = re.compile(r'"(?:\\.|[^"\\])*"')

    def replace(match: re.Match[str]) -> str:
        token = match.group(0)
        return '"' + visible_brand(token[1:-1]) + '"'

    return literal.sub(replace, source)


def neutralize_color(match: re.Match[str]) -> str:
    token = match.group(1)
    if len(token) != 8:
        return match.group(0)
    alpha = int(token[:2], 16)
    red = int(token[2:4], 16) / 255.0
    green = int(token[4:6], 16) / 255.0
    blue = int(token[6:8], 16) / 255.0
    hue, saturation, _ = colorsys.rgb_to_hsv(red, green, blue)
    # Convert saturated cyan/blue UI accents to neutral graphite while preserving
    # their approximate perceived brightness and transparency.
    if not (0.49 <= hue <= 0.73 and saturation >= 0.10):
        return match.group(0)
    luminance = 0.2126 * red + 0.7152 * green + 0.0722 * blue
    gray = max(0, min(255, round(luminance * 255)))
    gray_hex = f"{gray:02X}"
    return f"Color(0x{alpha:02X}{gray_hex}{gray_hex}{gray_hex})"


def neutralize_kotlin_colors(source: str) -> tuple[str, int]:
    updated, count = re.subn(r"Color\(0x([0-9A-Fa-f]{8})\)", neutralize_color, source)
    return updated, count


def set_private_color(source: str, name: str, value: str, required: bool = True) -> str:
    pattern = re.compile(
        rf"(?m)^(\s*private\s+val\s+{re.escape(name)}\s*=\s*Color\()[^)]+(\).*)$"
    )
    updated, count = pattern.subn(lambda m: m.group(1) + value + m.group(2), source, count=1)
    if required and count != 1:
        raise SystemExit("Could not set NWC menu color: " + name)
    return updated


def verify_no_legacy_visible_brand(source: str, label: str) -> None:
    old = re.compile(r"(?i)\b(?:BOUNTY\s+(?:CLIENT|LAUNCHER)|BL[\s-]*CLIENT|AmberLauncher)\b")
    for literal in re.findall(r'"(?:\\.|[^"\\])*"', source):
        if old.search(literal):
            raise SystemExit(f"Legacy visible brand remains in {label}: {literal[:160]}")


# 1) Brand every visible Kotlin string AFTER the NWC finalizer has restored template files.
source_files = sorted(JAVA.rglob("*.kt"))
brand_files = 0
color_changes = 0
for path in source_files:
    before = path.read_text(encoding="utf-8")
    after = rewrite_kotlin_literals(before)
    after, changed_colors = neutralize_kotlin_colors(after)
    if after != before:
        path.write_text(after, encoding="utf-8")
        brand_files += 1
    color_changes += changed_colors

# 2) Make the Home screen's hierarchy intentional: one clear NWC identity, a compact
# Minecraft label, the selected build card, versions, launch actions and restore action.
home = HOME.read_text(encoding="utf-8")
home = re.sub(
    r'(text\s*=\s*)"NWC"(?=\s*,\s*\n\s*color\s*=\s*Color\.White,\s*\n\s*fontSize\s*=\s*17\.sp)',
    r'\1"NEW WORLD CRAFT"',
    home,
    count=1,
)
home = home.replace(
    'text = "CLIENT  /  MINECRAFT JAVA"',
    'text = "MINECRAFT JAVA EDITION  •  NWC"',
    1,
)
home = home.replace(
    'text = "New World Craft",\n                    color = Color.White,',
    'text = "New World Craft",\n                    color = Color.White,',
    1,
)
home = home.replace(
    'text = "New World Craft  •  ARM64"',
    'text = "NWC  •  ARM64"',
)
home = home.replace(
    'text = "NWC  •  ARM64"',
    'text = "NWC  •  ARM64"',
)
# Slightly tighten the hero copy while keeping the selected instance and launch controls.
home = home.replace(
    'text = "ТВОЙ ИГРОВОЙ ЦЕНТР"',
    'text = "MINECRAFT JAVA EDITION"',
    1,
)
home = home.replace(
    'Выбери сборку, настрой клиент и запускай Minecraft Java Edition.',
    'Выбери сборку и запускай Minecraft Java Edition.',
    1,
)
if '"NEW WORLD CRAFT"' not in home or '"MINECRAFT JAVA EDITION  •  NWC"' not in home:
    raise SystemExit("The redesigned Home identity did not apply.")
if "onClick = onRestoreGame" not in home:
    raise SystemExit("The Home restore action is missing.")
HOME.write_text(home, encoding="utf-8")

# 3) Make the in-game overlay readable over the live Minecraft pause screen. The panel
# remains glass, but is no longer so transparent that vanilla menu labels show through
# and collide visually with NWC settings text.
menu = MENU.read_text(encoding="utf-8")
for name, value in (
    ("BMenuSurface", "0xE6F5F6F8"),
    ("BMenuCard", "0xB8FFFFFF"),
    ("BMenuLine", "0x99FFFFFF"),
    ("BMenuText", "0xFF171717"),
    ("BMenuMuted", "0xFF595959"),
    ("BMenuSelected", "0xD4E6EAEE"),
):
    menu = set_private_color(menu, name, value, required=(name != "BMenuText" and name != "BMenuMuted"))

# Give the menu enough width for six equal tabs on landscape phones and compact tablets.
panel_width = re.compile(
    r"(?m)^(?P<indent>[ \t]*)\.fillMaxHeight\([^)]+\)\n"
    r"(?P=indent)\.fillMaxWidth\([^)]+\)"
    r"(?:\n(?P=indent)\.widthIn\([^)]+\))?"
)
def widen_panel(match: re.Match[str]) -> str:
    indent = match.group("indent")
    return (
        indent + ".fillMaxHeight(0.94f)\n"
        + indent + ".fillMaxWidth(0.88f)\n"
        + indent + ".widthIn(min = 320.dp, max = 640.dp)"
    )

menu, panel_count = panel_width.subn(widen_panel, menu, count=1)
if panel_count != 1:
    # Some earlier responsive patches changed only the widthIn argument or moved
    # it outside the expected modifier chain. Replace its first occurrence safely.
    width_match = re.search(r"\.widthIn\([^\n]*\)", menu)
    if width_match:
        menu = menu[:width_match.start()] + ".widthIn(min = 320.dp, max = 640.dp)" + menu[width_match.end():]
    else:
        width_anchor = ".fillMaxWidth(0.88f)"
        if width_anchor not in menu:
            raise SystemExit("Cannot locate the generated BL-Menu panel width.")
        menu = menu.replace(
            width_anchor,
            width_anchor + "\n                    .widthIn(min = 320.dp, max = 640.dp)",
            1,
        )
# Dim the live Minecraft scene outside the main card, so pause-screen labels do not
# compete with the glass settings panel. Taps outside still close the menu.
menu = menu.replace(
    "Box(\n                Modifier.fillMaxSize().clickable(",
    "Box(\n                Modifier.fillMaxSize().background(Color.Black.copy(alpha = 0.20f)).clickable(",
    1,
)
# Keep all six destinations in one bottom segmented glass rail, never as a vertical list.
menu = menu.replace(
    ".background(BMenuCard).padding(4.dp),",
    ".background(BMenuCard).border(1.dp, Color.White.copy(alpha = 0.62f), RoundedCornerShape(16.dp)).padding(4.dp),",
    1,
)
menu = menu.replace(
    ".clickable { onSelect(item) }.padding(vertical = 3.dp),",
    ".clickable { onSelect(item) }.padding(vertical = 5.dp),",
    1,
)
menu = menu.replace(
    "Modifier.size(width = 34.dp, height = 22.dp)",
    "Modifier.size(width = 36.dp, height = 25.dp)",
    1,
)
menu = menu.replace("modifier = Modifier.size(15.dp)", "modifier = Modifier.size(17.dp)", 1)
menu = menu.replace("fontSize = 8.5.sp", "fontSize = 9.5.sp", 1)
# Use the full brand in the panel header, even though the compact app identity is NWC.
menu = menu.replace(
    'Text(\n                            "NWC",',
    'Text(\n                            "NEW WORLD CRAFT",',
    1,
)
menu = menu.replace(
    'contentDescription = Tr.t("NWC")',
    'contentDescription = "New World Craft"',
    1,
)
required_menu = (
    "private val BMenuSurface = Color(0xE6F5F6F8)",
    "private val BMenuCard = Color(0xB8FFFFFF)",
    "private val BMenuSelected = Color(0xD4E6EAEE)",
    ".widthIn(min = 320.dp, max = 640.dp)",
    "Color.Black.copy(alpha = 0.20f)",
    "BMenuPage.values().forEach { item ->",
    "fontSize = 9.5.sp",
    '"NEW WORLD CRAFT"',
)
for token in required_menu:
    if token not in menu:
        raise SystemExit("NWC in-game menu verification failed: " + token)
if menu.count("BMenuPage.values().forEach { item ->") != 1:
    raise SystemExit("The NWC bottom segmented navigation is duplicated.")
if "verticalScroll(rememberScrollState())" not in menu:
    raise SystemExit("The NWC in-game menu content is not scrollable.")
MENU.write_text(menu, encoding="utf-8")

# 4) Normalize the launcher navigation and shared glass helper where old blue constants
# can survive because they are assembled dynamically outside ordinary string literals.
nav = NAV.read_text(encoding="utf-8")
nav = set_private_color(nav, "BLNavBlack", "0xE6F5F5F5")
nav = set_private_color(nav, "BLNavSurface", "0xB8FFFFFF")
nav = set_private_color(nav, "BLNavLine", "0x77999999")
nav = set_private_color(nav, "BLNavWhite", "0xFF171717")
nav = set_private_color(nav, "BLNavMuted", "0xFF5C5C5C")
nav = nav.replace('"NWC"', '"NEW WORLD CRAFT"')
nav = nav.replace(
    "color = if (selected) Color.White else Color(0xFFE0E4E9)",
    "color = if (selected) Color(0xFF171717) else Color(0xFF5C5C5C)",
)
nav = nav.replace(
    "Modifier.size(5.dp).clip(RoundedCornerShape(50)).background(Color.White)",
    "Modifier.size(5.dp).clip(RoundedCornerShape(50)).background(Color(0xFF171717))",
)
NAV.write_text(nav, encoding="utf-8")

design = DESIGN.read_text(encoding="utf-8")
design, _ = neutralize_kotlin_colors(design)
DESIGN.write_text(design, encoding="utf-8")

# 5) Apply the same visible-name rules to every localized resource file and shortcut label.
string_files = sorted(RES.rglob("strings.xml"))
for path in string_files:
    text = visible_brand(path.read_text(encoding="utf-8"))
    if re.search(r'<string\s+name="app_name"[^>]*>', text):
        text = re.sub(
            r'(<string\s+name="app_name"[^>]*>).*?(</string>)',
            r'\g<1>New World Craft\g<2>',
            text,
            count=1,
            flags=re.DOTALL,
        )
    if re.search(r'<string\s+name="app_short_name"[^>]*>', text):
        text = re.sub(
            r'(<string\s+name="app_short_name"[^>]*>).*?(</string>)',
            r'\g<1>NWC\g<2>',
            text,
            count=1,
            flags=re.DOTALL,
        )
    else:
        text = text.replace("</resources>", '    <string name="app_short_name">NWC</string>\n</resources>')
    path.write_text(text, encoding="utf-8")

manifest = visible_brand(MANIFEST.read_text(encoding="utf-8"))
MANIFEST.write_text(manifest, encoding="utf-8")

# Old names also existed in the bundled translation dictionaries, which the previous
# Kotlin/XML-only finalizer did not inspect.
text_assets = sorted((APP / "src/main/assets").rglob("*.tsv")) if (APP / "src/main/assets").exists() else []
for path in text_assets:
    before = path.read_text(encoding="utf-8", errors="replace")
    after = visible_brand(before)
    if after != before:
        path.write_text(after, encoding="utf-8")

# Keep the checked-in dictionaries clean for later source regeneration as well.
for relative in (
    "BL-CLIENT-ANDROID/assets/bl_ru_ui.tsv",
    "BL-CLIENT-ANDROID/assets/bl_en_ui.tsv",
):
    path = ROOT / relative
    if path.is_file():
        before = path.read_text(encoding="utf-8", errors="replace")
        after = visible_brand(before)
        if after != before:
            path.write_text(after, encoding="utf-8")

# 6) Final fail-closed checks: all locale labels use English product branding;
# generated visible strings contain no legacy client/launcher names.
if not string_files:
    raise SystemExit("No Android string resources found for the NWC app label.")
for path in string_files:
    text = path.read_text(encoding="utf-8")
    if 'name="app_name"' in text and not re.search(
        r'<string\s+name="app_name"[^>]*>New World Craft</string>', text
    ):
        raise SystemExit("Incorrect Android app label remains in " + str(path))
    if 'name="app_short_name"' in text and not re.search(
        r'<string\s+name="app_short_name"[^>]*>NWC</string>', text
    ):
        raise SystemExit("Incorrect NWC short label remains in " + str(path))

for path in sorted(JAVA.rglob("*.kt")):
    verify_no_legacy_visible_brand(path.read_text(encoding="utf-8"), str(path.relative_to(ROOT)))

for path in (HOME, NAV, DESIGN, MENU):
    source = path.read_text(encoding="utf-8")
    remaining_blue = []
    for m in re.finditer(r"Color\(0x([0-9A-Fa-f]{8})\)", source):
        token = m.group(1)
        rr = int(token[2:4], 16) / 255.0
        gg = int(token[4:6], 16) / 255.0
        bb = int(token[6:8], 16) / 255.0
        hue, saturation, _ = colorsys.rgb_to_hsv(rr, gg, bb)
        if 0.49 <= hue <= 0.73 and saturation >= 0.10:
            remaining_blue.append(token.upper())
    if remaining_blue:
        raise SystemExit(
            "Blue UI tint remains in " + path.name + ": " + ", ".join(sorted(set(remaining_blue)))
        )

print("NWC 1.2.02 final UI pass applied.")
print("Home: rebuilt NWC identity and cleaner Minecraft Java hierarchy; restore action retained.")
print("BL-Menu: readable high-opacity white glass, dimmed backdrop, six tabs in one bottom rail.")
print(f"Neutralized {color_changes} cyan/blue color literals across generated Kotlin sources.")
print(f"Updated visible brand strings in {brand_files} Kotlin files and {len(text_assets)} locale dictionaries.")
print("Verified English app label 'New World Craft' and compact label 'NWC' for every locale.")
