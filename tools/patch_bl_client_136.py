#!/usr/bin/env python3
"""BL-Client 1.0.35: exact Stretch dimensions, Dark Class BL-menu and entry animation."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = "src/main/java/com/israadev/nuxlauncher"

def read(rel):
    p = APP / rel
    if not p.is_file():
        raise SystemExit("Required source missing: " + rel)
    return p.read_text(encoding="utf-8")

def write(rel, value):
    p = APP / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(value, encoding="utf-8")

def once(src, old, new, label):
    n = src.count(old)
    if n == 0 and new in src:
        return src
    if n != 1:
        raise SystemExit(label + ": expected one anchor, found " + str(n))
    return src.replace(old, new, 1)

def add_import(src, name):
    line = "import " + name
    if line in src:
        return src
    at = src.find("\n")
    return src[:at + 1] + "\n" + line + src[at + 1:]

def matching_brace(src, opening):
    depth, state, i = 0, "code", opening
    while i < len(src):
        ch = src[i]
        nxt = src[i + 1] if i + 1 < len(src) else ""
        if state == "code":
            if ch == '"': state = "string"
            elif ch == "'": state = "char"
            elif ch == "/" and nxt == "/": state = "line"; i += 1
            elif ch == "/" and nxt == "*": state = "block"; i += 1
            elif ch == "{": depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0: return i
        elif state == "string":
            if ch == "\\": i += 1
            elif ch == '"': state = "code"
        elif state == "char":
            if ch == "\\": i += 1
            elif ch == "'": state = "code"
        elif state == "line":
            if ch == "\n": state = "code"
        elif state == "block":
            if ch == "*" and nxt == "/": state = "code"; i += 1
        i += 1
    raise SystemExit("Could not match Kotlin braces safely.")

# Version guard: patch 1.0.34 must have run before this script.
version_file = ROOT / "BL_CLIENT_VERSION"
version = version_file.read_text(encoding="utf-8").strip()
if version != "1.0.34":
    raise SystemExit("Expected BL_CLIENT_VERSION 1.0.34, found " + repr(version))
version_file.write_text("1.0.35\n", encoding="utf-8")

# 1) Persist optional exact framebuffer dimensions alongside the old percentage sliders.
prefs_rel = JAVA + "/core/settings/BLStretchPrefs.kt"
prefs = read(prefs_rel)
prefs = once(prefs, '    val mode: String = "free"\n)',
    '    val mode: String = "free",\n    val customWidthPx: Int? = null,\n    val customHeightPx: Int? = null\n)', "extend stretch config")
prefs = once(prefs,
    '            mode = p.getString("mode", "free")?.takeIf { it == "free" || it == "proportional" } ?: "free"\n',
    '            mode = p.getString("mode", "free")?.takeIf { it == "free" || it == "proportional" } ?: "free",\n'
    '            customWidthPx = p.getInt("custom_width_px", -1).takeIf { it in 64..8192 },\n'
    '            customHeightPx = p.getInt("custom_height_px", -1).takeIf { it in 64..8192 }\n',
    "load custom stretch dimensions")
prefs = once(prefs,
    '            .putString("mode", if (config.mode == "proportional") "proportional" else "free")\n',
    '            .putString("mode", if (config.mode == "proportional") "proportional" else "free")\n'
    '            .putInt("custom_width_px", config.customWidthPx?.coerceIn(64, 8192) ?: -1)\n'
    '            .putInt("custom_height_px", config.customHeightPx?.coerceIn(64, 8192) ?: -1)\n',
    "save custom stretch dimensions")
write(prefs_rel, prefs)

# 2) Exact dimensions become the actual Minecraft surface buffer size while Stretch is on.
game_rel = JAVA + "/GameActivity.kt"
game = read(game_rel)
game = once(game,
    "        if (!stretch.enabled) return baseSize\n\n        val horizontalPercent",
    """        if (!stretch.enabled) return baseSize

        // Custom framebuffer dimensions take priority over the percentage sliders.
        val exactWidth = stretch.customWidthPx
        val exactHeight = stretch.customHeightPx
        if (exactWidth != null && exactHeight != null) {
            return Pair(exactWidth.coerceIn(64, 8192), exactHeight.coerceIn(64, 8192))
        }

        val horizontalPercent""",
    "apply exact dimensions to Minecraft surface")
write(game_rel, game)

# 3) Rewrite the launcher Stretch page in Dark Class style; keep the original 50-150% sliders.
screen_rel = JAVA + "/ui/screens/BLStretchSettingsScreen.kt"
screen = r'''package com.israadev.nuxlauncher.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Slider
import androidx.compose.material3.SliderDefaults
import androidx.compose.material3.Switch
import androidx.compose.material3.SwitchDefaults
import com.israadev.nuxlauncher.ui.i18n.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.israadev.nuxlauncher.core.settings.BLStretchConfig
import com.israadev.nuxlauncher.core.settings.BLStretchPrefs

private val ClassBg = Color(0xFF080A0E)
private val ClassCard = Color(0xFF12171E)
private val ClassRaised = Color(0xFF202833)
private val ClassLine = Color(0xFF394553)
private val ClassMuted = Color(0xFFAAB4C0)

private fun parseDimensions(value: String): Pair<Int, Int>? {
    val m = Regex("^\\s*(\\d{2,5})\\s*[xX×хХ*]\\s*(\\d{2,5})\\s*$").matchEntire(value) ?: return null
    val w = m.groupValues[1].toIntOrNull() ?: return null
    val h = m.groupValues[2].toIntOrNull() ?: return null
    return if (w in 64..8192 && h in 64..8192) w to h else null
}

@Composable
fun BLStretchSettingsScreen(onNavigateBack: () -> Unit, modifier: Modifier = Modifier) {
    val context = LocalContext.current
    var cfg by remember(context) { mutableStateOf(BLStretchPrefs.load(context)) }
    fun update(next: BLStretchConfig) {
        cfg = next
        BLStretchPrefs.save(context, next)
    }
    var dimensionText by remember(cfg.customWidthPx, cfg.customHeightPx) {
        mutableStateOf(
            if (cfg.customWidthPx != null && cfg.customHeightPx != null)
                "${cfg.customWidthPx}×${cfg.customHeightPx}" else ""
        )
    }
    var dimensionError by remember { mutableStateOf(false) }
    val shape = RoundedCornerShape(17.dp)
    val exactActive = cfg.customWidthPx != null && cfg.customHeightPx != null

    Column(
        modifier.fillMaxSize().background(ClassBg).verticalScroll(rememberScrollState())
            .padding(horizontal = 15.dp, vertical = 13.dp),
        verticalArrangement = Arrangement.spacedBy(11.dp)
    ) {
        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(3.dp)) {
                Text("Настройка растяга", color = Color.White, fontWeight = FontWeight.ExtraBold, fontSize = 21.sp)
                Text("Точный размер игрового кадра Minecraft.", color = ClassMuted, fontSize = 11.sp)
            }
            Box(
                Modifier.clip(RoundedCornerShape(11.dp)).background(ClassRaised)
                    .border(1.dp, ClassLine, RoundedCornerShape(11.dp))
                    .clickable(onClick = onNavigateBack).padding(horizontal = 15.dp, vertical = 10.dp),
                contentAlignment = Alignment.Center
            ) { Text("Назад", color = Color.White, fontWeight = FontWeight.SemiBold, fontSize = 12.sp) }
        }

        Column(Modifier.fillMaxWidth().clip(shape).background(ClassCard).border(1.dp, ClassLine, shape).padding(14.dp),
            verticalArrangement = Arrangement.spacedBy(7.dp)) {
            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(3.dp)) {
                    Text("Включить растяг", color = Color.White, fontWeight = FontWeight.Bold, fontSize = 14.sp)
                    Text("Растягивает весь кадр Minecraft вместе с HUD.", color = ClassMuted, fontSize = 11.sp)
                }
                Switch(
                    checked = cfg.enabled,
                    onCheckedChange = { update(cfg.copy(enabled = it)) },
                    colors = SwitchDefaults.colors(checkedThumbColor = ClassBg, checkedTrackColor = Color.White,
                        uncheckedThumbColor = ClassMuted, uncheckedTrackColor = ClassRaised)
                )
            }
            Text("Параметры сохраняются автоматически.", color = ClassMuted, fontSize = 10.sp)
        }

        Column(Modifier.fillMaxWidth().clip(shape).background(ClassCard).border(1.dp, ClassLine, shape).padding(14.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text("Режим растягивания", color = Color.White, fontWeight = FontWeight.Bold, fontSize = 14.sp)
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                listOf("free" to "Свободный", "proportional" to "Связать оси").forEach { (id, label) ->
                    val active = cfg.mode == id
                    Box(
                        Modifier.weight(1f).clip(RoundedCornerShape(11.dp))
                            .background(if (active) ClassRaised else ClassBg)
                            .border(1.dp, if (active) Color.White.copy(alpha = 0.62f) else ClassLine, RoundedCornerShape(11.dp))
                            .clickable {
                                update(if (id == "proportional")
                                    cfg.copy(mode = id, heightPercent = cfg.widthPercent)
                                else cfg.copy(mode = id))
                            }.padding(vertical = 11.dp),
                        contentAlignment = Alignment.Center
                    ) { Text(label, color = Color.White, fontSize = 11.sp, fontWeight = FontWeight.SemiBold) }
                }
            }
        }

        Column(Modifier.fillMaxWidth().clip(shape).background(ClassCard).border(1.dp, ClassLine, shape).padding(14.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text("Свой размер", color = Color.White, fontWeight = FontWeight.Bold, fontSize = 14.sp)
            Text("Введи ширину и высоту через ×. Например: 1480×200.", color = ClassMuted, fontSize = 11.sp)
            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Box(Modifier.weight(1f).clip(RoundedCornerShape(11.dp)).background(ClassBg)
                    .border(1.dp, if (dimensionError) Color.White else ClassLine, RoundedCornerShape(11.dp))
                    .padding(horizontal = 12.dp, vertical = 13.dp)) {
                    BasicTextField(
                        value = dimensionText,
                        onValueChange = { v ->
                            if (v.length <= 13 && v.all { it.isDigit() || it in "xX×хХ* " }) {
                                dimensionText = v
                                dimensionError = false
                            }
                        },
                        singleLine = true,
                        keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Ascii),
                        textStyle = TextStyle(color = Color.White, fontSize = 14.sp),
                        decorationBox = { inner ->
                            if (dimensionText.isEmpty()) Text("1480×200", color = ClassMuted, fontSize = 14.sp)
                            inner()
                        }
                    )
                }
                Box(Modifier.clip(RoundedCornerShape(11.dp)).background(Color.White)
                    .clickable {
                        val size = parseDimensions(dimensionText)
                        if (size == null) dimensionError = true
                        else {
                            update(cfg.copy(enabled = true, customWidthPx = size.first, customHeightPx = size.second))
                            dimensionError = false
                        }
                    }.padding(horizontal = 14.dp, vertical = 13.dp), contentAlignment = Alignment.Center) {
                    Text("Применить", color = ClassBg, fontWeight = FontWeight.Bold, fontSize = 11.sp)
                }
            }
            if (dimensionError) Text("Формат ширина×высота; каждое значение от 64 до 8192 px.", color = ClassMuted, fontSize = 10.sp)
            if (exactActive) Text("Активно: ${cfg.customWidthPx}×${cfg.customHeightPx} px",
                color = Color.White, fontWeight = FontWeight.SemiBold, fontSize = 11.sp)
        }

        Column(Modifier.fillMaxWidth().clip(shape).background(ClassCard).border(1.dp, ClassLine, shape).padding(14.dp),
            verticalArrangement = Arrangement.spacedBy(5.dp)) {
            Text("Старые ползунки", color = Color.White, fontWeight = FontWeight.Bold, fontSize = 14.sp)
            Text("Диапазон и управление сохранены: 50–150%. Движение ползунка отключает свой размер.", color = ClassMuted, fontSize = 10.sp)
            Text("Ширина: ${cfg.widthPercent.toInt()}%", color = Color.White, fontWeight = FontWeight.SemiBold, fontSize = 12.sp)
            Slider(
                value = cfg.widthPercent,
                onValueChange = { v -> update(cfg.copy(widthPercent = v,
                    heightPercent = if (cfg.mode == "proportional") v else cfg.heightPercent,
                    customWidthPx = null, customHeightPx = null)) },
                valueRange = 50f..150f,
                colors = SliderDefaults.colors(thumbColor = Color.White, activeTrackColor = Color.White,
                    inactiveTrackColor = ClassLine)
            )
            Text("Высота: ${cfg.heightPercent.toInt()}%", color = Color.White, fontWeight = FontWeight.SemiBold, fontSize = 12.sp)
            Slider(
                value = cfg.heightPercent,
                onValueChange = { v -> update(cfg.copy(heightPercent = v, customWidthPx = null, customHeightPx = null)) },
                valueRange = 50f..150f,
                enabled = cfg.mode == "free",
                colors = SliderDefaults.colors(thumbColor = Color.White, activeTrackColor = Color.White,
                    inactiveTrackColor = ClassLine, disabledThumbColor = ClassMuted, disabledActiveTrackColor = ClassLine)
            )
        }

        Box(Modifier.fillMaxWidth().clip(RoundedCornerShape(12.dp)).background(ClassRaised)
            .border(1.dp, ClassLine, RoundedCornerShape(12.dp))
            .clickable { update(BLStretchConfig(enabled = cfg.enabled)) }.padding(vertical = 13.dp),
            contentAlignment = Alignment.Center) {
            Text("Сбросить настройки", color = Color.White, fontWeight = FontWeight.SemiBold, fontSize = 12.sp)
        }
    }
}
'''
screen = screen.replace("${", "$" + "{")
write(screen_rel, screen)

# 4) Set Dark Class as the default persistent BL-menu skin.
appearance_rel = JAVA + "/ui/dialogs/BLMenuAppearance.kt"
appearance = read(appearance_rel)
appearance = appearance.replace('mutableStateOf("dark_glass")', 'mutableStateOf("dark_class")')
appearance = appearance.replace('.getString(KEY_SKIN, "dark_glass")', '.getString(KEY_SKIN, "dark_class")')
appearance = appearance.replace('setOf("dark_glass", "obsidian", "frost")',
                                'setOf("dark_class", "dark_glass", "obsidian", "frost")')
appearance = appearance.replace('?: "dark_glass"', '?: "dark_class"')
appearance = appearance.replace(
    '.getString(KEY_SKIN, "dark_class")\n            ?.takeIf',
    '.getString(KEY_SKIN, "dark_class")\n            ?.let { if (it == "dark_glass") "dark_class" else it }\n            ?.takeIf'
)
if 'mutableStateOf("dark_class")' not in appearance:
    raise SystemExit("Dark Class default was not installed.")
write(appearance_rel, appearance)

# 5) Give Dark Class a dedicated palette in the existing in-game menu.
parts_rel = JAVA + "/ui/dialogs/GameMenuParts.kt"
parts = read(parts_rel)
parts = once(parts,
    '    private val obsidian = skinId == "obsidian"\n    private val frost = skinId == "frost"\n',
    '    private val darkClass = skinId == "dark_class"\n    private val obsidian = skinId == "obsidian"\n    private val frost = skinId == "frost"\n',
    "add Dark Class palette id")
for old, new in [
('        obsidian -> Color(0xFF050607)\n        frost -> Color(0xFF151A20)\n        else -> Color(0xFF0B0D10)',
 '        darkClass -> Color(0xFF080A0E)\n        obsidian -> Color(0xFF050607)\n        frost -> Color(0xFF151A20)\n        else -> Color(0xFF0B0D10)'),
('        obsidian -> Color(0xFF0D1014)\n        frost -> Color(0xFF252C35)\n        else -> Color(0xFF15191F)',
 '        darkClass -> Color(0xFF12171E)\n        obsidian -> Color(0xFF0D1014)\n        frost -> Color(0xFF252C35)\n        else -> Color(0xFF15191F)'),
('        obsidian -> Color(0xFF171B20)\n        frost -> Color(0xFF343D48)\n        else -> Color(0xFF20252D)',
 '        darkClass -> Color(0xFF202833)\n        obsidian -> Color(0xFF171B20)\n        frost -> Color(0xFF343D48)\n        else -> Color(0xFF20252D)'),
('        obsidian -> Color(0xFF30363E)\n        frost -> Color(0xFF4A5562)\n        else -> Color(0xFF39414B)',
 '        darkClass -> Color(0xFF46515F)\n        obsidian -> Color(0xFF30363E)\n        frost -> Color(0xFF4A5562)\n        else -> Color(0xFF39414B)'),
('                "obsidian" -> listOf(Color(0xFF050607), Color(0xFF0D1014), Color(0xFF30363E))',
 '                "dark_class" -> listOf(Color(0xFF080A0E), Color(0xFF12171E), Color(0xFF46515F))\n                "obsidian" -> listOf(Color(0xFF050607), Color(0xFF0D1014), Color(0xFF30363E))')
]:
    parts = once(parts, old, new, "apply Dark Class colors")
write(parts_rel, parts)

# 6) Fix the 1.0.34 misplaced appearance branch, then add a proper branch inside when(current).
menu_rel = JAVA + "/ui/dialogs/GameMenuSheet.kt"
menu = read(menu_rel)
for name in (
    "androidx.compose.animation.core.Animatable",
    "androidx.compose.animation.core.FastOutSlowInEasing",
    "androidx.compose.animation.core.tween",
    "androidx.compose.foundation.text.BasicTextField",
    "androidx.compose.foundation.text.KeyboardOptions",
    "androidx.compose.ui.text.TextStyle",
    "androidx.compose.ui.text.input.KeyboardType",
):
    menu = add_import(menu, name)

if '    APPEARANCE("Стиль", "eye")' not in menu:
    menu = once(menu, '    RECORD("Rekam", "record")',
        '    RECORD("Rekam", "record"),\n    APPEARANCE("Стиль", "eye")', "add appearance tab")

# Remove any previous branch inserted by the defective 1.0.34 patch.
while "MenuPage.APPEARANCE -> {" in menu:
    idx = menu.find("MenuPage.APPEARANCE -> {")
    line_start = menu.rfind("\n", 0, idx) + 1
    open_brace = menu.find("{", idx)
    end_brace = matching_brace(menu, open_brace)
    line_end = menu.find("\n", end_brace)
    if line_end < 0: line_end = len(menu)
    menu = menu[:line_start] + menu[line_end + 1:]

# In-game exact-size entry state is tied to saved dimensions.
state_anchor = '    var page by remember { mutableStateOf(MenuPage.HOME) }\n'
state_code = r'''    var customStretchInput by remember(stretchConfig.customWidthPx, stretchConfig.customHeightPx) {
        mutableStateOf(
            if (stretchConfig.customWidthPx != null && stretchConfig.customHeightPx != null)
                "${stretchConfig.customWidthPx}×${stretchConfig.customHeightPx}" else ""
        )
    }
    var customStretchInputError by remember { mutableStateOf(false) }
'''
state_code = state_code.replace("${", "$" + "{")
menu = once(menu, state_anchor, state_anchor + state_code, "add exact-size BL-menu input state")

# Add exact dimensions to the in-game Display page before the existing on-screen options.
exact_menu = r'''                                MenuSubheader("Точный размер")
                                MenuGroup {
                                    Row(
                                        modifier = Modifier.fillMaxWidth(),
                                        horizontalArrangement = Arrangement.spacedBy(7.dp),
                                        verticalAlignment = Alignment.CenterVertically
                                    ) {
                                        Box(
                                            modifier = Modifier.weight(1f).clip(RoundedCornerShape(10.dp))
                                                .background(c.containerHigh)
                                                .border(1.dp, c.outlineVariant, RoundedCornerShape(10.dp))
                                                .padding(horizontal = 10.dp, vertical = 11.dp)
                                        ) {
                                            BasicTextField(
                                                value = customStretchInput,
                                                onValueChange = { value ->
                                                    if (value.length <= 13 && value.all { it.isDigit() || it in "xX×хХ* " }) {
                                                        customStretchInput = value
                                                        customStretchInputError = false
                                                    }
                                                },
                                                singleLine = true,
                                                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Ascii),
                                                textStyle = TextStyle(color = c.onSurface, fontSize = 12.sp),
                                                decorationBox = { inner ->
                                                    if (customStretchInput.isEmpty()) Text("1480×200", color = c.onSurfaceVariant, fontSize = 12.sp)
                                                    inner()
                                                }
                                            )
                                        }
                                        Box(
                                            modifier = Modifier.clip(RoundedCornerShape(10.dp))
                                                .background(c.primaryContainer)
                                                .amberTap {
                                                    val m = Regex("^\\s*(\\d{2,5})\\s*[xX×хХ*]\\s*(\\d{2,5})\\s*$").matchEntire(customStretchInput)
                                                    val w = m?.groupValues?.getOrNull(1)?.toIntOrNull()
                                                    val h = m?.groupValues?.getOrNull(2)?.toIntOrNull()
                                                    if (w != null && h != null && w in 64..8192 && h in 64..8192) {
                                                        onStretchConfigChange(stretchConfig.copy(
                                                            enabled = true, customWidthPx = w, customHeightPx = h
                                                        ))
                                                        customStretchInputError = false
                                                    } else customStretchInputError = true
                                                }
                                                .padding(horizontal = 12.dp, vertical = 11.dp)
                                        ) {
                                            Text("Применить", color = c.onPrimaryContainer, fontSize = 10.sp, fontWeight = FontWeight.Bold)
                                        }
                                    }
                                    if (customStretchInputError) {
                                        Text("Формат: ширина×высота, от 64 до 8192 px.", color = c.onSurfaceVariant, fontSize = 9.sp)
                                    }
                                    if (stretchConfig.customWidthPx != null && stretchConfig.customHeightPx != null) {
                                        Text("Активно: ${stretchConfig.customWidthPx}×${stretchConfig.customHeightPx} px",
                                            color = c.onSurfaceVariant, fontSize = 9.sp)
                                    }
                                }
                                SectionGap()
'''
exact_menu = exact_menu.replace("${", "$" + "{")
display_marker = "MenuPage.DISPLAY -> {"
display_start = menu.find(display_marker)
if display_start < 0:
    raise SystemExit("Could not locate the in-game Display page.")
display_open = menu.find("{", display_start)
display_close = matching_brace(menu, display_open)
menu = menu[:display_close] + "\n" + exact_menu + menu[display_close:]

# Slider operation returns to percentage mode but keeps all former slider limits and steps.
menu = menu.replace(
    'stretchConfig.copy(\n                                                    widthPercent = nextWidth,\n                                                    heightPercent = nextWidth\n                                                )',
    'stretchConfig.copy(\n                                                    widthPercent = nextWidth,\n                                                    heightPercent = nextWidth,\n                                                    customWidthPx = null,\n                                                    customHeightPx = null\n                                                )'
)
menu = menu.replace(
    'stretchConfig.copy(widthPercent = nextWidth)',
    'stretchConfig.copy(widthPercent = nextWidth, customWidthPx = null, customHeightPx = null)'
)
menu = menu.replace(
    'stretchConfig.copy(heightPercent = value.toFloat())',
    'stretchConfig.copy(heightPercent = value.toFloat(), customWidthPx = null, customHeightPx = null)'
)

# Build a correct page branch and insert it before the when(current) closing brace.
skin_page = r'''                            MenuPage.APPEARANCE -> {
                                MenuSubheader("Оформление BL-menu")
                                MenuGroup {
                                    MenuSkinOption(
                                        id = "dark_class",
                                        title = "Dark Class",
                                        description = "Графитовые панели, матовый чёрный фон и серебристые акценты."
                                    )
                                    Spacer(modifier = Modifier.height(7.dp))
                                    MenuSkinOption(
                                        id = "dark_glass",
                                        title = "Dark Glass",
                                        description = "Матовые чёрные панели и мягкие светлые контуры."
                                    )
                                    Spacer(modifier = Modifier.height(7.dp))
                                    MenuSkinOption(
                                        id = "obsidian",
                                        title = "Obsidian",
                                        description = "Глубокий чёрный цвет и минимум отражений."
                                    )
                                    Spacer(modifier = Modifier.height(7.dp))
                                    MenuSkinOption(
                                        id = "frost",
                                        title = "Frost",
                                        description = "Холодные графитовые панели и светлые границы."
                                    )
                                }
                                MenuHint(
                                    text = "Dark Class используется по умолчанию. Оформление сохраняется.",
                                    modifier = Modifier.padding(start = 6.dp, top = 7.dp, end = 6.dp)
                                )
                            }'''
record_marker = "MenuPage.RECORD -> {"
record_start = menu.find(record_marker)
if record_start < 0:
    raise SystemExit("Could not locate the existing Record page in BL-menu.")
record_open = menu.find("{", record_start)
record_close = matching_brace(menu, record_open)
menu = menu[:record_close + 1] + "\n\n" + skin_page + menu[record_close + 1:]

# Animate BL-menu entry; existing page/actions and panel structure are preserved.
menu = once(menu,
    '        val c = rememberMenuPalette()\n',
    '        val c = rememberMenuPalette()\n'
    '        val menuEntrance = remember { Animatable(0f) }\n'
    '        LaunchedEffect(Unit) {\n'
    '            menuEntrance.animateTo(1f, tween(durationMillis = 220, easing = FastOutSlowInEasing))\n'
    '        }\n',
    "create BL-menu entrance animation")
menu = once(menu,
    '                    .clip(panelShape)\n                    // Opak:',
    '                    .clip(panelShape)\n'
    '                    .graphicsLayer {\n'
    '                        val progress = menuEntrance.value\n'
    '                        alpha = progress\n'
    '                        translationX = (1f - progress) * size.width * 0.055f\n'
    '                        scaleX = 0.985f + 0.015f * progress\n'
    '                        scaleY = 0.985f + 0.015f * progress\n'
    '                    }\n'
    '                    // Opak:',
    "apply BL-menu entry motion")
write(menu_rel, menu)

# 7) Basic consistency checks before Kotlin compilation.
if menu.count("MenuPage.APPEARANCE -> {") != 1:
    raise SystemExit("Appearance page must occur once in the BL-menu.")
if menu.find("MenuPage.APPEARANCE -> {") < menu.find("when (current) {"):
    raise SystemExit("Appearance page is outside the page switch.")
if "customStretchInput" not in menu or "BasicTextField(" not in menu:
    raise SystemExit("The exact-size in-game input was not connected.")
if "menuEntrance.animateTo" not in menu or "translationX =" not in menu:
    raise SystemExit("BL-menu animation is missing.")
if "customWidthPx" not in read(prefs_rel) or "customHeightPx" not in read(game_rel):
    raise SystemExit("Exact dimensions are not persisted and applied.")
if "1480×200" not in read(screen_rel) or "valueRange = 50f..150f" not in read(screen_rel):
    raise SystemExit("Stretch UI lost its example or the original slider range.")
if "dark_class" not in read(appearance_rel) or "darkClass" not in read(parts_rel):
    raise SystemExit("Dark Class is not active in the persistent menu palette.")
print("BL-Client 1.0.35: exact custom dimensions, original sliders retained, Dark Class BL-menu and entrance animation integrated.")
