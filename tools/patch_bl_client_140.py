#!/usr/bin/env python3
"""BL-Client 1.0.39: Dark Glass 5 Crosshair screen and verified live Minecraft overlay."""
from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = "src/main/java/com/israadev/nuxlauncher"

def read(rel):
    p = APP / rel
    if not p.is_file():
        raise SystemExit("Missing required source: " + str(p))
    return p.read_text(encoding="utf-8")

def write(rel, data):
    p = APP / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(data, encoding="utf-8")

def once(src, old, new, label):
    n = src.count(old)
    if n == 0 and new in src:
        return src
    if n != 1:
        raise SystemExit(label + ": expected exactly one anchor, found " + str(n))
    return src.replace(old, new, 1)

version_file = ROOT / "BL_CLIENT_VERSION"
version = version_file.read_text(encoding="utf-8").strip()
if version == "1.0.39":
    target = APP / JAVA / "ui/screens/BLCrosshairSettingsScreen.kt"
    if target.is_file() and "BLAccountTheme" in target.read_text(encoding="utf-8"):
        print("BL-Client 1.0.39 Crosshair patch already applied.")
        raise SystemExit(0)
if version != "1.0.38":
    raise SystemExit("Expected BL_CLIENT_VERSION 1.0.38, got " + version)

# The 1.0.38 account patch provides the shared Dark Glass 5 palette and Baloo 2 font.
if not (APP / "src/main/assets/fonts/Baloo2.ttf").is_file():
    raise SystemExit("Baloo 2 font asset is missing.")
if not (APP / JAVA / "ui/screens/BLAccountDarkGlass.kt").is_file():
    raise SystemExit("Shared Dark Glass 5 account theme is missing.")

# A. Restyle the existing Crosshair page without replacing its working preferences or picker.
source = ROOT / "BL-CLIENT-ANDROID/BLCrosshairSettingsScreen.kt"
if not source.is_file():
    raise SystemExit("Crosshair screen source is missing.")
s = source.read_text(encoding="utf-8")
s = once(
    s,
    '    val panel = RoundedCornerShape(18.dp)\n    Column(\n',
    '    val panel = RoundedCornerShape(20.dp)\n    BLAccountTheme {\n    Column(\n',
    "Crosshair Dark Glass wrapper"
)
s = once(
    s,
    '        if (status.isNotBlank()) Text(status, color = Color.White.copy(alpha = 0.7f), fontSize = 11.sp)\n    }\n}',
    '        if (status.isNotBlank()) Text(status, color = BLAccountColors.Secondary, fontSize = 11.sp)\n    }\n    }\n}',
    "Crosshair Dark Glass wrapper end"
)
s = s.replace(".background(Color.Black).verticalScroll", ".background(BLAccountColors.Background).verticalScroll")
s = s.replace(".background(Color(0xFF15171B))", ".background(BLAccountColors.Card)")
s = s.replace(".background(Color(0xFF3B414A))", ".background(BLAccountColors.Nested)")
s = s.replace("Color.White.copy(alpha = 0.15f), RoundedCornerShape(12.dp)", "BLAccountColors.Border.copy(alpha = 0.24f), RoundedCornerShape(12.dp)")
s = s.replace("Text(\"Прицел\", color = Color.White", "Text(\"Прицел\", color = BLAccountColors.Primary")
s = s.replace("Text(\"Настройка прицела поверх игрового мира.\", color = Color.White.copy(alpha = 0.62f)", "Text(\"Настройка прицела поверх игрового мира.\", color = BLAccountColors.Secondary")
s = s.replace("Text(\"Показывать прицел\", color = Color.White", "Text(\"Показывать прицел\", color = BLAccountColors.Primary")
s = s.replace("Text(\"Появляется прямо поверх Minecraft во время игры.\", color = Color.White.copy(alpha = 0.60f)", "Text(\"Появляется прямо поверх Minecraft во время игры.\", color = BLAccountColors.Secondary")
s = s.replace("Text(\"Тип прицела\", color = Color.White", "Text(\"Тип прицела\", color = BLAccountColors.Primary")
s = s.replace("Text(\"Предпросмотр\", color = Color.White", "Text(\"Предпросмотр\", color = BLAccountColors.Primary")
s = s.replace('Text("Цвет", color = Color.White', 'Text("Цвет", color = BLAccountColors.Primary')
s = s.replace('color = Color.White.copy(alpha = 0.7f)', 'color = BLAccountColors.Secondary')
s = s.replace('background(Color.White)\n                    .clickable(onClick = onNavigateBack)', 'background(BLAccountColors.Button)\n                    .clickable(onClick = onNavigateBack)')
s = s.replace('Text("Назад", color = Color.Black', 'Text("Назад", color = BLAccountColors.ButtonText')
s = s.replace('Switch(checked = cfg.enabled, onCheckedChange = { update(cfg.copy(enabled = it)) })',
'''Switch(
                    checked = cfg.enabled,
                    onCheckedChange = { update(cfg.copy(enabled = it)) },
                    colors = SwitchDefaults.colors(
                        checkedThumbColor = BLAccountColors.ButtonText,
                        checkedTrackColor = BLAccountColors.Button,
                        uncheckedThumbColor = BLAccountColors.Secondary,
                        uncheckedTrackColor = BLAccountColors.Nested,
                        uncheckedBorderColor = BLAccountColors.Border.copy(alpha = 0.3f)
                    )
                )''')
