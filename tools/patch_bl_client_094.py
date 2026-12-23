#!/usr/bin/env python3
"""BL-Client 0.9.4 — full monochrome Liquid Glass app shell and section navigation."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party" / "AmberLauncher" / "app"

def read(rel):
    p = APP / rel
    if not p.is_file():
        raise SystemExit("BL-Client 0.9.4 missing source: " + rel)
    return p.read_text(encoding="utf-8")

def write(rel, value):
    (APP / rel).write_text(value, encoding="utf-8")

def once(s, old, new, label):
    n = s.count(old)
    if n == 0 and new in s:
        return s
    if n != 1:
        raise SystemExit(label + ": expected one anchor, found " + str(n))
    return s.replace(old, new, 1)

def replace_region(s, start, end, new, label):
    a = s.find(start)
    b = s.find(end, a + len(start)) if a >= 0 else -1
    if a < 0 or b < 0 or b <= a:
        raise SystemExit(label + ": region not found")
    return s[:a] + new.rstrip() + "\n" + s[b:]

# --------------------------------------------------------------------------------------
# A. Force a real Liquid Glass monochrome palette, including settings restored from 0.9.3.
# --------------------------------------------------------------------------------------
rel = "src/main/java/com/israadev/nuxlauncher/ui/theme/AmberUi.kt"
s = read(rel)
if 'accentOf("white", "Белый", Color(0xFFE9EBEF))' not in s and 'accentOf("white", "Серебро"' not in s:
    raise SystemExit("brand patch did not create its monochrome accent")

s = once(s, "var style by mutableStateOf(AmberStyle.DEFAULT)", "var style by mutableStateOf(AmberStyle.LIQUID)", "default Liquid Glass style")
s = re.sub(
    r'fun setAccent\\(id: String\\?\\) \\{\\s*accentPreset = (?:amberAccentFromId\\(id\\)|AMBER_ACCENTS.first\\(\\))\\s*\\}',
    '''fun setAccent(id: String?) {
        // Always use the single white accent from the BL-Client monochrome palette.
        accentPreset = AMBER_ACCENTS.first()
    }''',
    s,
    count=1
)
if 'accentPreset = AMBER_ACCENTS.first()' not in s:
    raise SystemExit("monochrome accent setter missing")

s = once(
    s,
    '''fun setStyle(id: String?) {
        style = AmberStyle.DEFAULT
    }''',
    '''fun setStyle(id: String?) {
        // Liquid Glass is the product-wide visual language, not an optional theme.
        style = AmberStyle.LIQUID
    }''',
    "force Liquid Glass"
)
s = once(
    s,
    '''        setAccent(s.accentColor)
        setStyle(s.uiStyle)
        setTint(s.uiTintOn, s.simpleHue, s.simpleTone)''',
    '''        setAccent("white")
        setStyle("liquid")
        setTint(false, 0, 0)''',
    "ignore legacy coloured preferences"
)
s = s.replace("val Accent: Color get() = Color(0xFF353D47)", "val Accent: Color get() = Color(0xFFE7EBF0)")
s = s.replace("val AccentBrush: Brush get() = androidx.compose.ui.graphics.SolidColor(Color(0xFF353D47))",
              "val AccentBrush: Brush get() = androidx.compose.ui.graphics.SolidColor(Color(0xFFE7EBF0))")
s = s.replace("val AccentEdge: Color get() = Color(0xFF68727F)", "val AccentEdge: Color get() = Color(0xFFB7C0CC)")
s = s.replace("val AccentSoft: Color get() = Color(0xFF353D47)", "val AccentSoft: Color get() = Color(0xFFE7EBF0)")
s = s.replace("val ModrinthGreen = Color(0xFFADB6C1)", "val ModrinthGreen = Color(0xFFE7EBF0)")

write(rel, s)

# --------------------------------------------------------------------------------------
# B. Make reusable cards, buttons, inputs and dialogs use the actual blurred backdrop.
#    Filled primary actions remain clean white; secondary actions are glass.
# --------------------------------------------------------------------------------------
rel = "src/main/java/com/israadev/nuxlauncher/ui/components/NuxComponents.kt"
s = read(rel)
for imp in [
    "import com.israadev.nuxlauncher.ui.theme.amberGlass\n",
    "import com.israadev.nuxlauncher.ui.theme.AmberGlassKind\n",
]:
    if imp.strip() not in s:
        s = s.replace("import com.israadev.nuxlauncher.ui.theme.NuxColors\n",
                      imp + "import com.israadev.nuxlauncher.ui.theme.NuxColors\n", 1)
s = once(
    s,
    '''    val edge = if (borderBrush != null) {
        Modifier.border(borderWidth, borderBrush, shape)
    } else {
        Modifier.border(borderWidth, borderColor, shape)
    }

    Box(
        modifier = cardModifier
            .background(backgroundColor, shape)
            .then(edge)
            .clip(shape)
    ) {''',
    '''    // A card samples the already blurred screen backdrop rather than painting an opaque rectangle.
    Box(
        modifier = cardModifier
            .amberGlass(shape)
            .clip(shape)
    ) {''',
    "NuxCard glass surface"
)
s = once(
    s,
    '''    val edge = if (filled && enabled) Modifier else Modifier.border(NuxSizes.GlassBorder, edgeColor, shape)

    Box(
        modifier = modifier
            .clip(shape)
            .background(if (enabled) backgroundColor else NuxColors.SurfaceWhite, shape)
            .then(edge)''',
    '''    val glassOrFill = if (filled && enabled) {
        Modifier.background(Color.White, shape)
    } else {
        Modifier.amberGlass(shape)
    }

    Box(
        modifier = modifier
            .clip(shape)
            .then(glassOrFill)''',
    "NuxButton glass treatment"
)
s = once(
    s,
    '''        modifier = modifier
            .fillMaxWidth()
            .background(NuxColors.SurfaceInput, shape)
            .border(NuxSizes.GlassBorder, NuxColors.CardBorder, shape)
            .defaultMinSize(minHeight = (46.dp).resp())''',
    '''        modifier = modifier
            .fillMaxWidth()
            .amberGlass(shape)
            .defaultMinSize(minHeight = (46.dp).resp())''',
    "NuxTextField glass treatment"
)
write(rel, s)

# Glass styling for reusable page panels that do not use NuxCard.
rel = "src/main/java/com/israadev/nuxlauncher/ui/components/AmberPage.kt"
s = read(rel)
# These pages already use amberGlass for many primitives. Make the overlay's scrim slightly lighter
# so the blurred wallpaper remains visible through the glass.
s = s.replace("background(Color(0xFF121115).copy(alpha = scrimAlpha))",
              "background(Color.Black.copy(alpha = (scrimAlpha * 0.72f).coerceIn(0f, 0.88f)))", 1)
write(rel, s)

# --------------------------------------------------------------------------------------
# C. Replace the old bottom navigation with the concept document's left-side navigation.
#    On narrow phone landscape, use a compact rail so gameplay content retains usable width.
# --------------------------------------------------------------------------------------
chrome = r'''package com.israadev.nuxlauncher.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.Extension
import androidx.compose.material.icons.outlined.SportsEsports
import androidx.compose.material.icons.outlined.Home
import androidx.compose.material.icons.outlined.Info
import androidx.compose.material.icons.outlined.Image
import androidx.compose.material.icons.outlined.Person
import androidx.compose.material.icons.outlined.Palette
import androidx.compose.material.icons.outlined.Settings
import androidx.compose.material.icons.outlined.Speed
import androidx.compose.material.icons.outlined.Tune
import androidx.compose.material.icons.outlined.ViewList
import androidx.compose.material3.Icon
import com.israadev.nuxlauncher.ui.i18n.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.israadev.nuxlauncher.ui.theme.amberGlass

fun blLauncherSidebarWidth(screenWidthDp: Int): Dp =
    if (screenWidthDp < 600) 94.dp else 132.dp

@Composable
fun BLLauncherSidebar(
    currentTab: String,
    width: Dp,
    modifier: Modifier = Modifier,
    onNavigate: (String) -> Unit
) {
    data class Item(val label: String, val route: String, val icon: androidx.compose.ui.graphics.vector.ImageVector)
    val items = listOf(
        Item("Главная", "home", Icons.Outlined.Home),
        Item("Версии", "versions", Icons.Outlined.ViewList),
        Item("Управление", "gui_editor", Icons.Outlined.SportsEsports),
        Item("Растяг", "stretch", Icons.Outlined.Tune),
        Item("FPS", "fps", Icons.Outlined.Speed),
        Item("Модули", "modules", Icons.Outlined.Extension),
        Item("Аккаунты", "accounts", Icons.Outlined.Person),
        Item("Темы", "themes", Icons.Outlined.Palette),
        Item("Текстуры", "textures", Icons.Outlined.Image),
        Item("Настройки", "settings", Icons.Outlined.Settings),
        Item("О клиенте", "about", Icons.Outlined.Info)
    )
    val selected = when (currentTab) {
        "create_instance" -> "versions"
        "instance_content" -> "modules"
        "mods" -> "modules"
        "gui_editor" -> "gui_editor"
        else -> currentTab
    }
    val compact = width < 100.dp
    val shape = RoundedCornerShape(22.dp)
    Column(
        modifier = modifier
            .width(width)
            .fillMaxHeight()
            .padding(start = 5.dp, top = 9.dp, bottom = 9.dp)
            .clip(shape)
            .amberGlass(shape)
            .padding(horizontal = if (compact) 5.dp else 8.dp, vertical = 9.dp),
        horizontalAlignment = Alignment.CenterHorizontally
    ) {
        Text(
            if (compact) "BL" else "BL CLIENT",
            color = Color.White,
            fontSize = if (compact) 18.sp else 15.sp,
            fontWeight = FontWeight.Black,
            letterSpacing = 0.5.sp,
            modifier = Modifier.padding(vertical = 8.dp)
        )
        Box(Modifier.fillMaxWidth().height(1.dp).background(Color.White.copy(alpha = 0.20f)))
        Spacer(Modifier.height(7.dp))
        Column(
            modifier = Modifier.weight(1f).fillMaxWidth().verticalScroll(rememberScrollState()),
            verticalArrangement = Arrangement.spacedBy(3.dp)
        ) {
            items.forEach { item ->
                val active = selected == item.route
                Column(
                    modifier = Modifier
                        .fillMaxWidth()
                        .height(if (compact) 31.dp else 39.dp)
                        .clip(RoundedCornerShape(12.dp))
                        .background(if (active) Color.White.copy(alpha = 0.16f) else Color.Transparent)
                        .border(
                            if (active) 1.dp else 0.dp,
                            if (active) Color.White.copy(alpha = 0.38f) else Color.Transparent,
                            RoundedCornerShape(12.dp)
                        )
                        .clickable { onNavigate(item.route) }
                        .padding(horizontal = if (compact) 0.dp else 8.dp),
                    horizontalAlignment = Alignment.CenterHorizontally,
                    verticalArrangement = Arrangement.Center
                ) {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(if (compact) 4.dp else 8.dp)
                    ) {
                        Icon(item.icon, contentDescription = null,
                            tint = if (active) Color.White else Color.White.copy(alpha = 0.70f),
                            modifier = Modifier.size(if (compact) 14.dp else 16.dp))
                        Text(
                            item.label,
                            color = if (active) Color.White else Color.White.copy(alpha = 0.78f),
                            fontSize = if (compact) 7.5.sp else 10.sp,
                            fontWeight = if (active) FontWeight.Bold else FontWeight.Medium,
                            maxLines = 1
                        )
                    }
                }
            }
        }
        Text(
            "0.9.4",
            color = Color.White.copy(alpha = 0.46f),
            fontSize = 8.sp,
            fontWeight = FontWeight.Medium,
            modifier = Modifier.padding(top = 5.dp)
        )
    }
}
'''
write("src/main/java/com/israadev/nuxlauncher/ui/screens/BLLauncherChrome.kt", chrome)

# Re-open the dashboard after branding patches. Restore the left rail and route its concept tabs
# into existing screens/settings, without fabricating unsupported feature implementations.
rel = "src/main/java/com/israadev/nuxlauncher/ui/screens/DashboardScreen.kt"
s = read(rel)
s = once(s,
    '    var currentTab by remember { mutableStateOf("home") }',
    '    var currentTab by remember { mutableStateOf("home") }\n    var settingsFocus by remember { mutableStateOf("performance") }',
    "dashboard settings focus state"
)
s = s.replace(
    'modifier = Modifier.align(Alignment.BottomCenter),',
    'modifier = Modifier.align(Alignment.CenterStart).padding(start = leftInset),'
)
if 'modifier = Modifier.align(Alignment.CenterStart).padding(start = leftInset),' not in s:
    raise SystemExit("restore left navigation alignment failed")
content_inset = '.padding(start = leftInset, end = rightInset, bottom = 76.dp)'
if content_inset not in s:
    raise SystemExit("restore content space for left rail: no mobile inset anchor")
s = s.replace(
    content_inset,
    '.padding(start = leftInset + blRailWidth, end = rightInset)'
)
s = once(s,
    'modifier = Modifier.fillMaxSize().padding(bottom = 76.dp)',
    'modifier = Modifier.fillMaxSize()',
    "remove old bottom-nav home inset"
)
# The editor shell has its own rail instance; give it the same real routes.
s = s.replace(
    'onNavigate = { currentTab = it }',
    '''onNavigate = { route ->
                    when (route) {
                        "mods", "modules" -> { modsInitialType = "mods"; modsBackTab = "home"; currentTab = "mods" }
                        "textures" -> { modsInitialType = "resourcepacks"; modsBackTab = "home"; currentTab = "mods" }
                        "stretch" -> { settingsFocus = "stretch"; currentTab = "settings" }
                        "fps" -> { settingsFocus = "performance"; currentTab = "settings" }
                        "themes" -> { settingsFocus = "themes"; currentTab = "settings" }
                        "about" -> showAboutDialog = true
                        "settings" -> { settingsFocus = "performance"; currentTab = "settings" }
                        else -> currentTab = route
                    }
                }''',
    1
)
# Common navigation callback inserted by earlier branding patch.
old_nav = '''                onNavigate = { route ->
                    when (route) {
                        "mods" -> {
                            modsInitialType = "mods"
                            modsBackTab = "home"
                            currentTab = "mods"
                        }
                        "instance_content" -> currentTab = "instance_content"
                        else -> currentTab = route
                    }
                }'''
new_nav = '''                onNavigate = { route ->
                    when (route) {
                        "mods", "modules" -> {
                            modsInitialType = "mods"
                            modsBackTab = "home"
                            currentTab = "mods"
                        }
                        "textures" -> {
                            modsInitialType = "resourcepacks"
                            modsBackTab = "home"
                            currentTab = "mods"
                        }
                        "stretch" -> {
                            settingsFocus = "stretch"
                            currentTab = "settings"
                        }
                        "fps" -> {
                            settingsFocus = "performance"
                            currentTab = "settings"
                        }
                        "themes" -> {
                            settingsFocus = "themes"
                            currentTab = "settings"
                        }
                        "about" -> showAboutDialog = true
                        "settings" -> { settingsFocus = "performance"; currentTab = "settings" }
                        "instance_content" -> currentTab = "instance_content"
                        "gui_editor" -> currentTab = "gui_editor"
                        else -> currentTab = route
                    }
                }'''
s = once(s, old_nav, new_nav, "left-rail routes")
# Settings route remembers the requested settings section. Existing settings callbacks remain intact.
settings_call = '''                                onOpenGuiEditor = { currentTab = "gui_editor" },
                                onChangeBackground = { showBgDialog = true },
                                modifier = Modifier.fillMaxSize()'''
settings_call_new = '''                                onOpenGuiEditor = { currentTab = "gui_editor" },
                                onChangeBackground = { showBgDialog = true },
                                initialPage = settingsFocus,
                                modifier = Modifier.fillMaxSize()'''
s = once(s, settings_call, settings_call_new, "settings focus wiring")
# Restore the dedicated installed-version library as a real sidebar destination.
versions_anchor = '''                        when (currentTab) {
                            "mods" -> ModsScreen('''
versions_replacement = '''                        when (currentTab) {
                            "versions" -> BLVersionsPage(
                                instances = instances,
                                selectedId = selectedInstance?.id,
                                onSelect = { instance ->
                                    InstanceManager.selectInstance(instance)
                                    currentTab = "home"
                                },
                                onCreate = { currentTab = "create_instance" },
                                onEdit = { instance ->
                                    InstanceManager.selectInstance(instance)
                                    showEditInstanceDialog = true
                                },
                                onPlay = { instance -> startInstance(instance) },
                                onDelete = { instance -> instanceToDelete = instance },
                                modifier = Modifier.fillMaxSize()
                            )
                            "mods" -> ModsScreen('''
s = once(s, versions_anchor, versions_replacement, "installed versions library route")
write(rel, s)

# --------------------------------------------------------------------------------------
# D. Settings screen deep-links to the sections pictured in the reference document.
#    Appearance is locked to the requested black/white Liquid Glass design.
# --------------------------------------------------------------------------------------
rel = "src/main/java/com/israadev/nuxlauncher/ui/screens/SettingsScreen.kt"
s = read(rel)
s = once(s, '    var accentId by remember(currentSettings.accentColor) { mutableStateOf(currentSettings.accentColor) }',
    '    var accentId by remember { mutableStateOf("white") }', "fixed monochrome setting state")
s = once(s, '    var uiStyleId by remember(currentSettings.uiStyle) { mutableStateOf(currentSettings.uiStyle) }',
    '    var uiStyleId by remember { mutableStateOf("liquid") }', "fixed liquid style setting state")
s = once(s, '    var uiTintOn by remember(currentSettings.uiTintOn) { mutableStateOf(currentSettings.uiTintOn) }',
    '    var uiTintOn by remember { mutableStateOf(false) }', "fixed no-tint setting state")
# Add an optional initialPage parameter without disturbing old call sites.
sig = re.search(r'(fun SettingsScreen\([\s\S]*?)(\s*modifier:\s*Modifier\s*=\s*Modifier\n\))', s)
if sig:
    s = s[:sig.start()] + sig.group(1) + "    initialPage: String = \"performance\",\n" + sig.group(2) + s[sig.end():]
elif "initialPage: String = \"performance\"" not in s:
    raise SystemExit("SettingsScreen initialPage signature anchor not found")
# Set tab indices from the clicked left-rail category.
s = once(s,
    '    var section by remember { mutableIntStateOf(0) }\n    var gameTab by remember { mutableIntStateOf(0) }\n    var controlTab by remember { mutableIntStateOf(0) }\n    var displayTab by remember { mutableIntStateOf(0) }\n    var rustTab by remember { mutableIntStateOf(0) }',
    '''    var section by remember(initialPage) {
        mutableIntStateOf(when (initialPage) {
            "controls", "keyboard", "gamepad", "modules" -> 1
            "themes" -> 2
            "about" -> 3
            else -> 0
        })
    }
    var gameTab by remember(initialPage) {
        mutableIntStateOf(when (initialPage) {
            "graphics", "stretch" -> 1
            "recording" -> 2
            else -> 0
        })
    }
    var controlTab by remember(initialPage) {
        mutableIntStateOf(when (initialPage) {
            "keyboard" -> 1
            "gamepad" -> 2
            "modules" -> 3
            else -> 0
        })
    }
    var displayTab by remember(initialPage) {
        mutableIntStateOf(if (initialPage == "themes") 1 else 0)
    }
    var rustTab by remember(initialPage) { mutableIntStateOf(0) }''',
    "settings deep-link initial tabs"
)
# Every save persists the locked visual language, regardless of old saved values.
s = once(s,
    '            accentColor = accentId,\n            uiStyle = uiStyleId,',
    '            accentColor = "white",\n            uiStyle = "liquid",',
    "persist mono Liquid Glass"
)
s = once(s,
    '            uiTintOn = uiTintOn,',
    '            uiTintOn = false,',
    "disable colour tint persistence"
)
# Hide legacy colourful accent and tint pickers; replace with a simple read-only description.
s = replace_region(
    s,
    '                                SettingFrame("Aksen warna",',
    '                                SettingDivider()\n                                SettingRowText(',
    '''                                SettingFrame("Оформление BOUNTY CLIENT", "Единый чёрно-белый Liquid Glass: размытые полупрозрачные панели, светлые границы и стеклянные кнопки.") {
                                    SettingRowText(
                                        title = "LIQUID GLASS",
                                        desc = "Стиль включён для всех разделов приложения. Цветные акценты отключены."
                                    )
                                }''',
    "replace legacy colour accent picker"
)
# The legacy style selector is already reduced by the branding patcher.
# Replace custom colour swatches in the same appearance page.
s = replace_region(
    s,
    '                                SettingFrame("Warna UI",',
    '                                if (uiTintOn) {',
    '''                                SettingFrame("Цвет интерфейса", "В интерфейсе используются только чёрный, белый и графитовый цвета.") {
                                    SettingRowText(
                                        title = "Монохромная палитра",
                                        desc = "Цветные темы и градиенты отключены для сохранения единого оформления."
                                    )
                                }
''',
    "remove legacy UI tint picker"
)
# Settings view starts with the requested category on all nav jumps, not the previous remembered tab.
write(rel, s)

# --------------------------------------------------------------------------------------
if "instances: List<Instance>" not in read("src/main/java/com/israadev/nuxlauncher/ui/screens/BLHomeScene.kt"):
    # E. Main screen cards use the wallpaper blur already produced by DashboardScreen.
    # --------------------------------------------------------------------------------------
    rel = "src/main/java/com/israadev/nuxlauncher/ui/screens/BLHomeScene.kt"
    s = read(rel)
    for imp in [
        "import com.israadev.nuxlauncher.ui.theme.amberGlass\n",
        "import com.israadev.nuxlauncher.ui.theme.AmberGlassKind\n",
    ]:
        if imp.strip() not in s:
            s = s.replace("import com.israadev.nuxlauncher.core.models.Instance\n",
                          imp + "import com.israadev.nuxlauncher.core.models.Instance\n", 1)
    s = once(
        s,
        '''    Surface(
            modifier = modifier,
            shape = shape,
            color = Color.White.copy(alpha = 0.055f * intensity),''',
        '''    Surface(
            modifier = modifier.amberGlass(shape, AmberGlassKind.Home),
            shape = shape,
            color = Color.Transparent,''',
        "home glass card backdrop"
    )
    s = once(
        s,
        '''    Surface(
            modifier = modifier.graphicsLayer { scaleX = scale; scaleY = scale }
                .clip(shape)
                .clickable(''',
        '''    Surface(
            modifier = modifier.graphicsLayer { scaleX = scale; scaleY = scale }
                .clip(shape)
                .then(if (primary) Modifier else Modifier.amberGlass(shape, AmberGlassKind.Home))
                .clickable(''',
        "home glass buttons"
    )
    s = s.replace(
        'color = if (primary) Color.White else Color.White.copy(alpha = if (enabled) 0.065f else 0.025f),',
        'color = if (primary) Color.White else Color.Transparent,',
        1
    )
    # The quick cards use the same frosted backdrop as the main hero cards.
    s = once(
        s,
        '''    Surface(
            modifier = modifier.heightIn(min = 112.dp).graphicsLayer { scaleX = scale; scaleY = scale }
                .clip(shape).clickable(interactionSource = interaction, indication = null, onClick = onClick),
            shape = shape,
            color = Color.White.copy(alpha = 0.055f),''',
        '''    Surface(
            modifier = modifier.heightIn(min = 112.dp).graphicsLayer { scaleX = scale; scaleY = scale }
                .clip(shape).amberGlass(shape, AmberGlassKind.Home)
                .clickable(interactionSource = interaction, indication = null, onClick = onClick),
            shape = shape,
            color = Color.Transparent,''',
        "home quick card frosted glass"
    )
    write(rel, s)
    
    # --------------------------------------------------------------------------------------
    
else:
    print("0.9.8 home already has its own glass components")

# F. The installed-versions catalogue adopts the same frosted panel language.
# --------------------------------------------------------------------------------------
rel = "src/main/java/com/israadev/nuxlauncher/ui/screens/BLInstalledVersions.kt"
s = read(rel)
if "import com.israadev.nuxlauncher.ui.theme.amberGlass" not in s:
    s = s.replace("import com.israadev.nuxlauncher.core.models.Instance\n",
                  "import com.israadev.nuxlauncher.core.models.Instance\nimport com.israadev.nuxlauncher.ui.theme.amberGlass\n", 1)
s = once(
    s,
    '''    Surface(
        modifier = Modifier.fillMaxWidth().clickable(onClick = onSelect),
        color = if (selected) BLVersionSelected else BLVersionCard,
        shape = RoundedCornerShape(17.dp),''',
    '''    Surface(
        modifier = Modifier.fillMaxWidth()
            .clip(RoundedCornerShape(17.dp))
            .amberGlass(RoundedCornerShape(17.dp))
            .clickable(onClick = onSelect),
        color = Color.Transparent,
        shape = RoundedCornerShape(17.dp),''',
    "installed version glass card"
)
s = s.replace(
    'if (selected) 1.4.dp else 1.dp,\n            if (selected) Color(0xFFDDE2E8) else BLVersionLine',
    'if (selected) 1.4.dp else 1.dp,\n            if (selected) Color.White.copy(alpha = 0.82f) else Color.White.copy(alpha = 0.24f)',
    1
)
write(rel, s)

# --------------------------------------------------------------------------------------
# G. Give the tutorial, progress scene and in-game B-menu consistent brighter glass edges.
# --------------------------------------------------------------------------------------
rel = "src/main/java/com/israadev/nuxlauncher/ui/screens/BLSpotlightGuide.kt"
s = read(rel)
s = s.replace("drawPath(dimmed, Color.Black.copy(alpha = 0.93f))",
              "drawPath(dimmed, Color.Black.copy(alpha = 0.88f))", 1)
s = s.replace("Color.White.copy(alpha = 0.20f),\n                    topLeft", "Color.White.copy(alpha = 0.14f),\n                    topLeft", 1)
s = s.replace("Color.White.copy(alpha = 0.20f),\n                    topLeft", "Color.White.copy(alpha = 0.18f),\n                    topLeft", 1)
write(rel, s)

rel = "src/main/java/com/israadev/nuxlauncher/ui/dialogs/GameMenuSheet.kt"
s = read(rel)
# Make each independent category panel read as dark glass over the game instead of an opaque card.
s = s.replace(
    '.background(Color(0xE90A0C10))\n            .border(1.dp, Color.White.copy(alpha = 0.22f), shape)',
    '''.background(
                Brush.verticalGradient(
                    listOf(Color.White.copy(alpha = 0.13f), Color(0xB80A0A0A), Color(0x99060606))
                ),
                shape
            )
            .border(
                1.dp,
                Brush.linearGradient(
                    listOf(Color.White.copy(alpha = 0.46f), Color.White.copy(alpha = 0.12f), Color.White.copy(alpha = 0.28f))
                ),
                shape
            )''',
    1
)
write(rel, s)

# Download/install modal uses shared NuxDialog now; ensure all panels inherit Glass by shared component.
# The separate world-only stretch compositor is not changed here: existing 4:3 scaling acts on the whole
# SurfaceView, including Minecraft's own UI, so it must not be presented as UI-preserving stretch.

# --------------------------------------------------------------------------------------
# H. Source-level sanity checks before Gradle is allowed to compile.
# --------------------------------------------------------------------------------------
assert 'style = AmberStyle.LIQUID' in read("src/main/java/com/israadev/nuxlauncher/ui/theme/AmberUi.kt")
assert 'amberGlass(shape)' in read("src/main/java/com/israadev/nuxlauncher/ui/components/NuxComponents.kt")
assert 'initialPage = settingsFocus' in read("src/main/java/com/israadev/nuxlauncher/ui/screens/DashboardScreen.kt")
assert 'blLauncherSidebarWidth(screenWidthDp: Int): Dp =' in read("src/main/java/com/israadev/nuxlauncher/ui/screens/BLLauncherChrome.kt")
assert 'BLVersionCard' in read("src/main/java/com/israadev/nuxlauncher/ui/screens/BLInstalledVersions.kt")
settings_check = read("src/main/java/com/israadev/nuxlauncher/ui/screens/SettingsScreen.kt")
assert 'title = "LIQUID GLASS"' in settings_check
assert 'Стиль включён для всех разделов приложения' in settings_check
print("BL-Client 0.9.4: full monochrome Liquid Glass shell, left navigation, deep-linked sections and frosted cards applied.")