s = s.replace('Slider(value =', 'Slider(colors = SliderDefaults.colors(thumbColor = Color.White, activeTrackColor = Color.White, inactiveTrackColor = BLAccountColors.Border.copy(alpha = 0.28f)), value =')
s = s.replace('val colorOptions = listOf(\n        "white" to "Белый", "black" to "Чёрный", "graphite" to "Графит"\n    )',
'''val colorOptions = listOf(
        "white" to "Белый", "black" to "Чёрный", "graphite" to "Графит",
        "red" to "Красный", "cyan" to "Голубой", "yellow" to "Жёлтый",
        "green" to "Зелёный", "pink" to "Розовый"
    )''')
# If the original color list is formatted differently, use a strict local fallback.
if '"red" to "Красный"' not in s:
    s = once(
        s,
        '        "white" to "Белый", "black" to "Чёрный", "graphite" to "Графит"\n',
        '        "white" to "Белый", "black" to "Чёрный", "graphite" to "Графит",\n        "red" to "Красный", "cyan" to "Голубой", "yellow" to "Жёлтый", "green" to "Зелёный", "pink" to "Розовый"\n',
        "Crosshair color palette"
    )
# Add practical one-tap presets above the shape selector.
anchor = '''        Column(Modifier.fillMaxWidth().clip(panel).background(BLAccountColors.Card).padding(14.dp),
            verticalArrangement = Arrangement.spacedBy(9.dp)) {
            Text("Тип прицела"'''
preset = '''        Column(Modifier.fillMaxWidth().blAccountGlass(panel).padding(14.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text("Быстрые пресеты", color = BLAccountColors.Primary, fontWeight = FontWeight.Bold)
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(7.dp)) {
                BLAccountButton("Точный", onClick = {
                    update(cfg.copy(enabled = true, shape = "cross", sizeDp = 10f, thicknessDp = 2f, gapDp = 3f, opacity = 1f, colorId = "white"))
                }, compact = true, modifier = Modifier.weight(1f))
                BLAccountButton("Минимал", onClick = {
                    update(cfg.copy(enabled = true, shape = "dot", sizeDp = 12f, thicknessDp = 2f, gapDp = 0f, opacity = 1f, colorId = "white"))
                }, compact = true, modifier = Modifier.weight(1f))
                BLAccountButton("Крупный", onClick = {
                    update(cfg.copy(enabled = true, shape = "cross", sizeDp = 18f, thicknessDp = 3f, gapDp = 5f, opacity = 1f, colorId = "cyan"))
                }, compact = true, modifier = Modifier.weight(1f))
            }
        }

''' + anchor
if "Быстрые пресеты" not in s:
    if anchor not in s:
        raise SystemExit("Could not locate Crosshair shape card for preset insertion.")
    s = s.replace(anchor, preset, 1)

# Replace the old Material buttons with the shared Dark Glass buttons.
s = s.replace('Button(onClick = { imagePicker.launch("image/png") }) { Text("Загрузить PNG") }',
              'BLAccountButton("Загрузить PNG", onClick = { imagePicker.launch("image/png") }, primary = true)')
s = s.replace('OutlinedButton(onClick = {', 'BLAccountButton("Удалить", onClick = {')
s = s.replace('''                            }
                        }) { Text("Удалить") }''', '''                            }
                        }, compact = true)''')

# Add the shared palette's text colors to the remaining descriptive labels.
s = s.replace('color = Color.White.copy(alpha = 0.60f)', 'color = BLAccountColors.Secondary')
s = s.replace('color = Color.White.copy(alpha = 0.7f)', 'color = BLAccountColors.Secondary')
if "BLAccountTheme {" not in s or "Быстрые пресеты" not in s or "BLAccountButton(" not in s:
    raise SystemExit("Dark Glass 5 Crosshair UI validation failed.")
target = APP / JAVA / "ui/screens/BLCrosshairSettingsScreen.kt"
target.parent.mkdir(parents=True, exist_ok=True)
target.write_text(s, encoding="utf-8")

# B. Expand the actual in-game renderer's supported colors; keep PNG/symbol rendering intact.
overlay_source = ROOT / "BL-CLIENT-ANDROID/BLCrosshairOverlay.kt"
if not overlay_source.is_file():
    raise SystemExit("Crosshair overlay source is missing.")
o = overlay_source.read_text(encoding="utf-8")
old = '''    val tintBase = when (config.colorId) {
        "black" -> Color.Black
        "graphite" -> Color(0xFF697380)
        else -> Color.White
    }'''
new = '''    val tintBase = when (config.colorId) {
        "black" -> Color.Black
        "graphite" -> Color(0xFF697380)
        "red" -> Color(0xFFFF5252)
        "cyan" -> Color(0xFF40DFFF)
        "yellow" -> Color(0xFFFFD740)
        "green" -> Color(0xFF69F0AE)
        "pink" -> Color(0xFFFF80AB)
        else -> Color.White
    }'''
o = once(o, old, new, "Crosshair in-game color renderer")
shutil.copy2(overlay_source, APP / JAVA / "ui/components/BLCrosshairOverlay.kt")
(APP / JAVA / "ui/components/BLCrosshairOverlay.kt").write_text(o, encoding="utf-8")

# C. Guard the real Minecraft integration: settings must persist and the overlay must be mounted in GameActivity.
game = read("GameActivity.kt")
if "BLCrosshairOverlay(" not in game or "BLCrosshairPrefs.load" not in game:
    raise SystemExit("GameActivity does not contain the live crosshair overlay/preferences integration.")
prefs = read("core/settings/BLCrosshairPrefs.kt")
for token in ("data class BLCrosshairConfig", "fun load(", "fun save(", "imagePath", "symbol"):
    if token not in prefs:
        raise SystemExit("Crosshair preferences are incomplete: " + token)
screen = target.read_text(encoding="utf-8")
for token in ("BLAccountTheme", "BLCrosshairPrefs.save", "BLCrosshairOverlay(", "Быстрые пресеты"):
    if token not in screen:
        raise SystemExit("Crosshair screen integration validation failed: " + token)
if "BLAccountColors" not in screen or "Baloo2.ttf" not in read("ui/screens/BLAccountDarkGlass.kt"):
    raise SystemExit("Dark Glass 5 / Baloo 2 dependency is missing.")

# D. Bump the test build version, leaving stable untouched.
version_file.write_text("1.0.39\n", encoding="utf-8")
gradle_path = APP / "build.gradle.kts"
gradle = gradle_path.read_text(encoding="utf-8")
gradle, count = re.subn(r"(?m)^(\s*versionCode\s*=\s*)\d+\s*$", r"\g<1>1000039", gradle)
if count != 1:
    raise SystemExit("Could not set Gradle versionCode to 1000039.")
lines = gradle.splitlines()
idx = next((i for i, line in enumerate(lines) if 'versionName = System.getenv("AMBER_VERSION_NAME")' in line), -1)
if idx < 0 or idx + 1 >= len(lines) or not lines[idx + 1].strip().startswith("?:"):
    raise SystemExit("Could not locate Gradle versionName fallback.")
indent = lines[idx + 1][:len(lines[idx + 1]) - len(lines[idx + 1].lstrip())]
lines[idx + 1] = indent + '?: "1.0.39"'
gradle_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("BL-Client 1.0.39: Crosshair Dark Glass 5 + Baloo 2, live in-game renderer, extra colors and presets verified.")
